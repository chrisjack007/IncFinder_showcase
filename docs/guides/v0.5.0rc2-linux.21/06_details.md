# Trace a record through the result files

[Native command](01_native.md) · [Setup](02_setup.md) · [Results](03_results.md) · [Batch](04_batch.md) · **Evidence** · [CLI](cli.md)

Use [the read-only example](03_results.md) to identify the Run and original row. Counts below refer to successful GPU examples with default formats. Verify the manifest for other configurations. Never modify a saved directory in place.

## Complete weighted result

```text
output/001/
├── sequence_results.csv
├── inc_predictions.xlsx
├── scoring/
│   ├── layer1_decisions.csv
│   ├── layer2_probabilities.csv
│   ├── inc_label_predictions.csv
│   └── inc_results.csv
└── details/
    ├── 01_input/
    │   ├── input_annotations.tsv
    │   └── prepared/
    │       ├── records.tsv
    │       ├── fragments.tsv
    │       ├── fragments.fasta
    │       └── prepare.json
    ├── 02_features/
    │   ├── features.npy
    │   ├── features.json
    │   └── encoder_hardware.json
    ├── 03_prediction/
    │   ├── probabilities.npz
    │   └── prediction.json
    ├── 04_aggregation/
    │   ├── fragment_scores.tsv
    │   └── aggregation.json
    ├── 05_report/
    │   └── report_environment.json
    ├── 06_logs/
    │   ├── embedding.log
    │   ├── rf.log
    │   └── report.log
    └── 07_provenance/
        ├── run_summary.json
        ├── artifact_manifest.json
        ├── artifact_manifest.sha256
        ├── layer1_decisions.csv.metadata.json
        ├── layer2_probabilities.csv.metadata.json
        ├── inc_label_predictions.csv.metadata.json
        ├── inc_results.csv.metadata.json
        ├── probabilities.npz.metadata.json
        └── inc_predictions.xlsx.metadata.json
```

## Complete direct result

```text
output/002/
├── sequence_results.csv
├── inc_predictions.xlsx
├── scoring/
│   ├── layer1_decisions.csv
│   ├── layer2_probabilities.csv
│   ├── inc_label_predictions.csv
│   └── inc_results.csv
└── details/
    ├── 01_input/
    │   └── input_annotations.tsv
    ├── 02_features/
    │   ├── features.npy
    │   ├── features.json
    │   └── encoder_hardware.json
    ├── 03_prediction/
    │   ├── probabilities.npz
    │   └── prediction.json
    ├── 05_report/
    │   └── report_environment.json
    ├── 06_logs/
    │   ├── embedding.log
    │   ├── rf.log
    │   └── report.log
    └── 07_provenance/
        ├── run_summary.json
        ├── artifact_manifest.json
        ├── artifact_manifest.sha256
        ├── layer1_decisions.csv.metadata.json
        ├── layer2_probabilities.csv.metadata.json
        ├── inc_label_predictions.csv.metadata.json
        ├── inc_results.csv.metadata.json
        ├── probabilities.npz.metadata.json
        └── inc_predictions.xlsx.metadata.json
```

## Workbook and CSV dictionary

The workbook starts with the original records. Each other sheet uses scoring rows. Match the unit identifier and zero-based index to its own table. A skipped record contributes no scoring row. Weighted duplicates share the representative's scores. Repeated identifiers require the original index as well. These distinctions matter when reconciling counts.

### sequence_results.csv · Sequence_results

| Column | Name | Interpretation |
|---:|---|---|
| 1 | `row_index` | Zero-based original row, integer |
| 2 | `record_id` | Record identifier, text |
| 3 | `length_mode` | direct or weighted |
| 4 | `header` | Original header, text |
| 5 | `length_bp` | Length in bases, integer |
| 6 | `status` | Processing state, including duplicates, skips and incomplete records |
| 7 | `representative_id` | First representative for a repeated weighted sequence, otherwise its own ID |
| 8 | `fragment_count` | Planned count, including unscored segments. Zero if too short. NA for direct |
| 9 | `scored_length_ratio` | Fraction of original length passing the fragment gate. NA for direct or incomplete data |
| 10 | `stage1_weighted` | Length-weighted first-stage score. NA if unavailable or direct |
| 11 | `gate_pass` | First-stage decision, 1 or 0. NA when unavailable |
| 12 | `result` | Reported labels or Inc Unclassified. NA without a complete decision |
| 13 | `final_status` | Inc_classified or Inc_unclassified when complete |
| 14 | `internal_status` | Unclassified for gate rejection, Inc_no_call for a pass without hits, Inc_called for hits, failed for direct failure |
| 15 | `predicted_label_count` | Integer from 0 to 21 when complete. NA without a decision |
| 16 | `predicted_labels` | Ordered hits separated by semicolons. Check count and status for blanks |
| 17 | `Inc18` | Weighted full-length Inc18 score, label index 0. NA for direct, incomplete, skipped or rejected records |
| 18 | `IncC` | Weighted full-length IncC score, label index 1. NA for direct, incomplete, skipped or rejected records |
| 19 | `IncFIA` | Weighted full-length IncFIA score, label index 2. NA for direct, incomplete, skipped or rejected records |
| 20 | `IncFIB` | Weighted full-length IncFIB score, label index 3. NA for direct, incomplete, skipped or rejected records |
| 21 | `IncFIC` | Weighted full-length IncFIC score, label index 4. NA for direct, incomplete, skipped or rejected records |
| 22 | `IncFII` | Weighted full-length IncFII score, label index 5. NA for direct, incomplete, skipped or rejected records |
| 23 | `IncHI1` | Weighted full-length IncHI1 score, label index 6. NA for direct, incomplete, skipped or rejected records |
| 24 | `IncHI2` | Weighted full-length IncHI2 score, label index 7. NA for direct, incomplete, skipped or rejected records |
| 25 | `IncI` | Weighted full-length IncI score, label index 8. NA for direct, incomplete, skipped or rejected records |
| 26 | `IncK` | Weighted full-length IncK score, label index 9. NA for direct, incomplete, skipped or rejected records |
| 27 | `IncL` | Weighted full-length IncL score, label index 10. NA for direct, incomplete, skipped or rejected records |
| 28 | `IncN` | Weighted full-length IncN score, label index 11. NA for direct, incomplete, skipped or rejected records |
| 29 | `IncP` | Weighted full-length IncP score, label index 12. NA for direct, incomplete, skipped or rejected records |
| 30 | `IncQ` | Weighted full-length IncQ score, label index 13. NA for direct, incomplete, skipped or rejected records |
| 31 | `IncR` | Weighted full-length IncR score, label index 14. NA for direct, incomplete, skipped or rejected records |
| 32 | `IncU` | Weighted full-length IncU score, label index 15. NA for direct, incomplete, skipped or rejected records |
| 33 | `IncX1` | Weighted full-length IncX1 score, label index 16. NA for direct, incomplete, skipped or rejected records |
| 34 | `IncX3` | Weighted full-length IncX3 score, label index 17. NA for direct, incomplete, skipped or rejected records |
| 35 | `IncX_other` | Weighted full-length IncX_other score, label index 18. NA for direct, incomplete, skipped or rejected records |
| 36 | `IncY` | Weighted full-length IncY score, label index 19. NA for direct, incomplete, skipped or rejected records |
| 37 | `Inc_other` | Weighted full-length Inc_other score, label index 20. NA for direct, incomplete, skipped or rejected records |
| 38 | `unscoreable_reason` | Recorded reason for skipping or failed scoring, if any |
| 39 | `failed_fragment_id` | Failed inference IDs, excluding fragments never scored. NA for direct |
| 40 | `candidate_labels` | Local hits absent from a complete full-length call. Blank if none, NA when inapplicable |
| 41 | `incomplete_fragment_labels` | Local evidence for incomplete records. NA without usable evidence, blank on completed weighted rows |
| 42 | `fragment_support_reason` | Reason such as full_length_incomplete, below_minimum_length, full_length_gate_rejected or below_full_length_label_threshold. NA for direct |

### layer1_decisions.csv · Stage1

| Column | Name | Interpretation |
|---:|---|---|
| 1 | `row_index` | Zero-based scoring row |
| 2 | `Header` | Scoring identifier, fragment or direct record |
| 3 | `Length_bp` | Unit length in bases |
| 4 | `Stage1_Probability` | Stage-one score in [0,1] |
| 5 | `Stage1_threshold` | Effective first-stage cutoff |
| 6 | `Stage1_pred` | First-stage class decision only |

### layer2_probabilities.csv · Stage2_probability

| Column | Name | Interpretation |
|---:|---|---|
| 1 | `row_index` | Zero-based scoring row |
| 2 | `Header` | Scoring identifier, fragment or direct record |
| 3 | `gate_pass` | First-stage decision, 1 or 0 if available |
| 4 | `probability__Inc18` | Stage-two score in [0,1]. NA if gated or missing |
| 5 | `probability__IncC` | Stage-two score in [0,1]. NA if gated or missing |
| 6 | `probability__IncFIA` | Stage-two score in [0,1]. NA if gated or missing |
| 7 | `probability__IncFIB` | Stage-two score in [0,1]. NA if gated or missing |
| 8 | `probability__IncFIC` | Stage-two score in [0,1]. NA if gated or missing |
| 9 | `probability__IncFII` | Stage-two score in [0,1]. NA if gated or missing |
| 10 | `probability__IncHI1` | Stage-two score in [0,1]. NA if gated or missing |
| 11 | `probability__IncHI2` | Stage-two score in [0,1]. NA if gated or missing |
| 12 | `probability__IncI` | Stage-two score in [0,1]. NA if gated or missing |
| 13 | `probability__IncK` | Stage-two score in [0,1]. NA if gated or missing |
| 14 | `probability__IncL` | Stage-two score in [0,1]. NA if gated or missing |
| 15 | `probability__IncN` | Stage-two score in [0,1]. NA if gated or missing |
| 16 | `probability__IncP` | Stage-two score in [0,1]. NA if gated or missing |
| 17 | `probability__IncQ` | Stage-two score in [0,1]. NA if gated or missing |
| 18 | `probability__IncR` | Stage-two score in [0,1]. NA if gated or missing |
| 19 | `probability__IncU` | Stage-two score in [0,1]. NA if gated or missing |
| 20 | `probability__IncX1` | Stage-two score in [0,1]. NA if gated or missing |
| 21 | `probability__IncX3` | Stage-two score in [0,1]. NA if gated or missing |
| 22 | `probability__IncX_other` | Stage-two score in [0,1]. NA if gated or missing |
| 23 | `probability__IncY` | Stage-two score in [0,1]. NA if gated or missing |
| 24 | `probability__Inc_other` | Stage-two score in [0,1]. NA if gated or missing |

### inc_label_predictions.csv · Inc_prediction

| Column | Name | Interpretation |
|---:|---|---|
| 1 | `row_index` | Zero-based scoring row |
| 2 | `Header` | Scoring identifier, fragment or direct record |
| 3 | `Inc_unclassified` | No assigned labels, binary |
| 4 | `Inc_classified` | At least one assigned label, binary |
| 5 | `threshold_mode` | ct, u05 or custom |
| 6 | `Inc18` | Binary label call, zero if gated and NA if missing |
| 7 | `IncC` | Binary label call, zero if gated and NA if missing |
| 8 | `IncFIA` | Binary label call, zero if gated and NA if missing |
| 9 | `IncFIB` | Binary label call, zero if gated and NA if missing |
| 10 | `IncFIC` | Binary label call, zero if gated and NA if missing |
| 11 | `IncFII` | Binary label call, zero if gated and NA if missing |
| 12 | `IncHI1` | Binary label call, zero if gated and NA if missing |
| 13 | `IncHI2` | Binary label call, zero if gated and NA if missing |
| 14 | `IncI` | Binary label call, zero if gated and NA if missing |
| 15 | `IncK` | Binary label call, zero if gated and NA if missing |
| 16 | `IncL` | Binary label call, zero if gated and NA if missing |
| 17 | `IncN` | Binary label call, zero if gated and NA if missing |
| 18 | `IncP` | Binary label call, zero if gated and NA if missing |
| 19 | `IncQ` | Binary label call, zero if gated and NA if missing |
| 20 | `IncR` | Binary label call, zero if gated and NA if missing |
| 21 | `IncU` | Binary label call, zero if gated and NA if missing |
| 22 | `IncX1` | Binary label call, zero if gated and NA if missing |
| 23 | `IncX3` | Binary label call, zero if gated and NA if missing |
| 24 | `IncX_other` | Binary label call, zero if gated and NA if missing |
| 25 | `IncY` | Binary label call, zero if gated and NA if missing |
| 26 | `Inc_other` | Binary label call, zero if gated and NA if missing |
| 27 | `gate_pass` | First-stage decision, 1 or 0 if available |
| 28 | `internal_status` | Unclassified for gate rejection, Inc_no_call for a pass without hits, Inc_called for hits, failed for direct failure |

### inc_results.csv · Inc_result

| Column | Name | Interpretation |
|---:|---|---|
| 1 | `row_index` | Zero-based scoring row |
| 2 | `Header` | Scoring identifier, fragment or direct record |
| 3 | `Result` | Reported labels or Inc Unclassified. NA without a complete decision |
| 4 | `final_status` | Inc_classified or Inc_unclassified when complete |
| 5 | `predicted_label_count` | Integer from 0 to 21 when complete. NA without a decision |
| 6 | `predicted_labels` | Ordered hits separated by semicolons. Check count and status for blanks |
| 7 | `gate_pass` | First-stage decision, 1 or 0 if available |
| 8 | `internal_status` | Unclassified for gate rejection, Inc_no_call for a pass without hits, Inc_called for hits, failed for direct failure |

## What the files under details contain

### 01_input

`input_annotations.tsv` links each scored unit to its source. In weighted mode start with `prepared/records.tsv` and the original row. Follow the representative into `fragments.tsv` for the segment IDs and inclusive spans. `fragments.fasta` contains the units passed to the scorer. `prepare.json` identifies the plan and its inputs. Skipped rows, duplicates and all-N segments explain why original, mapping and scoring counts can differ.

### 02_features

`features.npy` has one float32 row per scored unit and 1,536 columns for this model. Match its row to `features.json`, including the ID and feature digest, and inspect `encoder_hardware.json` for the actual device. A CPU or externally supplied feature run can have a different inventory.

### 03_prediction

For N scoring rows, `probabilities.npz` contains these arrays. Read the corresponding `prediction.json` to get `label_order`, `threshold_mode`, `stage1_threshold` and `stage2_thresholds`. For example, index 1 is IncC. Compare column 1 of `stage2` against the matching CSV column, with the first-stage decision in view.

| Array | Normal shape and type | Meaning |
|---|---|---|
| `stage1` | N, float32 | First-stage scores |
| `gate` | N, bool | First-stage decisions |
| `stage2` | N × 21, float32 | Label scores, NaN for rejected units |
| `labels` | N × 21, uint8 | Label calls, zero for rejected units |
| `internal_status` | N, Unicode | Internal call state |
| `external_unclassified` and `external_classified` | N each, bool | External status flags |

When failures require missing values the binary arrays can use float32 and NaN. A failed second stage may still have a first-stage score. Treat missing values separately from negatives. For `custom`, `threshold_policy` records the source, explicit values, default table identity, effective values and any configuration file digest. Compare the effective values in model order. Reuse requires matching evidence.

### 04_aggregation

For weighted runs, use `fragment_scores.tsv` to join the original and representative IDs to each `fragment_id`, `start_bp`, `stop_bp` and `failure_reason`. Weight each span by (stop − start + 1) divided by original length. The first exercise row uses 5000/10001 and 5001/10001. For complete data sum weighted first-stage scores. In a label sum, a gate-rejected segment contributes zero with its length still in the denominator. Missing essential evidence makes the full result incomplete. Confirm the method, counts and output digests in `aggregation.json`. Direct runs have no aggregation directory.

### 05_report and 06_logs

Check `report_environment.json` for Python and workbook package versions. For unsuccessful work, check the embedding, forest and report logs for the relevant stage. A CSV-only request does not require a workbook. Reading or copying a table does not regenerate a report.

### 07_provenance and the workspace

Use `run_summary.json` for version, input identity, mode, hardware, stage timings, resource estimates and delivery status. Match `run_scope` before considering replacement. A successful replacement records the earlier Run and digests in `replaces`. Estimated resources are separate from measured use. The six metadata files link the four scoring tables, numerical archive and workbook to their producer.

Compare `artifact_manifest.json` and its digest to an independently retained record. Locate the matching `run-records/<run_id>/run.json` outside the result and verify the path and recorded digest. A copied directory may lack external evidence. Preserve historical files and use their own schema and version when checking them.

## Length checks

These checks apply to direct inputs. A pass here only permits processing to continue. The original length in weighted mode can differ.

| Length (bp) | Length options | Length check |
|---:|---|---|
| 150 | default (10000) | reject |
| 150 | `--allow-out-of-domain` | pass |
| 200 | default (10000) | pass |
| 10000 | default (10000) | pass |
| 100000 | `--allow-out-of-domain` | reject |
| 100000 | `--max-length 100000` | reject |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | pass |
