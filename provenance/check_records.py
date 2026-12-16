"""Validate a local metadata table or print a blank TSV or fictional example."""

import argparse
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys

FORMS = {p.stem.upper(): p for p in sorted(Path(__file__).with_name("forms").glob("*.py"))
         if re.fullmatch("[bwe][0-9]{2}", p.stem)}


def form(key):
    spec = importlib.util.spec_from_file_location("record_" + key, FORMS[key])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render(module, rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=module.FIELDS, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def check(key, content):
    module = form(key)
    table = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""),
                           delimiter="\t", strict=True)
    if table.fieldnames != list(module.FIELDS):
        raise ValueError("Unexpected header. Use --template for the exact fields and order.")
    rows = []
    for row in table:
        if None in row or any(not value or value != value.strip() or not value.isprintable()
                              for value in row.values()):
            raise ValueError(f"Missing, extra or ambiguous field near line {table.line_num}")
        rows.append(row)
    if not rows:
        raise ValueError("Missing data rows")
    return {"form": key, "rows": len(rows), "table_sha256": hashlib.sha256(content).hexdigest(),
            "scope": "declared metadata only", "summary": module.validate(rows)}


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("form", choices=FORMS)
    parser.add_argument("table", nargs="?", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--template", action="store_true", help="Write just the header to stdout")
    mode.add_argument("--example", action="store_true", help="Write fictional rows to stdout")
    mode.add_argument("--describe", action="store_true", help="Explain this form")
    options = parser.parse_args(args)
    if bool(options.table) == (options.template or options.example or options.describe):
        parser.error("Supply exactly one table or one display option")
    module = form(options.form)
    try:
        if options.describe:
            print(module.__doc__)
        elif options.table:
            print(json.dumps(check(options.form, options.table.read_bytes()), indent=2, allow_nan=False))
        else:
            sys.stdout.buffer.write(render(module, module.EXAMPLE if options.example else []))
    except (OSError, csv.Error, ValueError, KeyError, TypeError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
