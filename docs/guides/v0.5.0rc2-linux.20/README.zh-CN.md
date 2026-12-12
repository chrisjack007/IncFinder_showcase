# IncFinder

[English](README.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [本版发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.20)

IncFinder 为 FASTA 或 FASTQ 中的每条记录预测候选质粒不相容群（Inc），并按输入顺序导出 CSV 和 Excel。本版为 **Conda 安装包**（`v0.5.0rc2-linux.20`，引擎 `0.5.0rc2.post21`，冻结模型 `0.5.0rc2`），适用于 Linux x86-64 上已有的 Conda 环境。

[模型卡与适用范围](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.20/docs/MODEL_CARD.zh-CN.md) · [输出表说明](../../PACKAGE-TABLES.zh-CN.md) · [完整 CLI 参考](../../guides/v0.5.0rc2-linux.20/cli.md#cli-reference) · [版本与归档](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.zh-CN.md)

[安装到 Conda 环境](#conda-install) · [长序列加权分型](#weighted) · [历史版本与原生启动器](#native-archive) · [已知问题与勘误](../../errata/v0.5.0rc2-linux.20.zh-CN.md)

[中文 GPU 入门教程](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md) · [English GPU quickstart](../../guides/v0.5.0rc2-linux.20/quickstart.en.md) · [安装到新建或已有的 Conda 环境](../../guides/v0.5.0rc2-linux.20/install.zh-CN.md)

## 从本地安装包安装与核验

验收候选版时，解压收到的本地安装包，在解压目录内打开终端。公开下载和签名验证步骤适用于已签发的版本。

<!-- step:local-install needs:setup expect:engine version in both prefixes -->

```bash
export PYTHONNOUSERSITE=1
unset PYTHONPATH
conda create \
  --name incfinder-5s-311 \
  --file environments/linux-64-py311.lock
conda activate incfinder-5s-311
bash install.sh --check
bash install.sh
incfinder version

conda create \
  --name incfinder-5s-312 \
  --file environments/linux-64.lock
conda activate incfinder-5s-312
bash install.sh --check
bash install.sh
incfinder version
```

两套环境都应显示 `incfinder 0.5.0rc2.post21`。环境名如已占用，请分别改用新名称。核对安装包和模型目录，分开保留两套输出和运行记录。

加权模式恢复后保留成功行。失败片段的判定为 `NA`，受影响的原记录及其重复记录标为 `incomplete`。部分失败时，NPZ 配套元数据的 `failed_rows` 从 0 开始标记失败行，缺失判定在浮点数组中记为 NaN。正常未通过门控的行仍是有效结果。回放时核对实际 CUDA 精度。缺少该字段的旧 GPU 结果仍可读取，不能据此确认精确回放。

## 本版内容

- 普通预测默认使用 CUDA；无可用 GPU 时提示并以非零码退出，显式 `--device cpu` 可重跑。
- 本安装包锁定 CUDA 12.9 运行时（V100 构建）。没有 NVIDIA 驱动的主机无法安装此包，需要另行准备 CPU 构建；`--device cpu` 用于有驱动的主机改用 CPU 计算。
- 新增可选的长序列全长加权分型：`incfinder predict --length-mode weighted`。200–10,000 bp 整条预测，更长记录连续拆分，短于 200 bp 跳过并保留原因。
- 新增 `sequence_results.csv`、`fragment_scores.tsv` 和 `aggregation.json`；`incfinder weighted-recompute` 可从封存产物重放本包的加权计算。

加权主表的末三列分别显示未入选候选、全长未完成时的片段支持和原因。未完成或跳过时，全长命中数为 `NA`。用 `lineage --row` 按主表原始行号查询，离线页可展开片段。

<a id="conda-install"></a>

## 安装到兼容的 Conda 环境

本节供正式签发后使用。未签发的候选版请按上文从本地安装包开始。

准备 Bash、curl、OpenSSH（支持 `ssh-keygen -Y`）、tar 和 sha256sum。新建下载目录，从本标签下载签名的 Conda 安装包并核对摘要与签名。

<!-- step:conda-download needs:setup expect:signed Conda attachment SHA-256 -->

```bash
set -e
set -o pipefail
tutorial_lang=zh-CN
work_dir=$(mktemp -d "${TMPDIR:-/tmp}/incfinder-${tutorial_lang}.XXXXXXXX")
prefix="$work_dir/env"
run_dir="$work_dir/results"
mkdir "$work_dir/downloads" "$run_dir"
cd "$work_dir/downloads"
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20
for file in allowed_signers SHA256SUMS SHA256SUMS.sig release.json \
    incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz; do
  curl --fail --location --show-error --retry 3 --retry-delay 2 --connect-timeout 15 \
    --output "$file" "$release/$file"
done
sha256sum --check SHA256SUMS
ssh-keygen -Y verify -f allowed_signers -I incfinder-release \
  -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
```

清单列出三个文件；`sha256sum --check` 必须三项均为 `OK`，验签必须退出 0。

解压后按 Python 版本选择包内锁文件。下方命令用 `environments/linux-64.lock` 安装 Python 3.12。如需 Python 3.11，把同一行的文件名改为 `environments/linux-64-py311.lock`。`install.sh --check` 先做只读兼容检查，`install.sh` 再安装引擎。

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
tar -xzf incfinder-0.5.0rc2.post21-conda-linux-64.tar.gz &&
  cd "incfinder-0.5.0rc2.post21" &&
  conda create --yes --prefix "$prefix" \
    --file environments/linux-64.lock &&
  conda activate "$prefix" &&
  bash install.sh --check &&
  bash install.sh &&
  command -v incfinder &&
  incfinder version
```

每种语言各用独立的全新前缀。克隆旧环境只算替代检查，不算首次安装通过。`incfinder` 必须解析到本次前缀内。

模型不随安装包分发。按安装提示在获准的 Hugging Face 账号下下载 27.36 GB 权重，或把 `INCFINDER_MODEL_DIR` 指向完整缓存。

<!-- step:conda-example needs:conda-install expect:2/2 OK -->

```bash
export INCFINDER_MODEL_DIR=${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models}
incfinder example --model-dir "$INCFINDER_MODEL_DIR" --output "$run_dir/official" \
  --device cuda | tee "$run_dir/example.json"
python3 share/incfinder-launcher/tools/verify_gpu_example.py \
  --result "$run_dir/official" \
  --summary "$run_dir/example.json" \
  --release-json "$work_dir/downloads/release.json"
```

`incfinder example` 打印 Run 摘要，结果写在刚传入的 `--output` 目录；不要在摘要里找输出路径。随包脚本把本次 `run_summary.json`、`probabilities.npz`（含 Stage 2 缺失掩码）和 `inc_label_predictions.csv` 与包内冻结的 Linux `ct` 数组 `raw_cpu.json` 逐项比较；有差异时指出字段并非零退出，只有退出 0 且输出 `2/2 OK` 才算通过。原始序列可直接预测。单次运行的 `execution_status=PASS` 表示计算完成，`scientific_equivalence=NOT_ESTABLISHED` 表示与历史参考的等价性尚未确立。正式交付以本版的两次独立运行验收为准。预测性能需单独评估。[当前输出字段与三种判定示例](../../PACKAGE-TABLES.zh-CN.md#outputs)。

<a id="weighted"></a>

## 运行长序列加权分型

同一入口加 `--length-mode weighted` 即启用按原序列长度分流。示例输入是包内官方 FASTA；结果目录会新增 `sequence_results.csv`、`fragment_scores.tsv` 和 `aggregation.json`。

<!-- step:weighted-run needs:conda-install expect:length_mode weighted -->

```bash
incfinder predict "examples/sample.fasta" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cpu
```

用只读封存产物重放本包的计算。独立逐类核验见入门教程末节。`mismatches` 为空且 `status` 为 `PASS` 才算通过。

<!-- step:weighted-recompute needs:weighted-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

长度规则：短于 200 bp 跳过并保留原因；200–10,000 bp（含端点）整条预测；更长记录从起点连续拆分。末尾剩 1–199 bp 时，先将前一个完整片段拆成两半，再将全部余段追加到后半段。更早的片段保留原坐标。例如 `10,001 → 5,000 + 5,001`。余段恰好 200 bp 时独立成段。去重对象是同向、规范化后完全相同的**整条原序列**；不同坐标上的相同片段各自保留权重。任一必需片段不可评分，原记录及其重复记录均为 `incomplete/NA`；片段正常评分但未过门控不属于不可评分。

## 读取和复算历史结果

从 `incfinder results inspect saved` 开始，将 `saved` 替换为原结果目录。`results verify` 校验来源，`report` 按历史列另存工作簿，`results recompute` 复核已保存的结果。换机后可用 `--input-file` 指定原文件副本。原输入丢失时，只有主动选择 `--restricted` 才能根据完整内部材料复算，回执会标明“外部来源未核验”。详见[命令参考](../../guides/v0.5.0rc2-linux.20/cli.md)。

## 维护入口

安装包和仓库均提供[拆分与加权规则](../../sequence-splitting.md#zh-cn)和[输出字段说明](../../PACKAGE-TABLES.zh-CN.md#outputs)。在对应版本的源码仓库中，打开 [`distribution/IncFinder_Test.md`](https://github.com/chrisjack007/IncFinder_showcase/blob/d5c107360cccbd63762f9365491c31995b7ee234/distribution/IncFinder_Test.md#where-to-start)，从 `Where to start` 一节定位代码与 Linux 测试。发布前按 [`distribution/RELEASE.md`](https://github.com/chrisjack007/IncFinder_showcase/blob/d5c107360cccbd63762f9365491c31995b7ee234/distribution/RELEASE.md) 核验。

<a id="native-archive"></a>

## 历史版本与原生启动器

本版没有原生启动器附件。最后一个带原生启动器的版本是 [`v0.5.0rc2-linux.4`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)：

- [linux.4 启动器安装指南](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/docs/guides/v0.5.0rc2-linux.4/README.zh-CN.md)
- [linux.4 发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)
- [全部版本索引与归档](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.zh-CN.md)

## 历史版本

早期的多平台发行版为 [`v0.5.0rc2-dist.1`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1)。[按版本查看安装说明、签发附件及旧版文档](https://chrisjack007.github.io/IncFinder_showcase/docs/history/README.zh-CN.md)。

- <a id="route-zh-CN-linux-launcher"></a>[dist.1 · Linux 首次安装](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--first-install)
- <a id="guide-zh-CN-linux-原生-linux-首次使用-incfinder"></a><a id="guide-zh-CN-linux-bookmark-4ad40329668c4b11"></a><a id="guide-zh-CN-linux-原生-linux-扩展教程"></a><a id="guide-zh-CN-linux-bookmark-3d832b5333855192"></a><a id="guide-zh-CN-linux-first-install"></a><a id="guide-zh-CN-linux-使用官方启动器首次运行"></a><a id="guide-zh-CN-linux-bookmark-0ad72148bb1e71d6"></a><a id="guide-zh-CN-linux-1-确认平台和下载位置"></a><a id="guide-zh-CN-linux-bookmark-d00a725371c14ffe"></a><a id="guide-zh-CN-linux-2-下载并校验-linux-启动器"></a><a id="guide-zh-CN-linux-bookmark-c37ea77bd0e01659"></a><a id="guide-zh-CN-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-linux-4-看本次官方-csv-的表头和前几行"></a><a id="guide-zh-CN-linux-bookmark-17a35386d96ceb27"></a><a id="guide-zh-CN-linux-single-file"></a><a id="guide-zh-CN-linux-已经安装分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-e77e45459769daaa"></a><a id="guide-zh-CN-linux-已安装官方启动器分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-91aab3f6d58596e2"></a><a id="guide-zh-CN-linux-1-把练习-fastq-放到输入目录"></a><a id="guide-zh-CN-linux-bookmark-84c650e7691c5072"></a><a id="guide-zh-CN-linux-2-用一条-run-命令分析单文件"></a><a id="guide-zh-CN-linux-bookmark-86d01c2f301058bf"></a><a id="guide-zh-CN-linux-3-预览刚才的个人-csv"></a><a id="guide-zh-CN-linux-bookmark-657c97867019bca3"></a><a id="guide-zh-CN-linux-3-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-87017501b14a7167"></a><a id="guide-zh-CN-linux-4-用带空格的真实文件练习双引号和-tab-补全"></a><a id="guide-zh-CN-linux-bookmark-b65d23d73ed322d4"></a><a id="guide-zh-CN-linux-用已安装的启动器分析文件"></a><a id="guide-zh-CN-linux-bookmark-52c47d92067ccbbd"></a><a id="guide-zh-CN-linux-batch-files"></a><a id="guide-zh-CN-linux-可选分析一个目录中的多个文件"></a><a id="guide-zh-CN-linux-bookmark-f1b1f4d6afa0fe3b"></a><a id="guide-zh-CN-linux-1-准备两个独立的输入"></a><a id="guide-zh-CN-linux-bookmark-d76ccc3a823e1e8a"></a><a id="guide-zh-CN-linux-2-逐个运行保留输入与结果的对应关系"></a><a id="guide-zh-CN-linux-bookmark-6d01b609a3ce64a6"></a><a id="guide-zh-CN-linux-conda-install"></a><a id="guide-zh-CN-linux-将-incfinder-安装到当前已激活的-conda-环境"></a><a id="guide-zh-CN-linux-bookmark-1c9cd99717f2f325"></a><a id="guide-zh-CN-linux-1-核对当前环境和空间"></a><a id="guide-zh-CN-linux-bookmark-c7af02ebbde00d55"></a><a id="guide-zh-CN-linux-2-下载签发补丁验签后解压"></a><a id="guide-zh-CN-linux-bookmark-d7ace136dd93992c"></a><a id="guide-zh-CN-linux-3-安装到当前环境在解压目录外调用"></a><a id="guide-zh-CN-linux-bookmark-8ed4b482d1342e6e"></a><a id="guide-zh-CN-linux-4-准备模型并检查依赖"></a><a id="guide-zh-CN-linux-bookmark-e069845f151010e9"></a><a id="guide-zh-CN-linux-5-运行刚下载的官方-fasta"></a><a id="guide-zh-CN-linux-bookmark-8ea715f3e97225b4"></a><a id="guide-zh-CN-linux-6-打开本次官方-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-b24bf10177005c6b"></a><a id="guide-zh-CN-linux-cli-single-file"></a><a id="guide-zh-CN-linux-已安装-conda-cli分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-56f753114ca1ddbe"></a><a id="guide-zh-CN-linux-1-确认使用当前环境里的命令"></a><a id="guide-zh-CN-linux-bookmark-ac5e057753f36efb"></a><a id="guide-zh-CN-linux-2-校验已有模型"></a><a id="guide-zh-CN-linux-bookmark-1f959b9178190ec0"></a><a id="guide-zh-CN-linux-7-准备个人输入目录和练习文件"></a><a id="guide-zh-CN-linux-bookmark-816d76d802520be1"></a><a id="guide-zh-CN-linux-3-选择练习文件或自己的输入"></a><a id="guide-zh-CN-linux-bookmark-39412882861e742f"></a><a id="guide-zh-CN-linux-8-分析练习-fastq"></a><a id="guide-zh-CN-linux-bookmark-899f9a6fc8357ee0"></a><a id="guide-zh-CN-linux-4-分析所选文件"></a><a id="guide-zh-CN-linux-bookmark-e3e3647729074727"></a><a id="guide-zh-CN-linux-9-查看本次练习结果"></a><a id="guide-zh-CN-linux-bookmark-1ec7f58f3001efd6"></a><a id="guide-zh-CN-linux-5-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-8e6dcb61fbbc8e3c"></a><a id="guide-zh-CN-linux-10-换成自己的文件文件名可以含空格"></a><a id="guide-zh-CN-linux-bookmark-75dcde318ccf5456"></a><a id="guide-zh-CN-linux-6-换成带空格的文件"></a><a id="guide-zh-CN-linux-bookmark-4e7f2034411de280"></a>[dist.1 · Linux 完整指南](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended)
- <a id="route-zh-CN-linux-launcher-daily"></a>[dist.1 · Linux 自有输入](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--single-file)
- <a id="route-zh-CN-linux-conda"></a>[dist.1 · Conda 安装](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--conda-install)
- <a id="route-zh-CN-linux-conda-daily"></a>[dist.1 · Conda CLI 自有输入](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--cli-single-file)
- <a id="route-zh-CN-windows"></a><a id="guide-zh-CN-windows-windows-本机首次使用-incfinder"></a><a id="guide-zh-CN-windows-bookmark-1b405757e0f878c0"></a><a id="guide-zh-CN-windows-1-首次准备"></a><a id="guide-zh-CN-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-windows-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#windows)
- <a id="route-zh-CN-docker-windows"></a><a id="guide-zh-CN-docker-windows-dockerwindows-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-windows-bookmark-e87877281bc60233"></a><a id="guide-zh-CN-docker-windows-1-首次准备"></a><a id="guide-zh-CN-docker-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-windows-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Windows Docker](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#docker-windows)
- <a id="route-zh-CN-docker-linux"></a><a id="guide-zh-CN-docker-linux-dockerlinux-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-linux-bookmark-420953212f5c0eba"></a><a id="guide-zh-CN-docker-linux-1-首次准备"></a><a id="guide-zh-CN-docker-linux-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-linux-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-linux-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-linux-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-linux-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-linux-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-linux-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-linux-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-linux-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-linux-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-linux-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Linux Docker](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#docker-linux)
- <a id="release-history"></a><a id="rc2-architecture"></a><a id="rc2-workflow"></a><a id="linux"></a><a id="first-install"></a><a id="sample-results"></a><a id="single-file"></a><a id="conda-install"></a><a id="other-platforms"></a><a id="windows"></a><a id="docker"></a><a id="快速开始"></a><a id="首次运行"></a><a id="手动安装与运行"></a><a id="安装前准备"></a><a id="从下载到查看结果"></a>[dist.1 · 首页](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#home)
