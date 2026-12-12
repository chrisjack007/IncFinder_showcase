"""Regression cases for the two independent release reports."""

from copy import deepcopy
from pathlib import Path
import tempfile
import contextlib
import io
import unittest
from unittest.mock import patch

from history_difference import differences
from repeatability import CHECKS, RULE, evaluate, identities, run, read, verify_receipt


def paired_results():
    ids = ["a", "b", "c", "d"]
    rows = [{"id": key, "sha256": key, "gate": 1, "labels": []} for key in ids[:3]]
    runs = [
        {
            "run_id": name,
            "fragments": ids,
            "sequences": deepcopy(rows),
            "environment": {"cuda": True},
            "valid_stage2": 42,
        }
        for name in ("one", "two")
    ]
    data = {
        "incomparable_reasons": [],
        "weighted_method": [RULE["method"]] * 2,
        "length_mode": ["weighted"] * 2,
        "arrays": {},
        "status": "different",
        "xlsx": {"status": "different"},
        "embedding": {
            "shape": [4, 1536],
            "status": "identical",
            "tolerance": None,
            "dtype": "float32",
            "different_elements": 0,
            "outside_tolerance_rows": [],
            "max_abs_difference": 0.0,
        },
    }
    for key in ("stage1", "stage2", "gate", "labels"):
        shape = [4] if key in ("stage1", "gate") else [4, 21]
        data["arrays"][key] = {
            "structure_equal": True,
            "equal": True,
            "baseline_shape": shape,
            "candidate_shape": shape,
            "different_elements": 0,
            "different_rows": [],
            "max_abs_difference": 0.0,
            "nan_mask_equal": True,
            "nan_mask_rows": [],
        }
    return data, runs


class RepeatabilityTests(unittest.TestCase):
    def test_two_distinct_environments_and_four_distinct_runs(self):
        from repeatability import verify_environments

        def pair(minor, ids):
            return (
                {"python_minor": minor, "linux_lock_sha256": minor},
                {"status": "PASS", "runs": [{"run_id": name} for name in ids]},
            )

        first, second = pair("3.11", ["a", "b"]), pair("3.12", ["c", "d"])
        with patch("repeatability.sha", return_value="digest"):
            for receipts in ([first, first], [second, first], [first, pair("3.12", ["b", "c"])]):
                with (
                    patch("repeatability.verify_receipt", side_effect=receipts),
                    self.assertRaises(ValueError),
                ):
                    verify_environments(Path("."), Path("test"))
            with patch("repeatability.verify_receipt", side_effect=[first, second]):
                self.assertEqual(verify_environments(Path("."), Path("test"))["status"], "PASS")

    def test_lock_belongs_to_the_installed_python(self):
        from repeatability import verify_runtime, RELEASE

        source = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW/environments"
        with (
            patch("repeatability.tarfile.open"),
            patch(
                "repeatability.member",
                side_effect=lambda archive, name: (source / Path(name).name).read_bytes(),
            ),
        ):
            for minor, lock in RELEASE["runtime_locks"].items():
                lines = (source / lock["filename"]).read_text().splitlines()
                deps = [
                    {
                        "name": "python" if "/python-3." in line else "package",
                        "version": minor + ".1",
                        "sha256": line.split("#")[-1],
                    }
                    for line in lines
                    if line.startswith("https://")
                ]
                self.assertEqual(verify_runtime(None, minor, deps), lock)
                with self.assertRaises(ValueError):
                    verify_runtime(None, "3.12" if minor == "3.11" else "3.11", deps)
                deps[0]["sha256"] = "incorrect"
                with self.assertRaises(ValueError):
                    verify_runtime(None, minor, deps)

    def test_optional_workbook_is_not_decisive(self):
        checks = evaluate(*paired_results())
        self.assertEqual(set(checks), set(CHECKS))
        self.assertTrue(all(c["equal"] for c in checks.values()))

    def test_any_probability_difference_fails_even_when_labels_match(self):
        for key in ("stage1", "stage2"):
            raw, runs = paired_results()
            raw["arrays"][key].update(
                equal=False, different_elements=1, different_rows=[1], max_abs_difference=1e-16
            )
            checks = evaluate(raw, runs)
            self.assertTrue(checks["labels"]["equal"])
            self.assertFalse(checks[key]["equal"])

    def test_mask_gate_and_original_decisions_are_independent(self):
        raw, runs = paired_results()
        raw["arrays"]["stage2"]["nan_mask_equal"] = False
        raw["arrays"]["gate"]["equal"] = False
        runs[1]["sequences"][0]["gate"] = 0
        runs[1]["sequences"][1]["labels"] = ["IncFIA"]
        results = evaluate(raw, runs)
        for key in ("stage2_missing", "gate", "sequence_gate", "sequence_labels"):
            self.assertFalse(results[key]["equal"])

    def test_missing_or_unaligned_is_incomparable(self):
        raw, runs = paired_results()
        raw["embedding"] = {"status": "unavailable"}
        with self.assertRaises(ValueError):
            evaluate(raw, runs)
        with self.assertRaises(ValueError):
            identities([], [], [])
        raw, runs = paired_results()
        runs[1]["fragments"] = list(reversed(runs[0]["fragments"]))
        with self.assertRaises(ValueError):
            evaluate(raw, runs)

    def test_missing_file_is_never_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "pair"
            with (
                patch("repeatability.register", return_value={"commands": []}),
                patch("repeatability.check_pair", side_effect=FileNotFoundError("features.npy")),
            ):
                with self.assertRaises(FileNotFoundError):
                    run(None, None, output)
            self.assertEqual(read(output / "repeatability.json")["status"], "NOT_COMPARABLE")
            with self.assertRaises(FileNotFoundError):
                verify_receipt(output, Path(temp) / "missing")

    def test_gate_only_counts_once_without_label_changes(self):
        _, runs = paired_results()
        old, new = (r["sequences"] for r in runs)
        new[0]["gate"] = 0
        summary = differences(new, old, ["A", "B"])
        self.assertEqual(summary["changed_fraction"], 1 / 3)
        self.assertEqual(summary["gates"]["pass_to_fail"], ["a"])
        self.assertEqual(summary["label_counts"]["A"], {"gained": 0, "lost": 0})
        self.assertEqual(summary["judgment"], "未建立适用标准")
        self.assertEqual(summary["cause"], "原因未确认")

    def test_joint_changes_count_once_and_use_registered_standard(self):
        _, runs = paired_results()
        old, new = (r["sequences"] for r in runs)
        old[1]["gate"] = 0
        new[1]["labels"] = ["A", "B"]
        summary = differences(
            new, old, ["A", "B"], {"source": "test", "metric": "changed_fraction", "maximum": 0}
        )
        self.assertEqual(summary["changed_count"], 1)
        self.assertEqual(summary["gates"]["fail_to_pass"], ["b"])
        for key in ("A", "B"):
            self.assertEqual(summary["labels"][key]["gained"], ["b"])
        self.assertEqual(summary["positive_counts"]["A"], {"reference": 0, "current": 1})
        self.assertEqual(summary["judgment"], "超出接受范围")

    def test_missing_and_ambiguous_do_not_enter_denominator(self):
        _, runs = paired_results()
        old, new = (r["sequences"] for r in runs)
        old[0]["labels"] = ["A"]
        result = differences(new, [old[0], old[1], old[1]], ["A"])
        self.assertEqual(result["missing"], ["c"])
        self.assertEqual(result["conflicts"], ["b"])
        self.assertEqual(result["changed_fraction"], 1)
        self.assertEqual(result["labels"]["A"]["lost"], ["a"])
        self.assertIsNone(differences(new, [], ["A"])["changed_fraction"])

    def test_signing_requires_evidence_before_key_use(self):
        import sign_release

        with (
            tempfile.TemporaryDirectory() as temp,
            patch("sign_release.verify_files"),
            patch("sign_release.subprocess.run") as external,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            argv = ["sign_release.py", temp, "--key", "unused"]
            with patch("sys.argv", argv), self.assertRaises(SystemExit):
                sign_release.main()
            with (
                patch("sys.argv", argv + ["--repeatability", temp]),
                self.assertRaises(FileNotFoundError),
            ):
                sign_release.main()
            external.assert_not_called()
