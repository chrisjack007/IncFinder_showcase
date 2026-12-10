# Sequence splitting / 序列拆分

[中文](#zh-cn) · [English](#en)

<a id="zh-cn"></a>

## 中文规范

### 适用版本与科学范围

本页定义开发中的 `full_length_weighted_v2`，用于下一发行版的序列拆分与加权证据汇总。已发布的 `v0.5.0rc2-linux.13`、`v0.5.0rc2-linux.15` 仍使用 `full_length_weighted_v1`。各版本指南、验收快照和已有运行记录保持其原有含义。

该功能汇总片段模型的支持分并给出候选标签。完整质粒上的分型效力仍待研究验证；调整拆分边界不证明其准确性更高，也不把支持分变成已校准的完整质粒概率。

### 可直接引用的规则

> 每条通过输入格式与序列校验的记录独立处理。短于最小长度的序列跳过并记录原因；位于最小与最大长度之间的序列整条保留；更长的序列从起点按最大长度连续、不重叠地拆分。若最后余段仍达到最小长度，则将其保留为独立片段。若最后余段短于最小长度，则先把前面的最后一个完整片段拆成前、后两半，再把全部余段接到后半段；该完整片段的长度为奇数时，拆半时前半多 1 bp。此前完整片段的边界不变，序列顺序及碱基总数不变。

这里的默认最小长度为 200 bp，最大长度为 10,000 bp。因此 `10,199 bp → 5,000 + 5,199 bp`，`20,199 bp → 10,000 + 5,000 + 5,199 bp`。恰好 200 bp 的尾段不触发拆半。

### 公式

令原序列长度为正整数 `L`，最小、最大片段长度为 `m`、`M`，并令 `L = qM + r`、`q = floor(L / M)`、`0 ≤ r < M`。当前默认值为 `m = 200`、`M = 10,000`。

| 条件 | 按序产生的片段长度 |
| --- | --- |
| `L < m` | 不产生可评分片段；记录跳过原因 |
| `m ≤ L ≤ M` | `L` |
| `L > M` 且 `r = 0` | `q` 个 `M` |
| `L > M` 且 `m ≤ r < M` | `q` 个 `M`，再加 `r` |
| `L > M` 且 `0 < r < m` | `q - 1` 个 `M`，再加 `ceil(M / 2)`、`floor(M / 2) + r` |

短尾情形中，最后两个片段的总长满足 `ceil(M / 2) + floor(M / 2) + r = M + r`。如使用其他上下界，产生的每个片段都必须位于 `[m, M]`；无法满足时应明确拒绝该配置，不得静默换用另一种拆分算法。

### 默认上下界的边界表

| 输入长度（bp） | 开发规则 v2 的片段长度（bp） | 已发布规则 v1 的片段长度（bp） |
| --- | --- | --- |
| 199 | 跳过 | 跳过 |
| 200 | 200 | 200 |
| 9,999 | 9,999 | 9,999 |
| 10,000 | 10,000 | 10,000 |
| 10,001 | 5,000 + 5,001 | 5,001 + 5,000 |
| 10,198 | 5,000 + 5,198 | 5,099 + 5,099 |
| 10,199 | 5,000 + 5,199 | 5,100 + 5,099 |
| 10,200 | 10,000 + 200 | 10,000 + 200 |
| 20,000 | 10,000 + 10,000 | 10,000 + 10,000 |
| 20,199 | 10,000 + 5,000 + 5,199 | 10,000 + 5,100 + 5,099 |
| 100,000 | 10 个 10,000 | 10 个 10,000 |

### 影响与历史复算

v1 先把短尾 `r` 与前面的完整片段 `M` 合并，再分为 `ceil((M + r) / 2)`、`floor((M + r) / 2)`；v2 先对 `M` 拆半，再把 `r` 追加到后半段。两种操作的顺序不同，不能视为同一种方法。

权重仍为 `片段长度 / 原序列长度`，加权公式、门控、阈值和模型文件不属于本次修改范围。短尾情形中的最后两个片段，其序列、坐标和权重改变，embedding、分数及最终候选标签也可能改变。非短尾情形的拆分边界保持原规则。每条原记录独立拆分，不把不同记录拼接为一条序列。

新运行在准备及聚合元数据中记录 `full_length_weighted_v2`。历史复算读取原运行保存的方法身份、片段坐标、权重及分数；v1 产物仍按 `full_length_weighted_v1` 核验与复算。不得把旧方法标记改为 v2，不得用当前默认拆分重新生成旧运行的 prepared 片段并称其为历史复算。需要比较两种规则时，用同一原始输入建立新的 v2 运行，分别保留两个运行的身份与产物。

<a id="en"></a>

## English specification

### Version and scientific scope

This page defines the development method `full_length_weighted_v2` for sequence splitting and weighted evidence aggregation in the next release. Published `v0.5.0rc2-linux.13` and `v0.5.0rc2-linux.15` packages retain `full_length_weighted_v1`. Versioned guides, acceptance snapshots and existing run records keep their original meaning.

The feature aggregates fragment-model support and reports candidate labels. Whole-plasmid typing performance remains under investigation; changing boundaries neither establishes improved accuracy nor makes these support scores calibrated whole-plasmid probabilities.

### Rule for reuse

> Process each record that passes input-format and sequence validation independently. Skip a record shorter than the minimum and record the reason. Keep a record within the inclusive minimum and maximum lengths whole. Split a longer record contiguously from its start into non-overlapping fragments of the maximum length. Keep a final remainder that meets the minimum as a separate fragment. If the remainder is shorter than the minimum, first split the preceding last full fragment into two halves, then append the entire remainder to its second half. For an odd full-fragment length, assign the extra base to the first half before appending the remainder. Earlier full-fragment boundaries, sequence order and total base count remain unchanged.

The default minimum is 200 bp and maximum is 10,000 bp. Thus `10,199 bp → 5,000 + 5,199 bp` and `20,199 bp → 10,000 + 5,000 + 5,199 bp`. A tail of exactly 200 bp does not trigger halving.

### Formula

Let the positive integer original length be `L`, the minimum and maximum fragment lengths be `m` and `M`, and `L = qM + r`, where `q = floor(L / M)` and `0 ≤ r < M`. The current defaults are `m = 200` and `M = 10,000`.

| Condition | Fragment lengths in sequence order |
| --- | --- |
| `L < m` | No scorable fragment; record the skip reason |
| `m ≤ L ≤ M` | `L` |
| `L > M` and `r = 0` | `q` fragments of length `M` |
| `L > M` and `m ≤ r < M` | `q` fragments of length `M`, followed by `r` |
| `L > M` and `0 < r < m` | `q - 1` fragments of length `M`, followed by `ceil(M / 2)` and `floor(M / 2) + r` |

For a short tail, the final two lengths satisfy `ceil(M / 2) + floor(M / 2) + r = M + r`. With other bounds, every resulting fragment must remain within `[m, M]`; reject a configuration that cannot satisfy this constraint instead of silently substituting another splitting algorithm.

### Boundary cases with the default bounds

| Input length (bp) | Development v2 fragment lengths (bp) | Published v1 fragment lengths (bp) |
| --- | --- | --- |
| 199 | Skipped | Skipped |
| 200 | 200 | 200 |
| 9,999 | 9,999 | 9,999 |
| 10,000 | 10,000 | 10,000 |
| 10,001 | 5,000 + 5,001 | 5,001 + 5,000 |
| 10,198 | 5,000 + 5,198 | 5,099 + 5,099 |
| 10,199 | 5,000 + 5,199 | 5,100 + 5,099 |
| 10,200 | 10,000 + 200 | 10,000 + 200 |
| 20,000 | 10,000 + 10,000 | 10,000 + 10,000 |
| 20,199 | 10,000 + 5,000 + 5,199 | 10,000 + 5,100 + 5,099 |
| 100,000 | 10 fragments of 10,000 | 10 fragments of 10,000 |

### Impact and historical recomputation

V1 first combines a short remainder `r` with the preceding full fragment `M`, then splits that block into `ceil((M + r) / 2)` and `floor((M + r) / 2)`. V2 first halves `M`, then appends `r` to the second half. The order of these operations distinguishes the two methods.

Weights remain `fragment length / original length`. The weighting formula, gates, thresholds and model files are outside this change. For short tails, the last two fragment sequences, coordinates and weights change, so embeddings, scores and final candidate labels may change. Other splitting cases keep their existing boundaries. Records are split independently; different original records are never concatenated into one sequence.

New runs record `full_length_weighted_v2` in preparation and aggregation metadata. Historical recomputation reads the original method identity, coordinates, weights and scores; v1 artifacts remain verified and recomputed as `full_length_weighted_v1`. Do not relabel old artifacts as v2 or regenerate their prepared fragments with the current default and call that historical recomputation. To compare the rules, create a new v2 run from the same original input and preserve both run identities and their artifacts.
