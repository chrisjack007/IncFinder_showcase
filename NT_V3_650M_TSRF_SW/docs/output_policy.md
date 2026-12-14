# Output schema 4 and historical results

New results use [output schema 4](../config/output_contract.json). Read historical results with the [schema 3 contract](../config/output_contract.v3.json) or [schema 2 contract](../config/output_contract.v2.json). Explicit V1 migrations still target V2. All three use policy `external_unclassified_final21zero_v1` for completed records.

External Unclassified is true exactly when all 21 final Inc calls are zero. A prediction is not ground truth: no call can reflect detection failure or an unsupported sequence and does not establish biological absence.

| Native condition | internal_status | Inc_unclassified | Inc_classified | Result |
|---|---|---:|---:|---|
| Stage1 < 0.5 | Unclassified | 1 | 0 | Inc Unclassified |
| Stage1 >= 0.5, no Stage2 call | Inc_no_call | 1 | 0 | Inc Unclassified |
| Stage1 >= 0.5, one or more calls | Inc_called | 0 | 1 | Semicolon-separated labels |

Both comparisons retain `>=`, including equality. An ordinary rejection has zero calls and missing Stage2 probabilities. When only some rows fail, the zero-based `failed_rows` list is nonempty, unique, strictly increasing and shorter than the record count. Failed rows keep any available earlier decision. Unavailable decisions use `NaN` in the arrays and `NA` in tables. A failed row cannot count as a valid zero. If every row fails, no successful result can be published.

## Files and fields

- `layer1_decisions.csv` / XLSX `Stage1`: `Stage1_pred` describes the native gate only. A gate-passing no-call still has Stage1_pred=Inc_classified.
- `layer2_probabilities.csv` / `Stage2_probability`: original 21 probabilities and gate flag.
- `inc_label_predictions.csv` / `Inc_prediction`: final external flags, threshold mode, 21 unchanged calls, and appended `gate_pass` / `internal_status`.
- `inc_results.csv` / `Inc_result`: labels or `Inc Unclassified`; `final_status` is `Inc_classified` or `Inc_unclassified`, with appended trace fields.
- Both modes publish `sequence_results.csv` with `length_mode` in column 3. The optional workbook opens on `Sequence_results`. The four scoring tables are in `scoring/`. Exact thresholds are in `details/03_prediction/prediction.json`.

Normal outputs retain the original array types. With partial failures, `gate`, `labels`, `external_unclassified` and `external_classified` use float32 so missing decisions survive serialization. `internal_status` is Unicode and includes `failed`. See the table below for shapes.

The two external counts and three completed internal states describe completed calls. Count failures separately using `failed_rows`. A gate may be known even if the final calls are unavailable. The run summary records the output schema, policy ID and contract SHA-256.

## Migration from V1

V1 final-table Inc_unclassified meant gate rejection and Inc_classified meant gate passage. V2 changes these fields to final-call semantics. V1 Inc_classified_no_call maps to internal Inc_no_call and external Inc_unclassified. V1 gate rejection maps to internal Unclassified; a called row maps to Inc_called. Consumers needing native rejection must use gate_pass, Stage1 fields or internal_status.

The V1 tag and artifacts remain available; V2 adds no legacy-output switch. Models, encoding contract, probabilities, label order, thresholds and numerical tolerances are unchanged.

`1 - Stage1_probability` scores native rejection and must not be presented as a continuous score for merged external Unclassified. This inference tool receives no truth labels and calculates no confusion matrix or AUC/AP. Downstream evaluation must recompute counts from final calls and distinguish binary AUC from scoring AUC.

## Version-aware metadata and explicit migration

Prediction and standalone classification validate the output contract before loading models or creating results. The validated version, policy ID and SHA-256 come from one read of the contract. The launcher checks the classifier's identity before reporting, then uses its validated contract for the summary and companions. V1 migration validates the same V2 target contract before copying or rewriting results.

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

Each companion uses `metadata_schema_version=1` and declares its own output schema version, policy, contract digest, result filename and SHA-256, thresholds, label order, record count and scientific status. An independently shared result must remain with its companion.

`load_output_metadata(result_path, *, source_version=None)` validates the companion's format, known policy, current contract identity, frozen label/threshold identities and actual file hash. It also checks version-bearing fields, CSV record counts and threshold modes, and NPZ names/shapes/dtypes without pickle loading. It returns a metadata dictionary; this guard does not replace complete numerical QC or establish an independently authenticated origin.

When a historical file was produced without a sidecar, explicitly declare `source_version='v1'` or `'v2'` and supply the matching prediction and run-summary JSON. A missing required sidecar is an error. V1 has no separate output contract. `require_supported_policy` validates known V2 and V3 identities. The V1 reader checks its original semantics independently.

```python
from incfinder import load_output_metadata, require_supported_policy

metadata = load_output_metadata("results/current/inc_label_predictions.csv")
require_supported_policy(metadata)
# Native rejection is represented by gate_pass, not the final Inc_classified flag.
```

`migrate_v1_results(source_dir, destination_dir)` accepts a complete successful software-0.3.0 V1 result directory: six results, `prediction.json` and `run_summary.json`. It verifies the frozen scientific contract, probabilities, masks, gates, label order, calls, native counts, CSV rows and XLSX contents. Unsupported, missing, malformed or inconsistent input is rejected before publishing the destination. Source links and existing destinations are refused. Relative paths resolve against the caller's CWD; software/model/resource directories cannot be overwritten.

The new directory contains the V2 results and companions, the complete read-only source tree under `00_raw_original/`, and `migration_source_manifest.json` with source paths, sizes, SHA-256 and transformation semantics. A new summary explicitly records `operation="v1_to_v2_output_migration"` and `inference_performed=false`; source execution/scientific status is retained. All four original NPZ arrays keep values, shapes, dtypes and NaN masks; Stage1 and Stage2 CSV bytes are copied unchanged. The two final tables, derived arrays and counts adopt V2 semantics. NPZ/XLSX container bytes may change and are not used as a scientific-equality claim.

```python
from incfinder import migrate_v1_results

summary = migrate_v1_results("results/legacy_v1", "results/migrated_v2")
assert summary["inference_performed"] is False
```

Keep the sidecar with every independently shared file. A file copied alone is intentionally rejected unless its source can be explicitly established. Direct calls to internal worker modules produce intermediate files; use the main prediction API/CLI or migration API for a published directory with metadata. Arbitrary third-party `read_csv`/Excel readers must call the guard explicitly; they are not intercepted by this software.

Implementation references for the file formats: [NumPy loading](https://numpy.org/doc/2.4/reference/generated/numpy.load.html), [NPZ writing](https://numpy.org/doc/2.4/reference/generated/numpy.savez.html), and [openpyxl read-only workbooks](https://openpyxl.readthedocs.io/en/stable/optimized.html).

## Frozen engineering example

| Mode | Rejected | Gate-passing no-call | Called | External Unclassified |
|---|---:|---:|---:|---:|
| ct | 5 | 1 | 5 | 6 |
| u05 | 5 | 3 | 3 | 8 |

These 11 selected records check software behavior. Population accuracy requires separate evidence. See [independent V2 expectations](https://github.com/chrisjack007/IncFinder_showcase/blob/d5c107360cccbd63762f9365491c31995b7ee234/NT_V3_650M_TSRF_SW/tests/fixtures/expected_output_v2.json) and [immutable fixture identities](https://github.com/chrisjack007/IncFinder_showcase/blob/d5c107360cccbd63762f9365491c31995b7ee234/NT_V3_650M_TSRF_SW/tests/fixtures/README.md) in the source repository.

## Reviewing a saved directory

`results inspect` reports the saved execution and scientific status, the original weighted method and the external checks required for each operation. A null status means the original did not record it. Inspection does not open external paths. An empty list in `required_external_checks` means no further external files are required for that operation. Restricted recomputation always requires explicit opt-in. A relocated input is recorded in `input_file_checked` after validation.

For all three operations, `record_count` counts original rows, including duplicates and skipped rows for weighted runs. `prediction_row_count` counts the saved prediction rows. `prediction_row_unit` identifies each row as `fragment` or `record`.

For sealed results, pass `--reference-map paths.json` to `results verify`, `results recompute` or `weighted-recompute` to locate moved files. Map each ID from `external_roles` to a path, relative to the command's working directory or absolute. Python accepts the same dictionary as `reference_paths`. Bind the input only once. Supplied files must match their recorded size and SHA-256. When the input is available, omit `--restricted`.

Use the original result directory as `saved`. Choose new destinations for each export. These operations do not run models or migrate the source. To review software 0.3.0, append `--source-version v1` to the command. For a sealed directory, supply `--manifest-sha256` with a separately trusted digest when available.

```bash
incfinder results inspect saved

incfinder results verify saved \
  --input-file original.fasta

incfinder report saved \
  --output workbook-copy

incfinder results recompute saved \
  --input-file original.fasta \
  --output review-strict
```

Use `--input-file` for a relocated external reference. Omit it when no binding is needed. A moved file must match the recorded identity. A 39-column result stays at 39 columns even if another run with the same contract digest contains 42. Excel export preserves the saved structure and values.

If the referenced input is lost, the default review stops. Only after all required internal files pass validation, an explicit request can compare the saved material under its historical rules.

```bash
incfinder results recompute saved \
  --restricted \
  --output review-internal
```

Inspect `recompute.json`. A restricted match has `scope=restricted`, `external_source=unverified`, and `recomputation=match`. This comparison cannot certify source provenance, replay or resumption. Supplied mismatches, missing internal evidence and unsupported identities are errors in both modes.

```python
from incfinder import inspect_results, verify_results, rebuild_report, recompute_results

info = inspect_results("saved")
check = verify_results("saved", input_file="original.fasta")
workbook = rebuild_report("saved", "new-workbook")
review = recompute_results("saved", "new-review", input_file="original.fasta")
```

## 中文说明

新版按生成版本、输出合同、加权方法和原表头识别历史结果。上例中的 `saved` 是已有结果目录，`original.fasta` 是移动后的原输入。仅在原始输入确实丢失时主动使用 `--restricted`。Python 对应参数为 `restricted=True`。原输入可核验时请省略该选项。

三种操作的 `record_count` 都按原记录计数。加权结果含重复和跳过的原记录。`prediction_row_count` 为保存的预测表行数，`prediction_row_unit` 指明每行对应片段（`fragment`）或原记录（`record`）。

带清单的结果可用 `--reference-map paths.json` 指定外部文件。将 `external_roles` 中的文件标识映射到绝对路径或相对于命令运行目录的路径。Python 参数为 `reference_paths`。同一输入只指定一次。内部文件必须齐全并通过校验，输入摘要冲突时拒绝复算。受限回执即使显示数值一致，也会标明“受限复算 · 外部来源未核验”。

`results inspect` 只核对保留材料，列出原运行状态、科学状态、加权方法和各操作还需核验的外部文件。未记录的状态显示为 `null`。`required_external_checks` 中的空列表表示该操作无需再核验外部文件，受限复算仍须显式选择。换机后核对通过的输入路径记在 `input_file_checked`。

用 `results verify` 检查原版可核验的来源，用 `report` 在新目录按原表结构另存 Excel。早期版本没有记录的来源显示为 `not_recorded`。正常未命中与未完成分别处理，缺失判定保留 NA。旧版 39 列不补造新版三列。

预测和独立分类在加载模型或创建结果前核验输出合同。版本、口径标识和摘要取自同一次读取。主进程生成报告前会检查分类结果是否匹配该合同，随后用同一合同写入运行摘要和旁车。显式 V1 迁移也先核验目标 V2 合同。

对于已完成的记录，外部未分类表示最终 21 类均未命中。原有内部状态、门控和概率保留。失败行保留已知值，未知部分不得补零。预测结果不能代替独立真值。

See [complete frozen CSV/NPZ/XLSX examples](../examples/expected_outputs/README.md) for both modes.
