"""Check versioned case references and alias boundaries without opening or certifying files.
只核对协议版本、摘要、失败回查与脱敏别名，不核实文件内容或保证匿名性。
"""

import hashlib
import re

FIELDS = (
    "case_id",
    "protocol_version",
    "source_ref",
    "source_sha256",
    "citation_ref",
    "summary_ref",
    "summary_sha256",
    "item_id",
    "status",
    "failure_ref",
    "failure_sha256",
    "redaction",
)

_CASE = {
    "case_id": "case-01",
    "protocol_version": "v1.2",
    "source_ref": "src-01",
    "source_sha256": hashlib.sha256(b"demo tickets A B").hexdigest(),
    "citation_ref": "cite-01",
    "summary_ref": "sum-01",
    "summary_sha256": hashlib.sha256(b"demo v1.2 A passed B failed").hexdigest(),
    "item_id": "item-01",
    "status": "passed",
    "failure_ref": "NA",
    "failure_sha256": "NA",
    "redaction": "aliases_only",
}
EXAMPLE = [
    _CASE.copy(),
    _CASE
    | {
        "item_id": "item-02",
        "status": "failed",
        "failure_ref": "fail-02",
        "failure_sha256": hashlib.sha256(b"demo B missing ticket number").hexdigest(),
    },
]
INVALID = [
    [EXAMPLE[0], EXAMPLE[1] | {"protocol_version": "v1.3"}],
    [EXAMPLE[0], EXAMPLE[1] | {"summary_sha256": "c" * 64}],
    [EXAMPLE[0], EXAMPLE[1] | {"source_sha256": "a" * 64}],
    [EXAMPLE[1] | {"failure_ref": "NA", "failure_sha256": "NA"}],
    [EXAMPLE[0] | {"citation_ref": "/local/private-note"}],
    [EXAMPLE[0] | {"redaction": "raw"}],
    [EXAMPLE[0] | {"summary_sha256": "not-a-digest"}],
]


def validate(rows):
    """Tie each summary to one protocol and case. Use only numbered reference aliases."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty case register")
    cases, references, items = {}, {}, set()
    failures = 0
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(FIELDS):
            raise ValueError(f"Row {index}: unexpected case fields")
        if any(not isinstance(value, str) for value in row.values()):
            raise ValueError(f"Row {index}: expected text fields")
        if row["redaction"] != "aliases_only":
            raise ValueError(f"Row {index}: only an alias register is supported")
        if not re.fullmatch(r"v[0-9]+(?:\.[0-9]+){1,2}", row["protocol_version"]):
            raise ValueError(f"Row {index}: invalid protocol version")
        if row["status"] not in ("passed", "failed", "skipped"):
            raise ValueError(f"Row {index}: invalid status")
        aliases = {
            "case_id": "case",
            "item_id": "item",
            "source_ref": "src",
            "summary_ref": "sum",
            "citation_ref": "cite",
        }
        digests = ["source_sha256", "summary_sha256"]
        if row["status"] == "failed":
            aliases["failure_ref"] = "fail"
            digests.append("failure_sha256")
            failures += 1
        elif row["failure_ref"] != "NA" or row["failure_sha256"] != "NA":
            raise ValueError(f"Row {index}: failure evidence requires a failed item")
        for key, prefix in aliases.items():
            if not re.fullmatch(prefix + r"-[0-9]+", row[key]):
                raise ValueError(f"Row {index}: expected a numbered alias for {key}")
        for key in digests:
            if not re.fullmatch(r"[0-9a-f]{64}", row[key]):
                raise ValueError(f"Row {index}: invalid {key}")
        case = row["case_id"]
        identity = (case, row["item_id"])
        if identity in items:
            raise ValueError(f"Row {index}: repeated case item")
        items.add(identity)
        version = (row["protocol_version"], row["summary_ref"], row["summary_sha256"])
        if cases.setdefault(case, version) != version:
            raise ValueError(f"Row {index}: inconsistent protocol or summary within case")
        bindings = {
            row["source_ref"]: (row["source_sha256"], row["citation_ref"]),
            row["summary_ref"]: (row["summary_sha256"], case),
        }
        if row["status"] == "failed":
            bindings[row["failure_ref"]] = (row["failure_sha256"], case)
        for alias, binding in bindings.items():
            if references.setdefault(alias, binding) != binding:
                raise ValueError(f"Row {index}: conflicting evidence for a reference")
    return {"cases": len(cases), "failed_items": failures, "files_verified": False}
