# IncFinder

[English](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.6/README.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [本版发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.6)

IncFinder 为 FASTA 或 FASTQ 中的每条记录预测候选质粒不相容群（Inc），并按输入顺序导出 CSV 和 Excel。本指南适用于原生 Ubuntu 22.04.5 LTS、glibc 2.35、x86-64 CPU。分发版 `v0.5.0rc2-linux.6`，引擎 `0.5.0rc2.post7`，冻结模型 `0.5.0rc2`。

[模型卡与预测适用范围](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.6/docs/MODEL_CARD.zh-CN.md) · [输出表说明](../../PACKAGE-TABLES.zh-CN.md) · [许可](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.6/NT_V3_650M_TSRF_SW/LICENSE) · [完整 CLI 参考](../../guides/v0.5.0rc2-linux.6/cli.md#cli-reference)

[便携启动器](#native-launcher) · [安装到已有 Conda 环境](#native-conda) · [运行自己的文件](#native-input)

<a id="native-launcher"></a>

## 首次安装并运行官方示例

准备 Bash、curl、OpenSSH（支持 ssh-keygen -Y）、tar、sha256sum 和 flock。在 Bash 中新建下载目录，确认最后一行显示 `Linux x86_64`。启动器自带 CPU 软件运行时，无需先装 Conda。

<!-- step:launcher-platform needs:setup expect:Linux x86_64 -->

```bash
mkdir -p "$HOME/IncFinder/downloads" &&
  cd "$HOME/IncFinder/downloads" &&
  work=$(mktemp -d linux.XXXXXXXX) &&
  cd "$work" &&
  uname -sm
```

从同一标签下载[启动器](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.6/incfinder-start)、签名清单和公钥。最后两项检查应依次报告签名有效和 `incfinder-start: OK`。

<!-- step:launcher-download needs:launcher-platform expect:incfinder-start: OK -->

```bash
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.6
asset=incfinder-start
(
set -e
for file in allowed_signers SHA256SUMS SHA256SUMS.sig "$asset"; do
  curl --fail --location --show-error \
    --output "$file" \
    "$release/$file"
done
printf '%s\n' '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | sha256sum --check - &&
  ssh-keygen -Y verify \
    -f allowed_signers \
    -I incfinder-release \
    -n incfinder-release \
    -s SHA256SUMS.sig < SHA256SUMS &&
  awk -v asset="$asset" '$2 == asset { print; found++ } END { if (found != 1) exit 1 }' SHA256SUMS > selected.sha256 &&
  sha256sum --check selected.sha256
)
```

首次下载模型需要约 27.36 GB，模型盘请预留至少 60 GB，软件和结果另计。用同一 Hugging Face 账号申请[权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre)和[实现](https://huggingface.co/InstaDeepAI/ntv3_base_model)的读取权限，按安装提示在终端登录。已有完整模型时，首次启动前可将 `INCFINDER_MODEL_DIR` 设为其绝对路径。

<!-- step:launcher-example needs:launcher-download expect:Official example verified: 2/2 -->

```bash
chmod +x incfinder-start
./incfinder-start install
```

看到 `Official example verified: 2/2` 后，打开终端刚打印的 `CSV:` 或 `Excel:` 路径。官方 FASTA 记录 `test_frag_000000001` 和 `test_frag_000000002` 应按此顺序出现。

`2/2` 表示这两条记录通过签名示例参考的核对。启动器处理原始序列时使用 `--allow-encoder-drift`。在本次 `run_summary.json` 中，`execution_status=PASS` 表示计算完成，`status=RESEARCH_PREVIEW` 表示结果用于研究预览，`scientific_equivalence=NOT_ESTABLISHED` 表示新序列编码的科学等价性尚未确立。两条示例无法估计预测准确率。[当前输出字段与三种判定示例](../../PACKAGE-TABLES.zh-CN.md#outputs)。

<a id="native-input"></a>

## 分析 FASTQ 并打开本次结果

在启动器所在目录下载固定 FASTQ，核对它的 SHA-256。

<!-- step:practice-download needs:launcher-example expect:own-reads.fastq: OK -->

```bash
curl --fail --location \
  --output own-reads.fastq \
  https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/v0.5.0rc2-linux.6/docs/guides/v0.5.0rc2-linux.6/examples/own-reads.fastq
printf '%s\n' 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | sha256sum --check -
```

运行这份 FASTQ。使用自己的文件时，把 `own-reads.fastq` 换成带引号的实际路径。

<!-- step:practice-run needs:practice-download expect:inc_results.csv and inc_predictions.xlsx -->

```bash
set -o pipefail
./incfinder-start run own-reads.fastq 2>&1 | tee practice.log
grep -E '^(CSV|Excel): ' practice.log
head -n 3 -- "$(sed -n 's/^CSV: //p' practice.log)"
```

这份 FASTQ 的两行依次为 `read-z`（`Inc Unclassified`）和 `read-a`（`IncFIA;IncFIB;IncFII`）。Excel 的 `Inc_result` 工作表应与 CSV 一致。

<a id="native-conda"></a>

## 安装到已有的兼容 Conda 环境

先激活可写且已装好依赖的环境。完整依赖版本见安装包中的 `environments/linux-64.lock`。在空目录下载并验证[同一标签的 Conda 安装包](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.6/incfinder-0.5.0rc2.post7-conda-linux-64.tar.gz)。

<!-- step:conda-download needs:setup expect:signed Conda attachment SHA-256 -->

```bash
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.6
asset=incfinder-0.5.0rc2.post7-conda-linux-64.tar.gz
(
set -e
for file in allowed_signers SHA256SUMS SHA256SUMS.sig "$asset"; do
  curl --fail --location --show-error \
    --output "$file" \
    "$release/$file"
done
printf '%s\n' '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | sha256sum --check - &&
  ssh-keygen -Y verify \
    -f allowed_signers \
    -I incfinder-release \
    -n incfinder-release \
    -s SHA256SUMS.sig < SHA256SUMS &&
  awk -v asset="$asset" '$2 == asset { print; found++ } END { if (found != 1) exit 1 }' SHA256SUMS > selected.sha256 &&
  sha256sum --check selected.sha256
)
```

解包并安装。`command -v incfinder` 应在当前 `$CONDA_PREFIX/bin` 下，版本命令应显示 `0.5.0rc2.post7`。

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
tar -xzf "$asset"
bash incfinder-0.5.0rc2.post7/install.sh
command -v incfinder
incfinder version
```

先选择模型目录并执行校验。模型已完整且校验通过时，可直接运行下方示例。

<!-- step:conda-verify needs:conda-install expect:model SHA-256 -->

```bash
models="${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models/0.5.0rc2}"
incfinder models verify --model-dir "$models"
```

空目录或缺文件时，在当前环境按提示登录获准的 Hugging Face 账号，再下载并校验模型。

<!-- step:conda-models needs:conda-install expect:verified models -->

```bash
hf auth login
incfinder models install \
  --model-dir "$models" \
  --download-rf \
  --download-ntv3
incfinder models verify --model-dir "$models"
incfinder doctor --model-dir "$models"
```

用包内 FASTA 跑一次 CPU 预测。每次命令使用新的输出目录。CSV 和工作簿都保存在 `official` 中。

<!-- step:conda-predict needs:conda-verify/conda-models expect:inc_results.csv and inc_predictions.xlsx -->

```bash
run_dir=$(mktemp -d)
incfinder predict "incfinder-0.5.0rc2.post7/examples/sample.fasta" \
  --model-dir "$models" \
  --output "$run_dir/official" \
  --device cpu \
  --batch-size 1 \
  --threads 4 \
  --jobs 1 \
  --threshold-mode ct \
  --allow-encoder-drift
head -n 3 -- "$run_dir/official/inc_results.csv"
printf '%s\n' "$run_dir/official/inc_predictions.xlsx"
```

[环境检查、输入与批量运行](../../guides/v0.5.0rc2-linux.6/operating.zh-CN.md) · [科研结果、复现与中断恢复](../../guides/v0.5.0rc2-linux.6/research.md)

## 历史版本

使用已签发的 Linux.2 时，请查阅[该版本的中文指南](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.2/docs/guides/v0.5.0rc2-linux.2/README.zh-CN.md)。

最后一个多平台分发版为 [`v0.5.0rc2-dist.1`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1)。[按版本查看安装说明、签发附件及旧版文档](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.6/docs/history/README.zh-CN.md)。

- <a id="route-zh-CN-linux-launcher"></a>[dist.1 · Linux 首次安装](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--first-install)
- <a id="guide-zh-CN-linux-原生-linux-首次使用-incfinder"></a><a id="guide-zh-CN-linux-bookmark-4ad40329668c4b11"></a><a id="guide-zh-CN-linux-原生-linux-扩展教程"></a><a id="guide-zh-CN-linux-bookmark-3d832b5333855192"></a><a id="guide-zh-CN-linux-first-install"></a><a id="guide-zh-CN-linux-使用官方启动器首次运行"></a><a id="guide-zh-CN-linux-bookmark-0ad72148bb1e71d6"></a><a id="guide-zh-CN-linux-1-确认平台和下载位置"></a><a id="guide-zh-CN-linux-bookmark-d00a725371c14ffe"></a><a id="guide-zh-CN-linux-2-下载并校验-linux-启动器"></a><a id="guide-zh-CN-linux-bookmark-c37ea77bd0e01659"></a><a id="guide-zh-CN-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-linux-4-看本次官方-csv-的表头和前几行"></a><a id="guide-zh-CN-linux-bookmark-17a35386d96ceb27"></a><a id="guide-zh-CN-linux-single-file"></a><a id="guide-zh-CN-linux-已经安装分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-e77e45459769daaa"></a><a id="guide-zh-CN-linux-已安装官方启动器分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-91aab3f6d58596e2"></a><a id="guide-zh-CN-linux-1-把练习-fastq-放到输入目录"></a><a id="guide-zh-CN-linux-bookmark-84c650e7691c5072"></a><a id="guide-zh-CN-linux-2-用一条-run-命令分析单文件"></a><a id="guide-zh-CN-linux-bookmark-86d01c2f301058bf"></a><a id="guide-zh-CN-linux-3-预览刚才的个人-csv"></a><a id="guide-zh-CN-linux-bookmark-657c97867019bca3"></a><a id="guide-zh-CN-linux-3-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-87017501b14a7167"></a><a id="guide-zh-CN-linux-4-用带空格的真实文件练习双引号和-tab-补全"></a><a id="guide-zh-CN-linux-bookmark-b65d23d73ed322d4"></a><a id="guide-zh-CN-linux-用已安装的启动器分析文件"></a><a id="guide-zh-CN-linux-bookmark-52c47d92067ccbbd"></a><a id="guide-zh-CN-linux-batch-files"></a><a id="guide-zh-CN-linux-可选分析一个目录中的多个文件"></a><a id="guide-zh-CN-linux-bookmark-f1b1f4d6afa0fe3b"></a><a id="guide-zh-CN-linux-1-准备两个独立的输入"></a><a id="guide-zh-CN-linux-bookmark-d76ccc3a823e1e8a"></a><a id="guide-zh-CN-linux-2-逐个运行保留输入与结果的对应关系"></a><a id="guide-zh-CN-linux-bookmark-6d01b609a3ce64a6"></a><a id="guide-zh-CN-linux-conda-install"></a><a id="guide-zh-CN-linux-将-incfinder-安装到当前已激活的-conda-环境"></a><a id="guide-zh-CN-linux-bookmark-1c9cd99717f2f325"></a><a id="guide-zh-CN-linux-1-核对当前环境和空间"></a><a id="guide-zh-CN-linux-bookmark-c7af02ebbde00d55"></a><a id="guide-zh-CN-linux-2-下载签发补丁验签后解压"></a><a id="guide-zh-CN-linux-bookmark-d7ace136dd93992c"></a><a id="guide-zh-CN-linux-3-安装到当前环境在解压目录外调用"></a><a id="guide-zh-CN-linux-bookmark-8ed4b482d1342e6e"></a><a id="guide-zh-CN-linux-4-准备模型并检查依赖"></a><a id="guide-zh-CN-linux-bookmark-e069845f151010e9"></a><a id="guide-zh-CN-linux-5-运行刚下载的官方-fasta"></a><a id="guide-zh-CN-linux-bookmark-8ea715f3e97225b4"></a><a id="guide-zh-CN-linux-6-打开本次官方-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-b24bf10177005c6b"></a><a id="guide-zh-CN-linux-cli-single-file"></a><a id="guide-zh-CN-linux-已安装-conda-cli分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-56f753114ca1ddbe"></a><a id="guide-zh-CN-linux-1-确认使用当前环境里的命令"></a><a id="guide-zh-CN-linux-bookmark-ac5e057753f36efb"></a><a id="guide-zh-CN-linux-2-校验已有模型"></a><a id="guide-zh-CN-linux-bookmark-1f959b9178190ec0"></a><a id="guide-zh-CN-linux-7-准备个人输入目录和练习文件"></a><a id="guide-zh-CN-linux-bookmark-816d76d802520be1"></a><a id="guide-zh-CN-linux-3-选择练习文件或自己的输入"></a><a id="guide-zh-CN-linux-bookmark-39412882861e742f"></a><a id="guide-zh-CN-linux-8-分析练习-fastq"></a><a id="guide-zh-CN-linux-bookmark-899f9a6fc8357ee0"></a><a id="guide-zh-CN-linux-4-分析所选文件"></a><a id="guide-zh-CN-linux-bookmark-e3e3647729074727"></a><a id="guide-zh-CN-linux-9-查看本次练习结果"></a><a id="guide-zh-CN-linux-bookmark-1ec7f58f3001efd6"></a><a id="guide-zh-CN-linux-5-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-8e6dcb61fbbc8e3c"></a><a id="guide-zh-CN-linux-10-换成自己的文件文件名可以含空格"></a><a id="guide-zh-CN-linux-bookmark-75dcde318ccf5456"></a><a id="guide-zh-CN-linux-6-换成带空格的文件"></a><a id="guide-zh-CN-linux-bookmark-4e7f2034411de280"></a>[dist.1 · Linux 完整指南](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended)
- <a id="route-zh-CN-linux-launcher-daily"></a>[dist.1 · Linux 自有输入](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--single-file)
- <a id="route-zh-CN-linux-conda"></a>[dist.1 · Conda 安装](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--conda-install)
- <a id="route-zh-CN-linux-conda-daily"></a>[dist.1 · Conda CLI 自有输入](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--cli-single-file)
- <a id="route-zh-CN-windows"></a><a id="guide-zh-CN-windows-windows-本机首次使用-incfinder"></a><a id="guide-zh-CN-windows-bookmark-1b405757e0f878c0"></a><a id="guide-zh-CN-windows-1-首次准备"></a><a id="guide-zh-CN-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-windows-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#windows)
- <a id="route-zh-CN-docker-windows"></a><a id="guide-zh-CN-docker-windows-dockerwindows-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-windows-bookmark-e87877281bc60233"></a><a id="guide-zh-CN-docker-windows-1-首次准备"></a><a id="guide-zh-CN-docker-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-windows-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Windows Docker](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#docker-windows)
- <a id="route-zh-CN-docker-linux"></a><a id="guide-zh-CN-docker-linux-dockerlinux-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-linux-bookmark-420953212f5c0eba"></a><a id="guide-zh-CN-docker-linux-1-首次准备"></a><a id="guide-zh-CN-docker-linux-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-linux-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-linux-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-linux-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-linux-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-linux-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-linux-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-linux-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-linux-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-linux-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-linux-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Linux Docker](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#docker-linux)
- <a id="release-history"></a><a id="rc2-architecture"></a><a id="rc2-workflow"></a><a id="linux"></a><a id="first-install"></a><a id="sample-results"></a><a id="single-file"></a><a id="conda-install"></a><a id="other-platforms"></a><a id="windows"></a><a id="docker"></a><a id="快速开始"></a><a id="首次运行"></a><a id="手动安装与运行"></a><a id="安装前准备"></a><a id="从下载到查看结果"></a>[dist.1 · 首页](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#home)
