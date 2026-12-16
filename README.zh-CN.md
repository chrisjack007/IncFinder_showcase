# IncFinder

[English](README.md) · [下载安装包与签名](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21) · `v0.5.0rc2-linux.21` · `0.5.0rc2.post22`

IncFinder 从核酸序列预测质粒不相容群（Inc）标签。先用随包的四条记录练习，再换成自己的数据。下文的 `incfinder inputs`、`incfinder predict output` 和 `incfinder predict output check` 是小节标题。请复制代码块，预测命令是 `incfinder predict`。

[安装](#conda-install) · [预测](#weighted) · [指南](#native-archive)

<a id="conda-install"></a>

## 0. 安装

在 Linux x86-64 的空工作目录中用 Bash 操作。需要 Conda、Python 3、curl、OpenSSH、sha256sum、flock 和可用的 NVIDIA GPU。先核对下载助手的摘要。当前 Bash 需能执行 `conda activate`。若只能运行 `conda`，请先执行 `source "$(conda info --base)/etc/profile.d/conda.sh"` 初始化当前终端。

**重连时**，回到含 `env/` 和 `tutorial.sh` 的原工作目录，执行 `source ./tutorial.sh`，核对版本后直接看第 1 步或查看已有结果。

<!-- step:helper needs:setup expect:prepare-release.sh: OK -->

```bash
curl --fail --location --show-error \
  --output prepare-release.sh \
  https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/prepare-release.sh &&
  printf '%s  %s\n' \
    57a69c2d46bab5b5155152ded555ea8c69c53678ea1e04167428143238073346 \
    prepare-release.sh | sha256sum --check -
```

看到 `prepare-release.sh: OK` 后依次执行。每步成功再继续。签名核验通过后才会展开安装包。

<!-- step:conda-download needs:helper expect:Release directory: -->

```bash
bash prepare-release.sh --output release
```

看到 `Release directory` 和本工作区的 `release/` 完整路径后，按下方命令安装。已有完整缓存时，请在这一步改用[缓存安装](docs/guides/v0.5.0rc2-linux.21/02_内置脚本.md)，两种方式只选一种。

<!-- step:conda-install needs:conda-download expect:Ready -->

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh setup
```

出现下面两行后，执行激活命令。

```text
Ready: env/  inputs/  configs/  tutorial.sh
Next: source ./tutorial.sh
```

<!-- step:activate needs:conda-install expect:incfinder 0.5.0rc2.post22 -->

```bash
source ./tutorial.sh
```

看到 `incfinder 0.5.0rc2.post22` 后，按模型是否就绪选择一条命令。**没有模型时**，先确认模型访问权限并登录 Hugging Face，再下载并自检。

<!-- step:models needs:activate expect:IncFinder self-check: PASS -->

```bash
bash ./tutorial.sh models
```

**已有模型时**，直接自检。

<!-- step:check needs:activate expect:IncFinder self-check PASS -->

```bash
bash ./tutorial.sh check
```

两种方式都应看到以下两行。任一项未通过时先检查安装和模型。

```text
Model integrity: PASS
IncFinder self-check: PASS
```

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
