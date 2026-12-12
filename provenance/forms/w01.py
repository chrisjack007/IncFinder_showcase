"""Check declared links with one source per run and zero-based rows, without reading inputs.
每个 Run 对应一份来源，原行号从 0 连续递增，仅核对登记关系，不读取输入文件。
"""

from collections.abc import Iterable
import re


FIELDS = (
    "source_id", "sample_id", "run_id", "input_sha256", "config_sha256",
    "expected_rows", "row_index", "record_id",
)

# One run consumes one versioned source. Repeated runs may change configuration.
_FIRST = {
    "source_id": "inventory-v1",
    "sample_id": "shelf-A",
    "run_id": "run-1",
    "input_sha256": "1" * 64,
    "config_sha256": "2" * 64,
    "expected_rows": "2",
    "row_index": "0",
    "record_id": "item-1",
}
_SECOND = dict(_FIRST, row_index="1", record_id="item-2")
EXAMPLE = [
    _FIRST,
    _SECOND,
    dict(_FIRST, source_id="catalog-v1", sample_id="shelf-B", run_id="run-2",
         input_sha256="3" * 64, expected_rows="1"),
    dict(_FIRST, run_id="run-3", config_sha256="4" * 64),
    dict(_SECOND, run_id="run-3", config_sha256="4" * 64),
]
INVALID = [
    [_FIRST],
    [_FIRST, dict(_SECOND, row_index="0")],
    [_FIRST, dict(_SECOND, input_sha256="a" * 64)],
    [_FIRST, dict(_SECOND, config_sha256="b" * 64)],
    [*EXAMPLE[:-1], dict(EXAMPLE[-1], sample_id="shelf-B")],
    [*EXAMPLE[:-1], dict(EXAMPLE[-1], record_id="item-9")],
]


def validate(rows):
    """Require complete, zero-based row order per run and stable identities across runs."""
    sources, runs, counts, originals = {}, {}, {}, {}
    sample_keys = set()
    if not isinstance(rows, Iterable):
        raise ValueError("Expected an iterable of rows")
    fields = set(FIELDS)
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() != fields:
            raise ValueError(f"Row {number} has unexpected or missing fields")
        for key, value in row.items():
            if not isinstance(value, str) or value in ("", "NA") or value != value.strip():
                raise ValueError(f"Row {number} needs a value for {key}")
        for key in ("input_sha256", "config_sha256"):
            if not re.fullmatch("[0-9a-f]{64}", row[key]):
                raise ValueError(f"Row {number} has an invalid {key}")
        if not re.fullmatch("[1-9][0-9]*", row["expected_rows"]):
            raise ValueError(f"Row {number} needs a positive expected_rows")

        source, run = row["source_id"], row["run_id"]
        binding = (row["input_sha256"], int(row["expected_rows"]))
        if sources.setdefault(source, binding) != binding:
            raise ValueError(f"Row {number} changes the source digest or size")
        run_binding = (source, row["config_sha256"])
        if runs.setdefault(run, run_binding) != run_binding:
            raise ValueError(f"Row {number} changes the run source or configuration")

        index = counts.get(run, 0)
        if row["row_index"] != str(index) or index >= binding[1]:
            raise ValueError(f"Row {number} is out of order, duplicated or exceeds expected_rows")
        counts[run] = index + 1
        identity = (row["sample_id"], row["record_id"])
        if originals.setdefault((source, index), identity) != identity:
            raise ValueError(f"Row {number} changes the sample or record of an original row")
        sample_keys.add((source, row["sample_id"]))

    if not counts:
        raise ValueError("No run rows supplied")
    for run, (source, _) in runs.items():
        if counts[run] != sources[source][1]:
            raise ValueError(f"Run {run} is missing original rows")
    return {
        "sources": len(sources),
        "source_sample_pairs": len(sample_keys),
        "original_rows": len(originals),
        "runs": len(runs),
        "rows_per_run": counts,
    }
