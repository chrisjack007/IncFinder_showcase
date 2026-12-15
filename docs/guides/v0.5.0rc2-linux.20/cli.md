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
