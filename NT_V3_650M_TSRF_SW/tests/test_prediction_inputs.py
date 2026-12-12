"""Regression checks for the modern predict CLI before loading any model."""
import contextlib
import csv
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ntv3_tsrf import cli
from ntv3_tsrf.prediction_inputs import SKIPPED


class PredictionInputsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.inputs = self.root / 'inputs'
        self.inputs.mkdir()
        self.calls = []
        env = patch.dict(os.environ, {'INCFINDER_HOME': str(self.root), 'INCFINDER_MODEL_DIR': str(self.root / 'models')})
        env.start()
        self.addCleanup(env.stop)

    def predict(self, **options):
        self.calls.append(options)
        path = Path(options['input'])
        if path.name.startswith('bad'):
            raise ValueError('Invalid quality length')
        if path.name.startswith('short'):
            return {'status': SKIPPED}
        Path(options['output']).mkdir(parents=True)
        return {'execution_status': 'PASS', 'status': 'RESEARCH_PREVIEW', 'run_id': 'id-' + path.stem}

    def invoke(self, *args, backend=None, legacy=False):
        self.stdout, self.stderr = io.StringIO(), io.StringIO()
        with (
            patch.object(cli, '_predict', side_effect=backend or self.predict),
            contextlib.redirect_stdout(self.stdout),
            contextlib.redirect_stderr(self.stderr),
        ):
            code = cli.main(['predict', *map(str, args)], legacy=legacy)
        return code, json.loads(self.stdout.getvalue()) if self.stdout.getvalue() else {}

    @staticmethod
    def summary(mode, workbook):
        outputs = {'inc_results.csv': '0' * 64}
        result = {
            'execution_status': 'PASS', 'run_id': 'sample', 'length_mode': mode,
            'input': {'record_count': 5}, 'outputs': outputs,
        }
        if mode == 'weighted':
            outputs['sequence_results.csv'] = '1' * 64
            result['fragment_count'] = 7
            result['weighted'] = {
                'sequence_table': 'sequence_results.csv',
                'counts': {
                    'record_count': 5, 'predicted_records': 3, 'incomplete': 1,
                    'skipped_below_minimum': 1, 'duplicates': 1,
                },
            }
        if workbook:
            outputs['inc_predictions.xlsx'] = '2' * 64
        return result

    def test_table_units_leave_stdout_unchanged(self):
        out = self.root / 'current output'
        for mode in ('direct', 'weighted'):
            for workbook in (True, False):
                with self.subTest(mode=mode, workbook=workbook):
                    summary = self.summary(mode, workbook)
                    formats = 'csv,npz,xlsx' if workbook else 'csv,npz'
                    code, _ = self.invoke(
                        'sample.txt', '-o', out, '--length-mode', mode, '--output-formats', formats,
                        backend=lambda **kwargs: summary,
                    )
                    self.assertEqual(code, 0)
                    expected = {**summary, 'output_directory': str(out)}
                    self.assertEqual(
                        self.stdout.getvalue(), json.dumps(expected, ensure_ascii=False, indent=2) + '\n'
                    )
                    message = self.stderr.getvalue()
                    self.assertIn(f'Output: {out}', message)
                    self.assertIn('(one row per original record, 5 total)', message)
                    if mode == 'weighted':
                        self.assertIn(f'Main table: {out / "sequence_results.csv"}', message)
                        self.assertIn(f'Fragment table: {out / "inc_results.csv"}', message)
                        self.assertIn('one row per processed fragment, 7 total', message)
                        self.assertIn('3 completed, 1 incomplete, 1 skipped', message)
                        self.assertIn('duplicates included in total: 1', message)
                    else:
                        self.assertIn(f'Main table: {out / "inc_results.csv"}', message)
                        self.assertNotIn('fragment', message)
                    if workbook:
                        self.assertIn(f'Workbook: {out / "inc_predictions.xlsx"}', message)
                        unit = 'fragment' if mode == 'weighted' else 'original record'
                        self.assertIn(
                            f'Stage1, Stage2_probability, Inc_prediction and Inc_result by {unit}', message
                        )
                        self.assertEqual('Sequence_results by original record' in message, mode == 'weighted')
                    else:
                        self.assertNotIn('Workbook:', message)
                        self.assertNotIn('Inc_result', message)

    def test_default_and_legacy_paths_follow_each_entry_point(self):
        result = self.summary('direct', False)
        code, report = self.invoke('sample.txt', backend=lambda **kwargs: result)
        self.assertEqual(code, 0)
        self.assertIn(str(Path(report['output_directory']) / 'inc_results.csv'), self.stderr.getvalue())
        with patch.object(cli, 'ROOT', self.root):
            code, report = self.invoke(
                '-i', 'sample.txt', '-o', 'legacy', legacy=True, backend=lambda **kwargs: result
            )
        self.assertEqual((code, report), (0, result))
        self.assertIn(str(self.root / 'legacy' / 'inc_results.csv'), self.stderr.getvalue())

    def test_skip_and_failure_never_announce_results(self):
        skipped = {'status': SKIPPED, 'record_count': 2}
        code, report = self.invoke('sample.txt', '--length-mode', 'weighted', backend=lambda **kw: skipped)
        self.assertEqual((code, report), (0, skipped))
        self.assertIn('original records: 2', self.stderr.getvalue())
        self.assertIn('No Run or output tables', self.stderr.getvalue())
        self.assertNotIn('Main table:', self.stderr.getvalue())
        code, report = self.invoke('sample.txt', backend=ValueError('placeholder'))
        self.assertEqual((code, report), (2, {}))
        self.assertNotIn('Main table:', self.stderr.getvalue())

    def test_batch_announces_only_published_tables_and_the_file_index(self):
        for name in ('a.fa', 'b.fa', 'c.fa'):
            (self.inputs / name).touch()
        out = self.root / 'mixed'
        replies = [ValueError('placeholder'), self.summary('weighted', False), {'status': SKIPPED}]
        code, report = self.invoke(self.inputs, '-o', out, '--length-mode', 'weighted', backend=replies)
        self.assertEqual(code, 1)
        self.assertEqual(report, json.loads((out / 'batch_summary.json').read_bytes()))
        message = self.stderr.getvalue()
        self.assertIn(f'Batch index: {out / "runs.tsv"}', message)
        self.assertIn('one row per input file, 1 passed, 1 skipped, 1 failed', message)
        self.assertEqual(message.count('Main table:'), 1)
        self.assertIn(f'Main table: {out / "000002" / "sequence_results.csv"}', message)
        self.assertNotIn(str(out / '000001'), message)
        self.assertNotIn(str(out / '000003'), message)

    def test_file_default_output_is_distinct_and_named_model_uses_frozen_pipeline(self):
        sample = self.inputs / 'sample.fasta'
        sample.touch()
        paths = []
        for _ in range(2):
            code, report = self.invoke('--input', sample, '--model', 'NT_V3')
            self.assertEqual(code, 0)
            output = Path(report['output_directory'])
            self.assertEqual(output.parent, self.root / 'output')
            self.assertTrue(output.is_dir())
            paths.append(output)
        self.assertNotEqual(*paths)
        self.assertNotIn('model', self.calls[0])
        self.assertNotIn('model_dir', self.calls[0])  # Environment binding remains authoritative.
        with patch.dict(os.environ, {'INCFINDER_HOME': str(self.root)}, clear=True), patch(
            'ntv3_tsrf.prediction_inputs.binding_path', return_value=self.root / 'missing-binding'
        ):
            self.invoke(sample, '--model', 'NT_V3')
        self.assertEqual(Path(self.calls[-1]['model_dir']), self.root / 'models')

    def test_mixed_directory_records_file_outcomes_in_order(self):
        for name in ('short.FQ.GZ', 'sample two.FASTA', 'bad.fq', 'notes.txt'):
            (self.inputs / name).touch()
        (self.inputs / 'nested').mkdir()
        (self.inputs / 'nested' / 'ignored.fa').touch()
        out = self.root / 'chosen'
        code, report = self.invoke(self.inputs, '--output', out, '--length-mode', 'weighted')
        self.assertEqual(code, 1)
        self.assertEqual(report['counts'], {'PASS': 1, 'SKIPPED': 1, 'FAIL': 1})
        with (out / 'runs.tsv').open(encoding='utf-8', newline='') as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        self.assertEqual([r['input'] for r in rows], ['bad.fq', 'sample two.FASTA', 'short.FQ.GZ'])
        self.assertEqual([r['output'] for r in rows], ['', '000002', ''])
        self.assertEqual(json.loads((out / 'batch_summary.json').read_bytes()), report)
        self.assertTrue(all(c['length_mode'] == 'weighted' for c in self.calls))
        self.assertEqual(self.invoke(self.inputs, '--output', out)[0], 2)
        self.assertEqual(len(self.calls), 3)

    def test_empty_directory_and_per_file_bindings(self):
        for extra in ([], ['--features-dir', 'features'], ['--resume-run-id', 'one-run']):
            out = self.root / 'absent'
            self.assertEqual(self.invoke(self.inputs, '--output', out, *extra)[0], 2)
            self.assertFalse(out.exists())

    def test_dry_run_never_reserves_directory(self):
        (self.inputs / 'sample.fq').touch()
        out = self.root / 'survey'
        with patch.object(cli, '_dry_run', return_value={'survey': True}):
            code, report = self.invoke(self.inputs, '--output', out, '--dry-run')
        self.assertEqual((code, report['files']), (0, [{'survey': True}]))
        self.assertFalse(out.exists())
        self.assertNotIn('Main table:', self.stderr.getvalue())
        self.assertNotIn('Batch index:', self.stderr.getvalue())
