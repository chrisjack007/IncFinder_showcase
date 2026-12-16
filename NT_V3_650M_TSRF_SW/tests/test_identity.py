"""Read-only identity, independent historical evidence and short CLI compatibility."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ntv3_tsrf import __version__, cli, identity


class IdentityTests(unittest.TestCase):
    def test_version(self):
        for flags in ([], ['--json'], ['--details']):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cli.main(['version', *flags]), 0)
            if not flags:
                self.assertEqual(out.getvalue(), 'incfinder ' + __version__ + '\n')
            elif flags == ['--json']:
                self.assertEqual(json.loads(out.getvalue())['output_schema_version'], 4)
            else:
                self.assertIn('output_contract_sha256:', out.getvalue())

    def test_readonly_history(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'run_summary.json'
            value = {'run_id': 'a', 'version': __version__, 'output_schema_version': 3,
                     'started_utc': '2020-01-01T10:00:00Z', 'completed_utc': '2020-01-01T10:00:05Z'}
            raw = json.dumps(value)
            path.write_text(raw)
            details = identity.provenance(temp, {'run_id': 'a'})
            self.assertEqual(details['result_origin']['original_seconds'], 5)
            self.assertFalse(details['verification']['same_format'])
            self.assertIsNone(details['verification']['same_build'])
            self.assertEqual(path.read_text(), raw)
            with self.assertRaises(ValueError):
                identity.provenance(temp, {'summary_sha256': '0' * 64})
            with self.assertRaises(ValueError):
                identity.provenance(temp, {'run_id': 'b'})

    def test_same_version_is_insufficient(self):
        a = dict(identity.current(), installed_conda_sha256='a' * 64)
        b = dict(a, installed_conda_sha256='a' * 63 + 'b')
        self.assertFalse(identity.compare(a, b)['same_build'])
        self.assertTrue(identity.compare(a, a)['same_build'])
        self.assertIsNone(identity.compare(a, {})['same_build'])
        self.assertEqual(identity.compare(a, a)['acceptance'], 'requires independent target')
        with patch('sys.stderr', new=io.StringIO()) as log:
            identity.show_history('.', b, 0.05)
            for name in ('Operation UTC', 'Current software', 'Result origin', 'Verification'):
                self.assertIn(name, log.getvalue())

    def test_identity_opt_in(self):
        for command in ('results inspect', 'results verify', 'results recompute',
                        'weighted-recompute', 'report', 'lineage'):
            parser, _ = cli.build_parser(internal=True)
            argv = [*command.split(), 'saved']
            if command == 'report':
                argv += ['--output', 'new-report']
            self.assertFalse(parser.parse_args(argv).identity)
            self.assertTrue(parser.parse_args([*argv, '--identity']).identity)
