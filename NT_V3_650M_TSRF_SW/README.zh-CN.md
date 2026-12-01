# IncFinder 0.5.0rc2

IncFinder 为每条输入记录报告候选质粒不相容群标签。推荐启动器为 **v0.5.0rc2-dist.1**，原生 Linux 的 CLI 安装器为 **v0.5.0rc2-installer.2**，两者均使用 **0.5.0rc2** 引擎。

## 原生 Linux x86-64

- **使用官方启动器。** 在启动器的 `run` 后传入用双引号括起的 FASTA 或 FASTQ 路径。本次 CSV 和 Excel 的完整路径由启动器打印，位于家目录的 `IncFinder/results/v0.5.0rc2-dist.1/linux/` 下。[启动器安装和个人文件分析](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/linux.zh-CN.md#first-install)
- **使用已激活的 Conda 环境。** 沿用自己已激活、依赖兼容的环境。Conda 将该环境的位置写入 Bash 变量 `$CONDA_PREFIX`。在已验签的 Linux 安装包解压目录中，也就是这份 README 所在的目录，运行下列命令。输出的可执行文件应位于该环境的 `bin` 目录。[安装、模型校验及个人文件分析](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/linux.zh-CN.md#conda-install)

```bash
bash ./install.sh &&
  test "$(command -v incfinder)" = "$CONDA_PREFIX/bin/incfinder" &&
  command -v incfinder && incfinder version
```

包内官方示例为 `examples/sample.fasta`。分析个人文件时，将带双引号的原文件路径传给 `incfinder predict`，用 `--output` 指定尚未创建的输出目录。本次的 `inc_results.csv` 和 `inc_predictions.xlsx` 都在该目录中。教程会为每次分析创建独立运行目录。首次下载模型需本人取得官方 NTv3 仓库访问权限并登录；已有模型可以校验后复用。

[Windows](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/windows.zh-CN.md) · [Windows 宿主 Docker](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-windows.zh-CN.md) · [Linux 宿主 Docker](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-linux.zh-CN.md) · [模型卡](docs/MODEL_CARD.zh-CN.md) · [输出表](docs/output_policy.md) · [许可证](LICENSE)
