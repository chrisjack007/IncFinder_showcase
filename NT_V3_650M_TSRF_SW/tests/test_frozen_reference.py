"""Exercise the documented frozen-result check for both generations of RF output."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from check_frozen_rf import FIXTURE, check_result


class FrozenReferenceChecks(unittest.TestCase):
    def test_documented_check_accepts_current_outputs_and_rejects_history(self):
        for mode in ("ct", "u05"):
            for current in (True, False):
                with self.subTest(mode=mode, current=current), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    npz = "expected_rc2.npz" if current else "expected.npz"
                    decision_file = "expected_output_rc2.json" if current else "expected_output_v2.json"
                    data = json.loads((FIXTURE / decision_file).read_text(encoding="utf-8"))
                    decision = data["modes"][mode]
                    with np.load(FIXTURE / npz, allow_pickle=False) as frozen:
                        arrays = {key: frozen[key] for key in ("stage1", "stage2", "gate")}
                    for key in ("external_classified", "external_unclassified", "internal_status"):
                        arrays[key] = np.asarray(decision[key])
                    arrays["labels"] = np.asarray(decision["labels"], dtype=np.uint8)
                    (root / "details/03_prediction").mkdir(parents=True)
                    (root / "details/07_provenance").mkdir()
                    np.savez(root / "details/03_prediction/probabilities.npz", **arrays)
                    files = data["source_files"]
                    summary = {
                        "output_schema_version": 4, "prediction": {"threshold_mode": mode},
                        "input": {"sha256": files["reference.fasta"]["sha256"]},
                        "features_sha256": files["features.npy"]["sha256"],
                    }
                    (root / "details/07_provenance/run_summary.json").write_text(json.dumps(summary), encoding="utf-8")
                    if current:
                        check_result(root, mode)
                        with self.assertRaises(ValueError):
                            check_result(root, "ct" if mode == "u05" else "u05")
                    else:
                        with self.assertRaises(AssertionError):
                            check_result(root, mode)
