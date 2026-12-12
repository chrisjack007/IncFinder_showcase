# 安装 IncFinder linux.17

[English](install.en.md)

在 Linux x86-64 的 Bash 中运行。需要 Conda 和兼容 CUDA 12.9 的 NVIDIA 驱动。固定链接安装签发引擎 `0.5.0rc2.post18` 和 Python 3.12 的锁定依赖。

## 创建新环境

```bash
conda create \
  --name incfinder-linux17 \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.17/linux-64.lock"
```

```bash
conda activate incfinder-linux17
incfinder version
```

如果用户目录中另装了 Python 包，激活环境后可在当前终端执行 `export PYTHONNOUSERSITE=1` 和 `unset PYTHONPATH`。预测和回放使用同一环境，避免用户目录中的 NumPy 覆盖锁定版本。

版本回显应包含 `0.5.0rc2.post18`。下次分析前执行 `conda activate incfinder-linux17`。

## 安装到已有环境

先激活用于 IncFinder 的兼容环境。该命令将环境依赖对齐到同一份锁。

```bash
conda install \
  --prefix "$CONDA_PREFIX" \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.17/linux-64.lock"
incfinder version
```

已有 Python 3.11 环境请把命令中的锁文件名换成 [`linux-64-py311.lock`](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.17/linux-64-py311.lock)。

模型单独准备。复现完整教程时，从[正式附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.17)取得示例、合同和四个辅助脚本，按[中文指南](README.zh-CN.md#conda-install)验签并解压。安装来源和摘要见[渠道清单](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.17/channel-manifest.json)。
