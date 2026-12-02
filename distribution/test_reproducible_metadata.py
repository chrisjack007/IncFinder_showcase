"""Check deterministic noarch metadata and portable Conda path provenance."""
import hashlib
import json
import runpy
import unittest

from build_native import ENGINE, public_record

normalize_metadata = runpy.run_path(str(ENGINE / "packaging/build_conda.py"))["normalize_metadata"]


class ReproducibleMetadataTests(unittest.TestCase):
    def test_prefix_entrypoint_is_unhashed_and_payload_identities_are_preserved(self):
        version = "0.5.0rc2.post5"
        record = f"site-packages/incfinder_ntv3_tsrf-{version}.dist-info/RECORD"
        outputs = []
        for original in ("first", "other"):
            data = f"../../../bin/incfinder,sha256={original},441\nsite-packages/example,sha256=fixed,5\n".encode()
            payload = {record: (None, data), "site-packages/example": (None, b"fixed")}
            info = {
                "info/index.json": (None, json.dumps({"name": "incfinder", "version": version, "build": "py_0",
                                                     "subdir": "noarch", "timestamp": len(original)}).encode()),
                "info/link.json": (None, b'{"noarch":{"type":"python","entry_points":["incfinder = ntv3_tsrf.cli:main"]}}'),
                "info/paths.json": (None, json.dumps({"paths": [{"_path": record,
                    "sha256": hashlib.sha256(data).hexdigest(), "size_in_bytes": len(data)}]}).encode()),
            }
            normalize_metadata(payload, info, version, 1740000000)
            cleaned = payload[record][1]
            self.assertEqual(cleaned, b"../../../bin/incfinder,,\nsite-packages/example,sha256=fixed,5\n")
            self.assertEqual(payload["site-packages/example"][1], b"fixed")
            self.assertEqual(json.loads(info["info/index.json"][1])["timestamp"], 1740000000000)
            path = json.loads(info["info/paths.json"][1])["paths"][0]
            self.assertEqual((path["sha256"], path["size_in_bytes"]), (hashlib.sha256(cleaned).hexdigest(), len(cleaned)))
            outputs.append((payload, info))
        self.assertEqual(*outputs)

    def test_portable_record_retains_original_file_hash(self):
        entry = {"_path": "lib/example.pc", "sha256": "archive", "sha256_in_prefix": "installed", "size_in_bytes": 55}
        record = {"name": "incfinder", "paths_data": {"paths_version": 1, "paths": [entry]}}
        public = json.loads(public_record(record, {}))
        self.assertEqual(public["paths_data"]["paths"][0],
                         {"_path": "lib/example.pc", "sha256": "archive", "size_in_bytes": 55})
        self.assertEqual(entry["sha256_in_prefix"], "installed")
