# `v0.5.0rc2-linux.11` 验收回执

Tag `v0.5.0rc2-linux.11`，引擎 `0.5.0rc2.post12`，冻结模型 `0.5.0rc2`。
Tag commit/tree：`7e7ee22dd7ce9874370b30172511c1c469870580` /
`ef802723c145844c3183375823debdd5a3d5b232`。

## 资产

| 资产 | 大小 | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post12-conda-linux-64.tar.gz` | 311,017 | `33c65a82f7b3ba802f9234668bd1d6ab4a8a2eac233eb97320a6345f6240019d` |
| `release.json` | 12,829 | `e86e1d28c3ca6f9d578875133843c0185290cadbb906f32bb1f5dde3d80c6c37` |
| `SHA256SUMS` | 275 | `396b90d6a1b9e518db691a9ce610603f211e7dee56a79f309c5c559a3839e7a2` |
| `SHA256SUMS.sig` | 314 | `f5f831dabd5092b3fb3247a305f2d8023e1c2356caba718dd17b60715a06c12f` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

## B2 — 阈值调用、有限/NA、计数

| 用例 | 退出码 | 输出 |
|---|---:|---|
| 正确三行混合输入 | 0 | 写出，`PASS`、`mismatches=[]` |
| 支持分 `t+1e-9` vs `t-5e-8`（调用相反） | 1 | 不写 |
| 已评分 `stage1_weighted=NaN` | 1 | 不写 |
| 已评分 `scored_length_ratio=NaN` | 1 | 不写 |
| 跳过行两列填有限数 | 1 | 不写 |
| 短记录支持分有限 | 1 | 不写 |
| 交换/重复/缺 compare | 2 | 不写 |
| Result/final/internal/gate 错置 | 1 | 不写 |

比较要求 `abs_diff <= 1e-7` **且** `software_call`/`independent_call` 相同；
已评分行字段必须有限，跳过行必须 `NA`。命令行回执与 `aggregation.json`
共用 `counts`：`predicted_records` 按原始记录（含重复）计数，
`unique_predicted_records` 和 `duplicates` 另列。源码测试：两条记录加一条重复 →
预测 3、重复 1、唯一 2。

日志：`b2/fields-order-package.log`、`b2/threshold-boundary.log`。

## A1 — dtype

真实 `.11` 官方样例 `2/2 OK`。错误 `Result`/`final_status`、整数 `stage1`、
复数 `gate`、复数 `labels`、复数 `stage1`、`-O` 删行、交换类表头均退出 1，
并指出数组/字段。日志 `a1/classification-dtype.log`。

## B4 / C1

B4 验封代码自 `.10` 未变，证据复制在 `b4/`；C1 门控日志复制在 `c1/`
（NA 0，部分有限/Inf 2）。`.11` 包内为同一套身份/门控代码。

## 文档

`.6` 双语复核步骤改用 `BUNDLE_ROOT`（发行 tarball 解压根）指向工具和
`config`，每次新 `OUT`，第 7 步比较 `"$OUT/aggregation.json"` 与
`long-positive/independent/aggregation.json`。`SHA256SUMS.current` 与当前两份
README 2/2 匹配；短样例照抄命令退出 0 并生成 21 行。

## A2 / 边界

`.8/post9` 中英文 A2 回执继续有效；`.6` 为历史状态，未连续复验。29,477 bp
阳性运行沿用 `.6` 已签收回执，不重跑。linux.10 保持不可变；无 linux.11 原生包，
最后原生启动器为 linux.4。
