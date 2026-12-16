"""Register scope and reference eligibility. Metadata cannot establish independence.
登记比较范围和参考资格。声明仅供核对，不能证明独立性或授予使用许可。
Use one row per item. Keep unknown history, permissions or references out of the eligible count.
同表固定协议、版本、统计单位和排除规则。未解决的来源、许可或历史接触不能进入可用数。
"""

import re

FIELDS = ("protocol", "dataset_version", "unit", "input_sha256", "item_id", "group_id",
          "reference_source", "reference_version", "history", "permission", "reference",
          "exclusion_policy", "status", "reason")
ROW = dict(zip(FIELDS, ("plan-1", "v1", "record", "a" * 64, "item-1", "set-a",
                        "registry-a", "v2", "unseen", "allowed", "independent",
                        "policy-1", "eligible", "NA"), strict=True))
EXAMPLE = [ROW, dict(ROW, item_id="item-2", group_id="set-b", reference="unknown",
                     permission="unknown", status="unresolved", reason="awaiting_review"),
           dict(ROW, item_id="item-3", group_id="set-c", history="seen",
                status="excluded", reason="prior_use")]
INVALID = [[ROW, ROW], [dict(ROW, reference="unknown")], [dict(ROW, permission="unknown")],
           [dict(ROW, history="seen")], [dict(ROW, reference_source="NA")],
           [ROW, dict(EXAMPLE[2], group_id="set-a")], [dict(EXAMPLE[1], reason="NA")]]


def validate(rows):
    counts = dict(eligible=0, excluded=0, unresolved=0)
    seen, eligible_groups, exposed = set(), set(), set()
    scope = ("protocol", "dataset_version", "unit", "exclusion_policy")
    for row in rows:
        if any(row[k] == "NA" or row[k] != rows[0][k] for k in scope):
            raise ValueError("Mixed or missing scope")
        identity = row["input_sha256"], row["item_id"]
        if (identity in seen or not re.fullmatch("[0-9a-f]{64}", identity[0])
                or "NA" in (identity[1], row["group_id"])):
            raise ValueError("Missing or duplicate item identity")
        seen.add(identity)
        state = row["status"]
        if (state not in counts or row["history"] not in ("seen", "unseen", "unknown")
                or row["permission"] not in ("allowed", "denied", "unknown")
                or row["reference"] not in ("independent", "agreement", "unknown")):
            raise ValueError("Unknown decision")
        if row["history"] != "unseen":
            exposed.add(row["group_id"])
        if state == "eligible":
            if (row["permission"] != "allowed" or row["reference"] != "independent"
                    or "NA" in (row["reference_source"], row["reference_version"]) or row["reason"] != "NA"):
                raise ValueError("Incomplete eligibility declaration")
            eligible_groups.add(row["group_id"])
        elif row["reason"] == "NA":
            raise ValueError("Supply a reason for every unavailable item")
        counts[state] += 1
    if exposed & eligible_groups:
        raise ValueError("Prior or unresolved group exposure")
    return {"declared": counts, "eligible_groups": len(eligible_groups),
            "independence_verified": False}
