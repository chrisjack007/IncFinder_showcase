"""Run each input on its own and audit the weighted results using the signed IncFinder bundle."""
import argparse
import csv
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

SKIPPED = "SKIPPED_NO_PREDICTABLE_FRAGMENTS"
SUFFIXES = (".fa", ".fasta", ".fna", ".fq", ".fastq")
COLUMNS = ("index", "input", "input_sha256", "predict_exit", "status", "run_id",
           "verified_class_rows", "matrix_sha256", "manifest_sha256", "directory", "detail")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def table(path, delimiter):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter, strict=True))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run_one(args, source, task, row, labels):
    result = task / "prediction"
    tool_dir = args.package_dir / "share/incfinder-launcher/tools"
    incfinder = [sys.executable, "-m", "incfinder"]
    row["input_sha256"] = sha256(source)
    state = task / "state"
    env = {**os.environ, "INCFINDER_RUN_DIR": str(state)}
    with (task / "predict.log").open("w") as log, (task / "summary.json").open("w") as out:
        command = [*incfinder, "predict", "--input", str(source), "--output", str(result),
                                  "--model-dir", str(args.model_dir), "--device", args.device,
                                  "--length-mode", "weighted"]
        process = subprocess.run(command,
                                 env=env, stdout=out, stderr=log)
    row["predict_exit"] = process.returncode
    if process.returncode:
        records = list(state.glob("*/run.json"))
        if len(records) == 1:
            row["run_id"] = records[0].parent.name
        raise ValueError("prediction failed; see predict.log")
    summary = read_json(task / "summary.json")
    if summary["status"] == SKIPPED:
        require(not result.exists() and not summary.get("run_id") and
                summary["input_sha256"] == row["input_sha256"] and
                summary["record_count"] == len(summary["records"]) > 0, "invalid skip receipt")
        row["status"] = SKIPPED
        return
    row["run_id"] = summary["run_id"]
    from ntv3_tsrf.result_layout import member

    sealed = read_json(member(result, "run_summary.json"))
    require(row["run_id"] and row["run_id"] == sealed["run_id"] and sealed["execution_status"] == "PASS"
            and sealed["length_mode"] == "weighted" and sealed["input"]["sha256"] == row["input_sha256"]
            and sealed["embedding_device"] == args.device, "unmatched prediction, device or input digest")
    for leaf in ("aggregation.json", "sequence_results.csv", "fragment_scores.tsv", "prediction.json",
                 "prepared/records.tsv", "prepared/fragments.tsv", "artifact_manifest.sha256"):
        require((member(result, leaf)).is_file(), "missing " + leaf)
    row["matrix_sha256"] = sha256(member(result, "probabilities.npz"))
    # The external Run record was written at publication, before this comparison.
    state_record = read_json(state / row["run_id"] / "run.json")
    row["manifest_sha256"] = state_record["publication"]["artifact_manifest_sha256"]
    require(state_record["run_id"] == row["run_id"] and state_record["status"] == "succeeded"
            and sha256(member(result, "artifact_manifest.json")) == row["manifest_sha256"],
            "publication record does not identify the result manifest")
    independent = task / "independent"
    prepared = task / "independent-prepared"
    commands = [
        ("recompute", [*incfinder, "weighted-recompute", result, "--output", task / "recompute",
                       "--manifest-sha256", row["manifest_sha256"]]),
        ("prepare", [sys.executable, tool_dir / "prepare_inc_fragments.py", source, "--output", prepared]),
        ("compare", [sys.executable, tool_dir / "aggregate_inc_scores.py", "--prepared", prepared,
                     "--fragment-run", result, "--compare", result, "--contract", args.package_dir / "config",
                     "--manifest-sha256", row["manifest_sha256"], "--run-id", row["run_id"],
                     "--source-input", source, "--input-sha256", row["input_sha256"],
                     "--output", independent]),
    ]
    for name, command in commands:
        with (task / (name + ".log")).open("w") as log:
            code = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
        require(code == 0, f"{name} exited {code}; see {name}.log")
    replay = read_json(task / "recompute/recompute.json")
    checked = read_json(independent / "verification.json")
    for report in (replay, checked):
        require(report["status"] == "PASS" and report["mismatches"] == [], "unresolved mismatches")
    require(replay["run_id"] == row["run_id"], "replay run ID differs")
    raw = table(prepared / "records.tsv", "\t")
    checks = table(independent / "verification.tsv", "\t")
    ids = [item["record_id"] for item in raw if item["status"] != "skipped_below_minimum"]
    require([(item["record_id"], item["category"]) for item in checks] ==
            [(record_id, label) for record_id in ids for label in labels], "incomplete 21-class audit")
    require(all(item["match"] == "True" for item in checks), "a per-class check failed")
    row["verified_class_rows"] = len(checks)
    row["status"] = "PASS"


def main():
    parser = argparse.ArgumentParser(description=__doc__, add_help=False, allow_abbrev=False)
    parser.add_argument("-h", "--h", "--help", action="help", help="Show help and exit")
    for name, help_text in (
        ("inputs", "Directory of input files"),
        ("output", "New batch directory containing the index, per-file results and verification"),
        ("model-dir", "Verified model directory"),
        ("package-dir", "IncFinder installation containing config/ and tools/"),
    ):
        parser.add_argument("--" + name, type=Path, required=True, help=help_text)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda", help="Encoder device (default cuda)")
    parser.add_argument("--pattern", help="Select one filename pattern, for example '*.fasta.gz'")
    args = parser.parse_args()
    for name in ("inputs", "output", "model_dir", "package_dir"):
        setattr(args, name, getattr(args, name).resolve())
    inputs = sorted((p for p in args.inputs.iterdir() if p.is_file() and
                     (fnmatch.fnmatchcase(p.name, args.pattern) if args.pattern else
                      p.name.lower().removesuffix(".gz").endswith(SUFFIXES))),
                    key=lambda p: os.fsencode(p.name))
    require(inputs, "no matching input files")
    from ntv3_tsrf import __version__
    catalog = read_json(args.package_dir / "dist/channel/noarch/repodata.json")
    entries = [entry for key in ("packages", "packages.conda") for entry in catalog.get(key, {}).values()]
    require(any(e["name"] == "incfinder" and e["version"] == __version__ for e in entries),
            "active IncFinder version differs from the selected release bundle")
    labels = read_json(args.package_dir / "config/contract.json")["labels"]
    require(len(labels) == len(set(labels)) == 21, "expected 21 frozen classes")
    args.output.mkdir(parents=True, exist_ok=False)
    counts = {"PASS": 0, SKIPPED: 0, "FAIL": 0}
    with (args.output / "runs.tsv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for index, source in enumerate(inputs, 1):
            task = args.output / f"{index:06d}"
            task.mkdir()
            row = dict(index=index, input=str(source), directory=task.name, status="FAIL")
            try:
                run_one(args, source, task, row, labels)
            except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
                row["detail"] = str(error)
            writer.writerow(row)
            stream.flush()
            counts[row["status"]] += 1
            print(f"{task.name} {source.name}: {row['status']}", flush=True)
    print(f"PASS={counts['PASS']} SKIPPED={counts[SKIPPED]} FAIL={counts['FAIL']}")
    return int(counts["FAIL"] != 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
