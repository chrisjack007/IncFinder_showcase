# Read an existing result

[Native command](01_native.md) · [Setup](02_setup.md) · **Results** · [Batch](04_batch.md) · [Evidence](06_details.md) · [CLI](cli.md)

Use the exact path printed for your Run. Start with `sequence_results.csv` or the first sheet of `inc_predictions.xlsx`. For a batch, open `runs.tsv` first and use the directory in the matching row.

## Inspect without calculating

Run from the workspace. Change the first line if you chose a different directory.

```bash
run=output/001
ls -1 "$run"
head -n 2 "$run/sequence_results.csv"
python -I -B - "$run/details/07_provenance/run_summary.json" <<'PY'
import json, sys
from pathlib import Path
meta = json.loads(Path(sys.argv[1]).read_bytes())
print("Run", meta["run_id"])
if "replaces" in meta:
    print("Previous Run", meta["replaces"]["run_id"])
PY
```

Use the top-level `run_id` for the current files. After a replacement, `Previous Run` identifies the superseded files.

Expect the CSV, workbook, `scoring/` and `details/`. Match the full `run_id` to `run-records/<run_id>/run.json`. Reading does not add any files. CSV fields may contain line breaks, so a physical line count is unsuitable for counting records.

## When a directory already exists

Only repeat a command to make a decision about the matching result. If it is absent, this command starts a calculation. For the four-record exercise there are normally 31 files in `output/001/` before you repeat it.

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/001
```

Wait for `Choose [1/2] or q to cancel:`. Type **one** response, then press Enter.

| Choice | Result | What to check |
|---|---|---|
| `1` | Recheck and reuse | `No new prediction`, same Run and same files. Verification time is separate |
| `2` | Calculate again | `New calculation requested`, a different Run and a new sibling directory. Keep both |
| `q` | Cancel, exit 2 | An existing-directory message can accompany cancellation. Original unchanged |
| Verification fails | No reuse | Check build, inputs, options and integrity. Do not assume a prompt will appear |

```mermaid
flowchart TD
  A[Requested directory] --> B{Already exists}
  B -->|No| C[New calculation]
  B -->|Yes| D{Matches and verifies}
  D -->|No| E[Stop and preserve files]
  D -->|Yes| F[Choose once]
  F -->|1| G[Verify again and reuse]
  F -->|2| H[New directory and Run]
  F -->|q| E
```

```text
output/
├── 001/            original result, 31 files
└── 001-rerun-…/    only after a successful choice 2, 31 additional files
```

With redirected input, choose a new directory or specify `--if-exists reuse` or `--if-exists rerun` on the original request. A missing directory still starts a calculation with `reuse`. Do not use this as a read-only check. Never use forced replacement for a batch member.

## Locate a record

For the four-record example, two records completed, one was too short and one was incomplete. One of the completed records is a duplicate. The four records share three actual scoring units. `0` labels is a completed decision. `NA` means a value is unavailable. `PASS` confirms execution only.

Read `row_index` from the main table. The following example prints the actual Run, path, selected row and applicable fragment links. It creates no new results. For repeated names, verify the original row and representative in the mapping tables as well.

```bash
run=output/001
row=0
python -I -B - "$run" "$row" <<'PY'
import csv, json, sys
from pathlib import Path
root, row = Path(sys.argv[1]).resolve(), int(sys.argv[2])
meta = root / "details/07_provenance/run_summary.json"
print("Run", json.loads(meta.read_bytes())["run_id"], root)
with (root / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as f:
    r = next((x for x in csv.DictReader(f) if int(x["row_index"]) == row), None)
if r is None:
    raise SystemExit("No such row_index")
print(r["record_id"], r["status"], r["predicted_label_count"])
if r["length_mode"] == "weighted":
    with (root / "details/04_aggregation/fragment_scores.tsv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        for x in csv.DictReader(f, delimiter="\t"):
            if (x["record_id"], x["representative_id"]) == (r["record_id"], r["representative_id"]):
                print(x["fragment_id"], x["start_bp"], x["stop_bp"], x["failure_reason"])
PY
```

In the practice file, row 0 is `demo_10001`. Its two inclusive spans are 1–5000 and 5001–10001. A missing row means you should recheck the path and the zero-based index. Use [the evidence guide](06_details.md) for a full cross-check.

## File counts

Count regular files recursively inside a single result. Exclude environment, model cache, input and workspace records. A cached check adds one self-check JSON outside the result. Reconnecting does not repeat a prediction.

| Default delivery | Main files | Scoring files | Detail files | Total |
|---|---:|---:|---:|---:|
| weighted | 2 | 4 | 25 | 31 |
| direct | 2 | 4 | 19 | 25 |

```mermaid
flowchart LR
  A[Input] --> B[Preparation and annotation]
  B --> C[Features]
  C --> D[Two-stage scores]
  D --> E[Scoring tables]
  D -->|weighted| F[Aggregate over original length]
  F --> G[Sequence table]
  D -->|direct| G
  G --> H[Workbook]
  E --> H
  H --> I[Summary and manifests]
  I -.-> J[Workspace Run record]
```

### Match the counters to the primary table

In `weighted` mode, `weighted.counts` summarizes the original records. `record_count = predicted_records + incomplete + skipped_below_minimum`. The total already includes `duplicates`. Use `--summary` for text or `--json` for the current operation. The table below maps each primary file to the workbook.

| Mode | Main CSV | Worksheet |
|---|---|---|
| `direct` | `sequence_results.csv` | `Sequence_results` |
| `weighted` | `sequence_results.csv` | `Sequence_results` |

| File in `scoring/` | Worksheet |
|---|---|
| `layer1_decisions.csv` | `Stage1` |
| `layer2_probabilities.csv` | `Stage2_probability` |
| `inc_label_predictions.csv` | `Inc_prediction` |
| `inc_results.csv` | `Inc_result` |

In this exercise, `predicted_label_count` is 0 after a completed prediction with no labels. `NA` indicates an unavailable value. An empty field between delimiters indicates an empty list.

```text
record_id | length_mode | status | predicted_label_count | candidate_labels | incomplete_fragment_labels | fragment_support_reason
demo_10001 | weighted | predicted | 0 |  |  |
demo_120 | weighted | skipped_below_minimum | NA | NA |  | below_minimum_length
demo_11000_tailN | weighted | incomplete | NA | NA | NA | full_length_incomplete
demo_10001_copy | weighted | predicted_duplicate | 0 |  |  |
```
