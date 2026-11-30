# IncFinder v0.5.0rc2-dist.1 · Docker on a Linux host

[Choose a route](README.md) · [简体中文](docker-linux.zh-CN.md)

Start Docker on Linux, run the official example, and analyze your own FASTA or FASTQ. Distribution `v0.5.0rc2-dist.1` includes engine `0.5.0rc2` and runs on CPU.

**Before downloading**, obtain access to both gated repositories using the same Hugging Face account. The complete models occupy about 27.36 GB. Allow 60 GB free on the model disk plus space for the software bundle and runtime. Check the Docker engine’s storage and quota. The bundle supplies Python for prediction. The initial setup needs network access. Enter your token only at the official login prompt. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [NTv3 implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Public RF models](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1)

In the transcripts, `$` is the Bash prompt. The launcher’s `>` prompt takes a menu number. Copy blocks marked Bash. Replace `<…>` in a transcript with the actual path or run ID on your screen. Paths can contain spaces.

The host needs Bash, `curl`, `sha256sum` and an OpenSSH client whose `ssh-keygen` supports `-Y verify`. If the launcher prints `Required tool missing / 需要安装或启用 ssh-keygen`, install the OpenSSH client from your distribution and reopen the launcher.On a shared server, your account also needs permission to use `docker run`. If the site requires another container engine, use a Docker-enabled host or choose the native Linux guide from the tutorial index.

## 1. Download and check the launcher

Open Bash in an empty writable directory. Download `incfinder-start-0.5.0rc2-dist.1-linux-amd64` from the pinned release and compare it with the SHA-256 from its signed manifest. The block grants execute permission after the checksum succeeds. If the check fails, fix connectivity or obtain the same asset again and verify it. [Download the launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) · [Release assets](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS)

```bash
launcher='incfinder-start-0.5.0rc2-dist.1-linux-amd64'
RELEASE_URL='https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64'
EXPECTED_SHA256='8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8'
(
  set -e
  curl \
    --fail \
    --location \
    --silent \
    --show-error \
    --output "$launcher" \
    "$RELEASE_URL"
  printf '%s\n' "$EXPECTED_SHA256  $launcher" |
    LC_ALL=C sha256sum --check -
  chmod u+x "$launcher"
)
```

```text
$ curl \
  --fail \
  --location \
  --silent \
  --show-error \
  --output "$launcher" \
  "$RELEASE_URL"
$ printf '%s\n' "$EXPECTED_SHA256  $launcher" |
    LC_ALL=C sha256sum --check -
incfinder-start-0.5.0rc2-dist.1-linux-amd64: OK
$ chmod u+x "$launcher"
$
```

Start a Docker engine that can run Linux x86-64 containers. Check the server in the same host terminal. If access is denied, ask the administrator for an accessible engine or Docker context.

```bash
docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
```

```text
$ docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
linux/amd64
```

Launch from the current directory. At the first prompt, enter `2` for Docker. The next screen is the action menu.

```bash
./incfinder-start-0.5.0rc2-dist.1-linux-amd64
```

```text
$ ./incfinder-start-0.5.0rc2-dist.1-linux-amd64
运行方式 / Runtime: [1] 本机 Native (default)   [2] Docker   [0] Exit 2

IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
>
```

## 2. Choose model and result locations

**First use with no complete model set.** Keep the defaults and go straight to step 3. Choose `2` in the main menu. It fetches the software bundle, prepares the runtime and downloads models to the default cache. Menu `1 Download` can prefetch the software bundle.

**To choose where results go**, enter `4 → 9`, paste a writable directory and press Enter to save it. The default is `IncFinder/results/v0.5.0rc2-dist.1/docker/` under the current user’s home directory. Each run creates a new directory below it.

```text
> 4
Default / 已保存默认设置: {
[intermediate output omitted]
1 正式模式 ct/0.5 · 2 统一自定义阈值 Uniform · 3 修改单类 Label · 4 导入 Import TSV · 5 导出 Export TSV
6 批大小 Batch · 7 线程 Threads · 8 并行 Jobs · 9 结果目录 Results · 10 官方模型目录 Models · 11 恢复默认 Reset · 12 对已有结果重新判读 Review
选择 / Choose: 9
值或路径 / Value or path: <RESULT_ROOT>
默认保存 / Save default [Enter], 仅下次 / next run [2]:
Saved / 已保存: <CONFIG_FILE>
```

**To reuse a complete official model set**, choose `4 → 10` and enter the parent directory containing both `rf/` and `ntv3/`. Press Enter at the save prompt. Wait for SHA-256 verification and `Saved / 已保存` before returning to the main menu.

```text
> 4
Default / 已保存默认设置: {
[intermediate output omitted]
1 正式模式 ct/0.5 · 2 统一自定义阈值 Uniform · 3 修改单类 Label · 4 导入 Import TSV · 5 导出 Export TSV
6 批大小 Batch · 7 线程 Threads · 8 并行 Jobs · 9 结果目录 Results · 10 官方模型目录 Models · 11 恢复默认 Reset · 12 对已有结果重新判读 Review
选择 / Choose: 10
值或路径 / Value or path: <MODEL_ROOT>
默认保存 / Save default [Enter], 仅下次 / next run [2]:
Verifying official model SHA-256 / 正在核对模型摘要…
Saved / 已保存: <CONFIG_FILE>
```

Docker saves downloaded models in the `incfinder-rc2-model-store` volume and the official login in `incfinder-start-rc2-auth`. For `4 → 10`, supply a host model directory; prediction mounts it read-only. Menu 3 also takes a host input path and exports results to the host.

If you see `Official model directory incomplete`, check the selected directory level. To download from scratch, enter `default` as the value in `4 → 10`, press Enter to save and choose menu `2`.

## 3. Run the official example and open its CSV

If you have not signed in yet, sign in to Hugging Face in your browser and request access on both the weights and implementation repository pages. Once both are approved, obtain a token with read access to those repositories from your account settings. After choosing menu `2`, paste it and press Enter if the official login prompt asks for it. The input stays hidden. An existing approved login can continue directly. [Hugging Face access tokens](https://huggingface.co/docs/hub/security-tokens)

Choose `2` at the main menu. During online setup the launcher checks Hugging Face access, retrieves files from the RF release and obtains the pinned NTv3 files. Keep the process open until the verification line appears. A complete verified cache can skip downloads.

The download lines below come from the public empty-cache run of this Docker image. With a complete model directory, the launcher proceeds to verification and the example.

```text
IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
> 2
[intermediate output omitted]
27.36 GB official model files; allow 60 GB free / 首次模型准备建议预留 60 GB。
Request access / 官方授权: https://huggingface.co/InstaDeepAI/NTv3_650M_pre
Enter the token only in the official login prompt / 只在官方登录提示中输入令牌。
[intermediate output omitted]
RF 1/23: stage1.joblib
[intermediate output omitted]
RF 23/23: stage2.joblib.part-022
[intermediate output omitted]
RESULT_DIR	<DEMO_DIR>
CSV: <DEMO_DIR>/inc_results.csv
Excel: <DEMO_DIR>/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · docker · CPU · ct
```

`2/2` means both records in this run match the signed reference for this platform. The check covers the input digest, record order, both probability arrays and missing entries, gate, 21 class calls and the actual CSV. The example uses CPU, class-specific `ct` thresholds, batch size 1, four threads and one RF job. `Inc Unclassified` is the expected second result.

For HTTP 401 or 403, check that the current account has approval on both official repositories and use the official login prompt. For TLS EOF or a connection reset, check HTTPS access from the running process. If the failure identifies `RF …/23`, check access to GitHub release assets. Keep the cache and retry menu `2` after connectivity returns.

### Open the first result now

If the host has no `python3` command, open this run’s `inc_results.csv` and its sibling `run_summary.json` in a terminal text viewer. The column reader below uses the Python standard library.

Copy the complete path printed after `CSV:`. Open a second Bash terminal on the same Linux host and paste the reader below. It uses only the Python 3.6+ standard library. Defining the function returns to the prompt. Keep this second terminal for subsequent CSVs.

```bash
# Purpose: read the current CSV and summary, display ten rows and count all records.
# Argument: 1, the full path of the current CSV.
# Returns: 0 on success, 2 for usage, nonzero on a read or record-count error.
# Example: show_incfinder_csv "$csv_file"
show_incfinder_csv() {
  if [[ $# -ne 1 ]]; then
    printf '%s\n' 'Usage: show_incfinder_csv CSV_PATH' >&2
    return 2
  fi
  local csv_file="$1"
  python3 - "$csv_file" <<'PY'
import csv
import json
import sys
from itertools import islice
from pathlib import Path

csv_path = Path(sys.argv[1])
summary_path = csv_path.with_name("run_summary.json")
fields = ("row_index", "Header", "Result", "Scientific_status")
try:
    summary = json.loads(summary_path.read_text(encoding="utf-8-sig"))
    expected_count: int = summary["input"]["record_count"]
    print(f"run_id={summary['run_id']}")
    print(f"record_count={expected_count}")
    print("\t".join(fields))
    count = 0
    with csv_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        for row in islice(rows, 10):
            print("\t".join(row[field] for field in fields))
            count += 1
        count += sum(1 for _ in rows)
    if count != expected_count:
        raise ValueError(f"record_count={expected_count}, csv_rows={count}")
    print(f"csv_rows={count}")
except (OSError, ValueError, KeyError, TypeError, csv.Error) as error:
    sys.exit(f"{csv_path}: {error}")
PY
}
```

Run these commands and paste the path you just copied. The reader opens `run_summary.json` in the same directory, displays up to ten rows and counts the entire CSV.

```bash
read \
  -r \
  -p 'CSV: ' \
  csv_file
show_incfinder_csv "$csv_file"
```

```text
$ read \
  -r \
  -p 'CSV: ' \
  csv_file
CSV: <DEMO_DIR>/inc_results.csv
$ show_incfinder_csv "$csv_file"
run_id=<DEMO_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	test_frag_000000001	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
1	test_frag_000000002	Inc Unclassified	RESEARCH_PREVIEW
csv_rows=2
```

## 4. Menu 3: practice, then analyze your data

Download the practice FASTQ. On its GitHub file page choose **Download raw file** and keep the name `own-reads.fastq`. Place it on the host running the launcher. For a remote session, transfer it to that host first. Return to the launcher, choose `3`, paste the full path and press Enter. The input prompt accepts spaces in the path. [own-reads.fastq](examples/own-reads.fastq)

```text
IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
> 3
FASTA / FASTQ 文件路径 / Input file: <PRACTICE_FASTQ>
[intermediate output omitted]
RESULT_DIR	<PRACTICE_DIR>
CSV: <PRACTICE_DIR>/inc_results.csv
Excel: <PRACTICE_DIR>/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

In the reader terminal, repeat the commands with the newly printed path. `read-z` precedes `read-a`, in the same order as the FASTQ.

```text
$ read \
  -r \
  -p 'CSV: ' \
  csv_file
CSV: <PRACTICE_DIR>/inc_results.csv
$ show_incfinder_csv "$csv_file"
run_id=<PRACTICE_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	read-z	Inc Unclassified	RESEARCH_PREVIEW
1	read-a	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
csv_rows=2
```

If the file cannot be found, verify its location on the host running the launcher and paste its full path again. Supply FASTA/FASTQ text or a genuine gzip stream with the `.gz` extension.

**Switch to your own input.** Choose `3` again and supply your FASTA, FASTQ or gzip-compressed file (extension `.gz`). The transcript illustrates this with a two-record practice file named `my reads.fastq.gz`. Check the actual identifiers and count in your own input.

```text
IncFinder v0.5.0rc2-dist.1 · docker
1 下载 Download   2 安装并试跑 Install + demo   3 使用 Run   4 配置 Config   0 退出 Exit
> 3
FASTA / FASTQ 文件路径 / Input file: <INPUT_DIR>/my reads.fastq.gz
[intermediate output omitted]
RESULT_DIR	<PERSONAL_DIR>
CSV: <PERSONAL_DIR>/inc_results.csv
Excel: <PERSONAL_DIR>/inc_predictions.xlsx
  personal-02  →  Inc Unclassified
  personal-01  →  IncFIA;IncFIB;IncFII
```

Take the path from this run’s `CSV:` line and use the same commands in the reader terminal.

```text
$ read \
  -r \
  -p 'CSV: ' \
  csv_file
CSV: <PERSONAL_DIR>/inc_results.csv
$ show_incfinder_csv "$csv_file"
run_id=<PERSONAL_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	personal-02	Inc Unclassified	RESEARCH_PREVIEW
1	personal-01	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
csv_rows=2
```

Check that `record_count` and `csv_rows` agree with the number of input records, and that `row_index` and `Header` preserve their order. Save this run ID and full CSV path; each run reuses the same filenames in a new directory. `Scientific_status=RESEARCH_PREVIEW` identifies research-preview results. The `2/2` check applies to the official example. Next time, start the same launcher, choose the runtime and go directly to menu `3`.
