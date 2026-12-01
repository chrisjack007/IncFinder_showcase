<a id="first-run-with-docker-on-a-windows-host"></a>

# First run with Docker on a Windows host

[Choose another platform](README.md) · [简体中文](docker-windows.zh-CN.md)

Install **v0.5.0rc2-dist.1**, which includes engine **0.5.0rc2** and runs on CPU. You will run the two official FASTA records, analyze two practice FASTQ reads, and see the CSV and the Excel worksheet from each run in your terminal.

**Before the first model download**, sign in to Hugging Face, request access to both model repositories and wait for both approvals. Create a personal token with read access to the repositories. If the launcher asks you to sign in, enter the token at its official prompt in the same terminal. A complete, verified model cache can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Model implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Access tokens](https://huggingface.co/docs/hub/security-tokens)

**Disk and network.** The models occupy about 27.36 GB. Allow at least 60 GB free on the model disk, plus space for the software and runtime. Check any personal storage quota. The first installation needs network access to GitHub release assets and Hugging Face. Also check the disk and storage limit used by your Docker engine.

Use 64-bit Windows 10/11 on x86-64, with 64-bit Windows PowerShell 5.1 or PowerShell 7, curl.exe, tar.exe, certutil.exe and an OpenSSH client with signature verification. Start Docker Desktop, switch to Linux containers and wait for the engine to report ready. Run these commands in Windows PowerShell on the host. [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/)

Your **home directory** belongs to your Windows account. PowerShell sets `$HOME` to that directory. Keep its default value. For example, account `Lin` might have `C:\Users\Lin`. The download directory in that case is `C:\Users\Lin\IncFinder`. Open PowerShell **in any directory**, and paste the six PowerShell blocks in order in the same window. Continue after each success. The terminal excerpts show repeatable lines. Your account and run directories appear in the full output.

<a id="1-check-the-host"></a>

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

<a id="2-download-and-verify-the-launcher"></a>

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

<a id="3-install-and-run-the-official-fasta"></a>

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

<a id="4-view-this-runs-csv-and-excel"></a>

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

<a id="5-download-and-verify-the-practice-fastq"></a>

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

<a id="6-analyze-the-practice-file-and-view-its-results"></a>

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

<a id="reopen-a-workbook-or-change-settings"></a>

## Reopen a workbook or change settings

To open the full workbook in your associated desktop application, use `Invoke-Item -LiteralPath ((Get-Content -LiteralPath $practiceLog | Select-String '^Excel: (.+)$').Matches.Groups[1].Value)`. Use `$demoLog` in the same command for the official workbook. The terminal viewer in step 4 also works without a desktop application.

For a later run, start `& $launcher --docker` in the same window. Menu 3 accepts your own FASTA, FASTQ or gzip file. Menu 4 changes settings such as the results directory or the default `ct` thresholds.

If a checksum fails, repeat that download. For HTTP 401 or 403 during model setup, check access to both repositories and the read permission on your token, then repeat step 3. If Docker is unavailable, start the local Linux container engine and repeat step 1. If a result path is missing, read the error from the preceding run. Repeat the failed block before opening its outputs. [Result fields](../../../README.md#sample-results)
