"""Validate the per-tag archive index and manifests against the committed snapshot."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import versions

ROOT = Path(__file__).resolve().parents[1]


class VersionArchiveTests(unittest.TestCase):
    def test_current_version_matches_the_release_and_every_other_tag_has_an_archive_entry(self):
        data, tags = versions.load()
        self.assertEqual(versions.CURRENT, json.loads((ROOT / "distribution/native_release.json").read_bytes())["homepage_tag"])
        self.assertIn(versions.CURRENT, data)
        self.assertFalse(data[versions.CURRENT]["prerelease"])
        self.assertEqual(len(tags), len(data))
        for tag in tags:
            if tag == versions.CURRENT:
                continue
            self.assertTrue((ROOT / "docs/archive" / tag / "MANIFEST.md").is_file(), tag)
            self.assertTrue((ROOT / "docs/archive" / tag / "MANIFEST.zh-CN.md").is_file(), tag)
            code_ref = data[tag].get("code_ref", "archive/" + tag)
            self.assertIn("/tree/" + code_ref + ")", (ROOT / "docs/versions.md").read_text(encoding="utf-8"))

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
                        ref = data[tag]["guides"]["ref"]
                        self.assertIn(f"/blob/{ref}/", target, (tag, lang, target))
                        continue
                    resolved = (ROOT / "docs/archive" / tag / target).resolve()
                    self.assertTrue(resolved.is_file(), (tag, lang, target))

    def test_every_release_declares_guide_provenance(self):
        data, _ = versions.load()
        for tag, entry in data.items():
            guides = entry.get("guides")
            self.assertIsInstance(guides, dict, tag)
            self.assertIn(guides.get("status"), ("main", "archive", "tag"), tag)
            self.assertTrue(guides.get("files"), tag)
            if guides["status"] == "main":
                self.assertEqual(guides["ref"], "main", tag)
            elif guides["status"] == "tag":
                self.assertEqual(guides["ref"], tag)
            else:
                self.assertEqual(guides["ref"], f"archive/{tag}", tag)
        self.assertIn("docs/guides/v0.5.0rc2-linux.5/README.zh-CN.md",
                      data["v0.5.0rc2-linux.5"]["guides"]["files"])

    def test_public_installation_paths_match_the_registered_release(self):
        tag = versions.CURRENT
        entry = versions.load()[0][tag]
        channel = ROOT / "channels" / tag
        manifest = json.loads((channel / "channel-manifest.json").read_bytes())
        self.assertEqual((manifest["tag"], manifest["commit"], manifest["tree"]),
                         (tag, entry["commit"], entry["tree"]))
        bundle = next(a for a in entry["assets"] if a["name"].endswith("-conda-linux-64.tar.gz"))
        self.assertEqual(bundle["digest"], "sha256:" + manifest["source_archive_sha256"])
        files = {p.relative_to(channel).as_posix() for p in channel.rglob("*") if p.is_file()}
        self.assertEqual(files, set(manifest["files"]) | {"channel-manifest.json"})
        for name, digest in manifest["files"].items():
            self.assertEqual(hashlib.sha256((channel / name).read_bytes()).hexdigest(), digest, name)
        records = json.loads((channel / "noarch/repodata.json").read_bytes())["packages.conda"]
        filename, = [n for n, row in records.items() if row["name"] == "incfinder"]
        record = records[filename]
        self.assertEqual(record["version"], entry["engine_version"])
        self.assertEqual(record["sha256"], manifest["engine_sha256"])
        self.assertEqual(manifest["files"]["noarch/" + filename], record["sha256"])
        public = "https://chrisjack007.github.io/IncFinder_showcase/channels/" + tag
        for lock in ("linux-64.lock", "linux-64-py311.lock"):
            lines = (channel / lock).read_text(encoding="utf-8").splitlines()
            self.assertIn("@EXPLICIT", lines)
            self.assertEqual(lines[-1], f"{public}/noarch/{filename}#{record['sha256']}")
            self.assertEqual(sum(line.startswith(public + "/") for line in lines), 1)
        guide = ROOT / "docs/guides" / tag
        self.assertEqual(hashlib.sha256((guide / "cli.md").read_bytes()).hexdigest(), entry["guides"]["cli_sha256"])
        for lang, home in (("en", "README.md"), ("zh-CN", "README.zh-CN.md")):
            native = tag == "v0.5.0rc2-linux.21"
            install = ("02_setup.md" if lang == "en" else "02_内置脚本.md") if native else f"install.{lang}.md"
            for path in (ROOT / home, guide / home, ROOT / "index.html"):
                self.assertIn(install, path.read_text(encoding="utf-8"), path)
            doc = (guide / install).read_text(encoding="utf-8")
            if native:
                self.assertIn("bash prepare-release.sh --output release", doc)
                self.assertIn("bash release/incfinder-" + entry["engine_version"] + "/tutorial.sh setup", doc)
                self.assertIn("source ./tutorial.sh", doc)
                doc = (ROOT / ("docs/versions.md" if lang == "en" else "docs/versions.zh-CN.md")).read_text(encoding="utf-8")
            self.assertIn("conda create", doc)
            self.assertIn("conda install", doc)
            self.assertIn(public + "/linux-64.lock", doc)
            self.assertIn(public + "/linux-64-py311.lock", doc)


    def test_rendered_archive_is_committed(self):
        result = subprocess.run([sys.executable, "-B", "distribution/versions.py"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
