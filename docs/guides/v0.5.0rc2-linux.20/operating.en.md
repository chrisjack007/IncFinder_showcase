# Running, devices and results

[Helper and native CLI](quickstart.en.md#predict) · [Download and verify](install.en.md)

[Install](README.md) · [CLI reference](cli.md) · [Research and reproduction](research.md) · [Versions and archive](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.md)

This guide covers an installed `v0.5.0rc2-linux.20` (engine `0.5.0rc2.post21`). Check the entry point first.

<!-- step:operating-install needs:setup expect:engine version -->

```bash
incfinder version
incfinder doctor --model-dir "$INCFINDER_MODEL_DIR"
```

`doctor` reports the model, encoder and dependency state; when models are missing, sign in with an authorized Hugging Face account and download them as prompted.

## Device selection

- CUDA is the default. Without a usable GPU the command exits non-zero instead of silently switching to CPU.
- This installer locks the CUDA 12.9 runtime; a host without an NVIDIA driver cannot install it and needs a CPU build.
- An explicit `--device cpu` reruns the same input on CPU on a driver-equipped host.
- `--batch-size`, `--threads` and `--jobs` control memory and parallelism; on CPU prefer `--batch-size 1`.

<a id="input-modes"></a>

## Single files and directories

`incfinder predict` accepts one file or one directory. Both default to `cuda`, `direct` and `ct` with CSV, NPZ and XLSX output. Select CPU explicitly with `--device cpu`. Weighted mode requires `--length-mode weighted`.

`--output` selects this result directory. Omitting it creates a fresh directory under `$INCFINDER_HOME/output/` (default home `~/IncFinder`). A terminal shows a summary. Piping or redirecting stdout yields a JSON object. Choose `--summary` or `--json` to override the default. Progress, errors and prompts use stderr.

| Input | Where to look | Exit code |
|---|---|---|
| Single file | Read `sequence_results.csv` for both modes. A whole-file skip has a reason and no output folder. | Success or whole-file skip returns 0. Handled failures return 2. |
| Directory | Open `runs.tsv` and follow `output` for each `PASS` row to its numbered subdirectory. Read `detail` for `SKIPPED` and `FAIL`. After traversal, `batch_summary.json` counts files. | 1 if any file has `FAIL`, 0 otherwise. Batch errors such as an empty match set return 2. |

Only top-level files are selected, in filename byte order. Supported suffixes are `.fa`, `.fna`, `.fasta`, `.fq` and `.fastq`, case-insensitive, with optional `.gz`. Processing continues after individual file errors. A caught keyboard interrupt returns 130 and may leave a partial index. Exit code 0 can also mean every file was skipped.

<a id="legacy-manifest"></a>

### Legacy manifest script

The bundled [batch_predict.py](batch_predict.py) takes a UTF-8 list, `--output` and `--model-dir`. Use one file path per line. Blank lines are ignored and relative paths resolve from the list's directory. The script follows list order and marks repeated paths as failures.

The script fixes `--device cpu`, `--threads 4`, `--jobs 1`, `--batch-size 1` and `--threshold-mode ct` and inherits the `direct` default. It offers no device or length-mode switch. Read successful results at paths such as `000001/result/sequence_results.csv`. Its `runs.tsv` records `PASS` or `FAILED`, exit codes and paths. Check `failed.tsv` for reasons and `predict.log` for launched tasks. The script returns 0 if all entries pass, 1 for any failed entry and 2 for startup errors such as invalid arguments, an empty list or an unavailable output directory.

## Length routing

| Length (bp) | Length options | Length check |
|---:|---|---|
| 150 | default (10000) | reject |
| 150 | `--allow-out-of-domain` | pass |
| 200 | default (10000) | pass |
| 10000 | default (10000) | pass |
| 100000 | `--allow-out-of-domain` | reject |
| 100000 | `--max-length 100000` | reject |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | pass |

Weighted mode routes by original length: shorter than 200 bp is skipped with a recorded reason; 200–10,000 bp (inclusive) is predicted whole; longer records are split contiguously from the start. For a tail of 1–199 bp, split the preceding full fragment in half, then append the entire tail to the second half. Earlier fragments keep their coordinates. For example, `10,001 → 5,000 + 5,001`. A tail of exactly 200 bp forms a separate fragment. Exact same-strand, normalized **whole original sequences** are predicted once and backfilled to every record; identical fragments at different coordinates keep their own weights. Any required fragment that cannot be scored makes the original record and its duplicate records `incomplete/NA`; a scored fragment that fails the gate is not an unscorable fragment.

The arithmetic is:

- `weight_i = fragment_length_i / original_length`.
- `stage1_weighted = Σ weight_i * stage1_i` over all planned fragments.
- If `stage1_weighted >= 0.5`, `support_c = Σ_{stage1_i >= 0.5} weight_i * stage2_{i,c}` and `scored_length_ratio = Σ_{stage1_i >= 0.5} weight_i`.
- The original length is already in `weight_i`; do not divide the Stage 2 sum by the original length again.
- A gate-rejected fragment contributes zero and keeps `NA`; a failed fragment makes the whole record incomplete.

## Weighted run

<!-- step:operating-run needs:operating-install expect:length_mode weighted -->

```bash
run_dir=$(mktemp -d)
incfinder predict reads.fastq \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cuda
```

Omit `--length-mode weighted` for direct mode. Both modes use the same main table.

## Outputs

Open the `sequence_results.csv` printed at completion and check `length_mode`. For batches, follow the successful `output` entries in `runs.tsv`.

| Mode | Main table with one row per original record | Matching sheet if `inc_predictions.xlsx` is present |
|---|---|---|
| `direct` | `sequence_results.csv` | `Sequence_results` |
| `weighted` | `sequence_results.csv` | `Sequence_results` |

`Stage1`, `Stage2_probability`, `Inc_prediction` and `Inc_result` use original records in direct mode and fragments in weighted mode. The row count of weighted `inc_results.csv` is `fragment_count`. Use the main table to count original records.

In `weighted.counts` in `details/07_provenance/run_summary.json`, `record_count = predicted_records + incomplete + skipped_below_minimum`. Each duplicate (`duplicates`) already counts in its own status. Use all original records for the completion rate and `predicted_records` for the fraction of completed records with calls. Report `NA` for a zero denominator.

A `predicted_label_count` of 0 means a completed decision with no calls, including a Stage 1 rejection. Incomplete or skipped records have `NA`. Unknown reference labels cannot count as negatives. If the entire input has no processable fragments, expect a skip report and no main table.

See the [file dictionary](../../PACKAGE-TABLES.en.md#outputs) for `scoring/` and `details/`.

## Choosing an entry point

Use `incfinder --help`, `incfinder predict --h` or `incfinder results inspect -h` for help without executing a job. See the [command reference](cli.md) for each option and its default.

| Entry point and options | Input, use and effect |
|---|---|
| `bash prepare-release.sh --output DIR`, optional `--verify-env PREFIX` | Fetch and verify a signed release. Optionally check an environment. Skip when using a local candidate. |
| `bash install.sh`, optional `--check` and `--model-dir DIR` | Install in an active compatible environment and optionally check it. Skip after tutorial setup. |
| `bash tutorial.sh setup` | Create `env/` and a local helper. Use `--py311` for 3.11 instead of the default 3.12. Use `--reuse` with the caches in `cache-paths.txt`. Run `source tutorial.sh` after reconnecting. |
| `identity`, `check` | Pass these actions to `bash tutorial.sh`. Show the installed package identity or verify software and models and save `output/self-check-*.json`. |
| `example`, `inputs` | Check the example in `output/official/` or prepare `inputs/02_lengths.fasta`. Matching files are reused. A mismatch stops the action. |
| `predict` with optional `--if-exists reuse` or `--if-exists rerun` | Use the fixed practice file and `output/script/`. Use `incfinder predict` for your own input. |
| `view`, `trace` followed by `script` or `native` | Cross-check the chosen table and workbook or trace row zero. Selection files are `run-records/tutorial-script.json` and `tutorial-native.json`. |
| `conflict`, `recover` followed by the route | Demonstrate overwrite protection with expected exit 2 and rebuild a workbook in a new directory. |
| `receipt` followed by the route | Optional for acceptance and support. Print package, input, example ID, current path and Run ID. Nothing is recomputed, submitted or approved. |
| `batch_predict.py MANIFEST --output DIR --model-dir DIR` | Process a list of paths in order. Check task folders, `runs.tsv` and `failed.tsv`. |
| `weighted_batch.py` | Supply `--inputs`, `--output`, `--model-dir`, `--package-dir`. Optional `--device` defaults to CUDA. `--pattern` filters filenames. Check the batch index and verification for each file. |
| `prepare_inc_fragments.py INPUT --output DIR` | Produce independent preparation tables and fragment files. Optional `--limits` accepts two length bounds. |
| `aggregate_inc_scores.py` | Read `--prepared` and `--fragment-run` and write to `--output`. Use `--compare` for an existing run, `--contract` for the contract. See help for identity, digest and relocation options. |
| `bash examples/run_example.sh [INPUT [NEW_OUTPUT [MODEL_DIR]]]` | Run the CPU example from the extracted directory. The optional arguments are an input file, a new output directory and a model directory, in that order. Defaults to the bundled sample and a new directory under `./results/`. |
| `python examples/predict_example.py INPUT OUTPUT [--model-dir DIR]` | Try the Python API with an input file, a new output directory and an optional model directory. Both examples resolve relative paths from the current directory, print a summary on a terminal and emit JSON when redirected. Open `sequence_results.csv` or `inc_predictions.xlsx` in the reported directory. |
| `tutorial.py`, `verify_gpu_example.py`, `verify_example.py` | Internal tutorial, GPU example and CPU example helpers. No separate user step. |

On error retain the input, result folder, ID and diagnostic. For personal data, review the actual output with `incfinder results inspect`. The two practice receipts refer only to the selected tutorial runs.

## Replay and independent verification

<!-- step:operating-recompute needs:operating-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

`status: PASS` with `mismatches: []` means the sealed artifacts reproduce the same aggregation. Changing inputs, fragments or weights fails the check.

For an arithmetic check independent of the package aggregator, run the two tools in the active environment. Use the original input file and the same weighted Run for comparison.

<!-- step:operating-independent needs:operating-recompute expect:independent verification PASS -->

```bash
tools="$CONDA_PREFIX/share/incfinder-launcher/tools"
python "$tools/prepare_inc_fragments.py" reads.fastq \
  --output "$run_dir/prepared-independent"
python "$tools/aggregate_inc_scores.py" \
  --prepared "$run_dir/prepared-independent" \
  --fragment-run "$run_dir/weighted" \
  --source-input reads.fastq \
  --contract "$CONDA_PREFIX/share/incfinder-launcher/config" \
  --compare "$run_dir/weighted" \
  --output "$run_dir/independent"
```

The second tool recomputes weights from coordinates, does not call the package aggregation function, writes `verification.tsv` with 21 rows per predicted record, and exits non-zero on any difference above `1e-7`.

## Resources and platform

| Length (bp) | Runs | Wall time (s) | Peak RSS (GB) | Peak TMPDIR (KiB) | bp/s | Stage 2 model pages resident before run (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 3 | 106.83–500.79 | 3.82–3.90 | 72.00–72.00 | 0.40–1.87 | 81.40–100.00 |
| 1000 | 3 | 112.48–114.49 | 3.79–3.95 | 72.00–72.00 | 8.73–8.89 | 100.00–100.00 |
| 5000 | 3 | 113.68–126.17 | 3.64–3.91 | 76.00–76.00 | 39.63–43.98 | 100.00–100.00 |
| 10000 | 3 | 124.55–132.62 | 3.99–4.08 | 80.00–80.00 | 75.40–80.29 | 100.00–100.00 |

| Platform / kernel | Route | Preflight | Installation | Offline suite | Model inference | Evidence |
|---|---|---|---|---|---|---|
| Ubuntu 22.04.5 LTS / native x86_64 glibc 2.35 | native / Conda 3.12 | PASS | PASS | NOT_RUN | PASS | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | native / Conda 3.12 / Conda 3.11 | PASS | PASS | NOT_RUN | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885706359) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | engine suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
| Ubuntu 24.04 / GitHub-hosted x86_64 glibc 2.39 | distribution suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |

## Failures and recovery

- `SKIPPED_NO_PREDICTABLE_FRAGMENTS`: the input has no predictable 200–10,000 bp fragment. Both the CLI and the Python API return the same report with every original ID, length and reason; the exit code is 0, no output directory is created and no model is loaded.
- Fragment failure: a locatable single-fragment inference failure marks the affected original record and its duplicates `incomplete/NA` and records the fragment ID and log; other records continue. A model, device or whole-input identity error fails the whole Run.
- No GPU: check `CUDA_VISIBLE_DEVICES`, or use an explicit `--device cpu`.
- Model verification fails: rerun `incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"` and confirm the model directory is complete.
- Interrupted runs: an existing output directory is never overwritten; rerun into a new output directory, or restore from a run record as described in `research.md`.
