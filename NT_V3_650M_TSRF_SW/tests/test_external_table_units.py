"""Check the real external tool's table entry point without probabilities or metrics."""

import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[2] / "provenance/evaluation/score.py"
spec = importlib.util.spec_from_file_location("table_checks", SCRIPT)
evaluator = importlib.util.module_from_spec(spec)
with patch.object(sys, "path", sys.path.copy()):
    spec.loader.exec_module(evaluator)


class TablesChecked(Exception):
    """Stop at the first operation after row validation."""


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


class TableUnitTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        config = root / "config"
        config.mkdir()
        (root / "distribution").mkdir()
        release = {"tag": "local", "model_version": "dummy", "engine_version": "test"}
        (root / "distribution/native_release.json").write_text(json.dumps(release), encoding="utf-8")
        (config / "contract.json").write_text('{"labels":["column"]}', encoding="utf-8")
        for name in ("thresholds.tsv", "assets.json"):
            (config / name).write_text("placeholder", encoding="utf-8")
        self.args = SimpleNamespace(truth=root / "rows.tsv", history=root / "history.tsv", result=root,
                                    protocol=root / "plan.json", manifest_sha256=digest("test receipt"))
        self.enterContext(patch.multiple(evaluator, ROOT=root, ENGINE=root))
        # No run files are needed. Substitute the seal verifier's identity result.
        self.verify = self.enterContext(patch.object(evaluator, "verify_artifacts",
                                                    return_value={"kind": "run", "run_id": "local"}))
        self.stop = self.enterContext(patch.object(evaluator, "load_output_metadata", side_effect=TablesChecked))
        self.enterContext(patch.object(evaluator, "score", side_effect=AssertionError("Scoring prohibited")))
        self.source = {"sha256": digest("sample file"), "record_count": 3}
        self.prediction = {"input": self.source.copy(), "label_order": ["column"], "record_count": 3}
        hashes = {p.name: evaluator.sha256(p) for p in config.iterdir()}
        self.summary = dict(run_id="local", input=self.source, prediction=self.prediction, version="test",
                            execution_status="PASS", length_mode="direct", input_unit="one_sequence_record",
                            contract_sha256=hashes["contract.json"], assets={"manifest_sha256": hashes["assets.json"]})
        self.plan = dict.fromkeys(("evaluation_id", "dataset_version", "cohort_source", "truth_source",
                                   "history_source", "group_definition", "registration_reference"), "placeholder")
        self.plan.update(schema_version=1, evidence_type="synthetic_method_check", release_tag="local",
                         model_version="dummy", config_sha256=hashes, input_sha256=self.source["sha256"],
                         evaluator_sha256=evaluator.sha256(Path(evaluator.__file__)))
        self.write(self.args.history, [["split", "group_id", "sequence_sha256"],
                                       ["train", "old1", digest("old1")], ["prior_holdout", "old2", digest("old2")]])
        self.make_rows(3)

    @staticmethod
    def write(path, rows):
        with path.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream, delimiter="," if path.suffix == ".csv" else "\t").writerows(rows)

    def make_rows(self, n):
        self.rows = [[i, f"id{i}", f"group{i}", digest(f"item{i}"), 0] for i in range(n)]
        self.calls = [[r[0], r[1]] for r in self.rows]
        self.annotations = [[r[0], r[3]] for r in self.rows]

    def prepare(self):
        a = self.args
        self.write(a.truth, [["row_index", "Header", "group_id", "sequence_sha256", "column"], *self.rows])
        self.write(a.result / "inc_results.csv", [["row_index", "Header"], *self.calls])
        self.write(a.result / "input_annotations.tsv", [["row_index", "sequence_sha256"], *self.annotations])
        (a.result / "run_summary.json").write_text(json.dumps(self.summary), encoding="utf-8")
        self.plan.update(truth_sha256=evaluator.sha256(a.truth), history_sha256=evaluator.sha256(a.history))
        a.protocol.write_text(json.dumps(self.plan), encoding="utf-8")
        a.protocol_sha256 = evaluator.sha256(a.protocol)

    def reject(self, reason):
        self.prepare()
        with self.assertRaisesRegex(ValueError, reason):
            evaluator.evaluate(self.args)
        self.stop.assert_not_called()

    def test_direct_reaches_metadata_boundary(self):
        self.prepare()
        with self.assertRaises(TablesChecked):
            evaluator.evaluate(self.args)
        self.verify.assert_called_once_with(self.args.result, expected_manifest_sha256=self.args.manifest_sha256)
        self.stop.assert_called_once_with(self.args.result / "probabilities.npz")

    def test_weighted_rejected_even_at_equal_counts(self):
        for n in (3, 4, 2):
            with self.subTest(rows=n):
                self.summary.update(length_mode="weighted", input_unit="original_sequence", fragment_count=n)
                self.prediction.update(record_count=n, input={"record_count": n, "sha256": digest("parts")})
                self.make_rows(n)
                self.reject("Only direct")
                with self.assertRaisesRegex(ValueError, "Only direct"):
                    evaluator.bound_rows(self.args.truth, self.args.history, self.args.result, ["column"])

    def test_unknown_or_conflicting_units(self):
        for key, value in (("length_mode", None), ("input_unit", None), ("input_unit", "original_sequence"),
                           ("length_mode", "other"), ("weighted", {}), ("fragment_count", 3),
                           ("outputs", {"sequence_results.csv": digest("table")})):
            with self.subTest(key=key, value=value), patch.dict(self.summary, {key: value}):
                if value is None:
                    del self.summary[key]
                self.reject("Only direct")

    def test_missing_or_mismatched_input_identity(self):
        for identity in (None, {}, {"record_count": 3, "sha256": digest("wrong file")}):
            with self.subTest(identity=identity), patch.dict(self.prediction, input=identity):
                self.reject("direct input identity")

    def test_counts_including_wrong_aligned_row_total(self):
        for obj in (self.source, self.prediction, self.prediction["input"]):
            for value in (None, 4, 3.0, "3", True):
                with self.subTest(value=value), patch.dict(obj, record_count=value):
                    self.reject("record_count")
        self.make_rows(2)
        self.reject("Evaluation count")

    def test_order_identity_and_missing_rows(self):
        self.calls.reverse()
        self.reject("identity or order")
        self.make_rows(3)
        self.calls[0][1] = "other"
        self.reject("identity or order")
        self.make_rows(3)
        self.annotations[0][1] = digest("other")
        self.reject("identity or order")
        self.make_rows(3)
        for table, name in ((self.rows, "truth"), (self.calls, "inc_results"), (self.annotations, "input_annotations")):
            last = table.pop()
            self.reject(f"Missing row at index 2 in {name}")
            table.append(last)

    def test_missing_or_ambiguous_identity_column(self):
        for fields in (["row_index"], ["row_index", "Header", "Header"]):
            with self.subTest(fields=fields):
                self.prepare()
                self.write(self.args.result / "inc_results.csv", [fields, *self.calls])
                with self.assertRaisesRegex(ValueError, "identity column in inc_results"):
                    evaluator.evaluate(self.args)
                self.stop.assert_not_called()

    def test_duplicate_ids_or_digests(self):
        self.rows[1][1] = self.calls[1][1] = self.rows[0][1]
        self.reject("Repeated")
        self.make_rows(3)
        self.rows[1][3] = self.annotations[1][1] = self.rows[0][3]
        self.reject("Repeated")

    def test_stale_table_digest(self):
        self.prepare()
        self.args.truth.write_bytes(self.args.truth.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            evaluator.evaluate(self.args)
        self.verify.assert_not_called()
        self.stop.assert_not_called()
