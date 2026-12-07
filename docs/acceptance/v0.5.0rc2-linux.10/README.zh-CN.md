# `v0.5.0rc2-linux.10` 验收回执

Tag `v0.5.0rc2-linux.10`，引擎 `0.5.0rc2.post11`，冻结模型 `0.5.0rc2`。
Tag commit/tree：`52173e32d02e62a66efb7f1e24e5bd4f708923c5` /
`1d8bd4e78a29e712953dcc1d5eb9dfe6e6f8283b`。

## 资产

| 资产 | 大小 | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post11-conda-linux-64.tar.gz` | 310,662 | `a48c29ff313b33400c3298422484a9997ddfdf09a16650dfd8af844723322bb9` |
| `release.json` | 12,829 | `1049d835be67b379afe40ef5c90798002e05f71cfa938a1f9b98dad4a288258b` |
| `SHA256SUMS` | 275 | `dfb2675cab6713f04bc784c040455404fb69e2a631a638b07f7d37fa716438b3` |
| `SHA256SUMS.sig` | 314 | `7dea3264821f4fdb560fa1c35c64f03f48e80625dcc571ce0a823eb7a0deec12` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

## B2 — 比较结构与最终字段

| 用例 | 退出码 | 输出 |
|---|---:|---|
| 正确三行混合输入 | 0 | 写出，`PASS`、`mismatches=[]` |
| 短记录填有限支持分 | 1 | 不写 |
| 交换两行 | 2 | 不写 |
| 重复行 | 2 | 不写 |
| 反转 `gate_pass` | 1 | 不写 |
| 错置 `Result`/`final_status`/`internal_status` | 1 | 不写 |
| 缺待比较 CSV | 2 | 不写 |

比较前先核对行数、唯一 ID、原始顺序；再核对 `Result`、`final_status`、
`gate_pass`、`internal_status`、`predicted_label_count`、`predicted_labels`
及 21 类支持分/缺失位置。日志 `b2/fields-order-package.log`。

## B4 — 实际身份文件

| 用例 | 退出码 | 输出 |
|---|---:|---|
| 原件 | 0 | 写出 |
| 封存后改 `aggregation.json` | 2 | 不写 |
| 删 features、改备用 `inc_results.csv` | 2 | 不写 |
| 缺 `artifact_manifest.sha256` | 2 | 不写 |
| A/B、B/A，无/有 `--compare` | 2 | 不写 |

工具强制要求 `artifact_manifest.sha256`，并把实际输入源
（`aggregation.json` 或 `prediction.json`）和行身份源
（`features/features.json` 或备用 CSV）与清单核对。日志
`b4/identity-package.log`、`b4/digest-partial.log`、`b4/digest-inf.log`。

## A1 — 最终分类与 dtype

真实 `.10` 官方样例 `2/2 OK`、退出 0。交换 `Result`（1）、交换
`final_status`（1）、`stage1` 存为整数（1）、`python3 -O` 删行（1）、交换类表头（1）。
自检从冻结参考推导 `Result`、`final_status`、`predicted_label_count`、
`gate_pass`、`internal_status`，并要求 `stage1/stage2` 为浮点、
`gate/labels` 为整数/布尔。日志 `a1/classification-dtype.log`。

## C1 — 门控证据

`c1/na.log` 到达门控并退出 0；`c1/gate-partial.log`、`c1/gate-inf.log` 退出 2，
错误为 `gate-rejected fragment has a partial finite Stage 2`。旧摘要不符日志在
`b4/digest-*.log`。

## A2 / 边界

中文、英文 `.8/post9` A2 回执继续有效：
`docs/acceptance/v0.5.0rc2-linux.8/a2-zh`、`a2-en`。`.6` 为历史状态，未连续复验。

29,477 bp 阳性运行沿用 `.6` 已签收回执，不重跑。linux.9 保持不可变；无 linux.10
原生包，最后原生启动器为 linux.4。
