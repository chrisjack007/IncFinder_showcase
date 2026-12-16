"""Regression tests runnable against source or a clean installed engine."""

import csv
from contextlib import ExitStack
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from incfinder import export_artifact_archive
from ntv3_tsrf import api, recover, resources, reproduction
from ntv3_tsrf.common import ROOT, read_json, sha256
from ntv3_tsrf.decision_rules import label_calls, passes_gate
from ntv3_tsrf.feature_metadata import write_feature_metadata
from ntv3_tsrf.input_length_qc import audit_input
from ntv3_tsrf.length_mode import plan_input
from ntv3_tsrf.output_metadata import CORE_RESULT_FILES, _check_structure
from ntv3_tsrf.prediction_inputs import SKIPPED, prediction_request
from ntv3_tsrf.sequence_io import iter_records
from ntv3_tsrf.weighted_aggregate import recompute


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.models = self.root / 'models'
        for name in ('rf', 'ntv3'):
            (self.models / name).mkdir(parents=True)
        self.state = self.root / 'records'
        self.enterContext(patch.dict(os.environ, INCFINDER_RUN_DIR=str(self.state)))
        self.files = []
        for name, size in (('short', 17), ('valid', 220)):
            path = self.root / name / 'input.fa'
            path.parent.mkdir()
            path.write_text('>record\n' + 'A' * size + '\n', encoding='utf-8')
            self.files.append(path)

    def test_precision_snapshot_matches_the_worker(self):
        args = dict(
            device='cuda',
            threshold_mode='ct',
            length_mode='direct',
            batch_size=1,
            threads=4,
            jobs=1,
            max_length=10000,
            allow_out_of_domain=False,
            output_formats='csv,npz',
            reference_gpu_fp32=True,
        )
        summary = dict(
            prediction={'threshold_mode': 'ct'},
            delivery={'requested_formats': ['csv', 'npz']},
            embedding_device='cuda',
            reference_gpu_fp32=True,
            encoder_hardware=dict(nvidia_tf32_override='0', cudnn_allow_tf32=False),
        )
        artifacts = [
            dict(role=role, stage='embedding', artifact_id=role)
            for role in ('features', 'feature_metadata')
        ]
        view = SimpleNamespace(
            summary=summary, manifest={'artifacts': artifacts}, paths={'feature_metadata': 'file'}
        )
        snapshot = dict(parameters=args, parent_run_id=None, entry='sequence')
        meta = dict(
            device='cuda',
            threads=4,
            batch_size=1,
            reference_gpu_fp32=True,
            cudnn_allow_tf32=False,
            cuda_matmul_allow_tf32=False,
        )
        with patch('ntv3_tsrf.feature_metadata.read_feature_metadata', return_value=(meta, [])):
            self.assertIs(reproduction._validate_snapshot(view, snapshot), snapshot)
            for target, field in (
                (meta, 'reference_gpu_fp32'),
                (summary, 'reference_gpu_fp32'),
                (args, 'reference_gpu_fp32'),
                (summary['encoder_hardware'], 'cudnn_allow_tf32'),
                (meta, 'cuda_matmul_allow_tf32'),
            ):
                with (
                    patch.dict(target, {field: not target[field]}),
                    self.assertRaisesRegex(ValueError, 'CUDA precision'),
                ):
                    reproduction._validate_snapshot(view, snapshot)
            del args['reference_gpu_fp32']
            del summary['reference_gpu_fp32']
            del meta['reference_gpu_fp32']
            prior = reproduction._validate_snapshot(view, snapshot)
            self.assertNotIn('reference_gpu_fp32', prior['parameters'])

    def test_shared_boundaries(self):
        values = np.array([np.nextafter(0.5, 0), 0.5, np.nextafter(0.5, 1)])
        np.testing.assert_array_equal(passes_gate(values), [False, True, True])
        np.testing.assert_array_equal(label_calls(values, [0.5] * 3), [False, True, True])

    def test_invalid_options_never_skip(self):
        for bad in (
            {'jobs': 0},
            {'threads': True},
            {'device': 'invalid'},
            {'threshold_mode': 'invalid'},
            {'batch_size': 0},
            {'max_length': -1},
            {'features_dir': self.root},
            {'output_formats': 'xlsx'},
            {'allow_out_of_domain': 1},
        ):
            errors = []
            for source in self.files:
                with (
                    self.subTest(options=bad, file=source),
                    self.assertRaises(api.IncFinderError) as caught,
                ):
                    api.predict(
                        input=source,
                        output=self.root / 'not-created',
                        length_mode='weighted',
                        **bad,
                    )
                errors.append(str(caught.exception).splitlines()[0])
            self.assertEqual(*errors)
        self.assertFalse((self.root / 'not-created').exists())

    def test_output_protection_matrix(self):
        for source in self.files:
            for directory in (False, True):
                for protected in (False, True):
                    dest = (self.models if protected else self.root) / (
                        source.parent.name + str(directory)
                    )
                    request = dict(
                        input=source.parent if directory else source,
                        output=dest,
                        model_dir=self.models,
                        length_mode='weighted',
                        device='cpu',
                    )
                    with self.subTest(path=source, batch=directory, blocked=protected):
                        if protected:
                            with self.assertRaisesRegex(
                                (ValueError, api.IncFinderError), 'model directory'
                            ):
                                prediction_request(request, lambda opts: api._predict(**opts))
                            self.assertFalse(dest.exists())
                        elif source == self.files[0]:
                            with patch.object(
                                api, 'verify_assets', side_effect=AssertionError('model access')
                            ):
                                result, code = prediction_request(
                                    request, lambda opts: api._predict(**opts)
                                )
                            self.assertEqual(code, 0)
                            if not directory:
                                self.assertEqual(result['status'], SKIPPED)
                                self.assertFalse(dest.exists())
                            else:
                                self.assertTrue((dest / 'runs.tsv').is_file())
                        else:
                            calls = []

                            def started(options):
                                resources.protect_output(Path(options['output']), self.models)
                                calls.append(options)
                                return {'execution_status': 'PASS', 'run_id': 'test'}

                            _, code = prediction_request(request, started)
                            self.assertEqual((code, len(calls)), (0, 1))

    def test_short_skip_uses_no_model_or_run(self):
        request = dict(
            input=self.files[0],
            output=self.root / 'none',
            model_dir=self.root / 'absent',
            length_mode='weighted',
        )
        with patch.object(api, 'worker', side_effect=AssertionError('worker started')):
            self.assertEqual(api.predict(**request)['status'], SKIPPED)
            self.assertEqual(api._dry_run(**request)['status'], SKIPPED)
        self.assertFalse(self.state.exists())

    def test_recovery_keeps_failures_missing_and_ids_intact(self):
        source = self.root / 'unicode.fa'
        names = ['ASCII', '\u4e2d\u6587', 'λ', 'δοκιμή', '\u8907\u88fd', '\u672b\u5c3e']
        rows = ['A', 'C', 'G', 'T', 'T', 'AC']
        source.write_text(
            ''.join(f'>{name} example\n{unit * 220}\n' for name, unit in zip(names, rows)),
            encoding='utf-8',
        )
        destination = self.root / 'output'
        plan = plan_input(source)
        self.assertEqual([r.record_id for r in plan.records], names)
        self.assertIn('\u4e2d\u6587', str(audit_input(source, details=True)))
        asset_sha = sha256(ROOT / 'config/assets.json')
        calls = []

        def worker(executable, module, args, log, device='cpu'):
            calls.append(module)
            if module == 'ntv3_tsrf.embedding':
                values = list(iter_records(args[0]))
                directory = Path(args[1])
                directory.mkdir(exist_ok=True)
                np.save(directory / 'features.npy', np.zeros((len(values), 1536), dtype='float32'))
                meta = dict(
                    features_sha256=sha256(directory / 'features.npy'),
                    assets_sha256=asset_sha,
                    contract_sha256=sha256(ROOT / 'config/contract.json'),
                    device=device,
                    environment={},
                    batch_size=1,
                    threads=4,
                )
                write_feature_metadata(
                    directory / 'features.json', meta, (r.identity(i) for i, r in enumerate(values))
                )
            elif module == 'ntv3_tsrf.classify':
                raise RuntimeError('injected batch failure')
            elif module == 'ntv3_tsrf.recover':
                # Gate rejected, no call, called, failed stage 1, failed stage 2.
                first = [np.array([v]) for v in (0.0, 0.75, 0.9)] + [
                    ValueError('stage1'),
                    np.array([0.6]),
                ]
                second = [np.zeros((1, 21)), np.ones((1, 21)), ValueError('stage2')]
                fake = [
                    SimpleNamespace(n_outputs_=size, estimators_=range(500), n_features_in_=1536)
                    for size in (1, 21)
                ]
                with (
                    patch('joblib.load', side_effect=fake),
                    patch.object(recover, 'positive_probability', side_effect=first + second),
                ):
                    recover.recover(
                        *args[:3],
                        model_dir=self.models,
                    )
            else:
                raise AssertionError(module)

        with ExitStack() as stack:
            for key, value in (
                ('verify_package', {}),
                ('environment', {}),
                ('verify_assets', {'manifest_sha256': asset_sha}),
                ('prediction_binding', None),
            ):
                stack.enter_context(patch.object(api, key, return_value=value))
            stack.enter_context(patch.object(recover, 'environment', return_value={}))
            stack.enter_context(patch.object(recover, 'prepare_model_loading', return_value={}))
            stack.enter_context(patch.object(api, 'worker', side_effect=worker))
            summary = api.predict(
                input=source,
                output=destination,
                model_dir=self.models,
                device='cpu',
                length_mode='weighted',
                output_formats='csv,npz',
            )
        self.assertEqual(calls[-1], 'ntv3_tsrf.recover')
        pred = summary['prediction']
        self.assertEqual(pred['failed_rows'], [3, 4])
        self.assertEqual(pred['counts'], {'Inc_unclassified': 2, 'Inc_classified': 1})
        self.assertEqual(pred['gate_counts'], {'passed': 3, 'rejected': 1, 'missing': 1})
        for name in CORE_RESULT_FILES:
            self.assertTrue(
                (destination / 'details/07_provenance' / (name + '.metadata.json')).is_file()
            )
        with (destination / 'sequence_results.csv').open(encoding='utf-8-sig') as stream:
            final = list(csv.DictReader(stream))
        self.assertEqual([r['record_id'] for r in final], names)
        self.assertEqual([r['status'] for r in final[3:]], ['incomplete'] * 3)
        self.assertEqual([r['final_status'] for r in final[3:]], ['NA'] * 3)
        with np.load(
            destination / 'details/03_prediction/probabilities.npz', allow_pickle=False
        ) as arrays:
            self.assertEqual(len(arrays.files), 7)
            self.assertTrue(np.isnan(arrays['labels'][3:]).all())
            self.assertEqual(
                arrays['internal_status'].tolist(),
                ['Unclassified', 'Inc_no_call', 'Inc_called', 'failed', 'failed'],
            )
            damaged = dict(arrays)
        self.assertEqual(recompute(destination)['status'], 'PASS')
        archive = self.root / 'archive'
        exported = export_artifact_archive(destination, archive, external_mode='copy')
        self.assertEqual(
            sha256(destination / 'details/07_provenance/artifact_manifest.json'),
            exported['source_manifest_sha256'],
        )
        damaged['labels'][3] = 0
        np.savez(self.root / 'damaged.npz', **damaged)
        with self.assertRaisesRegex(ValueError, 'recovered decision'):
            _check_structure(
                self.root / 'damaged.npz',
                read_json(destination / 'details/07_provenance/probabilities.npz.metadata.json'),
            )


if __name__ == '__main__':
    unittest.main()
