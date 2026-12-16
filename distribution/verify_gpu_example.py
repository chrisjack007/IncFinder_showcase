"""Verify the two records of a CUDA example against this signed installation."""
import argparse
import csv
import hashlib
import math
import re
import sys
from pathlib import Path

import numpy as np
from ntv3_tsrf import __version__
from ntv3_tsrf.common import ROOT, read_json


def fail(message):
    raise ValueError(message)


def verify(args):
    from ntv3_tsrf.result_layout import member
    from ntv3_tsrf.output_metadata import verify_result_metadata
    from ntv3_tsrf.sequence_table import scoring_columns

    run = args.result
    package = Path(__file__).resolve().parents[3]
    reference_path = package / "examples/expected_outputs/raw_cpu.json"
    release = read_json(args.release_json)
    if release["version"] != __version__ or hashlib.sha256(reference_path.read_bytes()).hexdigest() != release["reference_sha256"]:
        fail("installed engine or frozen example differs from the signed release")
    reference = read_json(reference_path)
    report = read_json(args.summary)
    run_id = report["run_id"]
    summary = read_json(member(run, "run_summary.json"))
    if not run_id or summary["version"] != __version__ or summary["length_mode"] != "direct":
        fail("expected the official direct example for this release")
    if report["execution_status"] != "PASS" or summary["execution_status"] != "PASS":
        fail("official example did not complete")
    if summary["input"]["sha256"] != reference["input_sha256"]["fasta"]:
        fail("official FASTA digest differs")
    devices = [summary["encoder_hardware"][key] for key in ("model_device", "input_device", "output_device")]
    if (summary["embedding_device"] != "cuda" or report["embedding_device"] != "cuda"
            or len(set(devices)) != 1 or not re.fullmatch(r"cuda:\d+", devices[0])):
        fail("expected the model, input and output on the same CUDA device")
    if summary.get("run_id") != run_id:
        fail("run ID differs from the example output")
    verify_result_metadata(run, summary, read_json(member(run, "prediction.json")))
    contract = read_json(ROOT / "config/contract.json")
    labels = [str(label) for label in contract.get("labels") or []]
    if len(labels) != 21 or len(set(labels)) != 21:
        fail("frozen contract does not declare 21 unique labels")
    expected = reference["platforms"]["linux"]["ct"]["arrays"]; identifiers = reference["record_ids"]
    if len(identifiers) != 2:
        fail("frozen reference must contain exactly two records")
    with np.load(member(run, "probabilities.npz"), allow_pickle=False) as arrays:
        for name in ("stage1", "stage2", "gate", "labels"):
            if name not in arrays.files:
                fail(f"probabilities.npz lacks {name}")
            actual = arrays[name]; target = expected[name]
            if name in ("stage1", "stage2"):
                if actual.dtype.kind != "f":
                    fail(f"{name} must be floating point, got {actual.dtype}")
                target = np.asarray([math.nan if value is None else value for value in target], dtype=np.float64)
                if actual.shape != target.shape:
                    fail(f"{name} shape differs")
                if name == "stage2":
                    if not np.array_equal(np.isnan(actual), np.isnan(target)):
                        fail(f"{name} missing-value mask differs")
                    if not np.allclose(actual[~np.isnan(actual)], target[~np.isnan(target)], rtol=1e-5, atol=1e-6):
                        fail(f"{name} differs")
                elif not np.array_equal(actual.astype(np.float64), target):
                    fail(f"{name} differs")
            else:
                if actual.dtype.kind not in ("b", "i", "u"):
                    fail(f"{name} must be boolean or integer, got {actual.dtype}")
                target = np.asarray(target)
                if actual.shape != target.shape:
                    fail(f"{name} shape differs")
                if not np.array_equal(actual, target):
                    fail(f"{name} differs")
    with (member(run, "inc_label_predictions.csv")).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != scoring_columns(labels)["inc_label_predictions.csv"]:
            fail("inc_label_predictions.csv headers differ from contract")
        names = [key for key in reader.fieldnames if key in labels]
        rows = list(reader)
    with (member(run, "inc_results.csv")).open(encoding="utf-8-sig", newline="") as stream:
        results = list(csv.DictReader(stream))
    if names != labels:
        fail("inc_label_predictions.csv class order differs from the frozen contract")
    if len(rows) != len(results) or len(rows) != len(identifiers):
        fail("both result tables must contain exactly the reference record count")
    if [row["Header"] for row in rows] != identifiers:
        fail("inc_label_predictions.csv row IDs differ")
    if [row["Header"] for row in results] != identifiers:
        fail("inc_results.csv row IDs differ")
    for index, row in enumerate(rows):
        if [int(row[name]) for name in names] != [int(value) for value in expected["labels"][index]]:
            fail(f"row {index} labels differ")
        if row["gate_pass"] != str(int(expected["gate"][index])):
            fail(f"row {index} label-table gate differs")
    for index, row in enumerate(results):
        flags = [int(value) for value in expected["labels"][index]]; calls = ";".join(name for name, flag in zip(names, flags) if flag)
        gate = int(expected["gate"][index]); count = sum(flags)
        final_status = "Inc_classified" if calls else "Inc_unclassified"
        result = calls if calls else "Inc Unclassified"
        internal = ("Inc_called" if calls else "Inc_no_call") if gate else "Unclassified"
        checks = {
            "Result": result, "final_status": final_status,
            "predicted_label_count": str(count), "predicted_labels": calls,
            "gate_pass": str(gate), "internal_status": internal,
        }
        for field, expected_value in checks.items():
            if row[field] != expected_value:
                fail(f"row {index} {field} differs")

    print("2/2 OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, add_help=False, allow_abbrev=False)
    parser.add_argument("-h", "--h", "--help", action="help", help="Show options and exit")
    parser.add_argument("--result", required=True, type=Path)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--release-json", required=True, type=Path)
    try:
        verify(parser.parse_args())
    except (OSError, ValueError, TypeError, KeyError, IndexError) as error:
        sys.exit(f"2/2 FAILED: {error}")
