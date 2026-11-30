# 使用脚本运行

[原生 Linux · 集成脚本 · 全新设备](tutorial.zh-CN.md#linux-script-fresh) · [原生 Linux · 集成脚本 · 复用已有组件](tutorial.zh-CN.md#linux-script-reuse) · [Docker · 集成脚本 · 全新设备](tutorial.zh-CN.md#docker-script-fresh) · [Docker · 集成脚本 · 复用已有组件](tutorial.zh-CN.md#docker-script-reuse)

环境和已校验模型就位后，将启动脚本和 reads.fasta 放在当前目录。本例使用脚本保存的 ct 阈值。 [下载 reads.fasta](examples/reads.fasta)

```bash
bash incfinder-start.zh-CN.sh run reads.fasta  # 按已保存设置对两条记录分型。
```

| 输入记录 | 长度 | Stage1 | Inc 分型 |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | 通过 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | 未通过 | `Inc Unclassified` |

`RESULT_DIR` 是本次新建的目录。打开其中的 `inc_results.csv` 或 `inc_predictions.xlsx`。此次实测阈值为 `ct`。

本次原生 Linux 实测的报告位于工作目录下的 `results/run-20261126-143908-af3d2d37ba56`。 [运行编号与摘要](data/device-runs.json)

[输入、输出与阈值模板](usage.zh-CN.md#input-paths) · [两级阈值对照](research.zh-CN.md#tune-both)

<a id="first-install"></a>
## 首次安装

[incfinder-start.zh-CN.sh](launchers/incfinder-start.zh-CN.sh) · [其他平台与模型授权](downloads.zh-CN.md#install-command)

```bash
bash incfinder-start.zh-CN.sh install  # 安装签名发行包，检查模型并试跑样例。
```

仅输入脚本名可打开交互菜单，选择操作 2 也可完成安装并试跑。 [安装实拍](tutorial.zh-CN.md#linux)

<a id="docker-host"></a>
## 在 Windows 宿主机控制 Docker

```powershell
.\IncFinder-Start.zh-CN.cmd --docker run .\reads.fasta  # 读取宿主机 FASTA，将报告导回宿主机。
```

使用同一启动器设置宿主机结果根目录，末尾的 RESULT_DIR 指向已导出的宿主机目录。 [宿主机输入与导回的报告](tutorial.zh-CN.md#docker)

<a id="settings"></a>
## 更换阈值

```bash
bash incfinder-start.zh-CN.sh config show  # 查看配置文件位置与当前 Mode。
```

```bash
bash incfinder-start.zh-CN.sh config threshold 0.5  # 将后续脚本分析的 21 个第二级阈值统一设为 0.5。
```

再次分析同一文件。第一条仍通过门控，但结果变为 Inc Unclassified。第二条仍为 Inc Unclassified。菜单操作 2 的试跑使用发行默认预测参数。

```bash
bash incfinder-start.zh-CN.sh config threshold ct  # 恢复冻结的逐类阈值。
```

[命令与结果](usage.zh-CN.md) · [完整实拍](tutorial.zh-CN.md)

<a id="script-sample-files"></a>
## 原生 A 实测样例的四份主要结果

中英文指南共用英文原生 A 的这次实测。版本 `0.5.0rc2+cli.1`，阈值模式 `ct`，运行编号 `d7ec94b4-e003-4e6f-b261-5db06e98ec12`。点击文件名即可下载。完整运行目录还含日志、元数据和中间产物。

| 下载文件 | 如何解读 |
| --- | --- |
| [`inc_results.csv`](examples/reports/inc_results.csv) | 共 2 条记录、9 列。`Header` 对应输入记录名，`gate_pass` 表示是否进入第二级，`Result` 给出最终 Inc 分型。 |
| [`inc_predictions.xlsx`](examples/reports/inc_predictions.xlsx) | 在 `Stage1` 查看门控，在 `Stage2_probability` 查看逐类概率，在 `Inc_prediction` 查看逐类判定。`Inc_result` 与 CSV 逐行一致。 |
| [`probabilities.npz`](examples/reports/probabilities.npz) | 数组按输入顺序排列。`stage1` 和 `gate` 给出第一级概率和门控，`stage2` 和 `labels` 均为 2 × 21。第二条记录未通过门控，其 21 个第二级概率均为 `NaN`，在 Excel 中显示为 `NA`。 |
| [`run_summary.json`](examples/reports/run_summary.json) | 可核对 `run_id`、`version`、`input.sha256`、模型清单摘要 `assets.manifest_sha256` 和 `scientific_equivalence`。`prediction` 中的 `stage1_threshold` 为 0.5，`threshold_mode` 为 `ct`，21 个 `stage2_thresholds` 与 `label_order` 顺序对应。 |
