# 附录　按一次运行追溯 details/

[原生命令](01_原生命令.md) · [安装与激活](02_内置脚本.md) · [查看结果](03_结果与追溯.md) · [批量运行](04_批量处理.md) · **过程字段** · [CLI](cli.md)

[返回原生命令](01_原生命令.md#output) · [文件树](#tree) · [原始记录与片段](#input) · [编码](#features) · [两阶段评分](#prediction) · [全长汇总](#aggregation) · [报告与日志](#report) · [运行来源](#provenance) · [源码依据](#reference)

本附录沿用 `inputs/02_lengths.fasta` 的 `weighted` 练习。`output/001` 代表你给这次实验起的目录名。若实际回显显示另一个结果目录，以下路径都从那个目录开始。本篇使用 V4 文件布局。示例数字仅用于读表。

| 要核实的问题 | 先查哪里 | 再对照哪里 |
|---|---|---|
| 多次运行后，眼前这份结果来自哪一次 | `07_provenance/run_summary.json` 的 `run_id` | 同目录清单与工作区 `run-records/<run_id>/run.json` |
| 为什么 4 条输入只有 3 条评分 | `01_input/prepared/records.tsv` | 同目录 `fragments.tsv` 的 `predicted` 和 `fragments.fasta` |
| 为什么一条记录有片段分数，全长仍为 `NA` | `04_aggregation/fragment_scores.tsv` 的 `failure_reason` | 主表的 `status`、`fragment_support_reason` |
| 第二阶段第几列对应目标标签 | `03_prediction/prediction.json` 的 `label_order` | `probabilities.npz`、`scoring/layer2_probabilities.csv` |
| 工作簿与主表是否来自同一轮 | `07_provenance/artifact_manifest.json` | 主表、工作簿的路径与摘要，工作簿的 `Sequence_results` |
| 时间花在哪里，在哪一步中断 | `run_summary.json` 的 `timings` 和 `delivery` | `06_logs/` 对应阶段的日志。未完成时还可查看运行记录 |

<a id="tree"></a>

## 这一轮写出了哪些文件

本例以使用 CUDA、生成工作簿、未单独恢复失败片段的成功运行说明。`details/` 下共 25 个普通文件，按目录依次为 5、3、2、2、1、3、9 个。加上根目录 2 个和 `scoring/` 的 4 个，本次结果目录共 31 个普通文件。统计不包括目录本身、环境、输入和工作区的 `run-records/`。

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

[direct 目录](01_原生命令.md#direct-tree)直接对记录评分，没有 `01_input/prepared/` 和 `04_aggregation/`。仅交付 CSV、NPZ 时不应寻找工作簿及其元数据。CPU、外部特征、异常中断或恢复可能改变文件清单。用本次实际清单判断缺失，不能只数文件。

### 从输入到输出怎样对应

实线表示主要数据关系，虚线表示记录过程或核对来源。图中数字与 `details/` 的目录编号对应。四份评分 CSV 和主表由同一轮计算产生，工作簿将它们组织成五类工作表。

```mermaid
flowchart TD
    I["输入文件"] --> P["incfinder predict"]
    P --> Wmode["--length-mode weighted"]
    P --> Dmode["--length-mode direct"]
    Wmode -->|原始记录与代表片段| A["01_input · 输入检查与记录映射"]
    Dmode -->|逐条评分| A
    A --> B["02_features · 对实际评分单位编码"]
    B --> C["03_prediction · 两阶段评分与判定"]
    subgraph S["scoring/"]
      D1["layer1_decisions.csv"]
      D2["layer2_probabilities.csv"]
      D3["inc_label_predictions.csv"]
      D4["inc_results.csv"]
    end
    C --> D1
    C --> D2
    C --> D3
    C --> D4
    C -->|direct 逐条判定| M["sequence_results.csv"]
    C -->|weighted 汇总分数| W["04_aggregation · 按原始记录全长汇总"]
    A -->|片段权重与代表关系| W
    W --> M
    M --> X["inc_predictions.xlsx"]
    D1 --> X
    D2 --> X
    D3 --> X
    D4 --> X
    X -.-> R["05_report · 报告运行环境"]
    B -.-> L["06_logs · 各步骤的工作日志"]
    C -.-> L
    X -.-> L
    P -.-> K["run-records · 运行记录与检查点"]
    M -.-> V["07_provenance · 运行摘要、文件清单与摘要值"]
    C -.-> V
    X -.-> V
    K -.->|按运行编号和清单核对| V
```

**读表约定**　TSV 以制表符分列，表头之后才是数据。列号从 1 开始，`row_index` 和数组下标从 0 开始。JSON 按字段路径查找，`[]` 表示数组元素。二进制数组按形状和下标解释，日志按事件解释。`NA` 或数组的 `NaN` 表示该值不可用，不能替换成实测的 0。

<a id="input"></a>

## 01_input　原始记录怎样变成评分单位

先看原始行，再看代表记录和片段。下表按本例实际输入的准备规则列出。片段评分行号取 `predicted=1` 的片段顺序，不取原始行号。

| 原始行号 | 原始 ID | 代表 ID | 计划片段 | 评分行号 | 汇总明细行数 |
|---:|---|---|---|---|---:|
| 0 | `demo_10001` | `demo_10001` | 1–5000、5001–10001 | 0、1 | 2 |
| 1 | `demo_120` | `demo_120` | 无 | 无 | 0 |
| 2 | `demo_11000_tailN` | `demo_11000_tailN` | 1–10000、10001–11000 | 2，尾段全为 N | 2 |
| 3 | `demo_10001_copy` | `demo_10001` | 共用第 0 行的两段 | 共用 0、1 | 2 |

### prepared/records.tsv

读取原始输入后，一条原始记录写一行，本例 4 行。汇总阶段用它恢复顺序、跳过行和重复行。

| 列号 | 字段 | 含义与取值 |
|---:|---|---|
| 1 | `row_index` | 在原始输入中的行号，从 0 开始。用它对应主表的同名列 |
| 2 | `record_id` | 标题的第一个字段，在该输入文件内唯一。本例有 4 个不同 ID |
| 3 | `header` | 原始完整标题，包含 ID 和说明，不含 FASTA 或 FASTQ 起始符号 |
| 4 | `length_bp` | 原始记录长度，单位 bp。判定跳过与分段时使用 |
| 5 | `sequence_sha256` | 标准化为大写后该条序列的 SHA-256，不含标题。相同方向、序列完全相同的记录可共享一次评分 |
| 6 | `status` | 准备时的处理状态。可能是 `predicted`、`predicted_duplicate`、`incomplete` 或 `skipped_below_minimum`。预测中若有失败，最终状态以主表为准 |
| 7 | `representative_id` | 此次实际承担计算的代表记录 ID。重复行指向首次出现的代表记录。跳过行不产生片段 |
| 8 | `fragment_count` | 这条记录对应的计划片段数，含未送去评分的片段。重复记录沿用代表记录的计划数 |
| 9 | `unscoreable_reason` | 准备时记录的原因。例如过短为 `below_minimum_length`。空值仅表示此字段未记录原因，仍须检查片段与主表 |

### prepared/fragments.tsv

每个代表记录的每个计划片段占一行，本例 4 行。此表保留尾段，重复记录共用同一计划。用于写出实际评分输入和核对全长覆盖。

| 列号 | 字段 | 含义与取值 |
|---:|---|---|
| 1 | `fragment_id` | 片段唯一标识，例如 `demo_10001:1-5000`，用它关联片段文件、评分表标题和汇总明细 |
| 2 | `record_id` | 该片段来自哪条代表记录，和 `records.tsv` 中的 `representative_id` 对应 |
| 3 | `segment_index` | 在该代表记录内的片段编号，从 1 开始 |
| 4 | `start_bp` | 相对原始记录的起点，从 1 开始，包含该位点 |
| 5 | `stop_bp` | 相对原始记录的终点，包含该位点 |
| 6 | `length_bp` | 片段长度，等于终点减起点再加 1，单位 bp |
| 7 | `weight` | 该片段占原记录全长的比例。每条代表记录的全部计划片段权重之和为 1，允许浮点表示误差 |
| 8 | `predicted` | `1` 表示送往评分，`0` 表示留在计划中但未送入。本例的全 N 尾段为 0。该列不表明评分成功或标签命中 |

### prepared/fragments.fasta

只写上表中 `predicted=1` 的片段。本例有 3 条记录，每条由一行标题和一行片段序列组成。标题为 `>` 加 `fragment_id`。下一行是该片段在代表记录上的实际序列。它进入编码器和随机森林流程。此文件包含输入内容，运行摘要可以只记录其文件摘要。

### input_annotations.tsv

按实际评分次序写出，本例 3 行。该文件给每个评分单位标记长度范围。`direct` 下读原始记录，`weighted` 下读已送去评分的片段。

| 列号 | 字段 | 含义与取值 |
|---:|---|---|
| 1 | `row_index` | 进入模型的评分单位序号，从 0 开始，和四张评分表对齐。本例只出现 0、1、2 |
| 2 | `sequence_sha256` | 送入编码器的序列摘要。加权模式下为片段摘要，不能直接与整条输入文件的摘要比较 |
| 3 | `length_bp` | 实际送去评分的长度，单位 bp。本例为 5,000、5,001、10,000 |
| 4 | `length_domain` | 长度在核验区间内为 `in_domain`，超出为 `out_of_domain`。本版区间为 200–10,000 bp，包含两端 |

### prepared/prepare.json

一份文件描述本次输入的分段计划。查看哪条记录被合并或跳过时，先用计数判断范围，再查相应的 TSV。

| 字段 | 含义与核对方法 |
|---|---|
| `schema`、`method` | 准备格式版本和分段方法，本例为 1 和 `full_length_weighted_v2` |
| `input_sha256`、`input_format` | 原始输入文件的 SHA-256 和识别出的格式。用于和本次运行摘要核对 |
| `length_range_bp` | 允许的最小、最大长度，单位 bp，依次为 200 和 10,000 |
| `record_count` | 原始记录总数，本例 4 |
| `representative_fragment_count` | 去重后计划生成的片段总数，含未送去评分的全 N 片段，本例 4 |
| `fragment_count` | 准备实际送去评分的片段数，本例 3 |
| `counts.below_minimum`、`counts.in_range`、`counts.above_maximum` | 按原始记录长度统计低于区间、区间内和高于区间的数量，本例分别为 1、0、3 |
| `counts.unique_eligible_sequences`、`counts.duplicate_eligible_records` | 达到最低长度后，不同代表序列数和额外重复记录数，本例分别为 2 和 1 |
| `counts.incomplete_eligible_records` | 准备时含不可评分片段的代表记录数，本例 1。未包含评分阶段才出现的失败 |
| `rules.split`、`rules.tail_merge` | 前者记录连续无重叠切分规则，后者记录末段过短时怎样拆分前一整段并合并尾段 |
| `rules.dedup`、`rules.weights` | 前者按同向、大写后完全相同的序列去重，后者按片段长度除以原始全长计算权重 |
| `outputs` | `fragments.fasta`、`records.tsv`、`fragments.tsv` 各自的文件摘要，用于确认计划和实际输入来自同一次准备 |

<a id="features"></a>

## 02_features　评分表的每一行怎样对应到特征

### features.npy

这是供随机森林使用的 `float32` 矩阵。第 `i` 行对应 `input_annotations.tsv` 的 `row_index=i`。本例矩阵形状为 `3 × 1536`。编码器将正向和反向互补序列的表示汇总为每个评分单位的特征向量。按真实序列位置取平均时，真实的 N 位点保留，填充位置不参与平均。

| 位置 | 含义 | 如何使用 |
|---|---|---|
| 行 0、1 | `demo_10001` 的第一、第二段 | 对应评分表行 0、1。重复记录共用这两行 |
| 行 2 | `demo_11000_tailN` 的前 10,000 bp | 尾部未送入的 1,000 bp 没有额外特征行 |
| 第 1 至 1,536 列 | 数组下标 `j=0…1535`。`features[i,j]` 是第 i 个评分单位的第 j 维浮点特征 | 1,536 列均为模型内部表示。单列没有预先指定的标签、碱基位置或概率含义 |

### features.json

记录特征文件的尺寸、来源、软件环境和行序，供评分前核对。以下各路径均从文件顶层开始。

| 字段 | 含义与核对方法 |
|---|---|
| `schema`、`shape`、`dtype` | 特征说明格式版本、行列数和元素类型。三者与实际矩阵头部对应 |
| `features_sha256` | `features.npy` 的文件摘要。加载或重新关联特征时核对 |
| `contract_sha256`、`assets_sha256` | 模型配置和资源清单的摘要，分别对应 `config/contract.json` 和 `config/assets.json` |
| `environment` | 编码环境中每个软件名及版本。用它核对 Python、运算框架和相关库 |
| `device`、`platform_system` | 编码设备及操作系统。设备值例如 `cuda` 或 `cpu` |
| `torch_build`、`cuda_runtime`、`gpu_name` | 框架构建版本、编译关联的 CUDA 运行时版本和 GPU 型号。无相应硬件时可能为空 |
| `reference_gpu_fp32` | 记录是否为 CUDA 且满足该版要求的 TF32 覆盖设置。该标记不能单独证明数值完全一致 |
| `batch_size`、`threads` | 编码时的每批评分单位数和配置线程数。批次目录中的文件个数与此无关 |
| `cuda_matmul_allow_tf32`、`cudnn_allow_tf32` | 分别记录矩阵乘法和 cuDNN 是否允许 TF32。CPU 情况可能为 `null` |
| `records[].row_index`、`records[].record_id` | 特征行号和该评分单位的 ID。加权时 ID 是片段 ID |
| `records[].header`、`records[].length_bp` | 传入编码器的完整标题和相应序列长度，单位 bp |
| `records[].input_format`、`records[].sequence_sha256` | 编码输入的记录格式和序列摘要。加权时这里可为准备后的 FASTA，即使原输入是 FASTQ |

### encoder_hardware.json

CUDA 编码时记录实际执行设备。比较两次计算的设备差异时使用。硬件未参与或复用已有特征时，按实际清单确认有无该文件。

| 字段 | 含义与核对方法 |
|---|---|
| `model_device`、`input_device`、`output_device` | 模型参数、输入张量和输出张量所在设备。逐项查看是否符合本次设备选择 |
| `gpu`、`torch_build`、`cuda_runtime` | 实际 GPU 型号、框架版本、该构建的 CUDA 运行时版本 |
| `peak_allocated_bytes` | 本次采样范围内框架记录的峰值显存分配量，单位字节。整机显存和其他任务占用另计 |
| `cudnn_allow_tf32`、`nvidia_tf32_override` | cuDNN 的 TF32 设置和 `NVIDIA_TF32_OVERRIDE` 环境变量值。后者为 `null` 表示没有设置 |

<a id="prediction"></a>

## 03_prediction　怎样从原始数值核对四张评分表

### probabilities.npz

本例有 3 个评分单位，以下用 `N` 表示本次实际评分单位总数，`i` 表示评分行号，`j` 表示标签下标。四张 CSV 的字段定义见[原生命令逐列说明](01_原生命令.md#tables)。

| 数组 | 正常形状及类型 | 第 i 行或第 i、j 项的意义 | 对照位置 |
|---|---|---|---|
| `stage1` | `(N,) float32` | 第一阶段原始分数 | `Stage1_Probability` |
| `stage2` | `(N,21) float32` | 第 j 类第二阶段分数，第一阶段未通过时整行 `NaN` | `probability__标签名` |
| `gate` | `(N,) bool` | 第一阶段是否通过 | `Stage1_pred` 和 `gate_pass` |
| `labels` | `(N,21) uint8` | 第 j 类标签判定，1 命中，0 未命中。第一阶段未通过时为全 0 | `inc_label_predictions.csv` 的 21 列 |
| `internal_status` | `(N,) <U12` | 内部判定，有效结果分成 `Unclassified`、`Inc_no_call`、`Inc_called` | 两张判定表的 `internal_status` |
| `external_unclassified` | `(N,) bool` | 没有最终命中类别。包括第一阶段未通过或已通过但无命中 | `Inc_unclassified` |
| `external_classified` | `(N,) bool` | 命中至少一个类别。多个命中也只计一个评分单位 | `Inc_classified` |

若有失败行需要保留缺失值，`gate`、`labels`、`external_unclassified`、`external_classified` 可改用 `float32` 保存 `NaN`，内部状态为 `failed`。如果故障发生在第二阶段，第一阶段已有分数和判定仍可在 `Stage1` 和原始数组中保留。必须连同 `failed_rows` 和失败原因核对。

### prediction.json

这是本次评分的参数、计数和状态说明。核查某个标签时先按 `label_order` 定位，再对比同一位置的分数和阈值。

| 字段 | 含义与核对方法 |
|---|---|
| `status`、`record_count` | 评分阶段执行状态与评分单位数，本例为 `PASS` 和 3。完整原始记录数见主表 |
| `threshold_mode`、`stage1_threshold` | 实际阈值模式及第一阶段阈值。`ct`、`u05` 的第一阶段为 0.5，`custom` 按有效配置读取 |
| `stage2_thresholds`、`label_order` | 本次实际第二阶段的 21 个阈值与标签顺序。第 j 个阈值只与第 j 个标签配对 |
| `output_schema_version`、`classification_policy_id`、`output_contract_sha256` | 输出格式版本、分类规则标识和规则文件摘要。比较两份结果前先核对 |
| `counts.Inc_unclassified`、`counts.Inc_classified` | 有效评分单位中没有最终标签、有一个或多个最终标签的数量 |
| `internal_counts.Unclassified` | 第一阶段未通过的有效评分单位数 |
| `internal_counts.Inc_no_call`、`internal_counts.Inc_called` | 第一阶段通过后无标签命中、有标签命中的单位数 |
| `gate_counts.passed`、`gate_counts.rejected`、`gate_counts.missing` | 第一阶段通过、未通过、无法判定的数量。最后一项有需要时才出现 |
| `fragment_status` | 以评分单位 ID 为键。`scored` 表示已获得二阶段评分，`gate_rejected` 表示第一阶段未通过，`failed` 表示推断失败 |
| `input.name`、`input.sha256`、`input.record_count` | 实际评分输入的名称、文件摘要和单位数。此处对应 `fragments.fasta` 与 3 条记录 |
| `environment`、`tables` | 前者记录评分环境中软件名与版本。后者按四个 CSV 文件名列出实际列名和顺序 |
| `file_descriptor_limit.soft_before`、`file_descriptor_limit.requested_soft` | 评分工作进程启动时的文件描述符软限制和请求的目标值 |
| `file_descriptor_limit.soft_effective`、`file_descriptor_limit.hard_unchanged`、`file_descriptor_limit.scope` | 实际生效的软限制、保留的硬限制及作用范围。该组信息按评分进程环境提供 |
| `failed_count`、`failed_rows`、`failures`、`recovery_sha256` | 恢复流程中的失败数、从 0 开始的失败行号、按 ID 记录的原因、恢复说明文件摘要。没有失败时部分字段可省略 |

### 第 j 列怎样查

下表采用本版 `NT_V3` 内置配置的标签顺序。工作簿 `Stage2_probability` 的前三列是行号、标题和第一阶段判定，所以第一个标签从第 4 列开始。数值比较使用实际保存的精度。

| j | 标签 | 评分概率表列号 | 默认 ct 阈值 | u05 阈值 |
|---:|---|---:|---:|---:|
| 0 | `Inc18` | 4 | 0.39 | 0.5 |
| 1 | `IncC` | 5 | 0.25 | 0.5 |
| 2 | `IncFIA` | 6 | 0.31 | 0.5 |
| 3 | `IncFIB` | 7 | 0.43 | 0.5 |
| 4 | `IncFIC` | 8 | 0.21 | 0.5 |
| 5 | `IncFII` | 9 | 0.33 | 0.5 |
| 6 | `IncHI1` | 10 | 0.24 | 0.5 |
| 7 | `IncHI2` | 11 | 0.27 | 0.5 |
| 8 | `IncI` | 12 | 0.21 | 0.5 |
| 9 | `IncK` | 13 | 0.20 | 0.5 |
| 10 | `IncL` | 14 | 0.17 | 0.5 |
| 11 | `IncN` | 15 | 0.21 | 0.5 |
| 12 | `IncP` | 16 | 0.22 | 0.5 |
| 13 | `IncQ` | 17 | 0.17 | 0.5 |
| 14 | `IncR` | 18 | 0.18 | 0.5 |
| 15 | `IncU` | 19 | 0.17 | 0.5 |
| 16 | `IncX1` | 20 | 0.15 | 0.5 |
| 17 | `IncX3` | 21 | 0.15 | 0.5 |
| 18 | `IncX_other` | 22 | 0.19 | 0.5 |
| 19 | `IncY` | 23 | 0.18 | 0.5 |
| 20 | `Inc_other` | 24 | 0.24 | 0.5 |

例如 `IncC` 在 `label_order` 中的下标是 1，读取 `stage2[i,1]` 和 `stage2_thresholds[1]`。实际生效值以本次文件为准。[自定义阈值](01_原生命令.md#override)按标签顺序展开为全部 21 个生效值。只改一个标签时，其余值沿用 `ct`。

### recovery.json　仅在恢复流程中出现

该文件说明是否逐片段重试并保留了成功结果。即使最终没有失败行，运行过恢复流程也可能留下它。

| 字段 | 含义与核对方法 |
|---|---|
| `stage`、`scope` | 发生恢复的阶段和保留策略。本版指分类阶段逐个片段处理，保留成功项 |
| `record_count`、`failed_count` | 实际送评单位总数，以及恢复后仍失败的数量 |
| `failed_fragments` | 按片段 ID 记录具体出错原因。可用它回查 `prediction.json` 和全长汇总的 `failure_reason` |

<a id="aggregation"></a>

## 04_aggregation　片段怎样回到原始记录

### fragment_scores.tsv

每条未跳过的原始记录按计划片段逐行展开。本例有 6 行、32 列。重复记录沿用代表片段，未送入评分的尾段仍占一行。通过原始 `record_id` 加 `segment_index` 找这一条记录内的片段，再用 `fragment_id` 查代表记录的评分。下表中的 `i` 是关联后的评分行号，与此文件的物理行号不同。

| 列号 | 字段 | 含义与取值 |
|---:|---|---|
| 1 | `record_id` | 主表中原始记录的 ID。重复记录有自己的行 |
| 2 | `representative_id` | 实际用于评分的代表记录 ID。可由此回查为何两个不同原始 ID 有相同分数 |
| 3 | `fragment_id` | 代表记录上的片段 ID，与 `prepared/fragments.tsv` 及评分表的 `Header` 对应。同一片段可因重复记录出现多次 |
| 4 | `segment_index` | 此片段在一条记录内的序号，从 1 开始 |
| 5 | `start_bp` | 原始记录上的起点，单位 bp，包含该位点 |
| 6 | `stop_bp` | 原始记录上的终点，单位 bp，包含该位点 |
| 7 | `length_bp` | 片段的长度，等于 `stop_bp − start_bp + 1` |
| 8 | `weight` | 片段长度除以原始全长。不可评分的计划片段仍保留原始权重 |
| 9 | `stage1` | 该片段的第一阶段原始分数。未获得有效评分时为 `NA` |
| 10 | `gate_pass` | 该片段是否通过第一阶段。1 为通过，0 为未通过，无法得出判定时为 `NA` |
| 11 | `Inc18` | 该片段对 Inc18 的第二阶段分数，对应 `stage2[i, 0]`。无有效二阶段分数时为 `NA` |
| 12 | `IncC` | 该片段对 IncC 的第二阶段分数，对应 `stage2[i, 1]`。无有效二阶段分数时为 `NA` |
| 13 | `IncFIA` | 该片段对 IncFIA 的第二阶段分数，对应 `stage2[i, 2]`。无有效二阶段分数时为 `NA` |
| 14 | `IncFIB` | 该片段对 IncFIB 的第二阶段分数，对应 `stage2[i, 3]`。无有效二阶段分数时为 `NA` |
| 15 | `IncFIC` | 该片段对 IncFIC 的第二阶段分数，对应 `stage2[i, 4]`。无有效二阶段分数时为 `NA` |
| 16 | `IncFII` | 该片段对 IncFII 的第二阶段分数，对应 `stage2[i, 5]`。无有效二阶段分数时为 `NA` |
| 17 | `IncHI1` | 该片段对 IncHI1 的第二阶段分数，对应 `stage2[i, 6]`。无有效二阶段分数时为 `NA` |
| 18 | `IncHI2` | 该片段对 IncHI2 的第二阶段分数，对应 `stage2[i, 7]`。无有效二阶段分数时为 `NA` |
| 19 | `IncI` | 该片段对 IncI 的第二阶段分数，对应 `stage2[i, 8]`。无有效二阶段分数时为 `NA` |
| 20 | `IncK` | 该片段对 IncK 的第二阶段分数，对应 `stage2[i, 9]`。无有效二阶段分数时为 `NA` |
| 21 | `IncL` | 该片段对 IncL 的第二阶段分数，对应 `stage2[i, 10]`。无有效二阶段分数时为 `NA` |
| 22 | `IncN` | 该片段对 IncN 的第二阶段分数，对应 `stage2[i, 11]`。无有效二阶段分数时为 `NA` |
| 23 | `IncP` | 该片段对 IncP 的第二阶段分数，对应 `stage2[i, 12]`。无有效二阶段分数时为 `NA` |
| 24 | `IncQ` | 该片段对 IncQ 的第二阶段分数，对应 `stage2[i, 13]`。无有效二阶段分数时为 `NA` |
| 25 | `IncR` | 该片段对 IncR 的第二阶段分数，对应 `stage2[i, 14]`。无有效二阶段分数时为 `NA` |
| 26 | `IncU` | 该片段对 IncU 的第二阶段分数，对应 `stage2[i, 15]`。无有效二阶段分数时为 `NA` |
| 27 | `IncX1` | 该片段对 IncX1 的第二阶段分数，对应 `stage2[i, 16]`。无有效二阶段分数时为 `NA` |
| 28 | `IncX3` | 该片段对 IncX3 的第二阶段分数，对应 `stage2[i, 17]`。无有效二阶段分数时为 `NA` |
| 29 | `IncX_other` | 该片段对 IncX_other 的第二阶段分数，对应 `stage2[i, 18]`。无有效二阶段分数时为 `NA` |
| 30 | `IncY` | 该片段对 IncY 的第二阶段分数，对应 `stage2[i, 19]`。无有效二阶段分数时为 `NA` |
| 31 | `Inc_other` | 该片段对 Inc_other 的第二阶段分数，对应 `stage2[i, 20]`。无有效二阶段分数时为 `NA` |
| 32 | `failure_reason` | 空值为本行已完成两阶段评分。其他值按下表区分正常未通过、全 N 片段或推断失败 |

| `failure_reason` 的取值 | 该片段的两阶段分数 | 怎样读整条结果 |
|---|---|---|
| 空白 | 两阶段可用 | 按原始权重汇总，是否命中仍须查标签阈值 |
| `gate_rejected` | 第一阶段有值，第二阶段为 `NA` | 正常未通过，第二阶段加权贡献按 0 处理，仍保留原全长分母 |
| `all_n_fragment` | 两阶段均为 `NA` | 必需片段没有可用输入，整条为 `incomplete` |
| `fragment_inference_failed` | 无法提供有效的完整片段结果 | 单独记录失败，整条不可给出完整结论 |

**从一条记录核查权重**　`demo_10001` 的两段权重分别为 `5000/10001` 和 `5001/10001`。两段均有有效第一阶段分数，整条第一阶段分数为两者按原长加权之和。若第二段未通过第一阶段，它的第二阶段列为 `NA`，对全长第二阶段贡献为 0，第一段仍使用 `5000/10001`。`demo_11000_tailN` 缺少必需尾段，整条不可用，不能把第一段放大为全长。

### aggregation.json

每次加权汇总产生一个对象。可据此核对分段计划、判定参数和主表行数。下表中带 `.` 的路径表示逐层进入对象。

| 字段 | 含义与核对方法 |
|---|---|
| `schema`、`output_schema_version` | 汇总说明格式版本是 2，结果表格式版本是 4。两者各自管理 |
| `method`、`length_mode`、`length_range_bp` | 本次汇总方法、长度处理模式、模型核验的长度上下限。此例为 `full_length_weighted_v2`、`weighted`、200–10,000 bp |
| `input_sha256` | 整份原始输入文件的摘要，与 `prepare.json` 一致 |
| `prepared.fragments_fasta_sha256`、`prepared.records_tsv_sha256` | 实际片段输入、原始记录映射表的摘要 |
| `prepared.fragments_tsv_sha256`、`prepared.prepare_sha256` | 片段计划表、准备说明文件的摘要 |
| `fragment_run.run_id`、`fragment_run.input_sha256`、`fragment_run.record_count` | 承载片段评分的运行编号、片段输入文件摘要和送评单位数。本例为 3 条 |
| `fragment_run.threshold_mode`、`fragment_run.software_version` | 片段所用的阈值模式和软件版本。与评分记录核对 |
| `fragment_run.model_manifest_sha256`、`fragment_run.recovery_sha256` | 模型清单摘要和可选的片段恢复说明摘要。未走恢复流程时后者可为空 |
| `threshold_mode`、`stage1_threshold` | 汇总时选用的阈值模式与全长第一阶段的比较阈值 |
| `stage2_thresholds`、`label_order` | 汇总时逐标签使用的第二阶段阈值和对应标签。与 `prediction.json` 按相同顺序核对 |
| `counts.record_count`、`counts.skipped_below_minimum` | 原始记录总数和低于下限的记录数，本例分别为 4、1 |
| `counts.predicted_records`、`counts.incomplete` | 有完整结果的原始记录数和无法得到全长结论的原始记录数，本例为 2、1 |
| `counts.duplicates` | 复用代表序列的额外原始记录数，本例为 1，已经包含在原始记录总数中 |
| `counts.gate_passed`、`counts.unclassified` | 整条第一阶段通过数、整条第一阶段未通过数。这里的 `unclassified` 只计未通过第一阶段的完整记录 |
| `counts.inc_called`、`counts.inc_no_call` | 整条通过第一阶段后至少命中一个标签的记录数、没有命中标签的记录数 |
| `counts.fragment_failures` | 进入推断后失败的片段数。全 N 尾段没有参加推断，单独按不可评分处理 |
| `rules.weights`、`rules.stage1` | 片段长度占全长的比例，以及对所有必需片段第一阶段分数求加权和的规则 |
| `rules.stage2`、`rules.gate_rejected` | 仅将通过的片段第二阶段分数按原始权重求和，未通过者对此和贡献 0，原分数保留缺失 |
| `rules.unscoreable_fragment`、`rules.fragment_failure` | 不可评分和推断失败分别怎样影响代表记录及重复行。必需片段缺失会使全长判定不完整 |
| `rules.candidate_labels`、`rules.incomplete_fragment_labels` | 完整记录中仅片段命中、整条未命中的标签，以及全长不完整时已知的片段命中标签。均不能直接算作全长命中 |
| `rules.operator`、`rules.rounding` | 大于或等于阈值即通过，判定前不对分数进行显示性舍入 |
| `sequence_results_fields`、`fragment_scores_fields` | 按文件实际顺序保存主表和片段明细的列名。本例为 42 列和 32 列 |
| `outputs` | 主表 `sequence_results.csv` 及片段明细 `fragment_scores.tsv` 的文件摘要 |

<a id="report"></a>

## 05_report 与 06_logs　报告如何生成，失败从哪里查

### 05_report/report_environment.json

工作簿生成和回读时的运行环境。每个键保存一个版本字符串。`python` 为报告解释器版本，`openpyxl` 为工作簿读写库版本，`packaging` 为版本处理库版本。若工作簿缺失，先核对 `delivery.requested_formats` 和 `delivery.report_status`，再查日志。

### 06_logs/ 下的三个文件

| 文件 | 何时写入 | 每行怎样读 | 与结果的联系 |
|---|---|---|---|
| `embedding.log` | 编码进程运行时 | 记录编码进程输出、设备提示或异常栈。一次异常可占多行 | 结合 `features.json` 的设备、形状和摘要定位问题 |
| `rf.log` | 随机森林评分时 | 按出现顺序记录阶段信息、警告或异常，未必逐片段输出 | 按 `prediction.json` 或 `recovery.json` 核对失败行 |
| `report.log` | 创建和回读工作簿时 | 查看报告进程提示和异常信息 | 对照工作簿、报告环境和交付状态，区分计算与报表问题 |

日志没有固定字段或固定行数。进程没有写出消息时可能为空。不能把日志行数当作输入行数或评分成功数。

<a id="provenance"></a>

## 07_provenance　核对同一次运行

先看 `run_summary.json` 的 `run_id`、`input.sha256` 和 `length_mode`。再看 `artifact_manifest.json` 的 `run_id` 与目标文件的 `path`、`sha256`。最后用本次运行记录里的实际路径和清单摘要交叉确认。多次重算时，目录名末尾的字符串不能代替 `run_id`。

### run_summary.json

一份摘要对应一次运行。数据来自启动程序、输入检查、编码、评分、汇总及报告过程。没有执行的阶段可能为空或没有对应的键。

| 字段 | 含义与核对方法 |
|---|---|
| `software`、`version`、`run_id` | 软件组件、实际软件版本及完整运行编号。用编号回到相应的运行记录 |
| `status`、`execution_status` | 总体状态和执行状态。执行通过仍允许有记录被跳过或不完整，不能据此推断准确率 |
| `started_utc`、`completed_utc` | 运行起止的 UTC 时间。复用已有结果时保留原运行时间 |
| `input.name`、`input.sha256` | 原始输入文件名和文件摘要。文件同名时用摘要核查内容 |
| `input.record_count`、`input.format` | 原始输入记录总数和实际格式。本例为 4 和 `fasta` |
| `input.length_min`、`input.length_max` | 原始记录最短、最长长度，单位 bp。本例分别为 120 和 11,000 |
| `length_mode`、`input_unit` | 长度处理模式和对外输入单位。这里的 `weighted` 对应 `original_sequence`，`direct` 对应 `one_sequence_record` |
| `fastq_quality_used_for_inference`、`out_of_domain_rows` | 是否将 FASTQ 质量用于推断，以及直接模式下记录的越界行。加权时数组为空，原始长度请查计划表 |
| `assets.status`、`assets.files`、`assets.bytes`、`assets.manifest_sha256` | 模型资源核验状态、文件数、总字节数及资源清单摘要 |
| `model_location.path`、`model_location.source` | 模型所在的实际目录及选择该目录的来源。路径相同不能证明模型文件相同 |
| `timings.asset_verification_seconds`、`timings.encoding_seconds` | 模型文件校验和编码的耗时，单位秒 |
| `timings.rf_seconds`、`timings.aggregation_seconds`、`timings.report_seconds` | 随机森林评分、全长汇总、生成并核对报告所用秒数。阶段之和可能与总墙钟时间不同 |
| `package.status`、`package.kind`、`package.manifested_files` | 软件包检查结果、安装形式及清单涵盖的软件文件数。这个数字不参与结果目录计数 |
| `resource_plan` | 运行前评估的输入、资源设置和空间需要。字段见下一表 |
| `contract_sha256`、`runtime_policy_sha256` | 模型配置和运行策略的文件摘要。用于区分配置差异 |
| `output_schema_version`、`classification_policy_id`、`output_contract_sha256` | 输出结构版本、标签判定规则标识、输出规则文件摘要 |
| `launcher_environment`、`embedding_environment`、`report_environment` | 启动程序、编码、报告三个环境中各软件的版本。报告环境可能为空。评分环境见 `prediction.environment` |
| `features_sha256`、`embedding_device`、`reference_gpu_fp32` | 特征文件摘要、编码设备和可选的参考精度设置。与 `features.json` 核对 |
| `encoder_hardware`、`prediction` | 硬件记录和评分摘要。内部键分别见 `encoder_hardware.json` 与 `prediction.json` 的字段说明 |
| `outputs`、`result_paths` | 按文件逻辑名分别给出文件摘要和相对本次输出目录的实际路径。完整依赖关系另见文件清单 |
| `fragment_count` | 加权模式中实际送入评分的片段数，本例 3。计划数和按重复行展开的明细数另计 |
| `weighted.method`、`weighted.aggregation_sha256` | 加权方法和 `aggregation.json` 的文件摘要 |
| `weighted.sequence_table`、`weighted.fragment_table` | 主表名和片段明细名，本例分别为 `sequence_results.csv`、`fragment_scores.tsv` |
| `weighted.prepared`、`weighted.counts` | 复用汇总记录中的准备文件摘要与计数，逐项含义见 `aggregation.json` |
| `model_lineage` | 模型、软件构建、原始输入和本次运行之间的对应关系。字段见下文，提供了来源信息时才出现 |
| `delivery.requested_formats`、`delivery.produced_formats` | 要求生成的格式和实际生成的格式。逐项核对 `csv`、`npz`、`xlsx` |
| `delivery.report_status`、`delivery.computation_sha256` | 报告状态依次可表示成功 `succeeded`、失败 `failed`、未请求 `not_requested` 或中断 `interrupted`。`computation_sha256` 核对核心计算结果，工作簿有单独的文件摘要 |
| `reproduction` | 仅有复现上下文时记录相应来源。普通的新运行不依赖此项 |

### resource_plan　如何读资源估算

以下各路径相对 `run_summary.json` 的 `resource_plan`。本例这里描述的是准备后送去评分的 3 条片段，所以与原始输入的 4 条记录不同。空间数均以字节计，长度以 bp 计。

| 字段 | 含义与核对方法 |
|---|---|
| `status`、`records_sha256` | 资源预检结果和有序评分记录身份的组合摘要。该摘要与输入文件原始字节的摘要口径不同 |
| `input.sha256`、`input.stored_bytes` | 实际送评文件的文件摘要与存储字节数 |
| `input.format`、`input.gzip` | 本次送评格式、是否 gzip 压缩 |
| `input.record_count`、`input.total_bases` | 送评记录总数与总长度，本例为 3 和 20,001 bp |
| `input.header_utf8_bytes`、`input.record_id_utf8_bytes` | 所有标题及记录 ID 各自用 UTF-8 编码后的总字节数 |
| `input.length_min`、`input.length_max`、`input.outside_count` | 最短和最长送评单位的长度，以及超出模型核验区间的单位数 |
| `input.length_buckets_by_upper_bp` | 按长度上界分组后的各组单位数。按本次实际桶名查看，最后的超上限组另计 |
| `external_features`、`external_feature_files_bytes` | 是否使用外部特征，以及按 `features.npy` 和 `features.json` 分别记录的字节数。内部编码时后者可能为空 |
| `requested_formats`、`device`、`threads`、`jobs` | 请求的文件格式、编码设备、线程设置与并行作业配置。配置值不能直接说明实际 CPU 占用或加速倍数 |
| `required_model_files[].path`、`required_model_files[].bytes` | 每个需要读取的模型文件的相对路径和字节数 |
| `required_model_store_bytes`、`retained_feature_data_bytes`、`stored_result_array_data_bytes` | 模型、保留的特征数据以及结果数组分别需要的空间。数组数据量不含所有文件格式开销 |
| `volumes[].path`、`volumes[].roles`、`volumes[].available_bytes` | 检查的存储位置、该位置承担的用途和当时可用的字节数。多个用途可共用同一存储卷 |
| `volumes[].phases.<阶段>.required_bytes`、`volumes[].phases.<阶段>.estimated_bytes` | 按阶段列出的所需字节数和估算字节数。核对同一阶段和同一存储卷，避免将不同时段的空间简单相加 |
| `memory.available_bytes`、`memory.kind`、`memory.minimum_memory_required_bytes` | 可用内存、估算或快照来源，以及已知最低内存需求。空值表示无法给出该下限 |
| `memory.max_padded_bases_per_record`、`memory.encoding_batch_size` | 按填充规则计算的单条最大长度和每个编码批次的记录数 |
| `memory.checkpoint_row_coverage_bytes`、`memory.feature_validation_window_data_bytes` | 检查点行覆盖标记及分窗口校验特征所需的数据空间 |
| `memory.dynamic_model_memory`、`warnings` | 运行时动态内存的估算限制和预检提示列表。需要实测的数值不能用计划值代替 |

### model_lineage　这次计算用的是哪套文件

本节同样适用于结果元数据内同名对象。

| 字段 | 含义与核对方法 |
|---|---|
| `schema`、`candidate_id` | 来源信息格式版本与模型候选标识。模型候选和用户实验批次各自编号 |
| `index_sha256`、`pointer_sha256` | 模型来源索引和选中模型所依据的指向文件摘要 |
| `run_id`、`input_sha256` | 本次完整运行编号和原始输入摘要，核对是否关联到了正确的一轮 |
| `software_manifest_sha256` | 软件文件清单摘要，区分同版本号下的不同构建 |
| `installation.kind`、`installation.filename`、`installation.sha256` | 安装包类型、安装文件名和包文件摘要。核对已安装软件时使用 |

### reproduction　有明确复现来源时

`source_run_id` 与 `source_manifest_sha256` 对应被复现的原运行及清单。`entry` 记录复现入口，`input_sha256` 标明原始输入。使用已有特征时，`features_sha256`、`feature_metadata_sha256` 分别核对特征矩阵和说明。归档复现还可有 `archive_manifest_sha256`。区分原运行编号和新运行编号，不能把二者的文件混在一起。

### artifact_manifest.json 与 artifact_manifest.sha256

前者描述此次运行的文件和上游依赖。后者是一行校验记录，依次为清单文件的 SHA-256、两个空格、文件名 `artifact_manifest.json`。该值只对应清单本身。若要确认某个文件，继续对照清单内该文件的路径、字节数和摘要。

| 字段 | 含义与核对方法 |
|---|---|
| `schema_version`、`kind`、`run_id` | 清单结构版本、清单类型和运行编号。本例类型为 `run` |
| `external_mode`、`model_manifest_sha256` | 外部材料的保存策略和模型清单摘要。原始输入可能只在清单内保留引用 |
| `artifacts[].artifact_id`、`artifacts[].role` | 一项材料的唯一标识和用途，例如输入、特征、评分或报告 |
| `artifacts[].path`、`artifacts[].storage` | 实际文件位置与保存方式。`retained` 的路径从结果目录起算，`reference` 表示外部引用，归档中可能使用 `copied` |
| `artifacts[].size_bytes`、`artifacts[].sha256` | 该项材料的字节数和文件摘要。文件名相同时也应比较这两项 |
| `artifacts[].parents`、`artifacts[].stage` | 直接上游材料的标识列表和生成阶段。用 `parents` 里的标识查回相应 `artifact_id`，即可沿依赖关系向上追溯 |

清单可能引用结果目录之外的文件，清单和它自己的校验文件也不会自我收录。`artifacts` 的元素个数与目录内实际文件数应分别统计。

### 六份 metadata.json 分别对应什么

每个文件有一个顶层对象。它关联一份结果及生成时的判定规则。实际文件名前的目录由上方文件树确定。

| 位于 `07_provenance/` 的文件 | 对应的结果 | 何时查看 |
|---|---|---|
| `layer1_decisions.csv.metadata.json` | `scoring/layer1_decisions.csv` | 核对第一阶段判定阈值和文件摘要 |
| `layer2_probabilities.csv.metadata.json` | `scoring/layer2_probabilities.csv` | 检查 21 列分数的标签顺序 |
| `inc_label_predictions.csv.metadata.json` | `scoring/inc_label_predictions.csv` | 检查二元判定所用的模式和阈值 |
| `inc_results.csv.metadata.json` | `scoring/inc_results.csv` | 确认最终评分单位结论对应哪套规则 |
| `probabilities.npz.metadata.json` | `details/03_prediction/probabilities.npz` | 按数组检查原始分数时核对标签顺序、行数和失败下标 |
| `inc_predictions.xlsx.metadata.json` | `inc_predictions.xlsx` | 核对工作簿摘要和评分规则。只在交付了工作簿时出现 |

六份元数据使用相同的字段结构。主表 `sequence_results.csv` 由运行摘要和清单核对，加权模式下还可核对 `aggregation.json` 中的摘要。

| 字段 | 含义与核对方法 |
|---|---|
| `metadata_schema_version` | 元数据自身的格式版本。当前为 1 |
| `result_file`、`result_sha256` | 对应结果的文件名与文件摘要。两项均须和目标文件匹配 |
| `output_schema_version`、`classification_policy_id`、`output_contract_sha256` | 结果结构版本、分类策略标识和该套输出规则的摘要 |
| `threshold_mode`、`stage1_threshold` | 本次生效的模式和第一阶段阈值 |
| `stage2_thresholds`、`label_order` | 逐标签阈值与对应顺序，可与评分摘要逐项核对 |
| `record_count` | 实际评分单位数。本例为 3，工作簿元数据中的该值也按评分单位计。工作簿主表仍有 4 条原始记录 |
| `failed_rows` | 存在局部失败时列出失败评分行的下标，从 0 开始。与原始行号分别核对 |
| `model_lineage` | 有模型来源记录时附带，字段含义见上文同名小节 |

<a id="run-records"></a>

### 为什么工作区保留 run-records/

日常查结果只看 `output/<实验目录>/`。`run-records/` 单独记录某次计算如何开始、如何结束、是否中断，以及哪个目录最终接收了这次输出。它适合放在附录，无需在每张用户文件树中展开。

| 要做的事 | 是否需要现有运行记录 | 原因 |
|:---|:---|:---|
| 阅读已生成的 CSV 或工作簿 | 不需要 | 两份结果本身可以独立查看 |
| 查某个分数来自哪个片段 | 通常不需要 | 对照同一目录下的 `scoring/` 和 `details/` 即可 |
| 选择 1、选择 2 前核验旧结果 | 当前版本需要 | `result_choice.py` 的 `verify_run` 按 `run_id` 读取运行记录，核对输入、参数、软件构建、实际路径和最终清单 |
| 恢复中断、复查失败原因 | 需要相应的记录和可用检查点 | 失败时可能还没有最终输出目录。运行事件与检查点保留到达的阶段 |
| 区分计算已完成和工作簿已交付 | 需要阶段证据 | `computation/` 记录生成报告前的计算状态，`publication` 记录最终的交付摘要 |

**恢复依赖**　保留每次运行的身份、参数、阶段事件和交付摘要。成功交付后哪些特征块可回收，应按恢复依赖另行测试。直接删除整个目录会使当前版本无法按原流程核验旧结果，文件完整性和追溯能力也会受影响。这里不要求用户手工删除任何文件。

```text
IncFinder/
├── output/
│   └── 001/                          本次用户结果
└── run-records/
    └── <run_id>/                     与本次 Run 对应
        ├── run.json
        ├── run.sqlite3
        ├── encoding_request.json
        ├── checkpoints/
        └── computation/
```

### 从结果目录查回 run-records/

例如本次实验名为 `001`。先读 `output/001/details/07_provenance/run_summary.json`，取得完整的 `run_id`，再到工作区 `run-records/<run_id>/` 查相应记录。尖括号内应换成本次真实编号。

| 工作区中的文件或目录 | 用途和核对方法 |
|---|---|
| `run.json` | 查 `parameters.output.value` 指向的实际结果目录。已完成交付时用 `publication.summary_sha256` 和 `publication.artifact_manifest_sha256` 分别核对最终摘要与清单 |
| `run.sqlite3` | 运行事件的持久记录，内部维护或排障时核查阶段进度。日常查结果无需打开 |
| `encoding_request.json` | 本次编码请求，含运行编号、尝试编号、输入与编码身份信息和恢复设置 |
| `checkpoints/` | 编码时的进度索引和已保存特征块。仅在相应流程下存在 |
| `computation/` | 报告生成前保存的计算阶段摘要、清单和清单校验值。与最终交付可能相差工作簿和报告信息 |

执行复用时应仍指向原来的运行编号。另算时以新回显显示的实际路径和新编号为准。若路径、编号或摘要对不上，保留原文件并停止把这两份材料当作同一次运行的证据。

<a id="reference"></a>

## 字段依据

下表列出字段定义所在的引擎模块。

| 需要查的定义 | 源文件或函数 |
|---|---|
| 公开参数及当前预设 | `cli.py` 的 `build_parser`、`api.py` 的默认值、`decision_rules.py` 及 `../config/thresholds.tsv` |
| 输出布局、主表和四张评分表、工作簿 | `result_layout.py` 的 `relative`、`sequence_table.py` 的 `columns` 与 `scoring_columns`、`report.py` 的 `verify_sheet_columns` |
| 输入、分段和注释 | `prediction_inputs.py`、`sequence_io.py`、`length_mode.py` 的 `plan_input` 与 `write_plan`、`output_metadata.py` 的 `write_input_annotations` |
| 特征与硬件、评分与失败 | `embedding.py`、`feature_metadata.py`、`classify.py`、`recover.py` |
| 片段明细与全长统计 | `weighted_aggregate.py` 的 `_fragment_fields`、`write_fragment_scores`、`_counts` 与 `aggregate` |
| 运行摘要、资源、元数据 | `api.py`、`resource_plan.py`、`output_metadata.py`、`model_lineage.py` 和 `reproduction.py` |
| 清单与运行记录 | `artifact_manifest.py` 的 `write_run_artifacts` 和 `write_manifest`、`run_record.py`、`run_events.py`、`result_choice.py` 的 `verify_run` |

[返回主表和工作簿逐列说明](01_原生命令.md#tables) · [返回阈值设置](01_原生命令.md#thresholds)

## 自定义设置和替换来源

`prediction.json` 在 `custom` 模式下另含 `threshold_policy`。`specified` 保留显式值，`source` 区分 `manual` 和 `file`。文件输入保存原始字节的 SHA-256。按 `label_order` 对齐完整的 `stage2_thresholds`。使用 `stage1_threshold` 校验片段与全长的第一阶段，不要固定为 0.5。`run_summary.json` 的 `run_scope` 标明单次或批次，成功替换的 `replaces` 记录前一次编号、输入摘要、清单摘要和原路径。`result_files` 是这次调用的前后统计，不能从旧运行摘要推断本次复用事件。

## 长度检查示例

仅用于区分单条直接输入的长度检查与加权模式的原始全长。下表的通过仅表示长度检查允许继续。

| 输入长度（bp） | 长度参数 | 长度检查 |
|---:|---|---|
| 150 | 默认（10000） | 拒绝 |
| 150 | `--allow-out-of-domain` | 通过 |
| 200 | 默认（10000） | 通过 |
| 10000 | 默认（10000） | 通过 |
| 100000 | `--allow-out-of-domain` | 拒绝 |
| 100000 | `--max-length 100000` | 拒绝 |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | 通过 |
