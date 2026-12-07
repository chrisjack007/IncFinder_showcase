# `v0.5.0rc2-linux.9` 验收回执

Tag `v0.5.0rc2-linux.9`，引擎 `0.5.0rc2.post10`，冻结模型 `0.5.0rc2`。
Conda 修复包。Tag commit/tree：
`8204a291d26887fa9c89f7fc1d8bfdb4f325f0e6` /
`d2e46f8e41b33294e5edca98e8f4d061ed6190e4`。

## 资产

| 资产 | 大小 | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post10-conda-linux-64.tar.gz` | 309,159 | `e397f0cc5636c3edbffcb25e6945f95ebfe24fb709a4aa0e0946e3bbbe33b338` |
| `release.json` | 12,828 | `7f818a830a0e94ff60a6d49ab380098cbcdd0a98d169a213db485fdcb008ad2d` |
| `SHA256SUMS` | 275 | `c494d29a299ac83f67be9d2a526cffee980877e112a85e116888ac05794a2215` |
| `SHA256SUMS.sig` | 314 | `8a9b4f4f68a7826c17c810b74850a9bd8bf78c61807da3d532e940e8968b1145` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

安装包根目录带 `config/contract.json`、`config/thresholds.tsv`；两个独立工具在
`share/incfinder-launcher/tools/`。

## B4 — 矩阵封存与冻结合同

| 用例 | 退出码 |
|---|---:|
| A/A、B/B，无 `--compare` | 0 |
| A/B、B/A，无 `--compare` | 2 |
| A/B、B/A，带 `--compare` | 2 |
| 互相矛盾的 Run 摘要 | 2 |
| 替换矩阵但未重封 | 2 |
| 交换 21 类列序 | 2 |
| 改 Stage 2 阈值 | 2 |
| 缺 `artifact_manifest.json` | 2 |

工具在创建输出前核对 `probabilities.npz`/`prediction.json`/
`features/features.json` 的封存摘要、全部输入摘要、行序和 21 类/阈值合同。
上表负例均用 `.9` 安装包内工具复跑；源码测试另覆盖删除 Run 摘要、交换 features 行序
和无封存矩阵。日志在 `b4/`。

## C1

全 21 类 NA 的正常拒绝接受；一个有限值+20 NA 或 `Inf` 均退出 2。**更正：**
原 `c1/` 两个日志实际是 `probabilities.npz` 摘要不符，不是门控证据；已归档为
`v0.5.0rc2-linux.10/b4/digest-*.log`。真正到达门控的日志是
`v0.5.0rc2-linux.10/c1/na.log`、`gate-partial.log`、`gate-inf.log`。

## B2 — 混合短记录

3 条记录：`long1` 25,000 bp、`long2` 20,000 bp、`short` 148 bp。片段只含两条长记录。
`sequence_results.csv` 保留 3 行原顺序；`short` 为 `skipped_below_minimum`、21 类 NA、
原因 `below_minimum_length`；两条长记录与单独运行一致；带 `--compare` 退出 0、
`mismatches: []`。日志在 `b2/`。

## A1 — 官方样例自检

真实 `.9` 官方样例 `2/2 OK`、退出 0；删任一表最后一行退出 1，`python3 -O` 同样退出 1；
交换两个类别表头退出 1（`class order differs from the frozen contract`）。代码从冻结合同读取 21 类名称并使用显式 `SystemExit`，无 `assert`。日志在 `a1/`。

## A2 — 状态

中文、英文 `.8/post9` 连续实跑是 A2 的通过证据：`docs/acceptance/v0.5.0rc2-linux.8/a2-zh`
与 `a2-en`，均 `2/2 OK`、复算 `PASS`、`mismatches=[]`。

`.6/post7` 本轮**未**连续复验。按审核允许的历史状态登记：
“`.6` 未连续复验，`.8` 已通过”；不声称 `.6` A2 回执。

## 边界

29,477 bp 阳性运行沿用 `.6` 已签收回执，不重跑。无 linux.9 原生包，最后原生启动器为
linux.4。linux.8 保持不可变，仍是旧 B4/B2 行为。
