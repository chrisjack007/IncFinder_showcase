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
