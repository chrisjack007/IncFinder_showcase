# IncFinder · Linux

在已激活的工作区运行 `incfinder predict --help`，查看输入文件、批次、参数和结果路径。工作区内每次试验使用独立目录。软件版本见 `incfinder version`。

Run `incfinder predict --help` in the active workspace. Use a separate output directory per experiment and open its sequence_results.csv. Check the installed version with `incfinder version`.

<!-- cli-reference:start -->

<a id="cli-reference"></a>

## CLI reference / 命令参考

Generated from the CLI parser and the public prediction API. An em dash means no explicit default value. 下表来自实际 CLI 声明与预测 API 的签名。横线表示没有显式默认值。


### `incfinder`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `--version` | — | — | show program's version number and exit |

Subcommands / 子命令：`predict`, `version`, `help`

### `incfinder predict`

| Argument | Choices | Default | Meaning |
|---|---|---|---|
| `-h, --h, --help` | — | — | Show help and exit |
| `input_file` | — | — | FASTA/FASTQ file or directory (non-recursive), optionally gzip-compressed |
| `--input, --i, -i` | — | — | FASTA/FASTQ file or directory (non-recursive); choose this option or the positional input |
| `--output, --o, -o` | — | — | Result directory. Omit to create a new $INCFINDER_HOME/output/run-<id> (home: ~/IncFinder) |
| `--model-dir` | — | — | Model directory containing ntv3/ and rf/ |
| `--forceoutput` | — | — | Replace a verified standalone run for identical input bytes. Requires --output. Never replaces batch results. |
| `--if-exists` | reuse, rerun | — | Verified matching output only: reuse, or rerun beside it. Otherwise prompt in a terminal or stop in a non-interactive job. |
| `--model` | NT_V3 | — | Frozen NTv3 encoder and two-stage RF model |
| `--device` | cpu, cuda | cuda | NT_V3 device (default: cuda). Pass --device cpu for an explicit CPU run. |
| `--length-mode` | direct, weighted | direct | direct: one record per prediction (default); weighted: split long records and aggregate over the full length |
| `--stage1-threshold` | — | — | Override the Stage1 gate in (0,1]. Unspecified values inherit ct. |
| `--stage2-threshold` | — | — | Repeat LABEL=P or supply one uniform threshold in (0,1]. |
| `--threshold-file` | — | — | UTF-8 NT_V3 thresholds. File, manual values and explicit preset are mutually exclusive. |
| `--batch-size` | — | 1 | Records per encoder batch (positive, default 1) |
| `--threads` | — | 4 | Encoder CPU threads (positive, default 4) |
| `--jobs` | — | 1 | Parallel workers for each random forest prediction (default 1) |
| `--threshold-mode` | ct, u05 | ct | Frozen per-label thresholds (ct) or uniform 0.5 (u05) |
| `--dry-run` | — | False | Survey resources without creating a run or outputs |
| `--output-formats` | — | csv,npz,xlsx | csv,npz for calculation only; default csv,npz,xlsx |
| `--features-dir` | — | — | Directory containing features.npy and identity-bound features.json |
| `--max-length` | — | 10000 | Maximum direct length in bases (default 10000) |
| `--allow-out-of-domain` | — | False | Explicitly allow lengths outside the validated range |
| `--parent-run-id` | — | — | Link this prediction to a completed local run |
| `--resume-run-id` | — | — | Reuse verified encoding batches from a stopped local run |
| `--json` | — | — | Write one JSON object to stdout. Send diagnostics to stderr. |
| `--summary` | — | — | Write a human-readable summary even when redirected. |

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
| `topic` | predict, version, help | — | — |

<!-- cli-reference:end -->
