"""Verify the first-install tutorial from an empty directory.

The static checks run everywhere.  The execution check needs Bash, curl with
``file://`` support, sha256sum and OpenSSH ``ssh-keygen -Y``; it runs on the
Linux CI/GX2 hosts.
"""

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from zipfile import ZipFile

from pages import ROOT, TAG, NATIVE_DOCS, guide
from guide_reference import tutorial_steps

ENGINE_VERSION = json.loads((ROOT / "distribution/native_release.json").read_bytes())["engine_version"]
TARBALL = f"incfinder-{ENGINE_VERSION}-conda-linux-64.tar.gz"
SIGNED_ASSETS = {"allowed_signers", "SHA256SUMS", "SHA256SUMS.sig", "release.json", TARBALL}


GUIDES = ROOT / "docs/guides" / TAG
SIGNER = json.loads((ROOT / "distribution/native_release.json").read_bytes())["allowed_signers_sha256"]
PUBLISH = f"https://github.com/chrisjack007/IncFinder_showcase/releases/download/{TAG}"
HELPER = f"https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/{TAG}/docs/guides/{TAG}/prepare-release.sh"


def _steps(lang):
    text = (GUIDES / NATIVE_DOCS[lang][1]).read_text(encoding="utf-8")
    commands = re.findall(r"```bash\n(.*?)\n```", text, re.S)
    return commands[:2]


def _downloaded_names(lang):
    fetch, prepare = _steps(lang)
    if HELPER not in fetch or prepare != "bash prepare-release.sh --output release":
        raise AssertionError("Wrong release helper or workspace")
    script = (GUIDES / "prepare-release.sh").read_text(encoding="utf-8")
    assets = re.search(r"for asset in (.*?); do", script)[1].replace('"$archive"', TARBALL)
    return set(assets.split())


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


class TutorialCheckTests(unittest.TestCase):
    """Exercise the real check entry point without a GPU, network or model download."""

    def exercise(self, downloaded, reused, *, cached, fail=None):
        transfer = {"downloaded_bytes": downloaded, "verified_model_reused_bytes": reused}
        model = {"status": "PASS", "manifest_sha256": "a" * 64}
        trace = []

        def run(command, *, stdout, stderr, text):
            self.assertEqual(command[1:4], ["-I", "-m", "ntv3_tsrf.maintenance"])
            action = command[4] if command[4] != "models" else command[5]
            trace.append(action)
            if action == fail:
                return subprocess.CompletedProcess(command, 2, "", "check failed\n")
            result = {"status": "PASS"}
            progress = ""
            if action == "install":
                result.update(models=model, transfer_summary=transfer)
                if stderr == subprocess.PIPE:
                    progress = "progress\n"
                else:
                    print("progress", file=sys.stderr)
            return subprocess.CompletedProcess(command, 0, json.dumps(result), progress)

        out, err = io.StringIO(), io.StringIO()
        cuda = mock.Mock()
        cuda.is_available.return_value = True
        cuda.get_device_name.return_value = "Tesla V100-SXM2-16GB"
        with (tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp),
              mock.patch.dict(sys.modules, {"torch": mock.Mock(cuda=cuda)}),
              mock.patch.dict(os.environ, INCFINDER_MODEL_DIR=tmp, INCFINDER_TUTORIAL_ROOT=""),
              mock.patch.object(sys, "argv", ["tutorial.py", "check"]),
              mock.patch.object(subprocess, "run", run),
              contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
            Path("run-records").mkdir()
            if cached:
                Path(".tutorial-cache").touch()
            try:
                tutorial = runpy.run_path(str(GUIDES / "tutorial.py"))
                tutorial["check"](download=not cached)
            except ValueError as error:
                self.assertEqual(list(Path("run-records").iterdir()), [])
                return str(error)
            except SystemExit as error:
                self.assertEqual(error.code, 2)
                self.assertEqual(out.getvalue(), "")
                self.assertEqual(list(Path("run-records").iterdir()), [])
                return err.getvalue()
            self.assertEqual(trace, (["verify"] if cached else []) + ["install", "doctor"])
            self.assertEqual(err.getvalue(), "" if cached else "progress\n")
            receipt, = Path("run-records").glob("self-check-*.json")
            report = json.loads(receipt.read_bytes())
            self.assertEqual(report["transfer_summary"], transfer)
            self.assertEqual(report["model_manifest_sha256"], model["manifest_sha256"])
        return out.getvalue()

    def test_check_summaries_match_both_quickstarts(self):
        for cached in (True, False):
            total = 27_355_546_503
            summary = self.exercise(0 if cached else total, total if cached else 0, cached=cached)
            self.assertEqual(len(summary.splitlines()), 5)
            self.assertTrue(summary.endswith("IncFinder self-check: PASS\n"))
            displayed = (f"incfinder {ENGINE_VERSION}\n" if cached else "") + summary
            for lang in ("zh-CN", "en"):
                setup = (GUIDES / NATIVE_DOCS[lang][1]).read_text(encoding="utf-8")
                for markdown in (setup, guide(lang)):
                    self.assertIn("```text\n" + displayed + "```", markdown)

    def test_both_quickstarts_distinguish_missing_and_blank_fragment_labels(self):
        expected = [
            ["demo_10001", "weighted", "predicted", "0", "", "", ""],
            ["demo_120", "weighted", "skipped_below_minimum", "NA", "NA", "", "below_minimum_length"],
            ["demo_11000_tailN", "weighted", "incomplete", "NA", "NA", "NA", "full_length_incomplete"],
            ["demo_10001_copy", "weighted", "predicted_duplicate", "0", "", "", ""],
        ]
        for lang in ("zh-CN", "en"):
            with self.subTest(lang=lang):
                text = (GUIDES / NATIVE_DOCS[lang][2]).read_text(encoding="utf-8")
                view = text.split("record_id | length_mode | status | predicted_label_count", 1)[1].split("```", 1)[0]
                rows = [line for line in view.splitlines() if line.startswith("demo_")]
                self.assertEqual([[cell.strip() for cell in row.split("|")] for row in rows], expected)

    def test_repeat_input_checks_bytes_and_preserves_user_edits(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            ns = runpy.run_path(str(GUIDES / "tutorial.py"))
            pkg = Path("fixture")
            (pkg / "examples").mkdir(parents=True)
            (pkg / "examples/sample.fasta").write_bytes(b"sample")
            (pkg / "docs/guides" / TAG / "examples/tutorial").mkdir(parents=True)
            fixed = pkg / "docs/guides" / TAG / "examples/tutorial/02_lengths.fasta"
            fixed.write_bytes(b"placeholder")
            ns["record_setup"].__globals__.update(PKG=pkg, workspace_identity=lambda *_: {})
            Path("inputs").mkdir()
            target = ns["INPUT"]
            with contextlib.redirect_stdout(io.StringIO()) as log:
                ns["record_setup"]("linux-64.lock", "1")
                self.assertEqual(target.read_bytes(), fixed.read_bytes())
                original = target.stat().st_mtime_ns
                with self.assertRaises(FileExistsError):
                    ns["record_setup"]("linux-64.lock", "1")
                self.assertEqual(target.stat().st_mtime_ns, original)
                self.assertIn("Kept existing:", log.getvalue())
                target.write_bytes(b"keep my file")
                with self.assertRaises(FileExistsError):
                    ns["record_setup"]("linux-64.lock", "1")
                self.assertEqual(target.read_bytes(), b"keep my file")

    def test_check_preserves_failures_and_rejects_unexpected_downloads(self):
        for action in ("verify", "install", "doctor"):
            with self.subTest(action=action):
                self.assertIn("check failed", self.exercise(0, 100, cached=True, fail=action))
        self.assertIn("Unexpected download.", self.exercise(1, 100, cached=True))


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
                self.assertIn("--input inputs/02_lengths.fasta", script)
                self.assertTrue((GUIDES.parent / "v0.5.0rc2-linux.20/examples/tutorial/02_lengths.fasta").is_file())
                self.assertTrue((ROOT / "NT_V3_650M_TSRF_SW/examples/sample.fasta").is_file())
                self.assertEqual(tutorial_steps(guide(lang), TAG)["prepare-input"][2],
                                 "ls -1 inputs/")

    def test_example_check_requires_two_rows_and_both_tables(self):
        for lang in ("en", "zh-CN"):
            with self.subTest(lang=lang):
                direct = (GUIDES / NATIVE_DOCS[lang][0]).read_text(encoding="utf-8")
                self.assertIn("--input inputs/sample.fasta", direct)
                self.assertIn("--length-mode direct", direct)
                self.assertIn('workbook["Sequence_results"]', direct)
                self.assertIn("zip(rows, sheet, strict=True)", direct)
                script = (ROOT / "distribution/verify_gpu_example.py").read_text(encoding="utf-8")
                self.assertIn('member(run, "inc_label_predictions.csv")', script)
                self.assertIn('member(run, "inc_results.csv")', script)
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

    def test_install_step_uses_the_checked_workspace(self):
        for lang in ("en", "zh-CN"):
            with self.subTest(lang=lang):
                script = tutorial_steps(guide(lang), TAG)["conda-install"][2]
                self.assertEqual(script, f"bash release/incfinder-{ENGINE_VERSION}/tutorial.sh setup")
                helper = (GUIDES / "tutorial.sh").read_text(encoding="utf-8")
                self.assertIn('conda create --yes --prefix "$PWD/env"', helper)
                isolate = helper.index('CONDA_PKGS_DIRS="$PWD/env/.incfinder-pkgs"')
                self.assertLess(helper.index("conda create --yes"), isolate)
                self.assertLess(isolate, helper.index('bash "$pkg/install.sh" --check'))
                self.assertIn('bash "$pkg/install.sh"', helper)
                self.assertIn('"$pkg/tutorial.py" record-setup "$lock" "$reuse"', helper)
                self.assertIn('"$pkg/tutorial.py" verify-setup "$lock" "$reuse"', helper)
                self.assertIn('bash tutorial.sh verify-setup || return 2', helper)


@unittest.skipUnless(
    sys.platform.startswith("linux")
    and all(shutil.which(name) for name in ("bash", "curl", "sha256sum", "ssh-keygen", "tar")),
    "The empty-directory download check needs Bash, curl, tar, sha256sum and ssh-keygen -Y",
)
class EmptyDirectoryDownloadTests(unittest.TestCase):
    def _fake_release(self, directory, fault):
        directory.mkdir()
        data = {"tag": "wrong" if fault == "tag" else TAG, "version": ENGINE_VERSION}
        (directory / "release.json").write_text(json.dumps(data) + "\n", encoding="utf-8")
        package = directory / f"incfinder-{ENGINE_VERSION}"
        (package / "docs/guides" / TAG).mkdir(parents=True)
        for member in ["tutorial.sh", "tutorial.py", f"docs/guides/{TAG}/01_原生命令.md"]:
            shutil.copyfile(GUIDES / Path(member).name, package / member)
        subprocess.run(["tar", "-czf", str(directory / TARBALL), "-C", str(directory),
                        package.name], check=True)
        key = directory / "temporary-test-key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
        public = key.with_suffix(".pub").read_text(encoding="ascii").strip()
        (directory / "allowed_signers").write_text(f"incfinder-release {public}\n", encoding="ascii")
        members = sorted([TARBALL, "release.json", "allowed_signers"])
        if fault == "list":
            members.append("release.json")
        sums = "".join(
            f"{hashlib.sha256((directory / name).read_bytes()).hexdigest()}  {name}\n" for name in members
        )
        (directory / "SHA256SUMS").write_text(sums, encoding="ascii")
        subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(key), "-n", "incfinder-release",
                        str(directory / "SHA256SUMS")], check=True, capture_output=True)
        pin = hashlib.sha256((directory / "allowed_signers").read_bytes()).hexdigest()
        if fault == "signer":
            pin = "0" * 64
        if fault == "signature":
            (directory / "SHA256SUMS.sig").write_text("bad signature")
        if fault == "digest":
            (directory / TARBALL).write_bytes(b"truncated")
        if fault == "missing":
            (directory / TARBALL).unlink()
        return pin

    def _exercise(self, fault):
        with tempfile.TemporaryDirectory(prefix="incfinder-tutorial-") as temporary:
            root = Path(temporary)
            release = root / "assets"
            pin = self._fake_release(release, fault)
            script = GUIDES / "prepare-release.sh"
            helper = root / script.name
            helper.write_text(script.read_text().replace(SIGNER, pin).replace(
                PUBLISH.replace(TAG, "$tag"), release.as_uri()), encoding="utf-8")
            member = Path("docs/guides") / TAG / helper.name
            for lang in ("en", "zh-CN"):
                steps = tutorial_steps(guide(lang), TAG)
                for route in ("setup-guide", "homepage-git", "homepage-zip"):
                    with self.subTest(lang=lang, route=route, fault=fault):
                        work = root / (lang + route)
                        work.mkdir()
                        if route == "setup-guide":
                            commands = _steps(lang)
                        else:
                            # Supply the source locally. Both routes then exercise the
                            # published copy and verification commands unchanged.
                            if route == "homepage-git":
                                target = work / "source" / member
                                target.parent.mkdir(parents=True)
                                shutil.copyfile(helper, target)
                            else:
                                with ZipFile(work / "IncFinder.zip", "w") as archive:
                                    archive.write(helper, f"IncFinder_showcase-{TAG[1:]}/{member.as_posix()}")
                                subprocess.run(["bash", "-eo", "pipefail", "-c", steps["unzip"][2]],
                                               cwd=work, capture_output=True, text=True, check=True, timeout=45)
                            commands = [steps[k][2] for k in ("helper", "conda-download")]
                        script_text = "\n".join(commands).replace(PUBLISH, release.as_uri())
                        script_text = script_text.replace(HELPER, helper.as_uri()).replace(SIGNER, pin)
                        script_text = script_text.replace(hashlib.sha256(script.read_bytes()).hexdigest(),
                                                          hashlib.sha256(helper.read_bytes()).hexdigest())
                        self.assertNotIn("https://", script_text)
                        result = subprocess.run(["bash", "-eo", "pipefail", "-c", script_text],
                                                cwd=work, env=dict(os.environ, HOME=str(work)),
                                                capture_output=True, text=True, timeout=45)
                        download = work / "release"
                        detail = result.stdout + result.stderr
                        self.assertIn("prepare-release.sh: OK", result.stdout, detail)
                        if fault:
                            self.assertNotEqual(result.returncode, 0, detail)
                            self.assertFalse(download.exists(), detail)
                        else:
                            self.assertEqual(result.returncode, 0, detail)
                            self.assertEqual({p.name for p in download.iterdir() if p.is_file()}, SIGNED_ASSETS)
                            self.assertEqual((release / TARBALL).read_bytes(), (download / TARBALL).read_bytes())
                            self.assertTrue((download / f"incfinder-{ENGINE_VERSION}/tutorial.sh").is_file())
                            self.assertIn('Good "incfinder-release" signature', detail)
                            for name in ("allowed_signers", "release.json", TARBALL):
                                self.assertIn(f"{name}: OK", result.stdout)
                            self.assertEqual(result.stdout.count("Average "), 5)
                            again = subprocess.run(["bash", "-eo", "pipefail", "-c", commands[1]],
                                                   cwd=work, capture_output=True, text=True)
                            self.assertNotEqual(again.returncode, 0)
                            self.assertEqual((release / TARBALL).read_bytes(), (download / TARBALL).read_bytes())

    def test_download_block_passes_from_an_empty_directory(self):
        self._exercise(None)

    def test_rejects_incomplete_or_untrusted_download_before_extraction(self):
        for fault in ("missing", "signature", "digest", "tag", "list", "signer"):
            self._exercise(fault)


if __name__ == "__main__":
    unittest.main()
