"""Verify report delivery states with opaque retained files and a separate receipt."""

from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4


class DeliveryReceiptTests(unittest.TestCase):
    def setUp(self):
        repo = Path(__file__).resolve().parents[1]
        self.enterContext(
            patch.object(
                sys, "path", [str(repo / "NT_V3_650M_TSRF_SW"), str(repo / "provenance"), *sys.path]
            )
        )
        from ntv3_tsrf import artifact_manifest, output_metadata
        import verify_receipt

        self.metadata = output_metadata
        self.seal = artifact_manifest.write_run_artifacts
        self.verify = verify_receipt.verify
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.source = self.root / "placeholder.txt"
        self.source.write_bytes(b"opaque item")

    def stage(self, status, *, extra_workbook=False):
        files = self.metadata
        formats = files.OUTPUT_FORMATS[:2] if status == "not_requested" else files.OUTPUT_FORMATS
        folder = self.root / status
        folder.mkdir()
        outputs = {}
        names = files.RESULT_FILES if status == "succeeded" else files.CORE_RESULT_FILES
        for name in files.result_inventory(names):
            content = ("opaque " + name).encode()
            (folder / name).write_bytes(content)
            outputs[name] = sha256(content).hexdigest()
        if extra_workbook:
            (folder / files.WORKBOOK).write_bytes(b"unexpected")
        (folder / "features").mkdir()
        for name in ("features.npy", "features.json"):
            (folder / "features" / name).write_bytes(b"opaque")
        summary = {
            "run_id": str(uuid4()),
            "execution_status": "PASS",
            "input": {"sha256": sha256(self.source.read_bytes()).hexdigest()},
            "features_sha256": sha256(b"opaque").hexdigest(),
            "assets": {},
            "outputs": outputs,
            "delivery": files.delivery_details(formats, status, outputs),
        }
        (folder / "run_summary.json").write_text(json.dumps(summary), encoding="utf-8")
        return folder, summary

    def test_retained_identity_survives_failed_or_interrupted_report(self):
        core = self.metadata.result_inventory(self.metadata.CORE_RESULT_FILES)
        identities = set()
        for status in ("succeeded", "failed", "interrupted", "not_requested"):
            with self.subTest(status=status):
                folder, summary = self.stage(status)
                receipt = self.root / f"{status}.json"
                identity = {
                    "run_id": summary["run_id"],
                    "artifact_manifest_sha256": self.seal(folder, summary, self.source, None, None),
                }
                receipt.write_text(json.dumps(identity), encoding="utf-8")
                report = self.verify(folder, receipt)
                self.assertEqual(report["numerical_comparison"], "NOT_RUN")
                self.assertTrue(core.issubset(report["retained_files"]))
                self.assertEqual(
                    self.metadata.WORKBOOK in report["retained_files"], status == "succeeded"
                )
                delivery = summary["delivery"]
                self.assertEqual(delivery["report_status"], status)
                self.assertEqual("xlsx" in delivery["requested_formats"], status != "not_requested")
                self.assertEqual("xlsx" in delivery["produced_formats"], status == "succeeded")
                identities.add(delivery["computation_sha256"])
        self.assertEqual(len(identities), 1)

    def test_failed_report_cannot_retain_an_undeclared_workbook(self):
        folder, summary = self.stage("failed", extra_workbook=True)
        with self.assertRaisesRegex(ValueError, "declared result delivery"):
            self.seal(folder, summary, self.source, None, None)

    def test_stale_or_inflated_delivery_declarations_are_rejected(self):
        _, summary = self.stage("interrupted")
        for field, value in (
            ("produced_formats", ["csv", "npz", "xlsx"]),
            ("requested_formats", ["csv", "npz"]),
            ("computation_sha256", "0" * 64),
        ):
            altered = {**summary, "delivery": {**summary["delivery"], field: value}}
            with (
                self.subTest(field=field),
                self.assertRaisesRegex(ValueError, "delivery declaration"),
            ):
                self.metadata.required_result_files(altered)
