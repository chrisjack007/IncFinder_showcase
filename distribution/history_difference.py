"""Report fixed historical decisions independently of the release decision."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import tarfile

from repeatability import RULE, decision, digest, member, read, require, save, sha, table, verify_receipt


def archived(path):
    source = RULE["history"]
    require(sha(path) == source["archive_sha256"], "wrong historical archive")
    result, excluded = [], []
    with tarfile.open(path, "r:gz") as archive:
        for spec, batch in zip(RULE["sources"], source["batches"], strict=True):
            prefix = "current-output/" + batch["name"] + "/"
            contents = {k: member(archive, prefix + k) for k in batch["sha256"]}
            require(all(digest(contents[k]) == v for k, v in batch["sha256"].items()), "archive member changed")
            summary = json.loads(contents["run_summary.json"])
            require(summary["run_id"] == batch["run_id"] and summary["version"] == source["version"]
                    and summary["input"]["sha256"] == spec["sha256"] and summary["weighted"]["method"] == RULE["method"]
                    and summary["prediction"]["threshold_mode"] == "ct", "historical run identity")
            rows = table(contents["sequence_results.csv"])
            records = table(contents["prepared/records.tsv"], "\t")
            for record in records:
                # The original length-demo batch also contains a duplicate and two unscored controls.
                # Select the predeclared cohort first, then pair originals exclusively by sequence digest.
                if record["record_id"] not in spec["ids"]:
                    excluded.append({"batch": batch["name"], "id": record["record_id"],
                                     "status": record["status"], "sha256": record["sequence_sha256"]})
                    continue
                matches = [row for row in rows if all(record[key] == row[key] for key in ("record_id", "row_index"))]
                for row in matches:
                    result.append({"id": row["record_id"], "sha256": record["sequence_sha256"],
                                   "batch": batch["name"], "input_sha256": spec["sha256"], "run_id": batch["run_id"],
                                   **decision(row, summary["prediction"]["label_order"])})
    return result, excluded


def differences(rows, reference, labels, criterion=None):
    indexed = defaultdict(list)
    for row in reference:
        indexed[row["sha256"]].append(row)
    require(len({r["sha256"] for r in rows}) == len(rows), "duplicate current sequence")
    changes = {label: {"gained": [], "lost": []} for label in labels}
    gates = {"pass_to_fail": [], "fail_to_pass": []}
    pairs, missing, conflicts, changed = [], [], [], []
    for row in rows:
        key = row["id"]
        options = indexed[row["sha256"]]
        if not options:
            missing.append(key)
            continue
        if len(options) != 1:
            conflicts.append(key)
            continue
        old, = options
        before, after = set(old["labels"]), set(row["labels"])
        if not (before | after) <= set(labels):
            conflicts.append(key)
            continue
        flip = old["gate"] != row["gate"]
        if flip:
            gates["pass_to_fail" if old["gate"] else "fail_to_pass"].append(key)
        for label in after - before:
            changes[label]["gained"].append(key)
        for label in before - after:
            changes[label]["lost"].append(key)
        if flip or before != after:
            changed.append(key)
        pairs.append({"current": row, "previous": old, "gate_changed": flip,
                      "gained": sorted(after - before), "lost": sorted(before - after)})
    ratio = len(changed) / len(pairs) if pairs else None
    judgment = "未建立适用标准"
    if criterion is not None:
        require(criterion["metric"] == "changed_fraction" and criterion["source"]
                and 0 <= criterion["maximum"] <= 1, "unknown or incomplete historical standard")
        judgment = "无法判断" if ratio is None else ("可接受" if ratio <= criterion["maximum"] else "超出接受范围")
    positives = {
        label: {"reference": sum(label in p["previous"]["labels"] for p in pairs),
                "current": sum(label in p["current"]["labels"] for p in pairs)}
        for label in labels
    }
    return {"positive_counts": positives, "matched": len(pairs), "missing": missing, "conflicts": conflicts, "changed_count": len(changed),
            "changed": changed, "changed_fraction": ratio, "gates": gates,
            "gate_counts": {k: len(v) for k, v in gates.items()}, "labels": changes,
            "label_counts": {k: {direction: len(ids) for direction, ids in v.items()} for k, v in changes.items()},
            "pairs": pairs, "criterion": criterion, "judgment": judgment,
            "cause": "原因未确认" if changed else ("未观察到变化" if pairs else "无可比记录")}


def report(evidence, bundle, archive):
    reg, receipt = verify_receipt(evidence, bundle)
    current = receipt["runs"][0]
    reference, excluded = archived(archive)
    data = differences(current["sequences"], reference, reg["label_order"], RULE["history"]["criterion"])
    data.update(history_checker_sha256=sha(Path(__file__)), version=reg["version"], run_id=current["run_id"], reference=RULE["history"],
                repeatability_sha256=sha(evidence / "repeatability.json"), excluded_from_reference=excluded, controls_delivery=False)
    save(evidence / "history.json", data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("evidence", "bundle", "archive"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    data = report(args.evidence, args.bundle, args.archive)
    print(data["changed_count"], "/", data["matched"], data["judgment"])
