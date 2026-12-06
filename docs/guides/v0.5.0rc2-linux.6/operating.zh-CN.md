# 运行、设备与结果

[安装](README.zh-CN.md) · [CLI 参考](cli.md) · [科研与复现](research.md) · [版本与归档]({{docs}}/versions.zh-CN.md)

本指南适用于已安装的 `v0.5.0rc2-linux.6`（引擎 `0.5.0rc2.post7`）。先用版本命令确认入口。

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

加权模式按原序列长度处理：短于 200 bp 跳过；200–10,000 bp 整条预测；更长记录从起点连续拆分，末尾不足 200 bp 并入前一段；同向完全相同的片段只预测一次并回填所有记录。全 N 片段不参与打分；整条没有可打分片段时记为 `incomplete`。

## 加权运行

<!-- step:operating-run needs:operating-install expect:length_mode weighted -->

```bash
run_dir=$(mktemp -d)
incfinder predict reads.fastq \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cuda \
  --allow-encoder-drift
```

普通模式去掉 `--length-mode weighted` 即可；输出契约与早期版本一致。

## 输出

- `inc_results.csv`、`inc_predictions.xlsx`：每条原序列一行，按输入顺序。
- `sequence_results.csv`：加权模式的整条结果（状态、命中标签、21 类支持分、覆盖率）。
- `fragment_scores.tsv`、`aggregation.json`：片段明细与聚合血缘。
- `run_summary.json`、`artifact_manifest.json`：运行身份、参数、输入与产物摘要。
- `probabilities.npz`、`prepared/`：计算中间产物，复算只读依赖。

## 独立复算

<!-- step:operating-recompute needs:operating-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

`status: PASS` 且 `mismatches: []` 表示封存产物可独立重放出同一聚合。任何输入、片段或权重被改写都会导致校验失败。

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

- `SKIPPED_NO_PREDICTABLE_FRAGMENTS`：输入没有任何 200–10,000 bp 的可预测片段；退出码为 0，stdout 给出逐条原因。
- 无 GPU：检查 `CUDA_VISIBLE_DEVICES`，或显式 `--device cpu`。
- 模型校验失败：重新运行 `incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"`，确认模型目录完整。
- 运行中断：保留的输出目录不会被覆盖；用新的输出目录重跑，或在 `research.md` 中用运行记录恢复。
