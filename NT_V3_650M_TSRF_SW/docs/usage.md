# IncFinder Linux 命令参考

本文使用 Linux x86-64 和 Bash。命令行和 Python 使用同一预测入口。

<!-- cli-reference:start -->

<a id="cli-reference"></a>

## CLI reference / 命令参考

Generated from the CLI parser and the public prediction API. An em dash means no explicit default value. 下表来自实际 CLI 声明与预测 API 的签名。横线表示没有显式默认值。

[Research workflow / 科研结果与复现](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.20/docs/guides/v0.5.0rc2-linux.20/research.md)

### `incfinder`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--version` | — | — | show program's version number and exit |

Subcommands / 子命令：`predict`, `input-qc`, `example`, `doctor`, `check`, `models`, `lineage`, `report`, `results`, `weighted-recompute`, `export-share`, `retention`, `reproduce`, `compare`, `archive`, `version`, `help`

### `incfinder predict`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `input_file` | — | — | FASTA/FASTQ file or directory (non-recursive), optionally gzip-compressed |
| `--input, --i, -i` | — | — | FASTA/FASTQ file or directory (non-recursive); choose this option or the positional input |
| `--output, --o, -o` | — | — | Result directory. Omit to create a new $INCFINDER_HOME/output/run-<id> (home: ~/IncFinder) |
| `--model-dir` | — | — | Model directory containing ntv3/ and rf/ |
| `--if-exists` | reuse, rerun | — | Verified matching output only: reuse, or rerun beside it. Otherwise prompt in a terminal or stop in a non-interactive job. |
| `--model` | NT_V3 | — | Frozen NTv3 encoder and two-stage RF model |
| `--device` | cpu, cuda | cuda | NT_V3 device (default: cuda). Pass --device cpu for an explicit CPU run. |
| `--length-mode` | direct, weighted | direct | direct: one record per prediction (default); weighted: split long records and aggregate over the full length |
| `--batch-size` | — | 1 | Sequence records per encoder batch |
| `--threads` | — | 4 | Encoder CPU threads |
| `--jobs` | — | 1 | Parallel workers for each random forest prediction (default 1) |
| `--threshold-mode` | ct, u05 | ct | Frozen per-label thresholds (ct) or uniform 0.5 (u05) |
| `--dry-run` | — | False | Survey resources without creating a run or outputs |
| `--output-formats` | — | csv,npz,xlsx | csv,npz for calculation only; default csv,npz,xlsx |
| `--features-dir` | — | — | Directory containing features.npy and identity-bound features.json |
| `--max-length` | — | 10000 | Maximum accepted sequence length in bases |
| `--allow-out-of-domain` | — | False | Explicitly allow lengths outside the validated range |
| `--parent-run-id` | — | — | Link this prediction to a completed local run |
| `--resume-run-id` | — | — | Reuse verified encoding batches from a stopped local run |
| `--json` | — | — | Write one JSON object to stdout. Send diagnostics to stderr. |
| `--summary` | — | — | Write a human-readable summary even when redirected. |

### `incfinder input-qc`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `input` | — | — | FASTA/FASTQ file, optionally gzipped |
| `--details` | — | False | Include original record order and verify reassembly |

### `incfinder example`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--format` | fasta, fastq | fasta | — |
| `--output` | — | required | A new output directory |
| `--model-dir` | — | — | Directory containing the frozen models |
| `--device` | cuda, cpu | cuda | NT_V3 device for the fixed example |
| `--encoder-python` | — | — | Python in a matching installed encoder environment |

### `incfinder doctor`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--model-dir` | — | — | — |

### `incfinder check`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--model-dir` | — | — | — |
| `--quick` | — | False | Check model sizes only; this is not full SHA-256 verification |

### `incfinder models`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |

Subcommands / 子命令：`verify`, `install`

### `incfinder models verify`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--model-dir` | — | — | Existing model directory with ntv3/ and rf/ |
| `--parts-dir` | — | — | Optional directory of frozen RF volumes to verify |

### `incfinder models install`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--model-dir` | — | required | Destination model directory |
| `--parts-dir` | — | — | Read-only directory of local RF volumes |
| `--ntv3-dir` | — | — | Read-only directory of local NTv3 files |
| `--cache-dir` | — | — | Parent directory for the resumable download cache |
| `--download-rf` | — | False | Explicitly allow downloading missing frozen RF volumes |
| `--download-ntv3` | — | False | Explicitly allow downloading missing gated NTv3 files |

### `incfinder lineage`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Completed prediction or verified archive directory |
| `--row` | — | — | Inspect one zero-based result row |
| `--output` | — | — | New directory for the JSON and offline HTML export |
| `--start` | — | — | First row of the export |
| `--stop` | — | — | Exclusive end of the export range |
| `--page-size` | — | — | Maximum records per page, from 1 to 100 |
| `--manifest-sha256` | — | — | Expected digest from a trusted manifest receipt |
| `--reference-map` | — | — | JSON mapping of redacted artifact IDs to local paths |
| `--identity` | — | False | Include current software, result origin and verification in JSON |

### `incfinder report`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Completed prediction or sealed archive directory |
| `--output` | — | required | New derived report directory |
| `--manifest-sha256` | — | — | Expected digest from a trusted manifest receipt |
| `--source-version` | v1, v2, v3, v4 | — | — |
| `--identity` | — | False | Include current software, result origin and verification in JSON |

### `incfinder results`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |

Subcommands / 子命令：`inspect`, `verify`, `recompute`

### `incfinder results inspect`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--identity` | — | False | Include current software, result origin and verification in JSON |
| `directory` | — | required | — |
| `--source-version` | v1, v2, v3, v4 | — | — |
| `--manifest-sha256` | — | — | Expected trusted manifest SHA-256 |

### `incfinder results verify`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--identity` | — | False | Include current software, result origin and verification in JSON |
| `directory` | — | required | — |
| `--source-version` | v1, v2, v3, v4 | — | — |
| `--manifest-sha256` | — | — | Expected trusted manifest SHA-256 |
| `--input-file` | — | — | Relocated original input, checked by digest |
| `--reference-map` | — | — | JSON mapping of external artifact IDs from results inspect to local paths |

### `incfinder results recompute`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--identity` | — | False | Include current software, result origin and verification in JSON |
| `directory` | — | required | — |
| `--source-version` | v1, v2, v3, v4 | — | — |
| `--manifest-sha256` | — | — | Expected trusted manifest SHA-256 |
| `--input-file` | — | — | Relocated original input, checked by digest |
| `--reference-map` | — | — | JSON mapping of external artifact IDs from results inspect to local paths |
| `--output` | — | — | New directory for recompute.json |
| `--restricted` | — | False | Explicit internal-only recomputation when the original input is unavailable. External provenance remains unverified. |

### `incfinder weighted-recompute`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Completed weighted prediction Run directory |
| `--output` | — | — | New directory for recompute.json |
| `--input-file` | — | — | Relocated original input, checked by digest |
| `--reference-map` | — | — | JSON mapping of external artifact IDs from results inspect to local paths |
| `--identity` | — | False | Include current software, result origin and verification in JSON |
| `--restricted` | — | False | Explicit internal-only recomputation when the original input is unavailable. External provenance remains unverified. |
| `--manifest-sha256` | — | — | Expected digest from a trusted manifest receipt |

### `incfinder export-share`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Completed prediction or sealed archive directory |
| `--output` | — | required | New directory for share_manifest.json and lineage.json |
| `--replay-from` | sequence, features, report | features | — |
| `--manifest-sha256` | — | — | Expected digest from a trusted manifest receipt |
| `--reference-map` | — | — | JSON mapping of original artifact IDs to explicit local paths |
| `--model-dir` | — | — | Explicit local model binding for replay assessment |
| `--result-field` | gate_pass, predicted_label_count, internal_status | [] | Approve one typed column of inc_results.csv for this share |
| `--html` | — | False | Include an offline file-lineage page |

### `incfinder retention`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |

Subcommands / 子命令：`plan`, `apply`

### `incfinder retention plan`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Original locally published Run directory |
| `--policy` | minimal, standard, full | required | — |

### `incfinder retention apply`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Original locally published Run directory |
| `--policy` | minimal, standard, full | required | — |
| `--plan-sha256` | — | required | Digest returned by retention plan |

### `incfinder reproduce`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `source` | — | required | Local Run ID or sealed archive directory |
| `--output` | — | required | New prediction output directory |
| `--model-dir` | — | — | Explicit model directory, required when replaying an archive |
| `--reference-map` | — | — | JSON mapping of external artifact IDs to local paths |
| `--manifest-sha256` | — | — | Trusted source manifest digest from a separate receipt |
| `--dry-run` | — | False | Verify dependencies and show the replay parameters |

### `incfinder compare`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `baseline` | — | required | — |
| `candidate` | — | required | — |
| `--output` | — | required | New directory for comparison.json and comparison.md |
| `--encoder-profile` | ntv3_650m_cpu_fp32_v1, ntv3_650m_linux_cpu_fp32_qc_v2 | — | Apply the declared CPU FP32 embedding tolerance when the recorded settings match |
| `--baseline-reference-map` | — | — | JSON mapping of external artifact IDs to local paths |
| `--baseline-manifest-sha256` | — | — | Trusted source manifest digest from a separate receipt |
| `--candidate-reference-map` | — | — | JSON mapping of external artifact IDs to local paths |
| `--candidate-manifest-sha256` | — | — | Trusted source manifest digest from a separate receipt |

### `incfinder archive`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |

Subcommands / 子命令：`create`, `verify`

### `incfinder archive create`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Completed Run result for create, or research archive for verify |
| `--reference-map` | — | — | JSON mapping of external artifact IDs to local paths |
| `--manifest-sha256` | — | — | Trusted source manifest digest from a separate receipt |
| `--output` | — | required | New private archive directory |
| `--external-mode` | reference, copy | reference | — |

### `incfinder archive verify`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `directory` | — | required | Completed Run result for create, or research archive for verify |
| `--reference-map` | — | — | JSON mapping of external artifact IDs to local paths |
| `--manifest-sha256` | — | — | Trusted source manifest digest from a separate receipt |
| `--model-dir` | — | — | Verify the referenced frozen models against a local directory |

### `incfinder version`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--details` | — | False | Show build, paths and format |
| `--json` | — | False | Print this identity as JSON |

### `incfinder help`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `topic` | predict, input-qc, example, doctor, check, models, lineage, report, results, weighted-recompute, export-share, retention, reproduce, compare, archive, version, help | — | — |

<!-- cli-reference:end -->

无参数运行显示帮助并退出。`incfinder help predict` 与 `incfinder predict --help` 等价。帮助和版本不加载科学计算库，不依赖模型配置。


## 模型校验、安装与续传

完整校验使用 `incfinder models verify --model-dir ./models`。如需同时核对 RF 的 Stage 1 文件和 Stage 2 的 22 卷，追加 `--parts-dir ./model_assets`。

```bash
incfinder models install --model-dir ./models --parts-dir ./model_assets --ntv3-dir ./ntv3_files
```

安装默认离线。分卷按 V1 发布清单检查大小与 SHA-256，拼接后的完整文件再与冻结清单对照。安装先在目标所在卷暂存，所有缺件完整核对后，再逐个以原子操作写到最终文件名。已有正确文件直接复用，身份不符的已有文件会报错并保留。中断后用原命令重试，可继续使用已验证的分卷及完整暂存文件。

`--download-rf` 和 `--download-ntv3` 分别允许从公开 GitHub Release 和已授权的 Hugging Face 仓库获取缺件。`--cache-dir` 可将续传缓存放在另一磁盘，拼接暂存区仍在目标所在卷。空间不足会给出磁盘与所需、可用字节。日志及 JSON 收据登记大小、摘要和来源，不记录凭据和带签名的下载地址。

## predict

```bash
incfinder predict examples/sample.fasta -o results/run1 --model-dir models
incfinder predict -i examples/sample.fastq -o results/run2 --model-dir models
incfinder --i examples/sample.fasta --o results/run3
```

所有参数、别名、可选值和实际默认值见本页开头的命令参考。

输入、输出、特征和显式模型相对路径均按调用者当前目录解析。位置参数 `-` 被拒绝，本版本不提供 stdin/管道输入。含空格的路径用双引号括起。退出码 0 表示命令执行成功；参数或运行错误为 2。编码科学状态保存在结果中，命令退出码 0 不代表原编码等价通过。

## 运行记录与复现

每次新计算使用独立 UUID。复用沿用原编号。成功后通过返回值和 `details/07_provenance/run_summary.json` 的 `run_id` 获取，失败后通过 CLI 提示或 Python 异常的 `run_id`、`record_path` 获取。`from incfinder import load_run_record` 后可按 ID 读取记录。路径为 `<记录目录>/<run_id>/run.json`。

Linux 使用绝对路径形式的 `$XDG_STATE_HOME/incfinder/runs`，默认回退到 `~/.local/state/incfinder/runs`。环境变量 `INCFINDER_RUN_DIR` 可选择可写的记录目录。

- `parameters` 保存生效值及 `explicit` 或 `default` 来源。记录还包括输入 SHA-256、特征来源及摘要、解释器、软件、科学合同、输出合同和经校验的模型资产清单 SHA-256。
- `status` 使用 `running`、`succeeded`、`preflight_failed` 和 `execution_failed`、`interrupted`。失败记录保存当时已解析或验证的字段、出错步骤和原因代码。记录只接收定义好的字段，疑似带凭据的路径整项脱敏。工作进程日志保存模块与退出码。
- 重算使用 `incfinder reproduce`，它检查原参数、输入、模型与环境后创建新 Run。`--parent-run-id` 仅关联已有 Run。
- 同一个输出路径一次只允许一个预测，并在最终发布时保护已有路径。进程被强制终止后，先读取 Run 的状态和事件，再依下表对账。保留占用文件及其 Run ID 供程序核对归属。

### 事件查询与中断对账

新 Run 的 `run.sqlite3` 与 `run.json` 位于同一目录。主进程以 SQLite 事务追加事件并更新状态投影。事件记录 Run ID、attempt ID、顺序、UTC 时间、类型、版本和幂等键。`load_run_record` 从已提交的事件读取当前状态。IF-006 创建的历史 JSON 仍可按原方法读取。

```python
from incfinder import load_run_events, load_run_record

events = load_run_events(run_id)
state = load_run_record(run_id)
print(state['status'], len(events))
```

只读查询使用 `load_run_record` 和 `load_run_events`。`rebuild_run_state` 以已提交事件重建 SQLite 投影及 `run.json`，不重算预测。`reconcile_run` 核验中断后的磁盘产物和发布状态，需要对应写进程退出。

| 对账时观察到的状态 | 处理及核对 |
|---|---|
| Run 或编码检查点仍有活跃写者 | 拒绝对账，等待该进程结束。 |
| 已封存计算、尚未完成发布 | 核验已准备的产物，或恢复已封存的计算。发布到原定的新目录，恢复操作只认本 Run 的占用文件。报告中断时查看 `delivery.report_status`、`produced_formats` 和已保存的 CSV/NPZ。 |
| 最终目录已发布 | 按发布事件核对 Run ID、摘要和产物。封存计算分支可释放本 Run 的占用。历史发布路径按已有的发布证据判定。 |
| 无封存计算，也无可核验的发布 | 记录 `interrupted`。已有终态重复对账沿用原终态。 |
| 目标目录有冲突、摘要不符或其他 Run 占用 | 保留现场，核对路径、摘要、Run ID 与写者，报告错误。保留其他 Run 的锁，避免覆盖已有目录。 |

### 批次检查点、取消与续算

由 IncFinder 编码的预测在本地 Run 目录中保存批次检查点。每批写入临时文件，核验大小、SHA-256、形状与有限的 FP32 值后发布，再用 SQLite 事务登记。组装特征时逐批重验，并按输入行序填入。按 Ctrl+C 可回收本次预测的子进程并登记 `cancelled`，CLI 退出码为 130。

```python
from incfinder import predict

predict(input="input.fasta", output="resumed",
        resume_run_id="previous-run-id")
```

CLI 参数为 `--resume-run-id RUN_ID`，需要原输入、生效参数、相同模型与编码环境，以及新的输出目录。续算创建新 Run ID，并自动关联已取消、中断或执行失败的旧 Run。活跃写者、身份不符及无法核验的批次登记会拒绝续算。已登记且文件核验通过的批次可复用，未登记、缺失或损坏的批次会重算。RF 和报告从完整的特征重新生成。

检查点与 SQLite 登记保存在旧 Run 的 `checkpoints/` 中。结果目录仍使用原有发布流程。直接提供外部特征时沿用现有预计算路径。编码等价性以现有科学合同为准。

### 产物清单与归档

新发布的预测会在 `details/07_provenance/` 生成 `artifact_manifest.json` 和 `artifact_manifest.sha256`。清单递归登记结果、元数据、嵌套日志和内部特征，记录各文件的字节数、SHA-256、阶段、保留方式和直接父依赖。原始输入和预计算特征默认记录原路径与摘要。模型身份引用冻结资产清单的摘要。

```python
from incfinder import export_artifact_archive, verify_artifacts

verify_artifacts("example-result")
export_artifact_archive("example-result", "example-archive-reference")
export_artifact_archive("example-result", "example-archive-copy", external_mode="copy")
verify_artifacts("example-archive-copy")
```

引用归档校验每个外部文件的原路径和内容。复制归档包含原输入和外部特征文件对，移动归档目录后可独立校验。两种归档均独立发布到新目录，模型权重与实时 SQLite 事件库由原位置维护。验证时可通过 `expected_manifest_sha256` 传入另行保管的清单摘要。涉及敏感路径的引用需要通过 `reference_paths={artifact_id: path}` 显式提供实际路径。

已有的预测结果仍可按原有接口读取。归档验证需要新预测中生成的递归清单。

### 查看与导出血缘

血缘入口只读核验已完成的结果目录或已封存归档。文件图登记变换活动与直接依赖。记录图关联原始输入行、特征、实际执行的分类阶段、阈值和输出策略。门控拒绝、通过门控后无标签以及已调用标签分别显示。记录以零基行号和序列摘要定位。输出保留原有科学结果的身份。

```bash
incfinder lineage example-result
incfinder lineage example-result --row 3
incfinder lineage example-archive-copy --output example-lineage --start 0 --stop 10 --page-size 5
```

Python 可用 `inspect_lineage(directory, row_index=3)` 和 `export_lineage(directory, destination, start=0, stop=10)`。导出默认从起点取至多一页，范围终点排除在外。每页最多 100 行。首页 `index.html` 只显示批次汇总及文件关系，行明细从相对链接打开。离线页面与 JSON 一起移动后可继续浏览。导出前会核验完整源结果。

`--manifest-sha256` 可绑定另行保管的清单摘要。对于经脱敏的引用，可通过 `--reference-map` 提供从产物 ID 到路径的 JSON 映射，Python 参数为 `reference_paths`。血缘验证保留摘要来源。有匹配的本地 Run 事件时，记录阶段时间。归档图使用包内证据。


## 资源预检和大输入

在原预测命令追加 `--dry-run`，使用同一输入、模型目录与输出格式，可查看 JSON 资源报告。该命令流式检查 FASTA、FASTQ 和 gzip，报告记录数、长度分布、输入摘要、模型文件、预计算特征占用和各卷空间。它不建 Run、输出目录或临时记录，也不启动模型进程。精确查重会在内存中保存首个 header 标记。正式预测使用临时磁盘索引查重。

预测在创建大中间文件和加载模型前执行同一空间检查。各卷按并存阶段累计必需字节，输出、编码检查点与临时目录若位于同一卷，只采样该卷的可用空间。确定空间不足时错误给出阶段、卷和所需／可用字节。XLSX 的临时 XML 与压缩尺寸为估算值，内存为系统取样，可用空间会随运行变化。缺少可选的 psutil 时，内存取样显示为 null，磁盘检查仍可执行。

编码按原长度分桶和原批次成员读临时索引，分类按原行号写分块数组及表格。原始输入与预计算特征保持只读。精确匹配 IF-009 至 IF-011 已发布编码器身份的已提交批次可以续算。输入、模型、参数或环境身份不符时会拒绝复用。显式允许超范围时，摘要仍保留相应原始行号。

## 轻量输出和独立 XLSX 报告

默认预测交付主表 `sequence_results.csv`、工作簿 `inc_predictions.xlsx`、`scoring/` 下的四张评分表和 `details/` 中的分阶段文件。需要 CSV/NPZ 时，在原预测命令加 `--output-formats csv,npz`，或给 `predict()` 传入 `output_formats="csv,npz"`。此模式保留主表、评分明细、NPZ 和配套元数据，跳过工作簿生成。新结果的 `details/07_provenance/run_summary.json` 在 `delivery` 中记录声明格式、已产出的格式、计算内容摘要和报告状态。

请求的 XLSX 失败时，CLI 退出码为 2，并打印 Run ID 和已发布的 CSV/NPZ 目录。Python `IncFinderError.computed_output` 给出该目录。报告期间强制终止后，可使用 `incfinder.reconcile_run(run_id)` 核验并恢复预先封存的计算结果。请先确保原进程已退出。已有目标目录受保护，存在冲突时须先解决，才可重试恢复。

从已封存的结果目录或归档生成一份独立报告，例如 `incfinder report results/prediction --output results/report`。Python 对应 `rebuild_report("results/prediction", "results/report")`。可用 `--manifest-sha256` 或 `expected_manifest_sha256` 传入另行保存的来源清单摘要。重建核验封存的文件及已有旁车，读取保留的预测元数据与 CSV。引用归档即使原始输入、特征或模型不可用，仍可重建报告。

报告写入新的目录，包含 XLSX、对应 JSON 旁车、报告环境和 `report_receipt.json`。收据记录来源 Run ID、清单摘要、输入表和派生关系。需要重试时，继续用同一计算结果并选择空闲目标。工作簿内容按工作表、列序、行号、单元格值与类型核对，文件摘要用于核验交付的具体副本。

## doctor / check

```bash
incfinder doctor --model-dir models
incfinder check --model-dir models
incfinder check --quick --model-dir models
```

`doctor` 报告实际依赖版本、资源位置、模型定位来源、未加载模型和未探测 GPU 的状态。`check` 默认完成模型 SHA-256；`--quick` 的状态明确为 `SIZE_CHECK_ONLY`。

## Python 与旧接口

```python
from incfinder import predict
summary = predict(input="examples/sample.fasta", output="results/api", model_dir="models")
```

Python 参数与 CLI 对应，使用下划线；`predict()` 返回摘要并以 `IncFinderError` 表达操作错误。`python -m incfinder` 与控制台命令相同。旧 `python run.py predict --input examples/sample.fasta --output results/legacy` 仍按软件根目录解析相对路径。

## V2 输出口径

最终 21 类 Inc 全零时对外输出 Inc Unclassified；内部保留 Unclassified、Inc_no_call、Inc_called。Stage1_pred 仅表示门控，最终标签表和结果表补充 gate_pass/internal_status。ct 与 u05 分别沿用原冻结阈值和统一 0.5，不根据本轮结果选阈值。[完整字段与迁移说明](output_policy.md)。

[Run journal v1 stage and publication transitions](run_events_v1.md)
