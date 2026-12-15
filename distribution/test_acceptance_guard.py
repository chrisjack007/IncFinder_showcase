"""Check the external pin before touching any workspace program."""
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
