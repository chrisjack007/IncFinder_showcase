<a id="dockerwindows-宿主首次使用-incfinder"></a>
<a id="bookmark-e87877281bc60233"></a>

# Docker（Windows 宿主）首次使用 IncFinder

[选择其他平台](README.zh-CN.md) · [English](docker-windows.en.md)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。你会先运行两条官方 FASTA 记录，再分析两条练习 FASTQ 记录，两次都能直接在终端看到各自的 CSV 和 Excel 工作表。

**首次下载模型需要本人授权。** 先登录 Hugging Face，用同一账号在两个模型仓库申请访问。确认两处都获准后，准备有读取权限的个人令牌。安装时若出现官方登录提示，在当前终端输入令牌。已有完整模型缓存时，启动器会校验并复用。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**磁盘与网络。** 模型约 27.36 GB，模型所在磁盘建议至少留出 60 GB，另给软件和运行环境留出空间。共享主机还需检查个人配额。首次安装需要访问 GitHub 发行附件和 Hugging Face。还要检查 Docker 引擎的数据盘和存储配额。

使用 Windows 10/11 x86-64 和 64 位 Windows PowerShell 5.1 或 PowerShell 7。系统需提供 curl.exe、tar.exe、certutil.exe 和支持签名验证的 OpenSSH 客户端。先启动 Docker Desktop，切换到 Linux 容器，等引擎就绪。下文命令都在 Windows 宿主的 PowerShell 中执行。 [安装 Windows 版 Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)

**家目录**是 Windows 为当前账号分配的个人目录。PowerShell 会把 `$HOME` 设为这个目录，建议沿用原值。例如账号 `Lin` 的家目录可能是 `C:\Users\Lin`，下载目录就是 `C:\Users\Lin\IncFinder`。从**任意目录**打开 PowerShell，在同一窗口按顺序复制六个 PowerShell 代码块。每步成功后再继续。终端实录摘出便于核对的行，完整路径会随账号和每次运行而变。

<a id="1-首次准备"></a>
<a id="bookmark-f8c5f10a155fb2db"></a>

## 1. 首次准备

在刚打开的 PowerShell 中核对系统、工具和可用空间，并启用 UTF-8 以正确读取含中文的结果路径。命令会把 `$workDir` 设为家目录下的 IncFinder 下载目录，例如 `C:\Users\Lin\IncFinder`，并在需要时创建目录。命令还会用 `$engine` 保存 Docker 服务端返回的平台，预期为 `linux/amd64`。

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

看到 `Windows x86-64: OK` 和 `Engine: linux/amd64` 即表示检查成功。`Free` 列以字节为单位显示下载盘的可用空间。

<a id="2-下载并校验启动器"></a>
<a id="bookmark-8740e2a3f149f29d"></a>

## 2. 下载并校验启动器

在同一 PowerShell 中下载 Windows 启动器。命令把临时下载路径保存在 `$download`，把最终的程序路径保存在 `$launcher`，例如 `C:\Users\Lin\IncFinder\incfinder-start.exe`。PowerShell 用 `$LASTEXITCODE` 保存 curl.exe 的退出码，`0` 表示下载成功。文件通过发布清单的 SHA-256 校验后才会移到最终位置。 [签发版启动器](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe)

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

出现校验成功的回显，说明下载的启动器与签发版摘要一致，可以继续安装。

<a id="3-安装并运行官方-fasta-示例"></a>
<a id="bookmark-211c2002ffb54293"></a>

## 3. 安装并运行官方 FASTA 示例

PowerShell 会新建一个专用于官方示例的临时日志文件，把它的完整路径保存在 `$demoLog`。在同一宿主终端执行本步。`--docker install` 会准备签发的便携镜像、校验模型并运行官方 FASTA。请保持窗口打开，等待命令完成。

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

看到 `Official example verified: 2/2` 表示两条官方记录均通过校验。启动器也会打印本次 CSV 和 Excel 的完整路径。

<a id="4-查看本次-csv-和-excel"></a>
<a id="bookmark-89e881f2779b1f79"></a>

## 4. 查看本次 CSV 和 Excel

在当前窗口定义查看结果的函数，并把官方示例的日志交给它。PowerShell 把日志路径传给 `$Log`，把日志各行存入 `$lines`。函数从日志里读取 `CSV:` 和 `Excel:` 后的完整路径，分别存入 `$csv`、`$excel`。它打印 CSV，再用 Windows 自带的 tar.exe 和 XML 读取器读取工作簿的 Inc_result 表，显示 Header、Result 两列。`$book`、`$sheet`、`$table`、`$row` 由函数依次填入工作簿信息、所选表、单元格和当前行。启动器每次都会在默认结果根目录 `$HOME\IncFinder\results\v0.5.0rc2-dist.1\docker\` 下新建子目录。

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

在 CSV 和 `Excel / Inc_result` 下都应先看到 `test_frag_000000001`，再看到 `test_frag_000000002`。屏幕上打印的两个路径直接指向这次生成的文件。

<a id="5-下载并校验练习-fastq"></a>
<a id="bookmark-35c2accaadcb354c"></a>

## 5. 下载并校验练习 FASTQ

在同一 PowerShell 中执行本步。命令将下载目录中 `own-reads.fastq` 的完整路径保存在 `$practiceFile`，下载含两条记录的练习文件并核对 SHA-256。 [练习 FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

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

出现校验成功的回显，说明文件与教程配套的练习 FASTQ 一致。保持文件在下载目录中，下一步会自动使用。

<a id="6-分析练习文件并查看新结果"></a>
<a id="bookmark-43aeafdd02f05d5f"></a>

## 6. 分析练习文件并查看新结果

PowerShell 会新建一个练习专用的临时日志，用 `$practiceLog` 保存路径。在同一宿主终端执行本步。命令直接分析第 5 步下载的文件，并用这个新日志显示练习结果。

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

CSV 和工作表都应先显示 `read-z`，再显示 `read-a`，与练习文件顺序一致。本步打印的是练习这次的两个新路径。CSV 的 `Scientific_status` 列为 `RESEARCH_PREVIEW`。

<a id="重新打开工作簿设置与排错"></a>
<a id="bookmark-7dd85cedf3d137b9"></a>

## 重新打开工作簿、设置与排错

如已安装关联的表格软件，可用 `Invoke-Item -LiteralPath ((Get-Content -LiteralPath $practiceLog | Select-String '^Excel: (.+)$').Matches.Groups[1].Value)` 打开本次练习的完整工作簿。同一条命令中改用 `$demoLog` 即可打开官方示例的工作簿。没有桌面表格软件时，第 4 步也能直接读取实际单元格。

以后如要分析自己的 FASTA、FASTQ 或 gzip 压缩文件，可在同一窗口运行 `& $launcher --docker`，选择菜单 3。菜单 4 可更改结果目录或默认的 `ct` 阈值等设置。

文件摘要不符时重新执行对应下载步骤。模型下载出现 HTTP 401 或 403 时，核对两个仓库的访问许可和令牌读取权限，再执行第 3 步。无法连接 Docker 时，先启动本机 Linux 容器引擎，再执行第 1 步。找不到本次结果路径时，先查看上一条运行命令的错误，修复后重跑该步。 [结果字段说明](../../../README.zh-CN.md#sample-results)
