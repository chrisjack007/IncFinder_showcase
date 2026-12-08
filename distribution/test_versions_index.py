"""Validate the per-tag archive index and manifests against the committed snapshot."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

import versions

ROOT = Path(__file__).resolve().parents[1]


class VersionArchiveTests(unittest.TestCase):
    def test_current_version_is_linux13_and_every_other_tag_has_an_archive_entry(self):
        data, tags = versions.load()
        self.assertEqual(versions.CURRENT, "v0.5.0rc2-linux.13")
        self.assertIn(versions.CURRENT, data)
        self.assertFalse(data[versions.CURRENT]["prerelease"])
        self.assertEqual(len(tags), len(data))
        for tag in tags:
            if tag == versions.CURRENT:
                continue
            self.assertTrue((ROOT / "docs/archive" / tag / "MANIFEST.md").is_file(), tag)
            self.assertTrue((ROOT / "docs/archive" / tag / "MANIFEST.zh-CN.md").is_file(), tag)
            self.assertIn(f"archive/{tag}", (ROOT / "docs/versions.md").read_text(encoding="utf-8"))

    def test_asset_digests_are_sha256_and_sizes_are_positive(self):
        data, _ = versions.load()
        for tag, entry in data.items():
            for asset in entry.get("assets", []):
                self.assertGreater(asset["size"], 0, (tag, asset["name"]))
                self.assertRegex(asset["digest"], r"^sha256:[0-9a-f]{64}$", (tag, asset["name"]))

    def test_manifest_guide_links_resolve(self):
        data, _ = versions.load()
        for tag in data:
            for lang in ("en", "zh-CN"):
                for link in versions.guide_links(tag, lang, data[tag]):
                    target = link.split("](", 1)[1].rstrip(")")
                    if target.startswith("https://"):
                        self.assertIn(f"/blob/archive/{tag}/", target, (tag, lang, target))
                        continue
                    resolved = (ROOT / "docs/archive" / tag / target).resolve()
                    self.assertTrue(resolved.is_file(), (tag, lang, target))

    def test_every_release_declares_guide_provenance(self):
        data, _ = versions.load()
        for tag, entry in data.items():
            guides = entry.get("guides")
            self.assertIsInstance(guides, dict, tag)
            self.assertIn(guides.get("status"), ("main", "archive"), tag)
            self.assertTrue(guides.get("files"), tag)
            if guides["status"] == "main":
                self.assertEqual(guides["ref"], "main", tag)
            else:
                self.assertEqual(guides["ref"], f"archive/{tag}", tag)
        self.assertIn("docs/guides/v0.5.0rc2-linux.5/README.zh-CN.md",
                      data["v0.5.0rc2-linux.5"]["guides"]["files"])

    def test_rendered_archive_is_committed(self):
        result = subprocess.run([sys.executable, "-B", "distribution/versions.py"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()





