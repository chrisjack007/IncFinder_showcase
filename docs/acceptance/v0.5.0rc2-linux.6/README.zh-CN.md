# v0.5.0rc2-linux.6 验收回执

本回执把 GX2-117 的运行绑定到签名的 `.6` Conda 包。本目录文件均从 GX2 复制；`run/` 是计算原件。质控输入是软件质量检查序列，不用于生物学准确率评价。

## 包与模型身份

| 项 | 值 |
|---|---|
| 发行标签 | `v0.5.0rc2-linux.6` |
| Conda 附件 | `incfinder-0.5.0rc2.post7-conda-linux-64.tar.gz` |
| Conda SHA-256 | `cf0df9d24eeadfb93ee6182697a3026f1e22411b368356640bee27624f230b14` |
| 引擎 | `0.5.0rc2.post7` |
| 冻结模型 | `0.5.0rc2` |
| 模型清单 SHA-256 | `e45f15f534f6a16c0dca9f2197b174e0eb872ff5026c3d6e043ba066a79e75aa` |
| 已装引擎包 | `incfinder-0.5.0rc2.post7-py_0.conda`，SHA-256 `4b1b7840df0c3ad6cfc7b43cbf3a6522d93780fbee4d79bb019156dbfad14858` |

运行使用 `/data/s001/build/lw-prefix` 中已安装的 `0.5.0rc2.post7` 引擎，模型只读复用 `/data/s001/transfer_packages/IncFinder_public_0.5.0rc2_261123/models`。

## 长序列运行

| 项 | 值 |
|---|---|
| 输入 | `qc_long_25000.fasta`，25,000 bp |
| 输入 SHA-256 | `f436f388130739b92dade565641f582bedf114b10b253bfd668ff009f7d0f1cc` |
| Run ID | `abce2037-5c9b-40ca-aa02-17f38c482ed7` |
| 开始/完成（UTC） | `2026-12-06T17:36:41Z` / `2026-12-06T17:38:52Z` |
| GPU | Tesla V100-SXM2-16GB |
| 编码器设备 | `model_device`、`input_device`、`output_device` 均为 `cuda:0` |
| 峰值显存字节 | `3163099136` |
| 片段 | `1–10000`、`10001–20000`、`20001–25000`；权重 `0.4`、`0.4`、`0.2` |
| 整条 Stage 1 | `0.41160000562667848` |
| 门控 | `0`（拒绝） |
| 有分数长度占比 | `0` |
| 21 类支持分 | 全部 `NA` |

**状态：整条门控拒绝；21 类有限数值验收保持 PENDING。** 计划层面记录为 `predicted`，但整条 Stage 1 低于 `0.5`，因此没有 Stage 2 支持分。按预登记规则，**不更换序列**以取得通过；本次运行保留为分支证据。

## 可复现核对

- 包内 `incfinder weighted-recompute`：`status: PASS`、`mismatches: []`。
- 独立 `prepare_inc_fragments.py`：生成同样的四个前处理文件，输入摘要一致。
- 独立 `aggregate_inc_scores.py --compare run`：`status: PASS`、`mismatches: []`；`verification.tsv` 有 21 行，因门控拒绝，两列支持分与调用均为 `NA`。
- 独立工具从坐标重算权重，不调用包内聚合函数。

## 错配矩阵

`.6` 包用 `recompute(verify=False)` 跑篡改副本；独立工具跑同一批副本。原始记录见 `mismatch/mismatch.log`。

| 用例 | `.6` 包 | 独立工具 |
|---|---|---|
| 基线 | PASS | PASS（退出 0） |
| 输入 SHA-256 错配 | 拒绝（`Prepared fragments FASTA differs...`） | 拒绝（退出 2） |
| 标签列序错配 | 拒绝（`Fragment Run label order differs...`） | 拒绝（退出 2） |
| 缺 `probabilities.npz` | 拒绝（FileNotFoundError） | 拒绝（退出 2） |
| 片段行序交换 | **PASS（已复现缺陷）** | 拒绝（退出 2，FASTA/表序） |
| 前处理与 Run 交叉配对 | 拒绝（`Prepared fragments FASTA differs...`） | 拒绝（退出 2） |

`.6` 包在更新 prepared 摘要后会接受交换后的 `prepared/fragments.tsv`，因为它从不比较 FASTA 头顺序与预测表顺序。`main` 已在 `weighted_aggregate.validate` 和独立工具中补上该检查；`.6` 包在下一候选包之前仍受影响。这是已复现的代码缺陷，不记为通过。

## 教程状态

修正后的静态教程测试在本地通过（`test_tutorial_flow`、`test_workflow_guides`）：下载集合为 5 件，加权输入为 `examples/sample.fasta`，安装步骤只创建并激活一个新前缀。GX2 固定链接下载已在 `IncFinder_Development_Log/.../固定链接复核.md` 中验证（5 件、3/3 摘要、验签退出 0）。

2026-12-07 在 GX2 空目录重跑两次：第一次 GitHub 固定链接在 314 字节的签名文件上停滞；改用本地签名附件后到达安装步骤，但被上一次尝试遗留的 Conda 锁冲突阻断，`incfinder` 未安装，样例步骤报 `command not found`。这是**环境/网络阻塞**，不是教程命令错误；GX2 空目录教程回执因此为 **PENDING**。需在无并发 Conda 事务的干净主机上重跑，才能把 D1/D2 记为通过。


- `run/`：完整封存 Run（`run_summary.json`、`artifact_manifest.json`、`artifact_manifest.sha256`、`prediction.json`、`probabilities.npz`、`prepared/`、`features/`、`sequence_results.csv`、`fragment_scores.tsv`、`aggregation.json`、日志、工作簿与 sidecar）。
- `prepared-independent/`：独立前处理输出。
- `independent/`：独立后处理输出与 21 行 `verification.tsv`。
- `recompute/`：包内复算输出。
- `prepare-independent.json`、`recompute.json`、`independent.json`、`gpu.txt`、`input.sha256`、`version.txt`、`predict.log`：命令回执。
- `SHA256SUMS`：本回执文件摘要。

## 核对方法

1. 用 `SHA256SUMS` 核对本目录文件。
2. 读 `run/artifact_manifest.sha256` 核对 `run/artifact_manifest.json`，再核对清单内每个产物。
3. 把 `run/prepared/fragments.tsv` 中 `predicted=1` 的行按顺序对应 `run/probabilities.npz`；重算 `weight_i = 片段长度 / 25000`、`P = Σ weight_i * stage1_i`、`R = Σ_{stage1_i >= 0.5} weight_i`。
4. 确认 `P = 0.41160000562667848`、`R = 0`、`gate_pass = 0`、21 类支持分均为 `NA`。
5. 比较 `run/aggregation.json` 与 `independent/aggregation.json` 的数值字段。`.6` 包的 `rules.stage2` 是已知旧文字；独立工具写修正文字，数值与调用不变。

长序列生物学准确率仍需独立标注数据评价；本回执只覆盖计算、切分、封存和可复现性。包级已知问题和下一候选包修复见 [linux.6 勘误](../../errata/v0.5.0rc2-linux.6.zh-CN.md)。
