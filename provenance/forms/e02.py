"""Check count units and evidence references without inferring measurements or functions.
按案例核对计数、去重、标签重叠和证据登记，不由计数推断定量或功能。
"""

import math
import re

FIELDS = (
    "case_id",
    "count_ref",
    "unit",
    "raw_rows",
    "duplicate_rows",
    "excluded_objects",
    "denominator",
    "denominator_unit",
    "labeled_objects",
    "label_assignments",
    "overlap_objects",
    "quantity_ref",
    "quantity_value",
    "quantity_unit",
    "function_ref",
    "function_note",
)

_TICKETS = {
    "case_id": "desk-01",
    "count_ref": "ticket-register-A",
    "unit": "ticket",
    "raw_rows": "9",
    "duplicate_rows": "2",
    "excluded_objects": "1",
    "denominator": "6",
    "denominator_unit": "ticket",
    "labeled_objects": "4",
    "label_assignments": "6",
    "overlap_objects": "1",
    "quantity_ref": "NA",
    "quantity_value": "NA",
    "quantity_unit": "NA",
    "function_ref": "NA",
    "function_note": "NA",
}
EXAMPLE = [
    _TICKETS.copy(),
    _TICKETS
    | {
        "case_id": "desk-02",
        "count_ref": "ticket-register-B",
        "quantity_ref": "clock-log-B",
        "quantity_value": "12.5",
        "quantity_unit": "minutes",
        "function_ref": "dispatch-audit-B",
        "function_note": "route-confirmed",
    },
]
INVALID = [
    [EXAMPLE[0] | {"denominator_unit": "label"}],
    [EXAMPLE[0] | {"denominator": "7"}],
    [EXAMPLE[0] | {"overlap_objects": "3"}],
    [EXAMPLE[0] | {"quantity_value": "0", "quantity_unit": "minutes"}],
    [EXAMPLE[0] | {"function_note": "route-confirmed"}],
    [EXAMPLE[1] | {"quantity_ref": "ticket-register-B"}],
    [EXAMPLE[1] | {"quantity_value": "NaN"}],
]


def _has_evidence(row, fields, index):
    present = [row[field] != "NA" for field in fields]
    if any(present) and not all(present):
        raise ValueError(f"Row {index}: incomplete evidence for {fields[0]}")
    if all(present) and row[fields[0]] == row["count_ref"]:
        raise ValueError(f"Row {index}: cite evidence other than the count table")
    return all(present)


def validate(rows):
    """Each row uses one object unit. Overlap counts objects with two or more labels."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty counts register")
    seen = set()
    quantities = functions = empty = 0
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError(f"Row {index}: unexpected count fields")
        for key, value in row.items():
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"Row {index}: invalid {key}")
        if "NA" in (row["case_id"], row["count_ref"], row["unit"]):
            raise ValueError(f"Row {index}: missing case, count reference or unit")
        if row["case_id"] in seen:
            raise ValueError(f"Row {index}: duplicate case")
        seen.add(row["case_id"])
        if row["unit"] != row["denominator_unit"]:
            raise ValueError(f"Row {index}: denominator unit differs from object unit")
        fields = (
            "raw_rows",
            "duplicate_rows",
            "excluded_objects",
            "denominator",
            "labeled_objects",
            "label_assignments",
            "overlap_objects",
        )
        if any(not re.fullmatch(r"[0-9]+", row[key]) for key in fields):
            raise ValueError(f"Row {index}: counts must be nonnegative integers")
        raw, duplicates, excluded, total, labeled, assignments, overlap = (
            int(row[key]) for key in fields
        )
        if total != raw - duplicates - excluded:
            raise ValueError(f"Row {index}: denominator must follow deduplication and exclusions")
        extra = assignments - labeled
        if labeled > total or overlap > labeled or extra < overlap or (extra and not overlap):
            raise ValueError(f"Row {index}: inconsistent label assignment or overlap counts")
        empty += total == 0
        if _has_evidence(row, ("quantity_ref", "quantity_value", "quantity_unit"), index):
            if not math.isfinite(float(row["quantity_value"])):
                raise ValueError(f"Row {index}: quantity must be finite")
            quantities += 1
        functions += _has_evidence(row, ("function_ref", "function_note"), index)
    return {
        "cases": len(seen),
        "evidence_verified": False,
        "zero_denominators": empty,
        "quantity_references": quantities,
        "function_references": functions,
    }
