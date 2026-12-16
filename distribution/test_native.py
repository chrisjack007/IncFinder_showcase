"""Small native-release regression checks without model downloads or a signing identity."""
import hashlib
import json
import runpy
from pathlib import Path
import shutil
import subprocess
import tempfile
import tarfile
import unittest
import venv
from urllib.parse import urlsplit

from launcher_fixture import integration_environment
from sign_release import verify_files
from build_native import ENGINE, ROOT, TAG, VERSION, inspect_runtime, public_record

RELEASE = json.loads((ROOT / "distribution/native_release.json").read_bytes())
LAUNCHER_TAG = RELEASE.get("launcher_tag", TAG)
LAUNCHER_VERSION = RELEASE.get("launcher_engine_version", VERSION)


class NativeReleaseTests(unittest.TestCase):
    def test_example_workbook_covers_all_five_v4_sheets(self):
        verifier = runpy.run_path(str(ROOT / "launcher/verify_example.py"))
        sheets = verifier["SHEET_DIGESTS"]
        self.assertEqual(set(sheets), {"fasta", "fastq"})
        for expected in sheets.values():
            self.assertEqual(list(expected), [
                "Sequence_results", "Stage1", "Stage2_probability", "Inc_prediction", "Inc_result"
            ])
            self.assertEqual(len(set(expected.values())), 5)
            for digest in expected.values():
                self.assertRegex(digest, r"^[a-f0-9]{64}$")

    def test_signed_manifest_members_and_changed_attachment(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            data = {
                "allowed_signers": (ROOT / "launcher/trust/allowed_signers").read_bytes(),
                "release.json": json.dumps({"tag": TAG, "version": VERSION}).encode(),
                "incfinder-start": b"test launcher",
                f"incfinder-{VERSION}-conda-linux-64.tar.gz": b"conda",
                f"incfinder-{VERSION}-linux-x86_64.tar.gz": b"runtime",
            }
            for name, payload in data.items():
                (work / name).write_bytes(payload)
            sums = "".join(f"{hashlib.sha256(blob).hexdigest()}  {name}\n" for name, blob in data.items())
            (work / "SHA256SUMS").write_text(sums)
            verify_files(work)
            (work / "incfinder-start").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "checksum"):
                verify_files(work)
            (work / "SHA256SUMS").write_text(sums + sums.splitlines()[0] + "\n")
            with self.assertRaisesRegex(ValueError, "members"):
                verify_files(work)

    def test_conda_only_manifest_for_a_different_release(self):
        tag, version = "v1.0-linux.2", "1.0.post2"
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            data = {
                "allowed_signers": (ROOT / "launcher/trust/allowed_signers").read_bytes(),
                "release.json": json.dumps({"tag": tag, "version": version}).encode(),
                f"incfinder-{version}-conda-linux-64.tar.gz": b"conda",
            }
            for name, payload in data.items():
                (work / name).write_bytes(payload)
            sums = "".join(f"{hashlib.sha256(blob).hexdigest()}  {name}\n" for name, blob in data.items())
            (work / "SHA256SUMS").write_text(sums)
            verify_files(work, tag, version)
            with self.assertRaisesRegex(ValueError, "members"):
                verify_files(work)
            with self.assertRaisesRegex(ValueError, "identity"):
                verify_files(work, TAG, version)

    def test_runtime_rejects_missing_guide_and_runtime_model_payload(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "runtime.tar.gz"
            with tarfile.open(path, "w:gz") as archive:
                archive.addfile(tarfile.TarInfo("bin/python"))
            with self.assertRaisesRegex(ValueError, "Native runtime members missing"):
                inspect_runtime(path, set())
            with tarfile.open(path, "w:gz") as archive:
                archive.addfile(tarfile.TarInfo("share/models/rf/stage2.joblib"))
            with self.assertRaisesRegex(ValueError, "model payload"):
                inspect_runtime(path, set())
            with tarfile.open(path, "w:gz") as archive:
                archive.addfile(tarfile.TarInfo("etc/aau_token"))
            with self.assertRaisesRegex(ValueError, "account or model payload"):
                inspect_runtime(path, set())

    def test_runtime_rejects_host_conda_transaction_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "runtime.tar.gz"
            with tarfile.open(path, "w:gz") as archive:
                archive.addfile(tarfile.TarInfo("conda-meta/created_at"))
            with self.assertRaisesRegex(ValueError, "Conda transaction metadata"):
                inspect_runtime(path, set())

    def test_portable_conda_metadata_uses_public_lock(self):
        source = "https://example.org/conda-forge/linux-64/example.conda"
        record = {"name": "example", "fn": "example.conda", "sha256": "abc", "files": ["bin/example"],
                  "link": {"source": "/private/cache"}, "requested_spec": "file:///private/install",
                  "channel": "/private/channel", "url": "file:///private/example.conda"}
        public = json.loads(public_record(record, {"example.conda": urlsplit(source + "#abc")}))
        self.assertEqual(public["url"], source)
        self.assertEqual(public["channel"], source.rsplit("/", 1)[0])
        self.assertEqual(public["files"], ["bin/example"])
        self.assertNotIn("/private/", json.dumps(public))
        record["name"] = "incfinder"
        self.assertNotIn("url", json.loads(public_record(record, {})))

    def test_frozen_reference_signature_is_still_verifiable(self):
        trust = ROOT / "launcher/trust"
        body = (trust / "rc2-SHA256SUMS").read_bytes()
        cmd = ["ssh-keygen", "-Y", "verify", "-I", "incfinder-release", "-n", "incfinder-release",
               "-f", str(trust / "allowed_signers"), "-s", str(trust / "rc2-SHA256SUMS.sig")]
        self.assertEqual(subprocess.run(cmd, input=body, capture_output=True).returncode, 0)
        self.assertNotEqual(subprocess.run(cmd, input=body + b"changed", capture_output=True).returncode, 0)

    def test_cold_launcher_reads_model_catalog_through_physical_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            state = home / "incfinder" / LAUNCHER_TAG
            runtime = state / ".runtime-fixture"
            venv.EnvBuilder(with_pip=False).create(runtime)
            python = runtime / "bin/python"
            site = Path(subprocess.check_output(
                [python, "-I", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], text=True).strip())
            for package in ("ntv3_tsrf", "incfinder"):
                shutil.copytree(ENGINE / package, site / package, ignore=shutil.ignore_patterns("__pycache__"))
            # The historical launcher ran maintenance through the original entry.
            # Keep that entry in the throwaway runtime for this physical-path regression.
            (site / "incfinder/__main__.py").write_text(
                "from ntv3_tsrf.cli import main\nraise SystemExit(main(internal=True))\n",
                encoding="utf-8")
            config = site / "ntv3_tsrf/_resources/config"
            config.mkdir(parents=True)
            for name in ("model_delivery.json", "model_progress.zh-CN.json"):
                shutil.copyfile(ENGINE / "config" / name, config / name)
            # A deliberately absent assets.json stops the real installer immediately after catalog validation.
            (site / "huggingface_hub.py").write_text("def get_token(): return 'test'\n")
            (runtime / ".incfinder-installed").write_text(LAUNCHER_VERSION)
            current = state / "current"
            current.symlink_to(runtime, target_is_directory=True)
            env = integration_environment(home, offline=False)
            env["INCFINDER_RESULTS_DIR"] = str(home / "results")
            alias = subprocess.run([current / "bin/python", "-I", "-B", "-m", "incfinder", "models", "install",
                                    "--model-dir", home / "alias-models", "--download-rf", "--download-ntv3"],
                                   env=env, capture_output=True, text=True)
            self.assertIn("Linked or out-of-root evidence: config/model_delivery.json", alias.stderr)
            result = subprocess.run(["bash", ROOT / "launcher/incfinder-start", "install"],
                                    env=env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("config/assets.json", result.stderr)
            self.assertNotIn("Linked or out-of-root evidence", result.stderr)

    def test_launcher_first_use_and_empty_offline_cache(self):
        launch = ["bash", str(ROOT / "launcher/incfinder-start")]
        with tempfile.TemporaryDirectory() as temp:
            env = integration_environment(Path(temp), offline=True)
            self.assertIn(LAUNCHER_TAG, subprocess.check_output(launch + ["version"], env=env, text=True))
            self.assertIn("run FILE", subprocess.check_output(launch + ["--help"], env=env, text=True))
            run = subprocess.run(launch + ["run", "missing.fastq"], env=env, capture_output=True, text=True)
            self.assertNotEqual(run.returncode, 0)
            self.assertIn("install first", run.stderr)
            install = subprocess.run(launch + ["install"], env=env, capture_output=True, text=True)
            self.assertNotEqual(install.returncode, 0)
            self.assertIn("Offline installation needs", install.stderr)
            self.assertFalse((Path(temp) / "incfinder" / LAUNCHER_TAG / "current").exists())
            trust = ROOT / "launcher/trust"
            mirror = Path(temp) / "assets"
            mirror.mkdir()
            for asset, frozen in [("allowed_signers", "allowed_signers"), ("SHA256SUMS", "rc2-SHA256SUMS"),
                                  ("SHA256SUMS.sig", "rc2-SHA256SUMS.sig")]:
                (mirror / asset).write_bytes((trust / frozen).read_bytes())
            env["INCFINDER_RELEASE_ASSETS"] = str(mirror)
            stale = subprocess.run(launch + ["install"], env=env, capture_output=True, text=True)
            self.assertNotEqual(stale.returncode, 0)
            self.assertIn("Signed checksum absent", stale.stderr)
            self.assertFalse((Path(temp) / "incfinder" / LAUNCHER_TAG / "current").exists())



if __name__ == "__main__":
    unittest.main()
