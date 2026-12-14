# 运行、设备与结果

[短指令和原生命令](quickstart.zh-CN.md#predict) · [下载与校验](install.zh-CN.md)

[安装](README.zh-CN.md) · [CLI 参考](cli.md) · [科研与复现](research.md) · [版本与归档](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.zh-CN.md)

本指南适用于已安装的 `v0.5.0rc2-linux.20`（引擎 `0.5.0rc2.post21`）。先用版本命令确认入口。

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

<a id="input-modes"></a>

## 单文件和目录输入

`incfinder predict` 接受一个文件或一个目录。两种输入都默认使用 `cuda`、`direct` 和 `ct`，输出 CSV、NPZ 和 XLSX。改用 CPU 需显式指定 `--device cpu`。只有传入 `--length-mode weighted` 才会启用加权模式。

`--output` 指向本次结果目录。省略时会在 `$INCFINDER_HOME/output/` 创建新目录，工作根默认为 `~/IncFinder`。交互终端显示摘要，标准输出重定向或接到管道时写 JSON。用 `--summary` 或 `--json` 显式选择其一，进度与错误走标准错误。

| 输入 | 打开本次输出 | 退出码 |
|---|---|---|
| 单文件 | 两种模式都读 `sequence_results.csv`。整份跳过时只看跳过说明，没有结果目录。 | 成功或整份跳过为 0，命令捕获的错误为 2。 |
| 目录 | 先读 `runs.tsv`，按 `PASS` 行的 `output` 进入编号子目录。`SKIPPED` 和 `FAIL` 行查看 `detail`。完成遍历后 `batch_summary.json` 按文件汇总。 | 有 `FAIL` 为 1，没有失败项为 0。目录无匹配文件等批次错误为 2。 |

目录只扫描当前层，按文件名字节顺序处理 `.fa`、`.fna`、`.fasta`、`.fq`、`.fastq`，忽略扩展名大小写，允许再加 `.gz`。单项失败后继续处理其余文件。命令捕获键盘中断时返回 130，未完成遍历的目录可能只有部分索引。退出码 0 也可能全部跳过。

<a id="legacy-manifest"></a>

### 旧版清单脚本

随教程提供的 [batch_predict.py](batch_predict.py) 接受 UTF-8 清单、`--output` 和 `--model-dir`。每行一个文件路径，空行忽略，相对路径以清单所在目录为准。按清单顺序处理，重复路径记为失败。

脚本固定 `--device cpu`、`--threads 4`、`--jobs 1`、`--batch-size 1`、`--threshold-mode ct`，沿用 `direct` 默认值。它不提供设备和长度模式选项。成功项读 `000001/result/sequence_results.csv` 这类路径。`runs.tsv` 记录 `PASS` 或 `FAILED`、退出码和路径。`failed.tsv` 列失败原因，已启动的任务可查看对应的 `predict.log`。全部通过返回 0，有失败项返回 1，参数、空清单或创建输出目录等启动错误返回 2。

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

省略 `--length-mode weighted` 使用普通模式。两种模式的主表格式相同。

## 输出

打开本次摘要列出的 `sequence_results.csv`，核对 `length_mode`。批处理先查看 `runs.tsv`，按成功行的 `output` 进入子目录。

| 模式 | 每条原始记录一行的主表 | 若生成 `inc_predictions.xlsx`，对应的工作表 |
|---|---|---|
| `direct` | `sequence_results.csv` | `Sequence_results` |
| `weighted` | `sequence_results.csv` | `Sequence_results` |

`Stage1`、`Stage2_probability`、`Inc_prediction` 和 `Inc_result` 在直接模式下按原始记录排列，在加权模式下按片段排列。加权模式的 `inc_results.csv` 行数为 `fragment_count`，不能用作原始记录数。

在 `details/07_provenance/run_summary.json` 的 `weighted.counts` 中，`record_count = predicted_records + incomplete + skipped_below_minimum`。重复行（`duplicates`）已计入各自状态。完成率的分母为全部原始记录，统计已完成记录中的命中比例时只用 `predicted_records` 做分母。分母为零时比例记为 `NA`。

`predicted_label_count` 为 0 表示已完成但零命中，包括一级未通过。未完成或跳过时为 `NA`。未知参考不能计作阴性。若整个输入都没有可处理片段，只返回跳过说明，不生成主表。

评分文件位于 `scoring/`，分阶段记录位于 `details/`。请按 [文件与字段说明](../../PACKAGE-TABLES.zh-CN.md#outputs) 查找。

## 按任务选命令

输入 `incfinder --help` 查看入口，输入 `incfinder predict --h` 或 `incfinder results inspect -h` 查看对应参数。`-h`、`--h`、`--help` 都只显示帮助。各子命令参数见 [命令参考](cli.md)。

| 入口及参数 | 何时使用和运行结果 |
|---|---|
| `bash prepare-release.sh --output DIR`，可加 `--verify-env PREFIX` | 下载和核对已签发附件，按需检查已有环境。使用本地候选包时跳过。 |
| `bash install.sh`，可加 `--check`、`--model-dir DIR` | 将包安装到已激活的兼容环境，按需核对模型和环境。已用教程安装时不必重复。 |
| `bash tutorial.sh setup`，可加 `--py311`、`--reuse` | 默认 Python 3.12。前者选择 3.11，后者读取 `cache-paths.txt` 指定的缓存。在当前目录准备 `env/` 与助手。重新连接后执行 `source tutorial.sh`。 |
| `identity`、`check` | 这些动作接在 `bash tutorial.sh` 后。前者显示安装包身份，后者核对模型和软件，写入 `output/self-check-*.json`。 |
| `example`、`inputs` | 分别核验 `output/official/` 官方示例与准备 `inputs/02_lengths.fasta` 练习文件。一致时沿用，内容不符时保留原件并提示。 |
| `predict`，可加 `--if-exists reuse` 或 `--if-exists rerun` | 只处理固定练习，默认写入 `output/script/`。用自己的数据请直接运行 `incfinder predict`。 |
| `view`、`trace` 加 `script` 或 `native` | 对照所选练习的主表和工作簿，或按原始第 0 行查看片段。当前选择分别记在 `run-records/tutorial-script.json` 和 `tutorial-native.json`。 |
| `conflict`、`recover` 加入口名 | 练习拒绝覆盖已占用路径，再向另一个目录补建工作簿。冲突演示预期退出 2。 |
| `receipt` 加入口名 | 仅用于验收和排障。打印候选包与输入摘要、官方编号、当前目录及编号。不会重跑、上传或代填结论。普通数据分析无需执行。 |
| `batch_predict.py MANIFEST --output DIR --model-dir DIR` | 按清单顺序处理文件，写入任务子目录、`runs.tsv` 和 `failed.tsv`。目录批处理也可直接用 `predict`。 |
| `weighted_batch.py` | 指定 `--inputs`、`--output`、`--model-dir`、`--package-dir`，可选 `--device`、`--pattern`。默认 CUDA，生成批次索引及分文件核验结果。 |
| `prepare_inc_fragments.py INPUT --output DIR` | 独立复核时生成准备表和片段文件。`--limits` 接受两个长度界限。 |
| `aggregate_inc_scores.py` | 读取 `--prepared`、`--fragment-run`，在 `--output` 写复算结果。`--compare` 对照已有结果，`--contract` 选择合同。编号、摘要与迁移路径参数见该脚本的帮助。 |
| `bash examples/run_example.sh [INPUT [NEW_OUTPUT [MODEL_DIR]]]` | 在解压目录中试用 CPU 示例。参数依次为输入文件、新结果目录和模型目录。省略输入时使用随包示例，省略输出时在当前目录的 `results/` 下另建目录。 |
| `python examples/predict_example.py INPUT OUTPUT [--model-dir DIR]` | 查看 Python API 调用示例。输入文件和新结果目录必填，模型目录可选。两个示例都从当前目录解析相对路径，终端显示摘要，重定向时输出 JSON。打开回显目录中的 `sequence_results.csv` 或 `inc_predictions.xlsx`。 |
| `tutorial.py`、`verify_gpu_example.py`、`verify_example.py` | 由教程或核验程序调用，分别处理练习、GPU 和 CPU 示例核对。日常无需单独运行。 |

命令中出现意外错误时，保留输入、原结果、运行编号与错误输出，按提示核对路径或版本。练习中的 `receipt script` 对应脚本当前选择，`receipt native` 对应原生命令当前选择。想核对自己的数据时，对实际结果目录使用 `incfinder results inspect`。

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
