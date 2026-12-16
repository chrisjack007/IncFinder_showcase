"""Compare a frozen-feature prediction to the independent 0.5.0rc2 RF reference."""
import argparse
import json
from pathlib import Path

import numpy as np


FIXTURE = Path(__file__).resolve().parent / "fixtures"


def check_result(result_dir, mode):
    reference = json.loads((FIXTURE / "expected_output_rc2.json").read_text(encoding="utf-8"))
    summary = json.loads((result_dir / "details/07_provenance/run_summary.json").read_text(encoding="utf-8"))
    identities = reference["source_files"]
    if (summary["output_schema_version"] != 4 or "scientific_equivalence" in summary
            or summary["prediction"]["threshold_mode"] != mode
            or summary["input"]["sha256"] != identities["reference.fasta"]["sha256"]
            or summary["features_sha256"] != identities["features.npy"]["sha256"]):
        raise ValueError("Result does not match the frozen input, features and requested threshold mode")

    decisions = reference["modes"][mode]
    with np.load(FIXTURE / "expected_rc2.npz", allow_pickle=False) as frozen:
        expected = {key: frozen[key] for key in ("stage1", "stage2", "gate")}
    for key, dtype in (("labels", np.uint8), ("internal_status", "<U12"),
                       ("external_unclassified", bool), ("external_classified", bool)):
        expected[key] = np.asarray(decisions[key], dtype=dtype)

    with np.load(result_dir / "details/03_prediction/probabilities.npz", allow_pickle=False) as actual:
        for key, values in expected.items():
            np.testing.assert_array_equal(actual[key], values, strict=True, err_msg=key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_dir", type=Path)
    parser.add_argument("--threshold-mode", required=True, choices=("ct", "u05"))
    args = parser.parse_args()
    check_result(args.result_dir, args.threshold_mode)
    print(f"Frozen RF reference ({args.threshold_mode}): PASS")
