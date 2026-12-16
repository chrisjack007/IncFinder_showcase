"""Check declared sources, purposes, permissions and selection rules without granting rights.
只核对来源、用途、许可和入排登记，未知许可保持待核，不认定授权或独立资格。
"""

FIELDS = (
    "material_id",
    "source_ref",
    "locator",
    "purpose",
    "permission",
    "license_ref",
    "include_rule",
    "exclude_rule",
    "decision",
    "decision_basis",
)

_TICKET = {
    "material_id": "ticket-1",
    "source_ref": "desk-log-A",
    "locator": "entry-01",
    "purpose": "internal-demo",
    "permission": "unknown",
    "license_ref": "NA",
    "include_rule": "original-ticket",
    "exclude_rule": "void-ticket",
    "decision": "pending",
    "decision_basis": "NA",
}
EXAMPLE = [
    _TICKET.copy(),
    _TICKET
    | {
        "material_id": "ticket-2",
        "locator": "entry-02",
        "permission": "allowed",
        "license_ref": "terms-A-2",
        "decision": "include",
        "decision_basis": "review-02",
    },
    _TICKET
    | {
        "material_id": "ticket-3",
        "locator": "entry-03",
        "permission": "denied",
        "license_ref": "terms-A-3",
        "decision": "exclude",
        "decision_basis": "review-03",
    },
]
INVALID = [
    [EXAMPLE[0] | {"decision": "include", "decision_basis": "review-01"}],
    [EXAMPLE[1] | {"license_ref": "NA"}],
    [EXAMPLE[2] | {"decision": "include"}],
    [EXAMPLE[1] | {"exclude_rule": "NA"}],
    [EXAMPLE[2] | {"decision_basis": "NA"}],
    [EXAMPLE[0], EXAMPLE[0].copy()],
]


def validate(rows):
    """Register one decision per material and purpose. A citation alone confers no rights."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty material register")
    seen = set()
    sources = {}
    counts = {"include": 0, "exclude": 0, "pending": 0, "unknown_permission": 0}
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError(f"Row {index}: unexpected material fields")
        for key, value in row.items():
            if not isinstance(value, str) or not value or value != value.strip():
                raise ValueError(f"Row {index}: invalid {key}")
            if value == "NA" and key not in ("license_ref", "decision_basis"):
                raise ValueError(f"Row {index}: missing {key}")
        material = row["material_id"]
        source = (row["source_ref"], row["locator"])
        if sources.setdefault(material, source) != source:
            raise ValueError(f"Row {index}: source changed for the same material")
        identity = (material, row["purpose"])
        if identity in seen:
            raise ValueError(f"Row {index}: duplicate material and purpose")
        seen.add(identity)
        permission, decision = row["permission"], row["decision"]
        if permission not in ("unknown", "allowed", "denied"):
            raise ValueError(f"Row {index}: unsupported permission state")
        if decision not in ("include", "exclude", "pending"):
            raise ValueError(f"Row {index}: unsupported decision")
        if permission == "unknown":
            if decision != "pending":
                raise ValueError(f"Row {index}: unknown permission requires review")
            counts["unknown_permission"] += 1
        elif row["license_ref"] == "NA":
            raise ValueError(f"Row {index}: a permission decision needs a license reference")
        if decision == "include" and permission != "allowed":
            raise ValueError(f"Row {index}: permission does not support inclusion")
        if decision != "pending" and row["decision_basis"] == "NA":
            raise ValueError(f"Row {index}: missing selection basis")
        counts[decision] += 1
    return {"materials": len(sources), **counts, "permission_verified": False}
