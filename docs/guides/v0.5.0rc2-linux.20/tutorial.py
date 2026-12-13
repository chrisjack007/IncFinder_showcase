"""Run and inspect the fixed tutorial in an isolated IncFinder workspace."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

PKG = Path(__file__).resolve().parent
RELEASE = PKG.parent
VERSION = "0.5.0rc2.post21"
TAG = "v0.5.0rc2-linux.20"
INPUT = Path("inputs/02_lengths.fasta")
COLUMNS = ("record_id", "status", "predicted_label_count", "candidate_labels",
           "incomplete_fragment_labels", "fragment_support_reason")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(file):
    return json.loads(file.read_bytes())


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def metadata():
    public = RELEASE / "release.json"
    candidate = RELEASE / "unsigned-candidate.json"
    require(public.is_file() != candidate.is_file(), "Expected one release metadata file.")
    path = public if public.is_file() else candidate
    info = read(path)
    require(info["tag"] == TAG and info["version"] == VERSION, "Wrong release.")
    if path == candidate:
        require(info["signed"] is False, "Invalid candidate metadata.")
    return path, info


def identity():
    path, info = metadata()
    archive = RELEASE / f"incfinder-{VERSION}-conda-linux-64.tar.gz"
    sha = digest(archive)
    package = PKG / f"dist/channel/noarch/incfinder-{VERSION}-py_0.conda"
    records = [read(file) for file in (Path(sys.prefix) / "conda-meta").glob("incfinder-*.json")]
    engine, = [record for record in records if record["name"] == "incfinder"]
    require(engine["version"] == VERSION and engine["sha256"] == digest(package)
            == info["installed_conda_sha256"], "Installed package differs from metadata.")
    if path.name == "unsigned-candidate.json":
        require(sha == info["archive"], "Candidate archive mismatch.")
        print("Unsigned candidate", info["source_sha"])
    else:
        require(f"{sha}  {archive.name}" in (RELEASE / "SHA256SUMS").read_text().splitlines(),
                "Archive differs from the verified checksum list.")
    print("Archive SHA-256", sha)
    print("Installed", VERSION, engine["sha256"])
    return sha


def invoke(*arguments):
    command = ["incfinder", *map(str, arguments)]
    print("$", shlex.join(command), flush=True)
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True)
    if result.returncode:
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        print("Exit", result.returncode, file=sys.stderr)
        raise SystemExit(result.returncode)
    return json.loads(result.stdout)


def check():
    import torch

    require(torch.cuda.is_available(), "CUDA unavailable. Check the GPU allocation first.")
    print("GPU", torch.cuda.get_device_name(0))
    directory = Path(os.environ["INCFINDER_MODEL_DIR"])
    cached = Path(".tutorial-cache").exists()
    flags = [] if cached else ["--download-rf", "--download-ntv3"]
    if not cached:
        directory = Path("models")
    else:
        require(directory.is_dir(), "Missing preverified cache.")
        require(invoke("models", "verify", "--model-dir", directory)["status"] == "PASS",
                "Cache is incomplete. Stop before installation.")
    report = invoke("models", "install", "--model-dir", directory, *flags)
    transfer = report["transfer_summary"]
    require(report["status"] == "PASS" and report["models"]["status"] == "PASS",
            "Model integrity check failed.")
    require(not cached or transfer["downloaded_bytes"] == 0, "Unexpected download.")
    print("Downloaded", transfer["downloaded_bytes"], "B")
    print("Reused", transfer["verified_model_reused_bytes"], "B")
    print("Model SHA-256", report["models"]["manifest_sha256"])
    status = invoke("doctor", "--model-dir", directory)
    require(status["status"] == "PASS", "Self-check failed.")
    print("Doctor PASS")


def inputs():
    source = PKG / "docs/guides" / TAG / "examples/tutorial" / INPUT.name
    INPUT.parent.mkdir(exist_ok=True)
    with INPUT.open("xb") as stream:
        stream.write(source.read_bytes())
    require(digest(INPUT) == digest(source), "Input copy mismatch.")
    print(INPUT, digest(INPUT))


def verify_result(folder, reference):
    from ntv3_tsrf.artifact_manifest import verify_published_artifacts
    from ntv3_tsrf.run_record import load_run_record

    require(folder.is_dir() and not folder.is_symlink(), f"No result at {folder}")
    require((folder / "inc_predictions.xlsx").is_file(), f"Missing workbook in {folder}")
    summary = read(folder / "run_summary.json")
    run_id = summary["run_id"]
    record = load_run_record(run_id)
    require(record["status"] == "succeeded" and record["run_id"] == run_id,
            "Missing or unsuccessful run.")
    require(Path(record["parameters"]["output"]["value"]).resolve() == folder.resolve(),
            "This run was published to a different directory.")
    manifest = record["publication"]["artifact_manifest_sha256"]
    verify_published_artifacts(folder, run_id=run_id, manifest_sha256=manifest)
    require(summary["version"] == VERSION and summary["input"]["sha256"] == digest(reference),
            "Run identity does not match this input and version.")
    print("Run", run_id)
    print("Manifest SHA-256", manifest)
    return run_id, manifest


def example():
    folder = Path("output/official")
    require(not folder.exists(), "output/official already exists. Keep the previous result.")
    report = invoke("example", "--format", "fasta", "--device", "cuda", "--output", folder)
    ref, _ = metadata()
    receipt = Path("output/example.json")
    with receipt.open("x", encoding="utf-8") as stream:
        json.dump(report, stream)
    script = PKG / "share/incfinder-launcher/tools/verify_gpu_example.py"
    subprocess.run([sys.executable, "-I", script, "--result", folder, "--summary",
                    receipt, "--release-json", ref], check=True)
    print(folder / "inc_results.csv")


def predict():
    folder = Path("output/script")
    require(not INPUT.is_symlink() and INPUT.is_file(), "Run inputs first.")
    require(not folder.exists(), "output/script already exists. Keep the previous result.")
    report = invoke("predict", "--input", INPUT, "--model", "NT_V3", "--device", "cuda",
                    "--length-mode", "weighted", "--output", folder)
    if not report.get("run_id") or not folder.exists():
        print("No published result for this input.")
        return
    if report.get("output_directory"):
        require(Path(report["output_directory"]).resolve() == folder.resolve(),
                "Unexpected prediction output.")
    run_id, _ = verify_result(folder, INPUT)
    require(run_id == report["run_id"], "Output is from a different run.")
    print(folder / "sequence_results.csv")


def tables(folder):
    from openpyxl import load_workbook

    main = folder / "sequence_results.csv"
    xlsx = folder / "inc_predictions.xlsx"
    with main.open(encoding="utf-8-sig", newline="") as stream:
        data = [[row[name] for name in COLUMNS] for row in csv.DictReader(stream)]
    book = load_workbook(xlsx, read_only=True, data_only=True)
    try:
        values = iter(book["Sequence_results"].values)
        header = next(values)
        indices = [header.index(name) for name in COLUMNS]
        rows = [["" if row[i] is None else str(row[i]) for i in indices] for row in values]
    finally:
        book.close()
    require(data and data == rows, "CSV and Sequence_results disagree.")
    print(main)
    print(xlsx, "Sequence_results")
    print(" | ".join(COLUMNS))
    for row in data:
        print(" | ".join(row))
    print("Matching rows", len(data))


def inspect(action, route):
    folder = Path("output") / route
    run_id, manifest = verify_result(folder, INPUT)
    if action == "view":
        tables(folder)
    elif action == "trace":
        row = invoke("lineage", folder, "--row", "0", "--manifest-sha256", manifest)["row"]
        print(row["record_id"], "fragments", len(row["fragments"]))
        for part in row["fragments"]:
            print(part["fragment_id"], part["start_bp"], part["stop_bp"], part["status"])
    elif action in ("conflict", "recover"):
        occupied = Path("output") / (route + "-occupied")
        recovered = Path("output") / (route + "-recovered")
        if action == "conflict":
            occupied.mkdir()
        dest = occupied if action == "conflict" else recovered
        invoke("report", folder, "--output", dest, "--manifest-sha256", manifest)
        require(action == "recover" and (dest / "inc_predictions.xlsx").is_file(),
                "Unexpected report result.")
        print(dest / "inc_predictions.xlsx")
    else:
        identity()
        print("Entry", route)
        print("Input SHA-256", digest(INPUT))
        print("Official run", read(Path("output/example.json"))["run_id"])
        print("Current run", run_id)
        print("Observations and decision: ____________________")


def main():
    actions = {"identity": identity, "check": check, "inputs": inputs, "example": example,
               "predict": predict}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[*actions, "view", "trace", "conflict", "recover", "receipt"])
    parser.add_argument("route", choices=["script", "native"], nargs="?")
    args = parser.parse_args()
    if args.action in actions:
        if args.route:
            parser.error("This command takes no route.")
        actions[args.action]()
    else:
        if not args.route:
            parser.error("Specify script or native to identify the run.")
        inspect(args.action, args.route)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (ValueError, OSError, KeyError, RuntimeError, StopIteration, TypeError) as error:
        print("ERROR:", error, file=sys.stderr)
        sys.exit(2)
