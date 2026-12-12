# 输出字段与预测参数

[English](PACKAGE-TABLES.en.md) · [中文首页](../README.zh-CN.md)

rc2 在独立留出集上的成绩见模型卡的[整体性能](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/MODEL_CARD.zh-CN.md#aggregate)和[各类别结果](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/MODEL_CARD.zh-CN.md#per-label)。两种语言的发行版模型卡均对应这两张表。[包内中文原文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.zh-CN.md) · [包内英文原文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.en.md)

<a id="outputs"></a>

## 阅读本次运行的输出

在本次输出目录中查看 `run_summary.json` 的 `length_mode`。目录批处理先查 `runs.tsv`，按 `PASS` 行的 `output` 进入对应子目录。批次按文件计数。

| 模式 | 主表 | `inc_predictions.xlsx` 中的对应表 | 每行单位 |
|---|---|---|---|
| `direct` | `inc_results.csv` | `Inc_result` | 一条原始记录 |
| `weighted` | `sequence_results.csv` | `Sequence_results` | 一条原始记录，保留重复、未完成和跳过的行 |

`input.record_count` 统计原始记录。`prediction.record_count` 统计下列四张表各自的数据行，在加权模式下等于摘要顶层的 `fragment_count`。整条主表的同名列 `fragment_count` 是每条记录的计划片段数，不能相加代替摘要中的实际处理量。

工作簿按需生成。`Stage1`、`Stage2_probability`、`Inc_prediction`、`Inc_result` 与下列四个 CSV 一一对应。在直接模式下它们按原始记录排列，在加权模式下按实际送入分类器的片段排列。即使行数相同，也不能将片段表当作整条结果。大表可能有 `_2`、`_3` 等续表。

在 V2 或 V3 已完成判定的行中，`Inc Unclassified` 表示这条记录在模型支持的 21 个标签中没有命中，不能据此判定生物学上不存在相应复制子。模型不使用 FASTQ 质量值。RF 分数未经生物学置信概率校准。

| CSV 文件 | Excel 工作表 | V2、V3 已完成判定行的字段与含义 |
|---|---|---|
| `layer1_decisions.csv` | `Stage1` | `Length_bp` 是序列长度。`Stage1_Probability` 是第一层 RF 分数，`Stage1_threshold` 为 0.5，`Stage1_pred` 记录第一层门控判定。 |
| `layer2_probabilities.csv` | `Stage2_probability` | 第一层达到阈值时 `gate_pass` 为 1。每个 `probability__<label>` 列对应一个标签的第二层分数。门控拒绝时，21 个分数均为文本 `NA`。 |
| `inc_label_predictions.csv` | `Inc_prediction` | `threshold_mode` 指定逐类阈值 `ct` 或统一阈值 0.5（`u05`）。21 个标签列取 0 或 1。任一标签命中时 `Inc_classified` 为 1，`Inc_unclassified` 与其互补。`gate_pass` 和 `internal_status` 保留判定过程。两层判定都包含等于阈值的情况。 |
| `inc_results.csv` | `Inc_result` | `Result` 显示以分号分隔的标签，或显示 `Inc Unclassified`。`final_status` 为 `Inc_classified` 或 `Inc_unclassified`。`predicted_label_count` 为 0 时，`predicted_labels` 为空。结合 `gate_pass` 和 `internal_status` 可区分下面三种情况。 |

四张表均保留从 0 开始的评分单位行号 `row_index`、输入标识 `Header` 和科学状态 `Scientific_status`。原始序列预测的科学状态为 `NOT_ESTABLISHED`。Excel 按显示精度呈现分数。数值核对请使用保存的概率和冻结阈值。

下列记录来自 [rc2 冻结特征示例](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/NT_V3_650M_TSRF_SW/tests/fixtures/expected_output_rc2.json)。`Unclassified` 表示第一层拒绝，第二层没有分数。`Inc_no_call` 表示第二层已有有效分数，所有标签均低于各自阈值。`Inc_called` 表示至少一个标签达到阈值。

| Header | 模式 | gate_pass | internal_status | Result |
|---|---|---:|---|---|
| `test_frag_000000002` | `ct` | 0 | `Unclassified` | `Inc Unclassified` |
| `test_frag_000000001` | `u05` | 1 | `Inc_no_call` | `Inc Unclassified` |
| `test_frag_000000001` | `ct` | 1 | `Inc_called` | `IncFIA;IncFIB;IncFII` |

| 文件 | 应核对的字段 |
|---|---|
| `input_annotations.tsv` | 每个评分单位对应一行，以制表符分列。`row_index` 从 0 开始，`sequence_sha256` 记录规范化序列的 SHA-256，`length_bp` 为长度。200 至 10,000 bp（含两端）的 `length_domain` 为 `in_domain`，超出范围为 `out_of_domain`。按 `row_index` 关联同一次运行的评分表。 |
| `probabilities.npz` | N 取 `prediction.record_count`。`stage1` 为 float32 (N,)，`stage2` 为 float32 (N, 21)，`internal_status` 为长度 N 的 Unicode 数组。判定数组的类型取决于是否存在 `failed_rows`，见下表。 |
| `prediction.json` | `label_order`、`stage1_threshold`、`stage2_thresholds` 和 `threshold_mode` 确定列顺序和阈值。`counts`、`internal_counts`、`gate_counts` 分别统计最终调用、内部判定和门控结果。 |
| `run_summary.json` | `run_id` 标识本次运行。`execution_status=PASS` 表示计算完成。现场编码时记录 `status=PASS` 和 `scientific_equivalence=NOT_ESTABLISHED`。通过 `delivery.produced_formats` 和 `delivery.report_status` 核对本次实际产生的格式，通过 `input.sha256` 和 `outputs` 核对输入与产物摘要。 |

### 识别输出合同

读取结果自身的元数据。仅凭引擎版本号无法确定输出合同。

| 输出版本 | 字段含义与核验依据 |
|---|---|
| V1 | `Inc_classified` 表示第一层门控通过，即使没有标签命中也会出现。读取 0.3.0 的结果时显式声明 `--source-version v1`。显式迁移 V1 会保留原件并生成 V2。 |
| V2 | [已签发的 linux.19 合同](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.19/NT_V3_650M_TSRF_SW/config/output_contract.json) 按最终 21 个标签的判定分类。历史部分失败结果也沿用原合同摘要。 |
| V3 | 本源码新建的运行沿用 V2 的最终判定规则，并明确规定部分失败时的存储方式。下列每份导出文件都应连同配套的 `.metadata.json` 保存，并核对 `result_sha256`。 |

单独读取历史文件时，如果原本就没有配套元数据，调用 `load_output_metadata` 要明确指定 `source_version="v1"` 或 `source_version="v2"`，并提供相互匹配的 `prediction.json` 和 `run_summary.json`。已声明的元数据文件丢失或版本冲突时，核验停止。

### 阅读部分失败的结果

只有部分失败时，`prediction.json` 和配套元数据中才有 `failed_rows`。行号从 0 开始，严格递增且小于 N。成功行的判定仍为 0 或 1。失败行标记 `internal_status=failed`，缺失数值在 NPZ 中为 `NaN`，在 CSV/XLSX 中为 `NA`。全部失败时不发布预测结果。

| 情况 | 如何读这一行 |
|---|---|
| 第一层正常拒绝 | 门控为 0，第二层分数缺失，21 个标签均为 0。这一行已完成判定。 |
| 第一层计算失败 | 两层分数、门控、所有标签判定和两个外部分类标志均缺失。 |
| 第二层计算失败 | 保留已观测的第一层分数和门控值 1。第二层分数、所有标签判定和两个外部分类标志均缺失。 |

复算使用已保存的记录，不重新运行模型。外部来源暂不可用且内部材料齐备时，可显式选择 `--restricted`。回执标记 `scope=restricted` 和 `external_source=unverified`，表示受限复算、外部来源未核验。结果一致的结论仅适用于现有记录。

<!-- sidecars:start -->

本源码对应的引擎 `0.5.0rc2.post21` 新建运行使用输出 schema 3。读取已有结果时，核对 `output_schema_version`、`classification_policy_id` 和 `output_contract_sha256`。`metadata_schema_version=1` 表示元数据文件自身的格式。

| 结果文件 | 导出时生成的元数据文件 |
|---|---|
| `layer1_decisions.csv` | `layer1_decisions.csv.metadata.json` |
| `layer2_probabilities.csv` | `layer2_probabilities.csv.metadata.json` |
| `inc_label_predictions.csv` | `inc_label_predictions.csv.metadata.json` |
| `inc_results.csv` | `inc_results.csv.metadata.json` |
| `inc_predictions.xlsx` | `inc_predictions.xlsx.metadata.json` |
| `probabilities.npz` | `probabilities.npz.metadata.json` |

`input_annotations.tsv` 的 SHA-256 记录在 `artifact_manifest.json`。核对摘要后，按同一次运行中从 0 开始的 `row_index` 连接上述四张 CSV。加权模式按送入评分的片段编号，包括失败行。工作簿发布成功时才有 XLSX 元数据文件。

| NPZ 判定数组 | 全部评分完成 | 部分评分失败 |
|---|---|---|
| `gate` | `bool (N,)` | `float32 (N,)` |
| `labels` | `uint8 (N,21)` | `float32 (N,21)` |
| `external_unclassified` | `bool (N,)` | `float32 (N,)` |
| `external_classified` | `bool (N,)` | `float32 (N,)` |

<!-- sidecars:end -->

### 加权模式下的 42 列整条主表

历史 39 列主表没有以下三个支持字段。先查原表头和 `aggregation.json`。仅凭输出合同版本无法确定主表列数。

`sequence_results.csv` 与工作簿的 `Sequence_results` 按原始行排列。前 39 列顺序不变。全长判定完成且没有命中时，`predicted_label_count` 为 0。跳过或未完成时为 `NA`。只有通过分片一级判定且达到相应标签阈值的片段才能提供支持。以下两列标签按模型顺序去重，以分号分隔，均不增加命中数。

| 追加列 | 含义 |
|---|---|
| `candidate_labels` | 已完成全长判定的记录中，仅获片段支持的标签。空白表示没有，`NA` 表示全长未判定。 |
| `incomplete_fragment_labels` | 只在 `incomplete` 行报告已知支持。没有可列出的标签时写 `NA`，其他状态留空。 |
| `fragment_support_reason` | `full_length_gate_rejected` 表示全长一级未通过，`below_full_length_label_threshold` 表示候选未达全长标签阈值，`full_length_incomplete` 表示判定未完成，`below_minimum_length` 表示跳过。 |

查看 `unscoreable_reason` 和 `failed_fragment_id` 可定位缺失原因。用 `lineage --row` 查询从 0 开始的原始行，展开分片可见实际参评行号。重复记录指向代表行。

**核对加权模式的行数。** 在 `run_summary.json` 的 `weighted.counts` 中，`record_count = predicted_records + incomplete + skipped_below_minimum`。例如 5 条原始记录中，3 条完成、1 条未完成、1 条跳过。若其中有 1 条重复，`duplicates` 为 1，总数仍为 5。`fragment_scores.tsv` 按原始记录展开片段明细，包括重复记录，行数不能代替 `fragment_count`。

完成率的分母为 5。统计已完成记录中的命中比例时，分母为 3，包含一级未通过和其他零命中。分母为零时比例记为 `NA`。独立评价要另核对每个标签的真值资格，未知参考不能算阴性。整个输入返回 `SKIPPED_NO_PREDICTABLE_FRAGMENTS` 时只看跳过原因，不会生成结果主表。

<a id="install"></a>

## 安装命令

可[安装启动器](../README.zh-CN.md#native-archive)，也可[安装到已有的兼容 Conda 环境](../README.zh-CN.md#conda-install)。[原版 rc2 安装表](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/history/v0.5.0rc2/install.zh-CN.md)。

<a id="options"></a>

## 常用预测参数

[完整 CLI 参考](guides/v0.5.0rc2-linux.20/cli.md) · [发行包原表](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/usage.md?plain=1#L44)

每行是 `incfinder predict` 的一个输入或选项。左列保留命令行拼写，右列说明用途，有默认值时一并给出。`--threads` 数编码线程，`--jobs` 数随机森林任务，`--batch-size` 数每批记录，三者控制不同环节。

| 参数 | 含义与默认值 |
|---|---|
| 位置输入或 `-i / --i / --input` | 输入一个文件，可用 gzip 压缩。位置参数和具名参数二选一。 |
| `-o / --o / --output` | 选择尚不存在的结果目录。 |
| `--model-dir` | 包含 `ntv3/` 和 `rf/` 的模型目录。 |
| `--device` | 默认 `cpu`。安装相应 GPU 依赖后可显式选择 `cuda`。原参数表记录的是 CPU 验证。 |
| `--threads` | 编码使用的线程数，默认 4。 |
| `--jobs` | 随机森林的任务数，默认 1。 |
| `--batch-size` | 每批送入编码器的记录数，默认 1。 |
| `--threshold-mode` | 默认 `ct`，也可选择 `u05`。使用发行版阈值。 |
| `--features-dir` | 已有 `features.npy` 和配套的 `features.json` 的目录。输入 ID、顺序、格式、序列摘要和模型合同均须匹配。 |
| `--max-length` | 长度上限，默认 10000 bp，超长记录不会被静默截断。 |
| `--allow-out-of-domain` | 显式接受超出训练长度范围的外推，该范围的效果仍待验证。 |
| `--parent-run-id` | 可选，关联同一记录目录中已结束的运行。 |
| `--dry-run` | 预检输入、模型资产与输出路径。 |
| `--output-formats` | 默认 `csv,npz,xlsx`，也可选 `csv,npz`。 |
| `--resume-run-id` | 用已封存计算的 Run ID 重试报告。 |

## V2 / 0.4.0 历史表格

[公开历史索引](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/history/README.zh-CN.md#v2-0-4-0)

<a id="conditions"></a>

- [V2 的输出状态](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#conditions)

<a id="calls"></a>

- [V2 的 11 条测试记录](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#calls)

<a id="platforms"></a>

- [V2 的平台对照](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#platforms)

<a id="checks"></a>

- [V2 的发行验收](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#checks)

<a id="files"></a>

- [五个冻结测试文件](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#files)

<a id="arrays"></a>

- [11 条测试记录对应的数组](https://github.com/chrisjack007/IncFinder_showcase/blob/c1c400fa455596fb23ea9552b98949e47033e947/docs/PACKAGE-TABLES.zh-CN.md#arrays)
