"""Check deterministic noarch metadata and portable Conda path provenance."""
import hashlib
import importlib.util
import io
import json
import runpy
import tarfile
import unittest

from build_native import ENGINE, public_record

normalizer = runpy.run_path(str(ENGINE / "packaging/build_conda.py"))
normalize_metadata = normalizer["normalize_metadata"]


class ReproducibleMetadataTests(unittest.TestCase):
    def test_prefix_entrypoint_is_unhashed_and_payload_identities_are_preserved(self):
        version = "0.5.0rc2.post5"
        record = f"site-packages/incfinder_ntv3_tsrf-{version}.dist-info/RECORD"
        outputs = []
        for original in ("first", "other"):
            data = f"../../../bin/incfinder,sha256={original},441\nsite-packages/example,sha256=fixed,5\n".encode()
            payload = {record: (None, data), "site-packages/example": (None, b"fixed")}
            info = {
                "info/about.json": (None, json.dumps({"summary": "Example", "license": "MIT", "home": "https://example.org",
                    "extra": {"research": True}, "channels": [original], "root_pkgs": [original],
                    "env_vars": {"BUILD": original}, "conda_version": original, "conda_build_version": original}).encode()),
                "info/index.json": (None, json.dumps({"name": "incfinder", "version": version, "build": "py_0",
                                                     "subdir": "noarch", "timestamp": len(original)}).encode()),
                "info/link.json": (None, b'{"noarch":{"type":"python","entry_points":["incfinder = ntv3_tsrf.cli:main"]}}'),
                "info/paths.json": (None, json.dumps({"paths": [{"_path": record,
                    "sha256": hashlib.sha256(data).hexdigest(), "size_in_bytes": len(data)}]}).encode()),
            }
            normalize_metadata(payload, info, version, 1740000000)
            self.assertEqual(json.loads(info["info/about.json"][1]), {
                "summary": "Example", "license": "MIT", "home": "https://example.org", "extra": {"research": True},
            })
            cleaned = payload[record][1]
            self.assertEqual(cleaned, b"../../../bin/incfinder,,\nsite-packages/example,sha256=fixed,5\n")
            self.assertEqual(payload["site-packages/example"][1], b"fixed")
            self.assertEqual(json.loads(info["info/index.json"][1])["timestamp"], 1740000000000)
            path = json.loads(info["info/paths.json"][1])["paths"][0]
            self.assertEqual((path["sha256"], path["size_in_bytes"]), (hashlib.sha256(cleaned).hexdigest(), len(cleaned)))
            outputs.append((payload, info))
        self.assertEqual(*outputs)

    @unittest.skipUnless(importlib.util.find_spec("zstandard"), "requires the Conda packaging environment")
    def test_info_permissions_are_independent_of_umask_and_payload_modes_are_preserved(self):
        import zstandard

        def component(mode, metadata):
            files = {}
            for name, bits in [("record", mode), ("script", mode | 0o100)]:
                member = tarfile.TarInfo(name)
                member.mode = bits
                files[name] = (member, b"content")
            return normalizer["write_component"](files, metadata=metadata)

        canonical = component(0o600, True)
        self.assertEqual(canonical, component(0o644, True))
        self.assertEqual(canonical, component(0o664, True))
        with zstandard.ZstdDecompressor().stream_reader(io.BytesIO(canonical)) as stream:
            with tarfile.open(fileobj=stream, mode="r|") as archive:
                self.assertEqual([(m.name, m.mode) for m in archive], [("record", 0o644), ("script", 0o755)])
        self.assertNotEqual(component(0o644, False), component(0o664, False))

    def test_conda_host_uses_the_release_lock(self):
        recipe = (ENGINE / "packaging/conda/meta.yaml").read_text(encoding="utf-8")
        host = recipe.split("  host:\n", 1)[1].split("  run:\n", 1)[0]
        specs = [line.strip()[2:].split() for line in host.splitlines() if line.strip().startswith("- ")]
        self.assertEqual({spec[0] for spec in specs}, {"python", "pip", "setuptools", "wheel"})
        lock = (ENGINE / "environments/linux-64.lock").read_text(encoding="utf-8")
        locked_files = {url.split("#", 1)[0].rsplit("/", 1)[-1] for url in lock.splitlines()}
        for name, version, build in specs:
            self.assertIn(f"{name}-{version}-{build}.conda", locked_files)

    def test_portable_record_retains_original_file_hash(self):
        entry = {"_path": "lib/example.pc", "sha256": "archive", "sha256_in_prefix": "installed", "size_in_bytes": 55}
        record = {"name": "incfinder", "paths_data": {"paths_version": 1, "paths": [entry]}}
        public = json.loads(public_record(record, {}))
        self.assertEqual(public["paths_data"]["paths"][0],
                         {"_path": "lib/example.pc", "sha256": "archive", "size_in_bytes": 55})
        self.assertEqual(entry["sha256_in_prefix"], "installed")
