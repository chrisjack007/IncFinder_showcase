"""The public grammar is explicit. Thresholds are validated before inference."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ntv3_tsrf import cli, thresholds
from ntv3_tsrf.common import ROOT, load_thresholds, read_json
from ntv3_tsrf.decision_rules import passes_gate
from ntv3_tsrf.replacement import inspect_target


class NativeRegression(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.file = self.root / 'config.json'
        self.contract = read_json(ROOT / 'config/contract.json')
        self.labels = self.contract['labels']

    def test_public_entry(self):
        parser, commands = cli.build_parser()
        self.assertEqual(set(commands), {'predict', 'help', 'version'})
        with contextlib.redirect_stderr(io.StringIO()), patch.object(cli, '_predict') as compute:
            for example in ('--input f', 'doctor', 'models verify', 'report out', 'example',
                            'predict f --json --summary',
                            'predict f --forceoutput --if-exists reuse'):
                with self.subTest(example=example), self.assertRaises(SystemExit):
                    parser.parse_args(example.split())
            for args in (['--forceoutput'], ['--stage1-threshold', 'nan'],
                         ['--stage2-threshold', 'IncC=0', '--output', 'any']):
                self.assertEqual(cli.main(['predict', '--input', 'no-file', *args]), 2)
            compute.assert_not_called()

    def policy(self, **kwargs):
        thresholds.resolve(kwargs)
        return thresholds.validate(kwargs['threshold_policy'])

    def test_presets_and_overrides(self):
        defaults = list(load_thresholds(self.contract))
        self.assertEqual(list(thresholds.for_worker('ct', None, self.contract)[1]), defaults)
        self.assertEqual(list(thresholds.for_worker('u05', None, self.contract)[1]), [0.5]*21)
        p = self.policy(stage1_threshold=['0.55'], stage2_threshold=['IncC=0.3', 'IncFIA=.4'])
        self.assertTrue(passes_gate(.55, p['stage1_threshold']))
        self.assertFalse(passes_gate(.549, p['stage1_threshold']))
        defaults[self.labels.index('IncC')] = .30
        defaults[self.labels.index('IncFIA')] = .40
        self.assertEqual(p['stage2_thresholds'], defaults)
        self.file.write_text(json.dumps(p['specified']))
        q = self.policy(threshold_file=self.file)
        self.assertEqual(p['stage2_thresholds'], q['stage2_thresholds'])
        self.assertEqual(p['stage1_threshold'], q['stage1_threshold'])
        self.assertEqual(len(q['file_sha256']), 64)
        self.assertEqual(q['source'], 'file')
        self.assertEqual(self.policy(stage2_threshold=['1'])['stage2_thresholds'], [1]*21)
        doc = dict(schema_version=1, model='NT_V3', stage1_threshold=0.55,
                   stage2_thresholds=dict.fromkeys(self.labels, 0.4))
        self.file.write_text(json.dumps(doc))
        self.assertEqual(self.policy(threshold_file=self.file)['stage2_thresholds'], [0.4]*21)
        q['stage2_thresholds'][1] = .75
        with self.assertRaises(ValueError):
            thresholds.validate(q)

    def test_invalid_custom_policy(self):
        for opts in [dict(stage1_threshold=[x]) for x in ('-0.1', '0', '1.01', 'NaN', '1e999', '')] + [
            dict(stage2_threshold=['IncC=.3', 'IncC=.4']), dict(stage2_threshold=['.3','IncC=.4']),
            dict(stage1_threshold=['.1', '.2']), dict(stage2_threshold=['other=.3']),
            dict(stage1_threshold=['.4'], threshold_mode='ct'),
            dict(stage2_threshold=['.4'], threshold_file=self.file),
            dict(threshold_file=self.file, threshold_mode='u05')]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                self.policy(**opts)
        for tail in ('"bad":1', '"stage1_threshold":true', '"stage1_threshold":"0.2"',
                     '"stage1_threshold":NaN', '"stage1_threshold":Infinity', '"stage2_thresholds":{}',
                     '"stage1_threshold":0.3,"stage1_threshold":0.7',
                     '"stage2_thresholds":{"IncC":0.3,"IncC":0.4}'):
            self.file.write_text('{"schema_version":1,"model":"NT_V3","base_mode":"ct",'+tail+'}')
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                self.policy(threshold_file=self.file)
        for bad in (b'\xff', b'null', b'{"schema_version":1,"model":"NT_V3","stage1_threshold":0.3}'):
            self.file.write_bytes(bad)
            with self.assertRaises(ValueError):
                self.policy(threshold_file=self.file)

    def test_batch_guards(self):
        parent = self.root / 'batch'
        parent.mkdir()
        (parent / 'runs.tsv').touch()
        self.file.touch()
        for path in (parent, parent/'member', self.root, self.root/'output'):
            with self.assertRaises(ValueError):
                inspect_target(dict(input=self.file, output=path))
