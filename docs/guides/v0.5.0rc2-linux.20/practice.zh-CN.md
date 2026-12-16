# IncFinder 进阶练习与独立复算

首次使用请先读[短教程](quickstart.zh-CN.md)。下列练习使用单独的空目录，保留研究复核所需的参数和原始输出。

本页供需要独立复算的用户查阅。日常使用到[找到本次主表和工作簿](quickstart.zh-CN.md#read-results)即可。未签发候选按单独交付的指南验收，跳过本页的公开下载、签名和渠道安装。已有结果请先[核对来源](operating.zh-CN.md#history)。

[English](practice.en.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21 / py_0`

在 Linux x86-64 上打开已初始化 Conda 的 Bash，使用兼容 CUDA 12.9 的 NVIDIA 驱动。准备好 `curl`、`ssh-keygen`、`sha256sum`、`tar`，历史原件复核还需要 Git。全程使用同一终端。下文的 `./inputs` 和 `./output` 都相对于本次工作目录。

## 1. 安装专用 Conda 环境

本步的下载、验签和公开渠道安装仅供签发后使用。未签发的本地候选请用随交接提供的专用验收指南。

从 Conda 的 base 开始，在源码仓库外选择空工作目录。默认使用 `~/IncFinder`。若已占用，可先设置 `export INCFINDER_WORK_DIR="$HOME/IncFinder-linux20"`，指向一个尚未使用的目录。只需安装程序时，见[一条 Conda 命令安装](install.zh-CN.md)。

完整练习需要正式包中的示例和工具。下面先下载并核对本版助手。`bash prepare-release.sh --output ./release` 将五件附件保存到当前目录下的 `release/`，校验 ED25519 签名和三个 SHA-256 后解压。

<!-- run:prepare -->

```bash
set -eo pipefail
work="${INCFINDER_WORK_DIR:-$HOME/IncFinder}"
mkdir -p "$work"
cd "$work"
test -z "$(ls -A)"
export INCFINDER_HOME="$PWD" INCFINDER_RUN_DIR="$PWD/run-records"
tag=v0.5.0rc2-linux.20
engine=0.5.0rc2.post21
curl -fsSLo prepare-release.sh \
  "https://chrisjack007.github.io/IncFinder_showcase/docs/guides/$tag/prepare-release.sh"
printf '%s  %s\n' 753c0d6631489964fdd75e95da3a22d7806d63ff43b4dad65e14593268771c81 prepare-release.sh | sha256sum --check -
bash prepare-release.sh --output ./release
export BUNDLE_ROOT="$PWD/release/incfinder-$engine"
guide="$BUNDLE_ROOT/docs/guides/$tag"
mkdir inputs
cp "$BUNDLE_ROOT/examples/sample.fasta" "$BUNDLE_ROOT/examples/sample.fastq" ./inputs/
cp -R "$guide/examples/tutorial/." ./inputs/
```

看到签名有效和三项 `OK` 后，创建专用的 Python 3.12 环境。固定 HTTPS 锁同时指定依赖和本版 Conda 内包。默认环境名为 `IncFinder`。若该名称已占用，请先用 `export INCFINDER_ENV_NAME=IncFinder20` 选择一个尚未使用的名称。

<!-- run:environment -->

```bash
env_name="${INCFINDER_ENV_NAME:-IncFinder}"
lock_url="https://chrisjack007.github.io/IncFinder_showcase/channels/$tag/linux-64.lock"
conda create \
  --name "$env_name" \
  --file "$lock_url" \
  --yes
conda activate "$env_name"
incfinder version
command -v python incfinder
bash prepare-release.sh --output ./release --verify-env "$CONDA_PREFIX"
```

如果用户目录中另装了 Python 包，激活环境后可在当前终端执行 `export PYTHONNOUSERSITE=1` 和 `unset PYTHONPATH`。预测和回放使用同一环境，避免用户目录中的 NumPy 覆盖锁定版本。

预期版本为 `incfinder 0.5.0rc2.post21`。两个可执行文件都应位于本次前缀。最后一行打印已安装内包的版本和 SHA-256，并与签名发行记录核对。重新打开 Bash 时，激活同一命名环境并返回本次工作目录。

## 2. 准备模型，检查 GPU

`NT_V3` 是这一套模型的命令行名称。NTv3 编码器生成序列特征，两阶段随机森林用这些特征计算一级分和类别支持分。`INCFINDER_MODEL_DIR` 指向同时包含 `ntv3/` 与 `rf/` 的实际目录。首次安装可选 `~/IncFinder/models`。现有模型根可预先设在 `INCFINDER_MODEL_DIR`。下面的命令保留已有设置，未设置时使用工作根下的 `models`。

<!-- run:model-root -->

```bash
export INCFINDER_MODEL_DIR="${INCFINDER_MODEL_DIR:-$PWD/models}"
```

首次下载受限模型时，先确认账户已取得读取权限，再在自己的终端登录。令牌在终端隐蔽输入。复用已核验模型时跳过这个登录块。

<!-- run:account -->

```bash
hf auth login
hf auth whoami
```

<!-- run:model-install -->

```bash
incfinder models install \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --download-rf \
  --download-ntv3
```

看终端的任务清单、文件名、已传字节、总字节和续传起点。保留同一目标目录与传输缓存，再次运行同一命令可以核对续传偏移。已有完整模型时，本次传输量可以为 `0 B`。若网络中断，记下当前文件与偏移。重启后可用新日志的续传起点和最终摘要核对恢复情况。

<!-- run:device -->

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"
python -c 'import torch; print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CUDA unavailable")'
```

设备检查会打印这台机器分配的 GPU 名称，GX2-117 的参考设备为 Tesla V100-SXM2-16GB。看到 `CUDA unavailable` 时，先检查当前环境和 GPU 分配再继续。

## 3. 用正式预测入口读官方 FASTA

`./inputs/sample.fasta` 来自第 1 节已验签的发行包。FASTA 每条记录以 `>` 开头，标题之后是序列，下一条从新的标题行开始。使用能区分记录的首个标识。FASTQ 每条记录含 `@` 标题、序列、`+` 和等长的质量串。一个文件可以包含多条记录。先做输入检查。

<!-- run:input-qc -->

```bash
incfinder input-qc ./inputs/sample.fasta
```

本例有两条记录，长度分别为 889、901 bp。先用 `direct` 完整读入这两条记录。原始序列可直接编码。发布方在版本报告中单列同版双跑结论、历史差异和性能评估范围。使用已核验的冻结特征有单独的身份核对路径。

<!-- run:official-direct -->

```bash
incfinder predict \
  --input ./inputs/sample.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode direct
```

省略 `--output` 时，命令会创建独立目录。把这次摘要中 `sequence_results.csv` 前面的目录部分复制到下面的提示处。第 6 节将继续使用该目录。

<!-- run:open-direct -->

```bash
read -r -p '粘贴本次主表所在目录，然后按回车 ' direct_run
ls "$direct_run/sequence_results.csv"
head -n 3 "$direct_run/sequence_results.csv"
```

## 4. 用同一输入比较 direct 和 weighted

换成 `weighted` 后，先按长度规划片段，再按原序列汇总。显式给出一个新目录，全套输出都会放入其中。若该目录已有结果，再次练习时改用新目录名或省略 `--output`。

<!-- run:official-weighted -->

```bash
incfinder predict \
  --input ./inputs/sample.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/official-weighted
```

| 输入和模式 | 结果表中一行的含义 | 本例怎样读 |
|---|---|---|
| 官方 FASTA，`direct` | `sequence_results.csv` 一行对应一条原始记录 | 两条输入各有一行，`length_mode` 为 `direct` |
| 同一 FASTA，`weighted` | `sequence_results.csv` 一行对应一条原始记录 | 两条记录各占一个片段，各自权重为 1 |
| `02_lengths.fasta`，`direct` | 超范围的记录触发长度检查 | 改用 `weighted` 可保留原记录并查看逐段结果 |
| 同一长度练习，`weighted` | 同时交付整条表和片段表 | `demo_10001` 在整条表占一行，在片段表占两行 |

在同一长度练习上先看 direct 的长度检查。

<!-- run:lengths-direct -->

```bash
if incfinder predict \
  --input ./inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode direct \
  --output ./output/lengths-direct; then
  echo 'Expected a direct-mode length error' >&2
  exit 1
else
  code=$?
  printf 'direct exit=%s\n' "$code"
  test "$code" -eq 2 && test ! -e ./output/lengths-direct
fi
```

再对同一文件运行 weighted。

<!-- run:lengths-weighted -->

```bash
export INCFINDER_RUN_DIR="$PWD/run-records"
incfinder predict \
  --input ./inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/lengths-weighted
```

默认允许片段长度为 200–10,000 bp。`full_length_weighted_v2` 遇到 1–199 bp 尾段时，先将前方最后一个完整片段拆半，再把尾段全部追加到后半段。此前的完整片段保留原坐标。恰好 200 bp 的尾段单独保留。[切分规范和边界示例](../../sequence-splitting.md)

下面给出已封存教学输入的参考值。`demo_10001` 的区间应为 `1–5000` 和 `5001–10001`。教学参考的整条一级分为 `0.50699889939399423`。只有第一段过片段门控，覆盖率为 `0.49995000499950004`。21 个支持分都有数值，整条调用为 `Inc_no_call`。请用本次生成的表核对这些读数。该输入还含过短、不完整和重复记录。

<details>
<summary>展开两段的独立数值核对</summary>

| 片段坐标（两端计入） | 长度 | 权重 | 一级分 |
|---|---:|---:|---:|
| 1–5000 | 5,000 | 5,000 / 10,001 | 0.51800000667572021 |
| 5001–10001 | 5,001 | 5,001 / 10,001 | 0.49599999189376831 |

一级分使用全部片段，逐类支持分只累加过片段门控的贡献。每个片段的权重分母都是原长 10,001。按以下步骤从本次封存矩阵独立计算，预期 21 个有限分数都与程序匹配，逐类绝对差不超过 `1e-7`。

`incfinder weighted-recompute` 是内置重放。包内 `share/incfinder-launcher/tools/aggregate_inc_scores.py` 单独实现上述算术。签收时提供生产时保存在结果目录外的 Run UUID 和清单 SHA-256。生成本次长度练习前，在工作根执行 `export INCFINDER_RUN_DIR="$PWD/run-records"`。这会把生产日志保存在结果目录外。运行结束后，从终端回显复制本次 UUID，按下面的提示粘贴。

<!-- run:verify-lengths -->

```bash
read -r -p '粘贴本次长度练习的 Run UUID，然后按回车 ' RUN_ID
journal="$INCFINDER_RUN_DIR/$RUN_ID/run.json"
MANIFEST_SHA256=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["publication"]["artifact_manifest_sha256"])' "$journal")
run=./output/lengths-weighted
tools_root="$CONDA_PREFIX/share/incfinder-launcher"
python "$tools_root/tools/aggregate_inc_scores.py" \
  --prepared "$run/details/01_input/prepared" \
  --fragment-run "$run" \
  --source-input ./inputs/02_lengths.fasta \
  --run-id "$RUN_ID" \
  --manifest-sha256 "$MANIFEST_SHA256" \
  --contract "$tools_root/config" \
  --compare "$run" \
  --output ./output/lengths-verified
```

读取本次运行的 `verification.json`，确认 `status=PASS`、`mismatches=[]`。`verification.tsv` 按原记录和类别列出软件值、独立值、差值和调用。下一次运行会产生自己的 UUID 与外部清单摘要。

</details>

## 5. 换成个人 FASTA、FASTQ 或目录

[单文件和目录的默认设备、输出与退出码](operating.zh-CN.md#input-modes) · [旧版清单脚本](operating.zh-CN.md#legacy-manifest)

回到 `~/IncFinder`。工作根中的 `./inputs/sample_A.fastq` 是相对路径，另一数据盘上的 `/data/project/inputs/sample_A.fastq` 是绝对路径，后者可整个替换成自己的文件路径。练习时先用包内文件。

<!-- run:practice-fastq -->

```bash
incfinder input-qc ./inputs/sample.fastq
incfinder predict \
  --input ./inputs/sample.fastq \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted
```

本次个人 FASTQ 省略了输出参数。终端将显示又一个新的 `Output` 目录。

目录输入仍使用同一个 `predict` 入口。例如，下面两次运行分别处理文件夹中的 FASTA 和 FASTQ。

<!-- run:folder-fasta -->

```bash
incfinder predict \
  --input ./inputs/batch-demo/fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/batch-fasta
```

<!-- run:folder-fastq -->

```bash
incfinder predict \
  --input ./inputs/batch-demo/fastq \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/batch-fastq
```

可用扩展名为 `.fa`、`.fasta`、`.fna`、`.fq`、`.fastq`，也可以加 `.gz`。程序按文件名字节顺序处理目录第一层的受支持文件，按编号建子目录。先打开批次根的 `runs.tsv`，再按该行列出的目录读单文件结果。`batch_summary.json` 汇总成功、跳过与失败。

同包的三记录练习在两条官方记录前放入一条 120 bp 短记录。下列命令打开本次结果，核对原顺序、短记录的 21 个 `NA` 和另外两条的逐类支持分。

<!-- run:mixed-three -->

```bash
incfinder predict \
  --input ./inputs/01_mixed.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/mixed-three
python - <<'PY'
import csv
from pathlib import Path
with Path("output/mixed-three/sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream))
if [r["record_id"] for r in rows] != ["short_120","test_frag_000000001","test_frag_000000002"]:
    raise SystemExit("mixed input order differs")
with Path("output/official-weighted/sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
    official = list(csv.DictReader(stream))
classes = list(rows[0])[list(rows[0]).index("predicted_labels")+1:list(rows[0]).index("unscoreable_reason")]
if len(classes) != 21 or rows[0]["status"] != "skipped_below_minimum" or any(rows[0][c] != "NA" for c in classes):
    raise SystemExit("short record differs")
if any([r[c] for c in classes] != [ref[c] for c in classes] or r["result"] != ref["result"] for r,ref in zip(rows[1:],official)):
    raise SystemExit("scored records differ from the current official table")
print("3/3 records retained; short record 21/21 NA")
PY
```

<!-- run:batch-tables -->

```bash
cat ./output/batch-fasta/runs.tsv ./output/batch-fastq/runs.tsv
cat ./output/batch-fasta/batch_summary.json ./output/batch-fastq/batch_summary.json
incfinder predict \
  --input ./inputs/batch-demo/fasta/02_all_short.fa \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/all-short
test ! -e ./output/all-short
```

两份练习目录各有一个可评分文件和一个全短文件。各自的批次表记录 `PASS=1`、`SKIPPED=1`、`FAIL=0`。单独传入全短文件时会打印跳过原因并以 0 退出。

## 6. 打开本次 CSV，读两行结果

<!-- run:open-whole -->

```bash
ls -1 ./output/official-weighted
head -n 3 ./output/official-weighted/sequence_results.csv
```

| 文件或子目录 | 用途 |
|---|---|
| `sequence_results.csv`、`inc_predictions.xlsx` | 按原始记录查看处理状态和命中结果。工作簿的首张表是 `Sequence_results` |
| `scoring/` | 四张 CSV。直接模式按原记录，加权模式按实际参评片段排列 |
| `details/01_input/prepared/`、`details/04_aggregation/fragment_scores.tsv` | 加权模式下查看片段坐标、长度、权重和对应原记录 |
| `details/02_features/`、`details/03_prediction/probabilities.npz` | 内部特征和原始概率数组 |
| `details/04_aggregation/aggregation.json`、`details/07_provenance/run_summary.json` | 切分方法、计数、运行编号和设备 |
| `details/05_report/`、`details/06_logs/`、`details/07_provenance/` | 报告环境、日志、封存清单与摘要 |

认准本次摘要中的主表路径。两种模式主表表头和列序相同。用 `length_mode` 区分模式。直接模式下，片段信息、加权分数及最后三列为 `NA`，逐类原始概率和判定保存在 `scoring/`。

加权模式下，`details/07_provenance/run_summary.json` 的 `weighted.counts` 将原始记录分为已完成（`predicted_records`）、未完成（`incomplete`）和跳过（`skipped_below_minimum`）。三者之和等于 `record_count`。`duplicates` 已包含在内。统计已完成记录中的命中比例时，只用已完成记录作分母，包括零命中。分母为零时比例记为 `NA`。摘要顶层的 `fragment_count` 统计实际处理的片段。独立评价时，未知参考不能计作阴性。

下表用于对照封存的官方教学输入。请打开刚生成的 `sequence_results.csv` 读取本次精确数值。两种模式各有自己的 UUID，分别记录在当前输出目录的 `details/07_provenance/run_summary.json` 中。

| 原记录 | 长度（bp） | 整条一级分 | 覆盖率 | 一级门控 | 整条调用 |
|---|---:|---:|---:|---:|---|
| `test_frag_000000001` | 889 | 0.51599997282028198 | 1 | 1 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 | 0.34599998593330383 | 0 | 0 | `Inc Unclassified` |

两条原记录各有一个片段。第一条有 21 个有限支持分，其中 3 个达到各自阈值。第二条完成了一级评分，未过门控，21 个二级支持分全部为 `NA`。

`0` 是计算得到的数值，`NA` 表示该位置没有可报告的分数。遇到 `incomplete`，可先在整条表查看 `unscoreable_reason`，再用同一 `record_id` 查 `fragment_scores.tsv`。本次教学 Run 的 `NOT_ESTABLISHED` 表示尚未证实与历史参考等价。`execution_status=PASS` 表示计算成功，新数据识别准确率需要独立真值验证。

<details>
<summary>展开 sequence_results.csv 的 42 个字段</summary>

| 术语 | 含义 |
|---|---|
| `row_index` | 输入文件中的原始行号，从 0 开始计数。 |
| `record_id` | 标题中第一个空白字符之前的标识。 |
| `length_mode` | `direct` 表示直接评分，`weighted` 表示按原始记录汇总。重复、跳过、未完成的行也有模式。 |
| `header` | 完整原标题，便于回到输入文件查找这条记录。 |
| `length_bp` | 原始序列全长，单位 bp。 |
| `status` | `predicted` 已计算，`predicted_duplicate` 沿用代表行，`skipped_below_minimum` 过短，`incomplete` 未完成。 |
| `representative_id` | 用于计算的代表记录 ID。同向全序列完全相同的记录可复用第一条的计算。 |
| `fragment_count` | 这条原序列的计划片段数。 |
| `scored_length_ratio` | 通过片段一级门控的长度占原长的比例。 |
| `stage1_weighted` | 所有应评分片段的一级分按长度加权之和。 |
| `gate_pass` | 整条一级门控。`1` 通过，`0` 未通过，`NA` 表示无法判定。 |
| `result` | 供读者阅读的整条分类结果。多个命中以分号分隔。 |
| `final_status` | 整条最终分类状态，例如 `Inc_classified` 或 `Inc_unclassified`。 |
| `internal_status` | 产生最终调用的内部状态，例如 `Inc_called` 或 `Unclassified`。 |
| `predicted_label_count` | 全长命中数。已判定且零命中为 0，未完成和跳过为 `NA`。 |
| `predicted_labels` | 达到阈值的类别名，按冻结的类序排列。 |
| `Inc18` | Inc18 类的整条加权支持分。 |
| `IncC` | IncC 类的整条加权支持分。 |
| `IncFIA` | IncFIA 类的整条加权支持分。 |
| `IncFIB` | IncFIB 类的整条加权支持分。 |
| `IncFIC` | IncFIC 类的整条加权支持分。 |
| `IncFII` | IncFII 类的整条加权支持分。 |
| `IncHI1` | IncHI1 类的整条加权支持分。 |
| `IncHI2` | IncHI2 类的整条加权支持分。 |
| `IncI` | IncI 类的整条加权支持分。 |
| `IncK` | IncK 类的整条加权支持分。 |
| `IncL` | IncL 类的整条加权支持分。 |
| `IncN` | IncN 类的整条加权支持分。 |
| `IncP` | IncP 类的整条加权支持分。 |
| `IncQ` | IncQ 类的整条加权支持分。 |
| `IncR` | IncR 类的整条加权支持分。 |
| `IncU` | IncU 类的整条加权支持分。 |
| `IncX1` | IncX1 类的整条加权支持分。 |
| `IncX3` | IncX3 类的整条加权支持分。 |
| `IncX_other` | 冻结合同中 `IncX_other` 类的整条加权支持分。 |
| `IncY` | IncY 类的整条加权支持分。 |
| `Inc_other` | 冻结合同中 `Inc_other` 类的整条加权支持分。 |
| `unscoreable_reason` | 无法完整评分的原因。有值时先看此列。 |
| `failed_fragment_id` | 与失败有关的片段 ID，对应 `fragment_scores.tsv`。 |
| `candidate_labels` | 全长判定完成后，有成功片段明确支持但未入选的标签。空白表示没有候选，`NA` 表示尚不能判定。 |
| `incomplete_fragment_labels` | 仅在全长判定未完成时列出已有片段支持。缺少可列出的标签时为 `NA`，其他行留空。 |
| `fragment_support_reason` | 未入选或不能完成判定的原因，详见下文。 |

</details>

### 读取整条结果与片段支持

打开本次输出的 `sequence_results.csv` 或工作簿的 `Sequence_results`。第 3 列是 `length_mode`。后三列展示片段证据。片段须通过一级门控，并在第二层达到相应标签阈值，才算支持该标签。两列标签均按模型顺序去重，以分号分隔，不计入全长命中数。

先看 `status` 和 `predicted_label_count`。已完成的行若有 `candidate_labels`，`full_length_gate_rejected` 表示全长一级未通过，`below_full_length_label_threshold` 表示全长一级通过但这些标签未达全长阈值。后者可以与其他全长命中并存。

遇到 `full_length_incomplete` 时，查看 `incomplete_fragment_labels` 和 `unscoreable_reason`。`all_n_fragment` 和 `fragment_inference_failed` 可以同时出现。失败片段见 `failed_fragment_id`。长度不足的行标记为 `below_minimum_length`。同一失败片段影响重复记录时，按实际片段只计一次。

在前面的长度练习目录中查第 0 行，再导出全部原始行。输出目录须使用未占用的名称。

```bash
incfinder lineage \
  ./output/lengths-weighted \
  --row 0
incfinder lineage \
  ./output/lengths-weighted \
  --output ./output/lengths-lineage
```

打开 `./output/lengths-lineage/index.html`，进入记录页，展开 **Fragments**。`row_index` 从 0 开始，对应主表原始行。第 0 行有两个片段，第 1 行跳过，第 2 行有一个未参评分片，第 3 行指向第 0 行。`feature_row_index` 只为实际参评分片编号。JSON 的 `null` 表示未知或未参评。直接模式仍按直接预测行号查询。


<details>
<summary>用本次普通 Run 做官方 2/2 核验，再重放本次整条结果</summary>

普通 Run 对照签名发行记录中的冻结参考，核验四个数组、两个表的 ID、类序、门控和最终分类。以下命令使用第 3 节的 `direct_run`。

<!-- run:reference-two -->

```bash
python - "$direct_run" <<'PY'
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from ntv3_tsrf import __version__
from ntv3_tsrf.resources import ROOT

def check(condition, field):
    if not condition:
        raise SystemExit("Official example differs: " + field)

def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)

run = Path(sys.argv[1])
summary = json.loads((run / "details/07_provenance/run_summary.json").read_bytes())
release_file = Path("release/release.json")
signed = {name: digest for digest, name in (line.split() for line in Path("release/SHA256SUMS").read_text().splitlines())}
check(hashlib.sha256(release_file.read_bytes()).hexdigest() == signed["release.json"], "signed release record")
release = json.loads(release_file.read_bytes())
check(release["tag"] == "v0.5.0rc2-linux.20", "release tag")
reference_file = ROOT / "examples/expected_outputs/raw_cpu.json"
check(hashlib.sha256(reference_file.read_bytes()).hexdigest() == release["reference_sha256"], "reference SHA-256")
ref = json.loads(reference_file.read_bytes())
classes = json.loads((ROOT / "config/contract.json").read_bytes())["labels"]
check(summary["version"] == __version__ == release["version"] == "0.5.0rc2.post21", "released engine")
check(summary["input"]["sha256"] == ref["input_sha256"]["fasta"], "official FASTA")
check(summary["embedding_device"] == "cuda" and summary["execution_status"] == "PASS", "completed CUDA run")
expected = ref["platforms"]["linux"]["ct"]["arrays"]
with np.load(run / "details/03_prediction/probabilities.npz", allow_pickle=False) as arrays:
    for name in ("stage1", "stage2", "labels", "gate"):
        values = arrays[name]
        target = np.asarray(expected[name], dtype=float)
        kinds = "f" if name in ("stage1", "stage2") else "biu"
        check(values.dtype.kind in kinds and values.shape == target.shape, name + " format")
        check(np.array_equal(np.isnan(values), np.isnan(target)), name + " missingness")
        match = np.allclose(values, target, rtol=1e-5, atol=1e-6, equal_nan=True) if name == "stage2" else np.array_equal(values, target)
        check(match, name)
header, labels = read_table(run / "scoring/inc_label_predictions.csv")
_, results = read_table(run / "scoring/inc_results.csv")
expected_header = ["row_index", "Header", "Inc_unclassified", "Inc_classified", "threshold_mode",
                   *classes, "gate_pass", "internal_status"]
check(len(set(classes)) == 21 and header == expected_header, "class order")
for table in (labels, results):
    check(len(table) == 2 and [r["Header"] for r in table] == ref["record_ids"], "record IDs and order")
for i, row in enumerate(results):
    flags = [int(v) for v in expected["labels"][i]]
    calls = ";".join(c for c, flag in zip(classes, flags) if flag)
    gate = int(expected["gate"][i])
    check([int(labels[i][c]) for c in classes] == flags, "class calls")
    check(labels[i]["gate_pass"] == row["gate_pass"] == str(gate), "gate")
    check(row["Result"] == (calls or "Inc Unclassified") and row["predicted_labels"] == calls, "result")
    check(row["predicted_label_count"] == str(sum(flags)), "call count")
    check(row["final_status"] == ("Inc_classified" if calls else "Inc_unclassified"), "final status")
    internal = ("Inc_called" if calls else "Inc_no_call") if gate else "Unclassified"
    check(row["internal_status"] == internal, "internal status")
print("2/2 OK")
PY
```

下面这次内置重放使用本程序的聚合实现。第 4 节的独立工具另行实现了同一公式。

<!-- run:replay -->

```bash
incfinder weighted-recompute ./output/official-weighted \
  --output ./output/official-replay
```

</details>

<details>
<summary>在仓库外核验封存中文短 Run 和全 NA 原表</summary>

本节在当前工作目录核对未经改写的原始封存 Run。已有固定证据 checkout 时，可事先将 `QA_REPO` 设成它的绝对路径。留空时以下命令从公开仓库取得必要的历史文件到本次工作目录的子目录。先核对固定提交，再按生产 UUID 和预登记清单摘要进行比较。

<!-- run:archive -->

```bash
qa_commit=237c7730a59869de45a380cc52d28f1d4a243d9c
if [ -z "${QA_REPO:-}" ]; then
  export QA_REPO="$PWD/qa-evidence"
  test ! -e "$QA_REPO"
  git clone --quiet --filter=blob:none --no-checkout --depth=1 \
    https://github.com/chrisjack007/IncFinder_showcase.git "$QA_REPO"
  git -C "$QA_REPO" fetch --depth=1 --filter=blob:none origin "$qa_commit"
  git -C "$QA_REPO" sparse-checkout set "docs/acceptance/v0.5.0rc2-linux.8/a2-zh/weighted"
  git -C "$QA_REPO" checkout --quiet --detach FETCH_HEAD
fi
test "$(git -C "$QA_REPO" rev-parse HEAD)" = "$qa_commit"
qa_root=$(git -C "$QA_REPO" rev-parse --show-toplevel)
archived="$qa_root/docs/acceptance/v0.5.0rc2-linux.8/a2-zh/weighted"
python "$CONDA_PREFIX/share/incfinder-launcher/tools/aggregate_inc_scores.py" \
  --prepared "$archived/prepared" \
  --fragment-run "$archived" \
  --run-id 16c77384-87df-491a-a686-f24040001d27 \
  --manifest-sha256 147de6d54443f61ae7ab2b73aad838cb30ef5fce8e9b36ca1f68e32ce4d965b1 \
  --contract "$CONDA_PREFIX/share/incfinder-launcher/config" \
  --compare "$archived" \
  --output ./output/archived-short-verified
python - <<'PY'
import csv, json
from pathlib import Path
folder = Path("output/archived-short-verified")
check = json.loads((folder / "verification.json").read_bytes())
with (folder / "verification.tsv").open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
if len(rows) != 42 or any(r["match"] != "True" for r in rows) or check["mismatches"]:
    raise SystemExit("archived short Run differs")
print("42/42 PASS")
PY
git -C "$QA_REPO" show "$qa_commit:docs/acceptance/v0.5.0rc2-linux.6/long-sequence/independent/verification.tsv" > ./output/archived-gate.tsv
python - <<'PY'
import csv
from pathlib import Path
with Path("output/archived-gate.tsv").open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
fields = ("software_support", "independent_support", "abs_diff", "software_call", "independent_call")
if len(rows) != 21 or any(r["record_id"] != "qc_long_25000" or r["match"] != "True" or any(r[k] != "NA" for k in fields) for r in rows):
    raise SystemExit("archived gate table differs")
print("no finite support scores")
PY
```

</details>
