# IncFinder v0.5.0rc2-dist.1 · Docker on a Windows host

[Choose a route](README.md) · [简体中文](docker-windows.zh-CN.md)

Start Docker on Windows, run the official example, and analyze your own FASTA or FASTQ. Distribution `v0.5.0rc2-dist.1` includes engine `0.5.0rc2` and runs on CPU.

**Before downloading**, obtain access to both gated repositories using the same Hugging Face account. The complete models occupy about 27.36 GB. Allow 60 GB free on the model disk plus space for the software bundle and runtime. Check the Docker engine’s storage and quota. The bundle supplies Python for prediction. The initial setup needs network access. Enter your token only at the official login prompt. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [NTv3 implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Public RF models](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1)

In the transcripts, `PS>` is the PowerShell prompt. The launcher’s `>` prompt takes a menu number. Copy blocks marked PowerShell. Replace `<…>` in a transcript with the actual path or run ID on your screen. Paths can contain spaces.

Windows PowerShell needs the system tools `curl.exe`, `tar.exe` and `certutil.exe`, plus `ssh-keygen.exe` from OpenSSH Client. The launcher verifies signatures with `-Y verify`. If it reports that `ssh-keygen` is missing, install or enable OpenSSH Client in Windows Optional Features, then open a new PowerShell window.

## 1. Download and check the launcher

Open Windows PowerShell in an empty writable directory. Download `incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe` from the pinned release and compare it with the SHA-256 from its signed manifest. Launch after you see SHA-256 OK. If the check fails, fix connectivity or obtain the same asset again and verify it. [Download the launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) · [Release assets](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS)

```powershell
$launcher = 'incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe'
$url = 'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe'
$expected = '85fe0390323da3d9b5c685d1205cca48d2401b5e8814b30fcd5f67acbc98eb54'
$downloadArgs = @(
  '--fail'
  '--location'
  '--silent'
  '--show-error'
  '--output'
  $launcher
  $url
)
& curl.exe @downloadArgs
if ($LASTEXITCODE -ne 0) { throw "curl exit $LASTEXITCODE" }
$hashOutput = & certutil.exe -hashfile $launcher SHA256
if ($LASTEXITCODE -ne 0) { throw "certutil exit $LASTEXITCODE" }
$digests = $hashOutput -replace '\s', ''
if ($digests -notcontains $expected) { throw "SHA-256 mismatch: $launcher" }
"SHA-256 OK  $launcher"
```

```text
PS> & curl.exe @downloadArgs
PS> if ($LASTEXITCODE -ne 0) { throw "curl exit $LASTEXITCODE" }
PS> $hashOutput = & certutil.exe -hashfile $launcher SHA256
PS> if ($LASTEXITCODE -ne 0) { throw "certutil exit $LASTEXITCODE" }
PS> $digests = $hashOutput -replace '\s', ''
PS> if ($digests -notcontains $expected) { throw "SHA-256 mismatch: $launcher" }
PS> "SHA-256 OK  $launcher"
SHA-256 OK  incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe
```

Start a Docker engine that can run Linux x86-64 containers. Check the server in the same host terminal. If access is denied, ask the administrator for an accessible engine or Docker context.

```powershell
docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
```

```text
PS> docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
linux/amd64
```

Launch from the current directory. Double-clicking the verified .exe also opens it. At the first prompt, enter `2` for Docker. The next screen is the action menu.

```powershell
.\incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe
```

```text
PS> .\incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe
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
CSV: <DEMO_DIR>\inc_results.csv
Excel: <DEMO_DIR>\inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · docker · CPU · ct
```

`2/2` means both records in this run match the signed reference for this platform. The check covers the input digest, record order, both probability arrays and missing entries, gate, 21 class calls and the actual CSV. The example uses CPU, class-specific `ct` thresholds, batch size 1, four threads and one RF job. `Inc Unclassified` is the expected second result.

For HTTP 401 or 403, check that the current account has approval on both official repositories and use the official login prompt. For TLS EOF or a connection reset, check HTTPS access from the running process. If the failure identifies `RF …/23`, check access to GitHub release assets. Keep the cache and retry menu `2` after connectivity returns.

### Open the first result now

Copy the complete path printed after `CSV:`. You can paste the RESULT_DIR path into File Explorer and double-click inc_results.csv. In a second PowerShell window, paste the reader below. Defining the function returns to the prompt. Keep this second terminal for subsequent CSVs.

```powershell
function Show-IncFinderCsv {
  <#
  .SYNOPSIS
  Read the current CSV and its sibling run summary.
  .PARAMETER CsvPath
  Full path printed after CSV: by the launcher.
  .OUTPUTS
  Run ID, input count, first ten rows and actual count. Throws on a read error or count mismatch.
  .EXAMPLE
  Show-IncFinderCsv -CsvPath $csvPath
  #>
  param([Parameter(Mandatory = $true)][string]$CsvPath)
  $ErrorActionPreference = 'Stop'
  $folder = Split-Path -LiteralPath $CsvPath
  $summaryPath = Join-Path $folder 'run_summary.json'
  $summaryArgs = @{
    LiteralPath = $summaryPath
    Encoding = 'UTF8'
    Raw = $true
  }
  $summary = Get-Content @summaryArgs | ConvertFrom-Json
  "run_id=$($summary.run_id)"
  "record_count=$($summary.input.record_count)"
  "row_index`tHeader`tResult`tScientific_status"
  [long]$count = 0
  $csvArgs = @{
    LiteralPath = $CsvPath
    Encoding = 'UTF8'
  }
  Import-Csv @csvArgs | ForEach-Object {
    if ($count -lt 10) {
      "{0}`t{1}`t{2}`t{3}" -f $_.row_index, $_.Header, $_.Result, $_.Scientific_status
    }
    $count += 1
  }
  if ($count -ne $summary.input.record_count) { throw "Record count mismatch: $CsvPath" }
  "csv_rows=$count"
}
```

Run these two lines and paste the path you just copied. The reader opens `run_summary.json` in the same directory, displays up to ten rows and counts the entire CSV.

```powershell
$csvPath = Read-Host 'CSV'
Show-IncFinderCsv -CsvPath $csvPath
```

```text
PS> $csvPath = Read-Host 'CSV'
CSV: <DEMO_DIR>\inc_results.csv
PS> Show-IncFinderCsv -CsvPath $csvPath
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
FASTA / FASTQ 文件路径 / Input file: [Enter: 选择文件 / browse] <PRACTICE_FASTQ>
[intermediate output omitted]
RESULT_DIR	<PRACTICE_DIR>
CSV: <PRACTICE_DIR>\inc_results.csv
Excel: <PRACTICE_DIR>\inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

In the reader terminal, repeat the two commands with the newly printed path. `read-z` precedes `read-a`, in the same order as the FASTQ.

```text
PS> $csvPath = Read-Host 'CSV'
CSV: <PRACTICE_DIR>\inc_results.csv
PS> Show-IncFinderCsv -CsvPath $csvPath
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
FASTA / FASTQ 文件路径 / Input file: [Enter: 选择文件 / browse] <INPUT_DIR>\my reads.fastq.gz
[intermediate output omitted]
RESULT_DIR	<PERSONAL_DIR>
CSV: <PERSONAL_DIR>\inc_results.csv
Excel: <PERSONAL_DIR>\inc_predictions.xlsx
  personal-02  →  Inc Unclassified
  personal-01  →  IncFIA;IncFIB;IncFII
```

Take the path from this run’s `CSV:` line and use the same commands in the reader terminal.

```text
PS> $csvPath = Read-Host 'CSV'
CSV: <PERSONAL_DIR>\inc_results.csv
PS> Show-IncFinderCsv -CsvPath $csvPath
run_id=<PERSONAL_RUN_ID>
record_count=2
row_index	Header	Result	Scientific_status
0	personal-02	Inc Unclassified	RESEARCH_PREVIEW
1	personal-01	IncFIA;IncFIB;IncFII	RESEARCH_PREVIEW
csv_rows=2
```

Check that `record_count` and `csv_rows` agree with the number of input records, and that `row_index` and `Header` preserve their order. Save this run ID and full CSV path; each run reuses the same filenames in a new directory. `Scientific_status=RESEARCH_PREVIEW` identifies research-preview results. The `2/2` check applies to the official example. Next time, start the same launcher, choose the runtime and go directly to menu `3`.
