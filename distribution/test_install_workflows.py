"""Exercise installer diagnostics and the serial input-list entry point on Linux."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from launcher_fixture import LauncherHost

ROOT = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def host(self):
        home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        return LauncherHost(home, ROOT / "launcher/incfinder-start")

    def test_preflight_with_controlled_host_observations(self):
        result = self.host().check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Installation preflight passed.", result.stdout)

    def test_unsupported_abi_or_arch_stops_before_download(self):
        for tool, stub, message in [
            ("getconf", "echo 'glibc 2.34'", "glibc 2.35 or later"),
            ("uname", 'case "$1" in -s) echo Linux;; -m) echo aarch64;; esac', "Linux x86-64 is required"),
        ]:
            with self.subTest(tool=tool):
                host = self.host()
                host.stub(tool, stub)
                host.stub("curl", ': > "$HOME/download-attempt"; exit 92')
                result = host.check("install")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertFalse((host.home / "download-attempt").exists())

    def test_compatible_unlisted_platform_remains_unverified(self):
        host = self.host()
        host.stub("getconf", "echo 'glibc 9.22'")
        result = host.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No matching platform receipt", result.stdout)
        self.assertNotIn("model_inference=PASS", result.stdout)

    def test_missing_command(self):
        host = self.host()
        (host.bin / "curl").unlink()
        self.assertIn("Missing command: curl", host.check().stderr)

    def test_old_openssh(self):
        host = self.host()
        host.stub("ssh-keygen", "echo old-version >&2")
        self.assertIn("-Y verify", host.check().stderr)

    def test_readonly_destination(self):
        host = self.host()
        host.deny_write(host.results)
        result = host.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Directory is not writable: " + str(host.results), result.stderr)

    def test_insufficient_runtime_space(self):
        host = self.host()
        host.env["FIXTURE_AVAILABLE_KIB"] = "1"
        self.assertIn("need 3145728 KiB, have 1 KiB", host.check().stderr)

    def test_shared_and_separate_devices(self):
        host = self.host()
        host.env["FIXTURE_AVAILABLE_KIB"] = "59000000"
        self.assertIn("need 61739478 KiB", host.check().stderr)
        host.env["FIXTURE_MODEL_DEVICE"] = "2"
        result = host.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reused_runtime_has_no_download_budget(self):
        host = self.host()
        host.env["FIXTURE_AVAILABLE_KIB"] = "59000000"
        release = json.loads((ROOT / "distribution/native_release.json").read_bytes())
        tag = release.get("launcher_tag", release["tag"])
        version = release.get("launcher_engine_version", release["engine_version"])
        marker = host.home / "incfinder" / tag / "current/.incfinder-installed"
        marker.parent.mkdir(parents=True)
        marker.write_text(version + "\n")
        result = host.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_reused_model_cache_has_no_download_budget(self):
        host = self.host()
        host.env["FIXTURE_AVAILABLE_KIB"] = "4000000"
        for name in ("rf/stage1.joblib", "rf/stage2.joblib", "ntv3/model.safetensors"):
            model_file = host.models / name
            model_file.parent.mkdir(exist_ok=True)
            model_file.write_bytes(b"present")
        result = host.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_batch_paths_failures_and_duplicate_submission(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            module = home / "incfinder"
            module.mkdir()
            (module / "__init__.py").write_text("")
            (module / "__main__.py").write_text(
                "import hashlib,json,pathlib,sys\n"
                "p=pathlib.Path(sys.argv[2]); out=pathlib.Path(sys.argv[sys.argv.index('--output')+1])\n"
                "if p.read_bytes()==b'bad': sys.exit(7)\n"
                "out.mkdir(); digest=hashlib.sha256(p.read_bytes()).hexdigest()\n"
                "audit=out/'details/07_provenance'; audit.mkdir(parents=True)\n"
                "(audit/'run_summary.json').write_text(json.dumps({'execution_status':'PASS','run_id':digest[:8],"
                "'input':{'sha256':digest}}))\n"
            )
            for folder, content in (("a", b"a"), ("b", b"b")):
                (home / folder).mkdir()
                (home / folder / "same name.fa").write_bytes(content)
            (home / "bad.fa").write_bytes(b"bad")
            manifest = home / "list.txt"
            manifest.write_text("a/same name.fa\nbad.fa\nb/same name.fa\na/same name.fa\n")
            tag = json.loads((ROOT / "distribution/native_release.json").read_bytes())["tag"]
            # Preserve coverage of the previous manifest interface as well as the current folder entry.
            native = ROOT / "docs/guides" / tag / "run-batches.sh"
            self.assertTrue(native.is_file())
            self.assertIn("incfinder predict", native.read_text(encoding="utf-8"))
            argv = [sys.executable, "-B", ROOT / "docs/guides/v0.5.0rc2-linux.20/batch_predict.py",
                    manifest, "--output", home / "out", "--model-dir", home]
            env = {**os.environ, "PYTHONPATH": str(home)}
            self.assertEqual(subprocess.run(argv, env=env, cwd=home, capture_output=True).returncode, 1)
            evidence = home / "out/runs.tsv"
            before = evidence.read_bytes()
            with evidence.open() as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual([r["status"] for r in rows], ["PASS", "FAILED", "PASS", "FAILED"])
            self.assertEqual(rows[1]["exit_code"], "7")
            self.assertNotEqual(rows[0]["result"], rows[2]["result"])
            self.assertTrue(rows[0]["run_id"] and rows[2]["run_id"])
            self.assertEqual(subprocess.run(argv, env=env, cwd=home, capture_output=True).returncode, 2)
            self.assertEqual(evidence.read_bytes(), before)
