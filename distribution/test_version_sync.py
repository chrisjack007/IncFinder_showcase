"""Protect the identity of the native launcher, Python package and Conda release."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from sync_versions import ROOT, synchronize


class NativeVersionTests(unittest.TestCase):
    def test_standalone_declarations_match_and_drift_is_detected(self):
        self.assertEqual(synchronize(ROOT), [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path in ("distribution/native_release.json", "launcher/incfinder-start",
                         "NT_V3_650M_TSRF_SW/pyproject.toml", "NT_V3_650M_TSRF_SW/ntv3_tsrf/__init__.py",
                         "NT_V3_650M_TSRF_SW/packaging/conda/meta.yaml", "NT_V3_650M_TSRF_SW/install.sh"):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            data = root / "distribution/native_release.json"
            release = json.loads(data.read_bytes())
            release["reference_sha256"] = "0" * 64
            data.write_text(json.dumps(release), encoding="utf-8")
            self.assertEqual(synchronize(root), ["launcher/incfinder-start"])
            self.assertEqual(synchronize(root, write=True), ["launcher/incfinder-start"])
            self.assertEqual(synchronize(root), [])

            # A Conda-only candidate moves the engine independently of its archived launcher.
            launcher = root / "launcher/incfinder-start"
            before = launcher.read_bytes()
            release["tag"] = "v0.5.0rc2-linux.999"
            release["engine_version"] = "0.5.0rc2.post999"
            data.write_text(json.dumps(release), encoding="utf-8")
            expected = {
                "NT_V3_650M_TSRF_SW/pyproject.toml", "NT_V3_650M_TSRF_SW/ntv3_tsrf/__init__.py",
                "NT_V3_650M_TSRF_SW/packaging/conda/meta.yaml", "NT_V3_650M_TSRF_SW/install.sh",
            }
            self.assertEqual(set(synchronize(root, write=True)), expected)
            self.assertEqual(launcher.read_bytes(), before)
            for relative in expected:
                with self.subTest(relative=relative):
                    self.assertIn(release["engine_version"], (root / relative).read_text(encoding="utf-8"))
            self.assertEqual(synchronize(root), [])
