# 命令与结果

<a id="input-paths"></a>
## 选择单个文件或目录

| 输入形式 | 公开 rc2 脚本 / predict | 研究候选版 |
| --- | --- | --- |
| 一个文件，一条或多条记录 | 传入文件路径，相对路径从当前工作目录起算。 | [指定文件并显式设置阈值](research.zh-CN.md#tune-both) |
| 默认输入位置 | 每次指定文件，交互脚本也可提示输入路径。 | 省略路径时读取 ./input/。用 study.toml 中的 input_dir 指定其他目录。 |
| 同一目录含 FASTA 和 FASTQ | 每个文件调用一次启动器。 | 传入目录，按文件名顺序逐个处理顶层受支持文件。 |
| 单个文件内拼接 FASTA 和 FASTQ | 不兼容，请按格式分别保存。 | 同一解析器会拒绝这种输入。 |

同一文件内，每条记录首行的第一个标识符须唯一。FASTQ 质量值会校验，分型使用序列。支持单文件内多条记录和记录折行，按 .gz 后缀识别 gzip。研究版扫描目录时识别 .fa、.fas、.fasta、.fna、.fq、.fastq 及其 .gz 形式，后缀不区分大小写。显式指定的普通文件按内容识别 FASTA 或 FASTQ。

```bash
bash incfinder-start.zh-CN.sh run "$PWD/input/reads.fasta"  # 指定单个输入文件的位置并分型。
```

```bash
(set -e; for f in mixed/*; do bash incfinder-start.zh-CN.sh run "$f"; done)  # 逐个处理只含输入文件的目录，出现错误即停止本批次。
```

这条 Bash 循环适用于只含输入文件的非空目录，可处理带空格的文件名。编码参数 batch size 控制每批编码的记录数，目录批处理按文件分开运行。

<a id="output-paths"></a>
## 选择结果位置与目录结构

| 入口 | 默认或必填输出 | 指定结构 |
| --- | --- | --- |
| 脚本 | `~/IncFinder/results/v0.5.0rc2/<platform>/run-…/` | 设置结果根目录，启动器在下面为每次运行新建 run-… 子目录。 |
| `predict -o` | 公开 rc2 原生命令要求 -o。 | 指定尚未存在的精确目录，例如 results/study-A/sample-01。 |
| 首次设置后的原生 B | 在首次设置保存的根目录下新建 run-…，默认提示为 `~/IncFinder/results/<版本>/native/`。 | 显式传 -o 和本次预览确认可指定运行目录。 |
| `research` | `./results/run-…/file-0001/` | TOML 的 results_dir 设置根目录，-o 指定本次新建目录。batch_summary.json 将每个 file 编号映射回源文件。 |

```bash
bash incfinder-start.zh-CN.sh config results "$PWD/results/study-A"  # 保存脚本后续运行的项目结果根目录。
```

```bash
incfinder predict input/reads.fasta -o results/study-A/sample-01 --allow-encoder-drift  # 将原生 CSV、Excel、概率及摘要直接写入 sample-01。
```

<a id="launcher-cutoffs"></a>
## 在脚本中单次设阈值，或导入阈值表

```bash
bash incfinder-start.zh-CN.sh run input/reads.fasta --threshold 0.5  # 仅本次运行将第二级 21 类截点统一设为 0.5。
```

```bash
bash incfinder-start.zh-CN.sh config export cutoffs.tsv  # 将当前 21 类阈值导出到新的 TSV 文件。
```

编辑 threshold 列，保留全部类别及顺序。四列表头依次为 model_key、label_order、label_name、threshold。

```bash
bash incfinder-start.zh-CN.sh config import cutoffs.tsv  # 保存该表，后续各文件及上面的批处理循环共用它。
```

```bash
bash incfinder-start.zh-CN.sh config show  # 查看配置位置、模式及结果根目录。
```

采用自定义表时，启动器先在 RESULT_DIR 写入 ct 结果，再在 CUSTOM_DIR 指向的 review-… 目录写入 custom_results.csv 和 custom_results.xlsx。rc2 第一级固定为 0.5。调整第一级请使用独立研究候选版。 [两级阈值对照](research.zh-CN.md#tune-both)

在实拍的混合格式批次中，仅将 IncFIB 从 0.43 改为 0.50，两份自定义报告中 889 bp 记录都变为 IncFIA;IncFII。 [查看配置与报告前后的变化](tutorial.zh-CN.md#launcher-template-gallery) · [脚本实测回执](data/launcher-template-runs.tsv)

```bash
bash incfinder-start.zh-CN.sh config threshold ct  # 为后续脚本运行恢复冻结的逐类阈值。
```

<a id="tasks"></a>
## 校验模型或查看指定结果行

```bash
incfinder models verify  # 按已配置的位置校验冻结模型文件的摘要。
```

```bash
incfinder lineage run-01 --row 0  # 读取 run-01 中第一条结果的来源记录。
```

<a id="cutoffs"></a>
## 单次更换原生阈值

```bash
incfinder predict reads.fasta -o run-u05 --allow-encoder-drift --threshold-mode u05  # 将第二级阈值统一设为 0.5，写入新目录。
```

| 输入记录 | 第一级门控 | ct | u05 |
| --- | --- | --- | --- |
| test_frag_000000001 | 通过 | IncFIA;IncFIB;IncFII | Inc Unclassified |
| test_frag_000000002 | 未通过 | Inc Unclassified | Inc Unclassified |

NTv3 将每条 DNA 序列编码为特征。第一级随机森林以 0.5 为截点决定哪些记录进入第二级。第二级随机森林给出 21 个质粒不相容群的概率，一条记录可以同时达到多个类别的阈值。

ct 使用冻结的逐类阈值。u05 将 21 个第二级阈值都设为 0.5。第一条样例在 u05 下仍通过第一级，但第二级各类概率均未达到 0.5。未通过门控的记录没有第二级概率，在 NPZ 中记为 NaN。

<a id="files"></a>
## 原生 A 实测样例的四份主要结果

中英文指南共用英文原生 A 的这次实测。版本 `0.5.0rc2+cli.1`，阈值模式 `ct`，运行编号 `d7ec94b4-e003-4e6f-b261-5db06e98ec12`。点击文件名即可下载。完整运行目录还含日志、元数据和中间产物。

| 下载文件 | 如何解读 |
| --- | --- |
| [`inc_results.csv`](examples/reports/inc_results.csv) | 共 2 条记录、9 列。`Header` 对应输入记录名，`gate_pass` 表示是否进入第二级，`Result` 给出最终 Inc 分型。 |
| [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) | 在 `Stage1` 查看门控，在 `Stage2_probability` 查看逐类概率，在 `Inc_prediction` 查看逐类判定。`Inc_result` 与 CSV 逐行一致。 |
| [`probabilities.npz`](examples/reports/probabilities.npz) | 数组按输入顺序排列。`stage1` 和 `gate` 给出第一级概率和门控，`stage2` 和 `labels` 均为 2 × 21。第二条记录未通过门控，其 21 个第二级概率均为 `NaN`，在 Excel 中显示为 `NA`。 |
| [`run_summary.json`](examples/reports/run_summary.json) | 可核对 `run_id`、`version`、`input.sha256`、模型清单摘要 `assets.manifest_sha256` 和 `scientific_equivalence`。`prediction` 中的 `stage1_threshold` 为 0.5，`threshold_mode` 为 `ct`，21 个 `stage2_thresholds` 与 `label_order` 顺序对应。 |

<a id="equivalence"></a>
## 核对不同入口的科研结果

在保留的历史 WSL2 回执中，对同阈值的 17 对运行逐项比较。输入、模型和 CPU 参数相同，两级有限概率的最大绝对差分别为 0 和 0，门控、缺失位置和最终标签的变化数均为 0。移除模型环境变量后，B 还从首次设置中找到了模型并完成同样的预测。原始序列新编码的科研预览状态记录于各次运行摘要。

[运行编号与报告摘要](data/native-cli-runs.tsv) · [概率与判定对照](data/native-cli-comparisons.tsv)

[样例每行的 21 类概率](data/native-cli-probabilities.tsv) · [兼容性检查与安装包身份](data/cli-validation.json)

[硬件与性能基准](benchmark.zh-CN.md) · [模型卡、签名与标签来源](downloads.zh-CN.md#assets)


本轮原生 Linux 每种语言实测一次 A、连续两次 B。两次 B 各生成新的结果目录。已逐行核对门控、两级概率、最终标签、模型身份及实际阈值。 [原生 Linux 回执](data/linux-candidate-runs.json)

<a id="resource-options"></a>
## 预演、预计算特征与续跑

```bash
incfinder predict reads.fasta -o run-01 --dry-run  # 写入运行目录前查看预测资源计划。
```

```bash
incfinder predict reads.fasta -o run-features --features-dir features  # 用身份匹配的 features.npy 与 features.json 跳过编码。
```

```bash
incfinder predict reads.fasta -o run-resumed --allow-encoder-drift --resume-run-id "$RUN_ID"  # 将 RUN_ID 设为本机中断运行的编号，复用校验通过的编码批次。
```

保持输入、模型、编码参数和运行状态目录一致。新完成的运行有独立的摘要。
