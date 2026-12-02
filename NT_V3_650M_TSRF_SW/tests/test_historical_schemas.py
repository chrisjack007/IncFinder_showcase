"""Compatibility with sanitized version-1 event and manifest samples from IncFinder 0.4.0."""

import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from incfinder import load_run_record
from ntv3_tsrf.artifact_manifest import MANIFEST, SEAL, _open_manifest


FIXTURES = Path(__file__).with_name('compatibility')


class HistoricalSchemaTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, INCFINDER_RUN_DIR=str(self.root)))
        self.sample = json.loads((FIXTURES / 'events-v1.json').read_bytes())
        self.run_id = self.sample['run_id']

    def database(self, *, version=1, bad_terminal=False):
        directory = self.root / self.run_id
        directory.mkdir()
        path = directory / 'run.sqlite3'
        db = sqlite3.connect(path)
        with db:
            db.execute(self.sample['event_table_sql'])
            db.execute(f'PRAGMA user_version = {version}')
            for row in self.sample['events']:
                seq, kind, event_version, key, recorded, payload = row
                if bad_terminal and seq == 2:
                    kind, key, payload = 'succeeded', 'test.premature', {'details': {}}
                db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?,?)',
                           (seq, self.run_id, self.sample['attempt_id'], kind, event_version,
                            key, recorded, json.dumps(payload)))
        db.close()
        return path

    def test_historical_event_projection_is_read_only_and_matches_the_saved_result(self):
        path = self.database(version=self.sample['database_version'])
        original = path.read_bytes()
        self.assertEqual(load_run_record(self.run_id), self.sample['expected_projection'])
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(list(path.parent.iterdir()), [path])

    def test_unknown_database_version_cannot_rewrite_the_journal(self):
        path = self.database(version=77)
        original = path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'Unsupported run event database version'):
            load_run_record(self.run_id)
        self.assertEqual(path.read_bytes(), original)

    def test_premature_success_cannot_create_a_successful_projection(self):
        path = self.database(bad_terminal=True)
        original = path.read_bytes()
        with self.assertRaisesRegex(ValueError, 'Completion requires a publication preparation event'):
            load_run_record(self.run_id)
        self.assertEqual(path.read_bytes(), original)
        self.assertFalse((path.parent / 'run.json').exists())

    def test_historical_manifest_dependency_graph_and_unknown_version(self):
        original = (FIXTURES / 'artifact-manifest-v1.json').read_bytes()
        manifest = json.loads(original)
        content_path = self.root / MANIFEST
        for version in (1, 77):
            with self.subTest(version=version):
                content = original if version == 1 else json.dumps({**manifest, 'schema_version': version}).encode()
                digest = hashlib.sha256(content).hexdigest()
                content_path.write_bytes(content)
                (self.root / SEAL).write_text(f'{digest}  {MANIFEST}\n', encoding='ascii', newline='\n')
                if version == 1:
                    restored, _ = _open_manifest(self.root, digest)
                    self.assertEqual(restored, manifest)
                    self.assertEqual(sum(e['role'] == 'input' for e in restored['artifacts']), 1)
                else:
                    with self.assertRaisesRegex(ValueError, 'Unsupported or malformed artifact manifest'):
                        _open_manifest(self.root, digest)
                self.assertEqual(content_path.read_bytes(), content)
