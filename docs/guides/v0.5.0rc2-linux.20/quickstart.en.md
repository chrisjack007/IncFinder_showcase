# IncFinder quickstart

[简体中文](quickstart.zh-CN.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21`

**First run**　Use Conda-enabled Bash on Linux x86-64 with an NVIDIA GPU and a driver compatible with CUDA 12.9. For a published release, use the [official helper](install.en.md#auto) or [manual verification](install.en.md#manual). Start step 1 in `IncFinder/` after extraction. For unsigned candidates follow the separate handoff.

**Already installed**　[Activate the environment](#resume) in the original workspace. If a result exists, [open the selected run](#read-results) directly. Return to step 3 only to run again.

Paste one Bash block at a time and wait for it to finish. Output excerpts use ellipses for variable paths, times and IDs. Keep the example options unchanged. On an unexpected error, stop, keep the files and last few lines, and [review the troubleshooting notes](operating.en.md#receipts).

<a id="setup"></a>

## 1　Install and check

### Install in a new environment

`bash` calls the bundled helper. `setup` creates `env/` from the Python 3.12 lock, checks the installation and puts a shortcut here. Append `--py311` for Python 3.11. Repeat setup with the same options. The helper reuses the environment only after checking its archive, installation and dependencies.

<!-- run:setup -->

```bash
bash release/incfinder-0.5.0rc2.post21/tutorial.sh setup
```

```text
Installed 0.5.0rc2.post21 …
Ready: env/  tutorial.sh
```

`Installed` identifies the version. `Ready` confirms that both files are ready for use. Skip creation when reconnecting.

<a id="resume"></a>

### Enter this environment

`source` activates `env/` and selects this workspace in the current Bash. After reopening a terminal, return to this `IncFinder/` and repeat this step.

<!-- run:environment -->

```bash
source tutorial.sh
```

```text
incfinder 0.5.0rc2.post21
```

Check the version. To read existing practice results, [go to step 4](#read-results). After a version change or a path mismatch, [verify the active installation](operating.en.md#switch).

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

`check` checks the GPU, verifies the model files and runs the IncFinder self-check. During the first download, the live progress indicator runs from `任务 0/5` to `任务 5/5`. This summary shows an uninterrupted download into an empty cache. Your GPU name may differ.

<!-- run:check -->

```bash
bash tutorial.sh check
```

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 27.36 GB
Reused: 0 B
Model integrity: PASS
IncFinder self-check: PASS
```

With a complete, verified model cache, the summary looks like this.

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 0 B
Reused: 27.36 GB
Model integrity: PASS
IncFinder self-check: PASS
```

Continue when both checks show `PASS`. If interrupted, retry in the same directory. `Downloaded` counts new bytes in this attempt. `Reused` counts verified model files. Resumed transfer bytes are recorded separately.

Each successful check saves the full model manifest SHA-256 and exact byte counts in `output/self-check-*.json`. The terminal uses decimal units (1 GB = 1,000,000,000 bytes).

### Verify the official example

`example` checks both records and prints the CSV path. Repeating this step verifies the example again and shows `Reused verified official example` with the original run ID.

<!-- run:example -->

```bash
bash tutorial.sh example
```

```text
2/2 OK
Official run …
output/official/sequence_results.csv
```

`2/2 OK` confirms that both example records passed the software checks. `Official run` gives their run ID. The last line locates the main table. Stop here if you only need the example.

## 2　Prepare the input

Relevant paths before setup.

```text
IncFinder/
├── env/
├── tutorial.sh
├── output/self-check-….json
└── output/official/
```

### Copy the fixed example

`inputs` copies the exercise and compares the source and destination SHA-256. It prints `Reused verified input` for identical bytes. A different file with the same name is preserved and the command stops.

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
    ├── self-check-….json
    └── official/
```

<a id="predict"></a>

## 3　Run predict using either route

Choose A for the first exercise. B shows the full options for the same task. After `PASS`, [go to step 4](#read-results).

### A　Bundled helper

`predict` prints the actual command and writes to `output/script/`. B explains each argument.

<!-- run:script -->

```bash
bash tutorial.sh predict
```

```text
$ incfinder predict --input inputs/02_lengths.fasta --model NT_V3 --device cuda --length-mode weighted --output output/script
IncFinder 0.5.0rc2.post21
Run: …
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: … min … sec
output/script/sequence_results.csv
output/script/inc_predictions.xlsx
```

Check `Mode` for `weighted`. Of four input rows, two completed, one was incomplete and one was skipped. The duplicate is included. `Elapsed` shows run time. Keep both paths at the end and skip B.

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
IncFinder 0.5.0rc2.post21
Run: …
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: … min … sec
…/output/native/sequence_results.csv
…/output/native/inc_predictions.xlsx
```

Both routes use the same setup. For B use `native` in place of `script` in the exercises. Read the paths at the end of the selected run's summary. In a terminal, `predict` prints a summary. With stdout piped or redirected, it writes one JSON object. Choose `--summary` or `--json` to override this behavior. Keep progress, prompts and errors on stderr separate when saving JSON. This tree shows a first run of A.

```text
IncFinder/
├── inputs/02_lengths.fasta
├── run-records/…/run.json
└── output/
    ├── self-check-….json
    ├── official/
    └── script/
        ├── sequence_results.csv
        ├── inc_predictions.xlsx
        ├── scoring/
        └── details/
            └── 07_provenance/
                ├── run_summary.json
                └── artifact_manifest.json
```

### Repeat a prediction

Only the requested output directory is checked. Type `1` to keep the original result and ID, `2` to compute in a new directory or `q` to cancel.

Before the menu, read Operation UTC, Current software, Result origin and Verification on stderr. Original time belongs to the saved run. The new check excludes the wait for your choice.

```text
Verified output: …/output/script
ID: …
1  Reuse verified results
2  Recalculate in a new directory
Choose [1/2] or q to cancel:
```

After option `2`, use the new path and ID shown on screen. The original remains available. Running the same command again checks its specified directory. Omitting `--output` in the native command creates a fresh directory every time without searching for previous results.

For non-interactive runs, append `--if-exists reuse` or `--if-exists rerun` to handle verified matching results. Without a choice, the job stops. If verification fails, keep the existing files and check the input and installation, or use a separate destination for a new run.

After reuse the check prints Reuse verification. New computation reports its new location. For the field guide see [saved runs](operating.en.md#history).

To repeat, paste only the command for your chosen route. Wait for the menu before typing a choice.

<a id="read-results"></a>

## 4　Review the results

### Compare the main table and workbook

`view` verifies the run ID and external digest before comparing key fields in both tables. `script` selects A.

<!-- run:view -->

```bash
bash tutorial.sh view script
```

```text
Run …
Manifest SHA-256 …
output/script/sequence_results.csv
output/script/inc_predictions.xlsx Sequence_results
record_id | length_mode | status | predicted_label_count | candidate_labels | incomplete_fragment_labels | fragment_support_reason
demo_10001 | weighted | predicted | 0 |  |  |
demo_120 | weighted | skipped_below_minimum | NA | NA |  | below_minimum_length
demo_11000_tailN | weighted | incomplete | NA | NA | NA | full_length_incomplete
demo_10001_copy | weighted | predicted_duplicate | 0 |  |  |
Matching rows 4
```

In `predicted_label_count`, `0` means a completed call with no matches. `NA` means no complete call. `candidate_labels` lists unselected candidates and `incomplete_fragment_labels` records support for incomplete calls. Neither adds to the count. In this example, `demo_11000_tailN` has no complete call and no supporting fragment labels to list, so `incomplete_fragment_labels` reads `NA`. The skipped record `demo_120` leaves that field blank.

`Matching rows 4` confirms agreement on the selected fields for all four rows. Open the printed CSV or the `Sequence_results` worksheet. A rerun changes the directory and retains the old run. Follow `Run` to `run-records/<run_id>/run.json` for options. For your own files see [saved results](operating.en.md#history).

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

Check for two consecutive spans from 1 to 10001. Daily use ends here. See [measured comparisons](operating.en.md#timings) for the scope of the settings.

<a id="support"></a>

## 5　Optional acceptance and troubleshooting exercises

For everyday use, you can stop after reading the results. These exercises use the fixed practice input.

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

Use the displayed `recovered` path and confirm the new workbook is there. Recovery preserves the original computation.

### Print a practice receipt only for acceptance or support

`receipt` checks and prints the selected practice run, package and input identity. It never recomputes, uploads results or records a decision for you. Use the route you ran. Use both commands only when checking both routes.

<!-- run:receipt -->

```bash
bash tutorial.sh receipt script
```

```text
Run …
Manifest SHA-256 …
Unsigned candidate …
Archive SHA-256 …
Installed 0.5.0rc2.post21 …
Practice acceptance and troubleshooting only. No prediction or submission.
Entry script
Input SHA-256 …
Official run …
Current output output/script
Current run …
Observations and decision: ____________________
```

For B use `bash tutorial.sh receipt native` and check `Entry native` and `Current output output/native`. A rerun uses the new suffixed path. For personal data run `incfinder predict` directly and keep the selected output and run record. Use `incfinder results inspect` on that directory for review. Skip the tutorial receipt.

## Further reading

Read `sequence_results.csv` or `Sequence_results` for both modes. Check `length_mode`. The four files in `scoring/` correspond to `Stage1`, `Stage2_probability`, `Inc_prediction` and `Inc_result`. In weighted mode `inc_results.csv` counts processed fragments. In `details/07_provenance/run_summary.json`, `weighted.counts` separates `predicted_records`, `incomplete` and `skipped_below_minimum`. These counts include `duplicates`.

[Extended exercises and replay](practice.en.md) · [Operating guide](operating.en.md)
