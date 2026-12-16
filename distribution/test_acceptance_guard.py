"""Check the external pin before touching any workspace program."""
from contextlib import redirect_stdout
import io
import json
import tempfile
import unittest
from pathlib import Path

import acceptance_guard as guard


class ExternalTargetTests(unittest.TestCase):
    def test_other_inventory_is_self_consistent(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            file = root / 'member'
            file.write_text('old')
            listing = root / 'CANDIDATE.sha256'
            listing.write_text(guard.digest(file) + '  member\n')
            pin = guard.digest(listing)
            self.assertEqual(guard.inventory(root, pin)['member'], guard.digest(file))
            with self.assertRaisesRegex(ValueError, 'Independent'):
                guard.inventory(root, 'b' * 64)
            file.write_text('modified')
            with self.assertRaisesRegex(ValueError, 'member'):
                guard.inventory(root, pin)
            for invalid in ('../member', '/member'):
                with self.assertRaises(ValueError):
                    guard.regular(root, invalid)

    def test_revoked_or_expired_record(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'current.json'
            t = dict(state='retired', signed=False, updated='2001-01-01T00:00:00+00:00',
                     expires='2001-02-01T00:00:00+00:00', guide='guide', id='test')
            path.write_text(json.dumps(t))
            old = guard.digest(path)
            with self.assertRaisesRegex(ValueError, 'Handoff state'):
                guard.target_record(path, old)
            t['state'] = 'current'
            path.write_text(json.dumps(t))
            with self.assertRaisesRegex(ValueError, 'Target SHA'):
                guard.target_record(path, old)
            with self.assertRaisesRegex(ValueError, 'validity'):
                guard.target_record(path, guard.digest(path))

    def test_summary_for_first_use_reconnect_and_diagnostics(self):
        t = dict(host='test', version='1.2', output_schema_version=4,
                 id='candidate', tag='tag', source_sha='1' * 40, inventory='2' * 64,
                 archive='3' * 64, installed_conda_sha256='4' * 64,
                 guide='guide', updated='start', expires='end')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = io.StringIO()
            with redirect_stdout(out):
                guard.display(t, root, '0A', 'start')
                (root / 'env').mkdir()
                guard.display(t, root, '0A', 'start')
                guard.display(t, root, '0B', 'active')
            self.assertIn('tutorial.sh setup --reuse', out.getvalue())
            self.assertIn('source ./tutorial.sh', out.getvalue())
            self.assertIn('bash ./tutorial.sh check', out.getvalue())
            self.assertNotIn(t['source_sha'], out.getvalue())
            out = io.StringIO()
            with redirect_stdout(out):
                guard.display(t, root, '0A', 'quiet')
                self.assertEqual('', out.getvalue())
                guard.display(t, root, '0A', 'details')
            for field in ('source_sha', 'archive', 'installed_conda_sha256', 'inventory'):
                self.assertIn(t[field], out.getvalue())
            with self.assertRaises(ValueError):
                guard.display(t, root, '0A', 'active')
