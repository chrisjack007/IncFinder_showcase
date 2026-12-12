# 安装 IncFinder linux.20

## 从本地安装包安装与核验

验收候选版时，解压收到的本地安装包，在解压目录内打开终端。公开下载和签名验证步骤适用于已签发的版本。

```bash
export PYTHONNOUSERSITE=1
unset PYTHONPATH
conda create \
  --name incfinder-5s-311 \
  --file environments/linux-64-py311.lock
conda activate incfinder-5s-311
bash install.sh --check
bash install.sh
incfinder version

conda create \
  --name incfinder-5s-312 \
  --file environments/linux-64.lock
conda activate incfinder-5s-312
bash install.sh --check
bash install.sh
incfinder version
```

两套环境都应显示 `incfinder 0.5.0rc2.post21`。环境名如已占用，请分别改用新名称。核对安装包和模型目录，分开保留两套输出和运行记录。

加权模式恢复后保留成功行。失败片段的判定为 `NA`，受影响的原记录及其重复记录标为 `incomplete`。部分失败时，NPZ 配套元数据的 `failed_rows` 从 0 开始标记失败行，缺失判定在浮点数组中记为 NaN。正常未通过门控的行仍是有效结果。回放时核对实际 CUDA 精度。缺少该字段的旧 GPU 结果仍可读取，不能据此确认精确回放。

## 签发后通过公开渠道安装

[English](install.en.md)

在 Linux x86-64 的 Bash 中运行。需要 Conda 和兼容 CUDA 12.9 的 NVIDIA 驱动。签发并发布后，使用固定链接安装引擎 `0.5.0rc2.post21` 和 Python 3.12 的锁定依赖。

## 创建新环境

```bash
conda create \
  --name incfinder-linux20 \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64.lock"
```

```bash
conda activate incfinder-linux20
incfinder version
```

如果用户目录中另装了 Python 包，激活环境后可在当前终端执行 `export PYTHONNOUSERSITE=1` 和 `unset PYTHONPATH`。预测和回放使用同一环境，避免用户目录中的 NumPy 覆盖锁定版本。

版本回显应包含 `0.5.0rc2.post21`。下次分析前执行 `conda activate incfinder-linux20`。

## 安装到已有环境

先激活用于 IncFinder 的兼容环境。该命令将环境依赖对齐到同一份锁。

```bash
conda install \
  --prefix "$CONDA_PREFIX" \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64.lock"
incfinder version
```

已有 Python 3.11 环境请把命令中的锁文件名换成 [`linux-64-py311.lock`](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64-py311.lock)。

模型单独准备。复现完整教程时，从[正式附件](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.20)取得示例、合同和四个辅助脚本，按[中文指南](README.zh-CN.md#conda-install)验签并解压。安装来源和摘要见[渠道清单](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/channel-manifest.json)。
