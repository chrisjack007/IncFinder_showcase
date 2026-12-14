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


def _seal(run, extra=()):
    entries = []
    for name in ("probabilities.npz", "prediction.json", "features/features.json", *extra):
        path = run / name
        if path.is_file():
            entries.append({"path": name, "sha256": agg.sha256(path), "size_bytes": path.stat().st_size})
    (run / "artifact_manifest.json").write_text(
        json.dumps({"artifacts": entries}) + "\n", encoding="utf-8"
    )
    (run / "artifact_manifest.sha256").write_text(
        agg.sha256(run / "artifact_manifest.json") + "  artifact_manifest.json\n", encoding="ascii"
    )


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
        self.contract = agg.load_contract(None)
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
            "run_id": "test-run-id",
            "record_count": 3,
            "threshold_mode": "u05",
            "stage1_threshold": 0.5,
            "stage2_thresholds": self.contract["u05"],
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
        _seal(self.run)

    def tearDown(self):
        self._temporary.cleanup()

    def _run_from_prepared(self, prepared, directory):
        directory.mkdir()
        fragments = agg.read_tsv(prepared / "fragments.tsv")
        predicted = [fragment for fragment in fragments if fragment["predicted"] == "1"]
        stage1 = np.full(len(predicted), 0.8, dtype=np.float32)
        stage2 = np.zeros((len(predicted), 21), dtype=np.float32)
        np.savez(directory / "probabilities.npz", stage1=stage1, stage2=stage2)
        prediction = {
            "status": "PASS", "scientific_status": "RESEARCH_PREVIEW",
            "run_id": f"test-run-{directory.name}",
            "record_count": len(predicted), "threshold_mode": "u05",
            "stage1_threshold": 0.5, "stage2_thresholds": self.contract["u05"],
            "label_order": self.labels, "version": "0.5.0rc2.post10",
            "input": {"sha256": agg.sha256(prepared / "fragments.fasta"),
                      "record_count": len(predicted)},
        }
        (directory / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
        (directory / "features").mkdir()
        (directory / "features/features.json").write_text(
            json.dumps({"records": [{"record_id": fragment["fragment_id"],
                                     "length_bp": int(fragment["length_bp"])}
                                    for fragment in predicted]}), encoding="utf-8")
        _seal(directory)
        return directory

    def _legacy_tail_prepared(self) -> Path:
        """Materialize frozen v1 coordinates independently of today's planner."""
        sequence = ("ACGT" * 2550)[:10199]
        source = self.root / "legacy.fasta"
        source.write_text(f">legacy\n{sequence}\n", encoding="ascii")
        directory = self.root / "legacy-prepared"
        prepare.prepare(source, directory)
        rows = agg.read_tsv(directory / "fragments.tsv")
        parts = []
        start = 1
        for row, size in zip(rows, (5100, 5099)):
            stop = start + size - 1
            identifier = f"legacy:{start}-{stop}"
            row.update(
                fragment_id=identifier,
                start_bp=str(start),
                stop_bp=str(stop),
                length_bp=str(size),
                weight=format(size / len(sequence), ".17g"),
            )
            parts.append(f">{identifier}\n{sequence[start - 1:stop]}\n")
            start = stop + 1
        (directory / "fragments.fasta").write_text("".join(parts), encoding="ascii")
        with (directory / "fragments.tsv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        metadata = agg.read_json(directory / "prepare.json")
        metadata["method"] = "full_length_weighted_v1"
        metadata["rules"]["tail_merge"] = (
            "merge_short_tail_into_last_full_fragment_then_split_evenly"
        )
        metadata["outputs"] = {
            name: agg.sha256(directory / name) for name in metadata["outputs"]
        }
        (directory / "prepare.json").write_text(json.dumps(metadata), encoding="utf-8")
        return directory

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
        self.assertEqual(aggregation["method"], "full_length_weighted_v2")
        self.assertEqual(aggregation["rules"]["weights"], "fragment_length_over_original_length")
        self.assertNotIn("/original_length", aggregation["rules"]["stage2"])
        second = self.root / "independent-compare"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(second), "--compare", str(first)]), 0)
        rows = list((second / "verification.tsv").read_text(encoding="utf-8-sig").splitlines())
        self.assertEqual(len(rows), 22)

    def test_legacy_tail_round_trip_preserves_v1_and_stored_coordinates(self) -> None:
        """Independent replay retains old evidence rather than relabeling it v2."""
        prepared = self._legacy_tail_prepared()
        run = self._run_from_prepared(prepared, self.root / "legacy-run")
        stage2 = np.zeros((2, 21), dtype=np.float32)
        stage2[0, 0] = 1.0
        np.savez(
            run / "probabilities.npz",
            stage1=np.full(2, 0.75, dtype=np.float32),
            stage2=stage2,
        )
        _seal(run)
        before = {path: agg.sha256(path) for path in prepared.iterdir()}
        first = self.root / "legacy-results"
        second = self.root / "legacy-recomputed"
        for output, compare in ((first, []), (second, ["--compare", str(first)])):
            with self.subTest(output=output.name), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    agg.main([
                        "--prepared", str(prepared),
                        "--fragment-run", str(run),
                        "--output", str(output),
                        *compare,
                    ]),
                    0,
                )
            aggregation = agg.read_json(output / "aggregation.json")
            self.assertEqual(aggregation["method"], "full_length_weighted_v1")
            rows = agg.read_tsv_csv(output / "sequence_results.csv")
            self.assertAlmostEqual(float(rows[0][self.labels[0]]), 5100 / 10199)
            self.assertEqual(rows[0]["predicted_labels"], self.labels[0])
        self.assertEqual(before, {path: agg.sha256(path) for path in prepared.iterdir()})
        self.assertEqual(
            [int(row["length_bp"]) for row in agg.read_tsv(prepared / "fragments.tsv")],
            [5100, 5099],
        )

    def test_cli_rejects_unknown_method_and_mismatched_tail_rule(self) -> None:
        """A wrong method identity is rejected before writing derived results."""
        path = self.prepared / "prepare.json"
        baseline = agg.read_json(path)
        for method in ("full_length_weighted_v3", "full_length_weighted_v1"):
            with self.subTest(method=method):
                metadata = json.loads(json.dumps(baseline))
                metadata["method"] = method
                path.write_text(json.dumps(metadata), encoding="utf-8")
                output = self.root / f"bad-{method}"
                with contextlib.redirect_stderr(io.StringIO()):
                    code = agg.main([
                        "--prepared", str(self.prepared),
                        "--fragment-run", str(self.run),
                        "--output", str(output),
                    ])
                self.assertEqual(code, 2)
                self.assertFalse(output.exists())

    def test_compare_rejects_mismatched_published_method(self) -> None:
        """Even equal numeric outputs cannot validate mismatched method IDs."""
        published = self.root / "published-method"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main([
                "--prepared", str(self.prepared),
                "--fragment-run", str(self.run),
                "--output", str(published),
            ]), 0)
        metadata = agg.read_json(published / "aggregation.json")
        metadata["method"] = "full_length_weighted_v1"
        (published / "aggregation.json").write_text(
            json.dumps(metadata), encoding="utf-8"
        )
        output = self.root / "wrong-method-check"
        with contextlib.redirect_stderr(io.StringIO()):
            code = agg.main([
                "--prepared", str(self.prepared),
                "--fragment-run", str(self.run),
                "--output", str(output),
                "--compare", str(published),
            ])
        self.assertEqual(code, 2)
        self.assertFalse(output.exists())

    def test_cli_rejects_mismatched_fragment_run_method(self) -> None:
        """A source aggregation cannot contradict the prepared method identity."""
        metadata = {
            "method": "full_length_weighted_v1",
            "fragment_run": {"input_sha256": agg.sha256(self.prepared / "fragments.fasta")},
        }
        (self.run / "aggregation.json").write_text(
            json.dumps(metadata), encoding="utf-8"
        )
        _seal(self.run, extra=("aggregation.json",))
        output = self.root / "wrong-source-method"
        with contextlib.redirect_stderr(io.StringIO()):
            code = agg.main([
                "--prepared", str(self.prepared),
                "--fragment-run", str(self.run),
                "--output", str(output),
            ])
        self.assertEqual(code, 2)
        self.assertFalse(output.exists())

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
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertNotEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(output), "--compare", str(tampered)]), 0)
        self.assertFalse(output.exists())

    def test_fresh_run_uses_sealed_id_and_rejects_conflicting_ids(self):
        prediction_path = self.run / "prediction.json"
        prediction = json.loads(prediction_path.read_bytes())
        run_id = prediction.pop("run_id")
        manifest_path = self.run / "artifact_manifest.json"
        for explicit_id in (None, "different-run"):
            with self.subTest(explicit_id=explicit_id):
                if explicit_id is not None:
                    prediction["run_id"] = explicit_id
                prediction_path.write_text(json.dumps(prediction), encoding="utf-8")
                _seal(self.run)
                manifest = json.loads(manifest_path.read_bytes())
                manifest["run_id"] = run_id
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                (self.run / "artifact_manifest.sha256").write_text(
                    agg.sha256(manifest_path) + "  artifact_manifest.json\n", encoding="ascii"
                )
                if explicit_id is None:
                    loaded, *_ = agg.load_fragment_run(self.run)
                    self.assertEqual(loaded["run_id"], run_id)
                else:
                    with self.assertRaisesRegex(ValueError, "Run ID differs"):
                        agg.load_fragment_run(self.run)

    def test_fragment_reader_reconciles_scientific_status_with_sealed_summary(self):
        prediction_path = self.run / "prediction.json"
        summary_path = self.run / "run_summary.json"
        prediction = agg.read_json(prediction_path)
        for status, equivalent in (("FROZEN_REFERENCE", "FROZEN_REFERENCE"),
                                   ("RESEARCH_PREVIEW", "NOT_ESTABLISHED")):
            with self.subTest(scientific_status=status):
                prediction["scientific_status"] = status
                agg.write_json(prediction_path, prediction)
                summary = {"run_id": prediction["run_id"], "prediction": {"scientific_status": status},
                           "scientific_equivalence": equivalent}
                agg.write_json(summary_path, summary)
                _seal(self.run, ("run_summary.json",))
                loaded, *_ = agg.load_fragment_run(self.run)
                self.assertEqual(loaded["scientific_status"], status)
                for invalid in (dict(summary, prediction={"scientific_status": "OTHER"}),
                                dict(summary, scientific_equivalence=None)):
                    agg.write_json(summary_path, invalid)
                    _seal(self.run, ("run_summary.json",))
                    with self.assertRaisesRegex(ValueError, "scientific status"):
                        agg.load_fragment_run(self.run)
                _seal(self.run)
                with self.assertRaisesRegex(ValueError, "does not seal run_summary.json"):
                    agg.load_fragment_run(self.run)

    def test_removed_status_argument_is_rejected_before_work(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                      "--output", str(self.root / "rejected"), "--scientific-status", "FROZEN_REFERENCE"])
        self.assertEqual(error.exception.code, 2)
        self.assertFalse((self.root / "rejected").exists())

    def test_explicit_contract_and_manifest_must_match(self):
        for option, value in (("--contract", str(self.root / "absent")),
                              ("--manifest-sha256", "0" * 64)):
            with self.subTest(option=option):
                out = self.root / "rejected"
                with contextlib.redirect_stderr(io.StringIO()):
                    code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                     "--output", str(out), option, value])
                self.assertEqual(code, 2)
                self.assertFalse(out.exists())

    def test_method_must_agree_with_recorded_boundaries(self):
        directory = self._legacy_tail_prepared()
        plan, records, fragments = agg.load_prepared(directory)
        plan["method"] = "full_length_weighted_v2"
        plan["rules"]["tail_merge"] = "split_last_full_fragment_then_append_short_tail_to_second_half"
        with self.assertRaisesRegex(ValueError, "coordinates"):
            agg.verify_coordinates(plan, records, fragments)

    def test_cli_rejects_missing_input_digest(self):
        prediction = json.loads((self.run / "prediction.json").read_bytes())
        prediction.pop("input", None)
        (self.run / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
        _seal(self.run)
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                            "--output", str(self.root / "bad")])
        self.assertEqual(code, 2)

    def test_cli_rejects_missing_matrix_shape(self):
        prediction = json.loads((self.run / "prediction.json").read_bytes())
        prediction["record_count"] = 2
        (self.run / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
        _seal(self.run)
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                            "--output", str(self.root / "bad")])
        self.assertEqual(code, 2)

    def test_cli_rejects_conflicting_input_digests(self):
        prediction = json.loads((self.run / "prediction.json").read_bytes())
        prediction["input_sha256"] = "0" * 64
        (self.run / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
        _seal(self.run)
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                            "--output", str(self.root / "conflict")])
        self.assertEqual(code, 2)

    def test_counts_uses_original_records_not_representatives(self):
        records = [
            {"record_id": "a", "representative_id": "a", "status": "predicted"},
            {"record_id": "b", "representative_id": "b", "status": "predicted"},
            {"record_id": "a-copy", "representative_id": "a", "status": "predicted"},
        ]
        result = {"scores": [0.0] * 21, "gate": True, "labels": [0] * 21, "failed": []}
        counts = agg.counts(records, {"a": result, "b": dict(result)})
        self.assertEqual(counts["record_count"], 3)
        self.assertEqual(counts["predicted_records"], 3)
        self.assertEqual(counts["unique_predicted_records"], 2)
        self.assertEqual(counts["duplicates"], 1)

    def test_cli_rejects_threshold_boundary_and_nonfinite_fields(self):
        run = self.run
        published = self.root / "boundary-published"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(published)]), 0)
        table = published / "sequence_results.csv"
        with table.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream)); fields = list(rows[0])
        boundary = self.root / "boundary"
        shutil.copytree(published, boundary)
        with (boundary / "sequence_results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            rows[0][self.labels[0]] = "0.49999995"
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
        output = self.root / "boundary-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(output), "--compare", str(boundary)]), 0)
        self.assertFalse(output.exists())
        stage_bad = self.root / "bad-stage1"
        shutil.copytree(published, stage_bad)
        with (stage_bad / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream)); fields = list(rows[0])
        rows[0]["stage1_weighted"] = "0.49999995"
        with (stage_bad / "sequence_results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
        output = self.root / "bad-stage1-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(output), "--compare", str(stage_bad)]), 0)
        self.assertFalse(output.exists())
        fragment_bad = self.root / "bad-fragment-finite"
        shutil.copytree(published, fragment_bad)
        path = fragment_bad / "fragment_scores.tsv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream, delimiter="\t")); fields = list(rows[0])
        rows[0]["weight"] = "nan"
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
        output = self.root / "bad-fragment-finite-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertNotEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(output), "--compare", str(fragment_bad)]), 0)
        self.assertFalse(output.exists())
        for field in ("stage1_weighted", "scored_length_ratio"):
            with self.subTest(field=field):
                bad = self.root / f"bad-{field}"
                shutil.copytree(published, bad)
                with (bad / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
                    bad_rows = list(csv.DictReader(stream)); bad_fields = list(bad_rows[0])
                bad_rows[0][field] = "nan"
                with (bad / "sequence_results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=bad_fields, lineterminator="\n")
                    writer.writeheader(); writer.writerows(bad_rows)
                output = self.root / f"bad-{field}-out"
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertNotEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                              "--output", str(output), "--compare", str(bad)]), 0)
                self.assertFalse(output.exists())

    def test_cli_rejects_bad_published_fields_and_missing_compare(self):
        published = self.root / "published"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(published)]), 0)
        for field, value in (("result", "WRONG"), ("final_status", "Inc_classified"), ("gate_pass", "0")):
            with self.subTest(field=field):
                tampered = self.root / f"bad-{field}"
                shutil.copytree(published, tampered)
                table = tampered / "sequence_results.csv"
                with table.open(encoding="utf-8-sig", newline="") as stream:
                    rows = list(csv.DictReader(stream)); fields = list(rows[0])
                rows[0][field] = value
                with table.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                    writer.writeheader(); writer.writerows(rows)
                output = self.root / f"bad-{field}-out"
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertNotEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                              "--output", str(output), "--compare", str(tampered)]), 0)
                self.assertFalse(output.exists())
        duplicate = self.root / "duplicate"
        shutil.copytree(published, duplicate)
        table = duplicate / "sequence_results.csv"
        with table.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream)); fields = list(rows[0])
        rows.append(dict(rows[0]))
        with table.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
        output = self.root / "duplicate-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(output), "--compare", str(duplicate)]), 2)
        self.assertFalse(output.exists())
        no_aggregation = self.root / "no-aggregation"
        shutil.copytree(published, no_aggregation)
        (no_aggregation / "aggregation.json").unlink()
        output = self.root / "no-aggregation-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(output), "--compare", str(no_aggregation)]), 2)
        self.assertFalse(output.exists())
        bad_counts = self.root / "bad-counts"
        shutil.copytree(published, bad_counts)
        data = json.loads((bad_counts / "aggregation.json").read_bytes())
        data["counts"]["predicted_records"] += 1
        (bad_counts / "aggregation.json").write_text(json.dumps(data), encoding="utf-8")
        output = self.root / "bad-counts-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(output), "--compare", str(bad_counts)]), 2)
        self.assertFalse(output.exists())
        missing = self.root / "missing-compare"
        output = self.root / "missing-compare-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(self.run),
                                      "--output", str(output), "--compare", str(missing)]), 2)
        self.assertFalse(output.exists())

    def test_cli_rejects_swapped_label_order_and_thresholds(self):
        for field, mutate in (
            ("label_order", lambda values: [values[1], values[0], *values[2:]]),
            ("stage2_thresholds", lambda values: [values[0] + 0.01, *values[1:]]),
        ):
            with self.subTest(field=field):
                run = self.root / f"bad-{field}"
                shutil.copytree(self.run, run)
                prediction = json.loads((run / "prediction.json").read_bytes())
                prediction[field] = mutate(list(prediction[field]))
                (run / "prediction.json").write_text(json.dumps(prediction), encoding="utf-8")
                _seal(run)
                with contextlib.redirect_stdout(io.StringIO()):
                    code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                    "--output", str(self.root / f"out-{field}")])
                self.assertEqual(code, 2)

    def test_cli_rejects_replaced_probability_matrix_without_reseal(self):
        run = self.root / "replaced-matrix"
        shutil.copytree(self.run, run)
        with np.load(run / "probabilities.npz") as arrays:
            stage1 = np.array(arrays["stage1"], copy=True)
            stage2 = np.array(arrays["stage2"], copy=True)
        stage1[0] = 0.1
        np.savez(run / "probabilities.npz", stage1=stage1, stage2=stage2)
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                            "--output", str(self.root / "replaced-out")])
        self.assertEqual(code, 2)

    def test_cli_rejects_unsealed_identity_files(self):
        run = self.root / "identity"
        shutil.copytree(self.run, run)
        digest = json.loads((run / "prediction.json").read_bytes())["input"]["sha256"]
        aggregation = {"fragment_run": {"input_sha256": digest},
                       "prepared": {"fragments_fasta_sha256": digest}}
        (run / "aggregation.json").write_text(json.dumps(aggregation), encoding="utf-8")
        _seal(run, extra=("aggregation.json",))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(self.root / "identity-ok")]), 0)
        aggregation["note"] = "modified after sealing"
        (run / "aggregation.json").write_text(json.dumps(aggregation), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(self.root / "identity-bad")]), 2)
        self.assertFalse((self.root / "identity-bad").exists())

    def test_cli_rejects_unsealed_csv_identity_and_missing_manifest_seal(self):
        run = self.root / "csv-identity"
        shutil.copytree(self.run, run)
        (run / "features/features.json").unlink()
        rows = [{"Header": row["fragment_id"], "length_bp": row["length_bp"]}
                for row in agg._run_rows(self.run, json.loads((self.run / "prediction.json").read_bytes()))[0]]
        with (run / "inc_results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["Header", "length_bp"], lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
        _seal(run, extra=("inc_results.csv",))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(self.root / "csv-ok")]), 0)
        with (run / "inc_results.csv").open(encoding="utf-8-sig", newline="") as stream:
            written = list(csv.DictReader(stream))
        written[0]["length_bp"] = str(int(written[0]["length_bp"]) + 1)
        with (run / "inc_results.csv").open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["Header", "length_bp"], lineterminator="\n")
            writer.writeheader(); writer.writerows(written)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(self.root / "csv-bad")]), 2)
        (run / "artifact_manifest.sha256").unlink()
        _seal(run)
        (run / "artifact_manifest.sha256").unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                                      "--output", str(self.root / "no-seal")]), 2)

    def test_cli_rejects_missing_artifact_manifest(self):
        run = self.root / "no-manifest"
        shutil.copytree(self.run, run)
        (run / "artifact_manifest.json").unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(run),
                            "--output", str(self.root / "no-manifest-out")])
        self.assertEqual(code, 2)

    def test_cli_rejects_swapped_run_row_order(self):
        swapped = self.root / "swapped"
        shutil.copytree(self.run, swapped)
        path = swapped / "features/features.json"
        features = json.loads(path.read_bytes())
        features["records"] = list(reversed(features["records"]))
        path.write_text(json.dumps(features), encoding="utf-8")
        _seal(swapped)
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
        _seal(partial)
        with contextlib.redirect_stdout(io.StringIO()):
            code = agg.main(["--prepared", str(self.prepared), "--fragment-run", str(partial),
                            "--output", str(self.root / "partial-out")])
        self.assertEqual(code, 2)

    def test_historical_compare_preserves_columns_and_rejects_changed_count(self):
        source = self.root / "old.fasta"
        source.write_text(">ok\n" + "ACGT" * 75 + "\n>tiny\nACGT\n", encoding="ascii")
        prepared = self.root / "old-prepared"
        prepare.prepare(source, prepared)
        run = self._run_from_prepared(prepared, self.root / "old-run")
        prediction = agg.read_json(run / "prediction.json")
        prediction["version"] = "0.5.0rc2.post18"
        agg.write_json(run / "prediction.json", prediction)
        _seal(run)
        old = self.root / "old-table"
        base = ["--prepared", str(prepared), "--fragment-run", str(run)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main([*base, "--output", str(old)]), 0)
        metadata = agg.read_json(old / "aggregation.json")
        metadata.pop("output_schema_version")
        current = list(metadata["sequence_results_fields"])
        metadata["counts"].pop("unique_predicted_records")
        fields = [name for name in current[:-3] if name != "length_mode"] + ["scientific_status"]
        metadata["sequence_results_fields"] = fields
        details = old / "fragment_scores.tsv"
        with details.open(encoding="utf-8-sig", newline="") as stream:
            saved = list(csv.reader(stream, delimiter="\t"))
        with details.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
            writer.writerow([*saved[0], "scientific_status"])
            writer.writerows([*row, prediction["scientific_status"]] for row in saved[1:])
        metadata["fragment_scores_fields"].append("scientific_status")
        metadata["outputs"]["fragment_scores.tsv"] = agg.sha256(details)
        self.assertEqual(len(fields), 39)
        table = old / "sequence_results.csv"
        rows = agg.read_tsv_csv(table)
        for row in rows:
            row["scientific_status"] = prediction["scientific_status"]
        for count, version, expected in (
            ("0", "0.5.0rc2.post18", 0), ("NA", "0.5.0rc2.post18", 1),
            ("0", "0.5.0rc2.post20", 2), ("0", "0.5.0rc2.post15", 2),
        ):
            with self.subTest(version=version, count=count):
                rows[1]["predicted_label_count"] = count
                with table.open("w", encoding="utf-8-sig", newline="") as handle:
                    writer = csv.DictWriter(handle, fields, extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(rows)
                metadata["fragment_run"]["software_version"] = version
                metadata["outputs"]["sequence_results.csv"] = agg.sha256(table)
                agg.write_json(old / "aggregation.json", metadata)
                output = self.root / f"compared-{count}-{version}"
                before = {f: agg.sha256(f) for f in old.iterdir()}
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    code = agg.main([*base, "--compare", str(old), "--output", str(output)])
                self.assertEqual(code, expected)
                self.assertEqual(before, {f: agg.sha256(f) for f in old.iterdir()})
                if code:
                    self.assertFalse(output.exists())
                else:
                    checked = agg.read_tsv_csv(output / "sequence_results.csv")
                    self.assertEqual(list(checked[0]), current)
                    self.assertEqual(checked[1]["length_mode"], "weighted")
                    self.assertEqual(checked[1]["predicted_label_count"], "NA")
                    self.assertEqual(checked[1]["status"], "skipped_below_minimum")
                    self.assertEqual(agg.read_json(output / "aggregation.json")["sequence_results_fields"], current)

    def test_cli_keeps_skipped_record_with_normal_records(self):
        mixed = self.root / "mixed.fasta"
        mixed.write_text(
            ">long1\n" + ("ACGT" * 6250) + "\n"
            ">long2\n" + ("TGCA" * 5000) + "\n"
            ">short\n" + ("ACGT" * 37) + "\n",
            encoding="ascii",
        )
        mixed_prepared = self.root / "mixed-prepared"
        prepare.prepare(mixed, mixed_prepared)
        mixed_run = self._run_from_prepared(mixed_prepared, self.root / "mixed-run")
        first = self.root / "mixed-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(mixed_prepared), "--fragment-run", str(mixed_run),
                                      "--output", str(first)]), 0)
        with (first / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["record_id"] for row in rows], ["long1", "long2", "short"])
        self.assertEqual(rows[2]["status"], "skipped_below_minimum")
        self.assertEqual(rows[2]["final_status"], "NA")
        self.assertEqual([rows[2][label] for label in self.labels], ["NA"] * 21)

        normal = self.root / "normal.fasta"
        normal.write_text(
            ">long1\n" + ("ACGT" * 6250) + "\n"
            ">long2\n" + ("TGCA" * 5000) + "\n",
            encoding="ascii",
        )
        normal_prepared = self.root / "normal-prepared"
        prepare.prepare(normal, normal_prepared)
        normal_run = self._run_from_prepared(normal_prepared, self.root / "normal-run")
        normal_out = self.root / "normal-out"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(normal_prepared), "--fragment-run", str(normal_run),
                                      "--output", str(normal_out)]), 0)
        with (normal_out / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
            normal_rows = list(csv.DictReader(stream))
        for mixed_row, normal_row in zip(rows[:2], normal_rows):
            for field in ("status", "stage1_weighted", "scored_length_ratio", "gate_pass",
                          "predicted_labels", "final_status", *self.labels):
                self.assertEqual(mixed_row[field], normal_row[field], (field, mixed_row["record_id"]))
        compared = self.root / "mixed-compare"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(agg.main(["--prepared", str(mixed_prepared), "--fragment-run", str(mixed_run),
                                      "--output", str(compared), "--compare", str(first)]), 0)
        report = json.loads((compared / "verification.json").read_bytes())
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["mismatches"], [])
        for name, mutate in (
            ("swap", lambda rows: rows.reverse()),
            ("duplicate", lambda rows: rows.append(dict(rows[0]))),
            ("curated-short", lambda rows: rows[2].update({self.labels[0]: "0.5"})),
        ):
            with self.subTest(name=name):
                tampered = self.root / f"mixed-{name}"
                shutil.copytree(first, tampered)
                table = tampered / "sequence_results.csv"
                with table.open(encoding="utf-8-sig", newline="") as stream:
                    tampered_rows = list(csv.DictReader(stream)); fields = list(tampered_rows[0])
                mutate(tampered_rows)
                with table.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                    writer.writeheader(); writer.writerows(tampered_rows)
                output = self.root / f"mixed-{name}-out"
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertNotEqual(agg.main(["--prepared", str(mixed_prepared), "--fragment-run", str(mixed_run),
                                                 "--output", str(output), "--compare", str(tampered)]), 0)
                self.assertFalse(output.exists())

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

