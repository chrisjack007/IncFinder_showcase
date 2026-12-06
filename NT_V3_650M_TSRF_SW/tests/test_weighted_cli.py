"""CLI surface for the optional full-length weighted mode."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ntv3_tsrf import api, cli


class WeightedCliTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix='incfinder-weighted-cli-')
        self.root = Path(self._temporary.name)

    def tearDown(self):
        self._temporary.cleanup()

    def _fasta(self, name, length):
        path = self.root / name
        path.write_text('>' + name + '\n' + 'ACGT' * (length // 4) + 'A' * (length % 4) + '\n',
                        encoding='ascii')
        return path

    def test_predict_accepts_length_mode(self):
        parser, _ = cli.build_parser()
        default = parser.parse_args(['predict', '--input', 'a.fasta', '--output', 'out'])
        self.assertEqual(getattr(default, 'length_mode', 'direct'), 'direct')
        explicit = parser.parse_args(['predict', '--input', 'a.fasta', '--output', 'out',
                                      '--length-mode', 'weighted'])
        self.assertEqual(explicit.length_mode, 'weighted')
        with self.assertRaises(SystemExit):
            parser.parse_args(['predict', '--input', 'a.fasta', '--output', 'out',
                               '--length-mode', 'other'])

    def test_api_binder_keeps_length_mode_default_and_explicit_value(self):
        for supplied, expected, source in (({}, 'direct', 'default'),
                                           ({'length_mode': 'weighted'}, 'weighted', 'explicit')):
            values = api._prediction_parameters(input='a.fasta', output='out', **supplied)
            self.assertEqual(values['length_mode'], expected)
            snapshot = api._parameter_snapshot(values, supplied)
            self.assertEqual(snapshot['length_mode'], {'value': expected, 'source': source})

    def test_launcher_usage_documents_weighted_mode(self):
        launcher = Path(__file__).resolve().parents[2] / 'launcher/incfinder-start'
        text = launcher.read_text(encoding='utf-8')
        self.assertIn('--length-mode direct|weighted', text)
        self.assertIn('--length-mode)', text)

    def test_short_shorthand_still_routes_length_mode(self):
        source = self._fasta('ok.fasta', 400)
        for prefix in (['predict'], []):
            with patch.object(cli, '_predict', return_value={}) as call, \
                    contextlib.redirect_stdout(io.StringIO()):
                code = cli.main([*prefix, '--input', str(source), '--output', str(self.root / 'out'),
                                 '--length-mode', 'weighted'])
            self.assertEqual(code, 0)
            self.assertEqual(call.call_args.kwargs['length_mode'], 'weighted')

    def test_all_short_weighted_input_returns_skip_report_without_a_run(self):
        source = self._fasta('short.fasta', 199)
        output = self.root / 'never'
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cli.main(['predict', '--input', str(source), '--output', str(output),
                             '--length-mode', 'weighted'])
        self.assertEqual(code, 0)
        report = json.loads(stream.getvalue())
        self.assertEqual(report['status'], 'SKIPPED_NO_PREDICTABLE_FRAGMENTS')
        self.assertEqual([row['record_id'] for row in report['records']], ['short.fasta'])
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
