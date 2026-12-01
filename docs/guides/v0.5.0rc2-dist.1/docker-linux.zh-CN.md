<a id="dockerlinux-宿主首次使用-incfinder"></a>
<a id="bookmark-420953212f5c0eba"></a>

# Docker（Linux 宿主）首次使用 IncFinder

[选择其他平台](README.zh-CN.md) · [English](docker-linux.en.md)

推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。你会先运行两条官方 FASTA 记录，再分析两条练习 FASTQ 记录，两次都能直接在终端看到各自的 CSV 和 Excel 工作表。

**首次下载模型需要本人授权。** 先登录 Hugging Face，用同一账号在两个模型仓库申请访问。确认两处都获准后，准备有读取权限的个人令牌。安装时若出现官方登录提示，在当前终端输入令牌。已有完整模型缓存时，启动器会校验并复用。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [个人访问令牌](https://huggingface.co/docs/hub/security-tokens)

**磁盘与网络。** 模型约 27.36 GB，模型所在磁盘建议至少留出 60 GB，另给软件和运行环境留出空间。共享主机还需检查个人配额。首次安装需要访问 GitHub 发行附件和 Hugging Face。还要检查 Docker 引擎的数据盘和存储配额。

在 Linux x86-64 宿主使用 Bash。当前账号需要有权在本机 Docker Engine 中运行 Linux/amd64 容器。先启动引擎，宿主需具备 curl、GNU coreutils、sed、tar 和支持签名验证的 OpenSSH 客户端。 [安装 Docker Engine](https://docs.docker.com/engine/install/)

**家目录**是 Linux 为当前账号分配的个人目录。Bash 会把系统设置的 `$HOME` 展开为家目录，建议沿用原值。例如账号 `lin` 的家目录通常是 `/home/lin`，下载目录 `"$HOME/IncFinder"` 就是 `/home/lin/IncFinder`。从宿主机**任意目录**打开 Bash，在同一窗口按顺序复制六个 Bash 代码块。每步成功后再继续。终端实录摘出便于核对的行，完整路径会随账号和每次运行而变。

<a id="1-首次准备"></a>
<a id="bookmark-f8c5f10a155fb2db"></a>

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

<a id="2-下载并校验启动器"></a>
<a id="bookmark-8740e2a3f149f29d"></a>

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

<a id="3-安装并运行官方-fasta-示例"></a>
<a id="bookmark-211c2002ffb54293"></a>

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

<a id="4-查看本次-csv-和-excel"></a>
<a id="bookmark-89e881f2779b1f79"></a>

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

<a id="5-下载并校验练习-fastq"></a>
<a id="bookmark-35c2accaadcb354c"></a>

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

<a id="6-分析练习文件并查看新结果"></a>
<a id="bookmark-43aeafdd02f05d5f"></a>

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

<a id="重新打开工作簿设置与排错"></a>
<a id="bookmark-7dd85cedf3d137b9"></a>

## 重新打开工作簿、设置与排错

在装有表格软件的 Linux 桌面，可以用 `xdg-open "$(sed -n 's/^Excel: //p' "$practice_log")"` 打开本次练习的完整工作簿。同一条命令中改用 `"$demo_log"` 即可打开官方示例的工作簿。没有桌面表格软件时，第 4 步也能直接读取实际单元格。

以后如要分析自己的 FASTA、FASTQ 或 gzip 压缩文件，可在同一窗口运行 `"$HOME/IncFinder/incfinder-start" --docker`，选择菜单 3。菜单 4 可更改结果目录或默认的 `ct` 阈值等设置。

文件摘要不符时重新执行对应下载步骤。模型下载出现 HTTP 401 或 403 时，核对两个仓库的访问许可和令牌读取权限，再执行第 3 步。无法连接 Docker 时，先启动本机 Linux 容器引擎，再执行第 1 步。找不到本次结果路径时，先查看上一条运行命令的错误，修复后重跑该步。 [结果字段说明](../../../README.zh-CN.md#sample-results)
