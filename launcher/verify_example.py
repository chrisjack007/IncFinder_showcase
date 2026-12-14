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
        "Sequence_results": "98f472b71c0848ae44d8ed60c424599c6774629bca5caba6dceed173227ddbca",
        "Stage1": "c00a944e8e08d57dcfde04cf6c3e449bf6eb21681d9230ef5a79489dd5901926",
        "Stage2_probability": "64225f5847b0a439ff1c5a0c9b98c0e66ecb2ab5476fd1ebe335310e405525ad",
        "Inc_prediction": "d0b8b66cd3a0e5d38fc050bba94f8fd71de5f527917030c7c028ec9e9d31d0ec",
        "Inc_result": "ad1025a4bc9c6c362baa55657b6134f81a2583a57341bea6ec6659f844f73a05"
    },
    "fastq": {
        "Sequence_results": "19ac37e4f89cc1141a9fcc24dead77fd1a7a0582c86ff05ec350cec83eae0322",
        "Stage1": "dbf20fece739c49c9199002c0dea0162993f115d9bb03e822eab5c75281e3a71",
        "Stage2_probability": "c12ef7100fbc25f8dbae5f09d268824262a8cf2cfddbc24d643053a3a48f9822",
        "Inc_prediction": "0d3f32dd3b4924af02849af03f96b92962d6bae28fd7ae7b34e399efca750000",
        "Inc_result": "885a95df31b2868f34dd886636e6e5caf167af03f635b34892cd163196b9ab0a"
    }
}


def require(matches, field):
    if not matches:
        raise ValueError(f"Mismatch / 不一致: {field}")


def verify_workbook(path, input_format):
    from openpyxl import load_workbook

    digests = SHEET_DIGESTS[input_format]
    workbook = load_workbook(path, read_only=True, data_only=False)
    try:
        require(workbook.sheetnames == list(digests), "XLSX worksheet names and order")
        for sheet in workbook.worksheets:
            rows = list(sheet.values)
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

    from ntv3_tsrf.result_layout import member
    from ntv3_tsrf.output_metadata import verify_result_metadata
    summary = json.loads(member(directory, "run_summary.json").read_bytes())
    verify_result_metadata(directory, summary, json.loads(member(directory, "prediction.json").read_bytes()))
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
    require(prediction["label_order"] == labels, "prediction.label_order")

    with np.load(member(directory, "probabilities.npz"), allow_pickle=False) as arrays:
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

    with member(directory, "inc_results.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == ["row_index", "Header", "Result", "final_status", "predicted_label_count",
                                      "predicted_labels", "gate_pass", "internal_status"],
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
                "internal_status": status,
            }
            require(None not in row, f"inc_results.csv extra field in row {index}")
            for field, value in fields.items():
                require(row.get(field) == value, f"inc_results.csv row {index} {field}")
        require(next(reader, None) is None, "inc_results.csv extra row")
    verify_workbook(directory / "inc_predictions.xlsx", input_format)


def main():
    from ntv3_tsrf.common import ROOT, load_thresholds, read_json

    parser = argparse.ArgumentParser(description=__doc__, add_help=False, allow_abbrev=False)
    parser.add_argument("-h", "--h", "--help", action="help", help="Show options and exit")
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
