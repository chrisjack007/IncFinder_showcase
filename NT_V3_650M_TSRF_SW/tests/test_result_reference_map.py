"""Detached result review checks every explicitly relocated file against its seal."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest

import test_lineage as fixtures
from incfinder import inspect_results, recompute_results, verify_results
from ntv3_tsrf import cli
from ntv3_tsrf.common import write_json


class ResultReferenceMapTests(unittest.TestCase):
    def setUp(self):
        run = fixtures.LineageTests()
        run.setUp()
        self.addCleanup(run.doCleanups)
        run.make_run(weighted=True)
        self.folder = run.folder.rename(run.base / 'detached')
        self.digest = run.digest
        self.original = run.source.rename(run.base / 'moved input')
        external = run.meta.rename(run.base / 'moved features')
        inspection = inspect_results(self.folder)
        ids = {role: key for key, role in inspection['external_roles'].items()}
        self.input_id = ids['input']
        self.features = {
            ids['features']: external / 'features.npy',
            ids['feature_metadata']: external / 'features.json',
        }
        self.assertCountEqual(
            inspection['required_external_checks']['recompute_restricted'], self.features
        )

    def test_relocated_files_via_cli(self):
        mapping = self.folder.parent / 'references.json'
        write_json(mapping, {key: str(path) for key, path in self.features.items()})
        for command in (['results', 'verify'], ['results', 'recompute'], ['weighted-recompute']):
            args = [
                *command, str(self.folder), '--manifest-sha256', self.digest,
                '--input-file', str(self.original), '--reference-map', str(mapping),
            ]
            out, err = StringIO(), StringIO()
            with self.subTest(command=command), redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(cli.main(args, internal=True), 0, err.getvalue())
                result = json.loads(out.getvalue())
                self.assertEqual(result['external_source'], 'verified')
                self.assertEqual(result['unverified_references'], [])
                self.assertTrue(result['trusted_manifest_checked'])

    def test_only_original_input_can_be_absent(self):
        with self.assertRaisesRegex(ValueError, 'External input unavailable'):
            verify_results(self.folder, reference_paths=self.features)
        report = recompute_results(self.folder, reference_paths=self.features, restricted=True)
        self.assertEqual(report['unverified_references'], [self.input_id])
        self.assertEqual(report['recomputation'], 'match')
        for key in self.features:
            partial = self.features.copy()
            del partial[key]
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'Missing external'):
                recompute_results(self.folder, reference_paths=partial, restricted=True)

    def test_input_binding_and_invalid_ids(self):
        complete = {**self.features, self.input_id: self.original}
        receipt = verify_results(self.folder, reference_paths=complete)
        self.assertTrue(receipt['input_relocated'])
        self.assertEqual(receipt['input_file_checked'], str(self.original))
        with self.assertRaisesRegex(ValueError, 'only once'):
            verify_results(self.folder, reference_paths=complete, input_file=self.original)
        with self.assertRaisesRegex(ValueError, 'existing external artifacts'):
            verify_results(self.folder, reference_paths={**complete, 'unknown': self.original})

    def test_restricted_rejects_same_size_wrong_files_and_missing_explicit_input(self):
        for key, path in {**self.features, self.input_id: self.original}.items():
            altered = path.with_suffix('.changed' + path.suffix)
            data = path.read_bytes()
            altered.write_bytes(bytes([data[0] ^ 1]) + data[1:])
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
                recompute_results(
                    self.folder, reference_paths={**self.features, key: altered}, restricted=True
                )
        missing = {**self.features, self.input_id: self.folder.parent / 'absent'}
        with self.assertRaisesRegex(ValueError, 'Missing artifact'):
            recompute_results(self.folder, reference_paths=missing, restricted=True)
