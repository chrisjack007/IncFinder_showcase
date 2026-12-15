# Running, devices and results

[Reconnect](#switch) · [Open results](#history) · [Batches](#batches) · [Measured settings](#timings) · [Troubleshooting](#receipts)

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
- `--batch-size`, `--threads` and `--jobs` set the batch limit, encoder threads and scoring jobs. The batch limit defaults to 1. See [measurements](#timings).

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

<a id="switch"></a>
## Reconnect or change versions

[First install and practice](quickstart.en.md) · [Saved results](#history) · [Batches](#batches) · [Resources](#resources) · [Record and file dictionary](../../PACKAGE-TABLES.en.md#run-files)

1. On first use, verify the download, install, check and run the example in a new workspace. For an unsigned candidate use the independent handoff.
2. On reconnect return to the original workspace. Activate the existing environment and check it. Run each line separately and stop on a mismatch.

**Confirm the workspace**

<!-- step:reconnect-directory needs:setup expect:workspace path -->

```bash
pwd -P
```

```text
…/IncFinder
```

Activate only in the intended workspace. If the path differs, stop and locate the original directory.

<!-- step:reconnect-activate needs:reconnect-directory expect:engine version -->

```bash
source tutorial.sh
```

```text
incfinder 0.5.0rc2.post21
```

After the version appears, check that this command comes from env/bin in this workspace.

<!-- step:reconnect-program needs:reconnect-activate expect:resolved program -->

```bash
command -v incfinder
```

```text
…/IncFinder/env/bin/incfinder
```

If this points elsewhere, reconnect and start this section again. To distinguish builds with the same version, use these additional checks separately.

<!-- step:reconnect-details needs:reconnect-program expect:version and path -->

```bash
incfinder version --details
```

```text
version: 0.5.0rc2.post21
command: …/env/bin/incfinder
```

Match the version and executable to one installation. The full record includes the build and file digests.

<!-- step:reconnect-setup-id needs:reconnect-program expect:installed build -->

```bash
bash tutorial.sh identity
```

```text
Archive SHA-256 …
Installed 0.5.0rc2.post21 …
```

Check that the archive and installed engine belong to the intended workspace. On an error, stop, keep the files and consult the table below.

3. After practice open the selected output when needed. Separate the official example, inputs/02_lengths.fasta and personal files. Any reference/ folder is only a reading aid.
4. Use the native command for personal files. Supply your own input path and fresh destination. Check input.name, input.sha256 and the destination. Contents can change under the same name.
5. For existing results check the selected path and full ID. Reuse keeps the ID, rerun selects a new path, and cancellation preserves the original.
6. Use results inspect for history. Keep each older workspace. To return, open a fresh shell there and use that version’s instructions and program.
7. To restore a workbook, check the original manifest and use report with a fresh destination. No prediction is needed.
8. For provenance, version shows the short number. Use version --json for one object or --details for people. The two detail flags are mutually exclusive.

| Symptom | Evidence | Safe return |
|---|---|---|
| Right directory, old environment | prefix, python, module and command | Open a new shell here and activate again |
| Old script in active environment | Resolved path differs | Use the local installed launcher and recheck |
| Same version | Compare full source_sha, archive_sha256, installed_conda_sha256 and output_contract_sha256 | Keep both and select by handoff |
| Reconnected in history | Host, pwd -P and original location | Return to the intended host and workspace |
| Older instructions | Match active tag, guide and signature status | Confirm the current target first |

The local signature field reports unsigned for a candidate or unverified where this command did not verify a signature. Missing or conflicting distribution evidence gives unknown or JSON null. A tag, checksum or self-check alone cannot verify a signature or the current target. Acceptance requires an independent handoff.

<a id="history"></a>
## Saved runs and terminal output

In the workspace inspect an existing official example. Substitute the actual directory for your own run.

```text
incfinder results inspect \
  output/official \
  --identity
```

Read run_id and internal_files before opening the main table from that directory. The JSON object includes current_software for this invocation, result_origin for the saved run, and verification for files, external scope, build, format and history. Null means insufficient evidence. Supply a separately saved --manifest-sha256 for a trusted comparison. Inspection cannot authorize reuse. The same --identity flag works with results verify, results recompute, weighted-recompute, lineage and report. Rebuilding retains the original producer.

Normal predict stdout shows a terminal summary. A redirect or pipe defaults to one JSON object. Choose --summary or --json to override it. Progress and prompts use stderr. Prompting requires terminal stdin and stderr. For unattended work set --if-exists reuse or rerun or use a fresh path. Incomplete output, a different manifest, parameters, input or build stops reuse. Files are checked again after the choice. Read initial check, Reuse verification excluding the menu wait, and original_seconds separately.

| Summary fields | Scope |
|---|---|
| software, version, run_id | Producer and ID |
| status, execution_status | Execution. Read row status separately |
| started_utc, completed_utc | Original interval |
| input, length_mode | Digest, original count and mode |
| assets, package | Checked material |
| resource_plan | Estimates and snapshots |
| encoder_hardware | Device and recorded peak |
| timings | Seconds for recorded phases |
| outputs | Names and digests |
| model_lineage | Model and build |
| delivery | Requested, produced and report status |
| output_directory | Selected location |
| reused | True on reuse. The saved summary may omit it |

<a id="batches"></a>
## From a batch to a child run

One file maps to one run. Directory input creates children by file. The legacy list processes entries in order. weighted_batch.py is an independent audit helper. These partial layouts include conditional failure paths.

```text
predict/
  runs.tsv  batch_summary.json  [batch_interrupted.json]
  000001/sequence_results.csv  000001/scoring/  000001/details/
  000002.skipped.json
batch_predict/
  runs.tsv  failed.tsv
  000001/result/sequence_results.csv  000001/result/details/
  000001/state/  000001/predict.log
```

| runs.tsv | Native directory | List helper |
|---|---|---|
| index | From 1, six-digit folder | From 1 in list order |
| input | Name under input | Path resolved against list |
| status | PASS / SKIPPED / FAIL | PASS / FAILED |
| run_id | Child ID if issued | From summary or failure record if present |
| output | Relative to batch, blank for skips | — |
| detail | Skip reason, failure type or blank | — |
| batch_id | Batch identity | — |
| input_sha256 / sha256 | Former is the input hash | Latter hashes readable input |
| receipt | Relative summary or skip receipt | — |
| receipt_sha256 | Receipt hash | — |
| exit_code | — | Child exit or helper error |
| result | — | Successful result directory |
| log | — | Path to predict.log if created |

In the native test the first two files are PASS and SKIPPED. The first has four records and three scoring inputs. The second only has a skip receipt. Match index, batch_id and input digest, then follow output or result to the main file, details/06_logs, 07_provenance and the independent record. A repeated list path goes to failed.tsv with index, input, exit_code and reason. Distinct paths with the same name or content still have separate indices. Representative rows never merge files. Separate batches by root, batch and child ID. The list helper has no native batch ID.

Both batches can return 1 for item failures. After interruption consult flushed rows and batch_interrupted.json for native input or the written list rows, state and logs. Missing items have no success claim. At startup failure read stderr first, since no index may exist. Preserve the original on cancellation.

<a id="receipts"></a>
## Optional receipts and troubleshooting

Only in the practice workspace, use bash tutorial.sh receipt script or bash tutorial.sh receipt native as needed. They read run-records/tutorial-script.json and tutorial-native.json respectively, checking the linked result and external publication. Equal input can have different IDs. Option 2 selects a new path. Option 1 against the initial path returns to the first ID. The other route keeps its own selection.

| Display | Evidence and comparison |
|---|---|
| Current software | Current program, interpreter and installation match within a workspace |
| Result origin | Producer and time for that run |
| Verification | Scope of checks. Stop acceptance if identity cannot be established |
| Unsigned candidate | Candidate source commit should match. Verify signed releases separately |
| Archive SHA-256 | Same outer package |
| Installed | Same version and Conda hash |
| Entry | Different routes, script and native |
| Input SHA-256 | Same practice input |
| Official run | Same example.json in one workspace |
| Current output | Distinct selected paths |
| Run / Current run | Same within a receipt, distinct across routes |
| Manifest SHA-256 | Compare each with its own publication |
| Observations and decision | Reserved for the reviewer |

Receipts only print. They do not recompute, upload or submit. Conflict and recovery are optional. On disagreement keep both displays and the originals and check the version, selection, input digest and independent publication.

<a id="scripts"></a>

## Entry points and scripts

Use the [CLI reference](cli.md) for options by full command path. R is the extracted root, G is docs/guides/v0.5.0rc2-linux.20, E is examples, H is share/incfinder-launcher/tools and S is the source launcher. Only S is source-only. The inner package supplies incfinder and imports modules. Use these location codes for the references and read help from the appropriate folder. Square brackets indicate optional arguments. Other arguments are required. List entries resolve from the list parent, other paths from the caller.

| Script | Path | Task | Audience | Via | Arguments | Defaults | Effect | Input | Output | Display | Failure | Help | Reference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| prepare-release.sh | G | Verify download | First | bash | --output DIR [--verify-env PREFIX] | fetch | Fetch or check | Public | release/ | Checks | Mismatch | bash prepare-release.sh -h | G/prepare-release.sh |
| install.sh | R | Install | Existing env | bash | [--check] [--model-dir DIR] | install | Changes env unless checking | Conda | prefix | Install log | Conflict | bash install.sh -h | R/install.sh |
| tutorial.sh | R | Workspace | Practice | bash | ACTION [script / native] [options] | by action | by action | workspace | Action table | Summary | Environment or path | bash tutorial.sh -h | R/tutorial.sh |
| tutorial.py | R | Internal | Automatic | python -I | As above plus record-setup LOCK REUSE and verify-setup [LOCK REUSE]. Setup is shell only | none | Check or record | installed | .tutorial-install.json etc. | Summary | Mismatch | python -I tutorial.py -h | R/tutorial.py |
| batch_predict.py | G | List | Legacy | python | MANIFEST --output DIR --model-dir DIR | CPU 4/1/1 | One by one | UTF-8 | runs.tsv, failed.tsv | Failure count | FAILED | python batch_predict.py -h | G/batch_predict.py |
| weighted_batch.py | H | Audit | Review | python | --inputs DIR --output DIR --model-dir DIR --package-dir DIR [--device cuda/cpu] [--pattern GLOB] | cuda, supported suffixes | Check each | Directory | runs.tsv | Index | Missing package | python weighted_batch.py -h | H/weighted_batch.py |
| prepare_inc_fragments.py | H | Preparation | Review | python | INPUT --output DIR [--limits LOWER UPPER] | contract | Prepare only | file | records.tsv, fragments.tsv, prepare.json, fragments.fasta | Preparation | Bounds | python prepare_inc_fragments.py -h | H/prepare_inc_fragments.py |
| aggregate_inc_scores.py | H | Recompute | Review | python | --prepared DIR --fragment-run DIR --output DIR [--compare DIR] [--manifest-sha256 HEX] [--run-id ID] [--contract FILE] [--input-sha256 HEX] [--source-input FILE] [--feature-metadata FILE] | from source | Check optionally | Prepared and saved | sequence_results.csv etc. | Comparison | Digest | python aggregate_inc_scores.py -h | H/aggregate_inc_scores.py |
| verify_gpu_example.py | H | Example check | Internal | python | --result DIR --summary FILE --release-json FILE | none | Read | CUDA example | Terminal | Check | Mismatch | python verify_gpu_example.py -h | H/verify_gpu_example.py |
| run_example.sh | E | CPU sample | Example | bash | [INPUT [NEW_OUTPUT [MODEL_DIR]]] | sample.fasta, results/ | New run | file | CSV, XLSX | Summary or JSON | Paths | bash run_example.sh -h | E/run_example.sh |
| predict_example.py | E | API sample | Example | python | INPUT OUTPUT [--model-dir DIR] | Environment | New run | file | CSV, XLSX | Summary or JSON | Input | python predict_example.py -h | E/predict_example.py |
| verify_example.py | S | Example check | Source review | python | DIRECTORY REFERENCE SHA256 PLATFORM [--run-id ID] [--practice-fastq] | standard example | Read | reference | Exit code | 0 | 1 | python verify_example.py -h | S/verify_example.py |

The three help flags -h, --h and --help print help and exit 0. Argument errors generally go to stderr with code 2. Script exceptions can exit 1. Inspect exit code, logs and index together. Success does not imply all records completed. Use verify-env for an existing release and a new folder for downloads. Only tutorial predict accepts --if-exists. Supply one route to view, trace, conflict, recover and receipt. Source activates the current shell and is not a subcommand.

<a id="resources"></a>
## Read resource records

A denotes observed values, B implementation behavior, C general considerations and D unavailable comparisons. The stage map and options below are B. Software threads differ from physical cores and available logical CPUs under scheduler limits. Jobs are scoring tasks. Batch size counts records. With GPU encoding the CPU still handles I/O, scheduling, scoring and reporting. Separate host and device memory.

| Stage | Device | CPU | GPU | RAM | VRAM | I/O | Option | Evidence |
|---|---|---|---|---|---|---|---|---|
| Verify | CPU | Hash | — | Buffer | — | Read package and assets | --model-dir | assets, package |
| Prepare | CPU | Parse | — | Index | — | Input and temporary data | --length-mode | 01_input |
| Encode | CPU / GPU | Schedule | Optional | Batch | CUDA tensors | Features | --device, --threads, --batch-size | 02_features |
| Score | CPU | RF | — | Model and arrays | — | Scores | --jobs | 03_prediction, rf.log |
| Aggregate | CPU | Combine | — | Rows | — | Details | --length-mode | 04_aggregation |
| Report | CPU | Write and read | — | Workbook | — | XLSX | --output-formats | 05_report |
| Deliver | CPU | Digest | — | Buffer | — | Files and manifest | --output | 06_logs, 07_provenance |

B. Check requests against parameters, sources and values in run.json. The resource_plan fields threads, jobs, device and memory.encoding_batch_size describe resolved settings or plans. Skipped stages may have no value. Check model_device, input_device, output_device and gpu in encoder_hardware. A plan does not measure utilization. The practice wrapper does not forward arbitrary prediction options. The list helper fixes cpu, threads=4, jobs=1 and batch_size=1.

### Option checks

| Flag | Meaning | Default | Type | Allowed | Position | Interface | Stage | Resource | Effect | Inactive | Error clue | Evidence | Reset |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| --threads | Encoder threads | 4 | int | ≥1 | predict --threads | native | Encode | CPU | Requested threads | External features | positive integer | threads | omit option |
| --jobs | RF workers | 1 | int | ≥1 | predict --jobs | native | RF | CPU | Worker count | No scoring | positive integer | jobs | omit option |
| --batch-size | Batch size | 1 | int | ≥1 | predict --batch-size | native | Encode | RAM / VRAM | Planned batch length | Final batch or skipped | positive integer | memory.encoding_batch_size | omit option |
| --device | Device | cuda | enum | cpu / cuda | predict --device | native | Encode | CPU / GPU | Placement | External features | invalid choice / CUDA | encoder_hardware | omit option |
| --output-formats | Formats | csv,npz,xlsx | list | csv,npz[,xlsx] | predict --output-formats | native | Report | CPU / disk | Workbook request | No run | format | delivery | omit option |
| --dry-run | Survey | off | flag | on / off | predict --dry-run | native | Plan | CPU | No new run | Not requested | input | stdout | omit option |
| --features-dir | External features | — | path | direct | predict --features-dir | native | Encode | disk | Read existing | Absent | cannot be combined | external_features | omit option |
| --if-exists | Existing output | ask / stop | enum | reuse / rerun | predict --if-exists | native | Select | disk | Verified choice | New path | already exists | reused / run_id | omit option |
| --resume-run-id | Resume | — | ID | Recorded ID | predict --resume-run-id | native | Encode | disk | Check saved batches | No record | checkpoint | run.json | omit option |

A applies only to observations. resource_plan.memory.available_bytes is a snapshot. The volumes fields available_bytes, required_bytes and estimated_bytes give free space, requirement and estimate. peak_allocated_bytes measures peak allocated device memory, separate from total or reserved memory and utilization. Read asset_verification_seconds, encoding_seconds, rf_seconds, aggregation_seconds and report_seconds in timings when present. Never fill missing times with zero. UTC timestamps describe the internal interval. Wall times below include process startup and shutdown. Stage sums cover a different interval.

C. Load, caching, hardware, I/O, scheduling and concurrency can affect time. Do not assign a cause without evidence. For memory pressure check OS records and memory. For device memory check embedding.log and hardware. For quotas use scheduler records. For disk limits check volumes and the actual file system. For missing devices check diagnostics. Keep errors, phases, times and IDs. Successful runs do not establish capacity.

<a id="timings"></a>

## Choosing run options

Start with the stage you want to change. Read details/07_provenance/run_summary.json beside the main table and open details/02_features/features.json for encoder settings. Use the run ID to find parameters in run-records/ under run.json and distinguish defaults from explicit values.

Each comparison changes one setting. Medians cover three new calculations per condition. Shared baseline B used the official example, direct mode, CPU, four threads, one job, batch size one and all three formats. W used the fixed practice input, weighted mode and CUDA with the other settings unchanged. CPU percentage divides process-tree CPU time by wall time, with 100% representing one logical CPU. RSS is peak resident memory for an individual process.

| Test | Base | Changed | Runs | Wall median (s) | Resource median | Results | Reference |
|---|---|---|---|---|---|---|---|
| T71 · threads | B 4 | T 2 | 3 + 3 | 145.46 → 146.28 | CPU % 105.9 → 102.5 | Calls match, features differ | [B / T](research.md#meas-t) |
| T72 · jobs | B 1 | J 2 | 3 + 3 | 145.46 → 145.07 | CPU % 105.9 → 105.2 | Calls match | [B / J](research.md#meas-j) |
| T73 · batch-size | W 1 | S 2 | 3 + 3 | 144.1 → 144.94 | VRAM MiB 3016.6 → 3015.8 | Calls match, features differ | [W / S](research.md#meas-s) |
| T74-A · device | B cpu | G cuda | 3 + 3 | 145.46 → 142.12 | RSS GiB 42.75 → 42.75 | Calls match, features differ | [B / G](research.md#meas-g) |
| T74-B · output-formats | B csv,npz,xlsx | F csv,npz | 3 + 3 | 145.46 → 140.95 | Bytes 69771 → 54052 | Calls match | [B / F](research.md#meas-f) |

Every timed run included integrity checks on one shared host with verified caches. Three rounds and variable background load cannot establish an optimum. Compare features, output numbers and final decisions separately. These software checks use no new tolerance.

<a id="t71"></a>

### T71　`--threads`

A positive integer, default 4. It sets CPU threads during encoding. Check `threads` in `features.json` and the run record. External features skip encoding. Actual CPU use depends on scheduling. I/O also affects wall time.

Wall time changed by +0.82 s (+0.6%). Encoding median in seconds was 13.341 → 16.475. Wall time rose in all three rounds, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features differed by up to 0.00006103515625 in absolute value. [Reference B/T](research.md#meas-t)

<a id="t72"></a>

### T72　`--jobs`

A positive integer, default 1. It sets parallel work for both forest scoring passes. Check `resource_plan.jobs` and the scoring process arguments. Small workloads, model loading and CPU limits can outweigh parallelism.

Wall time changed by -0.39 s (-0.3%). Scoring median in seconds was 36.986 → 41.932. Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features matched. [Reference B/J](research.md#meas-j)

<a id="t73"></a>

### T73　`--batch-size`

A positive integer, default 1. It caps records in one encoder batch. Check batch_size in features.json and the actual batches. Padded length groups, the final batch and available memory matter. Checkpoints for the three practice records confirmed 3 → 2 batches.

Wall time changed by +0.84 s (+0.6%). Encoding median in seconds was 13.171 → 12.563. Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features differed by up to 0.0000762939453125 in absolute value. [Reference W/S](research.md#meas-s)

<a id="t74-a"></a>

### T74-A　`--device`

Choose cuda (default) or cpu. Check embedding_device and, for CUDA, encoder_hardware.model_device. Scoring and reports stay on CPU. Contention for a shared GPU may affect this small test.

Wall time changed by -3.34 s (-2.3%). Encoding median in seconds was 13.341 → 11.538. Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features differed by up to 0.00006103515625 in absolute value. [Reference B/G](research.md#meas-g)

<a id="t74-b"></a>

### T74-B　`--output-formats`

Choose csv,npz,xlsx (default) or csv,npz. Check delivery.produced_formats and the files. Without a workbook the report timing is absent. Leave it missing. Disk load and workbook size also matter.

Wall time changed by -4.51 s (-3.1%). Report median in seconds was 0.734 → —. Wall-time changes varied in direction, with overlapping ranges. Decisions and missing values matched in all pairs. All five CSVs matched byte for byte. NPZ array values matched. Encoder features matched. [Reference B/F](research.md#meas-f)


### Blank worksheet for a separate measurement

Use this D worksheet for another environment. Record the environment and input first. Collect at least three fresh runs per setting. Log reuse, recovery and preflight separately. Leave unavailable observations marked as missing and avoid attributing differences to a setting without comparable measurements.

| Metric | Before | After | Difference | Evidence |
| --- | --- | --- | --- | --- |
| Software | not collected | not collected | not comparable | D · version --details |
| Hardware | not collected | not collected | not comparable | D · encoder_hardware |
| Threads | not collected | not collected | not comparable | D · threads |
| Jobs | not collected | not collected | not comparable | D · jobs |
| Batch size | not collected | not collected | not comparable | D · memory.encoding_batch_size |
| Device | not collected | not collected | not comparable | D · model_device |
| Wall time | not collected | not collected | not comparable | D · started_utc, completed_utc |
| Phase time | not collected | not collected | not comparable | D · timings (s) |
| CPU usage | not collected | not collected | not comparable | D · OS |
| Peak RAM | not collected | not collected | not comparable | D · OS |
| GPU usage | not collected | not collected | not comparable | D · device monitor |
| Peak VRAM | not collected | not collected | not comparable | D · peak_allocated_bytes |
| Temporary disk usage | not collected | not collected | not comparable | D · OS |
| Output bytes | not collected | not collected | not comparable | D · file sizes |
| Status | not collected | not collected | not comparable | D · execution_status, delivery |
