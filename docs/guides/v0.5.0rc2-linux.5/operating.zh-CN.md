# Linux 安装、输入检查和批量预测

便携启动器下载大文件前，先检查系统命令、OpenSSH 签名验证能力、glibc、目录权限和磁盘。使用可写的安装及结果目录。首次安装预留至少 3 GiB 软件空间、60 GB 模型空间，另留结果空间。两个目录位于同一文件系统时，计入两项空间。已有完整模型可用绝对路径设置 `INCFINDER_MODEL_DIR`。

<!-- step:preflight needs:setup expect:Installation preflight passed. -->

```bash
./incfinder-start check
```

成功显示 `Installation preflight passed.`，随后执行首页的安装步骤。原生实测平台是 Ubuntu 22.04.5 LTS、x86-64 CPU、glibc 2.35。本检查通过表示环境满足启动前检查项；模型的逐文件校验在安装时执行。

## 使用 Conda

从本版本 [Release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.5) 按首页步骤验签并核对 Linux Conda 附件的 SHA-256，再解压，进入含 `install.sh` 及 `environments/linux-64.lock` 的目录。已有依赖兼容的环境时，先激活它并执行以下操作。第一条命令检查目标环境、列出依赖问题并试算离线安装，第二条才安装。

<!-- step:install-existing needs:preflight expect:incfinder 0.5.0rc2.post7 -->

```bash
bash install.sh --check
bash install.sh
command -v incfinder
incfinder version
```

尚无兼容环境时，从当前已验签包的锁文件创建独立环境。首次创建需要访问锁中列出的软件源，完整的本地 Conda 缓存也可用于离线创建。选择未使用的环境名。

<!-- step:install-locked needs:preflight expect:incfinder 0.5.0rc2.post7 -->

```bash
conda create \
  --name incfinder-linux4 \
  --file environments/linux-64.lock
conda activate incfinder-linux4
bash install.sh --check
bash install.sh
incfinder version
```

预期为 `incfinder 0.5.0rc2.post7`。完成后按本版指南准备模型并运行示例。[Conda 环境创建](https://docs.conda.io/projects/conda/en/stable/commands/create.html) · [Conda 安装参数](https://docs.conda.io/projects/conda/en/stable/commands/install.html)

## CPU 用时与内存

在共享的 Ubuntu 22.04.5 x86-64 主机（Xeon Platinum 8173M）上，每档取一条固定输入，独立启动三个进程。各次均使用冻结模型、4 个 CPU 线程、1 个 RF job、batch size 1 及 ct 阈值，每次使用独立的结果、运行记录和临时目录。耗时包括推断和请求的结果导出。

| 长度（bp） | 运行数 | 耗时（秒） | 峰值 RSS（GB） | 临时盘峰值（KiB） | bp/s | 运行前第二层模型页驻留率（%） |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 3 | 106.83–500.79 | 3.82–3.90 | 72.00–72.00 | 0.40–1.87 | 81.40–100.00 |
| 1000 | 3 | 112.48–114.49 | 3.79–3.95 | 72.00–72.00 | 8.73–8.89 | 100.00–100.00 |
| 5000 | 3 | 113.68–126.17 | 3.64–3.91 | 76.00–76.00 | 39.63–43.98 | 100.00–100.00 |
| 10000 | 3 | 124.55–132.62 | 3.99–4.08 | 80.00–80.00 | 75.40–80.29 | 100.00–100.00 |

200 bp 输入沿用官方 FASTA 的固定前缀。前两次测量使用早期候选，其实际运行文件、入口及 95 个锁定依赖与签发包相同，内层 Conda 包的 RECORD 登记有差异。其余十次使用 linux.3 签发实包。较长输入为确定性生成的长度对照。原始回执记录了各次的输入、模型、参数、缓存观测和导出文件摘要。[逐次测量与原始回执](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1)

RSS 按约 0.4 秒采样并合计进程树，共享页可能重复计入。临时盘按专用 TMPDIR 已分配字节采样，换算为 KiB。各次运行前均已安装模型，只观察缓存驻留率。冷启动耗时、最低物理内存和多条记录扩展性仍缺实测。

## 输入合同

| 检查项 | 接受的输入及校验 |
|---|---|
| 格式与压缩 | FASTA、FASTQ 均可含多条记录。`.gz` 后缀按 gzip 解压；记录顺序决定结果行序。 |
| 字符与 ID | 序列可用大写或小写 A/C/G/T/N，全部为 N、非法碱基、空序列或同一文件首个 header token 重复都会报错。ID 后可以有描述文字。 |
| 长度 | 已验证范围为 200–10,000 bp。越界默认拒绝；接受研究性越界输入需要显式选择，并保留结果中的标记。 |
| FASTQ 质量 | 序列和质量字符串长度必须相同，质量字符为可打印 ASCII 33–126。质量分值不参与预测。 |
| 路径 | 文件名允许空格，在 shell 中用引号。每次 `predict` 接收一个输入文件和一个尚不存在的输出目录。 |

超过 10,000 bp 时，需要同时显式允许域外输入，并将 `--max-length` 设置到足以容纳整条记录的值。长度检查通过只说明输入可接受，域外准确性仍缺少验证。

| 输入长度（bp） | 长度参数 | 长度检查 |
|---:|---|---|
| 150 | 默认（10000） | 拒绝 |
| 150 | `--allow-out-of-domain` | 通过 |
| 200 | 默认（10000） | 通过 |
| 10000 | 默认（10000） | 通过 |
| 100000 | `--allow-out-of-domain` | 拒绝 |
| 100000 | `--max-length 100000` | 拒绝 |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | 通过 |

对原始序列执行 dry-run 时，需提供完整且经核验的模型目录（编码器、两层 RF 与模型清单）、显式的科研预览许可，以及可写父目录下全新的输出路径。已有路径即便是空目录也会被拒绝。下面的命令预检输入，不产生预测结果。

<!-- step:input-check needs:install-existing/install-locked expect:preflight only -->

```bash
incfinder predict "my reads.fastq.gz" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/input-check" \
  --allow-encoder-drift \
  --dry-run
```

## 顺序运行多个文件

使用本目录的 [batch_predict.py](batch_predict.py)。在已安装 IncFinder 的 Python 环境中准备 UTF-8 文本清单，每行填写一个文件路径，空行跳过。相对路径基于清单所在目录，清单内路径直接写原名。下列示例保留了文件名中的空格。

<!-- step:file-list needs:input-check expect:runs.tsv -->

```bash
printf '%s\n' 'sample A/reads.fasta' 'sample B/reads.fastq.gz' > inputs.txt
python -B batch_predict.py inputs.txt \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/batch-results" \
  --allow-encoder-drift
```

按清单顺序运行，每个条目使用单独的编号目录。`runs.tsv` 给出输入、SHA-256、运行状态、退出码、Run ID（若生成）、结果及日志路径。`failed.tsv` 列出失败原因。已有批次目录会被拒绝，同一清单中的重复路径记作失败且跳过计算。其余文件继续运行，有失败时批次退出码为 1。修正问题后，把要重试的输入写入新清单并选择新批次目录。原始序列使用 CPU、ct、batch size 1、4 个线程、1 个 RF worker，科学状态为 `RESEARCH_PREVIEW`。

## 输入质控与固定样例

`incfinder input-qc FILE --details` 读取 FASTA、FASTQ 及 gzip 压缩文件，按原输入顺序记录 ID、长度和同方向重复情况，并核对重拼摘要。该命令不加载模型。

`incfinder example` 运行包内两条固定样例，默认选择 CUDA。`--format fasta` 和 `--format fastq` 选择输入格式，`--output` 指定新的输出目录。使用单独的 CUDA 编码环境时，用 `--encoder-python` 指定已安装同版引擎的解释器。显式选择 `--device cpu` 可在 CPU 上运行。便携包和 Conda 基础运行环境使用 CPU 依赖锁。

## Linux 平台验收范围

每行记录所引发行、平台和入口。PASS 表示有该阶段的通过回执，NOT_RUN 表示这份回执没有运行该阶段。启动器单独报告本次预检结果，矩阵外的组合显示为尚未验证。

| 平台及内核 | 入口 | 预检 | 安装 | 离线套件 | 实际模型推断 | 回执 |
|---|---|---|---|---|---|---|
| Ubuntu 22.04.5 LTS / native x86_64 glibc 2.35 | native / Conda 3.12 | PASS | PASS | NOT_RUN | PASS | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | native / Conda 3.12 / Conda 3.11 | PASS | PASS | NOT_RUN | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885706359) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | engine suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
| Ubuntu 24.04 / GitHub-hosted x86_64 glibc 2.39 | distribution suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
