# IncFinder 安装与使用 · v0.5.0rc2-dist.1

**简体中文** · [English](README.md)

按平台选择教程。每篇教程从下载、配置和官方示例开始，带你分析自己的 FASTA 或 FASTQ，最后打开这一次生成的 CSV。

<!-- platform-guides -->

- [Windows](windows.zh-CN.md)
- [原生 Linux · 使用官方启动器首次运行](linux.zh-CN.md#first-install)
- [原生 Linux · 将 incfinder 安装到已激活的 Conda 环境](linux.zh-CN.md#conda-install)
- [Docker（Windows 宿主）](docker-windows.zh-CN.md)
- [Docker（Linux 宿主）](docker-linux.zh-CN.md)

<!-- /platform-guides -->

首次运行建议为模型准备预留 60 GB。完整模型约 27.36 GB，启动器另需软件包和运行环境空间。两个 NTv3 仓库都需要官方访问权限。示例默认使用 CPU。 [权重授权](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [实现授权](https://huggingface.co/InstaDeepAI/ntv3_base_model)

软件预发行 `v0.5.0rc2-dist.1` 使用 `0.5.0rc2` 引擎。通过菜单 `2` 验证官方示例，通过菜单 `3` 分析个人数据。对照两次终端打印的 `CSV:` 路径，可以在各自的运行目录中找到结果。 [软件发行](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [RF 模型发行](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1) · [练习 FASTQ](examples/own-reads.fastq)

[历史版本与复现](../../history/README.zh-CN.md)
