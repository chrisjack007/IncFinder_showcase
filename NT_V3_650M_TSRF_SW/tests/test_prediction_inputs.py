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

    def invoke(self, *args):
        output = io.StringIO()
        with patch.object(cli, '_predict', side_effect=self.predict), contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = cli.main(['predict', *map(str, args)])
        return code, json.loads(output.getvalue()) if output.getvalue() else {}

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
