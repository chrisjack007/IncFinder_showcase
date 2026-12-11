# `v0.5.0rc2-linux.13` 验收回执

Tag `v0.5.0rc2-linux.13`，引擎 `0.5.0rc2.post14`，冻结模型 `0.5.0rc2`。

## B2 — 整套 Run 签收

| 用例 | 退出码 | 输出 |
|---|---:|---|
| 正确混合输入 | 0 | 写出 |
| 已评分片段某类 `NaN` | 1 | 不写 |
| 片段 `weight=NaN` / `stage1=NaN` | 1 | 不写 |
| 片段缺/多/重复行 | 2 | 不写 |
| `fragment_run.run_id` 错误 | 2 | 不写 |
| 删除 `counts` | 2 | 不写 |
| `predicted_records` 错误 | 2 | 不写 |
| 输出 SHA-256 错误 | 2 | 不写 |
| 一级分 `0.49999995` + `gate_pass=1` | 1 | 不写 |
| 支持分阈值两侧 | 1 | 不写 |

日志：`b2/stage1-fragment-aggregation.log`、
`b2/identity-fragment-support.log`、`b2/fields-order-package.log`、
`b2/threshold-boundary.log`。

## A1 / B4 / C1

A1 dtype 证据为 `.12/post13` 的 `a1/classification-dtype.log`；B4 验封和 C1 门控
证据自 `.10` 未变，复制在 `b4/`、`c1/`。

## 文档

`.6` 步骤使用真实 `post14` 解压根、仓库根和新的 `OUT`；全 `NA` 最大误差命令输出
`no finite support scores`。短样例（889/901 bp）与长例（29,477/25,000 bp）分列。

## 短样例 889/901\n\n`short-889-901/` 记录两条短记录（889 bp、901 bp）、中英文命令日志（`zh/`、`en/`）、退出 0 和 42/42 逐类行。该夹具派生自已签收的 `.8` weighted 短 Run；仅添加本地 `run_id` 并重封清单。\n\n## 边界

GPU 路径：`.7` 29,477 bp 默认 GPU Run `a0703915-9d94-4b35-b762-461986f8c0ca`
与 `.6` V100 记录。CPU 官方 A2：`.8/post9`。`.6` A2 历史状态。29,477 bp 不重跑。
linux.12 不可变；无 linux.13 原生包，最后原生 `.4`。

