# 输出字段与预测参数

[English](PACKAGE-TABLES.en.md) · [中文首页](../README.zh-CN.md)

rc2 在独立留出集上的成绩见模型卡的[整体性能](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/MODEL_CARD.zh-CN.md#aggregate)和[各类别结果](https://github.com/chrisjack007/IncFinder_showcase/blob/2a6ae755ec58066bcb10aa05e2799a6fb32fdd01/docs/MODEL_CARD.zh-CN.md#per-label)。两种语言的发行版模型卡均对应这两张表。[包内中文原文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.zh-CN.md) · [包内英文原文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/docs/MODEL_CARD.en.md)

<a id="outputs"></a>

## 阅读本次运行的输出

## 一次运行产生哪些文件

先从本次摘要末尾进入结果目录，保存运行编号。直接模式与加权模式都先读 `sequence_results.csv`。用 WPS 或 Excel 查看时优先打开 `inc_predictions.xlsx` 的 `Sequence_results`，首行和前两列冻结。CSV 以 UTF-8 编码，导入时将标识列指定为文本，避免前导零丢失。请将个人标注另存，修改原表会使校验失败。

| 所在位置 | 生成阶段和输入 | 内容及用途 |
|---|---|---|
| `sequence_results.csv` | 从输入顺序和评分结果生成 | 一条原始记录一行，含重复、跳过和未完成记录。先看第 3 列模式和第 6 列状态，再看命中数。 |
| `inc_predictions.xlsx` | 报告阶段读取主表和四张评分表 | 第一页对应主表，后四页对应评分表。续页按工作表名追加编号。选择 `--output-formats csv,npz` 时没有工作簿。 |
| `scoring/` | 评分阶段读取特征 | 四张 CSV。直接模式一行对应一条评分记录，加权模式一行对应实际参评片段。用评分行号关联四表。 |
| `details/01_input/` | 输入检查与准备 | `input_annotations.tsv` 记录参与计算的标识和摘要。加权时 `prepared/records.tsv` 对应原始行，`fragments.tsv` 记录片段坐标，`fragments.fasta` 是实际评分输入，`prepare.json` 记录准备参数。 |
| `details/02_features/` | 编码阶段读取评分输入 | 内部生成的 `features.npy` 为特征矩阵，`features.json` 记录顺序及校验信息，`encoder_hardware.json` 记录设备。外部特征按清单引用。 |
| `details/03_prediction/` | 评分阶段读取特征矩阵 | `probabilities.npz` 保存数组，`prediction.json` 记录列顺序、表头、计数和处理状态。恢复时可能另有 `recovery.json`。 |
| `details/04_aggregation/` | 加权汇总读取片段表和评分文件 | `fragment_scores.tsv` 对应片段，`aggregation.json` 记录方法、数量及摘要。直接模式无需这一阶段。 |
| `details/05_report/` | 从结果表生成工作簿 | `report_environment.json` 记录报告所用软件版本，排查 Excel 差异时查看。 |
| `details/06_logs/` | 各阶段运行时写入 | `embedding.log`、`rf.log`、`report.log` 分别记录编码、评分、报告。只查实际执行的阶段。 |
| `details/07_provenance/` | 完成时整理本次结果 | `run_summary.json` 汇总输入、状态、路径和运行编号。按 `result_paths` 定位产物。用 `artifact_manifest.json` 和 `artifact_manifest.sha256` 对照独立记录。各表的 `*.metadata.json` 说明格式和内容摘要。 |
| 工作目录的 `run-records/<run_id>/` | 创建任务后持续更新 | `run.json`、`run.sqlite3` 保存请求、进度及状态。按需保留 `encoding_request.json`、`checkpoints/` 中的索引和数据块，以及 `computation/` 中的独立计算摘要与清单。回查或恢复时请保留。 |

阶段目录回答文件在哪里产生。`status` 列说明一条原始记录是否完成。定位问题时，先在主表按 `status` 筛选，再用 `row_index` 回查，避免在多个文件夹重复保存同一记录。

新计算各有自己的目录和编号。指定 `--output output/native` 时，程序只检查该目录。校验成功后选 `1` 沿用原编号，选 `2` 另存到带后缀的新目录并得到新编号，选 `q` 取消。重算后按终端显示的实际目录查找。省略 `--output` 每次创建新目录。后台遇到已存在的匹配结果时，须预先指定 `--if-exists reuse` 或 `--if-exists rerun`，否则停止。

目录批处理先查 `runs.tsv`，按 `PASS` 行的 `output` 进入对应子目录。批次按文件计数。

| 模式 | 主表 | `inc_predictions.xlsx` 中的对应表 | 每行单位 |
|---|---|---|---|
| `direct` | `sequence_results.csv` | `Sequence_results` | 一条原始记录 |
| `weighted` | `sequence_results.csv` | `Sequence_results` | 一条原始记录，保留重复、未完成和跳过的行 |

`input.record_count` 统计原始记录。`prediction.record_count` 统计下列四张表各自的数据行，在加权模式下等于摘要顶层的 `fragment_count`。整条主表的同名列 `fragment_count` 是每条记录的计划片段数，不能相加代替摘要中的实际处理量。

工作簿按需生成。`Stage1`、`Stage2_probability`、`Inc_prediction`、`Inc_result` 与下列四个 CSV 一一对应。在直接模式下它们按原始记录排列，在加权模式下按实际送入分类器的片段排列。即使行数相同，也不能将片段表当作整条结果。大表可能有 `_2`、`_3` 等续表。

在 V2、V3 或 V4 已完成判定的行中，`Inc Unclassified` 表示这条记录在模型支持的 21 个标签中没有命中，不能据此判定生物学上不存在相应复制子。模型不使用 FASTQ 质量值。RF 分数未经生物学置信概率校准。

| CSV 文件 | Excel 工作表 | V2、V3 或 V4 已完成判定行的字段与含义 |
|---|---|---|
| `layer1_decisions.csv` | `Stage1` | `Length_bp` 是序列长度。`Stage1_Probability` 是第一层 RF 分数，`Stage1_threshold` 为 0.5，`Stage1_pred` 记录第一层门控判定。 |
| `layer2_probabilities.csv` | `Stage2_probability` | 第一层达到阈值时 `gate_pass` 为 1。每个 `probability__<label>` 列对应一个标签的第二层分数。门控拒绝时，21 个分数均为文本 `NA`。 |
| `inc_label_predictions.csv` | `Inc_prediction` | `threshold_mode` 指定逐类阈值 `ct` 或统一阈值 0.5（`u05`）。21 个标签列取 0 或 1。任一标签命中时 `Inc_classified` 为 1，`Inc_unclassified` 与其互补。`gate_pass` 和 `internal_status` 保留判定过程。两层判定都包含等于阈值的情况。 |
| `inc_results.csv` | `Inc_result` | `Result` 显示以分号分隔的标签，或显示 `Inc Unclassified`。`final_status` 为 `Inc_classified` 或 `Inc_unclassified`。`predicted_label_count` 为 0 时，`predicted_labels` 为空。结合 `gate_pass` 和 `internal_status` 可区分下面三种情况。 |

四张评分表位于 `scoring/`，均保留从 0 开始的评分行号 `row_index` 和输入标识 `Header`。Excel 按显示精度呈现分数。精确数值核对请使用保存的数组。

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
| `run_summary.json` | `run_id` 标识本次运行。`execution_status=PASS` 表示计算完成。结合主表的 `status` 判断每行是否完成。 |

### 识别输出合同

读取结果自身的元数据。仅凭引擎版本号无法确定输出合同。

| 输出版本 | 字段含义与核验依据 |
|---|---|
| V1 | `Inc_classified` 表示第一层门控通过，即使没有标签命中也会出现。读取 0.3.0 的结果时显式声明 `--source-version v1`。显式迁移 V1 会保留原件并生成 V2。 |
| V2 | [已签发的 linux.19 合同](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.19/NT_V3_650M_TSRF_SW/config/output_contract.json) 按最终 21 个标签的判定分类。历史部分失败结果也沿用原合同摘要。 |
| V3 | 沿用 V2 的最终判定，并约定部分失败的存储方式。导出时核对配套元数据中的 `result_sha256`。 |
| V4 | 两种模式都写主表，`length_mode` 标明模式。按分阶段目录读取数据，旧版仍按原合同读取。 |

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

本源码对应的引擎 `0.5.0rc2.post21` 新建运行使用输出 schema 4。读取已有结果时，核对 `output_schema_version`、`classification_policy_id` 和 `output_contract_sha256`。`metadata_schema_version=1` 表示元数据文件自身的格式。

| 结果文件 | 导出时生成的元数据文件 |
|---|---|
| `scoring/layer1_decisions.csv` | `details/07_provenance/layer1_decisions.csv.metadata.json` |
| `scoring/layer2_probabilities.csv` | `details/07_provenance/layer2_probabilities.csv.metadata.json` |
| `scoring/inc_label_predictions.csv` | `details/07_provenance/inc_label_predictions.csv.metadata.json` |
| `scoring/inc_results.csv` | `details/07_provenance/inc_results.csv.metadata.json` |
| `inc_predictions.xlsx` | `details/07_provenance/inc_predictions.xlsx.metadata.json` |
| `details/03_prediction/probabilities.npz` | `details/07_provenance/probabilities.npz.metadata.json` |

`details/01_input/input_annotations.tsv` 的 SHA-256 记录在 `details/07_provenance/artifact_manifest.json`。核对摘要后，按同一次运行中从 0 开始的 `row_index` 连接上述四张 CSV。加权模式按送入评分的片段编号，包括失败行。工作簿发布成功时才有 XLSX 元数据文件。

| NPZ 判定数组 | 全部评分完成 | 部分评分失败 |
|---|---|---|
| `gate` | `bool (N,)` | `float32 (N,)` |
| `labels` | `uint8 (N,21)` | `float32 (N,21)` |
| `external_unclassified` | `bool (N,)` | `float32 (N,)` |
| `external_classified` | `bool (N,)` | `float32 (N,)` |

<!-- sidecars:end -->

### 如何读同一套 42 列主表

| 列 | 含义与读法 |
|---|---|
| 1–5 | `row_index` 从 0 开始，按输入顺序定位。随后是记录标识 `record_id`、运行模式 `length_mode`、标题 `header` 和长度 `length_bp`。不同文件合并时还要保留运行编号。 |
| 6–7 | `status` 标记已完成 `predicted`、沿用代表记录的 `predicted_duplicate`、过短跳过 `skipped_below_minimum` 或未完成 `incomplete`。用 `representative_id` 找到代表记录。 |
| 8–10 | 加权模式中的 `fragment_count` 为计划片段数，`scored_length_ratio` 对应计分长度占比，`stage1_weighted` 是加权一级分数。直接模式这三列填 `NA`。 |
| 11–14 | `gate_pass` 记录一级判定，`result` 是显示结果，`final_status` 是对外类别状态，`internal_status` 说明内部判定。先确认第 6 列是否完成。 |
| 15–16 | `predicted_label_count` 是命中数，`predicted_labels` 为相应标签。完成且没有命中时为 0，未完成或跳过时为 `NA`。 |
| 17–37 | 按 `prediction.json` 的 `label_order` 排列的 21 列加权分数。直接模式填 `NA`，直接评分见 `scoring/`。 |
| 38–39 | `unscoreable_reason` 解释缺失原因，`failed_fragment_id` 标出失败片段。 |
| 40–42 | `candidate_labels`、`incomplete_fragment_labels`、`fragment_support_reason` 是加权模式的补充信息，直接模式填 `NA`。三列都不改变已报告的命中数。 |

V4 固定表头如下，Excel 续表也使用同一行。

```text
row_index,record_id,length_mode,header,length_bp,status,representative_id,fragment_count,scored_length_ratio,stage1_weighted,gate_pass,result,final_status,internal_status,predicted_label_count,predicted_labels,Inc18,IncC,IncFIA,IncFIB,IncFIC,IncFII,IncHI1,IncHI2,IncI,IncK,IncL,IncN,IncP,IncQ,IncR,IncU,IncX1,IncX3,IncX_other,IncY,Inc_other,unscoreable_reason,failed_fragment_id,candidate_labels,incomplete_fragment_labels,fragment_support_reason
```

历史 39 列主表没有以下三个支持字段。先查原表头和 `aggregation.json`。仅凭输出合同版本无法确定主表列数。

加权模式下，只有有效片段可提供支持。以下两列标签按模型顺序去重，以分号分隔，均不增加命中数。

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
| 位置输入或 `-i / --i / --input` | 输入单个文件或目录，支持 gzip 压缩。位置参数和具名参数二选一。 |
| `-o / --o / --output` | 只检查指定目录，省略时每次新建。 |
| `--if-exists` | 一致时 `reuse` 沿用，`rerun` 另存。无人值守且未指定时遇到已有结果就停止。 |
| `--summary`、`--json` | 显式输出摘要或单个 JSON 对象。默认按标准输出是否连接终端选择。 |
| `--model-dir` | 包含 `ntv3/` 和 `rf/` 的模型目录。 |
| `--device` | `incfinder predict` 默认 `cuda`，可显式指定 `cpu`。 |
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

<a id="run-files"></a>

## 从一次运行找到全部记录

初次公开安装先准备 release/。私人预置另有 reference/、cache-paths.txt 和核对清单。已用目录可能已有 env/、inputs/、output/ 和 run-records/。固定用同一深度比较目录。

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

setup 建空输出和记录目录。再次核验成功沿用环境。check 每次另存自检，example 存官方编号，inputs 只准备练习，predict 选择或另建一次运行。两条 tutorial 选择记录独立更新。以交互摘要或 JSON 的 output_directory 为准，省略输出时在工作区 output 下另生 run-<id>。工作区由 INCFINDER_HOME 指定，默认 ~/IncFinder。原始输入可在外部，模型也可由 INCFINDER_MODEL_DIR 指向外部。教程将 INCFINDER_RUN_DIR 指向 run-records。只保存输出不能替代这些依赖。

按主表上级目录进入 details/07_provenance/run_summary.json，从 run_id 找到独立目录。run.json 记录请求、来源、状态及 publication，run.sqlite3 保存过程。按需保留 encoding_request.json、checkpoints/checkpoints.sqlite3、*.f32le 和 computation/ 下的运行摘要、清单及摘要文件。核对输入、安装、主表与外部 publication.artifact_manifest_sha256，再读取结果。目录内清单只能自证一致。移动会影响路径引用，改表后不可复用。浏览副本可调列宽，原件不回存。

下表路径相对 details/。prepared 与 04 仅用于 weighted。只用外部特征时查其原位置。工作簿可选，报告恢复把工作簿、元数据、报告环境和 report_receipt.json 放进独立新目录。恢复、日志和部分元数据以本次清单为准。

### 分阶段文件索引

| 路径 | 格式 | 阶段 | 上游 | 内容 | 作用 | 下游 | 查看时机 | 保留 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `01_input/input_annotations.tsv` | TSV | 导入 | input | 标题与行序 | 追溯标识 | lineage | 同名 | 随整组留存 |
| `01_input/prepared/records.tsv` | TSV | 分片 | input | 代表记录 | 定位重复 | aggregation | 重复 | 随整组留存 |
| `01_input/prepared/fragments.tsv` | TSV | 分片 | records.tsv | 边界与片段编号 | 关联评分 | fragment_scores.tsv | 片段计数 | 随整组留存 |
| `01_input/prepared/fragments.fasta` | FASTA | 分片 | input | 实际送评片段 | 核对实际输入 | features | 输入差异 | 随整组留存 |
| `01_input/prepared/prepare.json` | JSON | 分片 | prepared/* | 准备摘要 | 核验分片 | aggregation | 重放 | 随整组留存 |
| `02_features/features.npy` | NPY | 编码 | input | 数值矩阵 | 保留编码 | RF | 复算 | 随整组留存 |
| `02_features/features.json` | JSON | 编码 | features.npy | 形状与摘要 | 核对矩阵 | RF | 来源 | 随整组留存 |
| `02_features/encoder_hardware.json` | JSON | 编码 | encoder | 设备记录 | 确认实际设备 | run_summary | 资源审阅 | 随整组留存 |
| `03_prediction/prediction.json` | JSON | 评分 | RF | 标签顺序与计数 | 解释各列 | scoring | 核列 | 随整组留存 |
| `03_prediction/probabilities.npz` | NPZ | 评分 | RF | 原始数组 | 核对数值 | recompute | 复算 | 随整组留存 |
| `03_prediction/recovery.json` | JSON | 恢复 | recovery | 恢复来源 | 核验恢复 | review | 恢复时 | 随整组留存 |
| `04_aggregation/fragment_scores.tsv` | TSV | 汇总 | scoring | 展开记录及片段 | 查片段 | sequence_results | 行数差异 | 随整组留存 |
| `04_aggregation/aggregation.json` | JSON | 汇总 | fragment_scores.tsv | 方法及计数 | 复核整条状态 | run_summary | 未完成 | 随整组留存 |
| `05_report/report_environment.json` | JSON | 报告 | reporter | 依赖版本 | 比较报告环境 | review | 导出 | 随整组留存 |
| `06_logs/embedding.log` | LOG | 编码 | encoder | 进程消息 | 定位设备错误 | support | 编码异常 | 随整组留存 |
| `06_logs/rf.log` | LOG | 评分 | RF | 进程消息 | 定位评分错误 | support | 评分异常 | 随整组留存 |
| `06_logs/report.log` | LOG | 报告 | reporter | 进程消息 | 定位交付错误 | support | 工作簿缺失 | 随整组留存 |
| `07_provenance/run_summary.json` | JSON | 交付 | all stages | 时间、输入、产物 | 确认运行 | results | 每次 | 随整组留存 |
| `07_provenance/artifact_manifest.json` | JSON | 封存 | artifacts | 成员与摘要 | 核验整组 | results | 核验 | 随整组留存 |
| `07_provenance/artifact_manifest.sha256` | SHA256 | 封存 | artifact_manifest.json | 清单摘要 | 发现损坏 | results | 与独立记录比对 | 随整组留存 |
| `07_provenance/layer1_decisions.csv.metadata.json` | JSON | 封存 | layer1_decisions.csv | 成员摘要与格式 | 绑定原件 | results | 单文件核对 | 随整组留存 |
| `07_provenance/layer2_probabilities.csv.metadata.json` | JSON | 封存 | layer2_probabilities.csv | 成员摘要与格式 | 绑定原件 | results | 单文件核对 | 随整组留存 |
| `07_provenance/inc_label_predictions.csv.metadata.json` | JSON | 封存 | inc_label_predictions.csv | 成员摘要与格式 | 绑定原件 | results | 单文件核对 | 随整组留存 |
| `07_provenance/inc_results.csv.metadata.json` | JSON | 封存 | inc_results.csv | 成员摘要与格式 | 绑定原件 | results | 单文件核对 | 随整组留存 |
| `07_provenance/probabilities.npz.metadata.json` | JSON | 封存 | probabilities.npz | 成员摘要与格式 | 绑定原件 | results | 单文件核对 | 随整组留存 |
| `07_provenance/inc_predictions.xlsx.metadata.json` | JSON | 封存 | inc_predictions.xlsx | 成员摘要与格式 | 绑定原件 | results | 单文件核对 | 随整组留存 |


<a id="dictionary"></a>

## 主表逐列字典

D 表示 direct，W 表示 weighted。类型描述有效值，NA 表示无可用值，空白按各列解释。官方 direct 示例第 2 行 gate_pass=0，命中数为 0，列表空白，片段数为 NA。第 1 行 gate_pass=1，命中数为 3。固定加权练习 4 条原记录对应 3 个实际评分片段。完成 2 条含 1 条重复，另有 1 条过短和 1 条不完整。

| 序 | 字段 | 含义 | 类型 | 单位 | 来源 | 值 | 缺失 | 模式 | 查看时机 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `row_index` | 原始序号 | int | row | input | 0… | 必有 | D / W | 定位 |
| 2 | `record_id` | 原始标识 | text | ID | input | ID | 必有 | D / W | 检索 |
| 3 | `length_mode` | 运行模式 | enum | — | request | direct / weighted | 必有 | D / W | 先看 |
| 4 | `header` | 原始标题 | text | — | input | text | 按原文 | D / W | 核名 |
| 5 | `length_bp` | 原始长度 | int | bp | input | ≥0 | 必有 | D / W | 核长 |
| 6 | `status` | 原始行状态 | enum | — | producer | predicted / predicted_duplicate / incomplete / skipped_below_minimum | 必有 | D / W | 先看 |
| 7 | `representative_id` | 代表标识 | text | ID | input / prepared | ID | 无重复时自身 | D / W | 重复 |
| 8 | `fragment_count` | 计划片段数 | int | 片段 | prepared | ≥0 | D=NA | W | 核计数 |
| 9 | `scored_length_ratio` | 计分长度占比 | float | ratio | aggregation | 0…1 | D / 无可用值 | W | 核覆盖 |
| 10 | `stage1_weighted` | 一级加权分 | float | score | aggregation | 0…1 | D / 未完成 | W | 核分数 |
| 11 | `gate_pass` | 一级通过 | int | flag | Stage1 / aggregation | 0 / 1 | 无判定 | D / W | 核状态 |
| 12 | `result` | 显示结果 | text | — | Inc_result / aggregation | 标签或未分类 | 无判定 | D / W | 读结果 |
| 13 | `final_status` | 对外状态 | enum | — | Inc_result / aggregation | Inc_classified / Inc_unclassified | 无判定 | D / W | 汇总 |
| 14 | `internal_status` | 内部状态 | enum | — | Inc_result / aggregation | Unclassified / Inc_no_call / Inc_called / failed | 依失败类型 | D / W | 排障 |
| 15 | `predicted_label_count` | 命中数 | int | 个 | Inc_result / aggregation | 0…21 | 无判定 | D / W | 计数 |
| 16 | `predicted_labels` | 命中列表 | text | 标签 | Inc_result / aggregation | 分号分隔 | 未命中留空，无判定 NA | D / W | 查标签 |
| 17 | `Inc18` | Inc18 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 18 | `IncC` | IncC 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 19 | `IncFIA` | IncFIA 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 20 | `IncFIB` | IncFIB 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 21 | `IncFIC` | IncFIC 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 22 | `IncFII` | IncFII 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 23 | `IncHI1` | IncHI1 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 24 | `IncHI2` | IncHI2 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 25 | `IncI` | IncI 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 26 | `IncK` | IncK 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 27 | `IncL` | IncL 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 28 | `IncN` | IncN 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 29 | `IncP` | IncP 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 30 | `IncQ` | IncQ 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 31 | `IncR` | IncR 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 32 | `IncU` | IncU 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 33 | `IncX1` | IncX1 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 34 | `IncX3` | IncX3 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 35 | `IncX_other` | IncX_other 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 36 | `IncY` | IncY 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 37 | `Inc_other` | Inc_other 全长加权分 | float | score | aggregation | 0…1 | D / 无全长判定 | W | 核分数，非命中标志 |
| 38 | `unscoreable_reason` | 无法计分原因 | text | — | producer | 原因代码 | 无异常留空 | D / W | 排障 |
| 39 | `failed_fragment_id` | 失败片段号 | text | ID | aggregation | 片段标识 | D=NA，未失败无值 | W | 排障 |
| 40 | `candidate_labels` | 候选标签 | text | 标签 | aggregation | 分号分隔 | D、未判定 NA，无候选留空 | W | 看片段 |
| 41 | `incomplete_fragment_labels` | 未完成片段支持 | text | 标签 | aggregation | 分号分隔 | D 或无可列支持 NA，其他状态留空 | W | 未完成 |
| 42 | `fragment_support_reason` | 支持原因 | text | — | aggregation | 原因代码 | D=NA，无原因留空 | W | 解释 |


四表用同一运行的 row_index 和 Header 对齐。direct 按输入，weighted 按实际评分片段。先用 representative_id 找代表记录，再查 prepared/fragments.tsv、fragment_scores.tsv 或 lineage。切勿直接拿原始行号关联片段。每页最多 1,048,575 条数据，续页在表名后加 _2、_3，按顺序去掉重复表头后逐格比较。选择 csv,npz 时无工作簿，先看 delivery 再判断有无报告错误。

### 评分表逐列对照

| 文件 | 字段 | 来源 | 含义 |
| --- | --- | --- | --- |
| layer1_decisions.csv | row_index | input / prepared | 评分行，从 0 开始 |
| layer1_decisions.csv | Header | input / prepared | 评分标题 |
| layer1_decisions.csv | Length_bp | Stage1 | 长度 bp |
| layer1_decisions.csv | Stage1_Probability | Stage1 | 一级分数 |
| layer1_decisions.csv | Stage1_threshold | Stage1 | 一级阈值 |
| layer1_decisions.csv | Stage1_pred | Stage1 | 一级决定 |
| layer2_probabilities.csv | row_index | input / prepared | 评分行，从 0 开始 |
| layer2_probabilities.csv | Header | input / prepared | 评分标题 |
| layer2_probabilities.csv | gate_pass | Stage1 | 一级通过标志 |
| layer2_probabilities.csv | probability__Inc18 | Stage2 | Inc18 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncC | Stage2 | IncC 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncFIA | Stage2 | IncFIA 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncFIB | Stage2 | IncFIB 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncFIC | Stage2 | IncFIC 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncFII | Stage2 | IncFII 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncHI1 | Stage2 | IncHI1 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncHI2 | Stage2 | IncHI2 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncI | Stage2 | IncI 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncK | Stage2 | IncK 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncL | Stage2 | IncL 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncN | Stage2 | IncN 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncP | Stage2 | IncP 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncQ | Stage2 | IncQ 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncR | Stage2 | IncR 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncU | Stage2 | IncU 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncX1 | Stage2 | IncX1 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncX3 | Stage2 | IncX3 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncX_other | Stage2 | IncX_other 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__IncY | Stage2 | IncY 二级分数，未过门为 NA |
| layer2_probabilities.csv | probability__Inc_other | Stage2 | Inc_other 二级分数，未过门为 NA |
| inc_label_predictions.csv | row_index | input / prepared | 评分行，从 0 开始 |
| inc_label_predictions.csv | Header | input / prepared | 评分标题 |
| inc_label_predictions.csv | Inc_unclassified | Stage1 + Stage2 | 未分类标志 |
| inc_label_predictions.csv | Inc_classified | Stage1 + Stage2 | 已分类标志 |
| inc_label_predictions.csv | threshold_mode | Stage1 + Stage2 | 阈值模式 ct / u05 |
| inc_label_predictions.csv | Inc18 | Stage1 + Stage2 | Inc18 命中标志 |
| inc_label_predictions.csv | IncC | Stage1 + Stage2 | IncC 命中标志 |
| inc_label_predictions.csv | IncFIA | Stage1 + Stage2 | IncFIA 命中标志 |
| inc_label_predictions.csv | IncFIB | Stage1 + Stage2 | IncFIB 命中标志 |
| inc_label_predictions.csv | IncFIC | Stage1 + Stage2 | IncFIC 命中标志 |
| inc_label_predictions.csv | IncFII | Stage1 + Stage2 | IncFII 命中标志 |
| inc_label_predictions.csv | IncHI1 | Stage1 + Stage2 | IncHI1 命中标志 |
| inc_label_predictions.csv | IncHI2 | Stage1 + Stage2 | IncHI2 命中标志 |
| inc_label_predictions.csv | IncI | Stage1 + Stage2 | IncI 命中标志 |
| inc_label_predictions.csv | IncK | Stage1 + Stage2 | IncK 命中标志 |
| inc_label_predictions.csv | IncL | Stage1 + Stage2 | IncL 命中标志 |
| inc_label_predictions.csv | IncN | Stage1 + Stage2 | IncN 命中标志 |
| inc_label_predictions.csv | IncP | Stage1 + Stage2 | IncP 命中标志 |
| inc_label_predictions.csv | IncQ | Stage1 + Stage2 | IncQ 命中标志 |
| inc_label_predictions.csv | IncR | Stage1 + Stage2 | IncR 命中标志 |
| inc_label_predictions.csv | IncU | Stage1 + Stage2 | IncU 命中标志 |
| inc_label_predictions.csv | IncX1 | Stage1 + Stage2 | IncX1 命中标志 |
| inc_label_predictions.csv | IncX3 | Stage1 + Stage2 | IncX3 命中标志 |
| inc_label_predictions.csv | IncX_other | Stage1 + Stage2 | IncX_other 命中标志 |
| inc_label_predictions.csv | IncY | Stage1 + Stage2 | IncY 命中标志 |
| inc_label_predictions.csv | Inc_other | Stage1 + Stage2 | Inc_other 命中标志 |
| inc_label_predictions.csv | gate_pass | Stage1 | 一级通过标志 |
| inc_label_predictions.csv | internal_status | Stage1 + Stage2 | 内部状态 |
| inc_results.csv | row_index | input / prepared | 评分行，从 0 开始 |
| inc_results.csv | Header | input / prepared | 评分标题 |
| inc_results.csv | Result | Inc_prediction | 显示结果 |
| inc_results.csv | final_status | Inc_prediction | 对外状态 |
| inc_results.csv | predicted_label_count | Inc_prediction | 命中数 |
| inc_results.csv | predicted_labels | Inc_prediction | 标签列表 |
| inc_results.csv | gate_pass | Stage1 | 一级通过标志 |
| inc_results.csv | internal_status | Inc_prediction | 内部状态 |
