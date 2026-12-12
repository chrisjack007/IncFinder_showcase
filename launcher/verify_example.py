"""Verify one CPU ct demo against the signed rc2 reference for this platform."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from zipfile import BadZipFile

# Frozen cell-value digests from the native Linux FASTA/FASTQ qualification.
# Hash the ordered, typed JSON rows; XLSX container metadata may differ.
SHEET_DIGESTS = {
    "fasta": {
        "Stage1": "593763a2041f17de6d511f43c8dcef9fd39b32a8935e6d25b9e1e22a223d1acb",
        "Stage2_probability": "69e4567ea886fd0e98cf6538142ae0e4d10373c5a808598745556d77cec0ccba",
        "Inc_prediction": "b128ce1ff1ed6b744afb9dda36b9a4912f98410cf4614628a7730d530db6ac61",
        "Inc_result": "71c3503c6436d4b19701c5d432c39269e0e0c94fe67d0d8f53865b383a4cc331",
    },
    "fastq": {
        "Stage1": "a34106a21900dd74d1eaae1d5e6a0903c01fef8d8696e9e54982dbb75fd5fb1f",
        "Stage2_probability": "153769a67e7544b5b24211ff11f29dd0d22f699cc6d32283b329e85c07ac78d8",
        "Inc_prediction": "3d5a526e6b8444ae863c78e8db66d9d9736a5485b2fcfd9b75e1d46191eb1942",
        "Inc_result": "2c9539f43de1e0a35e1c9d1f649d955e8d5ccc2b16897d232db6be769f1d55dc",
    },
}


def require(matches, field):
    if not matches:
        raise ValueError(f"Mismatch / 不一致: {field}")


def reference_rows(rows, scientific_status):
    """Check the actual status first. Only that column changed since the frozen rc2 workbooks."""
    require(scientific_status in ("RESEARCH_PREVIEW", "NOT_ESTABLISHED"), "XLSX status policy")
    require(len(rows) == 3 and rows[0].count("Scientific_status") == 1, "XLSX status column")
    index = rows[0].index("Scientific_status")
    result = [rows[0]]
    for row in rows[1:]:
        require(len(row) == len(rows[0]) and row[index] == scientific_status, "XLSX Scientific_status")
        result.append((*row[:index], "RESEARCH_PREVIEW", *row[index + 1:]))
    return result


def verify_workbook(path, input_format, scientific_status="RESEARCH_PREVIEW"):
    from openpyxl import load_workbook

    digests = SHEET_DIGESTS[input_format]
    workbook = load_workbook(path, read_only=True, data_only=False)
    try:
        require(workbook.sheetnames == list(digests), "XLSX worksheet names and order")
        for sheet in workbook:
            rows = reference_rows(list(sheet.values), scientific_status)
            body = json.dumps(rows, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            require(hashlib.sha256(body.encode()).hexdigest() == digests[sheet.title],
                    f"XLSX {sheet.title}: cell values, types or row order")
    finally:
        workbook.close()


def verify_example(directory, reference_path, reference_digest, platform, labels, thresholds,
                   run_id=None, practice_fastq=False):
    import numpy as np
    from ntv3_tsrf import __version__

    raw = reference_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == reference_digest, "example-reference.json SHA-256")
    reference = json.loads(raw)
    require(reference["schema"] == 1 and reference["software_version"] == "0.5.0rc2", "reference version")
    require(platform == "linux", "native Linux reference platform")
    expected = reference["platforms"][platform]["ct"]["arrays"]
    identifiers = reference["record_ids"]
    require(len(identifiers) == 2 and len(labels) == 21, "rc2 example dimensions")
    input_format = "fastq" if practice_fastq else "fasta"
    input_digest = reference["input_sha256"]["fasta"]
    if practice_fastq:
        # The pinned practice file contains the same two sequences in reverse order.
        input_digest = "f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41"
        identifiers = ["read-z", "read-a"]
        expected = {name: values[::-1] for name, values in expected.items()}

    summary = json.loads((directory / "run_summary.json").read_bytes())
    if run_id is not None:
        require(summary["run_id"] == run_id, "run_summary.run_id")
    require(summary["execution_status"] == "PASS", "run_summary.execution_status")
    require(summary["version"] == __version__, "run_summary.version")
    require(summary["embedding_device"] == "cpu", "embedding_device")
    plan = summary["resource_plan"]
    require(plan["threads"] == 4 and plan["jobs"] == 1, "resource_plan threads/jobs")
    require(plan["memory"]["encoding_batch_size"] == 1, "resource_plan batch size")
    require(summary["input"]["format"] == input_format, "input.format")
    require(summary["input"]["sha256"] == input_digest, "fixed example SHA-256")
    require(summary["input"]["record_count"] == len(identifiers), "input.record_count")
    prediction = summary["prediction"]
    require(prediction["threshold_mode"] == "ct", "prediction.threshold_mode")
    require(prediction["stage1_threshold"] == 0.5, "prediction.stage1_threshold")
    require(prediction["stage2_thresholds"] == thresholds, "prediction.stage2_thresholds")
    require(prediction["scientific_status"] in ("NOT_ESTABLISHED", "RESEARCH_PREVIEW"), "prediction.scientific_status")
    require(prediction["label_order"] == labels, "prediction.label_order")

    with np.load(directory / "probabilities.npz", allow_pickle=False) as arrays:
        for name, dtype in (("stage1", "float32"), ("stage2", "float32"), ("gate", "bool"), ("labels", "uint8")):
            actual = arrays[name]
            target = np.asarray(expected[name], dtype=np.float64 if name in ("stage1", "stage2") else None)
            require(actual.shape == target.shape, f"{name}.shape")
            require(actual.dtype == dtype, f"{name}.dtype")
            equal = actual == target
            if name == "stage2":
                mask_difference = np.argwhere(np.isnan(actual) != np.isnan(target))
                if mask_difference.size:
                    i, j = mask_difference[0]
                    raise ValueError(f"stage2 NA mask: {identifiers[i]} / {labels[j]}")
                equal |= np.isnan(target)
            differences = np.argwhere(~equal)
            if differences.size:
                idx = tuple(differences[0])
                where = identifiers[idx[0]] + (f" / {labels[idx[1]]}" if len(idx) == 2 else "")
                raise ValueError(f"{name}: {where}: {actual[idx]} != {target[idx]}")

    with (directory / "inc_results.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == ["row_index", "Header", "Result", "final_status", "predicted_label_count",
                                      "predicted_labels", "gate_pass", "internal_status", "Scientific_status"],
                "inc_results.csv header")
        for index, identifier in enumerate(identifiers):
            row = next(reader, None)
            require(row is not None, f"inc_results.csv missing row {index}")
            names = [label for label, on in zip(labels, expected["labels"][index]) if on]
            joined = ";".join(names)
            gate = expected["gate"][index]
            status = "Inc_called" if names else ("Inc_no_call" if gate else "Unclassified")
            fields = {
                "row_index": str(index), "Header": identifier,
                "gate_pass": str(int(gate)), "Result": joined or "Inc Unclassified",
                "predicted_labels": joined, "predicted_label_count": str(len(names)),
                "final_status": "Inc_classified" if names else "Inc_unclassified",
                "internal_status": status, "Scientific_status": prediction["scientific_status"],
            }
            require(None not in row, f"inc_results.csv extra field in row {index}")
            for field, value in fields.items():
                require(row.get(field) == value, f"inc_results.csv row {index} {field}")
        require(next(reader, None) is None, "inc_results.csv extra row")
    verify_workbook(directory / "inc_predictions.xlsx", input_format, prediction["scientific_status"])
    if prediction["scientific_status"] == "NOT_ESTABLISHED":
        print("Scientific_status differs from rc2 (RESEARCH_PREVIEW -> NOT_ESTABLISHED). "
              "The status matches this Run. All other workbook cells match the frozen example.", file=sys.stderr)


def main():
    from ntv3_tsrf.common import ROOT, load_thresholds, read_json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("platform")
    parser.add_argument("--run-id")
    parser.add_argument("--practice-fastq", action="store_true", help="Check the fixed own-reads.fastq tutorial output")
    args = parser.parse_args()
    try:
        contract = read_json(ROOT / "config" / "contract.json")
        verify_example(args.directory, args.reference, args.sha256, args.platform,
                       contract["labels"], load_thresholds(contract), args.run_id, args.practice_fastq)
    except (OSError, ValueError, KeyError, TypeError, csv.Error, BadZipFile, EOFError) as error:
        print(f"Official example check / 官方示例核验: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
