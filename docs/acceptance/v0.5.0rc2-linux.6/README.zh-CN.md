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

## 阳性长序列运行（V1b PASS）

第二个 V1 样本是一条**完整阳性质粒**，在 `.6` 运行前按固定规则选定：冻结 holdout 元数据中 `original_length_bp >= 25,000` 且至少有一个非 `No_Inc` 标签的最短完整质粒。选中 `CP178569.1`（Klebsiella pneumoniae KP09 质粒 pKP09-5），29,477 bp，冻结 holdout 片段标签为 **IncR**。序列从 NCBI nuccore accession `CP178569.1` 下载，保存在 `long-positive/CP178569.1.fasta`，文件 SHA-256 为 `6f7ac49d1e643c2871253a3285e2b3a812b3db44c9564f24d3013117e9c04a07`。

| 项 | 值 |
|---|---|
| Run ID | `331ff8cd-fdb3-4144-8ec9-194f42b89d0e` |
| 输入 | `CP178569.1`，29,477 bp |
| 独立标签 | IncR（冻结 holdout 片段标签） |
| 片段 | `1–10000`、`10001–20000`、`20001–29477` |
| 权重 | `0.33924754893645892`、`0.33924754893645892`、`0.32150490212708216` |
| 片段 Stage 1 | `0.91399997472763062`、`0.98000001907348633`、`0.80800002813339233` |
| 整条 Stage 1 | `0.90231082554640318` |
| 门控 | `1`（通过） |
| 有分数长度占比 | `1` |
| 21 类支持分 | 全部有限 |
| 调用 | IncR（1 个标签） |
| 包内复算 | `PASS`、`mismatches: []` |
| 独立比较 | `PASS`、`mismatches: []`，21/21 行 `match`，`abs_diff = 0` |

这关闭了签名 `.6` 包的全长 21 类数值验收。此前的 25,000 bp 合成质控运行保留在 `long-sequence/`，作为门控拒绝路径的分支证据，**不是**本次验收运行。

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

用签名 `environments/linux-64.lock` 和文档中的 `conda create --prefix ...
--file ...` 命令创建了两个独立前缀：`env-zh`、`env-en`。两边都用
`bash install.sh` 安装签名 `.6` 包（标准 Conda 确认以非交互方式提供）；
`incfinder version` 均为 `0.5.0rc2.post7`。

GX2 的 GitHub 固定链接传输在 314 字节的 `SHA256SUMS.sig` 上停滞，因此本次
五个附件的下载检查使用**本地签名附件**（`3/3 OK`、验签退出 0）。同一
五个附件集合与既有 GX2 固定链接回执
（`IncFinder_Development_Log/.../固定链接复核.md`）覆盖下载契约；修正页面的
下载清单另由 `test_tutorial_flow` 静态检查。

| 语言 | 前缀 | 官方样例 | 加权 Run | 复算 |
|---|---|---|---|---|
| zh-CN | `env-zh` | `2/2 OK` | `e5bfec1e-9326-41b1-a523-3c9d2cd92d98` | `PASS`、`mismatches: []` |
| en | `env-en` | `2/2 OK` | `cffcf336-21ad-4bf1-896e-57fed85c4794` | `PASS`、`mismatches: []` |

官方样例核对使用修正页面的内联比较：把本次 `run_summary.json`、
`probabilities.npz`（Stage 2 缺失掩码）和 `inc_label_predictions.csv` 与包内
冻结 Linux `ct` 数组逐项比较。原始日志、Run ID、输出路径以及复制过来的
official/weighted Run 位于 `tutorial-zh/`、`tutorial-en/`。

由于 GX2 传输停滞，没有从固定链接逐字重跑空目录 shell；前缀创建、安装、
样例和加权命令在两个独立前缀上执行，下载清单由本地签名附件、既有固定链接
回执和静态测试覆盖。该替代检查如实记录，不冒充逐字固定链接运行。


- `long-positive/run/`：完整封存 Run（`run_summary.json`、`artifact_manifest.json`、`artifact_manifest.sha256`、`prediction.json`、`probabilities.npz`、`prepared/`、`features/`、`sequence_results.csv`、`fragment_scores.tsv`、`aggregation.json`、日志、工作簿与 sidecar）。
- `prepared-independent/`：独立前处理输出。
- `independent/`：独立后处理输出与 21 行 `verification.tsv`。
- `recompute/`：包内复算输出。
- `prepare-independent.json`、`recompute.json`、`independent.json`、`gpu.txt`、`input.sha256`、`version.txt`、`predict.log`：命令回执。
- `SHA256SUMS`：历史签发快照；当前 README 用 `SHA256SUMS.current` 核对。

## 核对方法

1. `SHA256SUMS` 是历史签发快照；当前 `README.md`、`README.zh-CN.md` 的摘要见 `SHA256SUMS.current`。保留 `SHA256SUMS` 用于原始证据文件。
2. 读 `long-positive/run/artifact_manifest.sha256` 核对 `long-positive/run/artifact_manifest.json`，再核对清单内每个产物。
3. **29,477 bp** 验收 Run 的独立材料：
   - prepared：`long-positive/prepared-independent/{prepare.json,records.tsv,fragments.tsv,fragments.fasta}`；
   - Run：`long-positive/run/{prediction.json,probabilities.npz,features/features.json,artifact_manifest.json,artifact_manifest.sha256}`；
   - 片段输入摘要：`prepare.json` 与 `long-positive/run/aggregation.json.fragment_run.input_sha256`；
   - 矩阵封存摘要：`artifact_manifest.json` 中 `probabilities.npz` 条目；
   - 有序行身份：`features/features.json.records`。
4. 把 `predicted=1` 片段按顺序映射到概率行；用原长 **29,477** 作分母：`weight_i = 片段长度 / 29477`、`P = Σ weight_i * stage1_i`、`R = Σ_{stage1_i >= 0.5} weight_i`。确认 `P = 0.90231082554640318`、`R = 1`、21 类支持分均有限；`long-positive/independent/verification.tsv` 21 行，表内 `abs_diff` 全为 `0`，另一次独立核算的最大绝对差为 `2.78e-17`，调用/顺序一致。
5. 合成 **25,000 bp** 分支用分母 `25000`：`P = 0.41160000562667848`、`R = 0`、`gate_pass = 0`、21 类 `NA`；它是分支证据，不是验收 Run。
6. 用修复后的独立工具复现 29,477 bp。在 `v0.5.0rc2-linux.6` 回执目录执行；`BUNDLE_ROOT` 是发行 tarball 的解压根，不是 `$CONDA_PREFIX`：
```bash
# 1) In the extracted post14 installer directory:
export BUNDLE_ROOT="$PWD"
# 2) In the IncFinder_showcase checkout root:
cd "$(git rev-parse --show-toplevel)"
ROOT="$PWD/docs/acceptance/v0.5.0rc2-linux.6"
OUT_ROOT="$(mktemp -d /tmp/incfinder-rehearsal.XXXXXX)"
OUT="$OUT_ROOT/result"
python3 "$BUNDLE_ROOT/share/incfinder-launcher/tools/aggregate_inc_scores.py" \
  --prepared "$ROOT/long-positive/prepared-independent" \
  --fragment-run "$ROOT/long-positive/run" \
  --output "$OUT" \
  --compare "$ROOT/long-positive/run" \
  --contract "$BUNDLE_ROOT/config"
python3 -c 'import csv,sys; rows=list(csv.DictReader(open(sys.argv[1],encoding="utf-8-sig"),delimiter="\t")); vals=[float(r["abs_diff"]) for r in rows if r["abs_diff"] not in ("NA","")]; print("no finite support scores" if not vals else max(vals))' "$OUT/verification.tsv"
```
   工具在写输出前核对清单自封、全部已声明输入摘要、features 行序及冻结的 21 类/阈值合同。
**889/901 bp 短样例演练**（同一 checkout）：
```bash
SHORT="$ROOT/../v0.5.0rc2-linux.13/short-889-901"
SHORT_OUT="$(mktemp -d /tmp/incfinder-short.XXXXXX)/result"
python3 "$BUNDLE_ROOT/share/incfinder-launcher/tools/aggregate_inc_scores.py" \
  --prepared "$SHORT/run/prepared" \
  --fragment-run "$SHORT/run" \
  --output "$SHORT_OUT" \
  --compare "$SHORT/run" \
  --contract "$BUNDLE_ROOT/config"
```
退出 0，保留 2 行（889、901 bp），42/42 逐类行。

7. 比较 `"$OUT/aggregation.json"` 与 `long-positive/independent/aggregation.json` 的数值字段。`.6` 包的 `rules.stage2` 是已知旧文字；独立工具写修正文字，数值与调用不变。

长序列生物学准确率仍需独立标注数据评价；本回执只覆盖计算、切分、封存和可复现性。包级已知问题和下一候选包修复见 [linux.6 勘误](../../errata/v0.5.0rc2-linux.6.zh-CN.md)。

**A2 状态（返修意见 4）**：本轮未对 `.6/post7` 教程做连续复验；`.6` 页面登记为历史状态：
“`.6` 未连续复验，`.8` 已通过”。A2 的通过证据是 `.8/post9` 的中英文回执
`docs/acceptance/v0.5.0rc2-linux.8/a2-zh` 与 `a2-en`；不声称 `.6` A2 回执。

