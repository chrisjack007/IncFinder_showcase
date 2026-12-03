"""Verify GitHub's archived bytes and bind release, CI tree and install evidence."""

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def package(release, runs, archives, target):
    """Keep original archives even for failed jobs. Never convert absent evidence to a pass."""
    tag, commit, tree = (release[key] for key in ("tag", "commit", "tree"))
    if not re.fullmatch(r"v[0-9A-Za-z.]+-linux\.[0-9]+", tag):
        raise ValueError("Invalid native release tag")
    if not all(re.fullmatch(r"[a-f0-9]{40}", item) for item in (commit, tree)):
        raise ValueError("Invalid signed Git source identity")
    blobs = {"release.json": json_bytes(release), "runs.json": json_bytes(runs)}
    report = {"schema": 1, "release": tag, "signed_commit": commit, "signed_tree": tree, "artifacts": {}}
    for group, prefix, workflow in (
        ("distribution", "linux-evidence-distribution-", "engineering"),
        ("engine", "linux-evidence-engine-", "engineering"),
        ("assessment", "linux-assessment-", "engineering"),
        ("signed-install", "linux-signed-install-", "installation"),
    ):
        run = runs[workflow]
        attempt = run["run_attempt"]
        name = prefix + (f"{run['id']}-" if group == "signed-install" else "") + str(attempt)
        entry = {"run_id": run["id"], "attempt": attempt, "conclusion": run["conclusion"], "name": name}
        report["artifacts"][group] = entry
        items = [a for a in run["artifacts"] if a["name"] == name]
        if not items:
            entry["availability"] = "MISSING"
            continue
        if len(items) != 1:
            raise ValueError(f"Ambiguous artifact {name}")
        artifact = items[0]
        data = (archives / (group + ".zip")).read_bytes()
        if artifact["digest"] != "sha256:" + digest(data):
            raise ValueError(f"GitHub artifact SHA-256 mismatch: {name}")
        blobs["actions/" + group + ".zip"] = data
        entry.update(availability="PRESENT", id=artifact["id"], sha256=digest(data))
        with zipfile.ZipFile(io.BytesIO(data)) as zipped:
            if zipped.testzip() or len(zipped.namelist()) != len(set(zipped.namelist())):
                raise ValueError("Damaged or ambiguous evidence ZIP")
            if group == "signed-install":
                if "release.json" in zipped.namelist():
                    identity = json.loads(zipped.read("release.json"))
                    if any(identity[key] != release[key] for key in ("tag", "commit", "tree")):
                        raise ValueError("Signed-install release identity mismatch")
                entry["routes"] = {}
                for route in ("native", "conda-3.11", "conda-3.12"):
                    file = route + ".json"
                    if file in zipped.namelist():
                        route_data = json.loads(zipped.read(file))
                        if (route_data["tag"], route_data["engine"], route_data["route"]) != (tag, release["version"], route):
                            raise ValueError("Signed-install route identity mismatch")
                        entry["routes"][route] = {k: route_data[k] for k in ("software_install", "model_inference")}
            elif "receipt.json" in zipped.namelist():
                receipt = json.loads(zipped.read("receipt.json"))
                if (receipt["tree"] != tree or receipt["source_sha"] != run["head_sha"]
                        or str(receipt["run_id"]) != str(run["id"])
                        or str(receipt["run_attempt"]) != str(attempt)):
                    raise ValueError("Engineering receipt belongs to a different source, tree or run")
                entry["receipt_schema"] = receipt["schema"]
    blobs["index.json"] = json_bytes(report)
    blobs["SHA256SUMS"] = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(blobs.items())).encode()
    with zipfile.ZipFile(target, "x") as result:
        for name, data in sorted(blobs.items()):
            member = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            result.writestr(member, data)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("release", "runs", "archives", "output"):
        parser.add_argument("--" + field, required=True, type=Path)
    args = parser.parse_args()
    package(json.loads(args.release.read_bytes()), json.loads(args.runs.read_bytes()), args.archives, args.output)
