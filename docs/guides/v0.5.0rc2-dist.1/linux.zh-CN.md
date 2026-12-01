<a id="原生-linux-首次使用-incfinder"></a>
<a id="bookmark-4ad40329668c4b11"></a>

<a id="原生-linux-扩展教程"></a>
<a id="bookmark-3d832b5333855192"></a>

# 原生 Linux 扩展教程

[批量分析](#batch-files) · [安装到当前 Conda 环境](#conda-install) · [使用已安装的 CLI](#cli-single-file) · [其他平台](README.zh-CN.md) · [English](linux.en.md)

<a id="first-install"></a>
<a id="使用官方启动器首次运行"></a>
<a id="bookmark-0ad72148bb1e71d6"></a>
<a id="1-确认平台和下载位置"></a>
<a id="bookmark-d00a725371c14ffe"></a>
<a id="2-下载并校验-linux-启动器"></a>
<a id="bookmark-c37ea77bd0e01659"></a>
<a id="3-安装并运行官方-fasta-示例"></a>
<a id="bookmark-211c2002ffb54293"></a>
<a id="4-看本次官方-csv-的表头和前几行"></a>
<a id="bookmark-17a35386d96ceb27"></a>

## 使用官方启动器首次运行

[下载、安装并核验官方 FASTA](../../../README.zh-CN.md#first-install)

<a id="single-file"></a>
<a id="已经安装分析自己的文件"></a>
<a id="bookmark-e77e45459769daaa"></a>
<a id="已安装官方启动器分析自己的文件"></a>
<a id="bookmark-91aab3f6d58596e2"></a>
<a id="1-把练习-fastq-放到输入目录"></a>
<a id="bookmark-84c650e7691c5072"></a>
<a id="2-用一条-run-命令分析单文件"></a>
<a id="bookmark-86d01c2f301058bf"></a>
<a id="3-预览刚才的个人-csv"></a>
<a id="bookmark-657c97867019bca3"></a>
<a id="3-打开本次-csv-和-excel"></a>
<a id="bookmark-87017501b14a7167"></a>
<a id="4-用带空格的真实文件练习双引号和-tab-补全"></a>
<a id="bookmark-b65d23d73ed322d4"></a>

<a id="用已安装的启动器分析文件"></a>
<a id="bookmark-52c47d92067ccbbd"></a>

## 用已安装的启动器分析文件

[练习 FASTQ 和本次结果](../../../README.zh-CN.md#sample-results) · [分析自己的文件](../../../README.zh-CN.md#single-file)

<a id="batch-files"></a>

<a id="可选分析一个目录中的多个文件"></a>
<a id="bookmark-f1b1f4d6afa0fe3b"></a>

## 可选：分析一个目录中的多个文件

<a id="1-准备两个独立的输入"></a>
<a id="bookmark-d76ccc3a823e1e8a"></a>

### 1. 准备两个独立的输入

在首页示例保存启动器和练习 FASTQ 的目录打开 Bash。命令用 `mktemp -d` 新建演示目录，Bash 把它的完整路径赋给 `batch_dir`，例如 `/home/lin/IncFinder/batch-inputs.a1B2c3`。练习时沿用这个自动值。已有一批自己的文件时，可以跳过本步，直接将 `batch_dir` 设为实际目录，例如 `batch_dir='/data/lin/June reads'`。

```bash
launcher=$(realpath -- ./incfinder-start) && practice=$(realpath -- own-reads.fastq) &&
batch_dir=$(mktemp -d "$HOME/IncFinder/batch-inputs.XXXXXX") && (
  set -e
  cd "$batch_dir"
  cp -- "$practice" .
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

<a id="2-逐个运行保留输入与结果的对应关系"></a>
<a id="bookmark-6d01b609a3ce64a6"></a>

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
    if ! "$launcher" run "$file"; then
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
$ "$launcher" run "$file"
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

<a id="将-incfinder-安装到当前已激活的-conda-环境"></a>
<a id="bookmark-1c9cd99717f2f325"></a>

## 将 incfinder 安装到当前已激活的 Conda 环境

本章可以从新开的 Bash 独立开始。使用你已有的兼容环境，环境名由你决定。Linux 安装补丁 **v0.5.0rc2-installer.2** 安装引擎 **0.5.0rc2**。此次实测环境为 Python 3.12.15、NumPy 2.4.6、SciPy 1.17.1、scikit-learn 1.9.0、joblib 1.5.3、PyTorch 2.11.0 CPU、transformers 4.57.6、openpyxl 3.1.5。

**本人授权。** 首次下载时，用本人账号申请两个 Hugging Face 仓库的读取权限，在已激活环境运行 `hf auth login`，只在官方提示中输入令牌。已验模型缓存可直接复用。模型约 27.36 GB，首次准备建议模型所在磁盘至少有 60 GB 空间，另为软件和结果留出空间。 [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

<a id="1-核对当前环境和空间"></a>
<a id="bookmark-c7af02ebbde00d55"></a>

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

<a id="2-下载签发补丁验签后解压"></a>
<a id="bookmark-d7ace136dd93992c"></a>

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

<a id="3-安装到当前环境在解压目录外调用"></a>
<a id="bookmark-8ed4b482d1342e6e"></a>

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

<a id="4-准备模型并检查依赖"></a>
<a id="bookmark-e069845f151010e9"></a>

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

<a id="5-运行刚下载的官方-fasta"></a>
<a id="bookmark-8ea715f3e97225b4"></a>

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

<a id="6-打开本次官方-csv-和-excel"></a>
<a id="bookmark-b24bf10177005c6b"></a>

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

<a id="已安装-conda-cli分析自己的文件"></a>
<a id="bookmark-56f753114ca1ddbe"></a>

## 已安装 Conda CLI，分析自己的文件

从任意目录新开 Bash，按你平常的方式激活已安装 `incfinder` 的兼容 Conda 环境。Linux 为每个账号分配家目录，Bash 的 `$HOME` 由系统设置，例如账号 `lin` 的 `/home/lin`。Conda 激活后自动设置 `$CONDA_PREFIX`，例如 `/home/lin/miniforge3/envs/research-tools`。沿用自己的实际值。

<a id="1-确认使用当前环境里的命令"></a>
<a id="bookmark-ac5e057753f36efb"></a>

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

<a id="2-校验已有模型"></a>
<a id="bookmark-1f959b9178190ec0"></a>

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
<a id="bookmark-816d76d802520be1"></a>

<a id="3-选择练习文件或自己的输入"></a>
<a id="bookmark-39412882861e742f"></a>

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
<a id="bookmark-899f9a6fc8357ee0"></a>

<a id="4-分析所选文件"></a>
<a id="bookmark-e3e3647729074727"></a>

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
<a id="bookmark-1ec7f58f3001efd6"></a>

<a id="5-打开本次-csv-和-excel"></a>
<a id="bookmark-8e6dcb61fbbc8e3c"></a>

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
<a id="bookmark-75dcde318ccf5456"></a>

<a id="6-换成带空格的文件"></a>
<a id="bookmark-4e7f2034411de280"></a>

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
