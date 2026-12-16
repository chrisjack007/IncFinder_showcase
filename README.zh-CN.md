# IncFinder

[English](README.md) · [下载安装包与签名](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21) · `v0.5.0rc2-linux.21` · `0.5.0rc2.post22`

IncFinder 从核酸序列预测质粒不相容群（Inc）标签。先用随包的四条记录练习，再换成自己的数据。下文的 `incfinder inputs`、`incfinder predict output` 和 `incfinder predict output check` 是小节标题。请复制代码块，预测命令是 `incfinder predict`。

[安装](#conda-install) · [预测](#weighted) · [指南](#native-archive)

<a id="0-安装"></a>
<a id="conda-install"></a>

## 0. 安装 IncFinder

推荐在 Linux 上用 **Git 克隆指定版本**，再由 IncFinder 脚本下载并解压签发包。安装软件后，一条命令即可下载 NT_V3 和两阶段随机森林模型，并完成自检。

本节使用 [Linux .21](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21)，对应 `incfinder 0.5.0rc2.post22`。已安装的用户可直接跳到[重新连接与自检](#incfinder-check)。

- **运行环境**　Linux x86-64、Bash、可用的 NVIDIA GPU、Conda、Python 3、curl、OpenSSH、tar、sha256sum 和 flock。没有 Git 可选 ZIP 方式。
- **磁盘空间**　两组模型合计约 **27.36 GB**。考虑下载缓存与组装文件，建议为模型预留 **60 GB**，软件环境和结果另计。

### 0.1 从 GitHub 获取 IncFinder

在准备存放软件的位置新建工作目录。已有同名目录时请另选位置。以下步骤都在新建的 `IncFinder/` 中执行，每一步成功后再继续。

<!-- step:workspace needs:setup expect:IncFinder/ -->

```bash
mkdir IncFinder && cd IncFinder
```

**方式 A　Git 克隆（推荐）**

Git 和 ZIP 两种方式只选一种。

<!-- step:clone needs:workspace expect:source/ -->

```bash
git clone \
  --branch v0.5.0rc2-linux.21 \
  --depth 1 \
  https://github.com/chrisjack007/IncFinder_showcase.git \
  source
```

克隆成功后，代码已放在 `source/`，无需解压。按标签克隆时可能出现 `detached HEAD`，表示当前检出的是指定版本。直接继续第 0.2 步。

<details>
<summary><strong>方式 B　下载并解压同一版本的 ZIP（没有 Git 时展开）</strong></summary>

在新建的 `IncFinder/` 内执行。已下载该标签的源码 ZIP 时，将它放在此处并命名为 `IncFinder.zip`，从解压命令开始。

<!-- step:zip-download needs:workspace expect:IncFinder.zip -->

```bash
curl --fail --location --show-error \
  --output IncFinder.zip \
  https://github.com/chrisjack007/IncFinder_showcase/archive/refs/tags/v0.5.0rc2-linux.21.zip
```

<!-- step:unzip needs:zip-download expect:source/ -->

```bash
python3 -m zipfile -e IncFinder.zip . &&
  mv -T IncFinder_showcase-0.5.0rc2-linux.21 source
```

此版本的 ZIP 解压后，目录名中没有版本号前的 `v`。上面的第二行把它改名为 `source/`，后续路径与 Git 克隆相同。ZIP 文件可留在原处。

</details>

### 0.2 下载、验签并解压安装包

两条路径都会得到 `source/`。请留在 `IncFinder/`，复制安装助手并核对 SHA-256。

<!-- step:helper needs:clone/unzip expect:prepare-release.sh: OK -->

```bash
cp source/docs/guides/v0.5.0rc2-linux.21/prepare-release.sh . &&
  printf '%s  %s\n' \
    57a69c2d46bab5b5155152ded555ea8c69c53678ea1e04167428143238073346 \
    prepare-release.sh | sha256sum --check -
```

看到以下返回后再继续。

```text
prepare-release.sh: OK
```

<!-- step:conda-download needs:helper expect:Release directory: -->

```bash
bash prepare-release.sh --output release
```

助手从 GitHub Releases 下载发行附件，核对签名和文件摘要，再自动解压 `.tar.gz`。以下为成功返回的末尾示例，最后一行显示你的实际路径。

```text
allowed_signers: OK
incfinder-0.5.0rc2.post22-conda-linux-64.tar.gz: OK
release.json: OK
Release directory: /home/user/IncFinder/release
```

如果传输中断，保留 `release.v0.5.0rc2-linux.21.partial/`，在原目录重试上面的命令。签名或摘要不匹配时请停止安装。

### 0.3 安装并激活

首次在线安装执行下方命令。已有完整模型和 Conda 缓存时，改用[缓存安装](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-linux.21/02_内置脚本.md#安装只选一种)。

<!-- step:conda-install needs:conda-download expect:Ready -->

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh setup
```

等到终端出现以下两行，说明安装完成。

```text
Ready: env/  inputs/  configs/  tutorial.sh
Next: source ./tutorial.sh
```

在当前 Bash 中加载 Conda 并激活 IncFinder。

<!-- step:activate needs:conda-install expect:incfinder 0.5.0rc2.post22 -->

```bash
source "$(conda info --base)/etc/profile.d/conda.sh" &&
  source ./tutorial.sh
```

预期返回

```text
incfinder 0.5.0rc2.post22
```

**下载模型前**，首次在线安装的工作目录如下。文件树只展开本节需要查看的位置。此时还没有 `models/`，`output/` 中尚无结果文件。

```text
IncFinder/
├── source/                      Git 克隆或 ZIP 解压得到的源码
├── prepare-release.sh           发行包下载与验签助手
├── release/
│   ├── release.json
│   └── incfinder-0.5.0rc2.post22/
├── env/                         本次安装的 Conda 环境
├── tutorial.sh                  此后使用的工作区脚本
├── configs/                     示例配置
├── inputs/
│   ├── 02_lengths.fasta
│   └── sample.fasta
├── output/                      尚无结果文件
└── run-records/                 尚无自检回执
```

### 0.4 下载 NT_V3 和两阶段随机森林模型

首次下载前，先确认 Hugging Face 账号可访问 [NT_V3 模型](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) 和[配套代码](https://huggingface.co/InstaDeepAI/ntv3_base_model)。未登录时，在激活后的环境中执行以下命令，按提示输入令牌。

<!-- step:login needs:activate expect:Hugging Face login -->

```bash
hf auth login
```

**一条命令下载两组模型。** 脚本先从 GitHub 下载两阶段随机森林（TwoStage-RandomForest），再从 Hugging Face 下载 NT_V3。进度中分别显示为 `RF` 和 `NTv3`。脚本会自动合并分片并校验文件。

<!-- step:models needs:activate expect:IncFinder self-check: PASS -->

```bash
bash ./tutorial.sh models
```

**下载进度示例**　以下按本版脚本的输出格式和文件大小生成，省略中间刷新行。网速与进度数值用于演示。

```text
任务 1/5  [✓] 检查已有文件 | [>] 传输 RF | [·] 传输 NTv3 | [·] 组装并校验 | [·] 写入并最终核验
Transfer: 33,554,432 B/s, resumed from 0 B
stage1.joblib  文件 268435456/1883287385 B  总传输 268435456/27355546503 B (1.0%)  续传起点=0  本次下载=268435456 B  复用=0 B
…
任务 2/5  [✓] 检查已有文件 | [✓] 传输 RF | [>] 传输 NTv3 | [·] 组装并校验 | [·] 写入并最终核验
model.safetensors  文件 536870912/2607356620 B  总传输 25284992077/27355546503 B (92.4%)  续传起点=0  本次下载=25284992077 B  复用=0 B
…
任务 3/5  [✓] 检查已有文件 | [✓] 传输 RF | [✓] 传输 NTv3 | [>] 组装并校验 | [·] 写入并最终核验
任务 4/5  [✓] 检查已有文件 | [✓] 传输 RF | [✓] 传输 NTv3 | [✓] 组装并校验 | [>] 写入并最终核验
任务 5/5  [✓] 检查已有文件 | [✓] 传输 RF | [✓] 传输 NTv3 | [✓] 组装并校验 | [✓] 写入并最终核验
```

`Transfer` 显示网速，`文件` 显示当前文件的已收字节数和总字节数，`总传输` 显示整体进度。达到 100% 后，等待脚本组装、校验并写入模型。

**支持断点续传。** 网络中断时保留原工作目录和隐藏的 `.incfinder-model-…/`。回到同一个 `IncFinder/`，重新激活后再次运行 `bash ./tutorial.sh models`。

<details>
<summary>怎样确认断点续传已生效？</summary>

服务器支持续传且文件校验信息一致时，`续传起点` 显示已保存的字节数。下方是一次续传的示例。

```text
Transfer: 33,554,432 B/s, resumed from 268435456 B
stage1.joblib  文件 335544320/1883287385 B  总传输 335544320/27355546503 B (1.2%)  续传起点=268435456  本次下载=67108864 B  复用=268435456 B
```

这个示例从 256 MiB 处继续，本次又下载了 64 MiB。若远端文件或校验信息发生变化，脚本可能重新下载受影响的文件。

</details>

首次完整下载且没有命中缓存时，末尾预期如下。GPU 型号以本机为准。

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 27.36 GB
Reused: 0 B
Model integrity: PASS
IncFinder self-check: PASS
```

### 0.5 下载完成后的文件树

与下载前相比，新增了 `models/`、隐藏的下载缓存目录和一份自检回执。下图按首次在线安装展示，`ntv3/` 只列出部分文件。

```text
IncFinder/
├── source/
├── prepare-release.sh
├── release/
│   ├── release.json
│   └── incfinder-0.5.0rc2.post22/
├── env/
├── tutorial.sh
├── configs/
├── inputs/
│   ├── 02_lengths.fasta
│   └── sample.fasta
├── models/                      新增，存放校验通过的模型
│   ├── rf/
│   │   ├── stage1.joblib        第一阶段随机森林
│   │   └── stage2.joblib        第二阶段随机森林，分片已合并
│   └── ntv3/
│       ├── model.safetensors    NT_V3 权重
│       ├── config.json
│       ├── tokenizer_config.json
│       └── …
├── .incfinder-model-…/          新增，下载缓存与组装目录
├── output/                      尚无结果文件
└── run-records/
    └── self-check-*.json        新增，每次成功自检各一份
```

缓存安装使用 `cache-paths.txt` 指向的已有模型目录，工作目录中可能没有 `models/`。

<a id="incfinder-check"></a>

### 0.6 重新连接与自检

刚完成 `models` 且末尾两项均为 `PASS`，可以直接进入第 1 步。已有模型或希望再次确认安装时，使用下面的自检命令。

**重新连接后**，先回到含 `env/` 和 `tutorial.sh` 的原 `IncFinder/` 目录，再激活。当前终端已激活可跳过此步。

<!-- step:reconnect needs:conda-install expect:incfinder 0.5.0rc2.post22 -->

```bash
source "$(conda info --base)/etc/profile.d/conda.sh" &&
  source ./tutorial.sh
```

**检查当前版本、模型和 GPU**

`check` 不下载模型，也不会发起预测。

<!-- step:check needs:activate/reconnect expect:IncFinder self-check: PASS -->

```bash
incfinder version &&
  bash ./tutorial.sh check
```

以下是 Tesla V100 环境已有完整模型时的返回示例。交互终端可能多显示一行校验提示。

```text
incfinder 0.5.0rc2.post22
GPU: Tesla V100-SXM2-16GB
Downloaded: 0 B
Reused: 27.36 GB
Model integrity: PASS
IncFinder self-check: PASS
```

| 返回信息 | 如何判断 |
|---|---|
| `incfinder 0.5.0rc2.post22` | 当前终端调用的是本节安装的版本 |
| `GPU` | 显示实际分配的显卡，型号可以与示例不同 |
| `Downloaded: 0 B` 和 `Reused: 27.36 GB` | 已有完整模型，本次检查无需重新下载 |
| `Model integrity: PASS` | 模型文件通过完整性校验 |
| `IncFinder self-check: PASS` | IncFinder 自检通过 |

版本相符、最后两项均为 **PASS** 后，进入 **1. incfinder inputs**。任一项失败时，先核对当前工作目录、GPU 和模型文件。

## 1. incfinder inputs

<!-- step:prepare-input needs:models/check expect:02_lengths.fasta -->

```bash
ls -1 inputs/
```

```text
02_lengths.fasta
sample.fasta
```

`02_lengths.fasta` 是本次四条记录练习。`sample.fasta` 用于 `direct` 练习。自己的文件放在 `inputs/` 下，多个文件可按[批次](docs/guides/v0.5.0rc2-linux.21/04_批量处理.md)分目录。

<a id="weighted"></a>

## 2. incfinder predict

选择未占用的输出目录。已有 `output/001` 时，换一个目录名，并同步修改第 3、4 步的路径。只想查看已有结果时从第 3 步开始。

<!-- step:weighted-run needs:prepare-input expect:Records: 4    Completed: 2    Incomplete: 1    Skipped: 1 -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/001
```

下面是四条公开练习记录在 Python 3.11 下的一次交互终端回显。每次新计算的 `Run` 编号都不同，用时也会变化。请保存自己看到的完整编号。

```text
IncFinder 0.5.0rc2.post22
Run: b134ed80-ac76-4dc3-ac2b-c1b9a574865c
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: 3 min 4 sec
Result files: 0 -> 31
output/001/sequence_results.csv
output/001/inc_predictions.xlsx
```

两条完成记录中含一条重复记录。另一条不完整，一条太短而跳过。`PASS` 表示程序执行成功，预测准确性需要独立评价。

## 3. incfinder predict output

先列出结果目录，再列出 `scoring/` 中的四张表。下面的命令只读文件名。

<!-- step:list-output needs:weighted-run expect:sequence_results.csv -->

```bash
LC_ALL=C ls -1p output/001/
LC_ALL=C ls -1 output/001/scoring/
```

```text
details/
inc_predictions.xlsx
scoring/
sequence_results.csv
inc_label_predictions.csv
inc_results.csv
layer1_decisions.csv
layer2_probabilities.csv
```

前四行是顶层内容，后四行是 `scoring/` 中的文件。主表 `sequence_results.csv` 每条输入占一行。工作簿的 `Sequence_results` 对应该表。`scoring/` 收录四张评分表，`details/` 保存过程与来源。31 是该次结果目录内递归统计的文件数。

## 4. incfinder predict output check

这是只读核对步骤。在刚激活的环境里运行下面的代码。若更换了输出目录，请同步改第一行的路径。

<!-- step:read-run needs:list-output expect:CSV 4 x 42 -->

```bash
python -I -B - output/001 <<'PY'
import csv, json, sys
from collections import Counter
from pathlib import Path
root = Path(sys.argv[1])
meta = json.loads((root / "details/07_provenance/run_summary.json").read_bytes())
with (root / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = csv.DictReader(f)
    counts = Counter(row["status"] for row in rows)
    print("Run", meta["run_id"])
    print("CSV", sum(counts.values()), "x", len(rows.fieldnames))
    print(dict(counts))
PY
```

```text
Run b134ed80-ac76-4dc3-ac2b-c1b9a574865c
CSV 4 x 42
{'predicted': 1, 'skipped_below_minimum': 1, 'incomplete': 1, 'predicted_duplicate': 1}
```

将完整编号与第 2 步的终端回显比对。主表有 4 条记录、42 列，以下四种状态各一次。查看[原生命令](docs/guides/v0.5.0rc2-linux.21/01_原生命令.md)核对工作簿、覆盖记录和其他模式。

| status | 含义 |
|---|---|
| `predicted` | 已完成 |
| `predicted_duplicate` | 复用代表记录 |
| `incomplete` | 缺少完整结果 |
| `skipped_below_minimum` | 未达到最短长度 |

<a id="native-archive"></a>

### 完整指南

- [01 · 原生命令](docs/guides/v0.5.0rc2-linux.21/01_原生命令.md)
- [02 · 安装、模型和激活](docs/guides/v0.5.0rc2-linux.21/02_内置脚本.md)
- [03 · 结果与追溯](docs/guides/v0.5.0rc2-linux.21/03_结果与追溯.md)
- [04 · 多文件批次](docs/guides/v0.5.0rc2-linux.21/04_批量处理.md)
- [06 · 过程字段附录](docs/guides/v0.5.0rc2-linux.21/06_details追溯附录.md)
- [CLI](docs/guides/v0.5.0rc2-linux.21/cli.md#cli-reference)

Linux x86-64 · Python 3.11 / 3.12 · V4

`execution_status=PASS` 表示运行成功。请用 `details/07_provenance/run_summary.json` 对照 `sequence_results.csv`。[字段字典](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.21/docs/PACKAGE-TABLES.zh-CN.md#outputs)
