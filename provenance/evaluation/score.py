"""Score verified direct output only (one input record per row). Weighted output is unsupported."""

import argparse
import csv
import hashlib
from itertools import zip_longest
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "NT_V3_650M_TSRF_SW"
sys.path.insert(0, str(ENGINE))
from ntv3_tsrf.artifact_manifest import verify_artifacts
from ntv3_tsrf.classify import decide
from ntv3_tsrf.common import load_thresholds
from ntv3_tsrf.run_record import publish_output
from ntv3_tsrf.output_metadata import WEIGHTED_RESULT_FILES, load_output_metadata


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def check_sha(path, expected):
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected) or sha256(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path.name}")


def result_path(root, name):
    if (root / "details").is_dir():
        from ntv3_tsrf.result_layout import member
        return member(root, name)
    return root / name


def direct_count(summary):
    """Confirm the row unit before opening any of the three row tables."""
    outputs = summary.get("outputs", {})
    if (summary.get("length_mode") != "direct" or summary.get("input_unit") != "one_sequence_record"
            or "weighted" in summary or "fragment_count" in summary
            or not isinstance(outputs, dict)
            or any(name in outputs for name in WEIGHTED_RESULT_FILES
                   if name != "sequence_results.csv" or summary.get("output_schema_version") != 4)
            or (summary.get("output_schema_version") == 4 and "sequence_results.csv" not in outputs)):
        raise ValueError("Only direct results with input_unit=one_sequence_record are supported. "
                         "Weighted, unknown or conflicting row units cannot be evaluated, even at equal counts.")
    source, prediction = summary["input"], summary["prediction"]
    declared = prediction.get("input")
    if (not isinstance(declared, dict) or not re.fullmatch(r"[0-9a-f]{64}", source.get("sha256") or "")
            or declared.get("sha256") != source["sha256"]):
        raise ValueError("Missing or mismatched direct input identity in prediction.input")
    count = source.get("record_count")
    for item in (source, prediction, declared):
        value = item.get("record_count")
        if type(value) is not int or value <= 0 or value != count:
            raise ValueError("Inconsistent or missing direct record_count in the sealed prediction")
    return count


def bound_rows(truth, history, result, labels, *, summary=None):
    if summary is None:
        summary = read_json(result_path(result, "run_summary.json"))
    expected = direct_count(summary)
    ids, sequences, groups, binary = set(), set(), [], []
    with truth.open(encoding="utf-8-sig", newline="") as raw, \
         (result_path(result, "inc_results.csv")).open(encoding="utf-8-sig", newline="") as calls, \
         (result_path(result, "input_annotations.tsv")).open(encoding="utf-8-sig", newline="") as annotations:
        reference = csv.DictReader(raw, delimiter="\t")
        if reference.fieldnames != ["row_index", "Header", "group_id", "sequence_sha256", *labels]:
            raise ValueError("Truth columns must use the exact frozen label order")
        predictions = csv.DictReader(calls)
        identities = csv.DictReader(annotations, delimiter="\t")
        for table, reader, column in (("inc_results.csv", predictions, "Header"),
                                      ("input_annotations.tsv", identities, "sequence_sha256")):
            fields = reader.fieldnames or []
            if fields.count("row_index") != 1 or fields.count(column) != 1:
                raise ValueError(f"Missing or repeated identity column in {table}: expected row_index and {column}")
        for index, values in enumerate(zip_longest(reference, predictions, identities)):
            if None in values:
                names = ("truth", "inc_results.csv", "input_annotations.tsv")
                missing = ", ".join(name for name, value in zip(names, values) if value is None)
                raise ValueError(f"Missing row at index {index} in {missing}")
            row, prediction, info = values
            header, group, digest = row["Header"], row["group_id"], row["sequence_sha256"]
            if (None in row or None in prediction or None in info or not header or not group or group != group.strip() or not re.fullmatch(r"[0-9a-f]{64}", digest or "")
                    or row["row_index"] != str(index) or prediction["row_index"] != str(index)
                    or info["row_index"] != str(index) or header != prediction["Header"]
                    or digest != info["sequence_sha256"]):
                raise ValueError(f"Truth/prediction identity or order mismatch at row {index}")
            if header in ids or digest in sequences:
                raise ValueError(f"Repeated header or normalized sequence in evaluation at row {index}")
            if any(row[name] not in ("0", "1") for name in labels):
                raise ValueError(f"Unknown truth label at row {index}; use adjudicated 0 or 1 only")
            ids.add(header)
            sequences.add(digest)
            groups.append(group)
            binary.append([int(row[name]) for name in labels])
    if len(groups) != expected:
        raise ValueError("Evaluation count does not match the sealed prediction")
    if len(set(groups)) < 2:
        raise ValueError("At least two independent source groups are required for group resampling")
    group_set, splits = set(groups), {}
    with history.open(encoding="utf-8-sig", newline="") as raw:
        reference = csv.DictReader(raw, delimiter="\t")
        if reference.fieldnames != ["split", "group_id", "sequence_sha256"]:
            raise ValueError("Expected historical split, group_id and sequence_sha256 columns")
        for index, row in enumerate(reference):
            split, group, digest = row["split"], row["group_id"], row["sequence_sha256"]
            if (None in row or split not in ("train", "development", "prior_holdout") or not group or group != group.strip()
                    or not re.fullmatch(r"[0-9a-f]{64}", digest or "")):
                raise ValueError(f"Invalid historical identity at row {index}")
            if group in group_set or digest in sequences:
                raise ValueError(f"Historical group or normalized sequence overlaps evaluation at historical row {index}")
            splits[split] = splits.get(split, 0) + 1
    if not {"train", "prior_holdout"} <= splits.keys():
        raise ValueError("The historical inventory must cover training and the previously examined holdout")
    return np.asarray(binary, dtype=bool), groups, splits


def ratio(numerator, denominator):
    return np.divide(numerator, denominator, out=np.zeros_like(numerator, dtype=float), where=denominator != 0)


def f1s(counts):
    tp, fp, fn = counts
    return ratio(2 * tp.sum(), 2 * tp.sum() + fp.sum() + fn.sum()), ratio(2 * tp, 2 * tp + fp + fn)


def score(truth, groups, stage1, stage2, labels, thresholds):
    if stage1.shape != (len(groups),) or truth.shape != (len(groups), len(labels)):
        raise ValueError("Prediction and truth row/label dimensions differ")
    unique, indices = np.unique(groups, return_inverse=True)
    modes = {}
    for mode, cutoffs in (("ct", thresholds), ("u05", [0.5] * len(labels))):
        calls = decide(stage1, stage2, cutoffs)["labels"].astype(bool)
        # The entire truth matrix participates, including every gate-rejected row.
        group_counts = np.zeros((len(unique), 3, len(labels)), dtype=np.int64)
        for index, flags in enumerate((truth & calls, ~truth & calls, truth & ~calls)):
            np.add.at(group_counts[:, index, :], indices, flags)
        counts = group_counts.sum(axis=0)
        tp, fp, fn = counts
        micro, per_f1 = f1s(counts)
        precision, recall = ratio(tp, tp + fp), ratio(tp, tp + fn)
        generator = np.random.default_rng(20261123)
        intervals = []
        for _ in range(1000):
            draw = generator.integers(len(unique), size=len(unique))
            sampled = np.bincount(draw, minlength=len(unique)) @ group_counts.reshape(len(unique), -1)
            boot_micro, boot_per = f1s(sampled.reshape(3, len(labels)))
            intervals.append([float(boot_micro), float(boot_per.mean())])
        bounds = np.percentile(intervals, [2.5, 97.5], axis=0)
        modes[mode] = {
            "TP": int(tp.sum()), "FP": int(fp.sum()), "FN": int(fn.sum()),
            "precision": float(ratio(tp.sum(), tp.sum() + fp.sum())),
            "recall": float(ratio(tp.sum(), tp.sum() + fn.sum())),
            "micro_f1": float(micro), "macro_f1": float(per_f1.mean()),
            "micro_f1_95": bounds[:, 0].tolist(), "macro_f1_95": bounds[:, 1].tolist(),
            "per_label": [{"label": label, "threshold": float(cutoffs[i]), "reference_positive": int(tp[i] + fn[i]),
                           "tp": int(tp[i]), "fp": int(fp[i]), "fn": int(fn[i]), "precision": float(precision[i]),
                           "recall": float(recall[i]), "f1": float(per_f1[i])} for i, label in enumerate(labels)],
        }
    return modes


def evaluate(args):
    check_sha(args.protocol, args.protocol_sha256)
    plan = read_json(args.protocol)
    check_sha(Path(__file__), plan['evaluator_sha256'])
    for key in ("evaluation_id", "dataset_version", "cohort_source", "truth_source", "history_source",
                "group_definition", "registration_reference"):
        if not isinstance(plan.get(key), str) or not plan[key].strip():
            raise ValueError(f"Missing preregistration field: {key}")
    if plan.get("evidence_type") not in ("external_cohort", "synthetic_method_check"):
        raise ValueError("Declare external_cohort or synthetic_method_check as evidence_type")
    release = read_json(ROOT / "distribution/native_release.json")
    if (plan["schema_version"] != 1 or plan["release_tag"] != release["tag"]
            or plan["model_version"] != release["model_version"]):
        raise ValueError("Protocol schema, software or frozen model version mismatch")
    config = ENGINE / "config"
    for filename in ("contract.json", "thresholds.tsv", "assets.json"):
        check_sha(config / filename, plan["config_sha256"][filename])
    check_sha(args.truth, plan["truth_sha256"])
    check_sha(args.history, plan["history_sha256"])
    manifest = verify_artifacts(args.result, expected_manifest_sha256=args.manifest_sha256)
    summary = read_json(result_path(args.result, "run_summary.json"))
    contract, prediction = read_json(config / "contract.json"), summary["prediction"]
    labels = contract["labels"]
    if (manifest["kind"] != "run" or manifest["run_id"] != summary["run_id"]
            or summary["version"] != release["engine_version"] or summary["execution_status"] != "PASS"
            or summary["input"]["sha256"] != plan["input_sha256"] or prediction["label_order"] != labels
            or summary["contract_sha256"] != plan["config_sha256"]["contract.json"]
            or summary["assets"]["manifest_sha256"] != plan["config_sha256"]["assets.json"]):
        raise ValueError("The sealed prediction does not match the preregistered identities")
    truth, groups, splits = bound_rows(args.truth, args.history, args.result, labels, summary=summary)
    probabilities = result_path(args.result, "probabilities.npz")
    metadata = load_output_metadata(probabilities)
    if metadata["label_order"] != labels or metadata["threshold_mode"] != prediction["threshold_mode"]:
        raise ValueError("Probability metadata differs from the sealed label order or threshold mode")
    thresholds = load_thresholds(contract)
    with np.load(probabilities, allow_pickle=False) as arrays:
        stage1, stage2 = arrays["stage1"], arrays["stage2"]
        if not np.array_equal(arrays["gate"], stage1 >= 0.5):
            raise ValueError("Stored gate differs from frozen Stage 1 decision")
        actual = decide(stage1, stage2, thresholds if prediction["threshold_mode"] == "ct" else [0.5] * len(labels))
        if not np.array_equal(arrays["labels"], actual["labels"]):
            raise ValueError("Stored calls differ from the recorded threshold mode")
        modes = score(truth, groups, stage1, stage2, labels, thresholds)
    return {"schema_version": 1, "evaluation_id": plan["evaluation_id"], "dataset_version": plan["dataset_version"],
            "evidence_type": plan["evidence_type"], "run_id": summary["run_id"], "release": release["tag"], "model_version": release["model_version"],
            "protocol_sha256": args.protocol_sha256,
            "source_manifest_sha256": args.manifest_sha256, "truth_sha256": plan["truth_sha256"],
            "input_sha256": plan["input_sha256"], "history_sha256": plan["history_sha256"],
            "config_sha256": plan["config_sha256"], "evaluator_sha256": sha256(Path(__file__)),
            "numpy_version": np.__version__, "probabilities_sha256": sha256(result_path(args.result, "probabilities.npz")),
            "rows": len(groups), "groups": len(set(groups)), "history_rows": splits,
            "gate_rejected": int(np.count_nonzero(stage1 < 0.5)), "bootstrap_replicates": 1000,
            "bootstrap_seed": 20261123, "modes": modes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("protocol", "truth", "history", "result"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--protocol-sha256", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True, help="New metrics JSON file; parent directory must exist")
    args = parser.parse_args()
    try:
        report = evaluate(args)
        payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        with TemporaryDirectory(dir=args.output.parent) as stage:
            staged = Path(stage) / 'metrics.json'
            staged.write_bytes(payload.encode('utf-8'))
            publish_output(staged, args.output)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(2, f"Evaluation failed: {exc}\n")
    print(f"{report['rows']} rows, {report['groups']} groups; metrics: {args.output}")
