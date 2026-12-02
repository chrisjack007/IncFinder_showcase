"""Exercise installer diagnostics and the serial input-list entry point on Linux."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def test_preflight_checks_tools_permissions_and_cold_cache_space(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            binaries = home / "bin"
            binaries.mkdir()
            commands = "uname getconf dirname stat awk realpath mktemp mkdir flock sha256sum tar gzip ssh-keygen ln mv rm curl"
            for command in commands.split():
                (binaries / command).symlink_to(shutil.which(command))
            disk = binaries / "df"
            disk.write_text("#!/bin/sh\necho /disk 100000000 0 99999999 0% /\n")
            disk.chmod(0o755)
            env = {**os.environ, "HOME": temp, "XDG_DATA_HOME": temp, "PATH": str(binaries),
                   "INCFINDER_RESULTS_DIR": str(home / "results"), "INCFINDER_MODEL_DIR": str(home / "models")}
            for name in ("INCFINDER_RELEASE_ASSETS", "INCFINDER_OFFLINE"):
                env.pop(name, None)

            def check():
                return subprocess.run(["/bin/bash", ROOT / "launcher/incfinder-start", "check"],
                                      env=env, text=True, capture_output=True)

            self.assertEqual(check().returncode, 0)
            (binaries / "curl").unlink()
            self.assertIn("Missing command: curl", check().stderr)
            (binaries / "curl").symlink_to(shutil.which("curl"))
            ssh = binaries / "ssh-keygen"
            ssh.unlink()
            ssh.write_text("#!/bin/sh\necho old-version >&2\n")
            ssh.chmod(0o755)
            self.assertIn("-Y verify", check().stderr)
            ssh.unlink()
            ssh.symlink_to(shutil.which("ssh-keygen"))
            disk.write_text("#!/bin/sh\necho /disk 100000000 99999999 1 99% /\n")
            self.assertIn("Insufficient free disk", check().stderr)
            disk.write_text("#!/bin/sh\necho /disk 100000000 0 99999999 0% /\n")
            env["INCFINDER_RESULTS_DIR"] = "/sys/incfinder-preflight/results"
            self.assertIn("not writable", check().stderr)
            env["INCFINDER_RESULTS_DIR"] = str(home / "results")

            models = home / "models"
            models.mkdir()
            disk.write_text("#!/bin/sh\necho /disk 100000000 41000000 59000000 41% /\n")
            shared = check()
            self.assertNotEqual(shared.returncode, 0)
            self.assertIn("61739478 KiB", shared.stderr)

            # Simulate a separate device for the existing model destination.
            stat = binaries / "stat"
            stat.unlink()
            stat.write_text('#!/bin/sh\nfor path do :; done\n'
                            'if [ "$path" = "$INCFINDER_MODEL_DIR" ]; then echo 2; else echo 1; fi\n')
            stat.chmod(0o755)
            self.assertEqual(check().returncode, 0)
            stat.unlink()
            stat.symlink_to(shutil.which("stat"))

            # Reusing either component must release its own share of the budget.
            release = json.loads((ROOT / "distribution/native_release.json").read_bytes())
            marker = home / "incfinder" / release["tag"] / "current/.incfinder-installed"
            marker.parent.mkdir(parents=True)
            marker.write_text(release["engine_version"] + "\n")
            self.assertEqual(check().returncode, 0)
            marker.unlink()
            for name in ("rf/stage1.joblib", "rf/stage2.joblib", "ntv3/model.safetensors"):
                model_file = models / name
                model_file.parent.mkdir(exist_ok=True)
                model_file.write_bytes(b"present")
            disk.write_text("#!/bin/sh\necho /disk 100000000 96000000 4000000 96% /\n")
            self.assertEqual(check().returncode, 0)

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
                "(out/'run_summary.json').write_text(json.dumps({'execution_status':'PASS','run_id':digest[:8],"
                "'input':{'sha256':digest}}))\n"
            )
            for folder, content in (("a", b"a"), ("b", b"b")):
                (home / folder).mkdir()
                (home / folder / "same name.fa").write_bytes(content)
            (home / "bad.fa").write_bytes(b"bad")
            manifest = home / "list.txt"
            manifest.write_text("a/same name.fa\nbad.fa\nb/same name.fa\na/same name.fa\n")
            tag = json.loads((ROOT / "distribution/native_release.json").read_bytes())["tag"]
            argv = [sys.executable, "-B", ROOT / "docs/guides" / tag / "batch_predict.py",
                    manifest, "--output", home / "out", "--model-dir", home,
                    "--allow-encoder-drift"]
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
