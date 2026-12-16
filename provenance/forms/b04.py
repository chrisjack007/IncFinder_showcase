"""Reconcile denominators and declared pairing metadata without computing scores.
核对分母和配对凭据。每行是一组汇总声明，不计算性能、区间或分数。
Use one row per arm in a comparison. Reuse the same eligible items, groups and paired draw index.
同一比较的各方须有相同的纳入集合、分组和配对抽样索引。区间未报告时保留原因。
"""

import re

FIELDS = ("comparison", "arm", "unit", "total", "completed", "skipped", "incomplete",
          "unknown_reference", "excluded", "eligible", "unscored", "classes", "supported_classes",
          "groups", "group_rule", "items_sha256", "groups_sha256", "pairing", "draws_sha256",
          "interval_method", "interval_source", "unavailable_reason")
BASE = dict(zip(FIELDS, ("study-1", "adapter-1", "record", "10", "7", "1", "2", "2", "1",
                         "4", "6", "5", "3", "2", "by-source", "a" * 64, "b" * 64,
                         "paired", "c" * 64, "NA", "NA", "no_interval"), strict=True))
EXAMPLE = [BASE, dict(BASE, arm="adapter-2")]
INVALID = [EXAMPLE[:1], [BASE, BASE]] + [
    [BASE, dict(EXAMPLE[1], **change)] for change in
    (dict(completed="8"), dict(eligible="5"), dict(unscored="5"), dict(skipped="-1"),
     dict(supported_classes="6"), dict(draws_sha256="d" * 64), dict(groups_sha256="e" * 64),
     dict(unavailable_reason="NA"), dict(interval_method="declared"), dict(items_sha256="NA"))
]


def validate(rows):
    arms, summaries = set(), []
    paired = rows[0]["pairing"] == "paired"
    if rows[0]["pairing"] not in {"single", "paired"} or paired != (len(rows) > 1):
        raise ValueError("Unexpected number of comparison arms")
    common = ("comparison", "unit", "total", "eligible", "classes", "groups", "group_rule",
              "items_sha256", "groups_sha256", "pairing", "draws_sha256")
    for row in rows:
        if row["arm"] == "NA" or row["arm"] in arms or any(row[k] != rows[0][k] for k in common):
            raise ValueError("Duplicate arm or inconsistent comparison identity")
        arms.add(row["arm"])
        if "NA" in (row["comparison"], row["unit"], row["group_rule"]):
            raise ValueError("Missing scope or group rule")
        for key in ("items_sha256", "groups_sha256", "draws_sha256"):
            if key == "draws_sha256" and not paired:
                if row[key] != "NA":
                    raise ValueError("Single arm cannot declare paired draws")
            elif not re.fullmatch("[0-9a-f]{64}", row[key]):
                raise ValueError("Missing or invalid pairing digest")
        if any(not re.fullmatch("0|[1-9][0-9]*", row[k]) for k in FIELDS[3:14]):
            raise ValueError("Counts must be nonnegative integers")
        n = {k: int(row[k]) for k in FIELDS[3:14]}
        if (n["total"] != n["completed"] + n["skipped"] + n["incomplete"]
                or n["completed"] != n["eligible"] + n["unknown_reference"] + n["excluded"]
                or n["total"] != n["eligible"] + n["unscored"]):
            raise ValueError("Unreconciled denominators")
        if (n["supported_classes"] > n["classes"] or n["groups"] > n["eligible"]
                or bool(n["eligible"]) != bool(n["groups"]) or (not n["eligible"] and n["supported_classes"])):
            raise ValueError("Invalid support or group count")
        reported = row["interval_method"] != "NA"
        if (reported != (row["interval_source"] != "NA") or reported != (row["unavailable_reason"] == "NA")
                or (reported and not n["eligible"])):
            raise ValueError("Interval needs a method and source, or a reason for absence")
        summaries.append({"total": n["total"], "eligible": n["eligible"], "unscored": n["unscored"],
                          "coverage": n["eligible"] / n["total"] if n["total"] else None,
                          "supported_classes": n["supported_classes"], "interval_declared": reported})
    return {"arms": summaries, "paired": paired, "scores_computed": False}
