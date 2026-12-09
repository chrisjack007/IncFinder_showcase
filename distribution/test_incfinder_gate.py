"""Exercise report classification with independent synthetic receipts."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from types import SimpleNamespace

from incfinder_test import assess, assess_and_display, SUITES


class GateTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.context = {"source_sha": "head", "tree": "tree", "overlay_sha256": "overlay", "run_id": "42", "run_attempt": "2"}
        self.jobs = dict.fromkeys(SUITES, "success")
        row = {"id": "fixture", "suite": "engine", "scope": "test", "weight": 100,
               "input": "synthetic", "expected": "correct", "cases": ["engine.one"]}
        self.enterContext(patch("incfinder_test.requirements", return_value=[row]))
        for suite in SUITES:
            self.receipt(suite, {"engine.one": "PASS"} if suite == "engine" else {})

    def receipt(self, suite, cases, **identity):
        output = self.root / f"linux-evidence-{suite}-2"
        output.mkdir(exist_ok=True)
        result = {**self.context, "schema": 1, "suite": suite, "platform": "test", "python": "test",
                  "discovered_ids": list(cases), "executed_ids": list(cases), "diagnostics": [],
                  "cases": {k: {"status": v, "details": []} for k, v in cases.items()}, **identity}
        (output / "receipt.json").write_text(json.dumps(result), encoding="utf-8")

    def test_wrong_output_and_omitted_or_skipped_cases(self):
        for cases, expected, score in (
            ({"engine.one": "PASS"}, "PASS", 100),
            ({"engine.one": "FAIL"}, "BLOCKED", 0),
            ({"engine.one": "SKIP"}, "INCOMPLETE", None),
            ({}, "INCOMPLETE", None),
        ):
            with self.subTest(cases=cases):
                self.receipt("engine", cases)
                result = assess(self.root, self.context, self.jobs)
                self.assertEqual((result["status"], result["engineering_score"]), (expected, score))

    def test_missing_or_stale_receipt_fails_closed(self):
        disrupted = assess(self.root, self.context, self.jobs, {"engine": "failure"})
        self.assertEqual(disrupted["status"], "INCOMPLETE")
        self.assertNotIn("engine", disrupted["suites"])
        self.assertIsNone(disrupted["engineering_score"])
        failed_setup = assess(self.root, self.context, {**self.jobs, "distribution": "failure"})
        self.assertEqual(failed_setup["status"], "INCOMPLETE")
        self.assertIsNone(failed_setup["engineering_score"])
        self.receipt("engine", {"engine.one": "PASS"}, run_attempt="1")
        for key in ("engine", "distribution"):
            result = assess(self.root, self.context, self.jobs)
            self.assertEqual(result["status"], "INCOMPLETE")
            self.assertIsNone(result["engineering_score"])
            self.assertIn(key, result["receipt_errors"])
            if key == "engine":
                self.receipt("engine", {"engine.one": "PASS"})
                (self.root / "linux-evidence-distribution-2/receipt.json").unlink()

    def test_required_case_must_be_discovered_and_executed_once(self):
        for field in ("discovered_ids", "executed_ids"):
            for count in (0, 2):
                with self.subTest(field=field, count=count):
                    self.receipt("engine", {"engine.one": "PASS"}, **{field: ["engine.one"] * count})
                    report = assess(self.root, self.context, self.jobs)
                    self.assertEqual(report["status"], "INCOMPLETE")
                    self.assertIsNone(report["engineering_score"])

    def test_conclusive_failure_with_missing_evidence_blocks_without_score(self):
        self.receipt("engine", {"engine.one": "FAIL"})
        (self.root / "linux-evidence-distribution-2/receipt.json").unlink()
        report = assess(self.root, self.context, self.jobs)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIsNone(report["engineering_score"])

    def test_verification_preserves_actual_outcomes_and_model_scope(self):
        output = self.root / "assessment"
        for case, verdict, exit_code in (("PASS", "PASS", 0), ("FAIL", "BLOCKED", 1), ("SKIP", "INCOMPLETE", 2)):
            with self.subTest(case=case):
                self.receipt("engine", {"engine.one": case})
                report = assess(self.root, self.context, self.jobs)
                self.assertEqual(assess_and_display(SimpleNamespace(output=output), report), exit_code)
                verified = json.loads((output / "verification.json").read_bytes())
                self.assertEqual(verified["status"], verdict)
                self.assertEqual(verified["source_sha"], self.context["source_sha"])
                self.assertEqual(verified["suites"]["engine"]["outcomes"], {case: 1})
                self.assertEqual(verified["production_model_loading"], "not_attested_by_lightweight_ci")
                self.assertTrue(all(len(digest) == 64 for digest in verified["reference_sha256"].values()))
