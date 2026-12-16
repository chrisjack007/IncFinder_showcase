"""Check retained Run files against a separately trusted publication receipt."""

import argparse
import json
from pathlib import Path
import re
import sys


def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("Duplicate receipt keys")
    return result


def verify(directory, receipt):
    root = directory.resolve(strict=True)
    if receipt.resolve(strict=True).is_relative_to(root):
        raise ValueError("Supply a trusted receipt outside the result directory")
    record = json.loads(receipt.read_bytes(), object_pairs_hook=unique)
    publication = record.get("publication", record) if isinstance(record, dict) else None
    if not isinstance(publication, dict) or not isinstance(record.get("run_id"), str):
        raise ValueError("Missing Run identity or publication")
    expected = publication.get("artifact_manifest_sha256")
    if not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("Missing or invalid trusted artifact_manifest_sha256")
    from ntv3_tsrf.artifact_manifest import verify_published_artifacts

    manifest = verify_published_artifacts(root, run_id=record["run_id"], manifest_sha256=expected)
    retained = sorted(e["path"] for e in manifest["artifacts"] if e["storage"] == "retained")
    return {"run_id": manifest["run_id"], "artifact_manifest_sha256": expected,
            "retained_files": retained, "verified_count": len(retained),
            "scope": "retained file identity only", "external_references_checked": False,
            "numerical_comparison": "NOT_RUN"}


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("receipt", type=Path, help="Independently saved Run JSON or compact receipt")
    opts = parser.parse_args(args)
    try:
        report = verify(opts.directory, opts.receipt)
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"))
    main()
