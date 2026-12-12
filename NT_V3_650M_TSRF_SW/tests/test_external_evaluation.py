"""Verify external-evaluation contracts using only synthetic truth and sealed test probabilities."""

import csv
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

import numpy as np

import test_lineage as fixture
from ntv3_tsrf.output_metadata import write_input_annotations
from ntv3_tsrf.sequence_io import ordered_identity, read_records

ROOT = Path(__file__).resolve().parents[2]
script = ROOT / "provenance/evaluation/score.py"
spec = importlib.util.spec_from_file_location("external_score", script)
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)


class ExternalEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.LineageTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.make_run()
        release = evaluator.read_json(ROOT / "distribution/native_release.json")
        self.fixture.summary.update(version=release["engine_version"], scientific_equivalence="NOT_ESTABLISHED")
        # Match the explicit direct identities emitted by the application.
        self.fixture.summary.update(length_mode="direct", input_unit="one_sequence_record")
        self.fixture.summary["prediction"]["input"] = {
            key: self.fixture.summary["input"][key] for key in ("record_count", "sha256")
        }
        fixture.write_json(self.fixture.folder / "prediction.json", self.fixture.summary["prediction"])
        self.rows = ordered_identity(read_records(self.fixture.source))
        write_input_annotations(self.fixture.folder, self.rows, (200, 10000))
        self.fixture.seal()
        self.labels = self.fixture.summary["prediction"]["label_order"]
        base = self.fixture.base
        self.args = SimpleNamespace(truth=base / "truth.tsv", history=base / "historical.tsv",
                                    result=self.fixture.folder, protocol=base / "protocol.json",
                                    manifest_sha256=self.fixture.digest)
        self.table = [[i, r["header"], f"group-{i//2}", r["sequence_sha256"],
                       int(i in (0, 2)), *([0] * 20)] for i, r in enumerate(self.rows)]
        self.write_truth()
        self.history = [["train", "historical-group", "e" * 64], ["prior_holdout", "old-holdout", "f" * 64]]
        self.write_history()
        config = ROOT / "NT_V3_650M_TSRF_SW/config"
        self.plan = {"schema_version": 1, "evaluation_id": "synthetic-method-check",
                     "dataset_version": "synthetic-1", "evidence_type": "synthetic_method_check", "cohort_source": "unit test only",
                     "truth_source": "hand-written test labels", "group_definition": "synthetic units",
                     "history_source": "synthetic exclusions", "registration_reference": "unit test only",
                     "release_tag": release["tag"], "model_version": release["model_version"],
                     "input_sha256": evaluator.sha256(self.fixture.source), "evaluator_sha256": evaluator.sha256(script),
                     "truth_sha256": evaluator.sha256(self.args.truth), "history_sha256": evaluator.sha256(self.args.history),
                     "config_sha256": {n: evaluator.sha256(config / n) for n in ("contract.json", "thresholds.tsv", "assets.json")}}
        self.args.protocol.write_text(json.dumps(self.plan), encoding="utf-8")
        self.args.protocol_sha256 = evaluator.sha256(self.args.protocol)

    def write_truth(self, labels=None):
        with self.args.truth.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t")
            writer.writerow(["row_index", "Header", "group_id", "sequence_sha256", *(labels or self.labels)])
            writer.writerows(self.table)

    def write_history(self):
        with self.args.history.open("w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, delimiter="\t")
            writer.writerow(["split", "group_id", "sequence_sha256"])
            writer.writerows(self.history)

    def bind(self):
        return evaluator.bound_rows(self.args.truth, self.args.history, self.args.result, self.labels)

    def test_sealed_synthetic_fixture_keeps_rejected_reference_positive(self):
        report = evaluator.evaluate(self.args)
        self.assertEqual((report["rows"], report["groups"], report["gate_rejected"]), (3, 2, 1))
        for metrics in report["modes"].values():
            self.assertEqual((metrics["TP"], metrics["FP"], metrics["FN"]), (1, 0, 1))
            self.assertEqual(metrics["per_label"][0]["reference_positive"], 2)
            self.assertAlmostEqual(metrics["micro_f1"], 2 / 3)
            self.assertAlmostEqual(metrics["macro_f1"], (2 / 3) / 21)
        self.assertEqual(report, evaluator.evaluate(self.args))

    def test_ct_and_u05_apply_the_frozen_thresholds_to_the_same_probabilities(self):
        truth, groups, _ = self.bind()
        config = evaluator.read_json(ROOT / "NT_V3_650M_TSRF_SW/config/contract.json")
        with np.load(self.args.result / "probabilities.npz", allow_pickle=False) as data:
            p1, p2 = data["stage1"], data["stage2"]
        p2[2, 0] = 0.45
        modes = evaluator.score(truth, groups, p1, p2, self.labels, evaluator.load_thresholds(config))
        self.assertEqual((modes["ct"]["TP"], modes["u05"]["TP"], modes["u05"]["FN"]), (1, 0, 2))
        p2[0, 0] = 0.0
        with self.assertRaisesRegex(ValueError, "NaN"):
            evaluator.score(truth, groups, p1, p2, self.labels, evaluator.load_thresholds(config))

    def test_rejects_historical_group_and_sequence_leakage_and_duplicate_test_sequence(self):
        for field, value in ((1, "group-0"), (2, self.rows[1]["sequence_sha256"])):
            with self.subTest(field=field):
                self.history.append(["development", "tuning-group", "d" * 64])
                self.history[-1][field] = value
                self.write_history()
                with self.assertRaisesRegex(ValueError, "overlaps"):
                    self.bind()
                self.history.pop()
        self.write_history()
        # Keep both sources aligned so only the within-cohort duplication causes the error.
        self.rows[1]["sequence_sha256"] = self.rows[0]["sequence_sha256"]
        self.table[1][3] = self.rows[1]["sequence_sha256"]
        self.write_truth()
        write_input_annotations(self.fixture.folder, self.rows, (200, 10000))
        with self.assertRaisesRegex(ValueError, "Repeated"):
            self.bind()

    def test_rejects_misaligned_truth_schema_identity_order_and_missing_labels(self):
        self.write_truth(labels=self.labels[::-1])
        with self.assertRaisesRegex(ValueError, "label order"):
            self.bind()
        for field, bad in ((0, 2), (1, "other"), (3, "f" * 64), (4, "")):
            with self.subTest(field=field):
                saved = self.table[0][field]
                self.table[0][field] = bad
                self.write_truth()
                with self.assertRaises(ValueError):
                    self.bind()
                self.table[0][field] = saved

    def test_protocol_and_prediction_receipts_reject_changed_inputs(self):
        self.args.manifest_sha256 = "a" * 64
        with self.assertRaises(ValueError):
            evaluator.evaluate(self.args)
        self.args.manifest_sha256 = self.fixture.digest
        self.args.truth.write_bytes(self.args.truth.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            evaluator.evaluate(self.args)
