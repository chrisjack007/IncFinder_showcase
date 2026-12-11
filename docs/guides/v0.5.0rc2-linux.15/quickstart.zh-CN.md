# IncFinder 中文入门教程

[English](README.md)

本教程对应 Linux x86_64 Conda 包 `v0.5.0rc2-linux.15`、引擎 `0.5.0rc2.post16` 和冻结模型 `0.5.0rc2`。在带兼容 NVIDIA 驱动的机器上打开 Bash。按下面的顺序在同一终端操作。

如只安装引擎，可按[一条 Conda 命令安装](install.zh-CN.md)使用固定锁。下面的完整教程还需正式附件中的样例与核验工具。

## 1. 取得五个附件，确认收到的版本

将同一版的程序压缩包、`release.json`、`SHA256SUMS`、`SHA256SUMS.sig` 和 `allowed_signers` 放在同一个空目录。首次安装还需要 Conda、支持 `ssh-keygen -Y` 的 OpenSSH、tar、sha256sum 和可用的 GPU。先进入附件所在目录。

```bash
set -o pipefail
media=$(pwd -P)                 # 本次下载的五个附件所在目录
tag=v0.5.0rc2-linux.15          # 本版发行标识
engine=0.5.0rc2.post16          # 引擎版本
archive="incfinder-$engine-conda-linux-64.tar.gz"
pkg="$media/incfinder-$engine"  # 程序解压根目录
guide="$pkg/docs/guides/$tag"
tools="$pkg/share/incfinder-launcher/tools"
nvidia-smi
printf '%s  allowed_signers\n' 25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b | sha256sum --check - &&
  ssh-keygen -Y verify -f allowed_signers -I incfinder-release \
    -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS &&
  sha256sum --check SHA256SUMS &&
  tar -xzf "$archive"
```

应看到 `Good "incfinder-release" signature`，清单中的程序压缩包、发行元数据和签名人文件均为 `OK`。

## 2. 创建并激活本次环境

下面的命令采用 Python 3.12。需要 Python 3.11 时，把 `--file` 后面的文件名换成 `linux-64-py311.lock`。

`$HOME` 是登录账号的主目录。主目录配额有限时，把下一行的右端换成自己的持久数据盘绝对路径。程序、缓存和结果分别存放，首次下载的冻结模型约 27.36 GB，另需预留缓存和组装空间。

```bash
root="$HOME/IncFinder"
mkdir -p "$root/installs" "$root/results"
work=$(mktemp -d "$root/results/sample.XXXXXXXX")  # 每轮新的分析目录
install_dir=$(mktemp -d "$root/installs/linux15.XXXXXXXX")
prefix="$install_dir/env"
source "$(conda info --base)/etc/profile.d/conda.sh"  # 在 Bash 加载 Conda 环境命令
conda activate base
create_env=(
  conda create                         # 创建独立环境
  --yes                                # 自动确认
  --prefix "$prefix"                   # 用新环境的完整路径作为名称
  --file "$pkg/environments/linux-64.lock"  # 采用本版 Linux 依赖锁
)
"${create_env[@]}" && conda activate "$prefix" &&
  bash "$pkg/install.sh" --check && bash "$pkg/install.sh"
command -v incfinder
incfinder version
python -c 'import torch; print(torch.cuda.is_available())'
```

入口应为 `$prefix/bin/incfinder`，版本应为 `incfinder 0.5.0rc2.post16`，GPU 检查应为 `True`。新终端可再次加载 `conda.sh`，用 `conda activate` 加上刚才的完整前缀。保留实际前缀路径。八个大写 `X` 原样复制，`mktemp` 会换成随机字符并立即建目录。

## 3. 准备 NTv3 和两阶段随机森林

已有完整模型时，在同一终端执行 `models="/你的完整模型目录"`，将引号内的路径换成实际路径，再执行本节末尾的核验。首次下载时先用获准读取固定 NTv3 仓库的 Hugging Face 账号执行 `hf auth login`。RF 按冻结发行清单取得。NTv3 用 GPU 编码，随后两阶段 RF 对特征分类。

```bash
models="$root/models"
cache="$root/download-cache"
attempt=$(mktemp -d "$work/install.XXXXXXXX")
incfinder models install \
  --model-dir "$models" \
  --cache-dir "$cache" \
  --download-rf \
  --download-ntv3 > "$attempt/install.json"
```

终端持续显示任务清单、当前文件、文件和总字节、续传起点、缓存复用及本次新增字节。传输结束后还需完成组装和核验，看到 `任务 5/5` 才完成。JSON 写入 `install.json`，进度显示在标准错误。全部目标文件已验过时，重跑显示本次下载 `0 B`。

下例是冷启动传输一级 RF 的一条回显，实时字节数随网速变化。

```text
stage1.joblib  文件 1124073472/1883287385 B  总传输 1124073472/27355546503 B (4.1%)  续传起点=0  本次下载=1124073472 B  复用=0 B
```

完整模型重跑时，先看“已核验并复用”的文件数和字节数，再看“最终核验 PASS”“核验文件=14”“本次下载=0 B”。已核验模型复用量和网络传输缓存复用量分别显示。

```text
最终核验 PASS  核验文件=14  本次下载=0 B  传输缓存复用=0 B  已核验模型复用=27355546503 B
```

要检查中断恢复，在一个 RF 分卷非零进度时按 Ctrl+C。保持 `models` 和 `cache` 原值，重新执行从 `attempt=…` 开始的命令，再对一个 NTv3 大文件这样测试一次。每个已传完的文件立即在终端显示续传起点、本文件新增字节及 SHA-256。完整安装还会在 `transfer_receipts` 中给出该轮文件的来源、`action=resumed`、正数 `resumed_from_bytes`、`downloaded_bytes` 与 SHA-256。完整文件复用显示 `cached`；已安装文件列入 `model_reuse`。远端忽略 Range 或文件身份变化时会记录重取原因。以同一文件和同一轮回执核对字节。

```bash
incfinder models verify \
  --model-dir "$models"
```

应返回 `status=PASS`，`models.files=14`。这 14 项由模型目录的 13 个文件和程序包内的冻结阈值表组成。

## 4. 用 GPU 分析官方 FASTA，打开本次 CSV

`examples/sample.fasta` 随本包提供，含 889 bp 和 901 bp 两条记录。`example` 使用安装环境中的同一示例。官方 CUDA 示例在独立编码进程中关闭 TF32，用冻结 FP32 参考核对概率。实际设备与精度设置可查看本次 `run_summary.json` 中的 `encoder_hardware`。下面先打印记录标题，再查看这次预测的实际输出。

```bash
grep '^>' "$pkg/examples/sample.fasta"
incfinder example \
  --model-dir "$models" \
  --device cuda \
  --output "$work/official" > "$work/example.json"
ls "$work/official"
head -n 3 "$work/official/inc_results.csv"
```

| Header | Result |
|---|---|
| test_frag_000000001 | IncFIA;IncFIB;IncFII |
| test_frag_000000002 | Inc Unclassified |

第一条命中三个候选群，第二条完成了预测且没有候选群。Excel 文件为同目录的 `inc_predictions.xlsx`。

<details>
<summary>核对本次 GPU、两张表、概率和 21 类顺序</summary>

```bash
python "$tools/verify_gpu_example.py" \
  --result "$work/official" \
  --summary "$work/example.json" \
  --release-json "$media/release.json"
```

正常回显 `2/2 OK`，退出 0。脚本核对本次 Run ID、设备、固定 FASTA、列顺序、门控、调用和冻结参考。Stage 1 精确比较，Stage 2 先检查缺失位置，再按 rtol=1e-5、atol=1e-6 比较。调换结果副本中两个未命中类别的表头应非零退出并指出列顺序错误。固定示例通过仅证明计算一致性；新样本的准确率需要独立真值验证。

</details>

## 5. 换自己的 FASTA 或 FASTQ

先用练习 FASTQ。改用个人输入时，`input="$root/inputs/sample_A.fasta"` 表示 IncFinder 工作目录中的文件，也可填自己的绝对路径，例如 `/data/project/inputs/sample_A.fastq.gz`。FASTA 标题以 > 开头，首个空白前的 ID 在文件内唯一，序列可折行；接受大小写 A/C/G/T/N。FASTQ 的质量字符数须等于序列长度。一个文件可含多条记录。

```bash
input="$guide/examples/own-reads.fastq"
incfinder input-qc "$input"
incfinder predict \
  --input "$input" \
  --output "$work/direct" \
  --model-dir "$models" \
  --device cuda \
  --length-mode direct \
  --allow-encoder-drift > "$work/direct.json"
ls "$work/direct"
head -n 3 "$work/direct/inc_results.csv"
```

200–10,000 bp 的记录可用 direct。原始个人序列需要显式接受新编码的研究预览，省略开关时预测会停止。开关不改变阈值。新预测创建新的 `work`，继续读旧结果沿用上次目录。

## 6. 加权分析与逐文件批次签收

长序列或短记录混合输入可使用 weighted。单文件可将上例的 `--length-mode` 改为 `weighted` 并选用新的输出目录。整批使用随包脚本。它按文件名的字节顺序处理当前目录的 .fa、.fasta、.fna、.fq、.fastq 及相应 .gz 文件，为每个文件单独保存状态和结果。

```bash
python "$tools/weighted_batch.py" \
  --inputs "$guide/examples/batch" \
  --output "$work/batch" \
  --package-dir "$pkg" \
  --model-dir "$models" \
  --device cuda \
  --allow-encoder-drift
cat "$work/batch/runs.tsv"
ls "$work/batch/000001/prediction"
head -n 4 "$work/batch/000001/prediction/sequence_results.csv"
```

预期 `PASS=1 SKIPPED=1 FAIL=0`，退出 0。第一份输入含 120 bp 短记录及两条可评分记录。整条表保留三行，短行的 21 个支持分均为 NA。第二份全短输入报告 `SKIPPED_NO_PREDICTABLE_FRAGMENTS`，没有 Run ID 或预测目录。个人批次只需更换 `--inputs` 和新的 `--output`。若另加一个格式错误的文件，失败项保留原因，后续文件继续，整批非零退出。

| 每份输入内的文件 | 读法 |
|---|---|
| summary.json、prediction/run_summary.json | 查看本次输入、Run ID、模式和实际设备。 |
| prediction/sequence_results.csv、inc_predictions.xlsx 的 Sequence_results | 原序列每条一行，共 39 列。按 row_index 核对输入顺序。record_id/header/length_bp 描述原记录；status、representative_id、fragment_count 解释是否跳过、重复及片段数。 |
| prediction/fragment_scores.tsv、inc_results.csv | 前者给出原记录的片段坐标、分数和失败原因；后者列出实际送入分类器的代表片段。 |
| prediction/aggregation.json、probabilities.npz、artifact_manifest.json | 对照类别顺序、阈值、收据、原始矩阵和文件摘要。 |
| recompute/recompute.json、independent/verification.json、independent/verification.tsv | 内置重放与独立复算均需 PASS 且 mismatches 为空。本例逐类表有 42 行数据，两条记录各 21 类。 |

整条表的 scored_length_ratio、stage1_weighted、gate_pass 描述覆盖与一级门控；result、final_status、internal_status、predicted_label_count、predicted_labels 说明整条调用。21 类支持分按通过门控片段占原长的权重汇总。NA 表示无可报告数值，0 是数值零。过短行读 unscoreable_reason，片段失败时用 record_id 在片段表查原因；重复原记录保留自身 ID 并引用 representative_id。scientific_status 记录研究预览状态。

要独立检查本次批次中的一个结果，可在新的输出目录再次运行以下两种复算。

```bash
result="$work/batch/000001/prediction"
incfinder weighted-recompute "$result" \
  --output "$work/replay"
python "$tools/prepare_inc_fragments.py" "$guide/examples/batch/01_mixed.fasta" \
  --output "$work/prepared"
python "$tools/aggregate_inc_scores.py" \
  --prepared "$work/prepared" \
  --fragment-run "$result" \
  --contract "$pkg/config" \
  --compare "$result" \
  --output "$work/independent"
```

逐类检查应保留 42 项、顺序与冻结合同一致。任一复算失败应先读该项日志和 mismatches。

<details>
<summary>维护者验证 Actions 候选安装</summary>

从同一次 Actions 运行下载候选产物，解开 GitHub 提供的 ZIP，在含有 `CANDIDATE.SHA256` 和程序压缩包的目录中打开 Bash。以下示例用 Python 3.11。如需验证 Python 3.12，改用 `lock=linux-64.lock` 并重新创建环境。

```bash
sha256sum --check CANDIDATE.SHA256 &&
  tar -xzf incfinder-0.5.0rc2.post16-conda-linux-64.tar.gz &&
  cd incfinder-0.5.0rc2.post16
lock=linux-64-py311.lock
prefix=$(mktemp -d)/env
source "$(conda info --base)/etc/profile.d/conda.sh"
conda create --yes \
  --prefix "$prefix" \
  --file "environments/$lock" &&
  conda activate "$prefix" &&
  bash install.sh --check &&
  bash install.sh &&
  python --version &&
  incfinder version
```

最后两行应显示所选的 Python 版本和 `incfinder 0.5.0rc2.post16`。安装核验无需模型。后续 GPU 示例另需驱动和冻结模型。

</details>
