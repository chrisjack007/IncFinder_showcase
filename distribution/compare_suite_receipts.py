"""Compare selected checks in two IncFinder_Test receipts, without running a suite."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

REQUIRED = {
    "engine": (
        "test_candidate_contracts.CandidateTests.test_recovery_keeps_failures_missing_and_ids_intact",
        "test_reproduction_workflow.ReproductionWorkflowTests.test_AC1_legacy_archive_must_have_recorded_parameters",
        "test_reproduction_workflow.ReproductionWorkflowTests.test_AC1_archive_replay_binds_source_and_archive_without_requiring_local_history",
        "test_prediction_inputs.PredictionInputsTest.test_dry_run_never_reserves_directory",
        "test_batch_receipts.BatchReceiptTests.test_interrupted_batch_preserves_finished_cancelled_and_pending",
        "test_external_table_units.TableUnitTests.test_weighted_rejected_even_at_equal_counts",
    ),
    "distribution": (
        "test_repeatability.RepeatabilityTests.test_two_distinct_environments_and_four_distinct_runs",
        "test_receipt_check.ReceiptTests.test_reject_changed_file",
        "test_reproducible_metadata.ReproducibleMetadataTests."
        "test_info_permissions_are_independent_of_umask_and_payload_modes_are_preserved",
    ),
}


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate receipt field")
    return dict(pairs)


def outcomes(data):
    if data.get("schema") != 1 or data["suite"] not in REQUIRED or data["diagnostics"] != []:
        raise ValueError("Wrong suite, schema or discovery error")
    for key, width in (("source_sha", 40), ("tree", 40), ("overlay_sha256", 64)):
        if not re.fullmatch("[a-f0-9]{%d}" % width, data[key]):
            raise ValueError(f"Invalid {key}")
    if not isinstance(data["cases"], dict):
        raise ValueError("Invalid cases")
    counts = []
    for field in ("discovered_ids", "executed_ids"):
        names = data[field]
        if not isinstance(names, list) or not all(isinstance(x, str) for x in names):
            raise ValueError(f"Invalid {field}")
        counts.append(Counter(names))
    return {
        name: (
            data["cases"].get(name, {}).get("status", "NOT_RUN")
            if all(count[name] == 1 for count in counts)
            else "MISSING_OR_DUPLICATE"
        )
        for name in REQUIRED[data["suite"]]
    }


def compare(local, hosted):
    left, right = outcomes(local), outcomes(hosted)
    for field in ("suite", "source_sha", "tree", "overlay_sha256"):
        if local[field] != hosted[field]:
            raise ValueError(f"Cannot compare different {field}")
    # Standalone suites use "local". The combined runner adds uuid4().hex.
    if not re.fullmatch(r"local(?:-[0-9a-f]{32})?", local["run_id"]):
        raise ValueError("Expected a local receipt and a hosted run ID")
    if not re.fullmatch(r"[1-9][0-9]*", hosted["run_id"]):
        raise ValueError("Expected a local receipt and a hosted run ID")
    for receipt in (local, hosted):
        if not re.fullmatch(r"[1-9][0-9]*", receipt["run_attempt"]):
            raise ValueError("Expected a positive run attempt")
    rows = [{"case": name, "local": left[name], "hosted": right[name]} for name in left]
    return {
        "suite": local["suite"],
        "source_sha": local["source_sha"],
        "local_run": local["run_id"],
        "hosted_run": hosted["run_id"],
        "attempt": hosted["run_attempt"],
        "platforms": [x["platform"] for x in (local, hosted)],
        "interpreters": [x["python"] for x in (local, hosted)],
        "selected_cases": rows,
        "passed": all(r["local"] == r["hosted"] == "PASS" for r in rows),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("local", type=Path)
    parser.add_argument("hosted", type=Path)
    args = parser.parse_args()
    try:
        report = compare(
            *(
                json.loads(p.read_bytes(), object_pairs_hook=unique)
                for p in (args.local, args.hosted)
            )
        )
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
