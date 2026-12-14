"""Independently aggregate full-length weighted IncFinder results.

This is the independent back-end named in the linux.6 rectification plan.  It
recomputes the three weighted result tables from a prepared fragment directory
and a fragment Run, without calling the package's aggregation function.  It can
also compare its output with a published Run and emit the 21-class verification
table used by the acceptance receipt.
"""

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np

_SOURCE_ENGINE = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
if _SOURCE_ENGINE.is_dir():
    sys.path.insert(0, str(_SOURCE_ENGINE))

STAGE1_THRESHOLD = 0.5
TOLERANCE = 1e-7
LABEL_COUNT = 21
SEQUENCE_RESULTS = "sequence_results.csv"
FRAGMENT_SCORES = "fragment_scores.tsv"
AGGREGATION = "aggregation.json"
_TAIL_RULES = {
    "full_length_weighted_v1": "merge_short_tail_into_last_full_fragment_then_split_evenly",
    "full_length_weighted_v2": "split_last_full_fragment_then_append_short_tail_to_second_half",
}


def read_json(path):
    return json.loads(Path(path).read_bytes())


def write_json(path, value):
    Path(path).write_text(
        json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def read_tsv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def flat(value):
    return "NA" if value is None else format(float(value), ".17g")


def _fasta_ids(path):
    identifiers = []
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith(">"):
                identifiers.append(line[1:].strip().split()[0])
    return identifiers


def prepared_method(prepare):
    """Return the recorded method after checking its corresponding tail rule."""
    method = prepare.get("method")
    if not isinstance(method, str) or method not in _TAIL_RULES:
        raise ValueError("Unknown prepared weighted method")
    if (prepare.get("rules") or {}).get("tail_merge") != _TAIL_RULES[method]:
        raise ValueError("Prepared tail rule differs from the recorded method")
    return method


def verify_coordinates(prepare, records, fragments):
    method = prepared_method(prepare)
    lower, upper = prepare["length_range_bp"]
    if not 0 < lower < upper:
        raise ValueError("Invalid fragment length range")
    groups = _record_fragments(fragments)
    for record in records:
        parent = record["record_id"]
        if parent != record["representative_id"] or record["status"] == "skipped_below_minimum":
            continue
        length = int(record["length_bp"])
        rows = groups.pop(parent, [])
        full, tail = divmod(length, upper)
        count = full + int(bool(tail))
        if not rows or len(rows) != count or int(record["fragment_count"]) != count:
            raise ValueError(f"{parent}: missing or extra coordinates for the recorded length")
        split_tail = full > 0 and 0 < tail < lower
        stop = 0
        for index, row in enumerate(rows):
            size = tail if index == full else upper
            if split_tail and index >= full - 1:
                first = (upper + (tail if method == "full_length_weighted_v1" else 0) + 1) // 2
                size = first if index == full - 1 else upper + tail - first
            start, stop = stop + 1, stop + size
            weight = float(row["weight"])
            if (
                not lower <= size <= upper
                or int(row["segment_index"]) != index + 1
                or int(row["length_bp"]) != size
                or int(row["start_bp"]) != start
                or int(row["stop_bp"]) != stop
                or not math.isfinite(weight)
                or abs(weight - size / length) > 1e-12
            ):
                raise ValueError(f"{parent}: coordinates or weight differ from the recorded method")
    if groups:
        raise ValueError("Prepared fragments have unknown representatives")


def load_prepared(directory):
    directory = Path(directory)
    prepare = read_json(directory / "prepare.json")
    records = read_tsv(directory / "records.tsv")
    fragments = read_tsv(directory / "fragments.tsv")
    verify_coordinates(prepare, records, fragments)
    if set(prepare.get("outputs") or {}) != {"fragments.fasta", "records.tsv", "fragments.tsv"}:
        raise ValueError("Unexpected or missing prepared file")
    for name, expected in prepare["outputs"].items():
        if sha256(directory / name) != expected:
            raise ValueError(f"Prepared file SHA-256 mismatch: {name}")
    if len(records) != prepare["record_count"]:
        raise ValueError("records.tsv count differs from prepare.json")
    if len(fragments) != prepare["representative_fragment_count"]:
        raise ValueError("fragments.tsv count differs from prepare.json")
    predicted = [fragment["fragment_id"] for fragment in fragments if fragment["predicted"] == "1"]
    if _fasta_ids(directory / "fragments.fasta") != predicted:
        raise ValueError("fragments.fasta order differs from predicted fragments.tsv rows")
    return prepare, records, fragments


def _member(directory, name):
    if (directory / "details").is_dir():
        from ntv3_tsrf.result_layout import member

        return member(directory, name)
    return directory / name


def _key(path):
    if path.startswith(("details/", "scoring/")):
        from ntv3_tsrf.result_layout import logical

        return logical(path)
    return path


def _run_input_sha256(directory, prediction):
    candidates = [
        (prediction.get("input") or {}).get("sha256")
        if isinstance(prediction.get("input"), dict)
        else None,
        prediction.get("input_sha256"),
    ]
    source = "prediction.json"
    aggregation_path = _member(directory, AGGREGATION)
    if aggregation_path.is_file():
        aggregation = read_json(aggregation_path)
        fragment_run = aggregation.get("fragment_run") or {}
        aggregation_candidates = [
            fragment_run.get("input_sha256"),
            (aggregation.get("prepared") or {}).get("fragments_fasta_sha256"),
        ]
        if any(aggregation_candidates):
            source = AGGREGATION
        candidates.extend(aggregation_candidates)
    values = {str(value) for value in candidates if value}
    if len(values) > 1:
        raise ValueError("Fragment Run declares conflicting fragment input SHA-256 values")
    if not values:
        raise ValueError(
            "Fragment Run has no trusted fragment input SHA-256; cannot bind the prepared fragments"
        )
    return values.pop(), source


def _run_rows(directory, prediction):
    features_path = _member(directory, "features/features.json")
    rows = []
    source = None
    if features_path.is_file():
        source = "features/features.json"
        records = read_json(features_path).get("records")
        if not isinstance(records, list):
            raise ValueError("features.json does not declare an ordered records list")
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise ValueError("features.json record is not an object")
            identifier = (
                record.get("record_id") or record.get("fragment_id") or record.get("header")
            )
            if not identifier:
                raise ValueError(f"features.json row {index} has no record identifier")
            rows.append(
                {
                    "fragment_id": str(identifier),
                    "length_bp": record.get("length_bp", record.get("length")),
                }
            )
    else:
        for name in ("inc_results.csv", "inc_label_predictions.csv"):
            path = _member(directory, name)
            if path.is_file():
                source = name
                rows = [
                    {"fragment_id": row["Header"], "length_bp": row.get("length_bp")}
                    for row in read_tsv_csv(path)
                ]
                break
    if not rows:
        raise ValueError(
            "Fragment Run has no ordered row identity (features.json or a result table)"
        )
    if len({row["fragment_id"] for row in rows}) != len(rows):
        raise ValueError("Fragment Run row identifiers are not unique")
    return rows, source


def read_tsv_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _contract_directory(argument):
    candidates = []
    if argument:
        path = Path(argument)
        directory = path.parent if path.name == "contract.json" else path
        if not all((directory / name).is_file() for name in ("contract.json", "thresholds.tsv")):
            raise ValueError(f"Explicit frozen contract is incomplete: {argument}")
        return directory
    if os.environ.get("INCFINDER_CONTRACT"):
        candidates.append(Path(os.environ["INCFINDER_CONTRACT"]))
    candidates.extend(
        [
            Path(__file__).resolve().parents[3] / "config",
            Path.cwd() / "config",
            Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW/config",
        ]
    )
    for candidate in candidates:
        if (candidate / "contract.json").is_file() and (candidate / "thresholds.tsv").is_file():
            return candidate
    raise ValueError(
        "Frozen contract not found; pass --contract CONFIG_DIR containing contract.json and thresholds.tsv"
    )


def load_contract(argument):
    directory = _contract_directory(argument)
    contract = read_json(directory / "contract.json")
    if (
        contract.get("rf", {}).get("stage1_threshold") != STAGE1_THRESHOLD
        or contract["rf"].get("threshold_operator") != ">="
    ):
        raise ValueError("Incompatible frozen Stage 1 threshold or comparison operator")
    labels = [str(label) for label in contract["labels"]]
    if len(labels) != LABEL_COUNT or len(set(labels)) != LABEL_COUNT:
        raise ValueError("Frozen contract must declare 21 unique labels")
    rows = read_tsv(directory / "thresholds.tsv")
    if len(rows) != LABEL_COUNT:
        raise ValueError("Frozen thresholds.tsv must declare 21 rows")
    ordered = sorted(rows, key=lambda row: int(row["label_order"]))
    threshold_labels = [row["label_name"] for row in ordered]
    if threshold_labels != labels:
        raise ValueError("Frozen threshold labels differ from contract labels")
    ct = [float(row["threshold"]) for row in ordered]
    return {"labels": labels, "ct": ct, "u05": [STAGE1_THRESHOLD] * LABEL_COUNT}


def _manifest_entries(directory):
    path = _member(directory, "artifact_manifest.json")
    if not path.is_file():
        raise ValueError(
            "Fragment Run has no artifact_manifest.json; cannot seal the probability matrix"
        )
    manifest = read_json(path)
    entries = {}
    for index, artifact in enumerate(manifest.get("artifacts") or []):
        if not isinstance(artifact, dict) or not artifact.get("path") or not artifact.get("sha256"):
            raise ValueError(f"artifact_manifest.json row {index} lacks path or sha256")
        entries[_key(str(artifact["path"]).lstrip("./"))] = str(artifact["sha256"])
    if len(entries) != len(manifest.get("artifacts") or []):
        raise ValueError("artifact_manifest.json contains duplicate paths")
    seal_path = _member(directory, "artifact_manifest.sha256")
    if not seal_path.is_file():
        raise ValueError(
            "Fragment Run has no artifact_manifest.sha256; cannot verify the sealed manifest"
        )
    fields = seal_path.read_text(encoding="ascii").split()
    if not fields or sha256(path) != fields[0]:
        raise ValueError("artifact_manifest.sha256 does not match artifact_manifest.json")
    return manifest.get("run_id"), entries


def verify_manifest(directory, entries, required):
    for name in dict.fromkeys(required):
        expected = entries.get(name)
        if expected is None:
            raise ValueError(f"artifact_manifest.json does not seal {name}")
        if sha256(_member(directory, name)) != expected:
            raise ValueError(f"Sealed artifact SHA-256 mismatch: {name}")


def verified_run(directory, expected_digest, expected_id):
    """Check the original inventory before trusting any Run metadata."""
    manifest = read_json(_member(directory, "artifact_manifest.json"))
    if (
        set(manifest) == {"artifacts"}
        and not (_member(directory, "run_summary.json")).is_file()
        and expected_digest is None
        and expected_id is None
    ):
        # Numerical fixtures without a producer inventory can only be compared as tables.
        return None
    from ntv3_tsrf.artifact_manifest import verify_published_artifacts

    return verify_published_artifacts(
        directory,
        run_id=expected_id if expected_id is not None else manifest.get("run_id"),
        manifest_sha256=expected_digest,
    )


def _verified_source(prediction, summary):
    """Check the declared contract before comparing independently recomputed rows."""
    if prediction.get("output_schema_version") == 4:
        from ntv3_tsrf.output_metadata import load_output_contract
        from ntv3_tsrf.sequence_table import reject_obsolete

        reject_obsolete(summary)
        reject_obsolete(prediction)
        for key, value in load_output_contract(4).items():
            if any(
                source.get(key) != value
                for source in (summary, prediction, summary.get("prediction", {}))
            ):
                raise ValueError("Conflicting input result format")
        if summary.get("length_mode") != "weighted":
            raise ValueError("Expected a weighted source")
        return None
    # Older sealed results retain their original validation rules.
    status = prediction.get("scientific_status")
    equivalences = {
        "NOT_ESTABLISHED": "NOT_ESTABLISHED",
        "RESEARCH_PREVIEW": "NOT_ESTABLISHED",
        "FROZEN_REFERENCE": "FROZEN_REFERENCE",
    }
    recorded = summary.get("prediction")
    if (
        not isinstance(status, str)
        or status not in equivalences
        or not isinstance(recorded, dict)
        or recorded.get("scientific_status") != status
        or summary.get("scientific_equivalence") != equivalences[status]
    ):
        raise ValueError("Conflicting or missing scientific status in sealed producer records")
    return status


def verify_producer(args, manifest, summary, prepare, prediction):
    """Bind separately supplied prepared, contract and comparison files to one producer."""
    from ntv3_tsrf.resources import ROOT

    entries = {
        _key(item["path"]): item["sha256"]
        for item in manifest["artifacts"]
        if item["storage"] == "retained"
    }
    input_sha = next(item["sha256"] for item in manifest["artifacts"] if item["role"] == "input")
    if prepare.get("input_sha256") != input_sha or summary["input"]["sha256"] != input_sha:
        raise ValueError("Prepared original input SHA-256 differs from the sealed input")
    if args.input_sha256 is not None and args.input_sha256 != input_sha:
        raise ValueError("Registered input SHA-256 differs from the sealed input")
    if args.source_input is not None and sha256(args.source_input) != input_sha:
        raise ValueError("Original input file SHA-256 differs from the sealed input")
    for leaf in ("records.tsv", "fragments.tsv", "fragments.fasta"):
        if sha256(args.prepared / leaf) != entries.get("prepared/" + leaf):
            raise ValueError(f"Prepared {leaf} differs from the sealed plan")
    sealed_prepare = read_json(_member(args.fragment_run, "prepared/prepare.json"))
    if prepare != sealed_prepare:
        raise ValueError("Prepared metadata differs from the sealed plan")
    config = _contract_directory(args.contract)
    if sha256(config / "contract.json") != summary.get("contract_sha256"):
        raise ValueError("Contract SHA-256 differs from the sealed producer")
    registry = ROOT / "config/assets.json"
    model_sha = sha256(registry)
    if model_sha != manifest["model_manifest_sha256"] or model_sha != summary["assets"].get(
        "manifest_sha256"
    ):
        raise ValueError("Installed model identity differs from the sealed producer")
    if (config / "assets.json").exists() and sha256(config / "assets.json") != model_sha:
        raise ValueError("Supplied model registry differs from the sealed producer")
    frozen_thresholds = next(
        (
            row["sha256"]
            for row in read_json(registry)["files"]
            if row["path"] == "config/thresholds.tsv"
        ),
        None,
    )
    if sha256(config / "thresholds.tsv") != frozen_thresholds:
        raise ValueError("Threshold table differs from the sealed model registry")
    if args.compare is not None:
        verify_manifest(args.compare, entries, (AGGREGATION, SEQUENCE_RESULTS, FRAGMENT_SCORES))
    aggregate = read_json(_member(args.fragment_run, AGGREGATION))
    producer = aggregate["fragment_run"]
    if (
        aggregate.get("input_sha256") != input_sha
        or producer.get("run_id") != manifest["run_id"]
        or producer.get("software_version") != summary["version"]
        or producer.get("model_manifest_sha256") != model_sha
        or producer.get("input_sha256") != entries.get("prepared/fragments.fasta")
        or producer.get("record_count") != prediction["record_count"]
    ):
        raise ValueError("Sealed aggregation input, Run or model identity differs")
    if (prediction.get("assets") or {}).get(
        "manifest_sha256", model_sha
    ) != model_sha or prediction.get("model_manifest_sha256", model_sha) != model_sha:
        raise ValueError("Prediction model identity differs from the sealed registry")
    for name in ("threshold_mode", "stage1_threshold", "stage2_thresholds", "label_order"):
        if name not in prediction or summary["prediction"].get(name) != prediction[name]:
            raise ValueError(f"Prediction {name} differs from the sealed summary")
    if (
        aggregate.get("stage1_threshold") != STAGE1_THRESHOLD
        or aggregate["rules"].get("operator") != ">="
        or aggregate.get("threshold_mode") != prediction["threshold_mode"]
        or producer.get("threshold_mode") != prediction["threshold_mode"]
        or aggregate.get("label_order") != prediction["label_order"]
        or aggregate.get("stage2_thresholds") != prediction["stage2_thresholds"]
    ):
        raise ValueError("Sealed aggregation differs from the scoring contract")
    if (
        aggregate.get("method") != prepare["method"]
        or (summary.get("weighted") or {}).get("method") != prepare["method"]
    ):
        raise ValueError("Weighted method differs between the preparation and sealed Run")
    status = _verified_source(prediction, summary)
    if args.feature_metadata is not None or status == "FROZEN_REFERENCE":
        registered = next(
            item["sha256"] for item in manifest["artifacts"] if item["role"] == "feature_metadata"
        )
        feature_file = args.feature_metadata or (
            _member(args.fragment_run, "features/features.json")
        )
        if args.feature_metadata is None and not feature_file.is_file():
            feature_file = ROOT / "tests/fixtures/features.json"
        if sha256(feature_file) != registered:
            raise ValueError("Feature metadata differs from the sealed reference")
    if status == "FROZEN_REFERENCE":
        from ntv3_tsrf.feature_metadata import (
            is_frozen_reference,
            matches_feature_contract,
            read_feature_metadata,
        )

        feature, _, records = read_feature_metadata(feature_file)
        if not is_frozen_reference(feature, records, ROOT) or not matches_feature_contract(
            feature, feature_file, ROOT, summary["contract_sha256"], model_sha
        ):
            raise ValueError("Frozen feature identity differs from the reference")
    prediction["software_version"] = summary["version"]
    prediction["assets"] = {"manifest_sha256": model_sha}


def legacy_failure_count(published, summary, predicted, stage1, stage2, prediction, run, computed):
    """Recover the omitted post7/schema-1 count only from unambiguous sealed rows."""
    if (
        published.get("schema") != 1
        or summary.get("version") != "0.5.0rc2.post7"
        or published["fragment_run"].get("software_version") != summary["version"]
    ):
        raise ValueError("Published aggregation lacks counts: fragment_failures")
    stored = {}
    for row in read_tsv(_member(run, FRAGMENT_SCORES)):
        key = (row["record_id"], row["fragment_id"])
        if key in stored:
            raise ValueError("Duplicate legacy fragment evidence")
        stored[key] = row
    for i, fragment in enumerate(predicted):
        row = stored.get((fragment["record_id"], fragment["fragment_id"]))
        state = _fragment_status(prediction, fragment["fragment_id"], stage1[i], stage2[i])
        if row is None:
            raise ValueError("Missing legacy fragment evidence")
        if state == "failed":
            if (
                not row.get("failure_reason")
                or row.get("stage1") != "NA"
                or row.get("gate_pass") != "NA"
            ):
                raise ValueError("Cannot determine legacy fragment_failures from sealed evidence")
        elif (
            not math.isfinite(float(row["stage1"]))
            or abs(float(row["stage1"]) - stage1[i]) > TOLERANCE
            or row.get("gate_pass") != str(int(state == "scored"))
        ):
            raise ValueError("Legacy fragment status differs from sealed probabilities")
    return computed["fragment_failures"]


def load_fragment_run(directory, contract_argument=None):
    directory = Path(directory)
    prediction = read_json(_member(directory, "prediction.json"))
    sealed_id, entries = _manifest_entries(directory)
    with np.load(_member(directory, "probabilities.npz"), allow_pickle=False) as arrays:
        stage1 = np.asarray(arrays["stage1"], dtype=np.float64)
        stage2 = np.asarray(arrays["stage2"], dtype=np.float64)
    size = int(prediction["record_count"])
    if stage1.shape != (size,) or stage2.shape != (size, LABEL_COUNT):
        raise ValueError("Fragment probability arrays do not match prediction.json")
    input_sha256, input_source = _run_input_sha256(directory, prediction)
    rows, row_source = _run_rows(directory, prediction)
    required = ["probabilities.npz", "prediction.json", input_source, row_source]
    if (_member(directory, "features/features.json")).is_file():
        required.append("features/features.json")
    summary_path = _member(directory, "run_summary.json")
    if "run_summary.json" in entries or summary_path.is_file():
        required.append("run_summary.json")
    verify_manifest(directory, entries, required)
    # The classifier writes prediction.json before the final Run is sealed.
    # Older producers may instead carry the Run ID in the prediction itself.
    identities = [value for value in (sealed_id, prediction.get("run_id")) if value is not None]
    if "run_summary.json" in entries:
        summary = read_json(summary_path)
        _verified_source(prediction, summary)
        identities.append(summary.get("run_id"))
    if identities:
        identity = identities[0]
        if (
            not isinstance(identity, str)
            or not identity.strip()
            or any(value != identity for value in identities)
        ):
            raise ValueError("Fragment Run ID differs between its sealed records")
        prediction["run_id"] = identity
    if len(rows) != size:
        raise ValueError("Fragment Run row identity count differs from prediction.json")
    declared_count = (
        (prediction.get("input") or {}).get("record_count")
        if isinstance(prediction.get("input"), dict)
        else None
    )
    if declared_count is not None and int(declared_count) != size:
        raise ValueError("Fragment Run input record_count differs from prediction.json")
    contract = load_contract(contract_argument)
    mode = prediction.get("threshold_mode")
    if mode not in ("ct", "u05"):
        raise ValueError(f"Unsupported threshold_mode: {mode!r}")
    if list(prediction.get("label_order") or []) != contract["labels"]:
        raise ValueError("Fragment Run label order differs from the frozen contract")
    expected_thresholds = contract["ct"] if mode == "ct" else contract["u05"]
    if [float(value) for value in prediction.get("stage2_thresholds") or []] != expected_thresholds:
        raise ValueError("Fragment Run Stage 2 thresholds differ from the frozen contract")
    if float(prediction.get("stage1_threshold", STAGE1_THRESHOLD)) != STAGE1_THRESHOLD:
        raise ValueError("Fragment Run Stage 1 threshold differs from the frozen contract")
    return prediction, stage1, stage2, input_sha256, rows


def _fragment_status(prediction, fragment_id, stage1_value, stage2_row):
    recorded = prediction.get("fragment_status") or {}
    status = recorded.get(fragment_id)
    finite_stage1 = bool(np.isfinite(stage1_value))
    finite_stage2 = bool(np.isfinite(stage2_row).all())
    if status == "failed":
        return "failed"
    if status == "gate_rejected":
        if not finite_stage1 or stage1_value >= STAGE1_THRESHOLD or not np.isnan(stage2_row).all():
            raise ValueError(f"{fragment_id}: recorded gate_rejected state is inconsistent")
        return "gate_rejected"
    if status == "scored":
        if not finite_stage1:
            raise ValueError(f"{fragment_id}: scored fragment has a non-finite Stage 1")
        if stage1_value >= STAGE1_THRESHOLD:
            if not finite_stage2:
                raise ValueError(
                    f"{fragment_id}: gate-passed scored fragment has non-finite Stage 2"
                )
            return "scored"
        if not np.isnan(stage2_row).all():
            raise ValueError(f"{fragment_id}: gate-rejected scored fragment has finite Stage 2")
        return "gate_rejected"
    if status not in (None, ""):
        raise ValueError(f"{fragment_id}: unknown fragment status {status!r}")
    # Old .6 runs have no fragment_status.  Infer it from the arrays.
    if not finite_stage1:
        return "failed"
    if stage1_value >= STAGE1_THRESHOLD:
        return "scored" if finite_stage2 else "failed"
    if not np.isnan(stage2_row).all():
        raise ValueError(f"{fragment_id}: gate-rejected fragment has a partial finite Stage 2")
    return "gate_rejected"


def _record_fragments(fragments):
    grouped = {}
    for fragment in fragments:
        grouped.setdefault(fragment["record_id"], []).append(fragment)
    return grouped


def compute(records, fragments, stage1, stage2, labels, thresholds, prediction):
    predicted = [fragment for fragment in fragments if fragment["predicted"] == "1"]
    positions = {fragment["fragment_id"]: index for index, fragment in enumerate(predicted)}
    if len(positions) != len(predicted) or len(predicted) != len(stage1):
        raise ValueError("Predicted fragment identifiers do not match probability rows")
    grouped = _record_fragments(fragments)
    results = {}
    for representative in {
        record["representative_id"]
        for record in records
        if record["status"] != "skipped_below_minimum"
    }:
        planned = grouped[representative]
        result = {
            "status": None,
            "stage1": None,
            "scores": None,
            "labels": None,
            "ratio": None,
            "gate": None,
            "reason": "",
            "failed": [],
        }
        results[representative] = result
        support_labels = set()
        missing = False
        for fragment in planned:
            if fragment["predicted"] != "1":
                missing = True
                continue
            key = fragment["fragment_id"]
            row = positions[key]
            state = _fragment_status(prediction, key, stage1[row], stage2[row])
            if state == "failed":
                result["failed"].append(key)
            elif state == "scored":
                for name, value, cutoff in zip(labels, stage2[row], thresholds):
                    if float(value) >= float(cutoff):
                        support_labels.add(name)
        result["supported"] = [name for name in labels if name in support_labels]
        if missing or result["failed"]:
            reasons = ["all_n_fragment"] if missing else []
            if result["failed"]:
                reasons.append("fragment_inference_failed")
            result.update(status="incomplete", reason=";".join(reasons))
            continue
        total = sum(int(fragment["length_bp"]) for fragment in planned)
        weights = np.asarray(
            [int(fragment["length_bp"]) / total for fragment in planned], dtype=np.float64
        )
        if abs(float(weights.sum()) - 1.0) > 1e-12:
            raise ValueError(f"Fragment weights do not sum to one for {representative}")
        rows = [positions[fragment["fragment_id"]] for fragment in planned]
        first = stage1[rows]
        weighted = float(np.dot(weights, first))
        passed = first >= STAGE1_THRESHOLD
        if weighted < STAGE1_THRESHOLD:
            result.update(
                status="Unclassified",
                stage1=weighted,
                scores=[None] * len(labels),
                labels=[0] * len(labels),
                ratio=float(weights[passed].sum()),
                gate=False,
            )
            continue
        support = np.zeros(LABEL_COUNT, dtype=np.float64)
        for weight, row, keep in zip(weights, rows, passed):
            if keep:
                support += weight * stage2[row]
        calls = [int(value) for value in (support >= np.asarray(thresholds, dtype=np.float64))]
        result.update(
            status="Inc_called" if any(calls) else "Inc_no_call",
            stage1=weighted,
            scores=[float(value) for value in support],
            labels=calls,
            ratio=float(weights[passed].sum()),
            gate=True,
        )
    return results


def _fragment_columns(result, calls):
    if result is None or result["status"] == "skipped_below_minimum":
        return ["NA", "", "below_minimum_length"]
    if result["status"] == "incomplete":
        return ["NA", ";".join(result["supported"]) or "NA", "full_length_incomplete"]
    unselected = [name for name in result["supported"] if name not in calls.split(";")]
    reason = ""
    if unselected:
        reason = (
            "below_full_length_label_threshold" if result["gate"] else "full_length_gate_rejected"
        )
    return [";".join(unselected), "", reason]


def _record_status(record, result, legacy):
    if result is not None and result["status"] == "incomplete":
        if not legacy or result["reason"] == "fragment_inference_failed":
            return "incomplete"
    return record["status"]


def _sequence_row(record, result, labels):
    if record["status"] == "skipped_below_minimum":
        result = {
            "status": "skipped_below_minimum",
            "stage1": None,
            "scores": None,
            "labels": None,
            "ratio": None,
            "gate": None,
            "reason": "below_minimum_length",
            "failed": [],
        }
    calls = ";".join(name for name, active in zip(labels, result["labels"] or []) if active)
    classified = bool(calls)
    final_status = (
        "NA"
        if result["scores"] is None
        else ("Inc_classified" if classified else "Inc_unclassified")
    )
    internal = "NA" if result["scores"] is None else result["status"]
    result_label = (
        "NA" if result["scores"] is None else (calls if classified else "Inc Unclassified")
    )
    scores = [flat(value) for value in (result["scores"] or [None] * len(labels))]
    status = _record_status(record, result, False)
    return [
        int(record["row_index"]),
        record["record_id"],
        "weighted",
        record["header"],
        int(record["length_bp"]),
        status,
        record["representative_id"],
        int(record["fragment_count"]),
        flat(result["ratio"]),
        flat(result["stage1"]),
        "NA" if result["gate"] is None else int(bool(result["gate"])),
        result_label,
        final_status,
        internal,
        "NA" if result["labels"] is None else int(sum(result["labels"])),
        calls,
        *scores,
        result.get("reason", ""),
        ";".join(result.get("failed", [])),
        *_fragment_columns(result, calls),
    ]


SEQUENCE_FIELDS = [
    "row_index",
    "record_id",
    "header",
    "length_bp",
    "status",
    "representative_id",
    "fragment_count",
    "scored_length_ratio",
    "stage1_weighted",
    "gate_pass",
    "result",
    "final_status",
    "internal_status",
    "predicted_label_count",
    "predicted_labels",
]
SUPPORT_FIELDS = ["candidate_labels", "incomplete_fragment_labels", "fragment_support_reason"]
LEGACY_TAIL = ["unscoreable_reason", "failed_fragment_id", "scientific_status"]
SEQUENCE_TAIL = LEGACY_TAIL + SUPPORT_FIELDS
LEGACY_METHODS = {
    f"0.5.0rc2.post{post}": f"full_length_weighted_v{1 if post < 17 else 2}"
    for post in range(9, 20)
}


def _v4_columns(labels):
    first = list(SEQUENCE_FIELDS)
    first.insert(first.index("record_id") + 1, "length_mode")
    return first + list(labels) + ["unscoreable_reason", "failed_fragment_id"] + SUPPORT_FIELDS


def _published_layout(aggregation, labels):
    """Resolve the publication, including v2 before and after the extra columns."""
    version = (aggregation.get("fragment_run") or {}).get("software_version")
    fields = aggregation.get("sequence_results_fields")
    if aggregation.get("output_schema_version") == 4:
        if fields != _v4_columns(labels):
            raise ValueError("Inconsistent V4 sequence fields")
        return False
    prefix = SEQUENCE_FIELDS + list(labels)
    if fields == prefix + LEGACY_TAIL:
        if (
            aggregation.get("schema") != 2
            or version not in LEGACY_METHODS
            or aggregation.get("method") != LEGACY_METHODS[version]
        ):
            raise ValueError("Historical fields disagree with the weighted producer or method")
        return True
    # Standalone tables identify the original fragment producer, which may
    # predate the independent writer that generated the 42-column table.
    standalone = "unique_predicted_records" in (aggregation.get("counts") or {})
    if fields != prefix + SEQUENCE_TAIL or (version in LEGACY_METHODS and not standalone):
        raise ValueError("Published sequence fields disagree with the weighted producer")
    return False


def write_sequence_results(path, records, results, labels):
    fields = _v4_columns(labels)
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        for record in records:
            result = results.get(record["representative_id"])
            if record["status"] != "skipped_below_minimum" and result is None:
                raise ValueError(f"Missing result for {record['record_id']}")
            writer.writerow(_sequence_row(record, result, labels))
    return fields


def write_fragment_scores(path, records, fragments, stage1, stage2, labels, prediction):
    predicted = [fragment for fragment in fragments if fragment["predicted"] == "1"]
    positions = {fragment["fragment_id"]: index for index, fragment in enumerate(predicted)}
    grouped = _record_fragments(fragments)
    fields = [
        "record_id",
        "representative_id",
        "fragment_id",
        "segment_index",
        "start_bp",
        "stop_bp",
        "length_bp",
        "weight",
        "stage1",
        "gate_pass",
        *labels,
        "failure_reason",
    ]
    with Path(path).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(fields)
        for record in records:
            if record["status"] == "skipped_below_minimum":
                continue
            for planned in grouped[record["representative_id"]]:
                base = [
                    record["record_id"],
                    record["representative_id"],
                    planned["fragment_id"],
                    planned["segment_index"],
                    planned["start_bp"],
                    planned["stop_bp"],
                    planned["length_bp"],
                    planned["weight"],
                ]
                if planned["predicted"] != "1":
                    writer.writerow(
                        [
                            *base,
                            "NA",
                            "NA",
                            *(["NA"] * len(labels)),
                            "all_n_fragment",
                        ]
                    )
                    continue
                position = positions[planned["fragment_id"]]
                state = _fragment_status(
                    prediction, planned["fragment_id"], stage1[position], stage2[position]
                )
                if state == "failed":
                    writer.writerow(
                        [
                            *base,
                            "NA",
                            "NA",
                            *(["NA"] * len(labels)),
                            "fragment_inference_failed",
                        ]
                    )
                    continue
                value = stage1[position]
                gate = int(value >= STAGE1_THRESHOLD)
                if gate:
                    scores = [format(float(v), ".17g") for v in stage2[position]]
                else:
                    scores = ["NA"] * len(labels)
                reason = "" if gate else "gate_rejected"
                writer.writerow([*base, format(float(value), ".17g"), gate, *scores, reason])
    return fields


def counts(records, results):
    scored = [record for record in records if record["status"] != "skipped_below_minimum"]
    return {
        "record_count": len(records),
        "skipped_below_minimum": sum(
            1 for record in records if record["status"] == "skipped_below_minimum"
        ),
        "predicted_records": sum(
            1 for record in scored if results[record["representative_id"]]["scores"] is not None
        ),
        "unique_predicted_records": len(
            {
                record["representative_id"]
                for record in scored
                if results[record["representative_id"]]["scores"] is not None
            }
        ),
        "incomplete": sum(
            1 for record in scored if results[record["representative_id"]]["scores"] is None
        ),
        "duplicates": sum(
            1 for record in records if record["representative_id"] != record["record_id"]
        ),
        "gate_passed": sum(1 for record in scored if results[record["representative_id"]]["gate"]),
        "unclassified": sum(
            1 for record in scored if results[record["representative_id"]]["gate"] is False
        ),
        "inc_called": sum(
            1
            for record in scored
            if results[record["representative_id"]]["gate"]
            and any(results[record["representative_id"]]["labels"])
        ),
        "inc_no_call": sum(
            1
            for record in scored
            if results[record["representative_id"]]["gate"]
            and not any(results[record["representative_id"]]["labels"])
        ),
        "fragment_failures": sum(len(result["failed"]) for result in results.values()),
    }


def write_aggregation(
    path, prepared_dir, prepare, records, prediction, results, labels, thresholds
):
    prepared_dir = Path(prepared_dir)
    output = Path(path).parent
    with (output / SEQUENCE_RESULTS).open(encoding="utf-8-sig", newline="") as stream:
        sequence_fields = next(csv.reader(stream))
    fragment_fields = [
        "record_id",
        "representative_id",
        "fragment_id",
        "segment_index",
        "start_bp",
        "stop_bp",
        "length_bp",
        "weight",
        "stage1",
        "gate_pass",
        *labels,
        "failure_reason",
    ]
    aggregation = {
        "schema": 2,
        "method": prepare["method"],
        "length_mode": "weighted",
        "length_range_bp": prepare["length_range_bp"],
        "input_sha256": prepare["input_sha256"],
        "prepared": {
            "fragments_fasta_sha256": sha256(prepared_dir / "fragments.fasta"),
            "records_tsv_sha256": sha256(prepared_dir / "records.tsv"),
            "fragments_tsv_sha256": sha256(prepared_dir / "fragments.tsv"),
            "prepare_sha256": sha256(prepared_dir / "prepare.json"),
        },
        "fragment_run": {
            "run_id": prediction.get("run_id"),
            "input_sha256": sha256(prepared_dir / "fragments.fasta"),
            "record_count": prediction["record_count"],
            "threshold_mode": prediction.get("threshold_mode"),
            "software_version": prediction.get("version") or prediction.get("software_version"),
            "model_manifest_sha256": (prediction.get("assets") or {}).get("manifest_sha256"),
            "recovery_sha256": prediction.get("recovery_sha256"),
        },
        "threshold_mode": prediction["threshold_mode"],
        "stage1_threshold": STAGE1_THRESHOLD,
        "stage2_thresholds": [float(value) for value in thresholds],
        "label_order": list(labels),
        "counts": counts(records, results),
        "rules": {
            "weights": "fragment_length_over_original_length",
            "stage1": "sum(weight*stage1_over_all_fragments)",
            "stage2": "sum(weight*stage2_over_fragments_with_stage1>=stage1_threshold)",
            "gate_rejected": "contributes zero; raw score stays NA",
            "unscoreable_fragment": "any required fragment unscorable => original sequence and duplicates incomplete; scores NA",
            "fragment_failure": "a locatable fragment failure => affected original sequence and duplicates incomplete; other records continue",
            "operator": ">=",
            "rounding": "none",
        },
        "sequence_results_fields": sequence_fields,
        "fragment_scores_fields": fragment_fields,
        "outputs": {
            SEQUENCE_RESULTS: sha256(output / SEQUENCE_RESULTS),
            FRAGMENT_SCORES: sha256(output / FRAGMENT_SCORES),
        },
        "output_schema_version": 4,
    }
    write_json(path, aggregation)
    return aggregation


def load_published_results(directory, records, labels):
    directory = Path(directory)
    sequence_path = directory / SEQUENCE_RESULTS
    if not sequence_path.is_file():
        raise ValueError(f"Published sequence_results.csv not found: {sequence_path}")
    with sequence_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    metadata = read_json(_member(directory, AGGREGATION))
    _published_layout(metadata, labels)
    if metadata.get("output_schema_version") == 4 and any(
        row.get("length_mode") != "weighted" for row in rows
    ):
        raise ValueError("Invalid sequence length mode")
    if fields != metadata["sequence_results_fields"]:
        raise ValueError("Published sequence header differs from the declared fields")
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Published sequence_results.csv has malformed rows")
    expected_ids = [record["record_id"] for record in records]
    actual_ids = [row.get("record_id") for row in rows]
    if len(rows) != len(records):
        raise ValueError(
            f"Published sequence_results.csv has {len(rows)} rows; expected {len(records)}"
        )
    if len(set(actual_ids)) != len(actual_ids):
        raise ValueError("Published sequence_results.csv has duplicate record IDs")
    if actual_ids != expected_ids:
        raise ValueError(
            "Published sequence_results.csv row order differs from the original records"
        )
    for record, row in zip(records, rows):
        for key in ("row_index", "header", "length_bp", "representative_id", "fragment_count"):
            if row.get(key) != record[key]:
                raise ValueError(f"Published {record['record_id']}: original {key} differs")
    fragment_rows = None
    fragment_path = _member(directory, FRAGMENT_SCORES)
    if fragment_path.is_file():
        fragment_rows = read_tsv(fragment_path)
        if metadata.get("output_schema_version") == 4:
            expected = [
                "record_id",
                "representative_id",
                "fragment_id",
                "segment_index",
                "start_bp",
                "stop_bp",
                "length_bp",
                "weight",
                "stage1",
                "gate_pass",
                *labels,
                "failure_reason",
            ]
            if metadata.get("fragment_scores_fields") != expected or any(
                list(row) != expected or None in row.values() for row in fragment_rows
            ):
                raise ValueError("Fragment table conflicts with V4")
        keys = [(row.get("record_id"), row.get("fragment_id")) for row in fragment_rows]
        if len(set(keys)) != len(keys):
            raise ValueError("Published fragment_scores.tsv has duplicate record/fragment rows")
    return rows, fragment_rows


def _expected_public(record, result, labels, *, legacy=False):
    status = _record_status(record, result, legacy)
    scores_none = result is None or result.get("scores") is None
    calls = (
        ""
        if scores_none
        else ";".join(label for label, active in zip(labels, result["labels"]) if active)
    )
    return {
        "status": status,
        "header": record["header"],
        "gate_pass": "NA"
        if scores_none or result.get("gate") is None
        else str(int(bool(result["gate"]))),
        "result": "NA" if scores_none else (calls if calls else "Inc Unclassified"),
        "final_status": "NA"
        if scores_none
        else ("Inc_classified" if calls else "Inc_unclassified"),
        "internal_status": "NA" if scores_none else result["status"],
        "predicted_label_count": (0 if legacy else "NA")
        if scores_none
        else int(sum(result["labels"])),
        "unscoreable_reason": "below_minimum_length" if result is None else result["reason"],
        "failed_fragment_id": "" if result is None else ";".join(result["failed"]),
        **({} if legacy else dict(zip(SUPPORT_FIELDS, _fragment_columns(result, calls)))),
        "predicted_labels": calls,
        "scores": [None] * len(labels) if scores_none else result["scores"],
    }


def _published_number(published, field, record_id, mismatches):
    value = published.get(field)
    if value in (None, "", "NA"):
        mismatches.append({"record_id": record_id, "reason": f"{field} is NA"})
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        mismatches.append({"record_id": record_id, "reason": f"{field} is not numeric"})
        return None
    if not math.isfinite(number):
        mismatches.append({"record_id": record_id, "reason": f"{field} is not finite"})
        return None
    return number


def _compare_row(record, result, published, labels, thresholds, mismatches, tolerance=TOLERANCE):
    # load_published_results already checked the exact header and producer.
    legacy = "candidate_labels" not in published
    expected = _expected_public(record, result, labels, legacy=legacy)
    for field in (
        "status",
        "header",
        "gate_pass",
        "result",
        "final_status",
        "internal_status",
        "unscoreable_reason",
        "failed_fragment_id",
        *([] if legacy else SUPPORT_FIELDS),
    ):
        if published.get(field) != expected[field]:
            mismatches.append({"record_id": record["record_id"], "reason": f"{field} mismatch"})
    if str(published.get("predicted_label_count", "")) != str(expected["predicted_label_count"]):
        mismatches.append(
            {"record_id": record["record_id"], "reason": "predicted_label_count mismatch"}
        )
    if published.get("predicted_labels", "") != expected["predicted_labels"]:
        mismatches.append({"record_id": record["record_id"], "reason": "label call mismatch"})
    if result is None or result.get("scores") is None:
        for field in ("stage1_weighted", "scored_length_ratio"):
            if published.get(field) not in (None, "", "NA"):
                mismatches.append(
                    {"record_id": record["record_id"], "reason": f"unscoreable row has {field}"}
                )
        for label in labels:
            if published.get(label) not in (None, "", "NA"):
                mismatches.append(
                    {"record_id": record["record_id"], "reason": f"unscoreable row has {label}"}
                )
                break
        return
    stage1 = _published_number(published, "stage1_weighted", record["record_id"], mismatches)
    ratio = _published_number(published, "scored_length_ratio", record["record_id"], mismatches)
    if stage1 is not None and abs(stage1 - result["stage1"]) > tolerance:
        mismatches.append({"record_id": record["record_id"], "reason": "stage1 mismatch"})
    if stage1 is not None:
        published_gate = int(stage1 >= STAGE1_THRESHOLD)
        if published_gate != int(bool(result["gate"])):
            mismatches.append({"record_id": record["record_id"], "reason": "stage1 gate mismatch"})
    if ratio is not None and abs(ratio - result["ratio"]) > tolerance:
        mismatches.append({"record_id": record["record_id"], "reason": "coverage mismatch"})
    for label, threshold, candidate in zip(labels, thresholds, expected["scores"]):
        if published.get(label) in (None, "", "NA"):
            stored = None
        else:
            try:
                stored = float(published[label])
            except (TypeError, ValueError):
                mismatches.append(
                    {"record_id": record["record_id"], "reason": f"support is not numeric: {label}"}
                )
                continue
            if not math.isfinite(stored):
                mismatches.append(
                    {"record_id": record["record_id"], "reason": f"support is not finite: {label}"}
                )
                continue
        if (stored is None) != (candidate is None):
            mismatches.append(
                {"record_id": record["record_id"], "reason": f"support mismatch: {label}"}
            )
            continue
        if stored is None:
            continue
        if abs(stored - candidate) > tolerance:
            mismatches.append(
                {"record_id": record["record_id"], "reason": f"support mismatch: {label}"}
            )
            continue
        stored_call = int(stored >= float(threshold))
        independent_call = int(candidate >= float(threshold))
        if stored_call != independent_call:
            mismatches.append(
                {"record_id": record["record_id"], "reason": f"support call mismatch: {label}"}
            )


def verify(
    records,
    results,
    labels,
    thresholds,
    published_run,
    prepared_dir,
    fragments,
    stage1,
    stage2,
    prediction,
):
    published_rows, fragment_rows = load_published_results(published_run, records, labels)
    historical = (
        read_json(_member(Path(published_run), AGGREGATION)).get("output_schema_version") != 4
    )
    published = {row["record_id"]: row for row in published_rows}
    if fragment_rows is None:
        raise ValueError(
            f"Published {FRAGMENT_SCORES} not found: {_member(Path(published_run), FRAGMENT_SCORES)}"
        )
    mismatches = []
    for record in records:
        row = published.get(record["record_id"])
        if row is None:
            mismatches.append({"record_id": record["record_id"], "reason": "missing result row"})
            continue
        if historical and row.get("scientific_status") != prediction.get("scientific_status"):
            mismatches.append(
                {"record_id": record["record_id"], "reason": "sequence scientific status differs"}
            )
        if record["status"] == "skipped_below_minimum":
            _compare_row(record, None, row, labels, thresholds, mismatches)
            continue
        _compare_row(
            record, results[record["representative_id"]], row, labels, thresholds, mismatches
        )
    predicted = [fragment for fragment in fragments if fragment["predicted"] == "1"]
    positions = {fragment["fragment_id"]: index for index, fragment in enumerate(predicted)}
    grouped = _record_fragments(fragments)
    published_fragments = {}
    for row in fragment_rows:
        if historical and row.get("scientific_status") != prediction.get("scientific_status"):
            mismatches.append(
                {"record_id": row["record_id"], "reason": "fragment scientific status differs"}
            )
        published_fragments[(row["record_id"], row["fragment_id"])] = row
    expected_fragment_keys = set()
    for record in records:
        if record["status"] == "skipped_below_minimum":
            continue
        for planned in grouped[record["representative_id"]]:
            expected_fragment_keys.add((record["record_id"], planned["fragment_id"]))
    for key in set(published_fragments) - expected_fragment_keys:
        mismatches.append({"record_id": key[0], "reason": f"unexpected fragment row: {key[1]}"})
    for record in records:
        if record["status"] == "skipped_below_minimum":
            continue
        for planned in grouped[record["representative_id"]]:
            key = (record["record_id"], planned["fragment_id"])
            stored = published_fragments.get(key)
            if stored is None:
                mismatches.append(
                    {
                        "record_id": record["record_id"],
                        "reason": f"missing fragment row: {planned['fragment_id']}",
                    }
                )
                continue
            for field in ("segment_index", "start_bp", "stop_bp", "length_bp"):
                if stored.get(field) != planned[field]:
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} {field} mismatch",
                        }
                    )
            try:
                stored_weight = float(stored["weight"])
                if not math.isfinite(stored_weight):
                    raise ValueError
                if abs(stored_weight - float(planned["weight"])) > TOLERANCE:
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} weight mismatch",
                        }
                    )
            except (KeyError, TypeError, ValueError):
                mismatches.append(
                    {
                        "record_id": record["record_id"],
                        "reason": f"fragment {planned['fragment_id']} weight is not finite",
                    }
                )
            if planned["predicted"] != "1":
                if stored.get("stage1") != "NA" or stored.get("gate_pass") != "NA":
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} unscorable row has values",
                        }
                    )
                continue
            position = positions[planned["fragment_id"]]
            state = _fragment_status(
                prediction, planned["fragment_id"], stage1[position], stage2[position]
            )
            if state == "failed":
                if stored.get("stage1") != "NA" or stored.get("gate_pass") != "NA":
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} failed row has values",
                        }
                    )
                continue
            try:
                stored_stage1 = float(stored["stage1"])
                if not math.isfinite(stored_stage1):
                    raise ValueError
                if abs(stored_stage1 - float(stage1[position])) > TOLERANCE:
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} stage1 mismatch",
                        }
                    )
            except (KeyError, TypeError, ValueError):
                mismatches.append(
                    {
                        "record_id": record["record_id"],
                        "reason": f"fragment {planned['fragment_id']} stage1 is not finite",
                    }
                )
            gate = int(stage1[position] >= STAGE1_THRESHOLD)
            if str(stored.get("gate_pass")) != str(gate):
                mismatches.append(
                    {
                        "record_id": record["record_id"],
                        "reason": f"fragment {planned['fragment_id']} gate mismatch",
                    }
                )
            for label, value in zip(labels, stage2[position] if gate else [None] * len(labels)):
                candidate = None if value is None or not np.isfinite(value) else float(value)
                stored_value = (
                    None if stored.get(label) in (None, "", "NA") else float(stored[label])
                )
                if stored_value is not None and not math.isfinite(stored_value):
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} support is not finite: {label}",
                        }
                    )
                    break
                if (stored_value is None) != (candidate is None) or (
                    stored_value is not None and abs(stored_value - candidate) > TOLERANCE
                ):
                    mismatches.append(
                        {
                            "record_id": record["record_id"],
                            "reason": f"fragment {planned['fragment_id']} support mismatch: {label}",
                        }
                    )
                    break
    verification_rows = []
    thresholds = [float(value) for value in thresholds]
    for record in records:
        if record["status"] == "skipped_below_minimum":
            continue
        result = results[record["representative_id"]]
        if result["scores"] is None or all(value is None for value in result["scores"]):
            for label, threshold in zip(labels, thresholds):
                verification_rows.append(
                    {
                        "record_id": record["record_id"],
                        "category": label,
                        "threshold": threshold,
                        "software_support": "NA",
                        "independent_support": "NA",
                        "abs_diff": "NA",
                        "software_call": "NA",
                        "independent_call": "NA",
                        "match": True,
                    }
                )
            continue
        stored = published.get(record["record_id"], {})
        for index, (label, threshold, independent) in enumerate(
            zip(labels, thresholds, result["scores"])
        ):
            if stored.get(label) in (None, "", "NA"):
                software = None
            else:
                try:
                    software = float(stored[label])
                except (TypeError, ValueError):
                    software = None
                if software is not None and not math.isfinite(software):
                    software = None
            abs_diff = None if software is None else abs(software - independent)
            software_call = int(software >= threshold) if software is not None else "NA"
            independent_call = int(independent >= threshold)
            match = (
                software is not None and abs_diff <= TOLERANCE and software_call == independent_call
            )
            verification_rows.append(
                {
                    "record_id": record["record_id"],
                    "category": label,
                    "threshold": threshold,
                    "software_support": flat(software),
                    "independent_support": flat(independent),
                    "abs_diff": "NA" if abs_diff is None else format(abs_diff, ".17g"),
                    "software_call": software_call,
                    "independent_call": independent_call,
                    "match": bool(match),
                }
            )
    return {
        "status": "PASS"
        if not mismatches and all(row["match"] for row in verification_rows)
        else "FAIL",
        "mismatches": mismatches,
        "verification": verification_rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, add_help=False, allow_abbrev=False)
    parser.add_argument("-h", "--h", "--help", action="help", help="Show help and exit")
    parser.add_argument(
        "--prepared",
        type=Path,
        required=True,
        help="Directory with the original preparation tables",
    )
    parser.add_argument(
        "--fragment-run",
        type=Path,
        required=True,
        help="Existing result directory with fragment scores",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="New directory for the recomputed tables and verification",
    )
    parser.add_argument(
        "--compare", type=Path, help="Compare with the published weighted result directory"
    )
    parser.add_argument("--manifest-sha256", help="Expected SHA-256 recorded outside the Run")
    parser.add_argument("--run-id", help="Expected producer Run UUID recorded outside the Run")
    parser.add_argument(
        "--contract",
        type=Path,
        help="Directory or contract.json containing the frozen contract and thresholds.tsv",
    )
    parser.add_argument("--input-sha256", help="Expected SHA-256 of the original input")
    parser.add_argument("--source-input", type=Path, help="Relocated original input file to hash")
    parser.add_argument(
        "--feature-metadata", type=Path, help="Relocated reference metadata for a frozen Run"
    )
    args = parser.parse_args(argv)
    try:
        inventory = verified_run(args.fragment_run, args.manifest_sha256, args.run_id)
        summary = (
            read_json(_member(args.fragment_run, "run_summary.json"))
            if inventory is not None
            else {}
        )
        prepare, records, fragments = load_prepared(args.prepared)
        prediction, stage1, stage2, run_input, run_rows = load_fragment_run(
            args.fragment_run, args.contract
        )
        source_aggregation = _member(args.fragment_run, AGGREGATION)
        recorded = None
        if source_aggregation.is_file():
            recorded = read_json(source_aggregation)
            if "method" in recorded and recorded["method"] != prepare["method"]:
                raise ValueError("Fragment Run aggregation method differs from the prepared method")
        if inventory is not None:
            verify_producer(args, inventory, summary, prepare, prediction)
        elif args.source_input is not None or args.input_sha256 is not None:
            raise ValueError("Original input verification requires a producer Run inventory")
        if prediction.get("output_schema_version") == 4 and inventory is None:
            raise ValueError("A verified V4 source manifest is required")
        predicted = [fragment for fragment in fragments if fragment["predicted"] == "1"]
        prepared_sha = sha256(args.prepared / "fragments.fasta")
        if run_input != prepared_sha:
            raise ValueError("Fragment Run input SHA-256 differs from the prepared fragments FASTA")
        expected_rows = [fragment["fragment_id"] for fragment in predicted]
        actual_rows = [row["fragment_id"] for row in run_rows]
        if actual_rows != expected_rows:
            raise ValueError("Fragment Run row order differs from the prepared predicted fragments")
        for row, fragment in zip(run_rows, predicted):
            if row.get("length_bp") not in (None, "") and int(row["length_bp"]) != int(
                fragment["length_bp"]
            ):
                raise ValueError("Fragment Run row length differs from the prepared fragments")
        published = None
        if args.compare is not None:
            aggregation_path = _member(Path(args.compare), AGGREGATION)
            if not aggregation_path.is_file():
                raise ValueError(f"Published aggregation.json not found: {aggregation_path}")
            published = read_json(aggregation_path)
            if published.get("method") != prepare["method"]:
                raise ValueError("Published aggregation method differs from the prepared method")
            if list(published.get("label_order") or []) != list(prediction["label_order"]):
                raise ValueError("Label order differs from the published aggregation")
            if [float(value) for value in published.get("stage2_thresholds") or []] != [
                float(value) for value in prediction["stage2_thresholds"]
            ]:
                raise ValueError("Stage 2 thresholds differ from the published aggregation")
            if published.get("input_sha256") not in (None, prepare.get("input_sha256")):
                raise ValueError(
                    "Published aggregation input_sha256 differs from the prepared input"
                )
            fragment_run = published.get("fragment_run") or {}
            if not fragment_run.get("run_id"):
                raise ValueError("Published aggregation lacks fragment_run.run_id")
            if fragment_run.get("run_id") != prediction.get("run_id"):
                raise ValueError("Published aggregation run_id differs from the current Run")
            if fragment_run.get("threshold_mode") not in (None, prediction.get("threshold_mode")):
                raise ValueError(
                    "Published aggregation threshold_mode differs from the current Run"
                )
            recorded_input = fragment_run.get("input_sha256")
            if recorded_input not in (None, run_input):
                raise ValueError(
                    "Published aggregation fragment_run.input_sha256 differs from the current Run"
                )
            outputs = published.get("outputs") or {}
            for name in (SEQUENCE_RESULTS, FRAGMENT_SCORES):
                if not outputs.get(name):
                    raise ValueError(f"Published aggregation lacks output SHA-256: {name}")
                if sha256(_member(Path(args.compare), name)) != outputs[name]:
                    raise ValueError(f"Published output SHA-256 mismatch: {name}")
        labels = list(prediction["label_order"])
        thresholds = [float(value) for value in prediction["stage2_thresholds"]]
        if len(labels) != LABEL_COUNT or len(thresholds) != LABEL_COUNT:
            raise ValueError("The fragment Run must declare 21 labels and thresholds")
        metadata = recorded if inventory is not None else published
        legacy = metadata is not None and _published_layout(metadata, labels)
        if legacy:
            source_version = prediction.get("software_version") or prediction.get("version")
            if source_version != metadata["fragment_run"]["software_version"]:
                raise ValueError("Historical producer differs from the fragment Run version")
        results = compute(records, fragments, stage1, stage2, labels, thresholds, prediction)
        if legacy:
            # The original writer handled unscoreable fragments before looking
            # for any failed fragment in that same record.
            for value in results.values():
                if value["reason"] == "all_n_fragment;fragment_inference_failed":
                    value.update(reason="all_n_fragment", failed=[])
        record_counts = counts(records, results)
        if published is not None:
            published_counts = dict(published.get("counts") or {})
            if "fragment_failures" not in published_counts and inventory is not None:
                published_counts["fragment_failures"] = legacy_failure_count(
                    published,
                    summary,
                    predicted,
                    stage1,
                    stage2,
                    prediction,
                    args.fragment_run,
                    record_counts,
                )
            required_counts = (
                "record_count",
                "skipped_below_minimum",
                "predicted_records",
                "incomplete",
                "duplicates",
                "gate_passed",
                "unclassified",
                "inc_called",
                "inc_no_call",
                "fragment_failures",
            )
            missing_counts = [field for field in required_counts if field not in published_counts]
            if missing_counts:
                raise ValueError("Published aggregation lacks counts: " + ", ".join(missing_counts))
            for field in required_counts:
                if int(published_counts[field]) != record_counts[field]:
                    raise ValueError(
                        f"Published aggregation {field} differs from the computed count"
                    )
            if (
                "unique_predicted_records" in published_counts
                and int(published_counts["unique_predicted_records"])
                != record_counts["unique_predicted_records"]
            ):
                raise ValueError("Published aggregation unique_predicted_records differs")
        report = {
            "status": "PASS",
            "output": str(args.output),
            "record_count": record_counts["record_count"],
            "predicted_records": record_counts["predicted_records"],
            "unique_predicted_records": record_counts["unique_predicted_records"],
            "duplicates": record_counts["duplicates"],
            "incomplete": record_counts["incomplete"],
            "mismatches": [],
        }
        if args.compare is not None:
            report = verify(
                records,
                results,
                labels,
                thresholds,
                args.compare,
                args.prepared,
                fragments,
                stage1,
                stage2,
                prediction,
            )
            report["method"] = prepare["method"]
            if report["status"] != "PASS":
                report["output"] = None
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
                return 1
        report["run_id"] = prediction.get("run_id")
        report["method"] = prepare["method"]
        report["verification_scope"] = (
            "externally_pinned_run"
            if args.manifest_sha256 is not None
            else "local_run"
            if inventory is not None
            else "numerical_tables"
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".incfinder-verify-", dir=args.output.parent) as parent:
            staging = Path(parent) / "results"
            staging.mkdir()
            write_sequence_results(staging / SEQUENCE_RESULTS, records, results, labels)
            write_fragment_scores(
                staging / FRAGMENT_SCORES,
                records,
                fragments,
                stage1,
                stage2,
                labels,
                prediction,
            )
            write_aggregation(
                staging / AGGREGATION,
                args.prepared,
                prepare,
                records,
                prediction,
                results,
                labels,
                thresholds,
            )
            if args.compare is not None:
                report["output"] = str(args.output)
                verification_path = staging / "verification.tsv"
                with verification_path.open("w", encoding="utf-8-sig", newline="") as stream:
                    fields = [
                        "record_id",
                        "category",
                        "threshold",
                        "software_support",
                        "independent_support",
                        "abs_diff",
                        "software_call",
                        "independent_call",
                        "match",
                    ]
                    writer = csv.DictWriter(
                        stream, fieldnames=fields, delimiter="\t", lineterminator="\n"
                    )
                    writer.writeheader()
                    writer.writerows(report["verification"])
                write_json(staging / "verification.json", report)
            if os.name == "nt":
                staging.rename(args.output)
            else:
                from ntv3_tsrf.run_record import publish_output

                publish_output(staging, args.output)
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
