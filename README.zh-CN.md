# IncFinder

[English](README.md) · **简体中文**

IncFinder 为 FASTA 或 FASTQ 中的每条序列预测候选质粒不相容群（Inc）标签，按输入顺序将结果写入 CSV 和 Excel。以下示例使用原生 Linux x86-64、正式启动器 `v0.5.0rc2-dist.1` 和引擎 `0.5.0rc2`。

<a id="release-history"></a>
<a id="rc2-architecture"></a>

**科研预览版** · [模型卡与性能](docs/MODEL_CARD.zh-CN.md) · [标签来源](provenance/README.zh-CN.md) · [结果表说明](docs/PACKAGE-TABLES.zh-CN.md) · [历史版本与复现](docs/history/README.zh-CN.md) · [科研使用许可](NT_V3_650M_TSRF_SW/LICENSE)

<a id="快速开始"></a>
<a id="首次运行"></a>
<a id="rc2-workflow"></a>
<a id="linux"></a>
<a id="手动安装与运行"></a>
<a id="安装前准备"></a>
<a id="从下载到查看结果"></a>

<!-- platform-guides -->

<a id="platform-guides"></a>

<a id="route-zh-CN-linux-launcher"></a><a id="guide-zh-CN-linux-原生-linux-首次使用-incfinder"></a><a id="guide-zh-CN-linux-bookmark-4ad40329668c4b11"></a><a id="guide-zh-CN-linux-原生-linux-扩展教程"></a><a id="guide-zh-CN-linux-bookmark-3d832b5333855192"></a><a id="guide-zh-CN-linux-first-install"></a><a id="guide-zh-CN-linux-使用官方启动器首次运行"></a><a id="guide-zh-CN-linux-bookmark-0ad72148bb1e71d6"></a><a id="guide-zh-CN-linux-1-确认平台和下载位置"></a><a id="guide-zh-CN-linux-bookmark-d00a725371c14ffe"></a><a id="guide-zh-CN-linux-2-下载并校验-linux-启动器"></a><a id="guide-zh-CN-linux-bookmark-c37ea77bd0e01659"></a><a id="guide-zh-CN-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-linux-4-看本次官方-csv-的表头和前几行"></a><a id="guide-zh-CN-linux-bookmark-17a35386d96ceb27"></a><a id="first-install"></a>

## 下载并安装

在原生 Linux x86-64 上打开 Bash，进入你有写权限的目录。先将正式启动器下载到当前目录，保存为 `incfinder-start`。

```bash
curl -fL \
  --output incfinder-start \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64
```

把练习文件也下载到当前目录。

```bash
curl -fL \
  --output own-reads.fastq \
  https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq
```

校验启动器。看到 `incfinder-start: OK` 后继续。

```bash
echo '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8  incfinder-start' | sha256sum --check
```

给启动器添加执行权限。

```bash
chmod +x incfinder-start
```

首次下载模型时，先用同一 Hugging Face 账号取得权重和模型代码的读取权限，在官方登录提示中使用该账号的读取令牌。模型约 27.36 GB，首次准备建议模型盘至少留出 60 GB，另给运行包和结果留出空间。已有完整且校验通过的模型目录可以复用。 [模型权重](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [模型代码](https://huggingface.co/InstaDeepAI/ntv3_base_model)

安装并运行随包的官方 FASTA 示例。

```bash
./incfinder-start install
```

两条记录均通过签发参考校验时，终端会显示

```text
Official example verified: 2/2
```

<a id="sample-results"></a>

## 用练习 FASTQ 查看本次结果

显示刚下载的两个文件在本机的完整路径。

```bash
realpath -- incfinder-start own-reads.fastq
```

校验练习 FASTQ。看到 `own-reads.fastq: OK` 后继续。

```bash
echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | sha256sum --check
```

查看第一条完整记录。

```bash
head -n 4 -- own-reads.fastq
```

下面摘录第一条记录。`@read-z` 是记录名，第二行是序列，第三行 `+` 是分隔行，第四行的质量字符与碱基一一对应。这里用 `…` 省略了两条长行的后半部分。

```text
@read-z
TGGGCGTGTCGCGTGCGCAA…
+
IIIIIIIIIIIIIIIIIIII…
```

分析练习文件。`tee` 同时把终端输出写入当前目录的 `practice.log`。

```bash
./incfinder-start run own-reads.fastq 2>&1 | tee practice.log
```

从这次日志中读出 CSV 和 Excel 的完整路径。默认结果根目录为 `~/IncFinder/results/v0.5.0rc2-dist.1/linux/`，其中 `~` 表示当前用户的主目录。每次运行都会创建独立子目录。

```bash
grep -E '^(CSV|Excel): ' practice.log
```

用日志里的 CSV 路径预览表头和两条记录。

```bash
head -n 3 -- "$(sed -n 's/^CSV: //p' practice.log)"
```

```text
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
```

`Header` 是输入记录名。`Result` 是这一条记录的候选 Inc 标签，多项用分号分隔。按输入顺序，`read-z` 得到 `Inc Unclassified`，`read-a` 得到 `IncFIA;IncFIB;IncFII`。打开本次日志中 `Excel:` 后的工作簿，`Inc_result` 工作表中可以核对这两条记录的名称和判定。

[下载原始练习 FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq) · [下载对应的实测结果 CSV](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/screenshots/examples/own-fastq/inc_results.csv)

<a id="route-zh-CN-linux-launcher-daily"></a><a id="guide-zh-CN-linux-single-file"></a><a id="guide-zh-CN-linux-已经安装分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-e77e45459769daaa"></a><a id="guide-zh-CN-linux-已安装官方启动器分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-91aab3f6d58596e2"></a><a id="guide-zh-CN-linux-1-把练习-fastq-放到输入目录"></a><a id="guide-zh-CN-linux-bookmark-84c650e7691c5072"></a><a id="guide-zh-CN-linux-2-用一条-run-命令分析单文件"></a><a id="guide-zh-CN-linux-bookmark-86d01c2f301058bf"></a><a id="guide-zh-CN-linux-3-预览刚才的个人-csv"></a><a id="guide-zh-CN-linux-bookmark-657c97867019bca3"></a><a id="guide-zh-CN-linux-3-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-87017501b14a7167"></a><a id="guide-zh-CN-linux-4-用带空格的真实文件练习双引号和-tab-补全"></a><a id="guide-zh-CN-linux-bookmark-b65d23d73ed322d4"></a><a id="guide-zh-CN-linux-用已安装的启动器分析文件"></a><a id="guide-zh-CN-linux-bookmark-52c47d92067ccbbd"></a><a id="guide-zh-CN-linux-batch-files"></a><a id="guide-zh-CN-linux-可选分析一个目录中的多个文件"></a><a id="guide-zh-CN-linux-bookmark-f1b1f4d6afa0fe3b"></a><a id="guide-zh-CN-linux-1-准备两个独立的输入"></a><a id="guide-zh-CN-linux-bookmark-d76ccc3a823e1e8a"></a><a id="guide-zh-CN-linux-2-逐个运行保留输入与结果的对应关系"></a><a id="guide-zh-CN-linux-bookmark-6d01b609a3ce64a6"></a><a id="single-file"></a>

## 分析自己的文件

小文件可用原文件名放在当前目录。大文件可留在原数据盘。下面以 `sample.fastq.gz` 为例。

**可选复现。** 要用相同的两条练习记录复现上一节，且当前目录尚无 `sample.fastq.gz` 时，可运行下面的命令生成它。已有自己的输入文件就跳过这一步。

```bash
(set -C; gzip -c -- own-reads.fastq > sample.fastq.gz)
```

定位输入，将完整路径保存到 `sample`。若文件在其他磁盘，把引号内的文件名换成该文件的实际完整路径，保留引号。

```bash
sample=$(realpath -e -- "sample.fastq.gz")
```

确认选中的是预期文件。

```bash
printf '%s\n' "$sample"
```

检查 gzip 完整性。成功时没有输出。

```bash
gzip -t -- "$sample"
```

直接查看解压后的前四行。

```bash
gzip -cd -- "$sample" | head -n 4
```

保留路径两侧的引号。把这次运行输出写入独立的 `sample.log`。

```bash
./incfinder-start run "$sample" 2>&1 | tee sample.log
```

查看这次 CSV 和 Excel 的路径。

```bash
grep -E '^(CSV|Excel): ' sample.log
```

预览这次 CSV 的表头和前两条记录。

```bash
head -n 3 -- "$(sed -n 's/^CSV: //p' sample.log)"
```

用练习文件压缩复现时，记录顺序和判定应与上一节的实测 CSV 相同。分析个人数据时，以 `sample.log` 指向的本次结果为准。

<a id="route-zh-CN-linux-conda"></a><a id="route-zh-CN-linux-conda-daily"></a><a id="guide-zh-CN-linux-conda-install"></a><a id="guide-zh-CN-linux-将-incfinder-安装到当前已激活的-conda-环境"></a><a id="guide-zh-CN-linux-bookmark-1c9cd99717f2f325"></a><a id="guide-zh-CN-linux-1-核对当前环境和空间"></a><a id="guide-zh-CN-linux-bookmark-c7af02ebbde00d55"></a><a id="guide-zh-CN-linux-2-下载签发补丁验签后解压"></a><a id="guide-zh-CN-linux-bookmark-d7ace136dd93992c"></a><a id="guide-zh-CN-linux-3-安装到当前环境在解压目录外调用"></a><a id="guide-zh-CN-linux-bookmark-8ed4b482d1342e6e"></a><a id="guide-zh-CN-linux-4-准备模型并检查依赖"></a><a id="guide-zh-CN-linux-bookmark-e069845f151010e9"></a><a id="guide-zh-CN-linux-5-运行刚下载的官方-fasta"></a><a id="guide-zh-CN-linux-bookmark-8ea715f3e97225b4"></a><a id="guide-zh-CN-linux-6-打开本次官方-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-b24bf10177005c6b"></a><a id="guide-zh-CN-linux-cli-single-file"></a><a id="guide-zh-CN-linux-已安装-conda-cli分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-56f753114ca1ddbe"></a><a id="guide-zh-CN-linux-1-确认使用当前环境里的命令"></a><a id="guide-zh-CN-linux-bookmark-ac5e057753f36efb"></a><a id="guide-zh-CN-linux-2-校验已有模型"></a><a id="guide-zh-CN-linux-bookmark-1f959b9178190ec0"></a><a id="guide-zh-CN-linux-7-准备个人输入目录和练习文件"></a><a id="guide-zh-CN-linux-bookmark-816d76d802520be1"></a><a id="guide-zh-CN-linux-3-选择练习文件或自己的输入"></a><a id="guide-zh-CN-linux-bookmark-39412882861e742f"></a><a id="guide-zh-CN-linux-8-分析练习-fastq"></a><a id="guide-zh-CN-linux-bookmark-899f9a6fc8357ee0"></a><a id="guide-zh-CN-linux-4-分析所选文件"></a><a id="guide-zh-CN-linux-bookmark-e3e3647729074727"></a><a id="guide-zh-CN-linux-9-查看本次练习结果"></a><a id="guide-zh-CN-linux-bookmark-1ec7f58f3001efd6"></a><a id="guide-zh-CN-linux-5-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-8e6dcb61fbbc8e3c"></a><a id="guide-zh-CN-linux-10-换成自己的文件文件名可以含空格"></a><a id="guide-zh-CN-linux-bookmark-75dcde318ccf5456"></a><a id="guide-zh-CN-linux-6-换成带空格的文件"></a><a id="guide-zh-CN-linux-bookmark-4e7f2034411de280"></a><a id="conda-install"></a>

## 使用已有的兼容 Conda 环境

原生 Linux 用户也可以在自己已激活、可写且依赖兼容的 Conda 环境里，验签并安装 `v0.5.0rc2-installer.2`，随后直接运行 `incfinder version` 和 `incfinder predict`。环境名由你决定。完整步骤包括签名校验、依赖版本、模型检查和一次示例预测。 [在已激活的环境中安装和使用 incfinder](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/linux.zh-CN.md#conda-install)

<a id="other-platforms"></a>

## 其他平台教程

- <a id="route-zh-CN-windows"></a><a id="guide-zh-CN-windows-windows-本机首次使用-incfinder"></a><a id="guide-zh-CN-windows-bookmark-1b405757e0f878c0"></a><a id="guide-zh-CN-windows-1-首次准备"></a><a id="guide-zh-CN-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-windows-bookmark-7dd85cedf3d137b9"></a><a id="windows"></a>[Windows](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/windows.zh-CN.md)
- <a id="route-zh-CN-docker-windows"></a><a id="guide-zh-CN-docker-windows-dockerwindows-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-windows-bookmark-e87877281bc60233"></a><a id="guide-zh-CN-docker-windows-1-首次准备"></a><a id="guide-zh-CN-docker-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-windows-bookmark-7dd85cedf3d137b9"></a><a id="docker"></a>[Windows 宿主 Docker](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-windows.zh-CN.md)
- <a id="route-zh-CN-docker-linux"></a><a id="guide-zh-CN-docker-linux-dockerlinux-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-linux-bookmark-420953212f5c0eba"></a><a id="guide-zh-CN-docker-linux-1-首次准备"></a><a id="guide-zh-CN-docker-linux-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-linux-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-linux-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-linux-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-linux-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-linux-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-linux-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-linux-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-linux-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-linux-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-linux-bookmark-7dd85cedf3d137b9"></a>[Linux 宿主 Docker](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-linux.zh-CN.md)

<!-- /platform-guides -->
