# IncFinder

**English** · [简体中文](README.zh-CN.md)

**We recommend installing `v0.5.0rc2-dist.1`, which includes engine `0.5.0rc2`.**

IncFinder assigns candidate plasmid incompatibility (Inc) labels to individual sequenced records. Give it a FASTA or FASTQ file. Open **inc_results.csv** for one row per record, then inspect the probabilities and run provenance as needed.

**Research preview** · [First run](#quick-start) · [Model card](docs/MODEL_CARD.en.md) · [Package table guide](docs/PACKAGE-TABLES.en.md) · [Input and output examples](#sample-results) · [Architecture](#rc2-architecture)

<a id="quick-start"></a>

## First run

<!-- platform-guides -->

<a id="platform-guides"></a>

<details>
<summary>Windows</summary>

<a id="route-en-windows"></a>

<a id="guide-en-windows-first-run-on-native-windows"></a>

# First run on native Windows

[Choose another platform](README.md#user-content-platform-guides) · [简体中文](README.zh-CN.md#user-content-route-zh-cn-windows)

Install **v0.5.0rc2-dist.1**, which includes engine **0.5.0rc2** and runs on CPU. You will run the two official FASTA records, analyze two practice FASTQ reads, and see the CSV and the Excel worksheet from each run in your terminal.

**Before the first model download**, sign in to Hugging Face, request access to both model repositories and wait for both approvals. Create a personal token with read access to the repositories. If the launcher asks you to sign in, enter the token at its official prompt in the same terminal. A complete, verified model cache can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Model implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Access tokens](https://huggingface.co/docs/hub/security-tokens)

**Disk and network.** The models occupy about 27.36 GB. Allow at least 60 GB free on the model disk, plus space for the software and runtime. Check any personal storage quota. The first installation needs network access to GitHub release assets and Hugging Face.

Use 64-bit Windows 10/11 on x86-64, with 64-bit Windows PowerShell 5.1 or PowerShell 7, curl.exe, tar.exe, certutil.exe and an OpenSSH client with signature verification. The launcher prepares the Python runtime.

Your **home directory** belongs to your Windows account. PowerShell sets `$HOME` to that directory. Keep its default value. For example, account `Lin` might have `C:\Users\Lin`. The download directory in that case is `C:\Users\Lin\IncFinder`. Open PowerShell **in any directory**, and paste the six PowerShell blocks in order in the same window. Continue after each success. The terminal excerpts show repeatable lines. Your account and run directories appear in the full output.

<a id="guide-en-windows-1-check-the-host"></a>

## 1. Check the host

In the PowerShell window you just opened, check the architecture, tools and free space. Use UTF-8 so the launcher can report paths containing non-English names. The command sets `$workDir` to the IncFinder folder in your home directory, for example `C:\Users\Lin\IncFinder`, and creates it if needed.

```powershell
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Open 64-bit PowerShell on Windows x86-64.' }
Get-Command curl.exe,tar.exe,certutil.exe,ssh-keygen.exe | Out-Null
$workDir = Join-Path $HOME 'IncFinder'
[IO.Directory]::CreateDirectory($workDir) | Out-Null
Get-PSDrive -Name (Get-Item -LiteralPath $workDir).PSDrive.Name | Select-Object Name,Free
'Windows x86-64: OK'
```

```text
PS> Get-Command curl.exe,tar.exe,certutil.exe,ssh-keygen.exe | Out-Null
PS> 'Windows x86-64: OK'
Windows x86-64: OK
```

Look for `Windows x86-64: OK`. The Free column shows the number of available bytes on the download drive.

<a id="guide-en-windows-2-download-and-verify-the-launcher"></a>

## 2. Download and verify the launcher

In the same PowerShell window, the command sets `$download` to a temporary download path and `$launcher` to the final executable in your download folder, for example `C:\Users\Lin\IncFinder\incfinder-start.exe`. PowerShell sets `$LASTEXITCODE` after curl.exe runs. Zero means the download succeeded. The block then checks the published SHA-256 before moving the file into place. [Signed release launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe)

```powershell
$launcher = Join-Path $workDir 'incfinder-start.exe'
$download = Join-Path $workDir 'incfinder-start.download'
curl.exe --fail --location --silent --show-error --retry 3 `
  --output $download `
  'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe'
if ($LASTEXITCODE -ne 0) { throw 'Launcher download failed.' }
if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne '85fe0390323da3d9b5c685d1205cca48d2401b5e8814b30fcd5f67acbc98eb54') {
  throw 'Launcher SHA-256 mismatch.'
}
Move-Item -LiteralPath $download -Destination $launcher -Force
'Launcher SHA-256: OK'
```

```text
PS> if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne '85fe0390323da3d9b5c685d1205cca48d2401b5e8814b30fcd5f67acbc98eb54') {
>> throw 'Launcher SHA-256 mismatch.'
>> }
PS> 'Launcher SHA-256: OK'
Launcher SHA-256: OK
```

The checksum confirmation means the launcher matches the signed release. Continue after this line appears.

<a id="guide-en-windows-3-install-and-run-the-official-fasta"></a>

## 3. Install and run the official FASTA

PowerShell creates a fresh temporary log for the official example and stores its full path in `$demoLog`. Run this block in the same host terminal. The `install` command prepares the software, checks the models and runs the official FASTA. Leave the window open until the command finishes.

```powershell
$demoLog = (New-TemporaryFile).FullName
& $launcher install | Tee-Object -FilePath $demoLog
if ($LASTEXITCODE -ne 0) { throw 'Official example failed.' }
```

```text
PS> & $launcher install | Tee-Object -FilePath $demoLog
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · windows · CPU · ct
```

Look for `Official example verified: 2/2`. The launcher also prints a full CSV path and a full Excel path for this run.

<a id="guide-en-windows-4-view-this-runs-csv-and-excel"></a>

## 4. View this run’s CSV and Excel

In the same window, define a result viewer and run it on the official log. PowerShell passes the log path in `$Log` and stores its lines in `$lines`. The function reads the paths named `CSV:` and `Excel:` from the log into `$csv` and `$excel`. It prints the CSV, then uses the built-in tar.exe and XML reader to show the Header and Result cells from the workbook’s Inc_result sheet. `$book`, `$sheet`, `$table` and `$row` are filled automatically with the workbook metadata, selected sheet, cell table and current row. The launcher creates a new run directory under `$HOME\IncFinder\results\v0.5.0rc2-dist.1\windows\` each time.

```powershell
function Show-IncFinderResult([string]$Log) {
  $lines = Get-Content -LiteralPath $Log
  $csv = ($lines | Select-String '^CSV: (.+)$').Matches.Groups[1].Value
  $excel = ($lines | Select-String '^Excel: (.+)$').Matches.Groups[1].Value
  Get-Item -LiteralPath $csv,$excel -ErrorAction Stop | Out-Null
  "CSV: $csv"
  Get-Content -LiteralPath $csv -Encoding UTF8
  "Excel: $excel"
  [xml]$book = (tar.exe -xOf $excel xl/workbook.xml) -join ''
  if ($LASTEXITCODE -ne 0) { throw 'Cannot read the workbook.' }
  $sheet = $book.workbook.sheets.sheet | Where-Object { $_.name -eq 'Inc_result' }
  if (-not $sheet) { throw 'Inc_result sheet missing.' }
  [xml]$table = (tar.exe -xOf $excel "xl/worksheets/sheet$($sheet.sheetId).xml") -join ''
  if ($LASTEXITCODE -ne 0) { throw 'Cannot read Inc_result.' }
  'Excel / Inc_result'
  foreach ($row in $table.worksheet.sheetData.row) {
    "{0}  {1}" -f $row.c[1].'is'.t, $row.c[2].'is'.t
  }
}
Show-IncFinderResult $demoLog
```

```text
PS> Show-IncFinderResult $demoLog
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
test_frag_000000001  IncFIA;IncFIB;IncFII
test_frag_000000002  Inc Unclassified
```

Find both official records in the CSV, then again below `Excel / Inc_result`. The first is `test_frag_000000001` and the second is `test_frag_000000002`. The two paths printed above the data identify the files you just generated.

<a id="guide-en-windows-5-download-and-verify-the-practice-fastq"></a>

## 5. Download and verify the practice FASTQ

In the same PowerShell window, the command sets `$practiceFile` to `own-reads.fastq` inside your download directory, downloads the two-record file there and checks its SHA-256. [Practice FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

```powershell
$practiceFile = Join-Path $workDir 'own-reads.fastq'
curl.exe --fail --location --silent --show-error --retry 3 `
  --output $practiceFile `
  'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
if ($LASTEXITCODE -ne 0) { throw 'FASTQ download failed.' }
if ((Get-FileHash -LiteralPath $practiceFile -Algorithm SHA256).Hash -ne 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41') {
  throw 'FASTQ SHA-256 mismatch.'
}
'own-reads.fastq SHA-256: OK'
```

```text
PS> if ((Get-FileHash -LiteralPath $practiceFile -Algorithm SHA256).Hash -ne 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41') {
>> throw 'FASTQ SHA-256 mismatch.'
>> }
PS> 'own-reads.fastq SHA-256: OK'
own-reads.fastq SHA-256: OK
```

The checksum confirmation identifies the exact practice FASTQ used below. Leave it in the download directory.

<a id="guide-en-windows-6-analyze-the-practice-file-and-view-its-results"></a>

## 6. Analyze the practice file and view its results

PowerShell sets `$practiceLog` to a new temporary log for this run. Run the block in the same host terminal. It analyzes the file from step 5 and passes this second log to the same viewer.

```powershell
$practiceLog = (New-TemporaryFile).FullName
& $launcher run $practiceFile | Tee-Object -FilePath $practiceLog
if ($LASTEXITCODE -ne 0) { throw 'Practice run failed.' }
Show-IncFinderResult $practiceLog
```

```text
PS> Show-IncFinderResult $practiceLog
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
read-z  Inc Unclassified
read-a  IncFIA;IncFIB;IncFII
```

Both views should show `read-z` first and `read-a` second, matching the FASTQ. The displayed paths now point to the practice run. The CSV’s `Scientific_status` field reads `RESEARCH_PREVIEW`.

<a id="guide-en-windows-reopen-a-workbook-or-change-settings"></a>

## Reopen a workbook or change settings

To open the full workbook in your associated desktop application, use `Invoke-Item -LiteralPath ((Get-Content -LiteralPath $practiceLog | Select-String '^Excel: (.+)$').Matches.Groups[1].Value)`. Use `$demoLog` in the same command for the official workbook. The terminal viewer in step 4 also works without a desktop application.

For a later run, start `& $launcher` in the same window. Choose Native at the runtime prompt. Menu 3 accepts your own FASTA, FASTQ or gzip file. Menu 4 changes settings such as the results directory or the default `ct` thresholds.

If a checksum fails, repeat that download. For HTTP 401 or 403 during model setup, check access to both repositories and the read permission on your token, then repeat step 3. If a result path is missing, read the error from the preceding run. Repeat the failed block before opening its outputs. [Result fields](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#sample-results)

</details>

<details>
<summary>Native Linux · use the official launcher</summary>

<a id="route-en-linux-launcher"></a>

<a id="guide-en-linux-incfinder-on-native-linux-x86-64"></a>

# IncFinder on native Linux x86-64

[First run with the launcher](#user-content-guide-en-linux-first-install) · [Install the CLI in your active Conda environment](#user-content-guide-en-linux-conda-install) · [Analyze your files with the installed launcher](#user-content-guide-en-linux-single-file) · [Analyze your files with the installed Conda CLI](#user-content-guide-en-linux-cli-single-file) · [Batch analysis with the launcher](#user-content-guide-en-linux-batch-files) · [Other platforms](README.md#user-content-platform-guides) · [简体中文](README.zh-CN.md#user-content-route-zh-cn-linux-launcher)

The recommended distribution **v0.5.0rc2-dist.1** includes engine **0.5.0rc2**. Open Bash in any directory. Start at the section for your installation method and copy its Bash blocks in order. Terminal excerpts shorten variable paths with an ellipsis. Your terminal prints the full paths.

<a id="guide-en-linux-first-install"></a>
<a id="guide-en-linux-first-run-with-the-official-launcher"></a>

## First run with the official launcher

Before downloading models, sign in to Hugging Face and request access to both repositories with the same account. Once approved, use a personal read token at the official login prompt. The terminal hides the token as you type. An existing verified model directory can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

The models occupy 27.36 GB. Allow at least 60 GB on the model drive for setup, plus space for the software and results. Check your quota on a shared machine. The first installation needs access to GitHub and Hugging Face, Bash, curl, GNU coreutils, tar, sed and an OpenSSH client with signature verification.

<a id="guide-en-linux-1-prepare-your-terminal"></a>
<a id="guide-en-linux-1-check-the-platform-and-download-location"></a>

### 1. Check the platform and download location

Linux assigns a personal home directory to each account. Bash expands the system setting `$HOME` to that directory. Keep the system value. For user `lin` this is usually `/home/lin`, so `"$HOME/IncFinder"` would be `/home/lin/IncFinder`. Run this block from any directory.

```bash
uname -sm
command -v curl ssh-keygen tar sha256sum
mkdir -p "$HOME/IncFinder" && df -h "$HOME/IncFinder"
```

```text
$ uname -sm
Linux x86_64
$ command -v curl ssh-keygen tar sha256sum
/usr/bin/curl
/usr/bin/ssh-keygen
/usr/bin/tar
/usr/bin/sha256sum
```

Look for `Linux x86_64`, a path for each tool and enough available space on the drive.

<a id="guide-en-linux-2-download-and-verify-the-launcher"></a>

### 2. Download and verify the launcher

In the same Bash, download the Linux launcher to a temporary filename in your download directory. Compare its bytes to the SHA-256 from the signed distribution, then make the verified file executable.

```bash
(
  set -e
  cd "$HOME/IncFinder"
  curl -fLsS --retry 3 -o incfinder-start.download \
    'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64'
  echo '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8  incfinder-start.download' | LC_ALL=C sha256sum -c -
  chmod u+x incfinder-start.download
  mv -- incfinder-start.download incfinder-start
)
```

```text
$ echo '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8  incfinder-start.download' | LC_ALL=C sha256sum -c -
incfinder-start.download: OK
```

Continue when the checksum says `OK`. If it fails, repeat the download block. [Signed launcher checksums](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS)

<a id="guide-en-linux-3-install-and-run-the-official-fasta-example"></a>
<a id="guide-en-linux-3-install-and-run-the-official-fasta"></a>

### 3. Install and run the official FASTA

In the same terminal, run `install`. The launcher prepares the software and models and analyzes the bundled FASTA. Bash sets `demo_log` to the new filename returned by `mktemp`, for example `/tmp/tmp.A1b2C3`. Keep the generated value. The log records just this run while `tee` shows the same output on screen.

```bash
set -o pipefail
demo_log=$(mktemp) && "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · linux · CPU · ct
```

Look for `Official example verified: 2/2` and the two `test_frag` records. The printed CSV and Excel paths belong to this run under `"$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/"`. A 401 or 403 during model download calls for checking the account and its access to both repositories.

<a id="guide-en-linux-4-read-the-results-from-this-official-run"></a>
<a id="guide-en-linux-4-read-the-csv-from-this-run"></a>

### 4. Read the CSV from this run

In the same Bash, read the full CSV path from the official run log. Display its header and first records.

```bash
head -n 4 -- "$(sed -n 's/^CSV: //p' "$demo_log")"
```

```text
$ head -n 4 -- "$(sed -n 's/^CSV: //p' "$demo_log")"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
```

The official example contains two rows. Open the workbook at the `Excel:` path in the same terminal output.

</details>

<details>
<summary>Native Linux · analyze your files with the installed launcher</summary>

<a id="route-en-linux-launcher-daily"></a>

<a id="guide-en-linux-single-file"></a>
<a id="guide-en-linux-already-installed-analyze-one-file"></a>
<a id="guide-en-linux-analyze-your-files-with-the-installed-launcher"></a>

## Analyze your files with the installed launcher

Open a fresh Bash in any directory. Linux assigns each account a home directory, which Bash expands as `$HOME`. Keep the system value. For example, user `lin` may have `/home/lin`. The installed launcher is `"$HOME/IncFinder/incfinder-start"`. Use `"$HOME/IncFinder/inputs"` for small inputs, or pass an existing data-drive path directly. This chapter creates a new log for your file.

<a id="guide-en-linux-5-download-and-verify-the-practice-fastq"></a>
<a id="guide-en-linux-1-download-and-check-the-practice-file"></a>

### 1. Download and check the practice file

From any directory, put the official two-record FASTQ in your input directory and verify its checksum. The commands check an existing file with this name before you analyze it.

```bash
(
  set -e
  mkdir -p "$HOME/IncFinder/inputs"
  cd "$HOME/IncFinder/inputs"
  if [[ ! -e own-reads.fastq ]]; then
    curl -fLsS --retry 3 -o own-reads.fastq.download \
      'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
    mv -n -- own-reads.fastq.download own-reads.fastq
  fi
  echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
)
```

```text
$ echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
own-reads.fastq: OK
```

Look for `own-reads.fastq: OK`. If a file with this name has different contents, keep it as your own data and place the official practice download in the designated location before continuing.

<a id="guide-en-linux-6-analyze-the-practice-reads-and-read-the-new-results"></a>
<a id="guide-en-linux-2-analyze-one-file"></a>

### 2. Analyze one file

Run the installed launcher on the practice file in this Bash. Bash sets `run_log` to a new filename from `mktemp`, for example `/tmp/tmp.X7y8Z9`. Keep the generated value. The braces and `tee` record this run for the next step.

```bash
set -o pipefail
run_log=$(mktemp) && {
  "$HOME/IncFinder/incfinder-start" run "$HOME/IncFinder/inputs/own-reads.fastq"
} | tee "$run_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" run "$HOME/IncFinder/inputs/own-reads.fastq"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

The records appear as `read-z` then `read-a`. The printed CSV and Excel paths identify a new results directory. For your own data keep its filename and replace only the path following `run`. Large data can stay on their original drive. For example, a quoted server path can be `"/data/lin/June reads/sample A.fastq.gz"`. The launcher recognizes FASTA and FASTQ by content. A `.gz` input must be a gzip stream.

<a id="guide-en-linux-3-read-the-practice-csv"></a>
<a id="guide-en-linux-3-open-this-runs-csv-and-workbook"></a>

### 3. Open this run’s CSV and workbook

In the same terminal, let Bash read the two absolute paths printed in this run. It assigns them to `csv` and `excel`, for example `/home/lin/IncFinder/results/v0.5.0rc2-dist.1/linux/run-…/inc_results.csv`. Preview the CSV and use the Python 3 standard library to read `Inc_result`, the fourth sheet of this version’s workbook.

```bash
csv=$(sed -n 's/^CSV: //p' "$run_log")
excel=$(sed -n 's/^Excel: //p' "$run_log")
head -n 3 -- "$csv"
python3 - "$excel" <<'PY'
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as workbook:
    sheet = ET.fromstring(workbook.read("xl/worksheets/sheet4.xml"))
    for row in sheet.findall(".//{*}sheetData/{*}row")[:3]:
        print(*(cell.findtext("{*}is/{*}t") for cell in row.findall("{*}c")[1:3]))
PY
```

```text
$ head -n 3 -- "$csv"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
$ python3 - "$excel" <<'PY'
…
PY
Header Result
read-z Inc Unclassified
read-a IncFIA;IncFIB;IncFII
```

Both previews show `read-z` followed by `read-a`. On a Linux desktop with a spreadsheet application, `xdg-open "$excel"` opens the same workbook. [Result fields](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#sample-results)

<a id="guide-en-linux-4-run-a-file-whose-name-contains-a-space"></a>

### 4. Run a file whose name contains a space

In the same terminal, `mktemp` assigns a fresh directory to `example_dir`, for example `/home/lin/IncFinder/inputs/demo.ABC123`. Copy the practice data there under a name containing a space. `run_log` will point to this run’s new log.

```bash
example_dir=$(mktemp -d "$HOME/IncFinder/inputs/demo.XXXXXX") &&
  cp -- "$HOME/IncFinder/inputs/own-reads.fastq" "$example_dir/sample A.fastq" &&
  run_log=$(mktemp) &&
  "$HOME/IncFinder/incfinder-start" run "$example_dir/sample A.fastq" | tee "$run_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" run "$example_dir/sample A.fastq" | tee "$run_log"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

Repeat the preview block above to open this run’s two files. Double quotes keep the path with spaces together. Type a filename prefix and press Tab to complete it. For your data, change only the input path after `run`.

<a id="guide-en-linux-batch-files"></a>
<a id="guide-en-linux-optional-analyze-a-directory-of-files"></a>

## Optional: analyze a directory of files

<a id="guide-en-linux-1-prepare-two-independent-inputs"></a>

### 1. Prepare two independent inputs

Start in Bash after downloading the practice FASTQ. The command creates a new directory and assigns its path to `batch_dir`, for example `/home/lin/IncFinder/batch-inputs.a1B2c3`. Keep that value for this exercise. For an existing directory, set it to the original path, for example `batch_dir="/data/lin/June reads"`.

```bash
batch_dir=$(mktemp -d "$HOME/IncFinder/batch-inputs.XXXXXX") && (
  set -e
  cd "$batch_dir"
  cp -- "$HOME/IncFinder/inputs/own-reads.fastq" .
  curl -fLsS --retry 3 -o 'official A.fasta' \
    'https://chrisjack007.github.io/IncFinder_showcase/NT_V3_650M_TSRF_SW/examples/sample.fasta'
  echo '60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956  official A.fasta' | LC_ALL=C sha256sum -c -
  gzip -- 'official A.fasta'
  printf '%s\n' *
)
```

```text
$ gzip -- 'official A.fasta'
$ printf '%s\n' *
official A.fasta.gz
own-reads.fastq
```

The directory now holds a gzip-compressed official FASTA and a plain practice FASTQ. Each input will have its own results.

<a id="guide-en-linux-2-run-each-file-and-keep-its-output-paths"></a>

### 2. Run each file and keep its output paths

In the same Bash, `mktemp` supplies a new `batch_log`, for example `/home/lin/IncFinder/batch-run.X7y8Z9`. Bash sets `PWD` to the working directory and `file` to one input at a time. The loop initializes `seen` and `status` to zero to track whether it found an input and whether any run failed. Keep these automatic settings. It checks regular files in this directory with FASTA, FASTQ or gzip extensions, ignoring case.

```bash
set -o pipefail
batch_log=$(mktemp "$HOME/IncFinder/batch-run.XXXXXX") && (
  printf 'Batch log: %s\n' "$batch_log"
  cd -- "$batch_dir" || exit 1
  shopt -s nullglob nocaseglob
  seen=0
  status=0
  for file in "$PWD"/*.{fa,fas,fna,fasta,fq,fastq,gz}; do
    [[ -f "$file" ]] || continue
    seen=1
    printf '\nInput: %s\n' "$file"
    if ! "$HOME/IncFinder/incfinder-start" run "$file"; then
      printf 'Failed, continuing: %s\n' "$file" >&2
      status=1
    fi
  done
  (( seen )) || printf 'No matching input files.\n'
  exit "$status"
) 2>&1 | tee "$batch_log"
```

```text
$ printf '\nInput: %s\n' "$file"
Input: …/own-reads.fastq
$ "$HOME/IncFinder/incfinder-start" run "$file"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
Input: …/official A.fasta.gz
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
```

Each input is printed directly before its CSV and Excel paths. An empty directory prints a message and succeeds. If one file fails, the loop names it, continues with the remaining files and returns status 1 for the batch.

<a id="guide-en-linux-settings-and-troubleshooting"></a>

The launcher menu also lets you select a verified model directory and change future result locations. The commands above use the default results directory.

</details>

<details>
<summary>Native Linux · install into your active compatible Conda environment</summary>

<a id="route-en-linux-conda"></a>

<a id="guide-en-linux-conda-install"></a>
<a id="guide-en-linux-install-incfinder-in-your-active-conda-environment"></a>

## Install incfinder in your active Conda environment

Start in a new Bash with your existing compatible environment. Its name is up to you. Linux installer patch **v0.5.0rc2-installer.2** installs engine **0.5.0rc2**. We tested Python 3.12.15, NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.0, joblib 1.5.3, PyTorch 2.11.0 CPU, transformers 4.57.6 and openpyxl 3.1.5.

**Personal authorization.** For the first download, request read access to both Hugging Face repositories and run `hf auth login` in your active environment. Enter your token only at the official prompt. You may reuse a verified model cache. Models occupy about 27.36 GB. Allow at least 60 GB for initial model setup plus space for software and results. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

<a id="guide-en-linux-1-check-the-active-environment-and-free-space"></a>

### 1. Check the active environment and free space

Open Bash anywhere and activate your usual target environment. Linux assigns each account a personal home directory. Bash expands the system value `$HOME` to that location, for example `/home/lin` for user lin. Activating Conda sets `$CONDA_PREFIX` to the full environment path, such as `/home/lin/miniforge3/envs/research-tools`. Keep both values. Check the writable prefix, required tools and free space.

```bash
test -n "${CONDA_PREFIX:-}" && test -w "$CONDA_PREFIX/conda-meta" &&
  printf 'Active prefix: %s\n' "$CONDA_PREFIX" && python -V
uname -sm
command -v curl ssh-keygen sha256sum tar
df -h "$HOME"
```

```text
$ python -V
Python 3.12.15
$ uname -sm
Linux x86_64
```

Look for your active prefix, Python version, `Linux x86_64` and four tool paths. If the prefix line is missing, activate an environment you can write to.

<a id="guide-en-linux-2-download-verify-and-extract-the-signed-patch"></a>

### 2. Download, verify and extract the signed patch

In this Bash, the block sets `release` to the fixed release URL and assigns each of the five filenames in turn to `file`, for example `SHA256SUMS`. Keep both values. Files go into the dedicated `"$HOME/IncFinder/installer.2"` directory, for example `/home/lin/IncFinder/installer.2`.

```bash
(
  set -e
  mkdir -p "$HOME/IncFinder/installer.2"
  cd "$HOME/IncFinder/installer.2"
  release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-installer.2
  for file in allowed_signers SHA256SUMS SHA256SUMS.sig installer-patch.json incfinder-0.5.0rc2-installer.2-linux-64.tar.gz; do
    curl -fLsS --retry 3 -o "$file" "$release/$file"
  done
  echo '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | LC_ALL=C sha256sum -c -
  ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
  LC_ALL=C sha256sum --check --strict SHA256SUMS
  tar -xzf incfinder-0.5.0rc2-installer.2-linux-64.tar.gz
)
```

```text
$ ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
Good "incfinder-release" signature for incfinder-release with ED25519 key SHA256:MoIhr1BXeQBxbBFtycnWNica1CWnm/uguMkVGUnJGXY
$ LC_ALL=C sha256sum --check --strict SHA256SUMS
allowed_signers: OK
incfinder-0.5.0rc2-installer.2-linux-64.tar.gz: OK
installer-patch.json: OK
```

Look for the registered fingerprint and three `OK` results. Continue after extraction succeeds. [Installer patch release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-installer.2)

<a id="guide-en-linux-3-install-into-this-environment-and-call-the-cli"></a>

### 3. Install into this environment and call the CLI

Run the installer from your current directory. Read the transaction before confirming. On the compatible test environments it added only `incfinder 0.5.0rc2`. Enter `y` if the proposed changes are what you expect.

```bash
bash "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/install.sh" &&
  test "$(command -v incfinder)" = "$CONDA_PREFIX/bin/incfinder" &&
  command -v incfinder && incfinder version
```

```text
$ bash "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/install.sh"
…
incfinder 0.5.0rc2
$ command -v incfinder
…/envs/research-tools/bin/incfinder
$ incfinder version
incfinder 0.5.0rc2
```

The executable must be in your active environment’s `bin` directory and report `0.5.0rc2`. In a new Bash, activate this same environment as usual and run `command -v incfinder` and `incfinder version` from anywhere.

<a id="guide-en-linux-4-prepare-models-and-check-dependencies"></a>

### 4. Prepare models and check dependencies

Bash assigns the model directory to `models`. If you or your administrator set `INCFINDER_MODEL_DIR`, the block uses that cache. Otherwise it uses `"$HOME/IncFinder/models/0.5.0rc2"`, for example `/home/lin/IncFinder/models/0.5.0rc2`. Complete the personal login above before your first download. The block prepares missing weights, verifies the directory and checks the environment.

```bash
models="${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models/0.5.0rc2}"
if [[ ! -s "$models/ntv3/model.safetensors" || ! -s "$models/rf/stage1.joblib" || ! -s "$models/rf/stage2.joblib" ]]; then
  incfinder models install --model-dir "$models" --download-rf --download-ntv3
fi &&
  incfinder models verify --model-dir "$models" &&
  incfinder doctor --model-dir "$models"
```

```text
$ incfinder models verify --model-dir "$models"
{
  "status": "PASS",
…
$ incfinder doctor --model-dir "$models"
{
  "status": "PASS",
…
```

Both checks must report top-level `status` equal to `PASS`. The verified cache used here contained 14 files totaling 27,355,546,961 bytes. If doctor identifies a missing or incompatible dependency, compare the target environment with the released `environment.yml`, then repeat this step. In the minimal test environment version succeeded, while doctor and predict exited 2.

<a id="guide-en-linux-5-analyze-the-official-fasta-from-the-verified-archive"></a>

### 5. Analyze the official FASTA from the verified archive

Use the extracted `examples/sample.fasta`. The CLI needs an output directory that does not yet exist. Bash assigns the new temporary parent to `run_dir`, for example `/home/lin/IncFinder/results/cli/run.A1b2C3d4`. Keep the generated path. The CLI creates the `official` subdirectory. The launcher has its own default under `results/v0.5.0rc2-dist.1/linux/`.

```bash
mkdir -p "$HOME/IncFinder/results/cli"
run_dir=$(mktemp -d "$HOME/IncFinder/results/cli/run.XXXXXXXX") &&
incfinder predict "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/examples/sample.fasta" \
  --model-dir "$models" \
  --output "$run_dir/official" \
  --device cpu \
  --batch-size 1 \
  --threads 4 \
  --jobs 1 \
  --threshold-mode ct \
  --allow-encoder-drift
```

```text
$ incfinder predict "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/examples/sample.fasta" \
  --model-dir "$models" \
  --output "$run_dir/official" \
  --device cpu \
  --batch-size 1 \
  --threads 4 \
  --jobs 1 \
  --threshold-mode ct \
  --allow-encoder-drift
Verifying frozen model files (SHA-256)...
Writing and reading back the XLSX workbook...
…
  "execution_status": "PASS",
```

Look for `execution_status` equal to `PASS`. This run uses CPU, four threads, one RF job and the released ct thresholds. Encoder equivalence remains unestablished. The explicit drift flag accepts that research-preview condition.

<a id="guide-en-linux-6-open-the-official-csv-and-workbook"></a>

### 6. Open the official CSV and workbook

Bash assigns the official output path to `report`, for example `/home/lin/IncFinder/results/cli/run.A1b2C3d4/official`. Keep the generated value. Print both paths, the CSV header and records, and the two rows read directly from the workbook’s `Inc_result` sheet.

```bash
report="$run_dir/official"
printf 'CSV: %s\nExcel: %s\n' "$report/inc_results.csv" "$report/inc_predictions.xlsx"
head -n 3 -- "$report/inc_results.csv"
python - "$report/inc_predictions.xlsx" <<'PY'
import sys
from openpyxl import load_workbook
book = load_workbook(sys.argv[1], read_only=True, data_only=True)
for row in book["Inc_result"].iter_rows(min_row=2, max_row=3, values_only=True):
    print(row[1], row[2])
book.close()
PY
```

```text
$ head -n 3 -- "$report/inc_results.csv"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
$ python - "$report/inc_predictions.xlsx" <<'PY'
…
PY
test_frag_000000001 IncFIA;IncFIB;IncFII
test_frag_000000002 Inc Unclassified
```

Both formats must list `test_frag_000000001` followed by `test_frag_000000002`. You can also open the printed Excel path in a spreadsheet application.

[Next time, start at the installed CLI section to analyze your files.](#user-content-guide-en-linux-cli-single-file)

</details>

<details>
<summary>Native Linux · analyze your files with the installed Conda CLI</summary>

<a id="route-en-linux-conda-daily"></a>

<a id="guide-en-linux-cli-single-file"></a>
<a id="guide-en-linux-analyze-your-files-with-the-installed-conda-cli"></a>

## Analyze your files with the installed Conda CLI

Open a new Bash in any directory and activate your usual compatible Conda environment containing `incfinder`. Linux assigns each account a home directory. Bash gets `$HOME` from the system, for example `/home/lin` for the account `lin`. Conda sets `$CONDA_PREFIX` on activation, for example `/home/lin/miniforge3/envs/research-tools`. Keep the values provided by your system.

<a id="guide-en-linux-1-check-which-incfinder-will-run"></a>

### 1. Check which incfinder will run

Run this in your new terminal. Check that Bash will start the executable in the active environment’s `bin` directory.

```bash
test -n "${CONDA_PREFIX:-}" &&
  test "$(command -v incfinder)" = "$CONDA_PREFIX/bin/incfinder" &&
  command -v incfinder && incfinder version
```

```text
$ command -v incfinder && incfinder version
…/envs/research-tools/bin/incfinder
incfinder 0.5.0rc2
```

Continue when the path belongs to your environment and the version is `0.5.0rc2`. If these lines are missing, activate the environment containing the CLI.

<a id="guide-en-linux-2-verify-the-installed-models"></a>

### 2. Verify the installed models

The CLI uses `INCFINDER_MODEL_DIR` when configured, then the model location saved by the official installer. If neither is configured, this block sets the tutorial’s default for this Bash, for example `/home/lin/IncFinder/models/0.5.0rc2`. It verifies the installed files offline.

```bash
if [[ ! -v INCFINDER_MODEL_DIR && ! -e "$CONDA_PREFIX/share/incfinder/model-location.json" ]]; then
  export INCFINDER_MODEL_DIR="$HOME/IncFinder/models/0.5.0rc2"
fi
incfinder models verify
```

```text
$ incfinder models verify
{
  "status": "PASS",
  …
```

Proceed when the top-level `status` is `PASS`. If files are missing or verification fails, use the [model setup instructions](#user-content-guide-en-linux-conda-install) to check the location used by your installation.

<a id="guide-en-linux-7-put-the-practice-fastq-in-your-inputs-directory"></a>
<a id="guide-en-linux-3-choose-the-practice-file-or-your-own-input"></a>

### 3. Choose the practice file or your own input

Prepare and verify the practice FASTQ under `IncFinder/inputs/` in your home directory. The last line sets `input` to its path, for example `/home/lin/IncFinder/inputs/own-reads.fastq`. For your own data, set only `input` to the original path and keep the filename.

```bash
(
  set -e
  mkdir -p "$HOME/IncFinder/inputs"
  cd "$HOME/IncFinder/inputs"
  if [[ ! -e own-reads.fastq ]]; then
    curl -fLsS --retry 3 -o own-reads.fastq.download \
      'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
    mv -n -- own-reads.fastq.download own-reads.fastq
  fi
  echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
) &&
  input="$HOME/IncFinder/inputs/own-reads.fastq"
```

```text
$ echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
own-reads.fastq: OK
```

Use the practice file once its digest is OK. Personal FASTA, FASTQ and genuine gzip-compressed `.gz` files can stay on their original storage.

<a id="guide-en-linux-8-analyze-the-practice-reads"></a>
<a id="guide-en-linux-4-analyze-the-selected-file"></a>

### 4. Analyze the selected file

In the same Bash, `mktemp` creates a fresh parent directory named by `run_dir`. Bash sets `report` to a new child path, for example `/home/lin/IncFinder/results/cli/run.a1b2c3d4/result`. The CLI creates that child. Copy this block again for each new analysis.

```bash
mkdir -p "$HOME/IncFinder/results/cli" &&
  run_dir=$(mktemp -d "$HOME/IncFinder/results/cli/run.XXXXXXXX") &&
  report="$run_dir/result" &&
  incfinder predict "$input" \
    --output "$report" \
    --device cpu \
    --batch-size 1 \
    --threads 4 \
    --jobs 1 \
    --threshold-mode ct \
    --allow-encoder-drift
```

```text
$ mkdir -p "$HOME/IncFinder/results/cli" &&
  run_dir=$(mktemp -d "$HOME/IncFinder/results/cli/run.XXXXXXXX") &&
  report="$run_dir/result" &&
  incfinder predict "$input" \
    --output "$report" \
    --device cpu \
    --batch-size 1 \
    --threads 4 \
    --jobs 1 \
    --threshold-mode ct \
    --allow-encoder-drift
Verifying frozen model files (SHA-256)...
Writing and reading back the XLSX workbook...
…
  "execution_status": "PASS",
```

Open the results once `execution_status` reads `PASS`. This CLI route uses `results/cli`. The official launcher prints its own run directory.

<a id="guide-en-linux-9-open-the-practice-csv-and-workbook"></a>
<a id="guide-en-linux-5-open-this-runs-csv-and-excel-workbook"></a>

### 5. Open this run’s CSV and Excel workbook

Use the `report` from this run. Print both full paths, preview the CSV and open the workbook’s `Inc_result` sheet with Python from the active environment.

```bash
printf 'CSV: %s\nExcel: %s\n' "$report/inc_results.csv" "$report/inc_predictions.xlsx"
head -n 3 -- "$report/inc_results.csv"
python - "$report/inc_predictions.xlsx" <<'PY'
import sys
from openpyxl import load_workbook
book = load_workbook(sys.argv[1], read_only=True, data_only=True)
for row in book["Inc_result"].iter_rows(min_row=2, max_row=3, values_only=True):
    print(row[1], row[2])
book.close()
PY
```

```text
$ head -n 3 -- "$report/inc_results.csv"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
$ python - "$report/inc_predictions.xlsx" <<'PY'
…
PY
read-z Inc Unclassified
read-a IncFIA;IncFIB;IncFII
```

Both previews list `read-z` followed by `read-a` for the practice input. On a desktop you can also open the workbook at the exact path printed above.

<a id="guide-en-linux-10-use-your-own-filename-including-spaces"></a>
<a id="guide-en-linux-6-use-a-filename-containing-spaces"></a>

### 6. Use a filename containing spaces

Stay in the same terminal. `mktemp` sets `example_dir` to a fresh demonstration directory, for example `/home/lin/IncFinder/inputs/demo.ABC123`. The commands create a real `sample A.fastq` and select it as `input`.

```bash
example_dir=$(mktemp -d "$HOME/IncFinder/inputs/demo.XXXXXX") &&
  cp -- "$HOME/IncFinder/inputs/own-reads.fastq" "$example_dir/sample A.fastq" &&
  input="$example_dir/sample A.fastq" &&
  printf 'Input: %s\n' "$input"
```

```text
$ printf 'Input: %s\n' "$input"
Input: …/IncFinder/inputs/demo.…/sample A.fastq
```

Copy steps 4 and 5 again. Expect new `CSV:` and `Excel:` paths and the same two practice records. For your own file change only the value of `input`. Keep the quotes around spaces, or complete a path prefix with Tab.

</details>

<details>
<summary>Docker on a Windows host</summary>

<a id="route-en-docker-windows"></a>

<a id="guide-en-docker-windows-first-run-with-docker-on-a-windows-host"></a>

# First run with Docker on a Windows host

[Choose another platform](README.md#user-content-platform-guides) · [简体中文](README.zh-CN.md#user-content-route-zh-cn-docker-windows)

Install **v0.5.0rc2-dist.1**, which includes engine **0.5.0rc2** and runs on CPU. You will run the two official FASTA records, analyze two practice FASTQ reads, and see the CSV and the Excel worksheet from each run in your terminal.

**Before the first model download**, sign in to Hugging Face, request access to both model repositories and wait for both approvals. Create a personal token with read access to the repositories. If the launcher asks you to sign in, enter the token at its official prompt in the same terminal. A complete, verified model cache can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Model implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Access tokens](https://huggingface.co/docs/hub/security-tokens)

**Disk and network.** The models occupy about 27.36 GB. Allow at least 60 GB free on the model disk, plus space for the software and runtime. Check any personal storage quota. The first installation needs network access to GitHub release assets and Hugging Face. Also check the disk and storage limit used by your Docker engine.

Use 64-bit Windows 10/11 on x86-64, with 64-bit Windows PowerShell 5.1 or PowerShell 7, curl.exe, tar.exe, certutil.exe and an OpenSSH client with signature verification. Start Docker Desktop, switch to Linux containers and wait for the engine to report ready. Run these commands in Windows PowerShell on the host. [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/)

Your **home directory** belongs to your Windows account. PowerShell sets `$HOME` to that directory. Keep its default value. For example, account `Lin` might have `C:\Users\Lin`. The download directory in that case is `C:\Users\Lin\IncFinder`. Open PowerShell **in any directory**, and paste the six PowerShell blocks in order in the same window. Continue after each success. The terminal excerpts show repeatable lines. Your account and run directories appear in the full output.

<a id="guide-en-docker-windows-1-check-the-host"></a>

## 1. Check the host

In the PowerShell window you just opened, check the architecture, tools and free space. Use UTF-8 so the launcher can report paths containing non-English names. The command sets `$workDir` to the IncFinder folder in your home directory, for example `C:\Users\Lin\IncFinder`, and creates it if needed. It sets `$engine` from the Docker server response and checks for `linux/amd64`.

```powershell
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'Open 64-bit PowerShell on Windows x86-64.' }
Get-Command curl.exe,tar.exe,certutil.exe,ssh-keygen.exe,docker.exe | Out-Null
$workDir = Join-Path $HOME 'IncFinder'
[IO.Directory]::CreateDirectory($workDir) | Out-Null
Get-PSDrive -Name (Get-Item -LiteralPath $workDir).PSDrive.Name | Select-Object Name,Free
$engine = docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
if ($LASTEXITCODE -ne 0 -or $engine -ne 'linux/amd64') { throw 'Start a Linux/amd64 Docker engine.' }
"Engine: $engine"
'Windows x86-64: OK'
```

```text
PS> Get-Command curl.exe,tar.exe,certutil.exe,ssh-keygen.exe,docker.exe | Out-Null
PS> $engine = docker version --format '{{.Server.Os}}/{{.Server.Arch}}'
PS> "Engine: $engine"
Engine: linux/amd64
PS> 'Windows x86-64: OK'
Windows x86-64: OK
```

Look for `Windows x86-64: OK` and `Engine: linux/amd64`. The Free column shows the number of available bytes on the download drive.

<a id="guide-en-docker-windows-2-download-and-verify-the-launcher"></a>

## 2. Download and verify the launcher

In the same PowerShell window, the command sets `$download` to a temporary download path and `$launcher` to the final executable in your download folder, for example `C:\Users\Lin\IncFinder\incfinder-start.exe`. PowerShell sets `$LASTEXITCODE` after curl.exe runs. Zero means the download succeeded. The block then checks the published SHA-256 before moving the file into place. [Signed release launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe)

```powershell
$launcher = Join-Path $workDir 'incfinder-start.exe'
$download = Join-Path $workDir 'incfinder-start.download'
curl.exe --fail --location --silent --show-error --retry 3 `
  --output $download `
  'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe'
if ($LASTEXITCODE -ne 0) { throw 'Launcher download failed.' }
if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne '85fe0390323da3d9b5c685d1205cca48d2401b5e8814b30fcd5f67acbc98eb54') {
  throw 'Launcher SHA-256 mismatch.'
}
Move-Item -LiteralPath $download -Destination $launcher -Force
'Launcher SHA-256: OK'
```

```text
PS> if ((Get-FileHash -LiteralPath $download -Algorithm SHA256).Hash -ne '85fe0390323da3d9b5c685d1205cca48d2401b5e8814b30fcd5f67acbc98eb54') {
>> throw 'Launcher SHA-256 mismatch.'
>> }
PS> 'Launcher SHA-256: OK'
Launcher SHA-256: OK
```

The checksum confirmation means the launcher matches the signed release. Continue after this line appears.

<a id="guide-en-docker-windows-3-install-and-run-the-official-fasta"></a>

## 3. Install and run the official FASTA

PowerShell creates a fresh temporary log for the official example and stores its full path in `$demoLog`. Run this block in the same host terminal. The `--docker install` command prepares the signed portable image, checks the models and runs the official FASTA. Leave the window open until the command finishes.

```powershell
$demoLog = (New-TemporaryFile).FullName
& $launcher --docker install | Tee-Object -FilePath $demoLog
if ($LASTEXITCODE -ne 0) { throw 'Official example failed.' }
```

```text
PS> & $launcher --docker install | Tee-Object -FilePath $demoLog
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · docker · CPU · ct
```

Look for `Official example verified: 2/2`. The launcher also prints a full CSV path and a full Excel path for this run.

<a id="guide-en-docker-windows-4-view-this-runs-csv-and-excel"></a>

## 4. View this run’s CSV and Excel

In the same window, define a result viewer and run it on the official log. PowerShell passes the log path in `$Log` and stores its lines in `$lines`. The function reads the paths named `CSV:` and `Excel:` from the log into `$csv` and `$excel`. It prints the CSV, then uses the built-in tar.exe and XML reader to show the Header and Result cells from the workbook’s Inc_result sheet. `$book`, `$sheet`, `$table` and `$row` are filled automatically with the workbook metadata, selected sheet, cell table and current row. The launcher creates a new run directory under `$HOME\IncFinder\results\v0.5.0rc2-dist.1\docker\` each time.

```powershell
function Show-IncFinderResult([string]$Log) {
  $lines = Get-Content -LiteralPath $Log
  $csv = ($lines | Select-String '^CSV: (.+)$').Matches.Groups[1].Value
  $excel = ($lines | Select-String '^Excel: (.+)$').Matches.Groups[1].Value
  Get-Item -LiteralPath $csv,$excel -ErrorAction Stop | Out-Null
  "CSV: $csv"
  Get-Content -LiteralPath $csv -Encoding UTF8
  "Excel: $excel"
  [xml]$book = (tar.exe -xOf $excel xl/workbook.xml) -join ''
  if ($LASTEXITCODE -ne 0) { throw 'Cannot read the workbook.' }
  $sheet = $book.workbook.sheets.sheet | Where-Object { $_.name -eq 'Inc_result' }
  if (-not $sheet) { throw 'Inc_result sheet missing.' }
  [xml]$table = (tar.exe -xOf $excel "xl/worksheets/sheet$($sheet.sheetId).xml") -join ''
  if ($LASTEXITCODE -ne 0) { throw 'Cannot read Inc_result.' }
  'Excel / Inc_result'
  foreach ($row in $table.worksheet.sheetData.row) {
    "{0}  {1}" -f $row.c[1].'is'.t, $row.c[2].'is'.t
  }
}
Show-IncFinderResult $demoLog
```

```text
PS> Show-IncFinderResult $demoLog
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
test_frag_000000001  IncFIA;IncFIB;IncFII
test_frag_000000002  Inc Unclassified
```

Find both official records in the CSV, then again below `Excel / Inc_result`. The first is `test_frag_000000001` and the second is `test_frag_000000002`. The two paths printed above the data identify the files you just generated.

<a id="guide-en-docker-windows-5-download-and-verify-the-practice-fastq"></a>

## 5. Download and verify the practice FASTQ

In the same PowerShell window, the command sets `$practiceFile` to `own-reads.fastq` inside your download directory, downloads the two-record file there and checks its SHA-256. [Practice FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

```powershell
$practiceFile = Join-Path $workDir 'own-reads.fastq'
curl.exe --fail --location --silent --show-error --retry 3 `
  --output $practiceFile `
  'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
if ($LASTEXITCODE -ne 0) { throw 'FASTQ download failed.' }
if ((Get-FileHash -LiteralPath $practiceFile -Algorithm SHA256).Hash -ne 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41') {
  throw 'FASTQ SHA-256 mismatch.'
}
'own-reads.fastq SHA-256: OK'
```

```text
PS> if ((Get-FileHash -LiteralPath $practiceFile -Algorithm SHA256).Hash -ne 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41') {
>> throw 'FASTQ SHA-256 mismatch.'
>> }
PS> 'own-reads.fastq SHA-256: OK'
own-reads.fastq SHA-256: OK
```

The checksum confirmation identifies the exact practice FASTQ used below. Leave it in the download directory.

<a id="guide-en-docker-windows-6-analyze-the-practice-file-and-view-its-results"></a>

## 6. Analyze the practice file and view its results

PowerShell sets `$practiceLog` to a new temporary log for this run. Run the block in the same host terminal. It analyzes the file from step 5 and passes this second log to the same viewer.

```powershell
$practiceLog = (New-TemporaryFile).FullName
& $launcher --docker run $practiceFile | Tee-Object -FilePath $practiceLog
if ($LASTEXITCODE -ne 0) { throw 'Practice run failed.' }
Show-IncFinderResult $practiceLog
```

```text
PS> Show-IncFinderResult $practiceLog
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
read-z  Inc Unclassified
read-a  IncFIA;IncFIB;IncFII
```

Both views should show `read-z` first and `read-a` second, matching the FASTQ. The displayed paths now point to the practice run. The CSV’s `Scientific_status` field reads `RESEARCH_PREVIEW`.

<a id="guide-en-docker-windows-reopen-a-workbook-or-change-settings"></a>

## Reopen a workbook or change settings

To open the full workbook in your associated desktop application, use `Invoke-Item -LiteralPath ((Get-Content -LiteralPath $practiceLog | Select-String '^Excel: (.+)$').Matches.Groups[1].Value)`. Use `$demoLog` in the same command for the official workbook. The terminal viewer in step 4 also works without a desktop application.

For a later run, start `& $launcher --docker` in the same window. Menu 3 accepts your own FASTA, FASTQ or gzip file. Menu 4 changes settings such as the results directory or the default `ct` thresholds.

If a checksum fails, repeat that download. For HTTP 401 or 403 during model setup, check access to both repositories and the read permission on your token, then repeat step 3. If Docker is unavailable, start the local Linux container engine and repeat step 1. If a result path is missing, read the error from the preceding run. Repeat the failed block before opening its outputs. [Result fields](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#sample-results)

</details>

<details>
<summary>Docker on a Linux host</summary>

<a id="route-en-docker-linux"></a>

<a id="guide-en-docker-linux-first-run-with-docker-on-a-linux-host"></a>

# First run with Docker on a Linux host

[Choose another platform](README.md#user-content-platform-guides) · [简体中文](README.zh-CN.md#user-content-route-zh-cn-docker-linux)

Install **v0.5.0rc2-dist.1**, which includes engine **0.5.0rc2** and runs on CPU. You will run the two official FASTA records, analyze two practice FASTQ reads, and see the CSV and the Excel worksheet from each run in your terminal.

**Before the first model download**, sign in to Hugging Face, request access to both model repositories and wait for both approvals. Create a personal token with read access to the repositories. If the launcher asks you to sign in, enter the token at its official prompt in the same terminal. A complete, verified model cache can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Model implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Access tokens](https://huggingface.co/docs/hub/security-tokens)

**Disk and network.** The models occupy about 27.36 GB. Allow at least 60 GB free on the model disk, plus space for the software and runtime. Check any personal storage quota. The first installation needs network access to GitHub release assets and Hugging Face. Also check the disk and storage limit used by your Docker engine.

Use Bash on a Linux x86-64 host with permission to run Linux/amd64 containers on its local Docker Engine. Start the engine before step 1. The host needs curl, GNU coreutils, sed, tar and an OpenSSH client with signature verification. [Install Docker Engine](https://docs.docker.com/engine/install/)

Your **home directory** belongs to your login account. Bash expands the system-set variable `$HOME` to that directory. Keep its default value. For example, user `lin` usually has `/home/lin`, so `"$HOME/IncFinder"` expands to `/home/lin/IncFinder`. Open Bash **in any directory on the host**. Paste the six Bash blocks in order in the same window. Continue after each success. The terminal excerpts show repeatable lines. Your account and run directories appear in the full output.

<a id="guide-en-docker-linux-1-check-the-host"></a>

## 1. Check the host

In the host Bash window, check the architecture, required tools, Docker connection and available space. The loop sets `tool` to each tool name, such as `curl`. The command sets `engine` from the Docker server response and checks for `linux/amd64`.

```bash
(
  set -e
  uname -sm
  test "$(uname -sm)" = 'Linux x86_64'
  for tool in curl sha256sum ssh-keygen tar sed tee mktemp docker; do
    command -v "$tool" >/dev/null || { printf 'Missing tool: %s\n' "$tool"; exit 1; }
  done
  mkdir -p "$HOME/IncFinder"
  df -h "$HOME/IncFinder"
  engine=$(docker version --format '{{.Server.Os}}/{{.Server.Arch}}')
  test "$engine" = 'linux/amd64'
  printf 'Engine: %s\n' "$engine"
  printf 'Linux x86-64: OK\n'
)
```

```text
$ uname -sm
Linux x86_64
$ printf 'Engine: %s\n' "$engine"
Engine: linux/amd64
$ printf 'Linux x86-64: OK\n'
Linux x86-64: OK
```

Look for `Linux x86-64: OK` and `Engine: linux/amd64`. Check the Available column in the disk report.

<a id="guide-en-docker-linux-2-download-and-verify-the-launcher"></a>

## 2. Download and verify the launcher

In the same Bash window, download the Linux launcher to a temporary filename under your download directory. The command checks its published SHA-256 before making it executable and naming it `incfinder-start`. [Signed release launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64)

```bash
(
  set -e
  cd "$HOME/IncFinder"
  curl --fail --location --silent --show-error --retry 3 \
    --output incfinder-start.download \
    'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64'
  printf '%s  %s\n' \
    '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8' \
    'incfinder-start.download' | LC_ALL=C sha256sum --check -
  chmod u+x incfinder-start.download
  mv -- incfinder-start.download incfinder-start
)
```

```text
$ cd "$HOME/IncFinder"
$ printf '%s  %s\n' \
    '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8' \
    'incfinder-start.download' | LC_ALL=C sha256sum --check -
incfinder-start.download: OK
```

The checksum confirmation means the launcher matches the signed release. Continue after this line appears.

<a id="guide-en-docker-linux-3-install-and-run-the-official-fasta"></a>

## 3. Install and run the official FASTA

Bash creates a fresh log, for example `official.Xy72kL`, under the download directory and saves its path in `demo_log`. Run this block in the same host terminal. The `--docker install` command prepares the signed portable image, checks the models and runs the official FASTA. Leave the window open until the command finishes.

```bash
demo_log=$(mktemp "$HOME/IncFinder/official.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" --docker install | tee "$demo_log"
)
```

```text
$ "$HOME/IncFinder/incfinder-start" --docker install | tee "$demo_log"
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · docker · CPU · ct
```

Look for `Official example verified: 2/2`. The launcher also prints a full CSV path and a full Excel path for this run.

<a id="guide-en-docker-linux-4-view-this-runs-csv-and-excel"></a>

## 4. View this run’s CSV and Excel

In the same window, define a result viewer and run it on the official log. Bash supplies the log as `$1`, for example the value of `demo_log`. The function sets its local `csv` and `excel` variables from the paths the launcher printed. It reads the CSV on the host, then passes the workbook to the Python reader in the installed portable image. The image tag `incfinder-portable:0.5.0rc2-p1` identifies the image included in this signed distribution. The launcher creates a new run directory under `$HOME/IncFinder/results/v0.5.0rc2-dist.1/docker/` each time.

```bash
show_results() {
  local csv excel
  csv=$(sed -n 's/^CSV: //p' "$1")
  excel=$(sed -n 's/^Excel: //p' "$1")
  if [[ ! -s "$csv" || ! -s "$excel" ]]; then
    printf 'Missing CSV or Excel for this run.\n' >&2
    return 1
  fi
  printf 'CSV: %s\nExcel: %s\n' "$csv" "$excel"
  cat -- "$csv"
  docker run --rm -i --network none \
    --entrypoint /opt/conda/envs/IncFinder_Test1/bin/python \
    incfinder-portable:0.5.0rc2-p1 -c '
import io, sys
from openpyxl import load_workbook
book = load_workbook(io.BytesIO(sys.stdin.buffer.read()), read_only=True)
print("Excel / Inc_result")
for row in book["Inc_result"].iter_rows(min_col=2, max_col=3, values_only=True):
    print(*row, sep="  ")
book.close()
' < "$excel"
}
show_results "$demo_log"
```

```text
$ show_results "$demo_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
test_frag_000000001  IncFIA;IncFIB;IncFII
test_frag_000000002  Inc Unclassified
```

Find both official records in the CSV, then again below `Excel / Inc_result`. The first is `test_frag_000000001` and the second is `test_frag_000000002`. The two paths printed above the data identify the files you just generated.

<a id="guide-en-docker-linux-5-download-and-verify-the-practice-fastq"></a>

## 5. Download and verify the practice FASTQ

In the same Bash window, download the two-record practice file to `"$HOME/IncFinder/own-reads.fastq"` and check its SHA-256. [Practice FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

```bash
(
  set -e
  curl --fail --location --silent --show-error --retry 3 \
    --output "$HOME/IncFinder/own-reads.fastq" \
    'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
  cd "$HOME/IncFinder"
  printf '%s  %s\n' \
    'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41' \
    'own-reads.fastq' | LC_ALL=C sha256sum --check -
)
```

```text
$ cd "$HOME/IncFinder"
$ printf '%s  %s\n' \
    'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41' \
    'own-reads.fastq' | LC_ALL=C sha256sum --check -
own-reads.fastq: OK
```

The checksum confirmation identifies the exact practice FASTQ used below. Leave it in the download directory.

<a id="guide-en-docker-linux-6-analyze-the-practice-file-and-view-its-results"></a>

## 6. Analyze the practice file and view its results

Bash sets `practice_log` to a new log in your download directory. Run the block in the same host terminal. It analyzes the file from step 5 and passes this second log to the same viewer.

```bash
practice_log=$(mktemp "$HOME/IncFinder/practice.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" --docker run \
    "$HOME/IncFinder/own-reads.fastq" | tee "$practice_log"
) && show_results "$practice_log"
```

```text
$ show_results "$practice_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
Excel / Inc_result
Header  Result
read-z  Inc Unclassified
read-a  IncFIA;IncFIB;IncFII
```

Both views should show `read-z` first and `read-a` second, matching the FASTQ. The displayed paths now point to the practice run. The CSV’s `Scientific_status` field reads `RESEARCH_PREVIEW`.

<a id="guide-en-docker-linux-reopen-a-workbook-or-change-settings"></a>

## Reopen a workbook or change settings

On a Linux desktop with a spreadsheet application, open the practice workbook with `xdg-open "$(sed -n 's/^Excel: //p' "$practice_log")"`. Use `"$demo_log"` in the same command for the official workbook. The terminal viewer in step 4 also works without a desktop application.

For a later run, start `"$HOME/IncFinder/incfinder-start" --docker` in the same window. Menu 3 accepts your own FASTA, FASTQ or gzip file. Menu 4 changes settings such as the results directory or the default `ct` thresholds.

If a checksum fails, repeat that download. For HTTP 401 or 403 during model setup, check access to both repositories and the read permission on your token, then repeat step 3. If Docker is unavailable, start the local Linux container engine and repeat step 1. If a result path is missing, read the error from the preceding run. Repeat the failed block before opening its outputs. [Result fields](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#sample-results)

</details>

<!-- /platform-guides -->

The example runs on **CPU**. Official model files total **27.36 GB**. Allow **60 GB** of free space on the model drive for initial setup. Your Hugging Face account needs access to both the NTv3 weights and the base implementation for the first download. If you already have verified weights, choose **4 · Config → models** and select that directory. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model)

<!-- dist-table-en -->
| Platform (x86-64) | Download the launcher | Open the menu |
| --- | --- | --- |
| Windows | [incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) | Double-click the downloaded program. Press Enter for native. |
| Native Linux | [incfinder-start-0.5.0rc2-dist.1-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | Run `chmod +x incfinder-start-0.5.0rc2-dist.1-linux-amd64`, then `./incfinder-start-0.5.0rc2-dist.1-linux-amd64`. |
| Docker | [Windows host](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) · [Linux host](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | Start the Linux container engine. Run the host launcher and choose runtime 2. |
<!-- /dist-table-en -->

**Offline use.** After setup, inference and threshold review work offline. Enter your access token only at the official login prompt.

**Thresholds and reports.** Menu 4 saves settings for this release and platform or applies them to the next run only. `ct` uses the 21 official class thresholds. `0.5` is the official `u05` mode. To use custom thresholds, enter a number in [0, 1], edit a named class, or export and re-import the 21-row UTF-8 TSV. Choose **Review** and give it a completed rc2 results directory to reapply thresholds without rerunning the models. A new `review-…` directory holds the summary CSV, 21-class decisions CSV, actual thresholds, a three-sheet Excel workbook and `review.json` with the source run ID and hashes. Stage 1 still requires a probability of at least 0.5. [Official threshold table](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/thresholds.tsv)

For offline use, set `INCFINDER_START_ASSETS` to the directory containing the downloaded runtime archive. The launcher verifies the runtime, RF index and example reference. [Release checksums](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS) · [Signature](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS.sig) · [Evidence index](docs/distribution-evidence.md)

Release signing key fingerprint `SHA256:MoIhr1BXeQBxbBFtycnWNica1CWnm/uguMkVGUnJGXY`. [OpenSSH allowed signers](https://github.com/chrisjack007/IncFinder_showcase/blob/2c459af6795eac200a4ccbf45b9537bd2ff792bd/launcher/trust/allowed_signers)

<details>
<summary>Short configuration commands and offline preparation</summary>

Find the configuration or review task in the left column. Append the arguments from the same row to the launcher filename, or choose the corresponding menu item.

| Task | Arguments |
| --- | --- |
| Show current settings | `config show` |
| Use the official 0.5 mode for the next run | `config --once threshold 0.5` |
| Export or import all 21 thresholds | `config export thresholds.tsv` or `config import thresholds.tsv` |
| Restore defaults | `config reset` |
| Review existing results with current thresholds | `review "results directory"` |

By default, results go under `IncFinder/results/<release tag>/<platform>/` in your home directory. For offline extraction, point `INCFINDER_START_ASSETS` to the directory holding your downloaded release archive. Docker uses the `incfinder-rc2-model-store` model volume by default. Set `INCFINDER_START_MODEL_VOLUME` to use another volume containing `models/`.

</details>

**Where the 21 Inc labels come from**

The study used skani to dereplicate complete plasmids and MOB-suite to type their representatives. It grouped 39 original subtypes into 21 positive labels. After splitting the parents by date, it sampled fragments with MetaSim. Every training or holdout record inherits its parent’s reference labels. Look up a fragment ID to find its versioned GenBank record, or a label to see its members, rationale and counts. [Provenance guide](provenance/README.md) · [39 subtype decisions](provenance/subtype-policy.tsv) · [How to read the eight mapping fields](provenance/FIELDS.md#subtype-policy) · [Row-level data and replay results](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)

<details>
<summary>Show the four stages and counts from GenBank to model records</summary>

Read down the rows in execution order. The first column names the stage and the second gives its inputs, selection rules and outputs. ANI is average nucleotide identity over aligned regions. Each AF is the fraction of one sequence covered by the alignment. Counts change from plasmids to clusters to model records, so adding stages would count the same material more than once.

| Stage | Data and decisions |
|---|---|
| Source records and dereplication | GenBank yielded 97,904 plasmid records. Six belonged to assemblies absent from the date catalog. All 97,898 dated records became graph nodes, of which 97,750 met the 500 bp search cutoff. ANI ≥80% with both alignment fractions ≥90% yielded 45,911 clusters. Representatives were chosen by earliest assembly release date, then greatest length, then historical path in lexical order. |
| Typing complete plasmids | MOB-suite typed all 45,911 representatives. Each distinct Inc subtype was counted once per parent. Of 10,664 Inc-positive parents, 5,046 retained multiple final labels. The other 35,247 parents supply the stage-one No_Inc class. |
| Grouping subtypes | Counts of distinct parents, a threshold of 100 and the branch decisions of 7 May 2026 determined the classes. IncHI1A and IncHI1B together covered 715 distinct IncHI1 parents. Seven low-count IncX subtypes together covered 116 IncX_other parents. |
| Splitting and sampling | By assembly release date, 36,527 parents through 2024 entered training and the later 9,384 entered the holdout. MetaSim supplied 800,000 and 200,000 fragments respectively. Adding 265 and 95 complete plasmids shorter than 1,000 bp brought the total to 1,000,360 model records. |

</details>

<a id="release-history"></a>
<a id="rc2-workflow"></a>
<a id="manual-installation-and-use"></a>
<a id="windows"></a>
<a id="linux"></a>
<a id="docker"></a>
<a id="before-installing"></a>
<a id="from-download-to-results"></a>

## [Historical releases and reproduction](docs/history/README.md)

<a id="sample-results"></a>

## What goes in and what comes out

The two linked files contain the same two records, **889 bp** and **901 bp** long. One row compares the first 20 bases of the first record across formats. In FASTA (left), `>` introduces the header. In FASTQ (right), `@` introduces the header and `+` precedes the per-base quality characters. Download the complete files from the column headings. The CLI also accepts gzipped files.

| [sample.fasta](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/sample.fasta) | [sample.fastq](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/sample.fastq) |
| --- | --- |
| `>test_frag_000000001`<br>`TGCTTCTTCATTACGCCGGT…` | `@test_frag_000000001`<br>`TGCTTCTTCATTACGCCGGT…`<br>`+`<br>`IIIIIIIIIIIIIIIIIIII…` |

**Selected columns of `inc_results.csv` for `sample.fasta`, default `ct`**

Each row is one input. `row_index` gives its zero-based input position and `Header` its sequence header. `Result` lists the labels that meet their thresholds or reads `Inc Unclassified`. `final_status` indicates whether any label was called, and `predicted_label_count` counts the calls in that row. `gate_pass` is 1 when the stage-one probability is ≥ 0.5 and 0 otherwise. `internal_status` distinguishes rejection (`Unclassified`), passing the gate with no call (`Inc_no_call`) and at least one call (`Inc_called`).

| row_index | Header | Result | final_status | predicted_label_count | gate_pass | internal_status |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | test_frag_000000001 | `IncFIA;IncFIB;IncFII` | Inc_classified | 3 | 1 | Inc_called |
| 1 | test_frag_000000002 | Inc Unclassified | Inc_unclassified | 0 | 0 | Unclassified |

Row 0 passes stage 1. With `u05`, it still passes, but none of the 21 probabilities reaches 0.5. Its `Result` then becomes `Inc Unclassified` and its `internal_status` becomes `Inc_no_call`. Row 1 fails stage 1 in both modes. All 21 stage-2 probabilities for that row are `NA` in CSV/XLSX and `NaN` in NPZ. `row_index` starts at zero and follows input order. [Two-record CPU references by platform](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/expected_outputs/raw_cpu.json)

The `ct/` and `u05/` directories under `expected_outputs` contain a separate eleven-record frozen-feature regression. For the two raw sequence examples above, use the per-platform values in `raw_cpu.json`.

Each row names a file or a group of related files from one run and describes what to read there. CSV, Excel and NPZ can describe the same records. In the array shapes, `N` is the number of inputs and `21` is the number of stage-two labels.

| Output file | What to look for |
| --- | --- |
| `inc_results.csv` | Final labels, label count, gate and native status per input record. |
| `layer1_decisions.csv` / `layer2_probabilities.csv` | Stage-1 score and decision, and 21 stage-2 probabilities in the published label order. |
| `inc_label_predictions.csv` | One binary call per Inc label with the selected threshold mode. |
| `inc_predictions.xlsx` | Four worksheets named `Stage1`, `Stage2_probability`, `Inc_prediction`, `Inc_result`. |
| `probabilities.npz` | Array data for analysis, including stage 1 `(N,)`, stage 2 `(N,21)`, the gate and final label indicators. |
| `run_summary.json` / `prediction.json` | The run summary records the input digest, execution status and model provenance. The prediction record gives thresholds and counts. |

For your own input, change the sequence filename and select a new output directory. With Docker, mount the directory containing your input read-only at `/inputs` and pass its container path. Keep the input available at the same path when inspecting lineage.

<a id="rc2-architecture"></a>

## How rc2 assigns labels

```mermaid
flowchart TD
  A["One FASTA / FASTQ record"] --> B["NTv3 650M pools both strands"]
  B --> C["1536 float32 features"]
  C --> D{"Stage-1 RF probability ≥ 0.5?"}
  D -->|No| E["Unclassified with 21 missing probabilities"]
  D -->|Yes| F["Stage-2 RF returns 21 probabilities"]
  F --> G{"Any label reaches its ct or u05 threshold?"}
  G -->|Yes| H["One or more candidate labels"]
  G -->|No| I["Unclassified with valid probabilities"]
```

The encoder averages the last hidden state over original bases and averages the forward and reverse-complement representations. Stage 1 uses a 0.5 gate. Stage 2 is a multi-output random forest. The default `ct` uses 21 label-specific thresholds selected from out-of-fold training predictions. `u05` uses 0.5 for every label. Both comparisons include equality. [Encoding and RF contract](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/contract.json) · [Output contract](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/output_contract.json)

The training length range was **200–10,000 bp**. On 200,095 previously evaluated holdout records from 9,236 plasmid groups, micro-/macro-F1 were **0.579 / 0.445** for `ct` and **0.521 / 0.351** for `u05`. Both modes detected only **1 of 326** Inc18 reference positives. An uncalled Inc18 label cannot exclude that type. [Per-class results and model card](docs/MODEL_CARD.en.md#per-label)

## Installation and run issues

- **Model verification failed.** Check the model directory named in the message. Select a complete verified directory in menu 4 or restore the default model location and retry menu 2.
- **Official example mismatch.** Save the printed results directory and first differing field. Check the platform, software version and signed reference, then rerun menu 2 from the verified package. Keep the two run IDs if the difference recurs.

- **Model access.** A Hugging Face 401/403 requires access to the official checkpoint and login with the same approved account. The Docker model-install container uses the network. The prediction containers run offline. [Official access page](https://huggingface.co/InstaDeepAI/NTv3_650M_pre)
- **Conda CLI model download or rate limit.** If the public RF download is interrupted, rerun the model installer. If the anonymous API quota is exhausted, download `stage1.joblib` and `stage2.joblib.part-001` through `part-022` from the same signed release into `rf-parts`. From the extracted directory, use `incfinder models install --model-dir ./models --parts-dir ./rf-parts --download-ntv3`. The installer verifies the volumes and both reconstructed RFs. [0.5.0rc2 model parts](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)
- **Paths.** `predict` needs a new output directory for every run. Use a short writable path on Windows. On Docker Desktop, write to a Linux volume and use `docker cp` to retrieve results.

[Research licence](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/LICENSE) · [Third-party notices](https://chrisjack007.github.io/IncFinder_showcase/notices.html)
