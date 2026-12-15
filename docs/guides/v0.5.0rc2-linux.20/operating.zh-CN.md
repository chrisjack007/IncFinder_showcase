# 运行、设备与结果

[重连](#switch) · [读已有结果](#history) · [批量任务](#batches) · [参数实测](#timings) · [排障和回执](#receipts)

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
- `--batch-size`、`--threads`、`--jobs` 分别设置每批上限、编码线程和评分任务数。每批上限默认 1，资源变化见[实测](#timings)。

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

<a id="switch"></a>
## 重新登录和切换版本

[首次安装和练习](quickstart.zh-CN.md) · [查看已有结果](#history) · [批次](#batches) · [资源](#resources) · [原始行与文件字典](../../PACKAGE-TABLES.zh-CN.md#run-files)

1. 首次使用时，在新工作区完成下载校验、安装、自检和示例。受控的未签发候选使用独立交接页上的预置材料。
2. 每次重连先回原工作区。已有环境只需激活和核对。下列短命令逐行使用，核对失败就停。

**确认目录**

<!-- step:reconnect-directory needs:setup expect:workspace path -->

```bash
pwd -P
```

```text
…/IncFinder
```

只在原工作目录内激活。路径与预期不同时先停下，回到自己的目录。

<!-- step:reconnect-activate needs:reconnect-directory expect:engine version -->

```bash
source tutorial.sh
```

```text
incfinder 0.5.0rc2.post21
```

显示版本后，核对本次命令来自当前目录的 env/bin。

<!-- step:reconnect-program needs:reconnect-activate expect:resolved program -->

```bash
command -v incfinder
```

```text
…/IncFinder/env/bin/incfinder
```

路径不同就新开终端，从本段重来。需要区分同号构建时，再分别执行下两条。

<!-- step:reconnect-details needs:reconnect-program expect:version and path -->

```bash
incfinder version --details
```

```text
version: 0.5.0rc2.post21
command: …/env/bin/incfinder
```

版本和程序路径应属于同一次安装。完整身份会包含构建与文件摘要。

<!-- step:reconnect-setup-id needs:reconnect-program expect:installed build -->

```bash
bash tutorial.sh identity
```

```text
Archive SHA-256 …
Installed 0.5.0rc2.post21 …
```

确认归档及实际安装来自所选工作区。有异常就保留原件，停止并检查下表。

3. 练习完成后按需查看已选结果。官方示例、inputs/02_lengths.fasta 练习和自有文件分别保留。reference/ 如有，仅供读列。
4. 自有文件使用原生命令，替换输入路径和新输出目录。核对摘要中的 input.name、input.sha256 和输出位置。路径相同也可能换过文件。
5. 有结果时先查选中路径与完整编号。复用沿用原编号，重算用新路径，取消保留原件。
6. 历史查看用 results inspect。旧版工作区独立保留，返回时新开终端，在该目录使用其本版说明和程序。
7. 只需补表时，确认原清单后用 report 写新目录。无须再做预测。
8. 追溯来源时，version 只显示短号，version --json 返回一个对象，--details 适合人读。两种详情开关互斥。

| 现象 | 核对依据 | 安全返回 |
|---|---|---|
| 目录正确，提示符仍是旧环境 | prefix、python、module 和 command | 新终端进入本目录，重新激活 |
| 已激活却调用旧脚本 | 脚本实路径与本目录不同 | 使用本目录复制的启动器，重新核对 |
| 版本号相同 | 比较完整 source_sha、archive_sha256、installed_conda_sha256 和 output_contract_sha256 | 保留两套环境，按交接选择 |
| 重连进入旧目录 | 主机、pwd -P 和原运行路径 | 返回预定主机与工作区 |
| 打开旧说明 | 对照有效发行名、指南与签发状态 | 先确认当前目标，再继续 |

signature 为 unsigned 表示本地未签发声明，unverified 表示未在此处验签。包装材料缺失或不一致时显示 unknown 或 JSON null。发行号、文件摘要或本地自检单独都不能替代外部验签和当前目标核对。接受前仍需独立交接记录。

<a id="history"></a>
## 已有运行和终端输出

在工作区用下列只读练习查看已存在的官方目录。移到自己的运行时替换路径。

```text
incfinder results inspect \
  output/official \
  --identity
```

返回一个 JSON 对象。关键字段在同一个对象内，成功时先核对 run_id 和 internal_files，再打开对应目录的主表。current_software 是这次调用者，result_origin 是原始生成记录，verification 分别给内部文件、外部核对范围、同构建、同格式和历史判断。null 表示证据不足。需要更强来源保证时用独立保存的 --manifest-sha256。只读检查不会自动授权复用。results verify、results recompute、weighted-recompute、lineage 和 report 也可加 --identity，恢复后的生成者仍以原记录为准。

普通 predict 的终端标准输出为摘要。重定向、管道默认一个 JSON，--summary 与 --json 可择一覆盖。标准错误显示进度和提示。能否询问取决于标准输入和标准错误是否都是终端。无人值守显式指定 --if-exists reuse 或 rerun，或另选空路径。旧结果不完整、清单不符、参数或输入不同、历史版本不匹配都应保留现场并退出。复核分两次，选择期间如果内容变化就停止。初次核验、排除等待的复用核验和原始生成耗时分别读 initial check、Reuse verification 和 original_seconds。

| 摘要字段 | 阅读范围 |
|---|---|
| software, version, run_id | 生成者与编号 |
| status, execution_status | 执行结果，原始行另看 status |
| started_utc, completed_utc | 原运行时间 |
| input, length_mode | 文件摘要、原始记录数和模式 |
| assets, package | 文件核验范围 |
| resource_plan | 预估和资源快照 |
| encoder_hardware | 实际设备与观测峰值 |
| timings | 已执行阶段秒数 |
| outputs | 文件名和内容摘要 |
| model_lineage | 模型与软件记录 |
| delivery | 请求、产出与报告状态 |
| output_directory | 本次所选目录 |
| reused | 调用返回为 true 时复用，原摘要可无此键 |

<a id="batches"></a>
## 从批次定位子运行

一个文件对应一次运行。目录入口按文件建子运行。旧清单入口按列表逐项处理。weighted_batch.py 用于独立复核。以下为两类索引的局部布局，失败分支按实际出现。

```text
predict/
  runs.tsv  batch_summary.json  [batch_interrupted.json]
  000001/sequence_results.csv  000001/scoring/  000001/details/
  000002.skipped.json
batch_predict/
  runs.tsv  failed.tsv
  000001/result/sequence_results.csv  000001/result/details/
  000001/state/  000001/predict.log
```

| runs.tsv | 原生目录输入 | 清单脚本 |
|---|---|---|
| index | 从 1 开始，六位目录号 | 从 1 开始，按清单顺序 |
| input | 输入目录下名称 | 以清单为基准解析的路径 |
| status | PASS / SKIPPED / FAIL | PASS / FAILED |
| run_id | 子编号，可缺 | 从摘要或失败记录取，可能为空 |
| output | 批次根相对路径，跳过留空 | — |
| detail | 跳过原因、失败类型或空 | — |
| batch_id | 整批编号 | — |
| input_sha256 / sha256 | 前者为输入摘要 | 后者为成功读取的文件摘要 |
| receipt | 相对运行摘要或跳过收据 | — |
| receipt_sha256 | 上项的摘要 | — |
| exit_code | — | 进程退出码或脚本异常码 |
| result | — | 成功时的 result 目录 |
| log | — | 已生成的 predict.log 路径 |

原生受控示例的前两个文件为 PASS 和 SKIPPED。第一个文件 4 条原始记录，3 条实际评分输入。第二个文件只有跳过收据。按 index 和 batch_id 核对输入摘要，沿 output 或 result 查主表、details/06_logs、07_provenance 和外部记录。清单重复路径写入 failed.tsv，列为 index、input、exit_code 和 reason。不同路径即使同名或同内容也按索引辨认。文件内的代表记录不合并文件。多批次按根目录、批次号和子编号分开。清单没有原生批次号。

个别失败时两种批处理均可返回 1。原生中断按已刷新的索引及 batch_interrupted.json 核实，未列项不能视为成功。清单脚本核对已写行、state 和日志。整批启动失败时先读标准错误，索引可能尚未生成。取消保留原目录。

<a id="receipts"></a>
## 可选回执与排障

只在练习工作区按需执行 bash tutorial.sh receipt script 或 bash tutorial.sh receipt native。两者分别读取 run-records/tutorial-script.json 和 tutorial-native.json，校验关联运行及独立清单。相同输入可以有不同编号。先选原运行，选 2 后跟随新路径，再对原路径选 1 又回到原编号。另一入口保持原选择。

| 回显 | 来源及两份回执的比较 |
|---|---|
| Current software | 当前程序、解释器和安装记录，同一工作区应同 |
| Result origin | 生成构建与时间，按原运行核对 |
| Verification | 核验范围，身份缺失且无从确认时停下验收 |
| Unsigned candidate | 未签发时显示源码提交，应同。正式件另按发行凭据验签 |
| Archive SHA-256 | 外包摘要应同 |
| Installed | 版本及内包摘要应同 |
| Entry | 分别为 script、native |
| Input SHA-256 | 固定文件内容应同 |
| Official run | 同工作区的 example.json 应同 |
| Current output | 按各自选择，须不同 |
| Run / Current run | 同份内一致，跨入口不同 |
| Manifest SHA-256 | 对应各自的 publication，逐份核对 |
| Observations and decision | 留空，由本人填写 |

回执只打印，不复算、不上传、不提交。冲突演示和恢复均可跳过。意外不一致时保留两份回显和原件，核对版本、选中指针、输入摘要及独立记录。

<a id="scripts"></a>

## 入口与脚本登记

用 [CLI 参考](cli.md) 按完整子命令查参数。下表 R 为解压根，G 为 docs/guides/v0.5.0rc2-linux.20，E 为 examples，H 为 share/incfinder-launcher/tools，S 为源码 launcher，只有 S 工具未随外包配送。Python 模块由程序加载，内包提供 incfinder 入口。表中 Reference 按左侧路径代号查找。先进入对应目录查看帮助。方括号表示可选，其余必填，路径从当前目录解释，清单内路径从清单父目录解释。

| 脚本 | 位置 | 用途 | 对象 | 调用 | 参数 | 默认 | 影响 | 输入 | 输出 | 返回 | 失败 | 帮助 | Reference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| prepare-release.sh | G | 获取验签 | 首次 | bash | --output DIR [--verify-env PREFIX] | 下载 | 联网或复查 | 公开件 | release/ | 校验 | 来源不符 | bash prepare-release.sh -h | G/prepare-release.sh |
| install.sh | R | 安装 | 已有环境 | bash | [--check] [--model-dir DIR] | 安装 | 修改环境，check 只核对 | Conda | prefix | 安装日志 | 依赖冲突 | bash install.sh -h | R/install.sh |
| tutorial.sh | R | 工作区 | 练习 | bash | ACTION [script / native] [options] | 按动作 | 按动作 | workspace | 见动作表 | 摘要 | 环境或路径 | bash tutorial.sh -h | R/tutorial.sh |
| tutorial.py | R | 内部助手 | 自动 | python -I | 同上，另有 record-setup LOCK REUSE、verify-setup [LOCK REUSE]，setup 属于 Shell | 无 | 核对或记录 | installed | .tutorial-install.json 等 | 摘要 | 不匹配 | python -I tutorial.py -h | R/tutorial.py |
| batch_predict.py | G | 清单 | 兼容 | python | MANIFEST --output DIR --model-dir DIR | CPU 4/1/1 | 逐项 | UTF-8 | runs.tsv, failed.tsv | 失败数 | FAILED | python batch_predict.py -h | G/batch_predict.py |
| weighted_batch.py | H | 加权复核 | 维护 | python | --inputs DIR --output DIR --model-dir DIR --package-dir DIR [--device cuda/cpu] [--pattern GLOB] | cuda, 支持的后缀 | 逐项核验 | 目录 | runs.tsv | 索引 | 缺包 | python weighted_batch.py -h | H/weighted_batch.py |
| prepare_inc_fragments.py | H | 独立准备 | 维护 | python | INPUT --output DIR [--limits LOWER UPPER] | 合同 | 只准备 | file | records.tsv, fragments.tsv, prepare.json, fragments.fasta | 准备摘要 | 范围 | python prepare_inc_fragments.py -h | H/prepare_inc_fragments.py |
| aggregate_inc_scores.py | H | 复算 | 维护 | python | --prepared DIR --fragment-run DIR --output DIR [--compare DIR] [--manifest-sha256 HEX] [--run-id ID] [--contract FILE] [--input-sha256 HEX] [--source-input FILE] [--feature-metadata FILE] | 按源记录 | 复算，可比对 | 准备及结果 | sequence_results.csv 等 | 一致性 | 摘要 | python aggregate_inc_scores.py -h | H/aggregate_inc_scores.py |
| verify_gpu_example.py | H | 示例核对 | 内部 | python | --result DIR --summary FILE --release-json FILE | 无 | 读取 | CUDA example | 终端 | 核对 | 记录不符 | python verify_gpu_example.py -h | H/verify_gpu_example.py |
| run_example.sh | E | CPU 示例 | 试用 | bash | [INPUT [NEW_OUTPUT [MODEL_DIR]]] | sample.fasta, results/ | 新运行 | file | CSV, XLSX | 摘要或 JSON | 路径 | bash run_example.sh -h | E/run_example.sh |
| predict_example.py | E | API 示例 | 试用 | python | INPUT OUTPUT [--model-dir DIR] | 环境 | 新运行 | file | CSV, XLSX | 摘要或 JSON | 输入 | python predict_example.py -h | E/predict_example.py |
| verify_example.py | S | 示例核对 | 源码维护 | python | DIRECTORY REFERENCE SHA256 PLATFORM [--run-id ID] [--practice-fastq] | 标准示例 | 读取 | reference | 退出码 | 0 | 1 | python verify_example.py -h | S/verify_example.py |

三种帮助别名 -h、--h、--help 均以 0 退出并只打印帮助。参数错误通常写入标准错误并返回 2。脚本执行异常可返回 1，应同时查看实际退出码、日志和索引。禁止把成功退出等同于每条记录都完成。安装助手的 verify-env 核已有目录，普通下载用新目录。仅 predict 接受 --if-exists，view、trace、conflict、recover、receipt 要求单个入口名。source 是在当前终端激活，不能当作子动作。

<a id="resources"></a>
## 阅读已有资源记录

A 为实际观测，B 为代码确定的行为，C 为一般规律，D 为缺可比测量。以下阶段职责与开关属 B。线程数是软件请求的执行线程数，物理核心和可用逻辑 CPU 由主机及调度限制决定。jobs 指评分工作任务，批大小按记录计。GPU 执行编码时，读写、调度、评分和报表仍使用 CPU。进程内存和显存分开核对。

| 阶段 | 设备 | CPU | GPU | 内存 | 显存 | 读写 | 参数 | 记录 |
|---|---|---|---|---|---|---|---|---|
| 核验 | CPU | 哈希 | — | 缓冲 | — | 读包和模型 | --model-dir | assets, package |
| 准备 | CPU | 解析 | — | 索引 | — | 输入与临时文件 | --length-mode | 01_input |
| 编码 | CPU / GPU | 调度 | 可选 | 批次 | CUDA 张量 | 特征 | --device, --threads, --batch-size | 02_features |
| 评分 | CPU | RF | — | 模型与数组 | — | 评分表 | --jobs | 03_prediction, rf.log |
| 汇总 | CPU | 聚合 | — | 记录 | — | 明细 | --length-mode | 04_aggregation |
| 报告 | CPU | 写入回读 | — | 工作簿 | — | XLSX | --output-formats | 05_report |
| 交付 | CPU | 摘要 | — | 缓冲 | — | 文件及清单 | --output | 06_logs, 07_provenance |

B 类。命令请求对照 run.json 的 parameters、来源和值。resource_plan 中 threads、jobs、device 和 memory.encoding_batch_size 表示解析或计划，未执行阶段可能无值。编码设备以 encoder_hardware 中的 model_device、input_device、output_device 和 gpu 为准。不要把计划抄成实际利用率。固定练习入口不转发任意预测参数。清单脚本固定 cpu，threads=4、jobs=1、batch_size=1。

### 参数核对

| 选项 | 含义 | 默认 | 类型 | 允许 | 位置 | 入口 | 阶段 | 资源 | 影响 | 未生效 | 错误线索 | 核对 | 恢复 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| --threads | 编码线程 | 4 | int | ≥1 | predict --threads | native | 编码 | CPU | 请求线程数 | 外部特征 | positive integer | threads | 省略该项 |
| --jobs | 评分任务 | 1 | int | ≥1 | predict --jobs | native | RF | CPU | 任务并行度 | 跳过评分 | positive integer | jobs | 省略该项 |
| --batch-size | 批大小 | 1 | int | ≥1 | predict --batch-size | native | 编码 | RAM / VRAM | 计划批记录数 | 末批或跳过 | positive integer | memory.encoding_batch_size | 省略该项 |
| --device | 设备 | cuda | enum | cpu / cuda | predict --device | native | 编码 | CPU / GPU | 编码位置 | 外部特征 | invalid choice / CUDA | encoder_hardware | 省略该项 |
| --output-formats | 交付 | csv,npz,xlsx | list | csv,npz[，xlsx] | predict --output-formats | native | 报告 | CPU / disk | 是否导出 | 无运行 | format | delivery | 省略该项 |
| --dry-run | 预检 | off | flag | on / off | predict --dry-run | native | 规划 | CPU | 无新运行 | 未请求 | input | stdout | 省略该项 |
| --features-dir | 外部特征 | — | path | direct | predict --features-dir | native | 编码 | disk | 读取已有件 | 无参数 | cannot be combined | external_features | 省略该项 |
| --if-exists | 已有目录 | ask / stop | enum | reuse / rerun | predict --if-exists | native | 选择 | disk | 核验后选择 | 新路径 | already exists | reused / run_id | 省略该项 |
| --resume-run-id | 续算 | — | ID | 已有记录 | predict --resume-run-id | native | 编码 | disk | 核对检查点 | 无记录 | checkpoint | run.json | 省略该项 |

A 类只记录本次实际观测。resource_plan.memory.available_bytes 是当时可用内存。volumes 下 available_bytes、required_bytes、estimated_bytes 是空间快照、需求及估算。peak_allocated_bytes 是框架峰值已分配显存，不能代替总显存、保留显存或 GPU 利用率。timings 按秒读 asset_verification_seconds、encoding_seconds、rf_seconds、aggregation_seconds 和 report_seconds，缺项不填 0。程序内部耗时按 UTC 起止计算。下文的端到端实测从进程启动计到退出，包含启动和退出开销，不能用各阶段相加替代。

C 类。负载、缓存、硬件、I/O、调度和并发均可能影响用时。缺证据时不能指定某一项是原因。内存不足查系统事件与 memory，显存不足查 embedding.log 与设备记录，配额受限查调度记录，空间不足查 volumes 和实际文件系统，设备不可用查自检。保留原始报错、阶段、时间和编号，成功运行不能证明资源上限。

<a id="timings"></a>

## 如何选择运行参数

先看实际需要改变的阶段。主表旁的 `details/07_provenance/run_summary.json` 记录执行情况，details/02_features/features.json 记录编码参数。按 Run ID 在 run-records/ 下查 run.json 的 parameters，区分默认值与本次显式设置。

每项只改一个参数，表中均为三次新计算的中位数。B 为同一组共享对照，使用官方小示例、direct、CPU、4 线程、1 任务、批大小 1，导出三种格式。W 单独使用固定练习、weighted 和 CUDA，其余与 B 相同。CPU 百分比按进程树累计 CPU 秒除以总秒数，100% 相当于一个逻辑核。RSS 指单进程最高常驻内存。

| 对照 | 基准 | 改动后 | 次数 | 总用时中位数 (s) | 资源中位数 | 结果核对 | 依据 |
|---|---|---|---|---|---|---|---|
| T71 · threads | B 4 | T 2 | 3 + 3 | 145.46 → 146.28 | CPU % 105.9 → 102.5 | 判定同，特征有别 | [B / T](research.md#meas-t) |
| T72 · jobs | B 1 | J 2 | 3 + 3 | 145.46 → 145.07 | CPU % 105.9 → 105.2 | 判定同 | [B / J](research.md#meas-j) |
| T73 · batch-size | W 1 | S 2 | 3 + 3 | 144.1 → 144.94 | 编码显存 MiB 3016.6 → 3015.8 | 判定同，特征有别 | [W / S](research.md#meas-s) |
| T74-A · device | B cpu | G cuda | 3 + 3 | 145.46 → 142.12 | RSS GiB 42.75 → 42.75 | 判定同，特征有别 | [B / G](research.md#meas-g) |
| T74-B · output-formats | B csv,npz,xlsx | F csv,npz | 3 + 3 | 145.46 → 140.95 | 输出 B 69771 → 54052 | 判定同 | [B / F](research.md#meas-f) |

同一主机和已核缓存，完整校验计入总时间。三轮样本少，后台负载会变，不能据此确定最佳配置。中间特征、输出数值和最终判定分别比较，均未新增容差。所有比较只检查软件行为。

<a id="t71"></a>

### T71　`--threads`

默认 4，取正整数。它设置编码时的 CPU 线程数。查 `features.json` 的 `threads` 和运行记录，外部特征会绕过编码。线程数与实际占用的逻辑核数不同，主机调度和读盘都会影响总时间。

总用时变化为 +0.82 s (+0.6%)。编码阶段中位数（秒）为 13.341 → 16.475。三轮总用时都增加，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征有差异，最大绝对差 0.00006103515625。 [Reference B/T](research.md#meas-t)

<a id="t72"></a>

### T72　`--jobs`

默认 1，取正整数。控制两次随机森林评分的并行任务数。查 `resource_plan.jobs` 和评分进程参数。任务少、模型载入时间长或 CPU 受限时，任务数翻倍也可能没有收益。

总用时变化为 -0.39 s (-0.3%)。评分阶段中位数（秒）为 36.986 → 41.932。三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征逐值相同。 [Reference B/J](research.md#meas-j)

<a id="t73"></a>

### T73　`--batch-size`

默认 1，取正整数。设置编码每批最多容纳的记录数。查 features.json 的 batch_size 及实际批次。等长分组、尾批和显存限制会影响效果。这里同一份练习有 3 条待编码记录，检查点确认实际批次数为 3 → 2。

总用时变化为 +0.84 s (+0.6%)。编码阶段中位数（秒）为 13.171 → 12.563。三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征有差异，最大绝对差 0.0000762939453125。 [Reference W/S](research.md#meas-s)

<a id="t74-a"></a>

### T74-A　`--device`

默认 cuda，也可显式选择 cpu。查运行摘要 embedding_device，CUDA 还要看 encoder_hardware.model_device。设备只改变编码位置，评分和报表仍用 CPU。共享 GPU 会有排队，下面的设备差异只覆盖这一组小输入。

总用时变化为 -3.34 s (-2.3%)。编码阶段中位数（秒）为 13.341 → 11.538。三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征有差异，最大绝对差 0.00006103515625。 [Reference B/G](research.md#meas-g)

<a id="t74-b"></a>

### T74-B　`--output-formats`

默认 csv,npz,xlsx，也可选 csv,npz。查 delivery.produced_formats 和实际文件。省去工作簿后报告阶段缺项，不能把缺项填作零秒。写盘和工作簿大小也会影响总时间。

总用时变化为 -4.51 s (-3.1%)。工作簿阶段中位数（秒）为 0.734 → —。三轮总用时变化方向不一致，两组范围有重叠。三对最终判定和缺失位置一致。5 张 CSV 逐字节一致，NPZ 各数组值相同。编码特征逐值相同。 [Reference B/F](research.md#meas-f)


### 在自己环境另测时使用的空表

以下 D 类空表仅供新环境登记。先记录环境和材料，再填入至少三次新计算的实测值。复用、恢复和预检分开记录。缺少可比依据时保留未采集，不能把差异归于某项参数。

| 指标 | 设置前 | 设置后 | 差异 | 说明及证据 |
| --- | --- | --- | --- | --- |
| 软件身份 | 未采集 | 未采集 | 不可直接比较 | D · version --details |
| 硬件环境 | 未采集 | 未采集 | 不可直接比较 | D · encoder_hardware |
| 线程数 | 未采集 | 未采集 | 不可直接比较 | D · threads |
| 并行任务数 | 未采集 | 未采集 | 不可直接比较 | D · jobs |
| 批大小 | 未采集 | 未采集 | 不可直接比较 | D · memory.encoding_batch_size |
| 计算设备 | 未采集 | 未采集 | 不可直接比较 | D · model_device |
| 总耗时 | 未采集 | 未采集 | 不可直接比较 | D · started_utc, completed_utc |
| 分阶段耗时 | 未采集 | 未采集 | 不可直接比较 | D · timings (s) |
| CPU 使用率 | 未采集 | 未采集 | 不可直接比较 | D · OS |
| 峰值内存 | 未采集 | 未采集 | 不可直接比较 | D · OS |
| GPU 使用率 | 未采集 | 未采集 | 不可直接比较 | D · device monitor |
| 峰值显存 | 未采集 | 未采集 | 不可直接比较 | D · peak_allocated_bytes |
| 临时磁盘占用 | 未采集 | 未采集 | 不可直接比较 | D · OS |
| 输出文件大小 | 未采集 | 未采集 | 不可直接比较 | D · file sizes |
| 运行状态 | 未采集 | 未采集 | 不可直接比较 | D · execution_status, delivery |
