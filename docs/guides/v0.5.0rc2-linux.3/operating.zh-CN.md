# Linux 安装、输入检查和批量预测

便携启动器下载大文件前，先检查系统命令、OpenSSH 签名验证能力、glibc、目录权限和磁盘。使用可写的安装及结果目录。首次安装预留至少 3 GiB 软件空间、60 GB 模型空间，另留结果空间。两个目录位于同一文件系统时，计入两项空间。已有完整模型可用绝对路径设置 `INCFINDER_MODEL_DIR`。

```bash
./incfinder-start check
```

成功显示 `Installation preflight passed.`，随后执行首页的安装步骤。原生实测平台是 Ubuntu 22.04.5 LTS、x86-64 CPU、glibc 2.35。本检查通过表示环境满足启动前检查项；模型的逐文件校验在安装时执行。

## 使用 Conda

从本版本 [Release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.3) 按首页步骤验签并核对 Linux Conda 附件的 SHA-256，再解压，进入含 `install.sh` 及 `environments/linux-64.lock` 的目录。已有依赖兼容的环境时，先激活它并执行以下操作。第一条命令检查目标环境、列出依赖问题并试算离线安装，第二条才安装。

```bash
bash install.sh --check
bash install.sh
command -v incfinder
incfinder version
```

尚无兼容环境时，从当前已验签包的锁文件创建独立环境。首次创建需要访问锁中列出的软件源，完整的本地 Conda 缓存也可用于离线创建。选择未使用的环境名。

```bash
conda create \
  --name incfinder-linux3 \
  --file environments/linux-64.lock
conda activate incfinder-linux3
bash install.sh --check
bash install.sh
incfinder version
```

预期为 `incfinder 0.5.0rc2.post5`。完成后按本版指南准备模型并运行示例。[Conda 环境创建](https://docs.conda.io/projects/conda/en/stable/commands/create.html) · [Conda 安装参数](https://docs.conda.io/projects/conda/en/stable/commands/install.html)

## CPU 用时与内存

在一台共享的 Ubuntu 22.04.5 x86-64 CPU 主机上，每种输入各运行两次，编码线程数为 4，RF jobs 为 1，batch size 为 1。每次均启动新进程。模型已安装并校验，操作系统已缓存模型文件。计时包括预测和标准格式导出。

| 引擎 | FASTA 记录 | 第一层通过 | 用时（秒） | 采样进程树 RSS 峰值（GB） | 吞吐（bp/s） |
|---|---|---:|---|---|---|
| 0.5.0rc2.post5 | 1 条，200 bp | 0/1 | 106.83–109.63 | 3.819–3.824 | 1.82–1.87 |
| 0.5.0rc2.post4 | 1 条，200 bp | 0/1 | 108.84–118.90 | 3.697–3.714 | 1.68–1.84 |
| 0.5.0rc2.post4 | 2 条，889 与 901 bp | 1/2 | 147.48–149.88 | 45.50–45.75 | 11.94–12.14 |

短输入取自官方 FASTA 首条记录的前 200 bp，双记录输入为完整官方 FASTA。六次运行中，专用临时目录的采样峰值均为 67,584 字节。每约 0.4 秒汇总一次进程树 RSS，1 GB 按 10⁹ 字节换算，共享页可能跨进程重复计入。最低内存和操作系统冷启动耗时仍缺实测。本版官方双记录输入的补充实测见[发行说明](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.3)。

## 输入合同

| 检查项 | 接受的输入及校验 |
|---|---|
| 格式与压缩 | FASTA、FASTQ 均可含多条记录。`.gz` 后缀按 gzip 解压；记录顺序决定结果行序。 |
| 字符与 ID | 序列可用大写或小写 A/C/G/T/N，全部为 N、非法碱基、空序列或同一文件首个 header token 重复都会报错。ID 后可以有描述文字。 |
| 长度 | 已验证范围为 200–10,000 bp。越界默认拒绝；接受研究性越界输入需要显式选择，并保留结果中的标记。 |
| FASTQ 质量 | 序列和质量字符串长度必须相同，质量字符为可打印 ASCII 33–126。质量分值不参与预测。 |
| 路径 | 文件名允许空格，在 shell 中用引号。每次 `predict` 接收一个输入文件和一个尚不存在的输出目录。 |

在有可读模型目录和可写输出父目录时，可先检查输入及资源计划。把示例路径替换为自己的路径，`--output` 指向尚不存在的位置。该命令不创建预测输出。

```bash
incfinder predict "my reads.fastq.gz" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/input-check" \
  --allow-encoder-drift \
  --dry-run
```

## 顺序运行多个文件

使用本目录的 [batch_predict.py](batch_predict.py)。在已安装 IncFinder 的 Python 环境中准备 UTF-8 文本清单，每行填写一个文件路径，空行跳过。相对路径基于清单所在目录，清单内路径直接写原名。下列示例保留了文件名中的空格。

```bash
printf '%s\n' 'sample A/reads.fasta' 'sample B/reads.fastq.gz' > inputs.txt
python -B batch_predict.py inputs.txt \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/batch-results" \
  --allow-encoder-drift
```

按清单顺序运行，每个条目使用单独的编号目录。`runs.tsv` 给出输入、SHA-256、运行状态、退出码、Run ID（若生成）、结果及日志路径。`failed.tsv` 列出失败原因。已有批次目录会被拒绝，同一清单中的重复路径记作失败且跳过计算。其余文件继续运行，有失败时批次退出码为 1。修正问题后，把要重试的输入写入新清单并选择新批次目录。原始序列使用 CPU、ct、batch size 1、4 个线程、1 个 RF worker，科学状态为 `RESEARCH_PREVIEW`。
