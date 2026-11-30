# 下载一个对应平台的启动器

IncFinder `v0.5.0rc2-dist.1` 使用 `0.5.0rc2` 推理引擎。按打开启动器的宿主机选择下列文件。

| 宿主机 | 下载文件 | 打开方式 |
|---|---|---|
| Linux x86-64 / WSL2 x86-64 | [incfinder-start-0.5.0rc2-dist.1-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | 在 Bash 中使用下方命令。 |
| Windows x64 | [incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) | 双击下载的 .exe。 |

**Docker** 使用宿主机的启动器。Windows 宿主机打开 .exe，Linux 宿主机运行 Linux 可执行文件。先启动支持 Linux/amd64 容器的 Docker 引擎，再在启动器第一个“运行方式”提示输入 **2**。原生 Linux、WSL2 和 Windows 本机运行均在这里按 **Enter**。

### 在 Linux 或 WSL2 启动

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64  # 将公开启动器下载到当前目录。
```

```bash
chmod +x incfinder-start-0.5.0rc2-dist.1-linux-amd64  # 给下载文件添加执行权限。
```

```bash
./incfinder-start-0.5.0rc2-dist.1-linux-amd64  # 打开启动器，选择运行方式。
```

[已有官方模型？直接看菜单 4](#models) · [原版 rc2 手动 Conda 安装](#advanced) · [English](guide.en.md)

<a id="demo"></a>

## 菜单 2 · 安装并核对随包样例

在**操作菜单**输入 **2**（安装并试跑）。启动器会取得并校验配套运行包，然后准备模型。首次安装建议在模型所在文件系统预留 60 GB，官方模型文件约 27.36 GB。先用同一 Hugging Face 账号取得 NTv3 权重和基础实现两个仓库的访问权，再按登录提示操作。两级随机森林使用独立发行 `rf-0.5.0rc2.1`。[NTv3 权重授权](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [基础实现授权](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [RF 发行页](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1)

原生 Linux 实测成功时出现下行。中英文指南都保留公开启动器实际显示的双语提示。

> 官方示例核验通过 / Official example verified: 2/2 · linux · CPU · ct

`2/2` 表示两条样例记录均与所选平台的签名参考一致，核对项包括输入顺序、概率和最终判定。`CPU` 是编码设备，`ct` 使用发行版的逐类阈值。CSV 第二条记录的 `gate_pass=0`，结果为 `Inc Unclassified`。

| Header | gate_pass | Result |
|---|---:|---|
| `test_frag_000000001` | 1 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 0 | `Inc Unclassified` |

在输出中找到 **`CSV:`**，复制它后面的完整路径。`RESULT_DIR` 给出这次运行在宿主机上的目录。Windows 用户可将 CSV 路径粘贴到文件资源管理器打开。在同一 Linux 服务器另开一个终端，可执行下面两条命令。

```bash
read -r -p "请粘贴 CSV 路径并回车：" csv  # 读入本次运行打印的文件路径，可保留其中的空格。
```

```bash
head -n 3 -- "$csv"  # 读取 CSV 表头和前两条记录。
```

[打开 dist.1 原生 Linux 菜单 2 的实测 CSV](examples/demo/inc_results.csv)

默认结果根目录是 `~/IncFinder/results/v0.5.0rc2-dist.1/<平台>/`。这次样例的 CSV 路径末尾是 `run-20261126-223349-1333f69611cf/inc_results.csv`。在自己的设备上，以终端打印的完整路径为准。

<a id="own"></a>

## 菜单 3 · 分析自己的 FASTA 或 FASTQ

回到**操作菜单**，输入 **3**。在“文件路径”提示中粘贴一份 FASTA 或 FASTQ 的完整路径。通过 Termius 操作时，应填服务器上的文件路径；Docker 用户填宿主机路径。Windows 用户也可直接按 Enter 打开文件选择框。

分析结束后，复制这一次新打印的 **`CSV:` 路径**，按上节的方法打开。每次预测各有一个 `run-…` 目录，里面的文件都叫 `inc_results.csv`。实测自有 FASTQ 的两行依次是 `read-z` 和 `read-a`。分析自己的文件时，可用 `Header` 列与输入顺序对照。

[打开 dist.1 原生 Linux 菜单 3 的 FASTQ 实测 CSV](examples/own-fastq/inc_results.csv)

这次 FASTQ 的 CSV 路径末尾是 `run-20261126-224437-388e6752ccff/inc_results.csv`。自有输入使用科研预览，运行摘要保留 `RESEARCH_PREVIEW / NOT_ESTABLISHED` 状态。菜单 2 的 `2/2` 专门核对随包样例。

<a id="models"></a>

## 菜单 4 · 选择已有模型目录

首次试跑前，在操作菜单输入 **4**（配置），再在配置菜单输入 **10**（官方模型目录）。在“值或路径”处粘贴模型根目录的完整路径，该目录下应能看到 `rf/` 和 `ntv3/`。Docker 在这里同样使用宿主机路径。

在“默认保存”提示处按 **Enter**，供后续运行沿用。启动器核对官方模型 SHA-256 后，会打印“已保存”和配置文件路径。若提示模型目录不完整，请检查选中的是否为这两个子目录共同的上一级目录。回到菜单 **2** 核对官方样例，已完成安装的设备也可进入菜单 **3**。

<a id="advanced"></a>

## 高级入口 · 原版 rc2 与研究候选版

[从服务器家目录手动安装原版 rc2（Conda）](../../IncFinder_0.5.0rc2/截图指南发布稿/tutorial.zh-CN.md#linux-cli-fresh)

| 功能或资料 | 适用版本 |
|---|---|
| [用 plan 预检安装](../../IncFinder_0.5.0rc2/截图指南发布稿/tutorial.zh-CN.md#linux-script-reuse) | 原版 rc2 本地单语启动器构建。公开 dist.1 使用本文的安装试跑、分析和配置菜单。 |
| [首次 setup 后的原生 B](../../IncFinder_0.5.0rc2/截图指南发布稿/cli.zh-CN.md#native-b) | 本地原生 CLI 候选版 `0.5.0rc2+cli.1` |
| [分别调整两级随机森林阈值](../../IncFinder_0.5.0rc2/截图指南发布稿/research.zh-CN.md#tune-both) | 本地研究候选版 `0.5.0rc2+research.1` |
| [历史原生 A 实测的四份报告](../../IncFinder_0.5.0rc2/截图指南发布稿/usage.zh-CN.md#files) | `0.5.0rc2+cli.1` · `ct` · `d7ec94b4-e003-4e6f-b261-5db06e98ec12` |

历史 1,024 条 CPU/GPU 对照在同一台 V100 主机的同一环境中运行原版 rc2 CLI。使用 PyTorch 2.11.0+cu126、FP32、`ct`、批大小 1、4 个线程、1 个 RF 任务。公开启动器使用 CPU。原基准页另列官方 CPU 锁环境基线及预计算特征的运行条件。 [原基准与测量方法](../../IncFinder_0.5.0rc2/截图指南发布稿/benchmark.zh-CN.md#performance)

<a id="evidence"></a>

## 验收与发行依据

公开门禁覆盖 Windows、WSL2、原生 Linux 和 Docker，四端全部通过。每端记录首次样例、断网重复样例和单独的 FASTQ 运行。上面两份可打开的 CSV 均来自原生 Linux 的 dist.1 回执。

[四端运行编号与 CSV 摘要](verification.json) · [公开发行附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [固定提交 71ff680 的版本与附件定义](https://github.com/chrisjack007/IncFinder_showcase/blob/71ff680bdce589598c1d2ba401efc0d4ec0197f2/launcher/distribution.json)
