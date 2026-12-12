"""Preserve raw and mapped fields for a single tool, input and rule set.
逐行保存一套工具、输入和规则的原值与映射。失败、无结果、未知、超范围、未映射均有独立状态。
row_index starts at zero. Each row must use the same input, inventory and mapping identities.
行号从 0 开始，按原顺序填写。摘要仅核对声明，工具不会加载原始文件。
"""

from collections import Counter
import re

FIELDS = ("tool", "tool_version", "catalog_version", "catalog_sha256", "rules_sha256",
          "input_sha256", "row_count", "row_index", "item_id", "raw_value", "mapped_value",
          "state", "reason")
BASE = dict(zip(FIELDS, ("adapter", "v1", "v3", "a" * 64, "b" * 64, "c" * 64,
                         "6", "0", "item-0", "raw-A", "bucket-A", "mapped", "NA"), strict=True))
EXAMPLE = [BASE]
for index, state in enumerate(("no_result", "unknown", "outside", "unmapped", "failed"), 1):
    EXAMPLE.append(dict(BASE, row_index=str(index), item_id=f"item-{index}", state=state,
                        raw_value="NA" if state in ("failed", "no_result") else "raw-B",
                        mapped_value="NA", reason=f"reason-{index}"))


def changed(index, **fields):
    return [dict(row, **fields) if i == index else row for i, row in enumerate(EXAMPLE)]


INVALID = [EXAMPLE[:-1], EXAMPLE[::-1], changed(0, raw_value="NA"), changed(1, item_id="item-0"),
           changed(3, rules_sha256="d" * 64), changed(4, mapped_value="bucket-B"),
           changed(5, reason="NA"), changed(2, catalog_version="NA")]


def validate(rows):
    counts, items = Counter(), set()
    for index, row in enumerate(rows):
        if any(row[k] == "NA" or row[k] != rows[0][k] for k in FIELDS[:7]):
            raise ValueError("Missing or inconsistent inventory identity")
        if any(not re.fullmatch("[0-9a-f]{64}", row[k]) for k in FIELDS if k.endswith("_sha256")):
            raise ValueError("Invalid digest")
        if row["row_index"] != str(index) or row["row_count"] != str(len(rows)):
            raise ValueError("Wrong row order or total")
        if row["item_id"] in items or row["item_id"] == "NA":
            raise ValueError("Duplicate or missing item ID")
        items.add(row["item_id"])
        state = row["state"]
        if state not in {"mapped", "unmapped", "no_result", "unknown", "outside", "failed"}:
            raise ValueError("Unknown mapping state")
        if (state == "mapped") != (row["mapped_value"] != "NA") or (state == "mapped") != (row["reason"] == "NA"):
            raise ValueError("Require a mapping for mapped rows and a reason otherwise")
        if state in {"mapped", "unmapped", "outside"} and row["raw_value"] == "NA":
            raise ValueError("Preserve the original value")
        counts[state] += 1
    return {"state_counts": dict(counts), "total": len(rows), "verified_against_source": False}
