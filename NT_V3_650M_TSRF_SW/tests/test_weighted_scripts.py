"""Independent front-end and back-end scripts for full-length weighted results."""
import contextlib
import csv
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "distribution"))

import aggregate_inc_scores as agg
import prepare_inc_fragments as prepare

CONTRACT = json.loads((ROOT / "NT_V3_650M_TSRF_SW/config/contract.json").read_bytes())


def _labels():
    return CONTRACT["labels"]


def _write_long(path):
    # The sequence content is irrelevant to the aggregation arithmetic.
    sequence = ("ACGT" * 6250)[:25000]
    path.write_text(">qc_long\n" + sequence + "\n", encoding="ascii")
    return path


class WeightedScriptTests(unittest.TestCase):
    def test_qc_long_fixture_identity(self):
        import hashlib
        path = ROOT / "distribution/fixtures/qc_long_25000.fasta"
        lines = path.read_text(encoding="ascii").splitlines()
        self.assertEqual(lines[0], ">qc_long_25000")
        self.assertEqual(len("".join(lines[1:])), 25000)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "f436f388130739b92dade565641f582bedf114b10b253bfd668ff009f7d0f1cc")

    def test_candidate_package_wires_both_independent_tools(self):
        text = (ROOT / "distribution/build_native.py").read_text(encoding="utf-8")
        for name in ("share/incfinder-launcher/tools/prepare_inc_fragments.py",
                     "share/incfinder-launcher/tools/aggregate_inc_scores.py"):
            self.assertIn(name, text)

    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix="incfinder-weighted-scripts-")
        self.root = Path(self._temporary.name)
        self.source = _write_long(self.root / "input.fasta")
        self.prepared = self.root / "prepared"
        prepare.prepare(self.source, self.prepared)
        self.labels = _labels()
        self.run = self.root / "run"
        self.run.mkdir()
        stage1 = np.asarray([0.8, 0.25, 0.9], dtype=np.float32)
        stage2 = np.full((3, 21), np.nan, dtype=np.float32)
        stage2[0, :] = 0.0
        stage2[0, 0] = 0.90
        stage2[2, :] = 0.0
        stage2[2, 0] = 0.60
        np.savez(self.run / "probabilities.npz", stage1=stage1, stage2=stage2)
        prediction = {
            "status": "PASS",
            "scientific_status": "RESEARCH_PREVIEW",
            "record_count": 3,
            "threshold_mode": "ct",
            "stage1_threshold": 0.5,
            "stage2_thresholds": [0.5] * 21,
            "label_order": self.labels,
            "version": "0.5.0rc2.post7",
            "assets": {"manifest_sha256": "0" * 64},
            "input": {"sha256": agg.sha256(self.prepared / "fragments.fasta")},
        }
        (self.run / "prediction.json").write_text(
            json.dumps(prediction, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        fragments = agg.read_tsv(self.prepared / "fragments.tsv")
        predicted = [fragment for fragment in fragments if fragment["predicted"] == "1"]
        (self.run / "features").mkdir()
        (self.run / "features/features.json").write_text(
            json.dumps({"records": [{"record_id": fragment["fragment_id"],
                                     "length_bp": int(fragment["length_bp"])}
                                    for fragment in predicted]}) + "\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self._temporary.cleanup()

    def test_hand_example_matches_documented_arithmetic(self):
        prepared, records, fragments = agg.load_prepared(self.prepared)
        prediction, stage1, stage2, _run_input, _rows = agg.load_fragment_run(self.run)
        results = agg.compute(records, fragments, stage1, stage2, self.labels,
                              prediction["stage2_thresholds"], prediction)
        result = results["qc_long"]
        self.assertAlmostEqual(result["stage1"], 0.60, delta=1e-7)
        self.assertAlmostEqual(result["ratio"], 0.60, delta=1e-7)
        self.assertAlmostEqual(result["scores"][0], 0.48, delta=1e-7)
        self.assertEqual(result["gate"], True)
        self.assertEqual(result["status"], "Inc_no_call")
        self.assertEqual([fragment["length_bp"] for fragment in fragments], ["10000", "10000", "5000"])

    def test_cli_writes_three_results_and_round_trips(self):
        first = self.root / "independent"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(first)]), 0)
        for name in ("sequence_results.csv", "fragment_scores.tsv", "aggregation.json"):
            self.assertTrue((first / name).is_file(), name)
        aggregation = json.loads((first / "aggregation.json").read_bytes())
        self.assertEqual(aggregation["schema"], 2)
        self.assertEqual(aggregation["rules"]["weights"], "fragment_length_over_original_length")
        self.assertNotIn("/original_length", aggregation["rules"]["stage2"])
        second = self.root / "independent-compare"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(second), "--compare", str(first)]), 0)
        rows = list((second / "verification.tsv").read_text(encoding="utf-8-sig").splitlines())
        self.assertEqual(len(rows), 22)

    def test_cli_detects_a_tampered_support_score(self):
        published = self.root / "published"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(published)]), 0)
        tampered = self.root / "tampered"
        shutil.copytree(published, tampered)
        table = tampered / "sequence_results.csv"
        with table.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
            fields = rows[0].keys()
        rows[0][self.labels[0]] = "0.47"
        with table.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(fields), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        output = self.root / "tamper-check"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(output), "--compare", str(tampered)]), 1)
        report = json.loads((output / "verification.json").read_bytes())
        self.assertEqual(report["status"], "FAIL")
        self.assertTrue(report["mismatches"])

    def test_cli_rejects_missing_input_digest(self):
        prediction = json.loads((self.run / "prediction.json").read_bytes())
        prediction.pop("input", None)
        (self.run / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                            "--output", str(self.root / "bad")])
        self.assertEqual(code, 2)

    def test_cli_rejects_missing_matrix_shape(self):
        prediction = json.loads((self.run / "prediction.json").read_bytes())
        prediction["record_count"] = 2
        (self.run / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                            "--output", str(self.root / "bad")])
        self.assertEqual(code, 2)

    def test_cli_rejects_swapped_run_row_order(self):
        swapped = self.root / "swapped"
        shutil.copytree(self.run, swapped)
        path = swapped / "features/features.json"
        features = json.loads(path.read_bytes())
        features["records"] = list(reversed(features["records"]))
        path.write_text(json.dumps(features), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(swapped),
                            "--output", str(self.root / "swapped-out")])
        self.assertEqual(code, 2)

    def test_cli_rejects_partial_gate_rejection(self):
        partial = self.root / "partial"
        shutil.copytree(self.run, partial)
        with np.load(partial / "probabilities.npz") as arrays:
            stage1 = np.array(arrays["stage1"], copy=True)
            stage2 = np.array(arrays["stage2"], copy=True)
        stage2[1, :] = np.nan
        stage2[1, 0] = 0.1
        np.savez(partial / "probabilities.npz", stage1=stage1, stage2=stage2)
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(partial),
                            "--output", str(self.root / "partial-out")])
        self.assertEqual(code, 2)

    def test_cli_rejects_cross_paired_prepared_and_run(self):
        other = self.root / "other.fasta"
        other.write_text(">other\n" + ("TGCA" * 6250)[:25000] + "\n", encoding="ascii")
        prepare.prepare(other, self.root / "other-prepared")
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.root / "other-prepared"), "--fragment-run",
                             str(self.run), "--output", str(self.root / "cross")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
