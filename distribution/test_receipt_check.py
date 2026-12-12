"""Check a real inventory of inert bytes without opening any model or array."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        repo = Path(__file__).resolve().parents[1]
        self.enterContext(patch.object(sys, "path", [str(repo / "provenance"),
                                                  str(repo / "NT_V3_650M_TSRF_SW"), *sys.path]))
        import verify_receipt
        from ntv3_tsrf.artifact_manifest import write_run_artifacts, required_result_files

        self.main = verify_receipt.main
        self.folder = root / "run"
        self.folder.mkdir()
        self.receipt = root / "outside.json"
        source = root / "item.txt"
        source.write_bytes(b"test item")
        self.record = {"run_id": str(uuid4()), "execution_status": "PASS", "assets": {},
                       "input": {"sha256": hashlib.sha256(source.read_bytes()).hexdigest()},
                       "features_sha256": hashlib.sha256(b"opaque").hexdigest()}
        names = required_result_files(self.record)
        for name in names | {"features/features.npy", "features/features.json", "prediction.json"}:
            path = self.folder / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"opaque")
        self.record["outputs"] = {name: self.record["features_sha256"] for name in names | {"prediction.json"}}
        (self.folder / "run_summary.json").write_text(json.dumps(self.record), encoding="utf-8")
        self.identity = {"run_id": self.record["run_id"], "artifact_manifest_sha256":
                         write_run_artifacts(self.folder, self.record, source, None, None)}
        source.unlink()  # External files must not be inspected.

    def check(self, record, *, reject=False):
        self.receipt.write_text(json.dumps(record), encoding="utf-8")
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()):
            args = [str(self.folder), str(self.receipt)]
            if reject:
                with self.assertRaises(SystemExit) as caught:
                    self.main(args)
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(output.getvalue(), "")
            else:
                self.main(args)
                return json.loads(output.getvalue())

    def test_separate_receipt_and_limits(self):
        report = self.check(self.identity)
        self.assertEqual(report, self.check({"run_id": self.identity["run_id"], "publication": self.identity}))
        self.assertIn("run_summary.json", report["retained_files"])
        self.assertFalse(report["external_references_checked"])
        self.assertEqual(report["numerical_comparison"], "NOT_RUN")

    def test_wrong_id_or_digest(self):
        self.check(dict(self.identity, run_id=str(uuid4())), reject=True)
        self.check(dict(self.identity, artifact_manifest_sha256="0" * 64), reject=True)
        self.check({"run_id": self.record["run_id"]}, reject=True)

    def test_reject_missing_retained_file(self):
        (self.folder / "prediction.json").unlink()
        self.check(self.identity, reject=True)

    def test_reject_changed_file(self):
        (self.folder / "prediction.json").write_bytes(b"edited")
        self.check(self.identity, reject=True)

    def test_reject_internal_receipt(self):
        self.receipt = self.folder / "own.json"
        self.check(self.identity, reject=True)
