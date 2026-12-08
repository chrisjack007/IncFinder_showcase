"""Verify the first-install tutorial from an empty directory.

The static checks run everywhere.  The execution check needs Bash, curl with
``file://`` support, sha256sum and OpenSSH ``ssh-keygen -Y``; it runs on the
Linux CI/GX2 hosts.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from pages import ROOT, TAG, guide
from guide_reference import tutorial_steps

ENGINE_VERSION = json.loads((ROOT / "distribution/native_release.json").read_bytes())["engine_version"]
TARBALL = f"incfinder-{ENGINE_VERSION}-conda-linux-64.tar.gz"
SIGNED_ASSETS = {"allowed_signers", "SHA256SUMS", "SHA256SUMS.sig", "release.json", TARBALL}


def _download_script(lang):
    return tutorial_steps(guide(lang), TAG)["conda-download"][2]


def _downloaded_names(lang):
    script = _download_script(lang)
    match = re.search(r"for file in (.*?); do", script, re.DOTALL)
    if match is None:
        raise AssertionError("The download step has no file loop")
    return set(match.group(1).replace("\\\n", " ").split())


def _workflow_assets():
    text = (ROOT / "distribution/verify_release_installs.sh").read_text(encoding="utf-8")
    match = re.search(r"download\)(.*?)for name in \\\n(.*?); do", text, re.DOTALL)
    if match is None:
        raise AssertionError("The signed-install script has no download asset list")
    names = set()
    for token in match.group(2).replace("\\\n", " ").split():
        token = token.strip('"')
        names.add(token.replace("$version", ENGINE_VERSION))
    return names


class TutorialDownloadTests(unittest.TestCase):
    def test_both_languages_download_the_full_signed_set(self):
        for lang in ("en", "zh-CN"):
            with self.subTest(lang=lang):
                self.assertEqual(_downloaded_names(lang), SIGNED_ASSETS)
                self.assertIn("release.json", _downloaded_names(lang))

    def test_tutorial_and_signed_install_workflow_agree(self):
        self.assertEqual(_workflow_assets(), SIGNED_ASSETS)

    def test_weighted_example_uses_the_package_root(self):
        for lang in ("en", "zh-CN"):
            with self.subTest(lang=lang):
                script = tutorial_steps(guide(lang), TAG)["weighted-run"][2]
                match = re.search(r'incfinder predict "([^"]+)"', script)
                self.assertIsNotNone(match)
                self.assertEqual(match.group(1), "examples/sample.fasta")
                self.assertTrue((ROOT / "NT_V3_650M_TSRF_SW" / match.group(1)).is_file())

    def test_example_check_requires_two_rows_and_both_tables(self):
        for lang in ("en", "zh-CN"):
            with self.subTest(lang=lang):
                script = tutorial_steps(guide(lang), TAG)["conda-example"][2]
                self.assertIn("share/incfinder-launcher/tools/verify_gpu_example.py", script)
                script = (ROOT / "distribution/verify_gpu_example.py").read_text(encoding="utf-8")
                self.assertIn('run / "inc_label_predictions.csv"', script)
                self.assertIn('run / "inc_results.csv"', script)
                self.assertIn("len(rows) != len(results) or len(rows) != len(identifiers)", script)
                self.assertIn("inc_label_predictions.csv row IDs differ", script)
                self.assertIn("inc_results.csv row IDs differ", script)
                self.assertIn('"Result": result', script)
                self.assertIn('"final_status": final_status', script)
                self.assertIn('actual.dtype.kind != "f"', script)
                self.assertIn('actual.dtype.kind not in ("b", "i", "u")', script)
                self.assertIn("from ntv3_tsrf.common import ROOT, read_json", script)
                self.assertNotIn("assert ", script)

    def test_versioned_guides_switch_language_in_the_same_directory(self):
        for tag in (TAG, "v0.5.0rc2-linux.6"):
            english = (ROOT / "docs/guides" / tag / "README.md").read_text(encoding="utf-8")
            chinese = (ROOT / "docs/guides" / tag / "README.zh-CN.md").read_text(encoding="utf-8")
            self.assertIn("[简体中文](README.zh-CN.md)", english, tag)
            self.assertIn("[English](README.md)", chinese, tag)
            self.assertNotIn(f"blob/{tag}/README", english, tag)
            self.assertNotIn(f"blob/{tag}/README", chinese, tag)

    def test_install_step_changes_directory_once(self):
        for lang in ("en", "zh-CN"):
            with self.subTest(lang=lang):
                script = tutorial_steps(guide(lang), TAG)["conda-install"][2]
                self.assertEqual(script.count("cd "), 1)
                self.assertIn(f'cd "incfinder-{ENGINE_VERSION}"', script)
                self.assertIn("conda create --yes --prefix", script)
                self.assertIn("command -v incfinder", script)


@unittest.skipUnless(
    sys.platform.startswith("linux")
    and all(shutil.which(name) for name in ("bash", "curl", "sha256sum", "ssh-keygen", "tar")),
    "The empty-directory download check needs Bash, curl, tar, sha256sum and ssh-keygen -Y",
)
class EmptyDirectoryDownloadTests(unittest.TestCase):
    def _fake_release(self, directory):
        directory.mkdir()
        (directory / "release.json").write_text(
            json.dumps({"tag": TAG, "version": ENGINE_VERSION}) + "\n", encoding="utf-8"
        )
        (directory / "payload.txt").write_text("incfinder tutorial fixture\n", encoding="utf-8")
        subprocess.run(["tar", "-czf", str(directory / TARBALL), "-C", str(directory), "payload.txt"], check=True)
        key = directory / "signing-key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        public = key.with_suffix(".pub").read_text(encoding="ascii").strip()
        (directory / "allowed_signers").write_text(f"incfinder-release {public}\n", encoding="ascii")
        members = [TARBALL, "release.json", "allowed_signers"]
        sums = "".join(
            f"{hashlib.sha256((directory / name).read_bytes()).hexdigest()}  {name}\n" for name in members
        )
        (directory / "SHA256SUMS").write_text(sums, encoding="ascii")
        subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(key), "-n", "incfinder-release",
                        str(directory / "SHA256SUMS")], check=True, capture_output=True)
        return directory

    def test_download_block_passes_from_an_empty_directory(self):
        with tempfile.TemporaryDirectory(prefix="incfinder-tutorial-") as temporary:
            root = Path(temporary)
            home = root / "home"
            home.mkdir()
            release = self._fake_release(root / "release")
            script = _download_script("en").replace(
                "https://github.com/chrisjack007/IncFinder_showcase/releases/download/" + TAG,
                "file://" + release.as_posix(),
            )
            temporary_root = root / "tmp"
            temporary_root.mkdir()
            env = dict(os.environ, HOME=str(home), TMPDIR=str(temporary_root))
            result = subprocess.run(["bash", "-c", script], cwd=root, env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            work_dirs = list(temporary_root.glob("incfinder-en.*"))
            self.assertEqual(len(work_dirs), 1, result.stdout + result.stderr)
            downloaded = work_dirs[0] / "downloads"
            self.assertEqual({path.name for path in downloaded.iterdir()}, SIGNED_ASSETS)
            ok_lines = [line for line in result.stdout.splitlines() if line.endswith(": OK")]
            self.assertEqual(len(ok_lines), 3, result.stdout)
            self.assertIn('Good "incfinder-release" signature', result.stdout)


if __name__ == "__main__":
    unittest.main()
