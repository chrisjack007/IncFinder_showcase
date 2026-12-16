"""Check one row per required artifact without opening files or resuming work.
每个必需文件一行，完整名单以逗号分隔，复用资格只依据登记，未实际验文件或续跑。
"""

from collections.abc import Iterable
import re


_IDENTITIES = ("input", "environment", "software", "method_config")
_RESOURCES = ("elapsed_ms", "peak_rss_bytes", "peak_temp_bytes")
FIELDS = (
    "run_id", "stage_id", "checkpoint_id", "status",
    "stored_input_sha256", "requested_input_sha256",
    "stored_environment_sha256", "requested_environment_sha256",
    "stored_software_sha256", "requested_software_sha256",
    "stored_method_config_sha256", "requested_method_config_sha256",
    "required_artifacts", "artifact_id", "available", "stored_sha256", "observed_sha256",
    *_RESOURCES,
)

_TABLE = {
    "run_id": "run-1",
    "stage_id": "index",
    "checkpoint_id": "checkpoint-A",
    "status": "PASS",
    "stored_input_sha256": "1" * 64,
    "requested_input_sha256": "1" * 64,
    "stored_environment_sha256": "2" * 64,
    "requested_environment_sha256": "2" * 64,
    "stored_software_sha256": "3" * 64,
    "requested_software_sha256": "3" * 64,
    "stored_method_config_sha256": "4" * 64,
    "requested_method_config_sha256": "4" * 64,
    "required_artifacts": "index-table,receipt",
    "artifact_id": "index-table",
    "available": "1",
    "stored_sha256": "5" * 64,
    "observed_sha256": "5" * 64,
    "elapsed_ms": "180",
    "peak_rss_bytes": "1048576",
    "peak_temp_bytes": "4096",
}
_RECEIPT = dict(_TABLE, artifact_id="receipt", stored_sha256="6" * 64, observed_sha256="6" * 64)
EXAMPLE = [_TABLE, _RECEIPT]
INVALID = [
    [_TABLE],
    [_TABLE, _TABLE],
    [_TABLE, dict(_RECEIPT, available="0")],
    [_TABLE, dict(_RECEIPT, observed_sha256="NA")],
    [_TABLE, dict(_RECEIPT, observed_sha256="7" * 64)],
    [_TABLE, dict(_RECEIPT, status="FAIL")],
    [_TABLE, dict(_RECEIPT, elapsed_ms="-1")],
    [_TABLE, dict(_RECEIPT, peak_rss_bytes="NA")],
    [_TABLE, dict(_RECEIPT, peak_temp_bytes="0")],
    [_TABLE, dict(_RECEIPT, checkpoint_id="checkpoint-B")],
    *[[_TABLE, {**_RECEIPT, f"requested_{key}_sha256": "a" * 64}] for key in _IDENTITIES],
]


def _match(stored, requested, identity, number):
    if not re.fullmatch("[0-9a-f]{64}", stored) or stored != requested:
        raise ValueError(f"Row {number} has an absent, malformed or mismatched {identity} digest")


def validate(rows):
    """Require exactly the declared artifacts and one set of resource figures per checkpoint."""
    checkpoints, found = {}, {}
    if not isinstance(rows, Iterable):
        raise ValueError("Expected an iterable of rows")
    fields = set(FIELDS)
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != fields:
            raise ValueError(f"Row {number} has unexpected or missing fields")
        for key, value in row.items():
            if not isinstance(value, str) or value in ("", "NA") or value != value.strip():
                raise ValueError(f"Row {number} needs a value for {key}")
        if row["status"] != "PASS" or row["available"] != "1":
            raise ValueError(f"Row {number} lacks a completed stage or an available artifact")
        for name in _IDENTITIES:
            _match(row[f"stored_{name}_sha256"], row[f"requested_{name}_sha256"], name, number)
        _match(row["stored_sha256"], row["observed_sha256"], "artifact", number)
        for name in _RESOURCES:
            if not re.fullmatch("0|[1-9][0-9]*", row[name]):
                raise ValueError(f"Row {number} requires a nonnegative integer for {name}")

        names = row["required_artifacts"].split(",")
        required = frozenset(names)
        if len(required) != len(names) or any(
            not name or name != name.strip() or name == "NA" for name in names
        ):
            raise ValueError(f"Row {number} has an invalid artifact list")
        checkpoint = row["checkpoint_id"]
        context = {
            "run_id": row["run_id"], "stage_id": row["stage_id"],
            "required_artifacts": sorted(required),
            **{f"{key}_sha256": row[f"stored_{key}_sha256"] for key in _IDENTITIES},
            **{key: int(row[key]) for key in _RESOURCES},
        }
        if checkpoints.setdefault(checkpoint, context) != context:
            raise ValueError(f"Row {number} conflicts with other evidence for this checkpoint")
        seen = found.setdefault(checkpoint, set())
        item = row["artifact_id"]
        if item not in required or item in seen:
            raise ValueError(f"Row {number} has an unexpected or repeated artifact")
        seen.add(item)

    if not checkpoints:
        raise ValueError("No checkpoint evidence supplied")
    for checkpoint, context in checkpoints.items():
        missing = set(context["required_artifacts"]) - found[checkpoint]
        if missing:
            raise ValueError(f"Checkpoint {checkpoint} lacks {sorted(missing)}")
    return {
        "eligible": True,
        "basis": "declared_metadata_only",
        "artifact_count": sum(map(len, found.values())),
        "checkpoints": checkpoints,
    }
