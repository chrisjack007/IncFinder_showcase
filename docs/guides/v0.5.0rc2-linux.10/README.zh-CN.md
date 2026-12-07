# IncFinder

[English](README.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [本版发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.10)

IncFinder 为 FASTA 或 FASTQ 中的每条记录预测候选质粒不相容群（Inc），并按输入顺序导出 CSV 和 Excel。本版为 **Conda 安装包**（`v0.5.0rc2-linux.10`，引擎 `0.5.0rc2.post11`，冻结模型 `0.5.0rc2`），适用于 Linux x86-64 上已有的 Conda 环境。

[模型卡与适用范围](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.10/docs/MODEL_CARD.zh-CN.md) · [输出表说明](../../PACKAGE-TABLES.zh-CN.md) · [完整 CLI 参考](../../guides/v0.5.0rc2-linux.10/cli.md#cli-reference) · [版本与归档](../../versions.zh-CN.md)

[安装到 Conda 环境](#conda-install) · [长序列加权分型](#weighted) · [历史版本与原生启动器](#native-archive) · [已知问题与勘误](../../errata/v0.5.0rc2-linux.10.zh-CN.md)

## 本版内容

- 普通预测默认使用 CUDA；无可用 GPU 时提示并以非零码退出，显式 `--device cpu` 可重跑。
- 本安装包锁定 CUDA 12.9 运行时（V100 构建）。没有 NVIDIA 驱动的主机无法安装此包，需要另行准备 CPU 构建；`--device cpu` 用于有驱动的主机改用 CPU 计算。
- 新增可选的长序列全长加权分型：`incfinder predict --length-mode weighted`。200–10,000 bp 整条预测，更长记录连续拆分，短于 200 bp 跳过并保留原因。
- 新增 `sequence_results.csv`、`fragment_scores.tsv` 和 `aggregation.json`；`incfinder weighted-recompute` 可从封存产物独立复算。

<a id="conda-install"></a>

## 安装到兼容的 Conda 环境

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
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.10
for file in allowed_signers SHA256SUMS SHA256SUMS.sig release.json \
    incfinder-0.5.0rc2.post11-conda-linux-64.tar.gz; do
  curl --fail --location --show-error --retry 3 --retry-delay 2 --connect-timeout 15 \
    --output "$file" "$release/$file"
done
sha256sum --check SHA256SUMS
ssh-keygen -Y verify -f allowed_signers -I incfinder-release \
  -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
```

清单列出三个文件；`sha256sum --check` 必须三项均为 `OK`，验签必须退出 0。

解压后从包内锁文件创建并激活一个可写的 Conda 环境。`install.sh --check` 先做只读兼容检查，`install.sh` 再安装引擎。

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
tar -xzf incfinder-0.5.0rc2.post11-conda-linux-64.tar.gz &&
  cd "incfinder-0.5.0rc2.post11" &&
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
  --device cpu | tee "$run_dir/example.json"
run_id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$run_dir/example.json")
python3 - "$run_dir/official" "examples/expected_outputs/raw_cpu.json" "$run_id" <<'PY'
import csv, json, math, sys
from pathlib import Path
import numpy as np
from ntv3_tsrf.common import ROOT, read_json


def fail(message):
    raise SystemExit("2/2 FAILED: " + message)


run = Path(sys.argv[1]); reference = json.loads(Path(sys.argv[2]).read_bytes()); run_id = sys.argv[3]
try:
    summary = json.loads((run / "run_summary.json").read_bytes())
except (OSError, ValueError) as exc:
    fail(f"run_summary.json unreadable: {exc}")
if summary.get("run_id") != run_id:
    fail("run ID differs from the example output")
contract = read_json(ROOT / "config/contract.json")
labels = [str(label) for label in contract.get("labels") or []]
if len(labels) != 21 or len(set(labels)) != 21:
    fail("frozen contract does not declare 21 unique labels")
expected = reference["platforms"]["linux"]["ct"]["arrays"]; identifiers = reference["record_ids"]
if len(identifiers) != 2:
    fail("frozen reference must contain exactly two records")
with np.load(run / "probabilities.npz", allow_pickle=False) as arrays:
    for name in ("stage1", "stage2", "gate", "labels"):
        if name not in arrays.files:
            fail(f"probabilities.npz lacks {name}")
        actual = arrays[name]; target = expected[name]
        if name in ("stage1", "stage2"):
            if not np.issubdtype(actual.dtype, np.floating):
                fail(f"{name} must be floating point, got {actual.dtype}")
            target = np.asarray([math.nan if value is None else value for value in target], dtype=np.float64)
            if actual.shape != target.shape:
                fail(f"{name} shape differs")
            if name == "stage2":
                if not np.array_equal(np.isnan(actual), np.isnan(target)):
                    fail(f"{name} missing-value mask differs")
                if not np.allclose(actual[~np.isnan(actual)], target[~np.isnan(target)], atol=1e-6):
                    fail(f"{name} differs")
            elif not np.array_equal(actual.astype(np.float64), target):
                fail(f"{name} differs")
        else:
            if np.issubdtype(actual.dtype, np.floating):
                fail(f"{name} must be integer or boolean, got {actual.dtype}")
            target = np.asarray(target)
            if actual.shape != target.shape:
                fail(f"{name} shape differs")
            if not np.array_equal(actual, target):
                fail(f"{name} differs")
with (run / "inc_label_predictions.csv").open(encoding="utf-8-sig", newline="") as stream:
    reader = csv.DictReader(stream); names = list(reader.fieldnames or [])[5:-3]; rows = list(reader)
with (run / "inc_results.csv").open(encoding="utf-8-sig", newline="") as stream:
    results = list(csv.DictReader(stream))
if names != labels:
    fail("inc_label_predictions.csv class order differs from the frozen contract")
if len(rows) != len(results) or len(rows) != len(identifiers):
    fail("both result tables must contain exactly the reference record count")
if [row["Header"] for row in rows] != identifiers:
    fail("inc_label_predictions.csv row IDs differ")
if [row["Header"] for row in results] != identifiers:
    fail("inc_results.csv row IDs differ")
for index, row in enumerate(rows):
    if [int(row[name]) for name in names] != [int(value) for value in expected["labels"][index]]:
        fail(f"row {index} labels differ")
    if row["gate_pass"] != str(int(expected["gate"][index])):
        fail(f"row {index} label-table gate differs")
for index, row in enumerate(results):
    flags = [int(value) for value in expected["labels"][index]]; calls = ";".join(name for name, flag in zip(names, flags) if flag)
    gate = int(expected["gate"][index]); count = sum(flags)
    final_status = "Inc_classified" if calls else "Inc_unclassified"
    result = calls if calls else "Inc Unclassified"
    internal = ("Inc_called" if calls else "Inc_no_call") if gate else "Unclassified"
    checks = {
        "Result": result, "final_status": final_status,
        "predicted_label_count": str(count), "predicted_labels": calls,
        "gate_pass": str(gate), "internal_status": internal,
    }
    for field, expected_value in checks.items():
        if row[field] != expected_value:
            fail(f"row {index} {field} differs")
print("2/2 OK")
PY
```

`incfinder example` 打印 Run 摘要，结果写在刚传入的 `--output` 目录；不要在摘要里找输出路径。上面的内联核对把本次 `run_summary.json`、`probabilities.npz`（含 Stage 2 缺失掩码）和 `inc_label_predictions.csv` 与包内冻结的 Linux `ct` 数组 `raw_cpu.json` 逐项比较；有差异时指出字段并非零退出，只有退出 0 且输出 `2/2 OK` 才算通过。处理原始序列时使用 `--allow-encoder-drift`。`run_summary.json` 中，`execution_status=PASS` 表示计算完成，`status=RESEARCH_PREVIEW` 表示结果用于研究预览，`scientific_equivalence=NOT_ESTABLISHED` 表示新序列编码的科学等价性尚未确立。[当前输出字段与三种判定示例](../../PACKAGE-TABLES.zh-CN.md#outputs)。

<a id="weighted"></a>

## 运行长序列加权分型

同一入口加 `--length-mode weighted` 即启用按原序列长度分流。示例输入是包内官方 FASTA；结果目录会新增 `sequence_results.csv`、`fragment_scores.tsv` 和 `aggregation.json`。

<!-- step:weighted-run needs:conda-install expect:length_mode weighted -->

```bash
incfinder predict "examples/sample.fasta" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cpu \
  --allow-encoder-drift
```

用只读的封存产物独立复算。`mismatches` 为空且 `status` 为 `PASS` 才算通过。

<!-- step:weighted-recompute needs:weighted-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

长度规则：短于 200 bp 跳过并保留原因；200–10,000 bp（含端点）整条预测；更长记录从起点连续拆分。末尾剩 1–199 bp 时与前段合并后平分，奇数时前段多 1 bp（`10,001 → 5,001 + 5,000`）。去重对象是同向、规范化后完全相同的**整条原序列**；不同坐标上的相同片段各自保留权重。任一必需片段不可评分，原记录及其重复记录均为 `incomplete/NA`；片段正常评分但未过门控不属于不可评分。

<a id="native-archive"></a>

## 历史版本与原生启动器

linux.6 没有原生启动器附件。最后一个带原生启动器的版本是 [`v0.5.0rc2-linux.4`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)：

- [linux.4 启动器安装指南](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/docs/guides/v0.5.0rc2-linux.4/README.zh-CN.md)
- [linux.4 发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)
- [全部版本索引与归档](../../versions.zh-CN.md)

## 历史版本

早期的多平台发行版为 [`v0.5.0rc2-dist.1`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1)。[按版本查看安装说明、签发附件及旧版文档](../../history/README.zh-CN.md)。

- <a id="route-zh-CN-linux-launcher"></a>[dist.1 · Linux 首次安装](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--first-install)
- <a id="guide-zh-CN-linux-原生-linux-首次使用-incfinder"></a><a id="guide-zh-CN-linux-bookmark-4ad40329668c4b11"></a><a id="guide-zh-CN-linux-原生-linux-扩展教程"></a><a id="guide-zh-CN-linux-bookmark-3d832b5333855192"></a><a id="guide-zh-CN-linux-first-install"></a><a id="guide-zh-CN-linux-使用官方启动器首次运行"></a><a id="guide-zh-CN-linux-bookmark-0ad72148bb1e71d6"></a><a id="guide-zh-CN-linux-1-确认平台和下载位置"></a><a id="guide-zh-CN-linux-bookmark-d00a725371c14ffe"></a><a id="guide-zh-CN-linux-2-下载并校验-linux-启动器"></a><a id="guide-zh-CN-linux-bookmark-c37ea77bd0e01659"></a><a id="guide-zh-CN-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-linux-4-看本次官方-csv-的表头和前几行"></a><a id="guide-zh-CN-linux-bookmark-17a35386d96ceb27"></a><a id="guide-zh-CN-linux-single-file"></a><a id="guide-zh-CN-linux-已经安装分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-e77e45459769daaa"></a><a id="guide-zh-CN-linux-已安装官方启动器分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-91aab3f6d58596e2"></a><a id="guide-zh-CN-linux-1-把练习-fastq-放到输入目录"></a><a id="guide-zh-CN-linux-bookmark-84c650e7691c5072"></a><a id="guide-zh-CN-linux-2-用一条-run-命令分析单文件"></a><a id="guide-zh-CN-linux-bookmark-86d01c2f301058bf"></a><a id="guide-zh-CN-linux-3-预览刚才的个人-csv"></a><a id="guide-zh-CN-linux-bookmark-657c97867019bca3"></a><a id="guide-zh-CN-linux-3-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-87017501b14a7167"></a><a id="guide-zh-CN-linux-4-用带空格的真实文件练习双引号和-tab-补全"></a><a id="guide-zh-CN-linux-bookmark-b65d23d73ed322d4"></a><a id="guide-zh-CN-linux-用已安装的启动器分析文件"></a><a id="guide-zh-CN-linux-bookmark-52c47d92067ccbbd"></a><a id="guide-zh-CN-linux-batch-files"></a><a id="guide-zh-CN-linux-可选分析一个目录中的多个文件"></a><a id="guide-zh-CN-linux-bookmark-f1b1f4d6afa0fe3b"></a><a id="guide-zh-CN-linux-1-准备两个独立的输入"></a><a id="guide-zh-CN-linux-bookmark-d76ccc3a823e1e8a"></a><a id="guide-zh-CN-linux-2-逐个运行保留输入与结果的对应关系"></a><a id="guide-zh-CN-linux-bookmark-6d01b609a3ce64a6"></a><a id="guide-zh-CN-linux-conda-install"></a><a id="guide-zh-CN-linux-将-incfinder-安装到当前已激活的-conda-环境"></a><a id="guide-zh-CN-linux-bookmark-1c9cd99717f2f325"></a><a id="guide-zh-CN-linux-1-核对当前环境和空间"></a><a id="guide-zh-CN-linux-bookmark-c7af02ebbde00d55"></a><a id="guide-zh-CN-linux-2-下载签发补丁验签后解压"></a><a id="guide-zh-CN-linux-bookmark-d7ace136dd93992c"></a><a id="guide-zh-CN-linux-3-安装到当前环境在解压目录外调用"></a><a id="guide-zh-CN-linux-bookmark-8ed4b482d1342e6e"></a><a id="guide-zh-CN-linux-4-准备模型并检查依赖"></a><a id="guide-zh-CN-linux-bookmark-e069845f151010e9"></a><a id="guide-zh-CN-linux-5-运行刚下载的官方-fasta"></a><a id="guide-zh-CN-linux-bookmark-8ea715f3e97225b4"></a><a id="guide-zh-CN-linux-6-打开本次官方-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-b24bf10177005c6b"></a><a id="guide-zh-CN-linux-cli-single-file"></a><a id="guide-zh-CN-linux-已安装-conda-cli分析自己的文件"></a><a id="guide-zh-CN-linux-bookmark-56f753114ca1ddbe"></a><a id="guide-zh-CN-linux-1-确认使用当前环境里的命令"></a><a id="guide-zh-CN-linux-bookmark-ac5e057753f36efb"></a><a id="guide-zh-CN-linux-2-校验已有模型"></a><a id="guide-zh-CN-linux-bookmark-1f959b9178190ec0"></a><a id="guide-zh-CN-linux-7-准备个人输入目录和练习文件"></a><a id="guide-zh-CN-linux-bookmark-816d76d802520be1"></a><a id="guide-zh-CN-linux-3-选择练习文件或自己的输入"></a><a id="guide-zh-CN-linux-bookmark-39412882861e742f"></a><a id="guide-zh-CN-linux-8-分析练习-fastq"></a><a id="guide-zh-CN-linux-bookmark-899f9a6fc8357ee0"></a><a id="guide-zh-CN-linux-4-分析所选文件"></a><a id="guide-zh-CN-linux-bookmark-e3e3647729074727"></a><a id="guide-zh-CN-linux-9-查看本次练习结果"></a><a id="guide-zh-CN-linux-bookmark-1ec7f58f3001efd6"></a><a id="guide-zh-CN-linux-5-打开本次-csv-和-excel"></a><a id="guide-zh-CN-linux-bookmark-8e6dcb61fbbc8e3c"></a><a id="guide-zh-CN-linux-10-换成自己的文件文件名可以含空格"></a><a id="guide-zh-CN-linux-bookmark-75dcde318ccf5456"></a><a id="guide-zh-CN-linux-6-换成带空格的文件"></a><a id="guide-zh-CN-linux-bookmark-4e7f2034411de280"></a>[dist.1 · Linux 完整指南](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended)
- <a id="route-zh-CN-linux-launcher-daily"></a>[dist.1 · Linux 自有输入](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--single-file)
- <a id="route-zh-CN-linux-conda"></a>[dist.1 · Conda 安装](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--conda-install)
- <a id="route-zh-CN-linux-conda-daily"></a>[dist.1 · Conda CLI 自有输入](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#extended--cli-single-file)
- <a id="route-zh-CN-windows"></a><a id="guide-zh-CN-windows-windows-本机首次使用-incfinder"></a><a id="guide-zh-CN-windows-bookmark-1b405757e0f878c0"></a><a id="guide-zh-CN-windows-1-首次准备"></a><a id="guide-zh-CN-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-windows-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#windows)
- <a id="route-zh-CN-docker-windows"></a><a id="guide-zh-CN-docker-windows-dockerwindows-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-windows-bookmark-e87877281bc60233"></a><a id="guide-zh-CN-docker-windows-1-首次准备"></a><a id="guide-zh-CN-docker-windows-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-windows-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-windows-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-windows-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-windows-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-windows-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-windows-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-windows-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-windows-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-windows-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-windows-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-windows-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-windows-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Windows Docker](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#docker-windows)
- <a id="route-zh-CN-docker-linux"></a><a id="guide-zh-CN-docker-linux-dockerlinux-宿主首次使用-incfinder"></a><a id="guide-zh-CN-docker-linux-bookmark-420953212f5c0eba"></a><a id="guide-zh-CN-docker-linux-1-首次准备"></a><a id="guide-zh-CN-docker-linux-bookmark-f8c5f10a155fb2db"></a><a id="guide-zh-CN-docker-linux-2-下载并校验启动器"></a><a id="guide-zh-CN-docker-linux-bookmark-8740e2a3f149f29d"></a><a id="guide-zh-CN-docker-linux-3-安装并运行官方-fasta-示例"></a><a id="guide-zh-CN-docker-linux-bookmark-211c2002ffb54293"></a><a id="guide-zh-CN-docker-linux-4-查看本次-csv-和-excel"></a><a id="guide-zh-CN-docker-linux-bookmark-89e881f2779b1f79"></a><a id="guide-zh-CN-docker-linux-5-下载并校验练习-fastq"></a><a id="guide-zh-CN-docker-linux-bookmark-35c2accaadcb354c"></a><a id="guide-zh-CN-docker-linux-6-分析练习文件并查看新结果"></a><a id="guide-zh-CN-docker-linux-bookmark-43aeafdd02f05d5f"></a><a id="guide-zh-CN-docker-linux-重新打开工作簿设置与排错"></a><a id="guide-zh-CN-docker-linux-bookmark-7dd85cedf3d137b9"></a>[dist.1 · Linux Docker](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#docker-linux)
- <a id="release-history"></a><a id="rc2-architecture"></a><a id="rc2-workflow"></a><a id="linux"></a><a id="first-install"></a><a id="sample-results"></a><a id="single-file"></a><a id="conda-install"></a><a id="other-platforms"></a><a id="windows"></a><a id="docker"></a><a id="快速开始"></a><a id="首次运行"></a><a id="手动安装与运行"></a><a id="安装前准备"></a><a id="从下载到查看结果"></a>[dist.1 · 首页](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.zh-CN.html#home)
