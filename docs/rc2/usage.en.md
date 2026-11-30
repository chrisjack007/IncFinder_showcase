# Commands and results

<a id="input-paths"></a>
## Choose a file or a directory

| Input | Public rc2 launcher / predict | Research candidate |
| --- | --- | --- |
| One file, one or more records | Pass the file path. Relative paths start in the working directory. | [Named file and explicit cutoffs](research.en.md#tune-both) |
| Default input location | Specify a file for each run. The interactive launcher can prompt for it. | With no input argument, read files in ./input/. Set input_dir in study.toml to choose another folder. |
| One directory containing FASTA and FASTQ | Invoke the launcher once for each file. | Pass the directory. It processes each recognized top-level file separately, in name order. |
| FASTA and FASTQ records concatenated into one file | Unsupported. Keep the two formats in separate files. | The same parser rejects the mixed file. |

Each record must have a unique first header token within its file. FASTQ quality is validated and excluded from inference. A single file may contain wrapped records. Gzip decoding follows the .gz suffix. Research directory discovery accepts .fa, .fas, .fasta, .fna, .fq and .fastq, optionally followed by .gz, case-insensitively. An explicitly named plain file is parsed from its content.

```bash
bash incfinder-start.sh run "$PWD/input/reads.fasta"  # Type one file at an explicit path.
```

```bash
(set -e; for f in mixed/*; do bash incfinder-start.sh run "$f"; done)  # Type each file in a folder containing only inputs. Stop the batch on its first error.
```

This Bash loop expects a nonempty input-only folder with no subdirectories. It preserves spaces in filenames. Encoder batch size controls the number of records in an encoding batch. Directory batching groups files.

<a id="output-paths"></a>
## Choose where reports are written

| Entry point | Default or required output | Custom layout |
| --- | --- | --- |
| Launcher | `~/IncFinder/results/v0.5.0rc2/<platform>/run-…/` | Set a results root. Each invocation gets its own run-… subdirectory. |
| `predict -o` | Public native rc2 requires -o. | Use an exact new directory such as results/study-A/sample-01. |
| Native B after setup | A new run-… under the setup root. The suggested root is `~/IncFinder/results/<version>/native/`. | Use -o and explicit preview consent for a named run. |
| `research` | `./results/run-…/file-0001/` | Set results_dir in TOML for the parent, or -o for an exact new study. batch_summary.json maps file numbers to source files. |

```bash
bash incfinder-start.sh config results "$PWD/results/study-A"  # Store the launcher results root for subsequent runs.
```

```bash
incfinder predict input/reads.fasta -o results/study-A/sample-01 --allow-encoder-drift  # Write native CSV, Excel, probabilities and the summary directly to sample-01.
```

<a id="launcher-cutoffs"></a>
## Set launcher thresholds once or from a table

```bash
bash incfinder-start.sh run input/reads.fasta --threshold 0.5  # Set all stage-two cutoffs to 0.5 for this invocation.
```

```bash
bash incfinder-start.sh config export cutoffs.tsv  # Export the current 21 cutoffs to a new TSV file.
```

Edit the threshold column and keep all label names and their order. The four columns are model_key, label_order, label_name and threshold.

```bash
bash incfinder-start.sh config import cutoffs.tsv  # Save this table for subsequent files, including the file loop above.
```

```bash
bash incfinder-start.sh config show  # Inspect the settings location, mode and selected results root.
```

In custom-table mode the launcher first writes the ct prediction under RESULT_DIR. CUSTOM_DIR points to a separate review-… directory containing custom_results.csv and custom_results.xlsx. The rc2 gate is fixed at 0.5. For a change to this gate use the research candidate. [Compare both thresholds](research.en.md#tune-both)

In the recorded mixed-format batch, raising only IncFIB from 0.43 to 0.50 changes the 889 bp record to IncFIA;IncFII in both custom reports. [See the before/after settings and reports](tutorial.en.md#launcher-template-gallery) · [Measured launcher runs](data/launcher-template-runs.tsv)

```bash
bash incfinder-start.sh config threshold ct  # Restore the frozen per-class cutoffs for subsequent launcher runs.
```

<a id="tasks"></a>
## Check the models or inspect a result row

```bash
incfinder models verify  # Verify the frozen model hashes at the configured location.
```

```bash
incfinder lineage run-01 --row 0  # Inspect the recorded provenance of the first result in run-01.
```

<a id="cutoffs"></a>
## Change a native cutoff for one run

```bash
incfinder predict reads.fasta -o run-u05 --allow-encoder-drift --threshold-mode u05  # Use uniform 0.5 cutoffs and write to a new directory.
```

| Record | Stage1 gate | ct | u05 |
| --- | --- | --- | --- |
| test_frag_000000001 | Pass | IncFIA;IncFIB;IncFII | Inc Unclassified |
| test_frag_000000002 | Reject | Inc Unclassified | Inc Unclassified |

NTv3 encodes each DNA record. The first random forest gates records at 0.5. For records that pass, a second forest estimates probabilities for 21 plasmid incompatibility groups. More than one group can reach its cutoff.

ct uses the frozen cutoff for each class. u05 sets all 21 stage-two cutoffs to 0.5. The first sample still passes stage one under u05, but none of its stage-two probabilities reaches 0.5. Rows rejected at the gate have no stage-two probability (NaN in the NPZ).

<a id="files"></a>
## Four result files from the native A sample run

Both guides use the same English native A run. Version `0.5.0rc2+cli.1`, cutoff mode `ct`, run ID `d7ec94b4-e003-4e6f-b261-5db06e98ec12`. Select a filename to download it. The full run directory also contains logs, metadata and intermediate files.

| Download file | What to check |
| --- | --- |
| [`inc_results.csv`](examples/reports/inc_results.csv) | Two records, nine columns. `Header` identifies each input, `gate_pass` records entry to stage two, and `Result` gives the final Inc call. |
| [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) | Read `Stage1` for the gate, `Stage2_probability` for per-class probabilities, and `Inc_prediction` for per-class calls. `Inc_result` matches the CSV row for row. |
| [`probabilities.npz`](examples/reports/probabilities.npz) | Arrays follow input order. `stage1` and `gate` give the first-stage score and decision. `stage2` and `labels` each have 2 × 21 entries. The second record failed the gate, so all 21 of its probabilities are `NaN` (shown as `NA` in Excel). |
| [`run_summary.json`](examples/reports/run_summary.json) | Check `run_id`, `version`, `input.sha256`, the model manifest (`assets.manifest_sha256`) and `scientific_equivalence`. Under `prediction`, `stage1_threshold` is 0.5 and `threshold_mode` is `ct`. The 21 `stage2_thresholds` follow `label_order`. |

<a id="equivalence"></a>
## Compare the two command routes

The sample input, model and CPU settings matched in 17 same-mode comparisons. The maximum finite probability differences for stages one and two were 0 and 0. Gate changes, missing-position changes and final-label changes were zero. These checks refer to the archived WSL2 runs. A fresh process without the model environment variable also obtained the model path from setup. Raw-sequence encoding retains its research-preview status.

[Run IDs and report hashes](data/native-cli-runs.tsv) · [Numerical comparison](data/native-cli-comparisons.tsv)

[All 21 probabilities for every sample row](data/native-cli-probabilities.tsv) · [Compatibility checks and wheel identity](data/cli-validation.json)

[Hardware and benchmarks](benchmark.en.md) · [Model card, signatures and label provenance](downloads.en.md#assets)


The current native Linux check includes three A/B runs per language. Both B calls generated a new directory. Gate decisions, probabilities at both stages, final calls, model identity and effective thresholds matched the frozen A reports. [Native Linux receipts](data/linux-candidate-runs.json)

<a id="resource-options"></a>
## Preview, precomputed features and recovery

```bash
incfinder predict reads.fasta -o run-01 --dry-run  # Survey available resources before writing a run.
```

```bash
incfinder predict reads.fasta -o run-features --features-dir features  # Use identity-matched features.npy and features.json to skip encoding.
```

```bash
incfinder predict reads.fasta -o run-resumed --allow-encoder-drift --resume-run-id "$RUN_ID"  # Use the recorded ID from an interrupted local run to reuse verified encoder batches.
```

Use the same input, model, encoder settings and run-state directory. The newly completed run has its own summary.
