# IncFinder 快速入门

[English](quickstart.en.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21`

第一次使用，先选[官方下载助手](install.zh-CN.md#auto)或[手动下载校验](install.zh-CN.md#manual)。解压后在 `IncFinder/` 工作目录继续。准备好已初始化 Conda 的 Bash、Linux x86-64、CUDA 12.9 兼容驱动和可用的 NVIDIA GPU。

以下摘录关键回显。路径、时间、标识和摘要以本次为准。遇到非预期错误立即停止。

<a id="setup"></a>

## 1　安装和自检

### 安装到新环境

`bash` 调用包内助手。`setup` 用 Python 3.12 锁创建 `env/`，核对安装来源并将快捷入口放在当前目录。若 Conda 提示确认，检查目标后输入 `y`。选择 3.11 时，在末尾加 `--py311`。

<!-- run:setup -->

```bash
bash release/incfinder-0.5.0rc2.post21/tutorial.sh setup
```

```text
Installed 0.5.0rc2.post21 …
Ready: env/  tutorial.sh
```

### 进入本次环境

`source` 在当前 Bash 中激活 `env/`，为当前运行指定目录。重新打开终端后，回到这个 `IncFinder/`，再执行这一条。

<!-- run:environment -->

```bash
source tutorial.sh
```

```text
incfinder 0.5.0rc2.post21
```

### 首次下载时登录

先取得模型读取权限。`hf auth login` 只在个人终端交互登录。不要在命令或回执中写令牌。已核验缓存可跳过这一步。

<!-- run:login -->

```bash
hf auth login
```

```text
按提示输入令牌。确认登录成功后继续。
```

### 下载并校验模型

`check` 先检查 GPU，再准备 `models/`、验证模型摘要并自检。中断后保留同一目录并重试本条。总量约 27.36 GB，下方为此版本的关键进度行。

<!-- run:check -->

```bash
bash tutorial.sh check
```

```text
GPU Tesla V100-SXM2-16GB
… 0/5 …
… 5/5 …
Downloaded 27355546503 B
Reused 0 B
Model SHA-256 …
Doctor PASS
```

缓存完整时看 `Downloaded 0 B` 和 `Reused 27355546503 B`。补传时按实际字节数核对。

### 验证官方示例

`example` 运行随包示例，校验两条记录并显示本次 CSV。

<!-- run:example -->

```bash
bash tutorial.sh example
```

```text
2/2 OK
output/official/inc_results.csv
```

## 2　准备输入

配置前只列相关路径。

```text
IncFinder/
├── env/
├── tutorial.sh
└── output/official/
```

### 复制固定示例

`inputs` 只复制随包练习，并核对两份文件的 SHA-256。已有同名文件时停止。

<!-- run:inputs -->

```bash
bash tutorial.sh inputs
```

```text
inputs/02_lengths.fasta …
```

配置后，也是运行 `predict` 前的状态。

```text
IncFinder/
├── inputs/
│   └── 02_lengths.fasta
└── output/
    └── official/
```

<a id="predict"></a>

## 3　运行 predict，任选一条路径

### A　随包脚本

`predict` 打印实际调用的完整命令，再把结果写入 `output/script/`。参数含义见 B。

<!-- run:script -->

```bash
bash tutorial.sh predict
```

```text
$ incfinder predict --input inputs/02_lengths.fasta --model NT_V3 --device cuda --length-mode weighted --output output/script
Run …
Manifest SHA-256 …
output/script/sequence_results.csv
```

### B　原生命令

`predict` 运行预测。`--input` 选择示例，`--model` 指定随包支持的模型，`--device` 使用 GPU，`--length-mode weighted` 按原始记录汇总，`--output` 指向新的独立目录。

<!-- run:native -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/native
```

```text
Main table: …/output/native/sequence_results.csv
… "run_id": "…"
```

运行后示例为 A。选择 B 时目录名为 `native/`，后续命令的最后一个参数也改为 `native`。每次只看本次 `Main table:` 或 `Output:` 对应的目录。已有结果时换新工作目录。

```text
IncFinder/
├── inputs/02_lengths.fasta
├── run-records/…/run.json
└── output/
    ├── official/
    └── script/
        ├── sequence_results.csv
        ├── inc_predictions.xlsx
        ├── run_summary.json
        └── artifact_manifest.json
```

## 4　核对结果

### 对照主表和工作簿

`view` 先校验本次运行标识与独立清单，再比较两张表的关键列。`script` 明确选择 A 的结果。

<!-- run:view -->

```bash
bash tutorial.sh view script
```

```text
Run …
output/script/sequence_results.csv
output/script/inc_predictions.xlsx Sequence_results
demo_10001 | predicted | 0 | …
demo_120 | skipped_below_minimum | NA | …
demo_11000_tailN | incomplete | NA | …
demo_10001_copy | predicted_duplicate | 0 | …
Matching rows 4
```

`predicted_label_count` 为 `0` 表示本次判定没有命中，`NA` 表示没有完整判定。`candidate_labels` 保存未入选候选，`incomplete_fragment_labels` 保存全长未完成时的片段支持。两列均不增加命中数。

### 回查第一条记录

`trace` 按原始行号 0 打开记录。`script` 选 A，两段仍对应同一条原始记录。

<!-- run:trace -->

```bash
bash tutorial.sh trace script
```

```text
demo_10001 fragments 2
… 1 5000 …
… 5001 10001 …
```

## 5　体验一次可恢复错误

### 模拟目标已被占用

`conflict` 为 A 建立空的冲突目录后尝试另存报告。仅这一步预期失败，核对退出码后继续。

<!-- run:conflict -->

```bash
bash tutorial.sh conflict script
```

```text
… already exists …
Exit 2
```

### 换新目录重试

`recover` 为 A 另存工作簿，不改动旧目录。

<!-- run:recover -->

```bash
bash tutorial.sh recover script
```

```text
output/script-recovered/inc_predictions.xlsx
```

### 留存本次标识

`receipt` 打印 A 的版本、包摘要、输入摘要和运行标识。由你填写观察结果。

<!-- run:receipt -->

```bash
bash tutorial.sh receipt script
```

```text
Archive SHA-256 …
Entry script
Input SHA-256 …
Official run …
Current run …
Observations and decision: ____________________
```

## 进一步阅读

普通结果看 `inc_results.csv` 和 `Inc_result`，加权主表看 `sequence_results.csv` 和 `Sequence_results`。工作簿另含 `Stage1`、`Stage2_probability` 和 `Inc_prediction`。汇总中的 `predicted_records`、`incomplete`、`skipped_below_minimum` 分别统计判定、未完成和过短记录。`duplicates` 标记重复数，避免重复计入总数。

[更多练习与独立复算](practice.zh-CN.md) · [操作参考](operating.zh-CN.md)
