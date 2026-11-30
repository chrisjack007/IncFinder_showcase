# 原生 Linux 首次使用 IncFinder

[选择其他平台](README.zh-CN.md) · [English](linux.en.md)

本教程适用于原生 Linux x86-64。推荐安装版 **v0.5.0rc2-dist.1** 内置 **0.5.0rc2** 引擎，使用 CPU。你会先运行随包的两条官方 FASTA 记录，再分析两条练习 FASTQ 记录，并在终端看到两次各自生成的结果。

**首次下载模型需要本人授权。** 先用同一个 Hugging Face 账号打开两个模型仓库，在网页上申请访问，确认两处均已获准，再准备有读取权限的个人令牌。安装时如出现官方登录提示，在原来的 Bash 窗口输入令牌并按 Enter，输入的字符不会显示。模型已完整缓存并通过校验时可直接使用。 [NTv3 权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [访问令牌](https://huggingface.co/docs/hub/security-tokens)

**磁盘和网络。** 模型约 27.36 GB，模型所在磁盘建议至少留 60 GB，另给软件和运行环境留出空间。共享服务器还需检查个人磁盘配额。首次安装要能访问 GitHub 发行附件和 Hugging Face。宿主需有 Bash、curl、GNU coreutils、sed、tar 和支持签名验证的 OpenSSH 客户端。启动器会准备运行引擎用的 Python 环境。

Linux 的**家目录**是系统分配给当前账号的个人目录。Bash 会把系统设置的 `$HOME` 展开成这个目录，建议沿用原值。例如账号 `lin` 的家目录通常是 `/home/lin`。下面把下载文件放入 `"$HOME/IncFinder"`，在这个例子里就是 `/home/lin/IncFinder`。从任意目录打开 Bash，在**同一个窗口**按顺序复制六个 Bash 代码块。每步成功后再继续。终端实录摘录可重复核对的行，实际完整路径会随你的账号和每次运行而变。

## 1. 首次准备

在刚打开的 Bash 中核对系统、工具和可用空间。命令里的 `tool` 由 Bash 逐项设为需要检查的工具名，例如 `curl`。检查通过后创建下载目录。

```bash
(
  set -e
  uname -sm
  test "$(uname -sm)" = 'Linux x86_64'
  for tool in curl sha256sum ssh-keygen tar sed tee mktemp; do
    command -v "$tool" >/dev/null || { printf '缺少工具：%s\n' "$tool"; exit 1; }
  done
  mkdir -p "$HOME/IncFinder"
  df -h "$HOME/IncFinder"
  printf '平台和工具检查通过。\n'
)
```

```text
$ uname -sm
Linux x86_64
$ printf '平台和工具检查通过。\n'
平台和工具检查通过。
```

第一行应为 `Linux x86_64`，最后应看到“平台和工具检查通过”。查看 `df` 输出的可用空间一列，在共享服务器上同时确认个人配额。

## 2. 下载并校验启动器

在同一 Bash 中下载此发行版的 Linux 启动器。命令在下载目录中先写入 `incfinder-start.download`，按发布清单中的固定 SHA-256 校验，再将通过校验的可执行文件命名为 `incfinder-start`。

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

`incfinder-start.download: OK` 表示下载字节与本版启动器一致。现在可以直接用它在家目录下的完整路径启动。 [发行校验清单](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS) · [Linux 启动器](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64)

## 3. 安装并运行官方 FASTA 示例

在同一 Bash 中执行 `install`。启动器准备软件、核验模型，然后分析随包的 `sample.fasta`。Bash 变量 `demo_log` 由这组命令自动设置，指向刚创建的官方示例日志，例如 `/home/lin/IncFinder/official.a1B2c3`。`tee` 边显示边记录标准输出，登录仍在当前终端完成。

```bash
demo_log=$(mktemp "$HOME/IncFinder/official.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
)
```

```text
$ "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · linux · CPU · ct
```

看到 `Official example verified: 2/2 · linux · CPU · ct` 才算官方示例通过。两条 `test_frag` 记录已与签名参考核对。首次下载模型时保留窗口，等这条核验消息出现。

## 4. 查看刚生成的官方结果

启动器默认把结果放在 `"$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/"`，例如 `/home/lin/IncFinder/results/v0.5.0rc2-dist.1/linux/`。每次运行都在这里新建自己的子目录。把下面整块复制到同一窗口，它定义并调用 `show_results`。函数的第一个参数 `$1` 是调用时交给它的日志，本步就是 `demo_log`。局部变量 `csv` 和 `excel` 由函数从本次日志的 `CSV:`、`Excel:` 行自动赋值。

```bash
show_results() {
  local csv excel
  csv=$(sed -n 's/^CSV: //p' "$1")
  excel=$(sed -n 's/^Excel: //p' "$1")
  if [[ ! -s "$csv" || ! -s "$excel" ]]; then
    printf '本次运行还没有可读取的 CSV 和 Excel。\n' >&2
    return 1
  fi
  printf 'CSV: %s\nExcel: %s\n' "$csv" "$excel"
  cat -- "$csv"
}
show_results "$demo_log"
```

```text
$ show_results "$demo_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
```

终端先显示可直接打开的 CSV 和 Excel 完整路径，然后显示 CSV 的表头及两行原文。`Header` 是记录名，`Result` 是本次判定。第一条为 `IncFIA;IncFIB;IncFII`，第二条为 `Inc Unclassified`。Excel 保存在刚打印的 `inc_predictions.xlsx`。

## 5. 下载并校验练习 FASTQ

继续在同一 Bash 中执行。练习文件是四行一条记录的 FASTQ，由命令直接保存为 `"$HOME/IncFinder/own-reads.fastq"`，再与教程发布的 SHA-256 比较。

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

`own-reads.fastq: OK` 表示练习文件与发布原件逐字节一致。下一步直接读取这个文件。 [练习 FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq)

## 6. 分析练习文件并查看新结果

在同一 Bash 中执行 `run`。这次由命令把另一份新日志的路径赋给 `practice_log`，例如 `/home/lin/IncFinder/practice.d4E5f6`。分析成功后调用第 4 步定义的 `show_results`，自动读取这次练习的 CSV 和 Excel 路径并显示 CSV。

```bash
practice_log=$(mktemp "$HOME/IncFinder/practice.XXXXXX") && (
  set -o pipefail
  "$HOME/IncFinder/incfinder-start" run \
    "$HOME/IncFinder/own-reads.fastq" | tee "$practice_log"
) && show_results "$practice_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" run \
  "$HOME/IncFinder/own-reads.fastq" | tee "$practice_log"
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
$ show_results "$practice_log"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
```

两条记录应按输入顺序出现，先是 `read-z`，再是 `read-a`。终端中这次的 CSV 和 Excel 位于新的运行子目录。`Scientific_status` 为 `RESEARCH_PREVIEW`。以后查看这次练习时，使用这一组输出路径。

## 自定义配置与排错

- **结果位置和阈值。** 上面的流程使用默认结果目录与逐类阈值 `ct`。日后需要保存不同的结果位置、线程数或阈值时，在 Bash 运行 `"$HOME/IncFinder/incfinder-start"`，选本机，再进入主菜单的 `4 配置`。结果目录是选项 9，已有官方模型目录是选项 10。
- **下载或授权中断。** 启动器或练习摘要校验失败时，重新执行对应下载步骤。首次模型下载出现 401 或 403 时，检查两个仓库是否均已授权，确认令牌属于同一个账号，然后重跑第 3 步。连接中断后保留原缓存重试。
- **找不到结果。** 先看运行命令是否成功，以及终端是否确实打印了 `CSV:` 和 `Excel:`。若关闭过 Bash，重新打开后按顺序执行即可生成并查看新结果。 [结果字段说明](../../../README.zh-CN.md#sample-results)
