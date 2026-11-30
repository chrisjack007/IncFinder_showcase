# 使用原生命令

[原生 Linux · 原生命令 · 全新设备](tutorial.zh-CN.md#linux-cli-fresh) · [原生 Linux · 原生命令 · 复用已有组件](tutorial.zh-CN.md#linux-cli-reuse) · [Docker · 原生命令 · 全新设备](tutorial.zh-CN.md#docker-cli-fresh) · [Docker · 原生命令 · 复用已有组件](tutorial.zh-CN.md#docker-cli-reuse)

激活已安装 IncFinder 的环境，准备好已校验的模型，将 reads.fasta 放在当前目录。 [下载 reads.fasta](examples/reads.fasta)

<a id="native-a"></a>
## A · 显式指定结果目录

公开版 v0.5.0rc2 和本地候选版均支持。请选择尚未存在的输出目录。

```bash
incfinder predict reads.fasta -o run-01 --allow-encoder-drift  # 接受本次新编码的科研预览，将结果保存到 run-01。
```

| 输入记录 | 长度 | Stage1 | Inc 分型 |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | 通过 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | 未通过 | `Inc Unclassified` |

打开 `run-01/inc_results.csv` 或 `run-01/inc_predictions.xlsx`。本次采用默认阈值模式 `ct`。

本次实测目录　`run-01`　[查看 A 的终端实拍](tutorial.zh-CN.md#live-a) · [运行编号与报告摘要](data/linux-candidate-runs.json)

<a id="native-b"></a>
## B · 沿用首次设置

需要本地候选构建 `0.5.0rc2+cli.1`，且已完成 `incfinder setup`。

```bash
incfinder predict reads.fasta  # 在保存的结果根目录中新建独立运行。
```

| 输入记录 | 长度 | Stage1 | Inc 分型 |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | 通过 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | 未通过 | `Inc Unclassified` |

根据终端最后的结果目录找到 `inc_results.csv` 和 `inc_predictions.xlsx`。下面两次运行均采用 `ct`。

| 运行 | 实际结果目录 |
| --- | --- |
| 第一次 | `~/IncFinder/results/0.5.0rc2+cli.1/native/run-20261126-074619-e47679650dfb4e3bb91ac1e281b90d7b` |
| 第二次 | `~/IncFinder/results/0.5.0rc2+cli.1/native/run-20261126-074903-00207fc8a3f2467aa014a15c20e7fd25` |

[两次 B 运行实拍](tutorial.zh-CN.md#live-b) · [首次设置说明](#native-setup) · [运行编号与报告摘要](data/linux-candidate-runs.json)

<a id="native-setup"></a>
## 设置原生短命令

在独立环境安装并激活候选版本，依次确认模型目录、结果根目录，以及对此版本科研预览的选择。预览确认默认选否。 [安装候选版](downloads.zh-CN.md#candidate)

```bash
incfinder setup  # 保存模型位置、结果根目录以及本版本的原始序列编码预览选择。
```

设置时核对模型文件大小并打印 native.json 的路径。每次预测仍会校验冻结文件的 SHA-256。Linux 使用 $XDG_CONFIG_HOME/incfinder 或 ~/.config/incfinder，Windows 使用 %APPDATA%\incfinder。再次运行 setup 可以修改设置。新编码需要当前版本有效的预览确认。

<a id="audit"></a>
## 核对本次科研记录

两种原生写法默认使用 CPU、FP32、批大小 1、线程 4、RF 任务 1 和 ct。可在单次原生调用中显式选择 u05。启动器另存其参数。标准输出为 JSON，候选版还在标准错误流打印实际阈值模式以及本次已生成报告的路径。

[命令与结果](usage.zh-CN.md) · [原生 A 和 B 实拍](tutorial.zh-CN.md#native-captures) · [概率与判定对照](data/native-cli-comparisons.tsv)

<a id="project-runs"></a>
## 项目输入和双层阈值设置

独立研究候选版支持项目默认输入目录、目录批处理和两级阈值。每个输入文件产生一份 rc2 默认设置结果和一份研究对照。

[输入、输出与阈值模板](usage.zh-CN.md#input-paths) · [两级阈值对照](research.zh-CN.md#tune-both)

<a id="cli-sample-files"></a>
## 原生 A 实测样例的四份主要结果

中英文指南共用英文原生 A 的这次实测。版本 `0.5.0rc2+cli.1`，阈值模式 `ct`，运行编号 `d7ec94b4-e003-4e6f-b261-5db06e98ec12`。点击文件名即可下载。完整运行目录还含日志、元数据和中间产物。

| 下载文件 | 如何解读 |
| --- | --- |
| [`inc_results.csv`](examples/reports/inc_results.csv) | 共 2 条记录、9 列。`Header` 对应输入记录名，`gate_pass` 表示是否进入第二级，`Result` 给出最终 Inc 分型。 |
| [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) | 在 `Stage1` 查看门控，在 `Stage2_probability` 查看逐类概率，在 `Inc_prediction` 查看逐类判定。`Inc_result` 与 CSV 逐行一致。 |
| [`probabilities.npz`](examples/reports/probabilities.npz) | 数组按输入顺序排列。`stage1` 和 `gate` 给出第一级概率和门控，`stage2` 和 `labels` 均为 2 × 21。第二条记录未通过门控，其 21 个第二级概率均为 `NaN`，在 Excel 中显示为 `NA`。 |
| [`run_summary.json`](examples/reports/run_summary.json) | 可核对 `run_id`、`version`、`input.sha256`、模型清单摘要 `assets.manifest_sha256` 和 `scientific_equivalence`。`prediction` 中的 `stage1_threshold` 为 0.5，`threshold_mode` 为 `ct`，21 个 `stage2_thresholds` 与 `label_order` 顺序对应。 |
