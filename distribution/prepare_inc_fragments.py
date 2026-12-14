"""Prepare full-length weighted fragments without loading a model.

This is the independent front-end named in the linux.6 rectification plan.  It
uses the engine's deterministic planning primitives but does not start a Run,
verify model assets or import the aggregation code.
"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "NT_V3_650M_TSRF_SW"
sys.path.insert(0, str(ENGINE))

from ntv3_tsrf.common import sha256  # noqa: E402
from ntv3_tsrf.length_mode import plan_input, write_plan  # noqa: E402


def prepare(source, output, limits=None):
    plan = plan_input(source, limits)
    written = write_plan(plan, source, output)
    prepare_json = written["prepare"]
    return {
        "status": "PREPARED",
        "input": str(source),
        "input_sha256": prepare_json["input_sha256"],
        "output": str(output),
        "length_range_bp": prepare_json["length_range_bp"],
        "record_count": prepare_json["record_count"],
        "fragment_count": prepare_json["fragment_count"],
        "representative_fragment_count": prepare_json["representative_fragment_count"],
        "counts": prepare_json["counts"],
        "outputs": prepare_json["outputs"],
        "prepare_sha256": sha256(Path(output) / "prepare.json"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, add_help=False, allow_abbrev=False)
    parser.add_argument("-h", "--h", "--help", action="help", help="Show help and exit")
    parser.add_argument("input", type=Path, help="Original sequence file")
    parser.add_argument("--output", type=Path, required=True, help="New directory for records, fragments and preparation metadata")
    parser.add_argument("--limits", type=int, nargs=2, metavar=("LOWER", "UPPER"), help="Override the default length bounds in bp")
    args = parser.parse_args(argv)
    try:
        report = prepare(args.input, args.output, tuple(args.limits) if args.limits else None)
    except (OSError, ValueError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
