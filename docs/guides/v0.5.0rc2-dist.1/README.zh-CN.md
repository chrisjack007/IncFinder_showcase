# IncFinder 安装与使用 · v0.5.0rc2-dist.1

**简体中文** · [English](README.md)

选择运行启动器的环境。每篇教程从下载、配置和官方示例开始，带你分析自己的 FASTA 或 FASTQ，最后打开这一次生成的 CSV。

| 运行方式 | 打开对应教程 |
|---|---|
| Windows x86-64 | [Windows 本机](windows.zh-CN.md) |
| 原生 Linux x86-64 | [Linux 本机或远程终端](linux.zh-CN.md) |
| Docker · Linux/amd64 容器 | [Windows 宿主](docker-windows.zh-CN.md) · [Linux 宿主](docker-linux.zh-CN.md) |

首次运行建议为模型准备预留 60 GB。完整模型约 27.36 GB，启动器另需软件包和运行环境空间。两个 NTv3 仓库都需要官方访问权限。示例默认使用 CPU。 [权重授权](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [实现授权](https://huggingface.co/InstaDeepAI/ntv3_base_model)

软件预发行 `v0.5.0rc2-dist.1` 使用 `0.5.0rc2` 引擎。通过菜单 `2` 验证官方示例，通过菜单 `3` 分析个人数据。对照两次终端打印的 `CSV:` 路径，可以在各自的运行目录中找到结果。 [软件发行](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [RF 模型发行](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1) · [练习 FASTQ](examples/own-reads.fastq)

原版 `v0.5.0rc2` 的手动 Conda 安装和科研复算分别见 [原版安装说明](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2/README.zh-CN.md) · [科研溯源发行](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)。

[dist.1 图文指南](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/screenshots/guide.zh-CN.html) · [Windows 与 Linux 单人复核](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/manual-review/) · [原版 rc2 图文指南](https://chrisjack007.github.io/IncFinder_showcase/docs/rc2/guide.zh-CN.html)
