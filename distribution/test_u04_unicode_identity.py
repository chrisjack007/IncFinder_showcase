"""Exercise ordered record metadata with text labels and opaque content digests."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class UnicodeIdentityTests(unittest.TestCase):
    def test_distinct_names_for_identical_content_survive_index_and_json(self):
        engine = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
        with patch.object(sys, "path", [str(engine), *sys.path]):
            from ntv3_tsrf import feature_metadata, record_index

        root = Path(self.enterContext(TemporaryDirectory()))
        target = root / "identities.json"
        names = ["\u8bb0\u5f55-\u03b2", "item-2", "\u522b\u540d-\u03b1"]
        contents = ["same text", "other", "same text"]
        expected = [
            {
                "row_index": index,
                "record_id": name,
                "header": f'{name} "\u8bf4\u660e" {index}',
                "length_bp": len(text),
                "input_format": "placeholder",
                "sequence_sha256": sha256(text.encode()).hexdigest(),
            }
            for index, (name, text) in enumerate(zip(names, contents, strict=True))
        ]
        # Only replace the source reader. The real SQLite index restores input order.
        rows = [(*row.values(), row["length_bp"], "") for row in reversed(expected)]
        with patch.object(record_index, "_rows", return_value=rows):
            with record_index.indexed_records(None, temp_dir=root) as records:
                feature_metadata.write_feature_metadata(target, {"schema": 1}, records.identities())
        saved = json.loads(target.read_text(encoding="utf-8"))["records"]
        self.assertEqual(saved, expected)
        info, count, digest = feature_metadata.read_feature_metadata(target)
        self.assertEqual((info, count), ({"schema": 1}, 3))
        self.assertEqual(digest, record_index.identity_digest(expected))
        self.assertNotEqual(digest, record_index.identity_digest(reversed(expected)))

        # Duplicate contents are allowed, duplicate identifiers are not.
        rows[0] = (2, names[0], names[0] + " alias", *rows[0][3:])
        with patch.object(record_index, "_rows", return_value=rows):
            with self.assertRaisesRegex(ValueError, "Duplicate sequence ID"):
                with record_index.indexed_records(None, temp_dir=root):
                    self.fail("ambiguous identifier was accepted")
