# IncFinder

[English](README.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [本版发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.20)

IncFinder 为 FASTA 或 FASTQ 中的每条记录预测候选质粒不相容群（Inc），并按输入顺序导出 CSV 和 Excel。本版为 **Conda 安装包**（`v0.5.0rc2-linux.20`，引擎 `0.5.0rc2.post21`，冻结模型 `0.5.0rc2`），适用于 Linux x86-64 上已有的 Conda 环境。

验收候选版时请使用交付的私有验收指南。下方下载步骤适用于正式签发的版本。

| 现在要做什么 | 打开哪一页 |
|---|---|
| 第一次使用 | [下载与校验](../../guides/v0.5.0rc2-linux.20/install.zh-CN.md) → [安装、自检与第一个示例](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md#setup) |
| 已经安装 | [重连并激活](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md#resume) |
| 已有结果 | [找到本次主表和工作簿](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md#read-results) · [核对历史结果](../../guides/v0.5.0rc2-linux.20/operating.zh-CN.md#history) |
| 设置运行资源 | [参数作用和单变量实测](../../guides/v0.5.0rc2-linux.20/operating.zh-CN.md#timings) |

[模型卡与适用范围](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.20/docs/MODEL_CARD.zh-CN.md) · [输出表说明](../../PACKAGE-TABLES.zh-CN.md) · [完整 CLI 参考](../../guides/v0.5.0rc2-linux.20/cli.md#cli-reference) · [版本与归档](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.zh-CN.md)

[安装到 Conda 环境](#conda-install) · [长序列加权分型](#weighted) · [历史版本与原生启动器](#native-archive) · [已知问题与勘误](../../errata/v0.5.0rc2-linux.20.zh-CN.md)

[中文 GPU 入门教程](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md) · [English GPU quickstart](../../guides/v0.5.0rc2-linux.20/quickstart.en.md) · [下载和安装](../../guides/v0.5.0rc2-linux.20/install.zh-CN.md)

## 本版内容

- 普通预测默认使用 CUDA；无可用 GPU 时提示并以非零码退出，显式 `--device cpu` 可重跑。
- 本安装包锁定 CUDA 12.9 运行时（V100 构建）。没有 NVIDIA 驱动的主机无法安装此包，需要另行准备 CPU 构建；`--device cpu` 用于有驱动的主机改用 CPU 计算。
- 新增可选的长序列全长加权分型：`incfinder predict --length-mode weighted`。200–10,000 bp 整条预测，更长记录连续拆分，短于 200 bp 跳过并保留原因。
- 两种模式共用 `sequence_results.csv`。加权明细在 `details/04_aggregation/`，可以用 `incfinder weighted-recompute` 复核。

加权主表的末三列分别显示未入选候选、全长未完成时的片段支持和原因。未完成或跳过时，全长命中数为 `NA`。用 `lineage --row` 按主表原始行号查询，离线页可展开片段。

已经装好，可直接[重连并核对构建](../../guides/v0.5.0rc2-linux.20/operating.zh-CN.md#switch)或[查看已有运行](../../guides/v0.5.0rc2-linux.20/operating.zh-CN.md#history)。

<a id="conda-install"></a>

## 首次安装

在空的 `IncFinder/` 中，任选[官方下载助手](../../guides/v0.5.0rc2-linux.20/install.zh-CN.md#auto)或[手动下载与校验](../../guides/v0.5.0rc2-linux.20/install.zh-CN.md#manual)，核对[本版附件](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/SHA256SUMS)。已按自动版说明校验过助手的用户，执行下面这条即可下载、验签和解压。手动版用户直接跳到安装。

`bash` 启动助手，`--output` 指定尚不存在的目录。若已经解压，请跳过。

<!-- step:conda-download needs:setup expect:signed Conda attachment SHA-256 -->

```bash
bash prepare-release.sh --output release
```

```text
Good "incfinder-release" signature …
Release directory: …/release
```

`setup` 从已核对的包安装到新环境 `env/`。默认 Python 3.12，追加 `--py311` 可用 3.11。

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
bash release/incfinder-0.5.0rc2.post21/tutorial.sh setup
```

```text
Installed 0.5.0rc2.post21 …
Ready: env/  tutorial.sh
```

接着按[快速入门](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md#setup)激活环境、授权并核验模型。模型单独下载。回到这里执行 `example`，它核对两条官方记录。

<!-- step:conda-example needs:conda-install expect:2/2 OK -->

```bash
bash tutorial.sh example
```

```text
2/2 OK
output/official/sequence_results.csv
```

`details/07_provenance/run_summary.json` 中的 `execution_status=PASS` 表示本次程序执行成功。评估模型表现还需独立参考数据。按原始记录阅读 [主表与字段说明](../../PACKAGE-TABLES.zh-CN.md#outputs)。

<a id="weighted"></a>

## 运行长序列加权分型

在同一终端运行。`inputs` 复制随包示例，不覆盖同名文件。

<!-- step:prepare-input needs:conda-example expect:input digest -->

```bash
bash tutorial.sh inputs
```

```text
inputs/02_lengths.fasta …
```

`predict` 读取 `--input` 指定的示例。`--model` 选择模型，`--device` 使用 GPU，`--length-mode weighted` 按原始记录汇总，`--output` 指定新目录。

<!-- step:weighted-run needs:prepare-input expect:length_mode weighted -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/native
```

```text
IncFinder 0.5.0rc2.post21
Run: …
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: … min … sec
…/output/native/sequence_results.csv
…/output/native/inc_predictions.xlsx
```

`weighted-recompute` 读取已保存的结果，`--output` 另存复核报告。参见[独立复算](../../guides/v0.5.0rc2-linux.20/practice.zh-CN.md)。

<!-- step:weighted-recompute needs:weighted-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute output/native \
  --output output/recomputed
```

```text
"status": "PASS"
"mismatches": []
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
