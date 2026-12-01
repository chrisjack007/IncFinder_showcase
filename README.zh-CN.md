# IncFinder

[English](README.md) · **简体中文**

**推荐安装版 `v0.5.0rc2-dist.1`，内置引擎 `0.5.0rc2`。**

IncFinder 对 FASTA 或 FASTQ 中的每条序列给出候选质粒不相容群（Inc）标签。运行后打开 **inc_results.csv** 即可逐条查看分型，也可以继续查看概率和结果来源。

**科研预览版** · [首次运行](#快速开始) · [模型卡](docs/MODEL_CARD.zh-CN.md) · [软件包表格读法](docs/PACKAGE-TABLES.zh-CN.md) · [输入输出示例](#sample-results) · [软件架构](#rc2-architecture)

<a id="快速开始"></a>

## 首次运行

<!-- platform-guides -->

<a id="platform-guides"></a>

<details>
<summary>Windows</summary>

<a id="route-zh-CN-windows"></a>

<a id="guide-zh-CN-windows-windows-本机首次使用-incfinder"></a>
<a id="guide-zh-CN-windows-bookmark-1b405757e0f878c0"></a>

# Windows 本机首次使用 IncFinder

[选择其他平台](README.zh-CN.md#user-content-platform-guides) · [English](README.md#user-content-route-en-windows)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。你会先运行两条官方 FASTA 记录，再分析两条练习 FASTQ 记录，两次都能直接在终端看到各自的 CSV 和 Excel 工作表。

**首次下载模型需要本人授权。** 先登录 Hugging Face，用同一账号在两个模型仓库申请访问。确认两处都获准后，准备有读取权限的个人令牌。安装时若出现官方登录提示，在当前终端输入令牌。已有完整模型缓存时，启动器会校验并复用。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**磁盘与网络。** 模型约 27.36 GB，模型所在磁盘建议至少留出 60 GB，另给软件和运行环境留出空间。共享主机还需检查个人配额。首次安装需要访问 GitHub 发行附件和 Hugging Face。

使用 Windows 10/11 x86-64 和 64 位 Windows PowerShell 5.1 或 PowerShell 7。系统需提供 curl.exe、tar.exe、certutil.exe 和支持签名验证的 OpenSSH 客户端。启动器会准备预测所用的 Python 环境。

**家目录**是 Windows 为当前账号分配的个人目录。PowerShell 会把 `$HOME` 设为这个目录，建议沿用原值。例如账号 `Lin` 的家目录可能是 `C:\Users\Lin`，下载目录就是 `C:\Users\Lin\IncFinder`。从**任意目录**打开 PowerShell，在同一窗口按顺序复制六个 PowerShell 代码块。每步成功后再继续。终端实录摘出便于核对的行，完整路径会随账号和每次运行而变。

<a id="guide-zh-CN-windows-1-首次准备"></a>
<a id="guide-zh-CN-windows-bookmark-f8c5f10a155fb2db"></a>

## 1. 首次准备

在刚打开的 PowerShell 中核对系统、工具和可用空间，并启用 UTF-8 以正确读取含中文的结果路径。命令会把 `$workDir` 设为家目录下的 IncFinder 下载目录，例如 `C:\Users\Lin\IncFinder`，并在需要时创建目录。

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

看到 `Windows x86-64: OK` 即表示检查成功。`Free` 列以字节为单位显示下载盘的可用空间。

<a id="guide-zh-CN-windows-2-下载并校验启动器"></a>
<a id="guide-zh-CN-windows-bookmark-8740e2a3f149f29d"></a>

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

<a id="guide-zh-CN-windows-3-安装并运行官方-fasta-示例"></a>
<a id="guide-zh-CN-windows-bookmark-211c2002ffb54293"></a>

## 3. 安装并运行官方 FASTA 示例

PowerShell 会新建一个专用于官方示例的临时日志文件，把它的完整路径保存在 `$demoLog`。在同一宿主终端执行本步。`install` 会准备软件、校验模型并运行官方 FASTA。请保持窗口打开，等待命令完成。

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

看到 `Official example verified: 2/2` 表示两条官方记录均通过校验。启动器也会打印本次 CSV 和 Excel 的完整路径。

<a id="guide-zh-CN-windows-4-查看本次-csv-和-excel"></a>
<a id="guide-zh-CN-windows-bookmark-89e881f2779b1f79"></a>

## 4. 查看本次 CSV 和 Excel

在当前窗口定义查看结果的函数，并把官方示例的日志交给它。PowerShell 把日志路径传给 `$Log`，把日志各行存入 `$lines`。函数从日志里读取 `CSV:` 和 `Excel:` 后的完整路径，分别存入 `$csv`、`$excel`。它打印 CSV，再用 Windows 自带的 tar.exe 和 XML 读取器读取工作簿的 Inc_result 表，显示 Header、Result 两列。`$book`、`$sheet`、`$table`、`$row` 由函数依次填入工作簿信息、所选表、单元格和当前行。启动器每次都会在默认结果根目录 `$HOME\IncFinder\results\v0.5.0rc2-dist.1\windows\` 下新建子目录。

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

<a id="guide-zh-CN-windows-5-下载并校验练习-fastq"></a>
<a id="guide-zh-CN-windows-bookmark-35c2accaadcb354c"></a>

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

<a id="guide-zh-CN-windows-6-分析练习文件并查看新结果"></a>
<a id="guide-zh-CN-windows-bookmark-43aeafdd02f05d5f"></a>

## 6. 分析练习文件并查看新结果

PowerShell 会新建一个练习专用的临时日志，用 `$practiceLog` 保存路径。在同一宿主终端执行本步。命令直接分析第 5 步下载的文件，并用这个新日志显示练习结果。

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

CSV 和工作表都应先显示 `read-z`，再显示 `read-a`，与练习文件顺序一致。本步打印的是练习这次的两个新路径。CSV 的 `Scientific_status` 列为 `RESEARCH_PREVIEW`。

<a id="guide-zh-CN-windows-重新打开工作簿设置与排错"></a>
<a id="guide-zh-CN-windows-bookmark-7dd85cedf3d137b9"></a>

## 重新打开工作簿、设置与排错

如已安装关联的表格软件，可用 `Invoke-Item -LiteralPath ((Get-Content -LiteralPath $practiceLog | Select-String '^Excel: (.+)$').Matches.Groups[1].Value)` 打开本次练习的完整工作簿。同一条命令中改用 `$demoLog` 即可打开官方示例的工作簿。没有桌面表格软件时，第 4 步也能直接读取实际单元格。

以后如要分析自己的 FASTA、FASTQ 或 gzip 压缩文件，可在同一窗口运行 `& $launcher`，在运行方式提示中选择本机，再选择菜单 3。菜单 4 可更改结果目录或默认的 `ct` 阈值等设置。

文件摘要不符时重新执行对应下载步骤。模型下载出现 HTTP 401 或 403 时，核对两个仓库的访问许可和令牌读取权限，再执行第 3 步。找不到本次结果路径时，先查看上一条运行命令的错误，修复后重跑该步。 [结果字段说明](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.zh-CN.md#sample-results)

</details>

<details>
<summary>原生 Linux · 使用官方启动器</summary>

<a id="route-zh-CN-linux-launcher"></a>

<a id="guide-zh-CN-linux-原生-linux-首次使用-incfinder"></a>
<a id="guide-zh-CN-linux-bookmark-4ad40329668c4b11"></a>

# 原生 Linux 首次使用 IncFinder

[首次使用官方启动器](#user-content-guide-zh-cn-linux-first-install) · [在已激活的 Conda 环境中安装 CLI](#user-content-guide-zh-cn-linux-conda-install) · [已安装启动器，分析自己的文件](#user-content-guide-zh-cn-linux-single-file) · [已安装 Conda CLI，分析自己的文件](#user-content-guide-zh-cn-linux-cli-single-file) · [用启动器批量分析](#user-content-guide-zh-cn-linux-batch-files) · [其他平台](README.zh-CN.md#user-content-platform-guides) · [English](README.md#user-content-route-en-linux-launcher)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。每章都可以从任意目录新开 Bash。按顺序复制本章的 Bash 代码块，每步成功后再继续。`text` 框是终端实录节选，其中的 `…` 省去了因账号和运行而变化的路径，实际终端会打印完整路径。

<a id="guide-zh-CN-linux-first-install"></a>
<a id="guide-zh-CN-linux-使用官方启动器首次运行"></a>
<a id="guide-zh-CN-linux-bookmark-0ad72148bb1e71d6"></a>

## 使用官方启动器首次运行

**先用本人账号取得模型访问权限。** 登录 Hugging Face，分别在两个模型页面申请访问。两处都获准后，准备同一账号有读取权限的个人令牌。稍后安装若出现官方登录提示，在当前 Bash 中输入令牌并按 Enter，输入时屏幕不会显示字符。模型已完整缓存并通过校验时可以复用。[NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [模型基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**先确认空间。** 模型约 27.36 GB，建议模型所在磁盘至少有 60 GB 可用空间，另给软件与运行结果留出空间。共享服务器还需确认个人配额。首次安装需要访问 GitHub 发行附件与 Hugging Face，并需要 Bash、curl、GNU coreutils、tar、sed 和支持签名验证的 OpenSSH 客户端。

<a id="guide-zh-CN-linux-1-确认平台和下载位置"></a>
<a id="guide-zh-CN-linux-bookmark-d00a725371c14ffe"></a>

### 1. 确认平台和下载位置

Linux 的**家目录**是系统分配给当前账号的个人目录。Bash 用系统设置的 `$HOME` 表示它，建议沿用原值。例如账号 `lin` 的家目录通常是 `/home/lin`，本章的下载目录 `"$HOME/IncFinder"` 就是 `/home/lin/IncFinder`。在任意目录打开 Bash，检查平台、工具和下载盘空间。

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

平台应为 `Linux x86_64`，四个工具各有一个可执行文件路径。看 `df` 返回的可用空间一列。如果模型另存于其他磁盘，还要确认那个盘的可用空间。

<a id="guide-zh-CN-linux-2-下载并校验-linux-启动器"></a>
<a id="guide-zh-CN-linux-bookmark-c37ea77bd0e01659"></a>

### 2. 下载并校验 Linux 启动器

在同一 Bash 中下载签发版启动器。命令先写入下载目录的临时文件，再用发行签名清单里固定的 SHA-256 校验，通过后才赋予执行权限并命名为 `incfinder-start`。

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

看到 `incfinder-start.download: OK` 后继续。若启动器校验失败，重新执行这一整步。[签发版 Linux 启动器](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) · [发行校验清单](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS)

<a id="guide-zh-CN-linux-3-安装并运行官方-fasta-示例"></a>
<a id="guide-zh-CN-linux-bookmark-211c2002ffb54293"></a>

### 3. 安装并运行官方 FASTA 示例

在同一窗口运行 `install`。启动器会准备并校验签发软件和模型，随后运行随包的 `sample.fasta`。下面由 `mktemp` 新建一个日志文件，Bash 把它的路径存入 `demo_log`，例如 `/tmp/tmp.A1b2C3`，直接使用自动值即可。`tee` 让输出同时出现在终端和日志中，`pipefail` 让安装出错时整条命令也报告失败。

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

看到 `Official example verified: 2/2` 表示两条记录都通过本版签名参考核验。上方 `CSV:` 和 `Excel:` 后面就是这次生成的两个文件。默认结果根目录为 `"$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/"`，启动器每次都会在其中新建一个运行目录。若模型下载提示 HTTP 401 或 403，请核对同一账号对两个仓库的访问权和令牌读取权限，再重跑安装。

<a id="guide-zh-CN-linux-4-看本次官方-csv-的表头和前几行"></a>
<a id="guide-zh-CN-linux-bookmark-17a35386d96ceb27"></a>

### 4. 看本次官方 CSV 的表头和前几行

在同一窗口复制下面一行。`sed` 从刚才的官方日志取出 `CSV:` 后面的完整路径，`head` 打印表头和最多三条记录。

```bash
head -n 4 -- "$(sed -n 's/^CSV: //p' "$demo_log")"
```

```text
$ head -n 4 -- "$(sed -n 's/^CSV: //p' "$demo_log")"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
```

`Header` 是输入记录名，`Result` 是判定。官方 FASTA 共两条记录，所以只显示表头和两行数据。需要用表格软件打开工作簿时，使用第 3 步同次输出的 `Excel:` 路径。

</details>

<details>
<summary>原生 Linux · 已安装官方启动器，分析自己的文件</summary>

<a id="route-zh-CN-linux-launcher-daily"></a>

<a id="guide-zh-CN-linux-single-file"></a>
<a id="guide-zh-CN-linux-已经安装分析自己的文件"></a>
<a id="guide-zh-CN-linux-bookmark-e77e45459769daaa"></a>
<a id="guide-zh-CN-linux-已安装官方启动器分析自己的文件"></a>
<a id="guide-zh-CN-linux-bookmark-91aab3f6d58596e2"></a>

## 已安装官方启动器，分析自己的文件

**本章可以从一个全新的 Bash 开始。** 家目录是 Linux 为当前账号分配的个人目录。Bash 把系统设置的 `$HOME` 展开为家目录，建议沿用原值。例如账号 `lin` 通常对应 `/home/lin`。已安装的启动器位于 `"$HOME/IncFinder/incfinder-start"`。建议把小型个人输入放在 `"$HOME/IncFinder/inputs/"`，例如 `/home/lin/IncFinder/inputs/`。以下步骤会创建本章自己的日志。

<a id="guide-zh-CN-linux-1-把练习-fastq-放到输入目录"></a>
<a id="guide-zh-CN-linux-bookmark-84c650e7691c5072"></a>

### 1. 把练习 FASTQ 放到输入目录

从任意目录执行下面这组命令。它会创建输入目录，把项目提供的两条练习记录保存为 `"$HOME/IncFinder/inputs/own-reads.fastq"` 并校验 SHA-256。目录里已经有同名文件时，直接校验现有文件。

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

看到 `own-reads.fastq: OK` 就可以运行练习。若摘要不符，先确认文件来源。如果这是你的数据，保留原文件，按下文的个人文件方式使用原路径。如果是损坏的练习下载，将它移出练习位置后再重试。[下载练习 FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

<a id="guide-zh-CN-linux-2-用一条-run-命令分析单文件"></a>
<a id="guide-zh-CN-linux-bookmark-86d01c2f301058bf"></a>

### 2. 用一条 run 命令分析单文件

在刚打开的 Bash 中，日常分析用 `"$HOME/IncFinder/incfinder-start" run "$HOME/IncFinder/inputs/own-reads.fastq"`。下面执行这条命令，同时保存输出，下一步便能直接预览本次 CSV。`mktemp` 自动创建新日志，Bash 将它的路径赋给 `run_log`，例如 `/tmp/tmp.X7y8Z9`，沿用生成值即可。`tee` 会同步显示结果，`pipefail` 会保留运行失败的状态。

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

练习应先显示 `read-z`，再显示 `read-a`。两行路径指向本次新建的运行目录，默认在 `"$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/"` 下。**换成自己的数据时，保留原文件名，只改 `run` 后的文件路径。** 已有数据如果在服务器数据盘，直接传带双引号的原路径，例如 `"/data/lin/June reads/sample A.fastq.gz"`，大文件可以原地分析。启动器按内容识别 FASTA（首条标题以 `>` 开始）和 FASTQ（首条标题以 `@` 开始，需要质量值）。后缀为 `.gz` 的文件须为真正的 gzip 压缩流，可直接传入。

<a id="guide-zh-CN-linux-3-预览刚才的个人-csv"></a>
<a id="guide-zh-CN-linux-bookmark-657c97867019bca3"></a>
<a id="guide-zh-CN-linux-3-打开本次-csv-和-excel"></a>
<a id="guide-zh-CN-linux-bookmark-87017501b14a7167"></a>

### 3. 打开本次 CSV 和 Excel

启动器在本次日志中给出两个绝对路径。下面的 `csv` 和 `excel` 由 Bash 从 `run_log` 读取，例如 `/home/lin/IncFinder/results/v0.5.0rc2-dist.1/linux/run-…/inc_results.csv`。继续用同一终端，预览 CSV，并用 Python 3 标准库读取此版本工作簿的第 4 张表 `Inc_result`。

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

两种格式应先显示 `read-z`，再显示 `read-a`。在有表格软件的 Linux 桌面，也可以用 `xdg-open "$excel"` 打开同一工作簿。 [结果字段说明](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.zh-CN.md#sample-results)

<a id="guide-zh-CN-linux-4-用带空格的真实文件练习双引号和-tab-补全"></a>
<a id="guide-zh-CN-linux-bookmark-b65d23d73ed322d4"></a>

### 4. 用带空格的真实文件练习双引号和 Tab 补全

在同一终端，`mktemp` 为演示分配新的 `example_dir`，例如 `/home/lin/IncFinder/inputs/demo.ABC123`。复制练习文件并保留名称中的空格。新日志仍由 `run_log` 指向。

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

再次复制上一步的预览命令即可打开这次的两个文件。双引号使带空格的完整路径成为一个参数。输入文件名前缀后按 Tab 可以补全。使用自己的数据时，只替换 `run` 后的输入文件路径。

<a id="guide-zh-CN-linux-batch-files"></a>
<a id="guide-zh-CN-linux-可选分析一个目录中的多个文件"></a>
<a id="guide-zh-CN-linux-bookmark-f1b1f4d6afa0fe3b"></a>

## 可选：分析一个目录中的多个文件

<a id="guide-zh-CN-linux-1-准备两个独立的输入"></a>
<a id="guide-zh-CN-linux-bookmark-d76ccc3a823e1e8a"></a>

### 1. 准备两个独立的输入

在任意目录打开 Bash。这个例子使用上文已经下载到家目录的练习 FASTQ，再下载一份含不同记录的官方 FASTA。命令用 `mktemp -d` 新建演示目录，Bash 把它的完整路径赋给 `batch_dir`，例如 `/home/lin/IncFinder/batch-inputs.a1B2c3`。练习时沿用这个自动值。已有一批自己的文件时，可以跳过本步，直接将 `batch_dir` 设为实际目录，例如 `batch_dir='/data/lin/June reads'`。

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

目录里有两个独立输入。一个是刚校验过并真正用 gzip 压缩的 FASTA，另一个是普通 FASTQ。它们将分别得到自己的 CSV 和 Excel。[官方示例 FASTA](https://chrisjack007.github.io/IncFinder_showcase/NT_V3_650M_TSRF_SW/examples/sample.fasta)

<a id="guide-zh-CN-linux-2-逐个运行保留输入与结果的对应关系"></a>
<a id="guide-zh-CN-linux-bookmark-6d01b609a3ce64a6"></a>

### 2. 逐个运行，保留输入与结果的对应关系

在设置了 `batch_dir` 的同一 Bash 中执行。`mktemp` 会在家目录的 IncFinder 下新建本批日志，并将路径赋给 `batch_log`，例如 `/home/lin/IncFinder/batch-run.X7y8Z9`。循环里的 `$PWD` 是 Bash 在进入目录后设置的路径，`file` 依次取每个输入的完整文件名。`seen` 记录是否找到文件，`status` 记录是否有失败，两者由命令从 `0` 自动更新。直接保留这些值即可。循环只处理该目录第一层中扩展名为 `.fa`、`.fas`、`.fna`、`.fasta`、`.fq`、`.fastq` 或 `.gz` 的非隐藏普通文件，扩展名不区分大小写。每个 `.gz` 的内容都应是 FASTA 或 FASTQ。

```bash
set -o pipefail
batch_log=$(mktemp "$HOME/IncFinder/batch-run.XXXXXX") && (
  printf '本批日志：%s\n' "$batch_log"
  cd -- "$batch_dir" || exit 1
  shopt -s nullglob nocaseglob
  seen=0
  status=0
  for file in "$PWD"/*.{fa,fas,fna,fasta,fq,fastq,gz}; do
    [[ -f "$file" ]] || continue
    seen=1
    printf '\n输入：%s\n' "$file"
    if ! "$HOME/IncFinder/incfinder-start" run "$file"; then
      printf '失败，继续：%s\n' "$file" >&2
      status=1
    fi
  done
  (( seen )) || printf '没有匹配的输入文件。\n'
  exit "$status"
) 2>&1 | tee "$batch_log"
```

```text
$ printf '\n输入：%s\n' "$file"
输入：…/own-reads.fastq
$ "$HOME/IncFinder/incfinder-start" run "$file"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
输入：…/official A.fasta.gz
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
```

开头的“本批日志”给出完整日志位置。每个“输入”后紧跟该文件的结果路径，两个输入对应两个运行目录。空目录会显示“没有匹配的输入文件。”并正常结束。本次错误测试先打印“失败，继续”和 `01 bad.fa` 的完整路径，再为后面的 `next read.FQ.GZ` 打印 CSV 和 Excel 路径，整批最终返回 `1`。要回看这一批，可用 `grep -E '^(输入：|CSV: |Excel: |失败，继续：|没有匹配)' "$batch_log"` 查看对应关系。

</details>

<details>
<summary>原生 Linux · 安装到当前已激活的兼容 Conda 环境</summary>

<a id="route-zh-CN-linux-conda"></a>

<a id="guide-zh-CN-linux-conda-install"></a>
<a id="guide-zh-CN-linux-将-incfinder-安装到当前已激活的-conda-环境"></a>
<a id="guide-zh-CN-linux-bookmark-1c9cd99717f2f325"></a>

## 将 incfinder 安装到当前已激活的 Conda 环境

本章可以从新开的 Bash 独立开始。使用你已有的兼容环境，环境名由你决定。Linux 安装补丁 **v0.5.0rc2-installer.2** 安装引擎 **0.5.0rc2**。此次实测环境为 Python 3.12.15、NumPy 2.4.6、SciPy 1.17.1、scikit-learn 1.9.0、joblib 1.5.3、PyTorch 2.11.0 CPU、transformers 4.57.6、openpyxl 3.1.5。

**本人授权。** 首次下载时，用本人账号申请两个 Hugging Face 仓库的读取权限，在已激活环境运行 `hf auth login`，只在官方提示中输入令牌。已验模型缓存可直接复用。模型约 27.36 GB，首次准备建议模型所在磁盘至少有 60 GB 空间，另为软件和结果留出空间。 [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

<a id="guide-zh-CN-linux-1-核对当前环境和空间"></a>
<a id="guide-zh-CN-linux-bookmark-c7af02ebbde00d55"></a>

### 1. 核对当前环境和空间

从任意目录打开 Bash，像平常一样激活目标环境。Linux 为当前账号分配的个人目录叫家目录，Bash 用系统给出的 `$HOME` 表示它。例如账号 lin 通常使用 `/home/lin`。Conda 激活环境时设置 `$CONDA_PREFIX`，例如 `/home/lin/miniforge3/envs/research-tools`。两者都沿用系统值。下面检查环境是否可写，并显示平台、工具和家目录磁盘空间。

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

应看到当前环境的完整路径、Python 版本、`Linux x86_64` 和四个工具路径。若没有 `Active prefix`，先激活自己有写权限的目标环境。

<a id="guide-zh-CN-linux-2-下载签发补丁验签后解压"></a>
<a id="guide-zh-CN-linux-bookmark-d7ace136dd93992c"></a>

### 2. 下载签发补丁，验签后解压

在同一 Bash 从正式 Release 下载。命令把固定发行目录网址赋给 `release`，把五个实际文件名依次赋给 `file`，例如 `SHA256SUMS`。直接沿用这些值。安装文件保存在专用目录 `"$HOME/IncFinder/installer.2"`，例如 `/home/lin/IncFinder/installer.2`。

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

应看到登记公钥的指纹和三条 `OK`。验签、校验和解压均成功后再安装。[补丁发行页](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-installer.2)

<a id="guide-zh-CN-linux-3-安装到当前环境在解压目录外调用"></a>
<a id="guide-zh-CN-linux-bookmark-8ed4b482d1342e6e"></a>

### 3. 安装到当前环境，在解压目录外调用

在同一 Bash 原样运行正式安装入口。Conda 提示确认时查看事务计划。本次兼容环境只新增 `incfinder 0.5.0rc2`，确认符合预期后输入 `y`。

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

命令路径应以当前环境的 `/bin/incfinder` 结尾，版本为 `0.5.0rc2`。以后新开 Bash，只要照平时的方法激活同一环境，即可在任意目录再次运行 `command -v incfinder` 和 `incfinder version`。

<a id="guide-zh-CN-linux-4-准备模型并检查依赖"></a>
<a id="guide-zh-CN-linux-bookmark-e069845f151010e9"></a>

### 4. 准备模型并检查依赖

Bash 将本次模型目录存入 `models`。管理员或用户已设置 `INCFINDER_MODEL_DIR` 时沿用该已验缓存，否则使用 `"$HOME/IncFinder/models/0.5.0rc2"`，例如 `/home/lin/IncFinder/models/0.5.0rc2`。首次下载者须先按本章开头用本人账号登录。下面准备缺少的模型并做完整校验，再检查环境。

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

两条检查的顶层 `status` 都应为 `PASS`。实测完整缓存为 14 个文件、27,355,546,961 字节。如 `doctor` 列出缺失或不兼容依赖，请先按签发包的 `environment.yml` 核对目标环境，再重跑本步。本次最小环境里 `version` 成功，`doctor` 和 `predict` 都退出 2。

<a id="guide-zh-CN-linux-5-运行刚下载的官方-fasta"></a>
<a id="guide-zh-CN-linux-bookmark-8ea715f3e97225b4"></a>

### 5. 运行刚下载的官方 FASTA

在同一 Bash 分析刚才签发包里的 `examples/sample.fasta`。CLI 需要指定尚不存在的输出目录。下面由 `mktemp` 创建一个新的父目录，Bash 将路径赋给 `run_dir`，例如 `/home/lin/IncFinder/results/cli/run.A1b2C3d4`。使用自动值，CLI 会在其中新建 `official`。启动器的默认结果根在 `results/v0.5.0rc2-dist.1/linux/`。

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

本次使用 CPU、4 个线程、1 个 RF 任务和签发版 `ct` 阈值。终端应报告 `execution_status` 为 `PASS`。编码器等价性尚未确立，`--allow-encoder-drift` 表示接受本版科研预览条件。

<a id="guide-zh-CN-linux-6-打开本次官方-csv-和-excel"></a>
<a id="guide-zh-CN-linux-bookmark-b24bf10177005c6b"></a>

### 6. 打开本次官方 CSV 和 Excel

Bash 把刚才的 `official` 路径赋给 `report`，例如 `/home/lin/IncFinder/results/cli/run.A1b2C3d4/official`。保留自动值。下面打印两个文件的完整路径、CSV 的前三行和 Excel 中 `Inc_result` 表的两条记录。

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

两个文件都应依次出现 `test_frag_000000001` 和 `test_frag_000000002`。也可以用表格软件打开终端所示的完整 Excel 路径。

[下次分析个人文件，直接从已安装 CLI 章节开始。](#user-content-guide-zh-cn-linux-cli-single-file)

</details>

<details>
<summary>原生 Linux · 已安装 Conda CLI，分析自己的文件</summary>

<a id="route-zh-CN-linux-conda-daily"></a>

<a id="guide-zh-CN-linux-cli-single-file"></a>
<a id="guide-zh-CN-linux-已安装-conda-cli分析自己的文件"></a>
<a id="guide-zh-CN-linux-bookmark-56f753114ca1ddbe"></a>

## 已安装 Conda CLI，分析自己的文件

从任意目录新开 Bash，按你平常的方式激活已安装 `incfinder` 的兼容 Conda 环境。Linux 为每个账号分配家目录，Bash 的 `$HOME` 由系统设置，例如账号 `lin` 的 `/home/lin`。Conda 激活后自动设置 `$CONDA_PREFIX`，例如 `/home/lin/miniforge3/envs/research-tools`。沿用自己的实际值。

<a id="guide-zh-CN-linux-1-确认使用当前环境里的命令"></a>
<a id="guide-zh-CN-linux-bookmark-ac5e057753f36efb"></a>

### 1. 确认使用当前环境里的命令

在新开的终端执行。命令检查启动的是当前环境 `bin` 中的可执行文件。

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

应显示自己环境下的路径以及 `0.5.0rc2`。没有这两行时，请先重新激活装有 CLI 的环境。

<a id="guide-zh-CN-linux-2-校验已有模型"></a>
<a id="guide-zh-CN-linux-bookmark-1f959b9178190ec0"></a>

### 2. 校验已有模型

当前环境若配置了 `INCFINDER_MODEL_DIR`，CLI 会使用该目录；否则优先读取正式安装器保存的模型位置。两者都没有时，以下命令在本次 Bash 设置教程的默认目录，例如 `/home/lin/IncFinder/models/0.5.0rc2`。它会离线验算已有模型的摘要。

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

看到顶层 `"status": "PASS"` 后再分析。若目录缺失或校验失败，回到[首次安装的模型准备步骤](#user-content-guide-zh-cn-linux-conda-install)核对自己安装时使用的目录。

<a id="guide-zh-CN-linux-7-准备个人输入目录和练习文件"></a>
<a id="guide-zh-CN-linux-bookmark-816d76d802520be1"></a>
<a id="guide-zh-CN-linux-3-选择练习文件或自己的输入"></a>
<a id="guide-zh-CN-linux-bookmark-39412882861e742f"></a>

### 3. 选择练习文件或自己的输入

下面在家目录的 `IncFinder/inputs/` 准备并校验练习 FASTQ。最后一行把本次输入赋给 `input`，例如 `/home/lin/IncFinder/inputs/own-reads.fastq`。使用自己的文件时，只需将 `input` 赋为其原路径，保留原文件名。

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

看到 `OK` 才使用练习文件。个人 FASTA、FASTQ 和真正 gzip 压缩的 `.gz` 输入都可以在原数据盘分析。

<a id="guide-zh-CN-linux-8-分析练习-fastq"></a>
<a id="guide-zh-CN-linux-bookmark-899f9a6fc8357ee0"></a>
<a id="guide-zh-CN-linux-4-分析所选文件"></a>
<a id="guide-zh-CN-linux-bookmark-e3e3647729074727"></a>

### 4. 分析所选文件

在同一 Bash 运行。`mktemp` 每次分配新的父目录 `run_dir`。Bash 将其下尚未创建的 `result` 路径赋给 `report`，例如 `/home/lin/IncFinder/results/cli/run.a1b2c3d4/result`，CLI 会创建它。重复分析时原样复制本步即可。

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

看到 `execution_status` 为 `PASS` 后打开本次结果。CLI 使用上面的 `results/cli` 目录；官方启动器会另行打印自己的结果路径。

<a id="guide-zh-CN-linux-9-查看本次练习结果"></a>
<a id="guide-zh-CN-linux-bookmark-1ec7f58f3001efd6"></a>
<a id="guide-zh-CN-linux-5-打开本次-csv-和-excel"></a>
<a id="guide-zh-CN-linux-bookmark-8e6dcb61fbbc8e3c"></a>

### 5. 打开本次 CSV 和 Excel

在同一 Bash 读取刚生成的 `report`，打印两个完整路径，显示 CSV 前几行，再用当前环境中的 Python 打开工作簿的 `Inc_result` 表。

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

这份练习在两种格式中均按 `read-z`、`read-a` 排列。桌面也可通过终端打印的路径打开本次工作簿。

<a id="guide-zh-CN-linux-10-换成自己的文件文件名可以含空格"></a>
<a id="guide-zh-CN-linux-bookmark-75dcde318ccf5456"></a>
<a id="guide-zh-CN-linux-6-换成带空格的文件"></a>
<a id="guide-zh-CN-linux-bookmark-4e7f2034411de280"></a>

### 6. 换成带空格的文件

仍在同一终端。`mktemp` 为本次演示创建目录并把路径赋给 `example_dir`，例如 `/home/lin/IncFinder/inputs/demo.ABC123`。下面真实创建 `sample A.fastq` 并将它选为新的 `input`。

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

再次原样复制第 4、5 步。应得到新的 `CSV:`、`Excel:` 路径和相同的两条练习记录。使用自己的数据时，只改 `input` 的值。双引号保留空格；输入文件名前缀后按 Tab 可补全路径。

</details>

<details>
<summary>Windows 宿主 Docker</summary>

<a id="route-zh-CN-docker-windows"></a>

<a id="guide-zh-CN-docker-windows-dockerwindows-宿主首次使用-incfinder"></a>
<a id="guide-zh-CN-docker-windows-bookmark-e87877281bc60233"></a>

# Docker（Windows 宿主）首次使用 IncFinder

[选择其他平台](README.zh-CN.md#user-content-platform-guides) · [English](README.md#user-content-route-en-docker-windows)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。你会先运行两条官方 FASTA 记录，再分析两条练习 FASTQ 记录，两次都能直接在终端看到各自的 CSV 和 Excel 工作表。

**首次下载模型需要本人授权。** 先登录 Hugging Face，用同一账号在两个模型仓库申请访问。确认两处都获准后，准备有读取权限的个人令牌。安装时若出现官方登录提示，在当前终端输入令牌。已有完整模型缓存时，启动器会校验并复用。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**磁盘与网络。** 模型约 27.36 GB，模型所在磁盘建议至少留出 60 GB，另给软件和运行环境留出空间。共享主机还需检查个人配额。首次安装需要访问 GitHub 发行附件和 Hugging Face。还要检查 Docker 引擎的数据盘和存储配额。

使用 Windows 10/11 x86-64 和 64 位 Windows PowerShell 5.1 或 PowerShell 7。系统需提供 curl.exe、tar.exe、certutil.exe 和支持签名验证的 OpenSSH 客户端。先启动 Docker Desktop，切换到 Linux 容器，等引擎就绪。下文命令都在 Windows 宿主的 PowerShell 中执行。 [安装 Windows 版 Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)

**家目录**是 Windows 为当前账号分配的个人目录。PowerShell 会把 `$HOME` 设为这个目录，建议沿用原值。例如账号 `Lin` 的家目录可能是 `C:\Users\Lin`，下载目录就是 `C:\Users\Lin\IncFinder`。从**任意目录**打开 PowerShell，在同一窗口按顺序复制六个 PowerShell 代码块。每步成功后再继续。终端实录摘出便于核对的行，完整路径会随账号和每次运行而变。

<a id="guide-zh-CN-docker-windows-1-首次准备"></a>
<a id="guide-zh-CN-docker-windows-bookmark-f8c5f10a155fb2db"></a>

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

<a id="guide-zh-CN-docker-windows-2-下载并校验启动器"></a>
<a id="guide-zh-CN-docker-windows-bookmark-8740e2a3f149f29d"></a>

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

<a id="guide-zh-CN-docker-windows-3-安装并运行官方-fasta-示例"></a>
<a id="guide-zh-CN-docker-windows-bookmark-211c2002ffb54293"></a>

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

<a id="guide-zh-CN-docker-windows-4-查看本次-csv-和-excel"></a>
<a id="guide-zh-CN-docker-windows-bookmark-89e881f2779b1f79"></a>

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

<a id="guide-zh-CN-docker-windows-5-下载并校验练习-fastq"></a>
<a id="guide-zh-CN-docker-windows-bookmark-35c2accaadcb354c"></a>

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

<a id="guide-zh-CN-docker-windows-6-分析练习文件并查看新结果"></a>
<a id="guide-zh-CN-docker-windows-bookmark-43aeafdd02f05d5f"></a>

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

<a id="guide-zh-CN-docker-windows-重新打开工作簿设置与排错"></a>
<a id="guide-zh-CN-docker-windows-bookmark-7dd85cedf3d137b9"></a>

## 重新打开工作簿、设置与排错

如已安装关联的表格软件，可用 `Invoke-Item -LiteralPath ((Get-Content -LiteralPath $practiceLog | Select-String '^Excel: (.+)$').Matches.Groups[1].Value)` 打开本次练习的完整工作簿。同一条命令中改用 `$demoLog` 即可打开官方示例的工作簿。没有桌面表格软件时，第 4 步也能直接读取实际单元格。

以后如要分析自己的 FASTA、FASTQ 或 gzip 压缩文件，可在同一窗口运行 `& $launcher --docker`，选择菜单 3。菜单 4 可更改结果目录或默认的 `ct` 阈值等设置。

文件摘要不符时重新执行对应下载步骤。模型下载出现 HTTP 401 或 403 时，核对两个仓库的访问许可和令牌读取权限，再执行第 3 步。无法连接 Docker 时，先启动本机 Linux 容器引擎，再执行第 1 步。找不到本次结果路径时，先查看上一条运行命令的错误，修复后重跑该步。 [结果字段说明](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.zh-CN.md#sample-results)

</details>

<details>
<summary>Linux 宿主 Docker</summary>

<a id="route-zh-CN-docker-linux"></a>

<a id="guide-zh-CN-docker-linux-dockerlinux-宿主首次使用-incfinder"></a>
<a id="guide-zh-CN-docker-linux-bookmark-420953212f5c0eba"></a>

# Docker（Linux 宿主）首次使用 IncFinder

[选择其他平台](README.zh-CN.md#user-content-platform-guides) · [English](README.md#user-content-route-en-docker-linux)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。你会先运行两条官方 FASTA 记录，再分析两条练习 FASTQ 记录，两次都能直接在终端看到各自的 CSV 和 Excel 工作表。

**首次下载模型需要本人授权。** 先登录 Hugging Face，用同一账号在两个模型仓库申请访问。确认两处都获准后，准备有读取权限的个人令牌。安装时若出现官方登录提示，在当前终端输入令牌。已有完整模型缓存时，启动器会校验并复用。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**磁盘与网络。** 模型约 27.36 GB，模型所在磁盘建议至少留出 60 GB，另给软件和运行环境留出空间。共享主机还需检查个人配额。首次安装需要访问 GitHub 发行附件和 Hugging Face。还要检查 Docker 引擎的数据盘和存储配额。

在 Linux x86-64 宿主使用 Bash。当前账号需要有权在本机 Docker Engine 中运行 Linux/amd64 容器。先启动引擎，宿主需具备 curl、GNU coreutils、sed、tar 和支持签名验证的 OpenSSH 客户端。 [安装 Docker Engine](https://docs.docker.com/engine/install/)

**家目录**是 Linux 为当前账号分配的个人目录。Bash 会把系统设置的 `$HOME` 展开为家目录，建议沿用原值。例如账号 `lin` 的家目录通常是 `/home/lin`，下载目录 `"$HOME/IncFinder"` 就是 `/home/lin/IncFinder`。从宿主机**任意目录**打开 Bash，在同一窗口按顺序复制六个 Bash 代码块。每步成功后再继续。终端实录摘出便于核对的行，完整路径会随账号和每次运行而变。

<a id="guide-zh-CN-docker-linux-1-首次准备"></a>
<a id="guide-zh-CN-docker-linux-bookmark-f8c5f10a155fb2db"></a>

## 1. 首次准备

在刚打开的宿主 Bash 中核对系统、工具、Docker 连接和可用空间。循环会把 `tool` 依次设为工具名，例如 `curl`。`engine` 保存 Docker 服务端返回的平台，预期为 `linux/amd64`。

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

看到 `Linux x86-64: OK` 和 `Engine: linux/amd64` 即表示检查成功。请查看磁盘报告中的可用空间。

<a id="guide-zh-CN-docker-linux-2-下载并校验启动器"></a>
<a id="guide-zh-CN-docker-linux-bookmark-8740e2a3f149f29d"></a>

## 2. 下载并校验启动器

在同一 Bash 中将 Linux 启动器下载到下载目录的临时文件，按签发清单中的 SHA-256 校验，再赋予执行权限并命名为 `incfinder-start`。 [签发版启动器](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64)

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

出现校验成功的回显，说明下载的启动器与签发版摘要一致，可以继续安装。

<a id="guide-zh-CN-docker-linux-3-安装并运行官方-fasta-示例"></a>
<a id="guide-zh-CN-docker-linux-bookmark-211c2002ffb54293"></a>

## 3. 安装并运行官方 FASTA 示例

Bash 会在下载目录创建专用于这次官方示例的日志文件，例如 `official.Xy72kL`，并用 `demo_log` 保存其完整路径。在同一宿主终端执行本步。`--docker install` 会准备签发的便携镜像、校验模型并运行官方 FASTA。请保持窗口打开，等待命令完成。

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

看到 `Official example verified: 2/2` 表示两条官方记录均通过校验。启动器也会打印本次 CSV 和 Excel 的完整路径。

<a id="guide-zh-CN-docker-linux-4-查看本次-csv-和-excel"></a>
<a id="guide-zh-CN-docker-linux-bookmark-89e881f2779b1f79"></a>

## 4. 查看本次 CSV 和 Excel

在当前窗口定义查看结果的函数，并把官方示例的日志交给它。Bash 会把传入的日志路径作为函数参数 `$1`，本步传入的是 `demo_log`。函数将启动器打印的路径分别保存在局部变量 `csv`、`excel` 中。它在宿主读取 CSV，再把实际工作簿交给已安装镜像中的 Python 读取。`incfinder-portable:0.5.0rc2-p1` 是此签发版内置便携镜像的标签。启动器每次都会在默认结果根目录 `$HOME/IncFinder/results/v0.5.0rc2-dist.1/docker/` 下新建子目录。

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

在 CSV 和 `Excel / Inc_result` 下都应先看到 `test_frag_000000001`，再看到 `test_frag_000000002`。屏幕上打印的两个路径直接指向这次生成的文件。

<a id="guide-zh-CN-docker-linux-5-下载并校验练习-fastq"></a>
<a id="guide-zh-CN-docker-linux-bookmark-35c2accaadcb354c"></a>

## 5. 下载并校验练习 FASTQ

在同一 Bash 中下载包含两条记录的练习文件，直接保存为 `"$HOME/IncFinder/own-reads.fastq"`，并核对 SHA-256。 [练习 FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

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

出现校验成功的回显，说明文件与教程配套的练习 FASTQ 一致。保持文件在下载目录中，下一步会自动使用。

<a id="guide-zh-CN-docker-linux-6-分析练习文件并查看新结果"></a>
<a id="guide-zh-CN-docker-linux-bookmark-43aeafdd02f05d5f"></a>

## 6. 分析练习文件并查看新结果

Bash 会用 `practice_log` 保存这次练习的新日志路径。在同一宿主终端执行本步。命令直接分析第 5 步下载的文件，并用这个新日志显示练习结果。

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

CSV 和工作表都应先显示 `read-z`，再显示 `read-a`，与练习文件顺序一致。本步打印的是练习这次的两个新路径。CSV 的 `Scientific_status` 列为 `RESEARCH_PREVIEW`。

<a id="guide-zh-CN-docker-linux-重新打开工作簿设置与排错"></a>
<a id="guide-zh-CN-docker-linux-bookmark-7dd85cedf3d137b9"></a>

## 重新打开工作簿、设置与排错

在装有表格软件的 Linux 桌面，可以用 `xdg-open "$(sed -n 's/^Excel: //p' "$practice_log")"` 打开本次练习的完整工作簿。同一条命令中改用 `"$demo_log"` 即可打开官方示例的工作簿。没有桌面表格软件时，第 4 步也能直接读取实际单元格。

以后如要分析自己的 FASTA、FASTQ 或 gzip 压缩文件，可在同一窗口运行 `"$HOME/IncFinder/incfinder-start" --docker`，选择菜单 3。菜单 4 可更改结果目录或默认的 `ct` 阈值等设置。

文件摘要不符时重新执行对应下载步骤。模型下载出现 HTTP 401 或 403 时，核对两个仓库的访问许可和令牌读取权限，再执行第 3 步。无法连接 Docker 时，先启动本机 Linux 容器引擎，再执行第 1 步。找不到本次结果路径时，先查看上一条运行命令的错误，修复后重跑该步。 [结果字段说明](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.zh-CN.md#sample-results)

</details>

<!-- /platform-guides -->

官方示例使用 **CPU**。官方模型共 **27.36 GB**，首次准备建议在模型盘预留 **60 GB**。首次下载需先用同一个 Hugging Face 账号取得 NTv3 权重和基础实现两个仓库的访问权限。已有校验通过的模型可在**菜单 4 → 模型目录**中选用。[NTv3 权重授权](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现授权](https://huggingface.co/InstaDeepAI/ntv3_base_model)

<!-- dist-table-zh -->
| 平台（x86-64） | 下载启动器 | 打开菜单 |
| --- | --- | --- |
| Windows | [incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) | 双击下载的程序，按 Enter 选择本机运行。 |
| 原生 Linux | [incfinder-start-0.5.0rc2-dist.1-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | 在终端运行 `chmod +x incfinder-start-0.5.0rc2-dist.1-linux-amd64`，再运行 `./incfinder-start-0.5.0rc2-dist.1-linux-amd64`。 |
| Docker | [Windows 宿主](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) · [Linux 宿主](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | 启动 Linux 容器引擎，运行宿主启动器，在运行方式中选择 2。 |
<!-- /dist-table-zh -->

**离线使用。** 模型准备完成后，预测和阈值重判可离线运行。授权令牌只在官方登录提示中输入。

**阈值与结果。** 菜单 4 的修改可以保存为该版本和平台的默认值，也可仅用于下次运行。`ct` 使用官方逐类阈值，`0.5` 对应官方 `u05`。自定义时，可以设置 [0, 1] 内的统一阈值、按类别名修改，或导出并重新导入完整的 21 行 UTF-8 TSV。选择“对已有结果重新判读”，输入已完成的 rc2 结果目录，即可直接使用原始概率计算。新建的 `review-…` 目录包含分型汇总 CSV、21 项判定 CSV、实际阈值、三个工作表的 Excel，以及记录原运行 ID 和文件摘要的 `review.json`。第一层仍需达到 0.5 才会进入第二层。[官方阈值表](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/thresholds.tsv)

离线使用时，将已下载的运行包放在 `INCFINDER_START_ASSETS` 指定的目录。启动器按签名清单核验运行包、RF 索引及示例参考。[发行清单](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS) · [签名](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS.sig) · [证据索引](docs/distribution-evidence.md)

发行签名公钥指纹 `SHA256:MoIhr1BXeQBxbBFtycnWNica1CWnm/uguMkVGUnJGXY`. [OpenSSH allowed signers](https://github.com/chrisjack007/IncFinder_showcase/blob/2c459af6795eac200a4ccbf45b9537bd2ff792bd/launcher/trust/allowed_signers)

<details>
<summary>常用配置短命令与离线准备</summary>

每行对应一个配置或复查任务。按左列找到用途，把同行右列的参数接在启动器名后执行，也可在菜单中选择相应操作。

| 用途 | 参数 |
| --- | --- |
| 查看当前设置 | `config show` |
| 仅下次切换到统一 0.5 | `config --once threshold 0.5` |
| 导出或导入 21 项阈值 | `config export thresholds.tsv` 或 `config import thresholds.tsv` |
| 恢复默认设置 | `config reset` |
| 用当前阈值重判已有结果 | `review "结果目录"` |

默认结果写入用户主目录下的 `IncFinder/results/<发行标签>/<平台>/`。如需离线解压，让 `INCFINDER_START_ASSETS` 指向已下载的本版安装包目录。Docker 的默认模型卷为 `incfinder-rc2-model-store`，也可用 `INCFINDER_START_MODEL_VOLUME` 指定包含 `models/` 的数据卷。

</details>

**21 个 Inc 类别的来源**

研究在完整质粒上用 skani 去冗余，再用 MOB-suite 分型，将 39 种原始亚型归并为 21 个阳性类别。MetaSim 在质粒按日期划分后抽样，每条训练或留出记录继承来源质粒的参考标签。可按片段 ID 反查版本化 GenBank 条目，也可按类别查归并理由及样本数。[中文溯源指南](provenance/README.zh-CN.md) · [39 行归并表](provenance/subtype-policy.tsv) · [八个归并字段的读法](provenance/FIELDS.zh-CN.md#subtype-policy) · [逐行数据与复算结果](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)

<details>
<summary>查看从 GenBank 到模型输入的四步与计数</summary>

每行是研究的一步，从上到下按执行顺序读。左列是阶段，右列给出该步的输入、筛选规则和产物。ANI 是比对区域的平均核苷酸一致性，AF 是比对覆盖各自序列的比例。计数单位随阶段从质粒、簇变为模型记录，跨阶段相加会重复计数。

| 阶段 | 研究中实际使用的数据与规则 |
|---|---|
| 原始记录与去冗余 | 从 GenBank 提取 97,904 条质粒，6 条所在组装缺少日期。其余 97,898 条作为图节点，其中 97,750 条达到 500 bp 的搜索下限。ANI ≥80% 且两端 AF 均 ≥90% 时连边，得到 45,911 个簇。每簇依次按发布日期最早、序列最长、历史路径字典序选代表。 |
| 完整质粒分型 | MOB-suite 对 45,911 条代表取复制子分型，同一质粒的同一 Inc 亚型只计一次。10,664 条有 Inc 标签，其中 5,046 条保留多个最终标签。其余 35,247 条归为 No_Inc，用于第一层判断。 |
| 亚型归并 | 按不同质粒计数，以 100 条为门槛，结合 2026-05-07 的分支规则。IncHI1A 与 IncHI1B 合为 IncHI1，覆盖 715 条代表。7 个低频 IncX 亚型合为 IncX_other，覆盖 116 条。 |
| 划分与片段 | 按组装发布日期，2024 年及以前的 36,527 条代表进入训练集，之后的 9,384 条进入留出集。MetaSim 分别抽样 800,000 和 200,000 条片段，再补入 265 和 95 条不足 1,000 bp 的完整质粒，共 1,000,360 条模型记录。 |

</details>

<a id="release-history"></a>
<a id="rc2-workflow"></a>
<a id="手动安装与运行"></a>
<a id="windows"></a>
<a id="linux"></a>
<a id="docker"></a>
<a id="安装前准备"></a>
<a id="从下载到查看结果"></a>

## [历史版本与复现](docs/history/README.zh-CN.md)

<a id="sample-results"></a>

## 输入和输出是什么样

两列的文件各含相同的两条记录，长度分别为 **889 bp** 和 **901 bp**。表中一行对照同一条记录，摘录第 1 条的前 20 个碱基。左侧 FASTA 的 `>` 引出记录头，右侧 FASTQ 的 `@` 引出记录头，`+` 下方是逐碱基质量字符。点击表头下载完整文件。命令行也接受 gzip 压缩文件。

| [sample.fasta](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/sample.fasta) | [sample.fastq](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/sample.fastq) |
| --- | --- |
| `>test_frag_000000001`<br>`TGCTTCTTCATTACGCCGGT…` | `@test_frag_000000001`<br>`TGCTTCTTCATTACGCCGGT…`<br>`+`<br>`IIIIIIIIIIIIIIIIIIII…` |

**`sample.fasta` 在默认 `ct` 下的 `inc_results.csv` 节选**

每行对应一条输入。`row_index` 是从 0 起的输入顺序，`Header` 是记录头。`Result` 列出达到阈值的标签或 `Inc Unclassified`，`final_status` 表示最终是否有标签，`predicted_label_count` 是该行的标签个数。`gate_pass` 为 1 表示第一层概率 ≥ 0.5，为 0 表示未通过。`internal_status` 进一步区分未通过门控（`Unclassified`）、通过但没有标签达标（`Inc_no_call`）、至少一个标签达标（`Inc_called`）。

| row_index | Header | Result | final_status | predicted_label_count | gate_pass | internal_status |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | test_frag_000000001 | `IncFIA;IncFIB;IncFII` | Inc_classified | 3 | 1 | Inc_called |
| 1 | test_frag_000000002 | Inc Unclassified | Inc_unclassified | 0 | 0 | Unclassified |

第 0 行通过第一层。切换到 `u05` 后，它仍通过第一层，但 21 项概率均未达到 0.5，因此 `Result` 变成 `Inc Unclassified`，`internal_status` 变成 `Inc_no_call`。第 1 行在两种模式下均未通过第一层，其 21 项第二层概率在 CSV/XLSX 中为 `NA`，在 NPZ 中为 `NaN`。`row_index` 从 0 起，保持输入顺序。[两条原始序列的分平台 CPU 参考](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/examples/expected_outputs/raw_cpu.json)

`expected_outputs` 下的 `ct/` 和 `u05/` 目录保存另一组 11 条冻结特征回归结果。核对上述两条原始序列时，请使用 `raw_cpu.json` 中对应平台的数值。

每行列出同一次运行的一份文件或一组相关文件。左列是文件名，右列说明能查到的内容。CSV、Excel 和 NPZ 可以描述同一批记录，数组形状中的 `N` 是输入记录数，`21` 是第二层标签数。

| 输出文件 | 查看内容 |
| --- | --- |
| `inc_results.csv` | 每条输入的最终标签、标签数、第一层门控和内部状态。 |
| `layer1_decisions.csv` / `layer2_probabilities.csv` | 第一层分数与决定，以及按固定标签顺序排列的 21 项第二层概率。 |
| `inc_label_predictions.csv` | 指定阈值模式下每个 Inc 标签的二元判定。 |
| `inc_predictions.xlsx` | 四个工作表依次为 `Stage1`、`Stage2_probability`、`Inc_prediction` 和 `Inc_result`。 |
| `probabilities.npz` | 供程序读取的数组，包括第一层 `(N,)`、第二层 `(N,21)`、门控和最终标签矩阵。 |
| `run_summary.json` / `prediction.json` | 运行摘要记录输入摘要、执行状态和模型来源。预测记录保存实际阈值和计数。 |

分析自己的数据时，替换输入文件名并选择新的输出目录。Docker 需把输入所在目录只读挂载到 `/inputs`，命令中使用容器内路径。下次查询溯源时，将同一原始输入保留在相同路径。

<a id="rc2-architecture"></a>

## rc2 如何完成分型

```mermaid
flowchart TD
  A["FASTA / FASTQ 中的一条记录"] --> B["NTv3 650M 正反链编码与均值汇总"]
  B --> C["1536 维 float32 特征"]
  C --> D{"第一层 RF 概率 ≥ 0.5？"}
  D -->|否| E["最终未分型，21 项概率为 NA"]
  D -->|是| F["第二层多输出 RF 给出 21 项概率"]
  F --> G{"有标签达到 ct 或 u05 阈值？"}
  G -->|是| H["输出一个或多个候选标签"]
  G -->|否| I["最终未分型，保留有效概率"]
```

编码器对原始碱基位置的最后一层表示取均值，再平均正向和反向互补序列的表示。第一层以 0.5 为门控阈值。第二层是多输出随机森林。默认 `ct` 的 21 个逐类阈值来自训练集的折外预测。`u05` 对全部标签使用 0.5。两层都按大于等于阈值判定。[编码与 RF 合同](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/contract.json) · [输出合同](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/config/output_contract.json)

训练序列长度范围为 **200–10,000 bp**。在此前已用于版本比较的留出集上，200,095 条记录覆盖 9,236 个质粒组，`ct` 的 Micro-F1 / Macro-F1 为 **0.579 / 0.445**，`u05` 为 **0.521 / 0.351**。两种模式都只检出 **326 条 Inc18 参考阳性中的 1 条**，未检出不足以排除 Inc18。[逐类结果与模型卡](docs/MODEL_CARD.zh-CN.md#per-label)

## 安装与运行问题

- **模型核验失败。** 检查提示中的模型目录，在菜单 4 选用完整且已校验的模型，或恢复默认模型位置后重试菜单 2。
- **官方示例存在差异。** 保留打印出的结果目录和首个差异项。核对平台、软件版本和签名参考后，从已校验的包重新执行菜单 2。如果差异重现，保留两次运行的 ID。

- **模型访问。** Hugging Face 返回 401/403 时，检查当前账号是否已经取得官方模型访问权，并用该账号交互登录。Docker 的模型安装命令会在这一次容器会话中启用联网。[官方授权页](https://huggingface.co/InstaDeepAI/NTv3_650M_pre)
- **Conda CLI 模型下载中断或限流。** 可重新运行模型安装命令。匿名 API 配额耗尽时，将同一发行页的 `stage1.joblib` 和 `stage2.joblib.part-001` 至 `part-022` 下载到 `rf-parts`，从解压目录执行 `incfinder models install --model-dir ./models --parts-dir ./rf-parts --download-ntv3`。安装器会核对各分卷和两层完整 RF。[0.5.0rc2 模型分卷](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)
- **路径。** 每次 `predict` 都需要新的输出目录。Windows 使用较短的可写路径，Docker Desktop 将结果写入 Linux 数据卷后用 `docker cp` 取回。

[科研使用许可](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/NT_V3_650M_TSRF_SW/LICENSE) · [第三方声明](https://chrisjack007.github.io/IncFinder_showcase/notices.html)
