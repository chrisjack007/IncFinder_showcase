"""Run and inspect the fixed tutorial in an isolated IncFinder workspace."""

import argparse
import csv
from datetime import datetime, timezone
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
COLUMNS = ("record_id", "length_mode", "status", "predicted_label_count", "candidate_labels",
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


def identity(quiet=False):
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
        if not quiet:
            print("Unsigned candidate", info["source_sha"])
    else:
        require(f"{sha}  {archive.name}" in (RELEASE / "SHA256SUMS").read_text().splitlines(),
                "Archive differs from the verified checksum list.")
    if not quiet:
        print("Archive SHA-256", sha)
        print("Installed", VERSION, engine["sha256"])
        from ntv3_tsrf.identity import current, describe

        print(describe(current()))
    return sha


def workspace_identity(lock, reuse, *, create=False):
    from ntv3_tsrf.common import verify_package

    root = Path.cwd()
    require(sys.prefix == str(root / "env") and sys.version_info[:2] in ((3, 11), (3, 12)),
            "Wrong workspace environment. Return to the prepared IncFinder directory.")
    expected = "linux-64-py311.lock" if sys.version_info.minor == 11 else "linux-64.lock"
    require(lock == expected, "Python or dependency lock mismatch. Use the original setup options.")
    require(Path("run-records").is_dir() and Path("output").is_dir(), "Incomplete workspace.")
    require(Path("tutorial.sh").read_bytes() == (PKG / "tutorial.sh").read_bytes(),
            "Workspace launcher mismatch. Check the original archive.")
    deps = PKG / "environments" / lock
    records = [read(path) for path in (root / "env/conda-meta").glob("*.json")]
    actual = {item["fn"]: item["sha256"] for item in records if item["name"] != "incfinder"}
    locked = dict(line.rsplit("/", 1)[1].split("#") for line in deps.read_text().splitlines()
                  if line.startswith("https://"))
    require(actual == locked and locked, "Installed dependencies differ from the lock.")
    marker = Path(".tutorial-cache")
    require(reuse in ("0", "1") and marker.exists() == (reuse == "1"),
            "Cache mode differs. Use the original setup options.")
    cache = None
    if marker.exists():
        paths = Path("cache-paths.txt")
        require(not paths.is_symlink(), "Unexpected cache-paths.txt link")
        cache = paths.read_text().splitlines()
        require(len(cache) == 2 and marker.read_text().splitlines() == cache[:1]
                and all(Path(p).is_absolute() and Path(p).is_dir() for p in cache),
                "Cache location changed. Check cache-paths.txt.")
    verify_package()
    return {"archive": identity(quiet=not create), "lock": lock, "lock_sha256": digest(deps),
            "python": sys.version.split()[0], "cache": cache, "root": str(root),
            "launcher": digest(PKG / "tutorial.sh"), "helper": digest(PKG / "tutorial.py"),
            "input": digest(example_input()), "entry": digest(root / "env/bin/incfinder")}


def example_input():
    return PKG / "docs/guides" / TAG / "examples/tutorial" / INPUT.name


def verify_setup(*options):
    info = read(Path(".tutorial-install.json"))
    if not options:
        options = (info["lock"], "1" if info["cache"] is not None else "0")
    require(len(options) == 2 and info == workspace_identity(*options),
            "Installation identity mismatch. Keep this workspace and start in another directory.")


def record_setup(lock, reuse):
    info = workspace_identity(lock, reuse, create=True)
    with Path(".tutorial-install.json").open("x", encoding="utf-8") as stream:
        json.dump(info, stream, indent=2)
        stream.write("\n")


def invoke(*arguments, echo=True, capture_progress=False):
    command = ["incfinder", *map(str, arguments)]
    if echo:
        print("$", shlex.join(command), flush=True)
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True,
                            stderr=subprocess.PIPE if capture_progress else None)
    if result.returncode:
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        print("Exit", result.returncode, file=sys.stderr)
        raise SystemExit(result.returncode)
    return json.loads(result.stdout)


def display_size(count):
    require(type(count) is int and count >= 0, "Invalid byte count.")
    for scale, unit in ((10**9, "GB"), (10**6, "MB"), (10**3, "kB")):
        if count >= scale:
            return f"{count / scale:.2f} {unit}"
    return f"{count} B"


def check():
    import torch

    require(torch.cuda.is_available(), "CUDA unavailable. Check the GPU allocation first.")
    gpu = torch.cuda.get_device_name(0)
    if sys.stderr.isatty():
        print("Verifying model files. This can take several minutes…", file=sys.stderr, flush=True)
    directory = Path(os.environ["INCFINDER_MODEL_DIR"])
    cached = Path(".tutorial-cache").exists()
    flags = [] if cached else ["--download-rf", "--download-ntv3"]
    if not cached:
        directory = Path("models")
    else:
        require(directory.is_dir(), "Missing preverified cache.")
        verified = invoke("models", "verify", "--model-dir", directory, echo=False)
        require(verified["status"] == "PASS", "Cache is incomplete. Stop before installation.")
    # Keep first-download progress live. A preverified cache must not download anything.
    report = invoke("models", "install", "--model-dir", directory, *flags,
                    echo=False, capture_progress=cached)
    transfer = report["transfer_summary"]
    require(report["status"] == "PASS" and report["models"]["status"] == "PASS",
            "Model integrity check failed.")
    require(not cached or transfer["downloaded_bytes"] == 0, "Unexpected download.")
    downloaded = display_size(transfer["downloaded_bytes"])
    reused = display_size(transfer["verified_model_reused_bytes"])
    status = invoke("doctor", "--model-dir", directory, echo=False)
    require(status["status"] == "PASS", "Self-check failed.")

    now = datetime.now(timezone.utc)
    receipt = Path("output") / f"self-check-{now:%Y%m%dT%H%M%S%fZ}.json"
    record = {
        "checked_at": now.isoformat(), "version": VERSION, "gpu": gpu,
        "model_manifest_sha256": report["models"]["manifest_sha256"],
        "transfer_summary": transfer, "model_integrity": report["models"]["status"],
        "self_check": status["status"],
    }
    with receipt.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")

    print("GPU:", gpu)
    print("Downloaded:", downloaded)
    print("Reused:", reused)
    print("Model integrity:", record["model_integrity"])
    print("IncFinder self-check:", record["self_check"])


def inputs():
    source = example_input()
    require(not INPUT.is_symlink(), "Unexpected input link. Keep it and use another workspace.")
    INPUT.parent.mkdir(exist_ok=True)
    if INPUT.exists():
        require(INPUT.is_file() and digest(INPUT) == digest(source),
                f"Input differs: {INPUT}. Keep your file and use a separate workspace.")
        print("Reused verified input. Next: predict")
    else:
        with INPUT.open("xb") as stream:
            stream.write(source.read_bytes())
        require(digest(INPUT) == digest(source), "Input copy mismatch.")
    print(INPUT, digest(INPUT))


def example():
    from ntv3_tsrf.result_choice import verify_run

    folder, receipt = Path("output/official"), Path("output/example.json")
    ref, info = metadata()
    require(not folder.is_symlink() and not receipt.is_symlink(), "Unexpected example link.")
    reused = folder.exists() or receipt.exists()
    if not reused:
        report = invoke("example", "--format", "fasta", "--device", "cuda", "--output", folder)
        with receipt.open("x", encoding="utf-8") as stream:
            json.dump(report, stream)
    require(folder.is_dir() and receipt.is_file(),
            "Incomplete example. Keep output/official and use a fresh workspace.")
    expected = PKG / "examples/expected_outputs/raw_cpu.json"
    require(digest(expected) == info["reference_sha256"], "Example reference differs.")
    summary, _ = verify_run(folder, input_digest=read(expected)["input_sha256"]["fasta"])
    require(read(receipt)["run_id"] == summary["run_id"], "Official example receipt mismatch.")
    script = PKG / "share/incfinder-launcher/tools/verify_gpu_example.py"
    subprocess.run([sys.executable, "-I", script, "--result", folder, "--summary",
                    receipt, "--release-json", ref], check=True)
    if reused:
        print("Reused verified official example. Next: bash tutorial.sh inputs")
    print("Official run", summary["run_id"])
    print(folder / "sequence_results.csv")


def selected(route, *, display=True):
    from ntv3_tsrf.result_choice import current_selection

    folder, run_id, manifest = current_selection(route, digest(INPUT))
    if display:
        from ntv3_tsrf.identity import describe, provenance

        info = provenance(folder, {"run_id": run_id, "internal_files": "verified"}, manifest)
        print("Current software")
        print(describe(info["current_software"]))
        print("Result origin")
        print(describe(info["result_origin"]))
        print("Verification")
        print(describe(info["verification"]))
        print("Run", run_id)
        print("Manifest SHA-256", manifest)
    return folder.relative_to(Path.cwd()), run_id, manifest


def predict(policy):
    require(not INPUT.is_symlink() and INPUT.is_file(), "Run inputs first.")
    require(digest(INPUT) == digest(example_input()), "Practice input differs from this package.")
    flags = ["--if-exists", policy] if policy else []
    report = invoke("predict", "--input", INPUT, "--model", "NT_V3", "--device", "cuda",
                    "--length-mode", "weighted", "--output", "output/script", *flags)
    require(report.get("run_id"), "No published result for this input.")
    folder, run_id, _ = selected("script", display=False)
    require(folder.resolve() == Path(report["output_directory"]) and run_id == report["run_id"],
            "Displayed result is from a different run.")
    from ntv3_tsrf.cli import prediction_summary
    print(prediction_summary(report, INPUT, folder))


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
    folder, run_id, manifest = selected(route)
    if action == "view":
        tables(folder)
    elif action == "trace":
        row = invoke("lineage", folder, "--row", "0", "--manifest-sha256", manifest)["row"]
        print(row["record_id"], "fragments", len(row["fragments"]))
        for part in row["fragments"]:
            print(part["fragment_id"], part["start_bp"], part["stop_bp"], part["status"])
    elif action in ("conflict", "recover"):
        occupied = folder.with_name(folder.name + "-occupied")
        recovered = folder.with_name(folder.name + "-recovered")
        require(not occupied.is_symlink() and not recovered.is_symlink(), "Unexpected report link.")
        if action == "conflict":
            occupied.mkdir(exist_ok=True)
        elif recovered.exists():
            recovered = folder.with_name(folder.name + "-recovered-" +
                                         datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        dest = occupied if action == "conflict" else recovered
        invoke("report", folder, "--output", dest, "--manifest-sha256", manifest)
        require(action == "recover" and (dest / "inc_predictions.xlsx").is_file(),
                "Unexpected report result.")
        print(dest / "inc_predictions.xlsx")
    else:
        identity()
        print("Practice acceptance and troubleshooting only. No prediction or submission.")
        print("Entry", route)
        print("Input SHA-256", digest(INPUT))
        official = read(Path("output/example.json"))
        require(official["run_id"] == read(Path("output/official/details/07_provenance/run_summary.json"))["run_id"],
                "Official example receipt mismatch.")
        print("Official run", official["run_id"])
        print("Current output", folder)
        print("Current run", run_id)
        print("Observations and decision: ____________________")


def main():
    if any(arg in ("-h", "--help", "--h") for arg in sys.argv[1:]):
        return subprocess.run(["bash", str(Path(__file__).with_name("tutorial.sh")), "--help"], check=True)
    if sys.argv[1:2] == ["record-setup"]:
        return record_setup(*sys.argv[2:])
    if sys.argv[1:2] == ["verify-setup"]:
        return verify_setup(*sys.argv[2:])
    if os.environ.get("INCFINDER_TUTORIAL_ROOT"):
        verify_setup()
    actions = {"identity": identity, "check": check, "inputs": inputs, "example": example,
               "predict": predict}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=[*actions, "view", "trace", "conflict", "recover", "receipt"])
    parser.add_argument("route", choices=["script", "native"], nargs="?")
    parser.add_argument("--if-exists", choices=("reuse", "rerun"),
                        help="Only for verified matching prediction results.")
    args = parser.parse_args()
    if args.if_exists and args.action != "predict":
        parser.error("--if-exists applies to predict only.")
    if args.action in actions:
        if args.route:
            parser.error("This command takes no route.")
        if args.action == "predict":
            predict(args.if_exists)
        else:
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
