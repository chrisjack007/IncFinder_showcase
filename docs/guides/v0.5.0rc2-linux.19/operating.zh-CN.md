# 运行、设备与结果

[安装](README.zh-CN.md) · [CLI 参考](cli.md) · [科研与复现](research.md) · [版本与归档](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.zh-CN.md)

本指南适用于已安装的 `v0.5.0rc2-linux.19`（引擎 `0.5.0rc2.post20`）。先用版本命令确认入口。

<!-- step:operating-install needs:setup expect:engine version -->

```bash
incfinder version
incfinder doctor --model-dir "$INCFINDER_MODEL_DIR"
```

`doctor` 会报告模型、编码器和依赖状态；模型缺失时按提示登录获准的 Hugging Face 账号并下载。

## 设备选择

- 默认使用 CUDA。没有可用 GPU 时命令以非零码退出，不会静默改用 CPU。
- 本安装包锁定 CUDA 12.9 运行时；没有 NVIDIA 驱动的主机无法安装，需要 CPU 构建。
- 显式 `--device cpu` 在有驱动的主机上改用 CPU 重跑同一输入。
- `--batch-size`、`--threads`、`--jobs` 控制显存/内存与并行度；CPU 上建议 `--batch-size 1`。

## 长度分流

| 输入长度（bp） | 长度参数 | 长度检查 |
|---:|---|---|
| 150 | 默认（10000） | 拒绝 |
| 150 | `--allow-out-of-domain` | 通过 |
| 200 | 默认（10000） | 通过 |
| 10000 | 默认（10000） | 通过 |
| 100000 | `--allow-out-of-domain` | 拒绝 |
| 100000 | `--max-length 100000` | 拒绝 |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | 通过 |

加权模式按原序列长度处理：短于 200 bp 跳过并保留原因；200–10,000 bp（含端点）整条预测；更长记录从起点连续拆分。末尾剩 1–199 bp 时，先将前一个完整片段拆成两半，再将全部余段追加到后半段。更早的片段保留原坐标。例如 `10,001 → 5,000 + 5,001`。余段恰好 200 bp 时独立成段。去重对象是同向、规范化后完全相同的**整条原序列**；不同坐标上的相同片段各自保留权重。任一必需片段不可评分，原记录及其重复记录均为 `incomplete/NA`；片段正常评分但未过门控不属于不可评分。

计算式：

- `weight_i = 片段长度_i / 原序列长度`。
- `stage1_weighted = Σ weight_i * stage1_i`，对全部计划片段求和。
- 若 `stage1_weighted >= 0.5`，`support_c = Σ_{stage1_i >= 0.5} weight_i * stage2_{i,c}`，`scored_length_ratio = Σ_{stage1_i >= 0.5} weight_i`。
- 原序列长度已经在 `weight_i` 中，Stage 2 求和不再除以原长。
- 未过门控的片段贡献零并保留 `NA`；失败片段使整条记录 `incomplete`。

## 加权运行

<!-- step:operating-run needs:operating-install expect:length_mode weighted -->

```bash
run_dir=$(mktemp -d)
incfinder predict reads.fastq \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cuda
```

普通模式去掉 `--length-mode weighted` 即可；输出契约与早期版本一致。

## 输出

先看终端的 `Output:`，在本次输出目录中按下表选主表。若有 `Main table:` 提示，可直接打开所示路径。上例为 `$run_dir/weighted/sequence_results.csv`。目录批处理先查看 `runs.tsv`，再按成功行的 `output` 进入子目录。

| 模式 | 每条原始记录一行的主表 | 若生成 `inc_predictions.xlsx`，对应的工作表 |
|---|---|---|
| `direct` | `inc_results.csv` | `Inc_result` |
| `weighted` | `sequence_results.csv` | `Sequence_results` |

`Stage1`、`Stage2_probability`、`Inc_prediction` 和 `Inc_result` 在直接模式下按原始记录排列，在加权模式下按片段排列。加权模式的 `inc_results.csv` 行数为 `fragment_count`，不能用作原始记录数。

在 `run_summary.json` 的 `weighted.counts` 中，`record_count = predicted_records + incomplete + skipped_below_minimum`。重复行（`duplicates`）已计入各自状态。完成率的分母为全部原始记录，统计已完成记录中的命中比例时只用 `predicted_records` 做分母。分母为零时比例记为 `NA`。

`predicted_label_count` 为 0 表示已完成但零命中，包括一级未通过。未完成或跳过时为 `NA`。未知参考不能计作阴性。若整个输入都没有可处理片段，只返回跳过说明，不生成主表。

- `fragment_scores.tsv`、`aggregation.json`：片段明细与聚合血缘。
- `run_summary.json`、`artifact_manifest.json`：运行身份、参数、输入与产物摘要。
- `probabilities.npz`、`prepared/`：计算中间产物，复算只读依赖。

## 内置重放与独立复算

<!-- step:operating-recompute needs:operating-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

`status: PASS` 且 `mismatches: []` 表示封存产物可由本包重放出同一聚合。任何输入、片段或权重被改写都会导致校验失败。

在已激活的环境中调用随包的两个独立工具。用本次加权运行的原始输入准备片段，并和同一 Run 逐类比较。

<!-- step:operating-independent needs:operating-recompute expect:independent verification PASS -->

```bash
tools="$CONDA_PREFIX/share/incfinder-launcher/tools"
python "$tools/prepare_inc_fragments.py" reads.fastq \
  --output "$run_dir/prepared-independent"
python "$tools/aggregate_inc_scores.py" \
  --prepared "$run_dir/prepared-independent" \
  --fragment-run "$run_dir/weighted" \
  --source-input reads.fastq \
  --contract "$CONDA_PREFIX/share/incfinder-launcher/config" \
  --compare "$run_dir/weighted" \
  --output "$run_dir/independent"
```

后处理从坐标重算权重，不调用包内聚合函数，按每条预测记录输出 21 行 `verification.tsv`；任何差异超过 `1e-7` 都以非零码退出。

## 资源与平台

| 长度（bp） | 运行数 | 耗时（秒） | 峰值 RSS（GB） | 临时盘峰值（KiB） | bp/s | 运行前第二层模型页驻留率（%） |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 3 | 106.83–500.79 | 3.82–3.90 | 72.00–72.00 | 0.40–1.87 | 81.40–100.00 |
| 1000 | 3 | 112.48–114.49 | 3.79–3.95 | 72.00–72.00 | 8.73–8.89 | 100.00–100.00 |
| 5000 | 3 | 113.68–126.17 | 3.64–3.91 | 76.00–76.00 | 39.63–43.98 | 100.00–100.00 |
| 10000 | 3 | 124.55–132.62 | 3.99–4.08 | 80.00–80.00 | 75.40–80.29 | 100.00–100.00 |

| 平台及内核 | 入口 | 预检 | 安装 | 离线套件 | 实际模型推断 | 回执 |
|---|---|---|---|---|---|---|
| Ubuntu 22.04.5 LTS / native x86_64 glibc 2.35 | native / Conda 3.12 | PASS | PASS | NOT_RUN | PASS | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | native / Conda 3.12 / Conda 3.11 | PASS | PASS | NOT_RUN | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885706359) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | engine suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
| Ubuntu 24.04 / GitHub-hosted x86_64 glibc 2.39 | distribution suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |

## 失败与恢复

- `SKIPPED_NO_PREDICTABLE_FRAGMENTS`：输入没有任何 200–10,000 bp 的可预测片段。CLI 与 Python API 返回同一份清单，逐条保留原 ID、长度和原因；退出码 0，不创建输出目录，也不加载模型。
- 片段失败：可定位的单个片段推理失败只把所属原记录及其重复记录标为 `incomplete/NA`，并记录片段 ID 与日志；其他记录继续。模型、设备或整批输入身份错误会使整次运行失败。
- 无 GPU：检查 `CUDA_VISIBLE_DEVICES`，或显式 `--device cpu`。
- 模型校验失败：重新运行 `incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"`，确认模型目录完整。
- 运行中断：保留的输出目录不会被覆盖；用新的输出目录重跑，或在 `research.md` 中用运行记录恢复。
