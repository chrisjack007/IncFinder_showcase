# IncFinder quickstart

[简体中文](quickstart.zh-CN.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21`

First choose the [official helper](install.en.md#auto) or [manual verification](install.en.md#manual). Continue in the `IncFinder/` workspace after extraction. Use Conda-enabled Bash on Linux x86-64 with an NVIDIA GPU and a CUDA 12.9 compatible driver.

Response blocks show key lines. Paths, times, IDs and digests vary. Stop on unexpected errors.

<a id="setup"></a>

## 1　Install and check

### Install in a new environment

`bash` calls the bundled helper. `setup` creates `env/` from the Python 3.12 lock, checks the installation and puts a shortcut here. If Conda prompts, check the destination and confirm with `y`. Append `--py311` for Python 3.11.

<!-- run:setup -->

```bash
bash release/incfinder-0.5.0rc2.post21/tutorial.sh setup
```

```text
Installed 0.5.0rc2.post21 …
Ready: env/  tutorial.sh
```

### Enter this environment

`source` activates `env/` and selects this workspace in the current Bash. After reopening a terminal, return to this `IncFinder/` and repeat this step.

<!-- run:environment -->

```bash
source tutorial.sh
```

```text
incfinder 0.5.0rc2.post21
```

### Sign in for the first download

Obtain model access first. `hf auth login` signs in interactively. Keep tokens out of commands and receipts. Skip this with a verified cache.

<!-- run:login -->

```bash
hf auth login
```

```text
Follow the hidden token prompt. Continue after login succeeds.
```

### Download and check the model files

`check` checks the GPU first, prepares `models/`, verifies model digests and runs diagnostics. Keep this directory and repeat the command after interruptions. Expect about 27.36 GB for this version.

<!-- run:check -->

```bash
bash tutorial.sh check
```

```text
GPU Tesla V100-SXM2-16GB
… 0/5 …
… 5/5 …
Downloaded 27355546503 B
Reused 0 B
Model SHA-256 …
Doctor PASS
```

An intact cache shows `Downloaded 0 B` and `Reused 27355546503 B`. A resumed transfer has different totals.

### Verify the official example

`example` runs the bundled example, verifies both records and prints this run’s CSV path.

<!-- run:example -->

```bash
bash tutorial.sh example
```

```text
2/2 OK
output/official/inc_results.csv
```

## 2　Prepare the input

Relevant paths before setup.

```text
IncFinder/
├── env/
├── tutorial.sh
└── output/official/
```

### Copy the fixed example

`inputs` copies the exercise and compares the source and destination SHA-256. It stops on a name collision.

<!-- run:inputs -->

```bash
bash tutorial.sh inputs
```

```text
inputs/02_lengths.fasta …
```

After input setup and before `predict`.

```text
IncFinder/
├── inputs/
│   └── 02_lengths.fasta
└── output/
    └── official/
```

<a id="predict"></a>

## 3　Run predict using either route

### A　Bundled helper

`predict` prints the actual command and writes to `output/script/`. B explains each argument.

<!-- run:script -->

```bash
bash tutorial.sh predict
```

```text
$ incfinder predict --input inputs/02_lengths.fasta --model NT_V3 --device cuda --length-mode weighted --output output/script
Run …
Manifest SHA-256 …
output/script/sequence_results.csv
```

### B　Native command

`predict` runs the example. `--input` selects the file, `--model` the supported model, `--device` the GPU and `--length-mode weighted` groups results by original record. `--output` selects a fresh directory.

<!-- run:native -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/native
```

```text
Main table: …/output/native/sequence_results.csv
… "run_id": "…"
```

After A the tree looks like this. For B the directory is `native/` and the final argument below becomes `native`. Use this run’s `Main table:` or `Output:` path. Start in a fresh workspace if results already exist.

```text
IncFinder/
├── inputs/02_lengths.fasta
├── run-records/…/run.json
└── output/
    ├── official/
    └── script/
        ├── sequence_results.csv
        ├── inc_predictions.xlsx
        ├── run_summary.json
        └── artifact_manifest.json
```

## 4　Review the results

### Compare the main table and workbook

`view` verifies the run ID and external digest before comparing key fields in both tables. `script` selects A.

<!-- run:view -->

```bash
bash tutorial.sh view script
```

```text
Run …
output/script/sequence_results.csv
output/script/inc_predictions.xlsx Sequence_results
demo_10001 | predicted | 0 | …
demo_120 | skipped_below_minimum | NA | …
demo_11000_tailN | incomplete | NA | …
demo_10001_copy | predicted_duplicate | 0 | …
Matching rows 4
```

In `predicted_label_count`, `0` means a completed call with no matches. `NA` means no complete call. `candidate_labels` lists unselected candidates and `incomplete_fragment_labels` records support for incomplete calls. Neither adds to the count.

### Trace the first record

`trace` opens original row zero. `script` selects A. Both fragments belong to the same original record.

<!-- run:trace -->

```bash
bash tutorial.sh trace script
```

```text
demo_10001 fragments 2
… 1 5000 …
… 5001 10001 …
```

## 5　Try a recoverable error

### Simulate an occupied destination

`conflict` creates an empty occupied destination for A and requests a report. Only this step should fail. Check the code before continuing.

<!-- run:conflict -->

```bash
bash tutorial.sh conflict script
```

```text
… already exists …
Exit 2
```

### Retry with a fresh destination

`recover` rebuilds the workbook for A in a separate directory and preserves old files.

<!-- run:recover -->

```bash
bash tutorial.sh recover script
```

```text
output/script-recovered/inc_predictions.xlsx
```

### Record this run’s identity

`receipt` prints the version, package and input digests, and IDs for A. Record your own observations.

<!-- run:receipt -->

```bash
bash tutorial.sh receipt script
```

```text
Archive SHA-256 …
Entry script
Input SHA-256 …
Official run …
Current run …
Observations and decision: ____________________
```

## Further reading

Use `inc_results.csv` and `Inc_result` for direct results, `sequence_results.csv` and `Sequence_results` for weighted results. Other sheets include `Stage1`, `Stage2_probability` and `Inc_prediction`. Counts include `predicted_records`, `incomplete` and `skipped_below_minimum`. `duplicates` is a separate count.

[Extended exercises and replay](practice.en.md) · [Operating guide](operating.en.md)
