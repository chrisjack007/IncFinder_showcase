# IncFinder · native prediction

**Native command** · [Setup](02_setup.md) · [Results](03_results.md) · [Batch](04_batch.md) · [Evidence](06_details.md) · [CLI](cli.md)

## 0. Install

Follow [Setup](02_setup.md) to verify the download, choose one installation method and check model integrity. A complete local cache uses the two paths described there. Wait for both `Model integrity: PASS` and `IncFinder self-check: PASS`. To resume the same workspace, run `source ./tutorial.sh`.

For a first run, use the four-record exercise in section 2. If the calculation already exists, [read the saved results](03_results.md) directly.

## 1. Inputs

Use the activated workspace. A fresh install prepares `inputs/02_lengths.fasta` and `inputs/sample.fasta`. Preserve existing files with the same names. Before you start, `output/` has no result files.

```bash
ls -1 inputs/
```

| Job | Inputs before prediction | Outputs after prediction |
|---|---|---|
| One file | `inputs/02_lengths.fasta` | `output/001/` |
| Three separate experiments | `inputs/reads_001.fasta`, `reads_002.fasta` and `reads_003.fasta` | Use a different directory for each file |
| One batch | All three files under `inputs/lake_001/` | `output/lake_001/runs.tsv` and numbered subdirectories |
| Two batches | Two files under `inputs/river_001/` and one under `inputs/river_002/` | [One index per batch](04_batch.md) |

On a fresh installation, `ls` lists `02_lengths.fasta` and `sample.fasta`. The batch example uses a copy of `sample.fasta` as `reads_001.fasta` and copies of `02_lengths.fasta` as `reads_002.fasta` and `reads_003.fasta`. This weighted batch produces `Result files: 0 -> 95` when each child writes 31 files. The index and summary account for the other two files. Check each entry in `runs.tsv` when a file fails or is skipped.

Use UTF-8. A directory scan matches .fa, .fna, .fasta, .fq and .fastq, optionally followed by .gz, ignoring case. The first nonblank line identifies the format. Use one format per file and genuine gzip for .gz. The first whitespace-delimited field of a header must be unique in the file. Supply 1–32,000 header characters without controls. FASTA starts a record with `>`. FASTQ has an `@` header, sequence, `+` separator and exactly one printable quality character (ASCII 33–126) per base. The optional repeated identifier must match. Quality validates input only. Sequences may wrap. Use A, C, G, T and N in either case. Empty and all-N sequences are invalid. An all-N fragment can leave a longer record incomplete.

## 2. Run a prediction

Use a fresh experimental name. Run this block once.

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/001
```

### Return from incfinder predict

```text
IncFinder 0.5.0rc2.post22
Run: <run ID>
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: <duration>
Result files: 0 -> 31
output/001/sequence_results.csv
output/001/inc_predictions.xlsx
```

Check the installed version and keep the actual full Run ID. PASS describes execution. It does not establish scientific accuracy. The mode identifies how the input was processed. Of four originals, two completed, one lacked a required score and one was too short. The copy of the first sequence counts once in the original four and once within the two completed records. Elapsed measures the recorded run interval. Process startup and finalization may add time. Reuse reports verification time separately and shows the same verified file count twice. Equal counts alone cannot establish identical files. File counts cover regular files recursively under this exact result directory, excluding sibling experiments, the input, redirected terminal text and workspace run records. The final paths identify the primary CSV and workbook.

Replace `--input` with one file or a directory. Use the positional form or `--input`, never both. The model selection is NT_V3. The model files are prepared separately during setup. Specify `--device cpu` for CPU encoding, otherwise the default is CUDA. Use `--length-mode direct` (default) for 200–10,000 bp records and `weighted` to handle mixed lengths. Choose a new `--output` per experiment. Omitting it allocates a new run directory. [All options](cli.md) are also available via `incfinder predict --help`.

Change one setting at a time. `--batch-size` defaults to 1 record per encoding batch and affects device memory. `--threads` defaults to 4 CPU encoding threads. `--jobs` defaults to 1 worker per forest. Oversubscription can slow shared hosts. Use positive integers. `--dry-run` surveys resources. `--features-dir` requires verified external features. `--model-dir` changes the model store. `--max-length` defaults to 10,000. Accepting out-of-domain lengths does not establish accuracy there. A parent Run ID records ancestry. A resume Run ID requires matching saved checkpoints.

### Existing results

Repeat the original command only to select an operation. Wait for verification of the input, effective parameters, build, models and result contents. Enter one choice and press Return.

```text
1  Reuse verified results
2  Recalculate in a new directory
Choose [1/2] or q to cancel:
```

1 keeps the same Run and typically reports 31 → 31 files. Verification has its own time. 2 retains the old directory and writes a new Run beside it, from 0 files. q cancels with exit 2 and leaves the files unchanged. Use the printed destination and full ID. For a matching unattended job specify `--if-exists reuse` or `--if-exists rerun`. See the [decision diagram](03_results.md). A failed check calls for investigation or a new location.

**Optional replacement removes the previous output files.** Only use an expendable standalone result. A matching SHA-256 of the input bytes is sufficient for input identity, even after a rename. The old Run must still be verifiable. You may change settings. Do not combine with `--if-exists`. Batch roots and members, links, extra files, active runs and unproven directories are protected. The program validates the separate computation before exchanging directories. The new summary records `replaces`. Keep both results by choosing 2 instead.

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --forceoutput \
  --output output/001
```

### Terminal output

Interactive output defaults to a summary. Redirects and pipes default to JSON. Diagnostics go to stderr. Choose at most one override. These commands assume the original default run still exists.

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --if-exists reuse \
  --summary \
  --output output/001 > 001_summary.txt
```

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --if-exists reuse \
  --json \
  --output output/001 > 001_run.json
```

Use fresh filenames. Shell redirection can truncate existing files. Both files appear in your working directory, outside `output/001/`. Diagnostics may still appear in the terminal. Use `cat 001_summary.txt` to read the text, or inspect selected JSON fields below. The full JSON can contain local paths.

```bash
python -I -B - 001_run.json <<'PY'
import json, sys
from pathlib import Path
info = json.loads(Path(sys.argv[1]).read_bytes())
for key in ("run_id", "length_mode", "output_directory", "reused", "result_files"):
    print(key, info.get(key))
PY
```

With an eligible existing directory, expect `reused True` and the current Run ID. If the directory is absent, `--if-exists reuse` starts a new prediction. For a read-only check of an existing run, go to section 3.

## 3. Read the output

### incfinder predict output check

Use the activated workspace. Change only the result path on the first line to inspect another small job. This reads the CSV into memory and opens the workbook read-only. It performs no inference. For batches, start from the individual paths in the batch index.

```bash
python -I -B - output/001 <<'PY'
import csv, json, sys
from collections import Counter
from pathlib import Path
from openpyxl import load_workbook

root = Path(sys.argv[1])
info = json.loads((root / "details/07_provenance/run_summary.json").read_bytes())
print("Run", info["run_id"], root)
with (root / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
print("CSV", len(rows), "x", len(reader.fieldnames))
print("status", dict(Counter(r["status"] for r in rows)))
workbook = load_workbook(root / "inc_predictions.xlsx", read_only=True)
try:
    sheet = workbook["Sequence_results"].values
    if list(next(sheet)) != reader.fieldnames:
        raise SystemExit("Header mismatch")
    keys = ["row_index", "record_id", "length_mode", "status"]
    indices = [reader.fieldnames.index(k) for k in keys]
    for n, (r, line) in enumerate(zip(rows, sheet, strict=True), 1):
        if [r[k] for k in keys] != [str(line[i]) for i in indices]:
            raise SystemExit(f"Mismatch at data row {n}")
    print("Matched", len(rows), "rows by", *keys)
finally:
    workbook.close()
PY
```

Match the complete Run ID with the terminal. Expect `CSV 4 x 42` and `Matched 4 rows` for this exercise. Each of `predicted`, `predicted_duplicate`, `incomplete` and `skipped_below_minimum` appears once. The check covers headers, row count, order and the four printed keys. Inspect scores separately. Keep the directory and the first mismatch if the check fails.

**After replacement** use the top-level `run_id`. A nested `replaces.run_id` identifies the previous run and can appear first in the file. Reuse keeps the ID unchanged. Check `input.sha256` to distinguish files with identical names.

A depth-limited `tree -L 3 output/001` displays 27 files. Four more are inside `details/01_input/prepared/`, bringing the recursive total to 31. The direct example omits preparation and aggregation and writes 25 files.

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

### Direct mode

For a separate direct-mode example, run the two-record input in a fresh directory.

```bash
incfinder predict \
  --input inputs/sample.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode direct \
  --output output/002
```

Look for `Status: PASS`, `Mode: direct` and `Result files: 0 -> 25`. Both records completed, with zero incomplete and zero skipped. Open the paths printed for this Run.

The main files in both modes are `sequence_results.csv` and `inc_predictions.xlsx`. The first workbook sheet is `Sequence_results`. The other four sheets correspond to the four scoring CSVs. Use [the file trees and field dictionary](06_details.md) for row-level checking. The default direct example produces 25 regular files, weighted 31. Selecting `--output-formats csv,npz` omits the workbook.

```mermaid
flowchart TD
    A[Original records] --> B{Mode}
    B -->|direct| C[One score unit per record]
    B -->|weighted| D[Skip short records and group identical sequences]
    D --> E[Split long representatives]
    E --> F[Score valid fragments]
    C --> G[Stage 1 and gated Stage 2]
    F --> G
    G --> H[Four scoring tables]
    H --> I[Direct or length-weighted original rows]
    I --> J[Main CSV and workbook]
```

## 4. Thresholds

Use the default `ct` preset for the frozen per-label thresholds or `--threshold-mode u05` for 0.5 throughout. Both use a first-stage cutoff of 0.5. Compare at full precision with ≥. Overrides can change calls and which scores exist. A different call does not establish higher accuracy.

Choose one method per experiment. A partial override inherits all unspecified values from ct. Manual overrides, a JSON file and an explicit preset are mutually exclusive. Separate examples have separate paths.

### First stage only

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --stage1-threshold 0.55 \
  --output output/stage1_001
```

Or use [a partial file](configs/thresholds_stage1.json).

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --threshold-file configs/thresholds_stage1.json \
  --output output/stage1_file_001
```

### One second-stage label

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --stage2-threshold IncC=0.30 \
  --output output/incC_001
```

Or use [the equivalent file](configs/thresholds_IncC.json).

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --threshold-file configs/thresholds_IncC.json \
  --output output/incC_file_001
```

### Multiple overrides

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --stage1-threshold 0.55 \
  --stage2-threshold IncC=0.30 \
  --output output/partial_001
```

Repeat `--stage2-threshold LABEL=P` for additional distinct labels. Never mix named and uniform second-stage settings.

### All labels

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --stage1-threshold 0.55 \
  --stage2-threshold 0.40 \
  --output output/manual_001
```

Or use [the complete file](configs/thresholds_001.json).

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --threshold-file configs/thresholds_001.json \
  --output output/config_001
```

Each of these examples uses the same four records. A complete first run prints `Mode: weighted` and `Result files: 0 -> 31`, followed by the two main paths in the chosen directory. Check the new Run ID before comparing effective settings. File counts alone cannot confirm which thresholds were used.

The UTF-8 JSON object uses integer `schema_version` 1 and `model` NT_V3. Include `base_mode` ct for partial files. Otherwise supply `stage1_threshold` and all 21 distinct keys of `stage2_thresholds`. Use finite numbers in (0,1]. Empty, duplicate and unknown fields, nonnumeric values, missing required labels or a conflicting preset stop the job. Compare `label_order`, `stage2_thresholds`, `stage1_threshold` and `threshold_policy` in `details/03_prediction/prediction.json`. Confirm the exact override, default table hash and file digest, then compare the scoring rows and the main table across separate Run IDs.
