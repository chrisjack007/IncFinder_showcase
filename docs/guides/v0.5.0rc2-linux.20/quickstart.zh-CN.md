# IncFinder 快速入门

[English](quickstart.en.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21`

第一次使用，先选[官方下载助手](install.zh-CN.md#auto)或[手动下载校验](install.zh-CN.md#manual)。解压后在 `IncFinder/` 工作目录继续。准备好已初始化 Conda 的 Bash、Linux x86-64、CUDA 12.9 兼容驱动和可用的 NVIDIA GPU。

以下摘录关键回显。路径、时间、标识和摘要以本次为准。遇到非预期错误立即停止。

已经安装过，可直接看[重连、识别构建和查看已有结果](operating.zh-CN.md#switch)。

<a id="setup"></a>

## 1　安装和自检

### 安装到新环境

`bash` 调用包内助手。`setup` 用 Python 3.12 锁创建 `env/`，核对安装来源并将快捷入口放在当前目录。使用 Python 3.11 时，在末尾加 `--py311`。在同一目录重复执行时，沿用原来的参数。只有安装包、环境和依赖都通过核验才会复用。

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

`check` 检查 GPU、校验模型文件并运行 IncFinder 自检。首次下载时，任务进度从 `任务 0/5` 更新到 `任务 5/5`。下方是空缓存一次下载完成后的摘要，GPU 型号以本机为准。

<!-- run:check -->

```bash
bash tutorial.sh check
```

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 27.36 GB
Reused: 0 B
Model integrity: PASS
IncFinder self-check: PASS
```

完整复用已核验的模型时，摘要如下。

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 0 B
Reused: 27.36 GB
Model integrity: PASS
IncFinder self-check: PASS
```

两项均显示 `PASS` 再继续。中断后在原目录重试。`Downloaded` 只算本次新增下载，`Reused` 只算已核验的模型文件。续传缓存单独计入记录。

每次成功自检都会在 `output/self-check-*.json` 保存模型清单的完整 SHA-256 和精确字节数。终端按十进制显示，1 GB 等于 10 亿字节。

### 验证官方示例

`example` 运行随包示例，校验两条记录并显示本次 CSV。再次执行会重新校验，通过后显示 `Reused verified official example` 和原运行编号。

<!-- run:example -->

```bash
bash tutorial.sh example
```

```text
2/2 OK
Official run …
output/official/sequence_results.csv
```

## 2　准备输入

配置前只列相关路径。

```text
IncFinder/
├── env/
├── tutorial.sh
├── output/self-check-….json
└── output/official/
```

### 复制固定示例

`inputs` 只复制随包练习，并核对两份文件的 SHA-256。同名且内容一致时显示 `Reused verified input`。内容不同时停止并保留原件。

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
    ├── self-check-….json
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
IncFinder 0.5.0rc2.post21
Run: …
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: … min … sec
output/script/sequence_results.csv
output/script/inc_predictions.xlsx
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

两种入口共用准备步骤。选 B 后，后续练习把 `script` 换成 `native`。看本次摘要末尾的主表路径，确认它和上方的 `Run` 属于同一次运行。下方目录树展示 A 的首次结果。

原生命令在终端显示短摘要，标准输出交给文件、管道或调用程序时自动返回一个 JSON 对象。可用 `--summary` 或 `--json` 指定一种显示方式。进度、交互提示和错误写入标准错误，保存 JSON 时请将两个输出流分开。脚本在内部读取 JSON，屏幕上只打印一次短摘要。

```text
IncFinder/
├── inputs/02_lengths.fasta
├── run-records/…/run.json
└── output/
    ├── self-check-….json
    ├── official/
    └── script/
        ├── sequence_results.csv
        ├── inc_predictions.xlsx
        ├── scoring/
        └── details/
            └── 07_provenance/
                ├── run_summary.json
                └── artifact_manifest.json
```

### 再次运行同一条命令

程序只检查你指定的输出目录。看到下方提示，输入 `1` 复用原结果，输入 `2` 重新计算并另存，输入 `q` 取消。

菜单前先看标准错误上的 Operation UTC、Current software、Result origin 和 Verification。原始生成时间属于旧运行，复用核验耗时不含等候选择的时间。

```text
Verified output: …/output/script
ID: …
1  Reuse verified results
2  Recalculate in a new directory
Choose [1/2] or q to cancel:
```

选 `1` 后保留原编号。选 `2` 后按新路径和新编号查看，原件仍在。下次再执行原命令，仍检查原来指定的目录。省略原生命令的 `--output` 时每次新建目录，不查找旧结果。

后台运行且已存在匹配结果时，需提前加 `--if-exists reuse` 或 `--if-exists rerun`。未指定时任务停止。校验失败时请保留原目录，核对输入和安装包，或为新任务指定另一个输出位置。

复用后看 Reuse verification，另算后看新目录。详见[查看已有运行](operating.zh-CN.md#history)。

## 4　核对结果

### 对照主表和工作簿

`view` 先校验本次运行标识与独立清单，再比较两张表的关键列。`script` 明确选择 A 的结果。

<!-- run:view -->

```bash
bash tutorial.sh view script
```

```text
Run …
Manifest SHA-256 …
output/script/sequence_results.csv
output/script/inc_predictions.xlsx Sequence_results
record_id | length_mode | status | predicted_label_count | candidate_labels | incomplete_fragment_labels | fragment_support_reason
demo_10001 | weighted | predicted | 0 |  |  |
demo_120 | weighted | skipped_below_minimum | NA | NA |  | below_minimum_length
demo_11000_tailN | weighted | incomplete | NA | NA | NA | full_length_incomplete
demo_10001_copy | weighted | predicted_duplicate | 0 |  |  |
Matching rows 4
```

`predicted_label_count` 为 `0` 表示本次判定没有命中，`NA` 表示没有完整判定。`candidate_labels` 保存未入选候选，`incomplete_fragment_labels` 保存全长未完成时的片段支持。两列均不增加命中数。这里的 `demo_11000_tailN` 未完成全长判定，也没有可列出的片段支持，故 `incomplete_fragment_labels` 显示 `NA`。跳过的 `demo_120` 在这一列留空。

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

## 5　可选的验收与排障练习

处理自己的输入时，到上一步找到结果就可以结束。下面用固定练习演示保护已有目录、另存工作簿和记录验收信息。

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

`recover` 为选定的结果另存工作簿。重复恢复时使用新的目录，以屏幕输出为准。

<!-- run:recover -->

```bash
bash tutorial.sh recover script
```

```text
output/script-recovered/inc_predictions.xlsx
```

### 仅验收或排障时打印练习回执

`receipt` 读取已选中的练习运行，核对输入、安装包和运行记录，方便将问题与对应文件关联。A 用 `receipt script`，B 用 `receipt native`。想核对两种入口时才分别执行两条。该操作只打印信息，不预测、不上传、不替你填写结论。

<!-- run:receipt -->

```bash
bash tutorial.sh receipt script
```

```text
Run …
Manifest SHA-256 …
Unsigned candidate …
Archive SHA-256 …
Installed 0.5.0rc2.post21 …
Practice acceptance and troubleshooting only. No prediction or submission.
Entry script
Input SHA-256 …
Official run …
Current output output/script
Current run …
Observations and decision: ____________________
```
在 B 路径运行 `bash tutorial.sh receipt native`，查看 `Entry native` 和 `Current output output/native`。重算后路径会带新后缀。若校验中止，请保留错误和原目录。

自己的数据用 `incfinder predict` 直接选择输入文件和输出目录。保留本次摘要显示的主表、整个结果目录和独立的运行记录。需要核对时对实际结果目录执行 `incfinder results inspect`。教程的 `receipt` 不接收自有文件路径。

## 进一步阅读

两种模式都从 `sequence_results.csv` 或工作簿的 `Sequence_results` 开始。`length_mode` 给出 `direct` 或 `weighted`。工作簿的 `Stage1`、`Stage2_probability`、`Inc_prediction`、`Inc_result` 对应 `scoring/` 下的四张评分表。第四张 `inc_results.csv` 在加权模式中按实际参评片段计行。

`details/07_provenance/run_summary.json` 的 `weighted.counts` 给出完成数 `predicted_records`、未完成数 `incomplete` 和跳过数 `skipped_below_minimum`。重复数 `duplicates` 已计入对应状态。

[更多练习与独立复算](practice.zh-CN.md) · [操作参考](operating.zh-CN.md)
