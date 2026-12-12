"""External input checks for V1 results migrated to V2, using synthetic files."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ntv3_tsrf.common import read_json, sha256, write_json
from ntv3_tsrf.migration import migrate_v1_results
from ntv3_tsrf.output_metadata import verify_legacy_v2_results
from ntv3_tsrf.result_review import inspect_results, recompute_results, verify_results
from output_helpers import make_result


class MigratedInputTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        self.v1, self.v2 = base / 'v1', base / 'v2'
        make_result(self.v1, version='v1')
        self.input = base / 'relocated.txt'
        self.input.write_bytes(b'placeholder')
        self.identity = {'sha256': sha256(self.input), 'size_bytes': self.input.stat().st_size}

    def migrate(self, identity):
        path = self.v1 / 'run_summary.json'
        write_json(path, {**read_json(path), 'input': identity})
        migrate_v1_results(self.v1, self.v2)
        return self.v2 / 'run_summary.json'

    def test_migration_preserves_binding_and_requires_matching_external_input(self):
        path = self.migrate({**self.identity, 'path': 'unavailable.txt'})
        self.assertEqual(read_json(path)['input'], self.identity)
        inspected = inspect_results(self.v2)
        self.assertEqual(inspected['external_source'], 'unverified')
        self.assertEqual(inspected['required_external_checks']['recompute'], ['input'])
        with self.assertRaisesRegex(ValueError, 'External input unavailable'):
            recompute_results(self.v2)
        restricted = recompute_results(self.v2, restricted=True)
        self.assertEqual(restricted['scope'], 'restricted')
        self.assertEqual(restricted['unverified_references'], ['input'])
        receipt = recompute_results(self.v2, input_file=self.input)
        self.assertEqual(receipt['external_source'], 'verified')
        self.assertEqual(receipt['input_sha256'], self.identity['sha256'])
        self.input.write_bytes(b'x' * self.identity['size_bytes'])
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            recompute_results(self.v2, input_file=self.input, restricted=True)

    def test_old_migration_uses_the_retained_digest_without_rewriting_files(self):
        path = self.migrate({'sha256': self.identity['sha256']})
        summary = read_json(path)
        summary.pop('input', None)
        write_json(path, summary)
        before = sha256(path)
        with self.assertRaisesRegex(ValueError, 'External input unavailable'):
            verify_results(self.v2)
        receipt = recompute_results(self.v2, input_file=self.input)
        self.assertEqual(receipt['external_source'], 'verified')
        self.assertEqual(receipt['input_sha256'], self.identity['sha256'])
        self.assertEqual(sha256(path), before)

    def test_top_level_digest_or_size_cannot_override_the_retained_original(self):
        path = self.migrate(self.identity)
        summary = read_json(path)
        for change in ({'sha256': '0' * 64}, {'size_bytes': 999}):
            with self.subTest(change=change):
                write_json(path, {**summary, 'input': {**self.identity, **change}})
                with self.assertRaisesRegex(ValueError, 'conflicts with the V1 snapshot'):
                    verify_legacy_v2_results(self.v2)

    def test_no_recorded_digest_cannot_be_replaced_by_a_new_declaration(self):
        migrate_v1_results(self.v1, self.v2)
        self.assertEqual(inspect_results(self.v2)['external_source'], 'not_recorded')
        with self.assertRaisesRegex(ValueError, 'No historical input digest'):
            verify_results(self.v2, input_file=self.input)
        path = self.v2 / 'run_summary.json'
        write_json(path, {**read_json(path), 'input': self.identity})
        with self.assertRaisesRegex(ValueError, 'conflicts with the V1 snapshot'):
            verify_results(self.v2, input_file=self.input)
