# `v0.5.0rc2-linux.12` 验收回执

Tag `v0.5.0rc2-linux.12`，引擎 `0.5.0rc2.post13`，冻结模型 `0.5.0rc2`。
Tag commit/tree：`efdbf728e9e23268f9ccb4cab60b66031314609b` /
`6027dab952b7e38f5596beb62cb0a6d1db0a9910`。

## 资产

| 资产 | 大小 | SHA-256 |
|---|---:|---|
| `incfinder-0.5.0rc2.post13-conda-linux-64.tar.gz` | 311,215 | `6589ef58861413cb54ebd149a42c6c213d498ccece7b5f9ae56bd2f63ae1a87d` |
| `release.json` | 12,829 | `4bd24078921689b9f90042ba32caeb88ea866b12c533ee385f16e90392730917` |
| `SHA256SUMS` | 275 | `a216732d83fe35630376f8cf6ec83772de6ba5c638de1bd1645bcea88c81912b` |
| `SHA256SUMS.sig` | 314 | `1d635f5058bf6423af78f4f842ca354913eda8aa20e5821d25a3d22d86a80ce9` |
| `allowed_signers` | 130 | `25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b` |

## B2 — 签收边界

| 用例 | 退出码 | 输出 |
|---|---:|---|
| 正确三行混合输入 | 0 | 写出 |
| 发布一级分 `0.49999995` 且 `gate_pass=1` | 1 | 不写 |
| 支持分阈值两侧（`t+1e-9` vs `t-5e-8`） | 1 | 不写 |
| 已评分 `stage1_weighted`/`scored_length_ratio=NaN` | 1 | 不写 |
| 跳过行填有限一级分/覆盖率 | 1 | 不写 |
| 片段 `weight=NaN` / `stage1=NaN` | 1 | 不写 |
| 片段缺行/多行/重复 | 1 | 不写 |
| 缺 `aggregation.json` | 2 | 不写 |
| 汇总计数被改 | 2 | 不写 |

日志：`b2/fields-order-package.log`、`b2/threshold-boundary.log`、
`b2/stage1-fragment-aggregation.log`。

## A1 / B4 / C1

A1 dtype 证据为 `.11/post12` 实包日志 `a1/classification-dtype.log`（`.12` 只改独立比较）。
B4 验封和 C1 门控日志自 `.10` 未变，复制在 `b4/`、`c1/`。

## B2/B3 命令

`.6` 双语步骤改为：

- 在解压后的安装包目录 `export BUNDLE_ROOT="$PWD"`；
- `cd` 到回执目录；
- 用 `"$BUNDLE_ROOT/share/incfinder-launcher/tools/aggregate_inc_scores.py"` 和
  `"$BUNDLE_ROOT/config"`；
- 新 `OUT_ROOT/result`；
- 第 7 步比较 `"$OUT/aggregation.json"` 与
  `long-positive/independent/aggregation.json`。

不再使用 `/path/to/...post11` 占位。

## A2 / MVP 边界

CPU 官方 A2 证据为 `.8/post9`；GPU 路径证据为 `.7` 默认 GPU 的 29,477 bp 阳性 Run
`a0703915-9d94-4b35-b762-461986f8c0ca` 与 `.6` Tesla V100 环境记录。`.6` A2 保持历史
未连续复验。29,477 bp 沿用 `.6` 已签收回执，不重跑。linux.11 保持不可变；无 linux.12
原生包，最后原生为 linux.4。
