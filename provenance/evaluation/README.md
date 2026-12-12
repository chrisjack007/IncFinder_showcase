# Independent external evaluation / 独立外部评价

This protocol scores a new, preregistered cohort with independently adjudicated labels. No external cohort or resulting performance estimate is supplied here. The historical 200,095-row holdout and engineering fixtures have separate identities. Synthetic checks exercise this evaluator and carry `evidence_type=synthetic_method_check`.

本协议适用于预先登记且具备独立真值的外部队列。公开仓库只提供方法和单元测试。原有 200,095 条留出记录与工程示例已有明确用途。合成测试的指标须保留其证据类型。

## Supported rows / 支持的行单位

This repository tool is separate from the installed package. It accepts only a sealed direct run with
`length_mode=direct` and `input_unit=one_sequence_record`. Each row of `inc_results.csv` must match one
original input row. The original and prediction input digests must agree. Both input counts, the prediction
count and the aligned rows must match. Weighted output uses fragment rows in this table even when counts
coincide. Weighted, ambiguous or conflicting units fail before scoring. No metrics file is published on failure.
Keep existing receipts intact. A change to this script changes the evaluator digest used by the protocol.

这是仓库中的包外工具。仅支持封存摘要明确声明 `length_mode=direct`、`input_unit=one_sequence_record`
的结果。`inc_results.csv` 每行对应一条原始输入。原始输入和预测所用输入的摘要须一致，两处输入条数、
预测条数和逐行核对后的条数也须一致。加权模式下这张表按片段计，即使行数相等也不支持。
单位缺失、冲突或无法核实输入身份时，工具会在评分前退出，不发布指标文件。请保留原回执。
脚本变更会改变登记协议中的工具摘要，旧协议不能直接用于新脚本。

## Freeze the cohort before prediction / 在预测前冻结队列

Register the dataset release or time cutoff, inclusion/exclusion rules, source accessions, exact original input, provenance of each truth label, mapping to all 21 classes, treatment of unknown labels and the canonical source-group identifier. The group definition must apply across institutions, aliases, all development partitions and the external cohort. Freeze and timestamp the protocol and evaluator before inspecting model scores. Use an independent repository deposit or signed data-release receipt to establish the time and provenance. The evaluator can verify hashes and overlaps within the submitted inventories. Completeness of the historical inventory and independence of the reference labels require upstream evidence.

登记数据版本或时间截点、纳排规则、来源记录、原始输入文件、逐类真值的来源、与 21 类的映射、未知标签处理及组 ID 规则。同一来源的不同标识应映射到同一个组。任何标签仍未知的记录按预先登记的规则处理，不能把未知填为 0。核对参考清单涵盖训练、调参及历史留出中实际使用的数据。查看本次预测分数前，在独立地点登记协议、各文件 SHA-256 与评价代码版本。

| Input | Required content |
|---|---|
| Original FASTA/FASTQ | Exact file passed to IncFinder, including compression. Keep its SHA-256 and the SHA-256 for each normalized sequence. |
| `truth.tsv` | UTF-8, tab-separated. The columns are `row_index`, `Header`, `group_id`, `sequence_sha256`, then the 21 columns in [contract.json](../../NT_V3_650M_TSRF_SW/config/contract.json) order. `row_index` starts at zero. Use the full header exactly as exported in the CSV (including CSV safety escaping when applicable). Rows follow input order. Each label is an adjudicated 0 or 1. Group identifiers and normalized sequence SHA-256 values must use the same normalization used by the historical inventory. |
| `history.tsv` | Exactly `split`, `group_id`, `sequence_sha256`. Allowed splits are `train`, `development` and `prior_holdout`. Training and previously examined holdout rows are required. Include every additional development/tuning batch that influenced the frozen method. Never publish private identifiers or sequences without permission. |
| Prediction | A sealed output directory containing `run_summary.json`, `inc_results.csv`, `input_annotations.tsv` and the original `probabilities.npz` plus its metadata. Keep the original source paths required by the manifest. Obtain the expected artifact manifest SHA-256 from the independent run receipt. |

Use the Linux release checkout and its Python environment. Set `input`, `truth` and `history` to the absolute paths of the three registered inputs. In a fresh protocol directory, create `registration.json` with seven descriptive strings. They are `evaluation_id`, `dataset_version`, `cohort_source`, `truth_source`, `history_source`, `group_definition` and `registration_reference`. Supply actual accession/version/time or repository references for the source fields. For a real external cohort, set `evidence_type` to `external_cohort`. For an engineering rehearsal, set it to `synthetic_method_check`. The following command runs in the release repository root; set `protocol_dir` to the directory containing that registration.

在发行源码根目录执行。先填写上述 7 个文字字段和 `evidence_type`，将 `input`、`truth`、`history`、`protocol_dir` 设为实际绝对路径。脚本从原文件计算摘要，使用独占创建保护已登记协议。

```bash
python - "$input" "$truth" "$history" "$protocol_dir" <<'PY'
import hashlib, json, sys
from pathlib import Path

def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

source, truth, history, folder = map(Path, sys.argv[1:])
config = Path("NT_V3_650M_TSRF_SW/config")
release = json.loads(Path("distribution/native_release.json").read_bytes())
plan = json.loads((folder / "registration.json").read_bytes())
plan.update(schema_version=1, release_tag=release["tag"], model_version=release["model_version"],
            input_sha256=digest(source), truth_sha256=digest(truth), history_sha256=digest(history),
            evaluator_sha256=digest(Path("provenance/evaluation/score.py")),
            config_sha256={name: digest(config / name) for name in ("contract.json", "thresholds.tsv", "assets.json")})
with (folder / "protocol.json").open("x", encoding="utf-8") as stream:
    json.dump(plan, stream, ensure_ascii=False, indent=2)
print(digest(folder / "protocol.json"))
PY
```

Deposit the printed protocol digest independently. After running the unchanged model on the registered input, set `result` to its published output directory, `protocol_digest` to the deposited digest and `run_manifest_digest` to the manifest SHA-256 from the Run receipt. Keep the original files read-only. Write the new result to a new file with an existing parent directory.

先独立保存协议摘要。按已冻结模型完成预测后，分别从登记记录和运行回执读取两个摘要，将 `result` 设为封存的结果目录。输出使用尚不存在的文件名。

```bash
python -B provenance/evaluation/score.py \
  --protocol "$protocol_dir/protocol.json" \
  --protocol-sha256 "$protocol_digest" \
  --truth "$truth" \
  --history "$history" \
  --result "$result" \
  --manifest-sha256 "$run_manifest_digest" \
  --output "$protocol_dir/metrics.json"
```

## Acceptance and interpretation / 验收与解读

The cohort must have at least two source groups. The evaluator rejects group overlap with any historical split, exact normalized-sequence overlap, duplicated evaluation sequences or IDs, mismatched record order or digests, missing truth and reordered label columns. Investigate a failure before inspecting metrics. If a correction changes the cohort, register a new version and retain the exclusion record. Exact-sequence matching does not test sequence similarity; document relatedness controls in the group policy.

输入或真值身份不符、已用队列与待测队列组 ID 或序列摘要重叠、待测队列内部序列重复、标签列或行序不同，都会导致失败。错误返回码为 2，目标指标文件只在所有检查和计算成功后发布。不同项目对近缘序列可能有不同定义，须在组的划分规则中预先说明，序列摘要只核对完全相同的规范化序列。

The original Stage 1 scores and 21 Stage 2 scores yield both `ct` and `u05` via the engine's frozen decision function. Both comparisons include equality. Every gate-rejected row retains its truth and 21 zero calls; its Stage 2 scores must be missing. Report counts, micro precision/recall/F1 pooled over all rows and labels, macro-F1 averaged over all 21 labels, and per-label support, precision, recall and F1. Undefined ratios use zero. The 95% micro-/macro-F1 intervals use 1,000 whole-group resamples with replacement, seed 20261123 and percentile endpoints 2.5 and 97.5. Both modes use the same draws. Report the number of groups, rows, gate rejections and support before interpreting a rare class.

两种阈值模式共用同一份固定概率和真值，不重新选阈值。第一层拒绝的记录保留在完整分母中，第二层概率为缺失，相应预测标签全零。指标文件记录组数、完整样本数、各类参考阳性数、逐类计数和指标、组 bootstrap 区间，以及输入、真值、模型、阈值、概率文件、脚本和运行清单的摘要。用同一协议和输入生成第二份新文件后可比较其内容。新队列的指标请附上登记引用与评价版本，另行解释其数据范围。
