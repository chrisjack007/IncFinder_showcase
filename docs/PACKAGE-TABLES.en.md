# Output fields and prediction options

[简体中文](PACKAGE-TABLES.zh-CN.md) · [Repository guide](../README.md)

For rc2 results on the independent holdout, read the model card's [overall performance](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/MODEL_CARD.en.md#aggregate) and [per-label results](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/MODEL_CARD.en.md#per-label). Both packaged model cards contain those two tables. [Packaged English card](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.en.md) · [Packaged Chinese card](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.zh-CN.md)

<a id="outputs"></a>

## Read this run's outputs

## Files for one run

Follow the paths at the end of the summary and keep the Run ID. For WPS or Excel open `Sequence_results` in `inc_predictions.xlsx`. The header and first two columns stay visible. Import identifiers as text when reading the UTF-8 CSV. Save notes separately so the original remains verifiable.

| Location | Stage and input | Purpose |
|---|---|---|
| `sequence_results.csv` | Original input order and decisions | One row per original record. Check mode and status before interpreting the count. |
| `inc_predictions.xlsx` | Report generated from the main and scoring tables | The main sheet is followed by four scoring sheets. A suffix indicates a continuation. There is no workbook with `--output-formats csv,npz`. |
| `scoring/` | Scoring from the feature matrix | Four CSVs joined by scoring index. They describe records in direct mode and processed fragments in weighted mode. |
| `details/01_input/` | Input preparation | `input_annotations.tsv` holds scored identifiers and hashes. In weighted mode `prepared/` contains `records.tsv`, coordinates in `fragments.tsv`, scored input in `fragments.fasta` and settings in `prepare.json`. |
| `details/02_features/` | Encoding | Internally generated `features.npy` stores the matrix. `features.json` records order and checksums. `encoder_hardware.json` records the device. External features are referenced. |
| `details/03_prediction/` | Scoring | `probabilities.npz` stores arrays. `prediction.json` records ordering, counts and status. A recovered job may have `recovery.json`. |
| `details/04_aggregation/` | Weighted aggregation | `fragment_scores.tsv` contains the detail. `aggregation.json` records method, counts and hashes. Only applies to weighted runs. |
| `details/05_report/` | Reporting | `report_environment.json` records software versions for the workbook. |
| `details/06_logs/` | Stage logs | Check `embedding.log`, `rf.log` or `report.log` for the stage that ran. |
| `details/07_provenance/` | Publication | `run_summary.json` contains the input, Run ID, status and `result_paths`. Check `artifact_manifest.json` and `artifact_manifest.sha256` against independent evidence. Keep each companion `*.metadata.json`. |
| Workspace `run-records/<run_id>/` | Journal | Keep `run.json`, `run.sqlite3`, any `encoding_request.json`, `checkpoints/` and `computation/` for recovery and independent verification. |

Filter the main table by `status` and trace the original `row_index`. Each computation has its own output and ID. Only the supplied `--output` directory is checked. Choose `1` to reuse a verified match, `2` to compute in a new sibling directory, or `q` to cancel. A rerun gets a new ID. With no output option each call selects a new path. Unattended jobs stop at a match unless given `--if-exists reuse` or `--if-exists rerun`.

For batches follow the `output` of each `PASS` row in `runs.tsv`. Batch totals count files.

| Mode | Main table | Sheet in `inc_predictions.xlsx` | One row per |
|---|---|---|---|
| `direct` | `sequence_results.csv` | `Sequence_results` | Original record |
| `weighted` | `sequence_results.csv` | `Sequence_results` | Original record, retaining duplicates, incomplete and skipped rows |

`input.record_count` counts original records. `prediction.record_count` counts the data rows in each of the four tables below. In weighted mode it equals the top-level `fragment_count` in the summary. The `fragment_count` column in the main table counts fragments planned per record. Its sum need not match the number actually processed.

The workbook is optional. `Stage1`, `Stage2_probability`, `Inc_prediction` and `Inc_result` correspond to the four CSVs below. They follow original records in direct mode and fragments submitted to the classifier in weighted mode. Even equal row counts do not make a fragment table interchangeable with a whole-record table. Large sheets can continue as `_2`, `_3` and so on.

On a completed V2, V3 or V4 row, `Inc Unclassified` means that none of the 21 supported labels was called. It cannot establish biological absence. FASTQ quality scores do not enter the model. The RF scores have no additional calibration as biological confidence probabilities.

| CSV file | Excel worksheet | Fields on completed V2, V3 and V4 rows |
|---|---|---|
| `layer1_decisions.csv` | `Stage1` | `Length_bp` is sequence length. `Stage1_Probability` is the RF score. `Stage1_threshold` is 0.5. `Stage1_pred` describes the gate decision. |
| `layer2_probabilities.csv` | `Stage2_probability` | `gate_pass` is 1 when Stage 1 reaches its threshold. Each `probability__<label>` is a Stage 2 score. Rejected rows contain the text `NA` for every label. |
| `inc_label_predictions.csv` | `Inc_prediction` | `threshold_mode` selects per-label `ct` thresholds or a uniform 0.5 (`u05`). Each of the 21 label columns is 0 or 1. `Inc_classified` is 1 when any label is called. `Inc_unclassified` is its complement. `gate_pass` and `internal_status` preserve the reason. Both stages include equality at the threshold. |
| `inc_results.csv` | `Inc_result` | `Result` displays the labels separated by semicolons or `Inc Unclassified`. `final_status` is `Inc_classified` or `Inc_unclassified`. `predicted_labels` is empty when `predicted_label_count` is zero. `gate_pass` and `internal_status` distinguish the three outcomes below. |

The four CSVs under `scoring/` have a zero-based scoring `row_index` and a `Header`. Use the saved arrays for precise numeric comparisons.

These examples use the [frozen rc2 feature fixture](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/NT_V3_650M_TSRF_SW/tests/fixtures/expected_output_rc2.json). With `Unclassified`, Stage 1 rejects the row and Stage 2 has no scores. With `Inc_no_call`, Stage 2 has finite scores and every one is below its threshold. With `Inc_called`, one or more scores reach threshold.

| Header | Mode | gate_pass | internal_status | Result |
|---|---|---:|---|---|
| `test_frag_000000002` | `ct` | 0 | `Unclassified` | `Inc Unclassified` |
| `test_frag_000000001` | `u05` | 1 | `Inc_no_call` | `Inc Unclassified` |
| `test_frag_000000001` | `ct` | 1 | `Inc_called` | `IncFIA;IncFIB;IncFII` |

| File | Values to inspect |
|---|---|
| `input_annotations.tsv` | Each tab-separated data row links the zero-based `row_index` to `sequence_sha256` and `length_bp`. `length_domain` is `in_domain` for 200–10,000 bp inclusive and `out_of_domain` otherwise. Join on `row_index` within the same run. |
| `probabilities.npz` | N is `prediction.record_count`. Scores are `stage1` (float32, N) and `stage2` (float32, N × 21). `internal_status` is a Unicode array of length N. The decision array types below depend on whether `failed_rows` is present. |
| `prediction.json` | `label_order`, `stage1_threshold`, `stage2_thresholds` and `threshold_mode` identify the columns and cutoffs. `counts`, `internal_counts` and `gate_counts` summarize final calls, internal states and gate decisions respectively. |
| `run_summary.json` | `run_id` identifies the computation. `execution_status=PASS` records execution success. See `status` in the main table for individual records. |

### Identify the output contract

Use the result's own metadata. The engine version alone cannot identify the contract.

| Output version | Meaning and required evidence |
|---|---|
| V1 | `Inc_classified` meant the Stage 1 gate passed, even when no label was called. Declare `--source-version v1` for a 0.3.0 result. An explicit V1 migration preserves the source and produces V2. |
| V2 | The [signed linux.19 contract](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.19/NT_V3_650M_TSRF_SW/config/output_contract.json) uses the final 21 calls. Keep its original contract digest, including for historical partial results. |
| V3 | Retains V2 final calls and describes partial failures. Check each companion's `result_sha256`. |
| V4 | Both modes write the common main table with `length_mode`. Use the stage folders and keep older results in their original layout. |

For an individual legacy file originally written without a companion, `load_output_metadata` requires `source_version="v1"` or `source_version="v2"` and matching `prediction.json` and `run_summary.json`. A missing declared companion or conflicting version stops verification.

### Read partial results

`failed_rows` appears in `prediction.json` and the companions only for partial failures. It lists unique, increasing, zero-based indices below N. Valid decisions remain 0 or 1. A failed row has `internal_status=failed`. Missing numeric values are `NaN` in NPZ and `NA` in CSV/XLSX. If every row fails, the run cannot publish predictions.

| Observation | How to read the row |
|---|---|
| Stage 1 rejected | The gate is 0, Stage 2 scores are missing, and all 21 calls are zero. This is a completed decision. |
| Stage 1 failed | The scores for both stages and the gate decision are missing. All label calls and both external flags are missing. |
| Stage 2 failed | The observed Stage 1 score and gate of 1 remain. Stage 2 scores, label calls and both external flags are missing. |

Recomputation uses saved evidence without running inference. If only the external source is unavailable and the internal records are complete, explicitly choosing `--restricted` records `scope=restricted` and `external_source=unverified`. A match applies only to the saved records.

<!-- sidecars:start -->

New runs from this source tree (engine `0.5.0rc2.post21`) use output schema 4. For existing files, read `output_schema_version`, `classification_policy_id` and `output_contract_sha256`. `metadata_schema_version=1` describes the companion file itself.

| Result file | Companion when exported |
|---|---|
| `scoring/layer1_decisions.csv` | `details/07_provenance/layer1_decisions.csv.metadata.json` |
| `scoring/layer2_probabilities.csv` | `details/07_provenance/layer2_probabilities.csv.metadata.json` |
| `scoring/inc_label_predictions.csv` | `details/07_provenance/inc_label_predictions.csv.metadata.json` |
| `scoring/inc_results.csv` | `details/07_provenance/inc_results.csv.metadata.json` |
| `inc_predictions.xlsx` | `details/07_provenance/inc_predictions.xlsx.metadata.json` |
| `details/03_prediction/probabilities.npz` | `details/07_provenance/probabilities.npz.metadata.json` |

`details/01_input/input_annotations.tsv` is bound by SHA-256 in `details/07_provenance/artifact_manifest.json`. Verify its digest. Join the four CSVs by zero-based `row_index` within the same run. Weighted runs index scored fragments here, including failed rows. An XLSX companion exists only when the workbook was published.

| NPZ decision array | Complete run | Partial failure |
|---|---|---|
| `gate` | `bool (N,)` | `float32 (N,)` |
| `labels` | `uint8 (N,21)` | `float32 (N,21)` |
| `external_unclassified` | `bool (N,)` | `float32 (N,)` |
| `external_classified` | `bool (N,)` | `float32 (N,)` |

<!-- sidecars:end -->

### The 42-column main table

| Columns | Meaning |
|---|---|
| 1–5 | Zero-based `row_index`, `record_id`, `length_mode`, original `header` and `length_bp`. Keep the Run ID when combining files. |
| 6–7 | `status` can be `predicted`, `predicted_duplicate`, `skipped_below_minimum` or `incomplete`. Follow `representative_id` for duplicates. |
| 8–10 | Planned `fragment_count`, `scored_length_ratio` and `stage1_weighted`. Direct mode uses `NA`. |
| 11–14 | `gate_pass` is the first decision, `result` is the display value, `final_status` and `internal_status` record the external and internal decisions. |
| 15–16 | `predicted_label_count` and `predicted_labels`. Zero indicates a completed record with no call. Skipped or incomplete counts are `NA`. |
| 17–37 | Weighted scores in `label_order`. Direct mode uses `NA` here. Its scores are in `scoring/`. |
| 38–39 | `unscoreable_reason` explains missing calls. `failed_fragment_id` identifies a failed fragment. |
| 40–42 | Weighted support fields, all `NA` in direct mode. These do not increase the call count. |

The main sheet and all continuations use this header.

```text
row_index,record_id,length_mode,header,length_bp,status,representative_id,fragment_count,scored_length_ratio,stage1_weighted,gate_pass,result,final_status,internal_status,predicted_label_count,predicted_labels,Inc18,IncC,IncFIA,IncFIB,IncFIC,IncFII,IncHI1,IncHI2,IncI,IncK,IncL,IncN,IncP,IncQ,IncR,IncU,IncX1,IncX3,IncX_other,IncY,Inc_other,unscoreable_reason,failed_fragment_id,candidate_labels,incomplete_fragment_labels,fragment_support_reason
```

Historical 39-column tables lack the three support fields below. Check the saved header and `aggregation.json`. The output schema alone does not identify the table layout.

In weighted mode the support lists below are deduplicated, ordered by the model and separated by semicolons.

| Appended column | Meaning |
|---|---|
| `candidate_labels` | Fragment calls missing from the completed full-length call. Blank means none, `NA` means undetermined. |
| `incomplete_fragment_labels` | Known support for an `incomplete` row. `NA` if no supported label is available. Blank for other states. |
| `fragment_support_reason` | `full_length_gate_rejected` for a rejected full-length gate, `below_full_length_label_threshold` for labels below their full-length thresholds, `full_length_incomplete` for incomplete records or `below_minimum_length` for skipped records. |

Use `unscoreable_reason` and `failed_fragment_id` for missing evidence. A weighted `lineage --row` query uses the zero-based original row. Expand fragments to see their feature indices. Duplicates refer to their representative.

**Check weighted counts.** In `weighted.counts` in `run_summary.json`, `record_count = predicted_records + incomplete + skipped_below_minimum`. For example, five original records can include three completed, one incomplete and one skipped. If one is a duplicate, `duplicates` is 1 and the total stays five. `fragment_scores.tsv` expands fragment detail per original record, including duplicates. Its row count cannot substitute for `fragment_count`.

Use five as the denominator for completion and three for the fraction of completed records with calls. The latter includes Stage 1 rejections and other zero-call records. Report `NA` for a zero denominator. Check reference eligibility separately for each label in independent evaluation. Unknown reference labels cannot count as negatives. If the entire input returns `SKIPPED_NO_PREDICTABLE_FRAGMENTS`, read the skip reasons. There is no result table for that input.

<a id="install"></a>

## Installation commands

[Install the native Linux launcher](../README.md#native-archive) or [install into a compatible Conda environment](../README.md#conda-install). [Original rc2 installation table](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/history/v0.5.0rc2/install.en.md).

<a id="options"></a>

## Selected prediction options

[Complete CLI reference](guides/v0.5.0rc2-linux.20/cli.md) · [Original package table](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/usage.md?plain=1#L44)

Each row is an input or option for `incfinder predict`. The left column preserves the command-line spelling. The right gives its meaning and default where applicable. `--threads` counts encoder threads, `--jobs` counts RF jobs and `--batch-size` counts records per encoder batch.

| Parameter | Meaning and default |
|---|---|
| Positional input or `-i / --i / --input` | Supply a file or directory. Gzip is supported. Choose one input form. |
| `-o / --o / --output` | Check only this directory. Omit for a new path. |
| `--if-exists` | Reuse a match with `reuse` or write elsewhere with `rerun`. Unattended jobs stop at an existing match without an explicit choice. |
| `--summary` and `--json` | Force a compact summary or a single JSON object. Choose one. |
| `--model-dir` | Model directory containing `ntv3/` and `rf/`. |
| `--device` | `incfinder predict` defaults to `cuda`. Specify `cpu` for CPU execution. |
| `--threads` | Encoder threads, default 4. |
| `--jobs` | Random forest jobs, default 1. |
| `--batch-size` | Records per encoder batch, default 1. |
| `--threshold-mode` | Defaults to `ct`. Select `u05` for the other frozen threshold mode. |
| `--features-dir` | Directory containing `features.npy` and its `features.json`. IDs, order, format, sequence digests and the model contract must match. |
| `--max-length` | Length limit in bp, default 10000. Overlong inputs are never silently truncated. |
| `--allow-out-of-domain` | Explicitly accepts extrapolation outside the training length range. Performance there remains unvalidated. |
| `--parent-run-id` | Optional ID of a completed parent run in the same run-record directory. |
| `--dry-run` | Check the input, assets and output path without predicting. |
| `--output-formats` | `csv,npz,xlsx` (default), or `csv,npz`. |
| `--resume-run-id` | Resume a sealed computation to retry the report. |

## V2 / 0.4.0 historical tables

[Public historical index](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/history/README.md#v2-0-4-0)

<a id="conditions"></a>

- [V2 output states](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#conditions)

<a id="calls"></a>

- [V2 calls on the 11-record test set](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#calls)

<a id="platforms"></a>

- [V2 platform comparisons](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#platforms)

<a id="checks"></a>

- [V2 release checks](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#checks)

<a id="files"></a>

- [Five frozen test files](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#files)

<a id="arrays"></a>

- [Arrays for the 11 test records](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.en.md#arrays)

<a id="run-files"></a>

## Locate the evidence for one run

A public install starts with release/. A prepared private copy can also include reference/, cache-paths.txt and an inventory. An existing workspace can have env/, inputs/, output/ and run-records/. Compare trees at the same depth.

```text
IncFinder/
  release/     → setup → env/  tutorial.sh  .tutorial-ready  .tutorial-install.json
  cache-paths.txt (optional) → .tutorial-cache
  inputs/02_lengths.fasta
  output/
    self-check-*.json    example.json
    official/    script/    native/    script-rerun-<id>/
      sequence_results.csv    inc_predictions.xlsx (optional)
      scoring/    details/
  run-records/
    tutorial-script.json    tutorial-native.json
    <run_id>/run.json    <run_id>/run.sqlite3
```

Setup creates empty output and record directories. A verified repeat keeps the environment. Each check adds a receipt. Example stores the official ID. Inputs prepares the practice file. Predict selects or creates a run. The two tutorial selection files change independently. Use output_directory or the printed path. Without a destination a new run-<id> is created under the workspace output. INCFINDER_HOME defaults to ~/IncFinder. Inputs and INCFINDER_MODEL_DIR may be external. The tutorial sets INCFINDER_RUN_DIR to run-records. Keep these dependencies with the results.

From details/07_provenance/run_summary.json follow run_id to its independent record. run.json holds request, source, status and publication. run.sqlite3 holds events. Keep encoding_request.json, checkpoints/checkpoints.sqlite3, *.f32le and the summary, manifest and checksum in computation/ when present. Match the input, installation, main table and external publication.artifact_manifest_sha256. A local inventory checks consistency only. Moving files may break references. Editing them breaks reuse. Adjust column widths in a viewing copy.

Paths below start in details/. Only weighted uses prepared and 04. Follow external features to their original location. A workbook is optional. Report recovery writes the workbook, metadata, report environment and report_receipt.json to a new folder. Check the inventory for conditional recovery, log and metadata files.

### File index by stage

| Path | Format | Stage | Source | Content | Purpose | Used by | When | Retention |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `01_input/input_annotations.tsv` | TSV | Read | input | Headers and row order | Trace identifiers | lineage | Name collision | Keep with run |
| `01_input/prepared/records.tsv` | TSV | Prepare | input | Representatives | Resolve copies | aggregation | Duplicates | Keep with run |
| `01_input/prepared/fragments.tsv` | TSV | Prepare | records.tsv | Bounds and IDs | Link scores | fragment_scores.tsv | Counts | Keep with run |
| `01_input/prepared/fragments.fasta` | FASTA | Prepare | input | Submitted segments | Check input | features | Input mismatch | Keep with run |
| `01_input/prepared/prepare.json` | JSON | Prepare | prepared/* | Preparation hashes | Check preparation | aggregation | Replay | Keep with run |
| `02_features/features.npy` | NPY | Encode | input | Feature matrix | Record features | RF | Replay | Keep with run |
| `02_features/features.json` | JSON | Encode | features.npy | Shape and digest | Verify matrix | RF | Origin | Keep with run |
| `02_features/encoder_hardware.json` | JSON | Encode | encoder | Hardware | Confirm device | run_summary | Resources | Keep with run |
| `03_prediction/prediction.json` | JSON | Score | RF | Label order and counts | Read scores | scoring | Columns | Keep with run |
| `03_prediction/probabilities.npz` | NPZ | Score | RF | Stored arrays | Verify values | recompute | Replay | Keep with run |
| `03_prediction/recovery.json` | JSON | Recover | recovery | Recovery origin | Audit recovery | review | Recovery | Keep with run |
| `04_aggregation/fragment_scores.tsv` | TSV | Aggregate | scoring | Expanded rows | Trace fragments | sequence_results | Counts | Keep with run |
| `04_aggregation/aggregation.json` | JSON | Aggregate | fragment_scores.tsv | Method and counts | Audit record status | run_summary | Incomplete | Keep with run |
| `05_report/report_environment.json` | JSON | Report | reporter | Dependencies | Check writer | review | Export | Keep with run |
| `06_logs/embedding.log` | LOG | Encode | encoder | Process messages | Diagnose device | support | Encoding errors | Keep with run |
| `06_logs/rf.log` | LOG | Score | RF | Process messages | Diagnose worker | support | Scoring errors | Keep with run |
| `06_logs/report.log` | LOG | Report | reporter | Process messages | Diagnose delivery | support | Missing workbook | Keep with run |
| `07_provenance/run_summary.json` | JSON | Deliver | all stages | Time, input and outputs | Identify run | results | Always | Keep with run |
| `07_provenance/artifact_manifest.json` | JSON | Seal | artifacts | Members and hashes | Verify group | results | Audit | Keep with run |
| `07_provenance/artifact_manifest.sha256` | SHA256 | Seal | artifact_manifest.json | Manifest hash | Detect corruption | results | Compare external record | Keep with run |
| `07_provenance/layer1_decisions.csv.metadata.json` | JSON | Seal | layer1_decisions.csv | Hash and format | Bind original | results | Member audit | Keep with run |
| `07_provenance/layer2_probabilities.csv.metadata.json` | JSON | Seal | layer2_probabilities.csv | Hash and format | Bind original | results | Member audit | Keep with run |
| `07_provenance/inc_label_predictions.csv.metadata.json` | JSON | Seal | inc_label_predictions.csv | Hash and format | Bind original | results | Member audit | Keep with run |
| `07_provenance/inc_results.csv.metadata.json` | JSON | Seal | inc_results.csv | Hash and format | Bind original | results | Member audit | Keep with run |
| `07_provenance/probabilities.npz.metadata.json` | JSON | Seal | probabilities.npz | Hash and format | Bind original | results | Member audit | Keep with run |
| `07_provenance/inc_predictions.xlsx.metadata.json` | JSON | Seal | inc_predictions.xlsx | Hash and format | Bind original | results | Member audit | Keep with run |


<a id="dictionary"></a>

## Main table dictionary

D means direct and W means weighted. Types refer to populated cells. NA means unavailable. In the official direct example row two has gate_pass=0, zero calls, an empty list and NA fragments. Row one has gate_pass=1 and three calls. The weighted exercise has four original rows and three scored input segments. Two rows complete, including one duplicate. One is short and one incomplete.

| # | Field | Meaning | Type | Unit | Source | Values | Missing | Mode | When |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `row_index` | Source index | int | row | input | 0… | required | D / W | Lookup |
| 2 | `record_id` | Record ID | text | ID | input | ID | required | D / W | Search |
| 3 | `length_mode` | Mode | enum | — | request | direct / weighted | required | D / W | First |
| 4 | `header` | Full header | text | — | input | text | as supplied | D / W | Names |
| 5 | `length_bp` | Length | int | bp | input | ≥0 | required | D / W | Length |
| 6 | `status` | Record state | enum | — | producer | predicted / predicted_duplicate / incomplete / skipped_below_minimum | required | D / W | First |
| 7 | `representative_id` | Representative | text | ID | input / prepared | ID | self if unique | D / W | Duplicates |
| 8 | `fragment_count` | Planned fragments | int | segments | prepared | ≥0 | D=NA | W | Counts |
| 9 | `scored_length_ratio` | Scored fraction | float | ratio | aggregation | 0…1 | D / unavailable | W | Coverage |
| 10 | `stage1_weighted` | Weighted first score | float | score | aggregation | 0…1 | D / no decision | W | Scores |
| 11 | `gate_pass` | Gate | int | flag | Stage1 / aggregation | 0 / 1 | no decision | D / W | Status |
| 12 | `result` | Display | text | — | Inc_result / aggregation | labels or unclassified | no decision | D / W | Read |
| 13 | `final_status` | Reported state | enum | — | Inc_result / aggregation | Inc_classified / Inc_unclassified | no decision | D / W | Counts |
| 14 | `internal_status` | Internal state | enum | — | Inc_result / aggregation | Unclassified / Inc_no_call / Inc_called / failed | failure dependent | D / W | Diagnose |
| 15 | `predicted_label_count` | Call count | int | labels | Inc_result / aggregation | 0…21 | no decision | D / W | Counts |
| 16 | `predicted_labels` | Calls | text | labels | Inc_result / aggregation | semicolon separated | blank if zero, NA if unavailable | D / W | Read calls |
| 17 | `Inc18` | Inc18 full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 18 | `IncC` | IncC full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 19 | `IncFIA` | IncFIA full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 20 | `IncFIB` | IncFIB full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 21 | `IncFIC` | IncFIC full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 22 | `IncFII` | IncFII full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 23 | `IncHI1` | IncHI1 full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 24 | `IncHI2` | IncHI2 full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 25 | `IncI` | IncI full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 26 | `IncK` | IncK full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 27 | `IncL` | IncL full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 28 | `IncN` | IncN full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 29 | `IncP` | IncP full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 30 | `IncQ` | IncQ full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 31 | `IncR` | IncR full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 32 | `IncU` | IncU full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 33 | `IncX1` | IncX1 full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 34 | `IncX3` | IncX3 full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 35 | `IncX_other` | IncX_other full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 36 | `IncY` | IncY full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 37 | `Inc_other` | Inc_other full-length score | float | score | aggregation | 0…1 | D / no full decision | W | score, not a call |
| 38 | `unscoreable_reason` | Missing-score reason | text | — | producer | reason code | blank if none | D / W | Diagnose |
| 39 | `failed_fragment_id` | Failed fragment | text | ID | aggregation | fragment ID | D=NA, absent if none | W | Diagnose |
| 40 | `candidate_labels` | Candidates | text | labels | aggregation | semicolon separated | D or undecided NA, blank if none | W | Review segments |
| 41 | `incomplete_fragment_labels` | Support on incomplete rows | text | labels | aggregation | semicolon separated | D or no eligible support NA, blank otherwise | W | Incomplete |
| 42 | `fragment_support_reason` | Support reason | text | — | aggregation | reason code | D=NA, blank if none | W | Interpret |


Join the four tables by row_index and Header within one run. Direct indexes input records and weighted indexes submitted fragments. Start with representative_id, then prepared/fragments.tsv, fragment_scores.tsv or lineage. Never join fragments on the original row number alone. Sheets hold up to 1,048,575 data rows. Append _2, _3 in order, skip repeated headers and compare cells. With csv,npz no workbook is requested. Check delivery before diagnosing a missing report.

### Scoring field map

| File | Field | Source | Meaning |
| --- | --- | --- | --- |
| layer1_decisions.csv | row_index | input / prepared | Scoring index from 0 |
| layer1_decisions.csv | Header | input / prepared | Scoring header |
| layer1_decisions.csv | Length_bp | Stage1 | Length in bp |
| layer1_decisions.csv | Stage1_Probability | Stage1 | First score |
| layer1_decisions.csv | Stage1_threshold | Stage1 | First threshold |
| layer1_decisions.csv | Stage1_pred | Stage1 | First decision |
| layer2_probabilities.csv | row_index | input / prepared | Scoring index from 0 |
| layer2_probabilities.csv | Header | input / prepared | Scoring header |
| layer2_probabilities.csv | gate_pass | Stage1 | Gate flag |
| layer2_probabilities.csv | probability__Inc18 | Stage2 | Inc18 second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncC | Stage2 | IncC second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncFIA | Stage2 | IncFIA second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncFIB | Stage2 | IncFIB second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncFIC | Stage2 | IncFIC second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncFII | Stage2 | IncFII second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncHI1 | Stage2 | IncHI1 second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncHI2 | Stage2 | IncHI2 second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncI | Stage2 | IncI second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncK | Stage2 | IncK second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncL | Stage2 | IncL second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncN | Stage2 | IncN second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncP | Stage2 | IncP second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncQ | Stage2 | IncQ second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncR | Stage2 | IncR second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncU | Stage2 | IncU second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncX1 | Stage2 | IncX1 second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncX3 | Stage2 | IncX3 second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncX_other | Stage2 | IncX_other second score, NA on gate rejection |
| layer2_probabilities.csv | probability__IncY | Stage2 | IncY second score, NA on gate rejection |
| layer2_probabilities.csv | probability__Inc_other | Stage2 | Inc_other second score, NA on gate rejection |
| inc_label_predictions.csv | row_index | input / prepared | Scoring index from 0 |
| inc_label_predictions.csv | Header | input / prepared | Scoring header |
| inc_label_predictions.csv | Inc_unclassified | Stage1 + Stage2 | Unclassified flag |
| inc_label_predictions.csv | Inc_classified | Stage1 + Stage2 | Classified flag |
| inc_label_predictions.csv | threshold_mode | Stage1 + Stage2 | Threshold mode ct / u05 |
| inc_label_predictions.csv | Inc18 | Stage1 + Stage2 | Inc18 call flag |
| inc_label_predictions.csv | IncC | Stage1 + Stage2 | IncC call flag |
| inc_label_predictions.csv | IncFIA | Stage1 + Stage2 | IncFIA call flag |
| inc_label_predictions.csv | IncFIB | Stage1 + Stage2 | IncFIB call flag |
| inc_label_predictions.csv | IncFIC | Stage1 + Stage2 | IncFIC call flag |
| inc_label_predictions.csv | IncFII | Stage1 + Stage2 | IncFII call flag |
| inc_label_predictions.csv | IncHI1 | Stage1 + Stage2 | IncHI1 call flag |
| inc_label_predictions.csv | IncHI2 | Stage1 + Stage2 | IncHI2 call flag |
| inc_label_predictions.csv | IncI | Stage1 + Stage2 | IncI call flag |
| inc_label_predictions.csv | IncK | Stage1 + Stage2 | IncK call flag |
| inc_label_predictions.csv | IncL | Stage1 + Stage2 | IncL call flag |
| inc_label_predictions.csv | IncN | Stage1 + Stage2 | IncN call flag |
| inc_label_predictions.csv | IncP | Stage1 + Stage2 | IncP call flag |
| inc_label_predictions.csv | IncQ | Stage1 + Stage2 | IncQ call flag |
| inc_label_predictions.csv | IncR | Stage1 + Stage2 | IncR call flag |
| inc_label_predictions.csv | IncU | Stage1 + Stage2 | IncU call flag |
| inc_label_predictions.csv | IncX1 | Stage1 + Stage2 | IncX1 call flag |
| inc_label_predictions.csv | IncX3 | Stage1 + Stage2 | IncX3 call flag |
| inc_label_predictions.csv | IncX_other | Stage1 + Stage2 | IncX_other call flag |
| inc_label_predictions.csv | IncY | Stage1 + Stage2 | IncY call flag |
| inc_label_predictions.csv | Inc_other | Stage1 + Stage2 | Inc_other call flag |
| inc_label_predictions.csv | gate_pass | Stage1 | Gate flag |
| inc_label_predictions.csv | internal_status | Stage1 + Stage2 | Internal state |
| inc_results.csv | row_index | input / prepared | Scoring index from 0 |
| inc_results.csv | Header | input / prepared | Scoring header |
| inc_results.csv | Result | Inc_prediction | Display |
| inc_results.csv | final_status | Inc_prediction | Reported state |
| inc_results.csv | predicted_label_count | Inc_prediction | Call count |
| inc_results.csv | predicted_labels | Inc_prediction | Calls |
| inc_results.csv | gate_pass | Stage1 | Gate flag |
| inc_results.csv | internal_status | Inc_prediction | Internal state |
