"""Check stage dependencies and delivery declarations without running software.
依赖和产物用逗号分隔，空列表填 NA，仅核对登记，失败与阻塞须注明原因。
"""

from collections.abc import Iterable
from graphlib import CycleError, TopologicalSorter


FIELDS = (
    "stage_id", "depends_on", "component", "version", "delivery",
    "required_artifacts", "available_artifacts", "status", "failure_reason",
)

_INDEX = {
    "stage_id": "index",
    "depends_on": "NA",
    "component": "catalog-reader",
    "version": "1.0.0",
    "delivery": "bundled",
    "required_artifacts": "index-table,receipt",
    "available_artifacts": "index-table,receipt",
    "status": "PASS",
    "failure_reason": "NA",
}
_EXPORT = dict(
    _INDEX, stage_id="export", depends_on="index", component="text-printer",
    version="2.1.0", delivery="external", required_artifacts="report",
    available_artifacts="report",
)
EXAMPLE = [_INDEX, _EXPORT]
INVALID = [
    [_INDEX, dict(_EXPORT, depends_on="missing")],
    [dict(_INDEX, depends_on="export"), _EXPORT],
    [_INDEX, dict(_EXPORT, version="NA")],
    [dict(_INDEX, available_artifacts="index-table"), _EXPORT],
    [dict(_INDEX, available_artifacts="NA", status="FAIL", failure_reason="read error"), _EXPORT],
    [_INDEX, dict(_EXPORT, status="FAIL")],
    [_INDEX, dict(_EXPORT, delivery="unavailable")],
]


def _items(value):
    if value == "NA":
        return set()
    names = value.split(",")
    if len(names) != len(set(names)) or any(
        not name or name != name.strip() or name == "NA" for name in names
    ):
        raise ValueError("Expected a comma-separated list of distinct identifiers")
    return set(names)


def validate(rows):
    """Validate the log even when it records genuine failures or blocked stages."""
    graph, stages, missing = {}, {}, {}
    if not isinstance(rows, Iterable):
        raise ValueError("Expected an iterable of rows")
    fields = set(FIELDS)
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != fields:
            raise ValueError(f"Row {number} has unexpected or missing fields")
        for key, value in row.items():
            if not isinstance(value, str) or not value.strip() or value != value.strip():
                raise ValueError(f"Row {number} needs a value for {key}")
        stage = row["stage_id"]
        if stage in stages or "," in stage or stage == "NA":
            raise ValueError(f"Row {number} needs a distinct stage ID")
        if row["component"] == "NA" or row["version"] == "NA":
            raise ValueError(f"Stage {stage} needs the component and its version")
        if row["delivery"] not in ("bundled", "external", "unavailable"):
            raise ValueError(f"Stage {stage} has an unknown delivery boundary")
        status = row["status"]
        if status not in ("PASS", "FAIL", "BLOCKED"):
            raise ValueError(f"Stage {stage} has an unknown status")
        if (status == "PASS") != (row["failure_reason"] == "NA"):
            raise ValueError(f"Stage {stage} has inconsistent failure details")
        required = _items(row["required_artifacts"])
        available = _items(row["available_artifacts"])
        if not required or (status == "PASS" and not required <= available):
            raise ValueError(f"Stage {stage} lacks required deliverables")
        if status == "BLOCKED" and available:
            raise ValueError(f"Blocked stage {stage} cannot report new deliverables")
        graph[stage] = _items(row["depends_on"])
        stages[stage] = row
        if required - available:
            missing[stage] = sorted(required - available)

    if not stages:
        raise ValueError("No stages supplied")
    for stage, parents in graph.items():
        if not parents <= stages.keys():
            raise ValueError(f"Stage {stage} has an undeclared dependency")
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise ValueError(f"Cyclic stage dependencies: {exc.args[1]}") from exc
    failures = {}
    for stage in order:
        row = stages[stage]
        blocked = row["delivery"] == "unavailable" or any(
            stages[parent]["status"] != "PASS" for parent in graph[stage]
        )
        if blocked != (row["status"] == "BLOCKED"):
            raise ValueError(f"Stage {stage} contradicts dependency or delivery status")
        if row["status"] != "PASS":
            failures[stage] = {"status": row["status"], "reason": row["failure_reason"]}
    return {
        "stage_order": order,
        "delivery": {key: stages[key]["delivery"] for key in order},
        "all_stages_passed": not failures,
        "failures": failures,
        "missing_artifacts": missing,
    }
