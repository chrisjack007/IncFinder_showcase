"""Run one IncFinder prediction per input path, in manifest order."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def run_batch(manifest, output, model_dir, allow_encoder_drift):
    entries = [line for line in manifest.read_text(encoding="utf-8-sig").splitlines() if line]
    if not entries:
        raise ValueError("The UTF-8 input list is empty")
    output.mkdir(parents=True, exist_ok=False)
    seen = {}
    failures = 0
    with (output / "runs.tsv").open("x", encoding="utf-8", newline="") as ledger, (
        output / "failed.tsv"
    ).open("x", encoding="utf-8", newline="") as rejected:
        table = csv.writer(ledger, delimiter="\t")
        failed = csv.writer(rejected, delimiter="\t")
        table.writerow(["index", "input", "sha256", "status", "exit_code", "run_id", "result", "log"])
        failed.writerow(["index", "input", "exit_code", "reason"])
        for index, entry in enumerate(entries, 1):
            path = (manifest.parent / entry).resolve()
            task = output / f"{index:06d}"
            digest = run_id = reason = ""
            status, code = "FAILED", 1
            task.mkdir()
            result = task / "result"
            log = task / "predict.log"
            try:
                if path in seen:
                    digest = seen[path]
                    raise ValueError("Duplicate input path")
                seen[path] = ""
                with path.open("rb") as source:
                    digest = hashlib.file_digest(source, "sha256").hexdigest()
                seen[path] = digest
                argv = [sys.executable, "-B", "-m", "incfinder", "predict", str(path),
                        "--model-dir", str(model_dir), "--output", str(result),
                        "--device", "cpu", "--threads", "4", "--jobs", "1", "--batch-size", "1",
                        "--threshold-mode", "ct"]
                if allow_encoder_drift:
                    argv.append("--allow-encoder-drift")
                with log.open("x", encoding="utf-8") as stream:
                    code = subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT,
                                          env={**os.environ, "INCFINDER_RUN_DIR": str(task / "state")}).returncode
                if code:
                    records = list((task / "state").glob("*/run.json"))
                    if len(records) == 1:
                        run_id = records[0].parent.name
                    reason = f"Prediction failed; see {log.name}"
                else:
                    summary = json.loads((result / "run_summary.json").read_bytes())
                    run_id = summary["run_id"]
                    if summary["execution_status"] != "PASS" or summary["input"]["sha256"] != digest:
                        raise ValueError("Prediction status or input checksum mismatch")
                    status = "PASS"
            except (OSError, ValueError, KeyError) as error:
                code, reason = 1, str(error)
            if status != "PASS":
                failures += 1
                failed.writerow([index, str(path), code, reason])
                rejected.flush()
            table.writerow([index, str(path), digest, status, code, run_id,
                            str(result) if status == "PASS" else "", str(log) if log.exists() else ""])
            ledger.flush()
    print(f"{len(entries)} entries, {failures} failed; {output / 'runs.tsv'}")
    return int(failures != 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="UTF-8 text, one input path per line; relative to the list")
    parser.add_argument("--output", type=Path, required=True, help="New batch directory")
    parser.add_argument("--model-dir", type=Path, required=True, help="Verified model directory")
    parser.add_argument("--allow-encoder-drift", action="store_true", help="Accept raw-sequence research-preview status")
    args = parser.parse_args()
    try:
        return run_batch(args.manifest.resolve(), args.output.resolve(), args.model_dir.resolve(),
                         args.allow_encoder_drift)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
