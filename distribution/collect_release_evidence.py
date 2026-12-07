"""Collect completed Actions runs for a signed release without executing their contents."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from release_evidence import package


def gh(*args):
    return subprocess.check_output(["gh", *map(str, args)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installation-run", type=int, required=True)
    parser.add_argument("--engineering-run", type=int)
    parser.add_argument("--tag")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    repo = os.environ["GITHUB_REPOSITORY"]
    base = "repos/" + repo

    def api(path):
        return json.loads(gh("api", base + "/" + path))

    def run(role, number, allow_non_main=False):
        info = api(f"actions/runs/{number}")
        workflow = "distribution.yml" if role == "engineering" else "release-linux.yml"
        permitted = ("workflow_dispatch", "push") if role == "engineering" else ("workflow_dispatch", "release")
        if (info["repository"]["full_name"] != repo or info["head_repository"]["full_name"] != repo
                or info["path"].split("@")[0] != ".github/workflows/" + workflow
                or info["event"] not in permitted or info["status"] != "completed"
                or (role == "engineering" and info["head_branch"] != "main" and not allow_non_main)):
            raise ValueError("Run is not a completed release or main workflow in this repository")
        result = {key: info[key] for key in ("id", "run_attempt", "head_sha", "head_branch", "conclusion", "event",
                                              "html_url", "path", "updated_at")}
        result["binding_basis"] = "main" if result["head_branch"] == "main" else "tree_match"
        result["artifacts"] = api(f"actions/runs/{number}/artifacts?per_page=100")["artifacts"]
        return result

    def download(record, kind, name, directory):
        matches = [a for a in record["artifacts"] if a["name"] == name]
        if not matches:
            return None
        if len(matches) != 1:
            raise ValueError("Ambiguous Actions artifact")
        item = matches[0]
        data = gh("api", base + f"/actions/artifacts/{item['id']}/zip")
        if "sha256:" + hashlib.sha256(data).hexdigest() != item["digest"]:
            raise ValueError("Actions artifact digest mismatch")
        target = directory / (kind + ".zip")
        target.write_bytes(data)
        return target

    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        install = run("installation", args.installation_run)
        original = download(install, "signed-install", f"linux-signed-install-{install['id']}-{install['run_attempt']}", scratch)
        tag = args.tag
        if original:
            with zipfile.ZipFile(original) as zipped:
                if "release.json" in zipped.namelist():
                    observed = json.loads(zipped.read("release.json"))["tag"]
                    if tag and observed != tag:
                        raise ValueError("Install run does not match selected release")
                    tag = observed
        tag = tag or install["head_branch"]
        if not re.fullmatch(r"v[0-9A-Za-z.]+-linux\.[0-9]+", tag):
            raise ValueError("Use a signed Linux release tag to bind incomplete install evidence")
        gh("release", "download", tag, "--repo", repo, "--pattern", "release.json", "--dir", scratch)
        identity = json.loads((scratch / "release.json").read_bytes())
        # Resolve annotated tags as well as lightweight tags using the commits API.
        git_tag = api("commits/" + tag)
        if (identity["tag"] != tag or (git_tag["sha"], git_tag["commit"]["tree"]["sha"])
                != (identity["commit"], identity["tree"])):
            raise ValueError("Published source tag differs from release.json")
        if install["event"] == "release" and install["head_sha"] != identity["commit"]:
            raise ValueError("Install run source differs from its signed tag")
        if args.engineering_run:
            engineering = run("engineering", args.engineering_run, allow_non_main=bool(args.tag))
        else:
            engineering = None
            for page in range(1, 6):
                listing = api(f"actions/workflows/distribution.yml/runs?branch=main&status=completed&per_page=30&page={page}")["workflow_runs"]
                for item in listing:
                    if (item["event"] in ("push", "workflow_dispatch")
                            and api("git/commits/" + item["head_sha"])["tree"]["sha"] == identity["tree"]):
                        engineering = run("engineering", item["id"])
                        break
                if engineering or not listing:
                    break
            if not engineering:
                raise ValueError("Select a completed main engineering run with the signed source tree")
        if api("git/commits/" + engineering["head_sha"])["tree"]["sha"] != identity["tree"]:
            raise ValueError("Engineering and signed trees differ")
        for group, name in (("engine", "linux-evidence-engine-"), ("distribution", "linux-evidence-distribution-"),
                            ("assessment", "linux-assessment-")):
            download(engineering, group, name + str(engineering["run_attempt"]), scratch)
        args.output.mkdir(parents=True, exist_ok=True)
        archive = args.output / (tag + "-actions-evidence.zip")
        package(identity, {"engineering": engineering, "installation": install}, scratch, archive)
        sums = args.output / "SHA256SUMS"
        sums.write_text(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n", encoding="ascii")
        evidence_tag = f"audit-{tag.replace('-linux.', '-linux')}-{install['id']}-{install['run_attempt']}"
        if output := os.environ.get("GITHUB_OUTPUT"):
            with open(output, "a", encoding="utf-8") as stream:
                print(f"tag={tag}\ncommit={identity['commit']}\nevidence_tag={evidence_tag}", file=stream)


if __name__ == "__main__":
    main()
