# 原生 Linux 首次使用 IncFinder

<!-- web-reader --> [在首页展开启动器教程](https://chrisjack007.github.io/IncFinder_showcase/?lang=zh-CN&view=start#route-zh-CN-linux-launcher) · [在首页展开当前 Conda 环境教程](https://chrisjack007.github.io/IncFinder_showcase/?lang=zh-CN&view=start#route-zh-CN-linux-conda) · [在首页展开启动器日常分析](https://chrisjack007.github.io/IncFinder_showcase/?lang=zh-CN&view=start#route-zh-CN-linux-launcher-daily) · [在首页展开 CLI 日常分析](https://chrisjack007.github.io/IncFinder_showcase/?lang=zh-CN&view=start#route-zh-CN-linux-conda-daily)

[首次使用官方启动器](#first-install) · [在已激活的 Conda 环境中安装 CLI](#conda-install) · [已安装启动器，分析自己的文件](#single-file) · [已安装 Conda CLI，分析自己的文件](#cli-single-file) · [用启动器批量分析](#batch-files) · [其他平台](README.zh-CN.md) · [English](linux.en.md)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。每章都可以从任意目录新开 Bash。按顺序复制本章的 Bash 代码块，每步成功后再继续。`text` 框是终端实录节选，其中的 `…` 省去了因账号和运行而变化的路径，实际终端会打印完整路径。

<a id="first-install"></a>

## 使用官方启动器首次运行

**先用本人账号取得模型访问权限。** 登录 Hugging Face，分别在两个模型页面申请访问。两处都获准后，准备同一账号有读取权限的个人令牌。稍后安装若出现官方登录提示，在当前 Bash 中输入令牌并按 Enter，输入时屏幕不会显示字符。模型已完整缓存并通过校验时可以复用。[NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [模型基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**先确认空间。** 模型约 27.36 GB，建议模型所在磁盘至少有 60 GB 可用空间，另给软件与运行结果留出空间。共享服务器还需确认个人配额。首次安装需要访问 GitHub 发行附件与 Hugging Face，并需要 Bash、curl、GNU coreutils、tar、sed 和支持签名验证的 OpenSSH 客户端。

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

<a id="single-file"></a>

<a id="已经安装分析自己的文件"></a>

## 已安装官方启动器，分析自己的文件

**本章可以从一个全新的 Bash 开始。** 家目录是 Linux 为当前账号分配的个人目录。Bash 把系统设置的 `$HOME` 展开为家目录，建议沿用原值。例如账号 `lin` 通常对应 `/home/lin`。已安装的启动器位于 `"$HOME/IncFinder/incfinder-start"`。建议把小型个人输入放在 `"$HOME/IncFinder/inputs/"`，例如 `/home/lin/IncFinder/inputs/`。以下步骤会创建本章自己的日志。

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

<a id="3-预览刚才的个人-csv"></a>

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

两种格式应先显示 `read-z`，再显示 `read-a`。在有表格软件的 Linux 桌面，也可以用 `xdg-open "$excel"` 打开同一工作簿。 [结果字段说明](../../../README.zh-CN.md#sample-results)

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

<a id="batch-files"></a>

## 可选：分析一个目录中的多个文件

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

<a id="conda-install"></a>

## 将 incfinder 安装到当前已激活的 Conda 环境

本章可以从新开的 Bash 独立开始。使用你已有的兼容环境，环境名由你决定。Linux 安装补丁 **v0.5.0rc2-installer.2** 安装引擎 **0.5.0rc2**。此次实测环境为 Python 3.12.15、NumPy 2.4.6、SciPy 1.17.1、scikit-learn 1.9.0、joblib 1.5.3、PyTorch 2.11.0 CPU、transformers 4.57.6、openpyxl 3.1.5。

**本人授权。** 首次下载时，用本人账号申请两个 Hugging Face 仓库的读取权限，在已激活环境运行 `hf auth login`，只在官方提示中输入令牌。已验模型缓存可直接复用。模型约 27.36 GB，首次准备建议模型所在磁盘至少有 60 GB 空间，另为软件和结果留出空间。 [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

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

[下次分析个人文件，直接从已安装 CLI 章节开始。](#cli-single-file)

<a id="cli-single-file"></a>

## 已安装 Conda CLI，分析自己的文件

从任意目录新开 Bash，按你平常的方式激活已安装 `incfinder` 的兼容 Conda 环境。Linux 为每个账号分配家目录，Bash 的 `$HOME` 由系统设置，例如账号 `lin` 的 `/home/lin`。Conda 激活后自动设置 `$CONDA_PREFIX`，例如 `/home/lin/miniforge3/envs/research-tools`。沿用自己的实际值。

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

看到顶层 `"status": "PASS"` 后再分析。若目录缺失或校验失败，回到[首次安装的模型准备步骤](#conda-install)核对自己安装时使用的目录。

<a id="7-准备个人输入目录和练习文件"></a>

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

<a id="8-分析练习-fastq"></a>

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

<a id="9-查看本次练习结果"></a>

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

<a id="10-换成自己的文件文件名可以含空格"></a>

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
