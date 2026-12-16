# IncFinder 原生 Linux x86-64 工程包

[English](README.md)

IncFinder 为 FASTA 或 FASTQ 记录预测候选质粒不相容群标签。已签发的 [`v0.5.0rc2-linux.19`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.19) 使用引擎 `0.5.0rc2.post20`。开发中的源码即使版本号相同，也可能包含尚未发布的改动。

## 安装已签发的 Conda 包

按[下载和验签说明](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.19/docs/guides/v0.5.0rc2-linux.19/README.zh-CN.md#conda-install)核验 `incfinder-0.5.0rc2.post20-conda-linux-64.tar.gz`，再按[安装指南](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.19/docs/guides/v0.5.0rc2-linux.19/install.zh-CN.md)准备兼容的环境。激活环境，进入解压目录，运行以下命令。

```bash
bash ./install.sh --check
bash ./install.sh
command -v incfinder
incfinder version
```

程序路径应为 `$CONDA_PREFIX/bin/incfinder`，版本输出应为 `incfinder 0.5.0rc2.post20`。包里包含程序、示例输入和参考输出。模型单独获取，配置和校验方法见[快速入门](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.19/docs/guides/v0.5.0rc2-linux.19/quickstart.zh-CN.md)第 2 步。

## 运行随包示例

将 `INCFINDER_MODEL_DIR` 设为已校验的模型目录，在解压目录中运行。成功后脚本打印新结果目录、CSV 和 Excel 的路径。

```bash
export INCFINDER_MODEL_DIR="/absolute/path/to/models"
bash examples/run_example.sh
```

分析自己的数据时，可向同一脚本依次传入输入文件和新输出目录。运行 `python examples/predict_example.py --help` 可查看 Python 接口示例的参数。

[模型卡](docs/MODEL_CARD.zh-CN.md) · [输出字段](docs/output_policy.md) · [软件许可](LICENSE)

## 维护引擎

- 修改结果处理逻辑前，先查阅[拆分与加权规则](../docs/sequence-splitting.md#zh-cn)和[输出合同](config/output_contract.json)。
- 从[维护地图](../distribution/IncFinder_Test.md#where-to-start)定位实现和对应测试，按 [Linux 测试说明](../distribution/IncFinder_Test.md)验证。
- 按[构建说明](packaging/README.zh-CN.md)准备本地候选包，发布时查阅[发布流程](../distribution/RELEASE.md)。

`full_length_weighted_v2` 遇到 1–199 bp 的短尾时，先将最后一个完整的 10,000 bp 片段拆半，再把全部尾段接到后半段。恰好 200 bp 的尾段单独保留。权重仍为片段长度除以原序列长度。片段边界变化可能改变分数和候选标签，这些研究结果不能证明生物学准确性提高。历史 v1 运行沿用原方法和坐标复算，同一输入改用 v2 属于新运行。

## 验收本地候选包

解压本地候选包，在解压目录内打开终端。请为两套 Python 环境分别选择未使用的名称。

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

分别核对两套环境的 `incfinder version` 输出与候选源码 [pyproject.toml](pyproject.toml) 的版本号。单独核验安装包和模型目录，分开保留两套输出和运行记录。

加权模式恢复后保留成功行。失败片段的判定为 `NA`，受影响的原记录及其重复记录标为 `incomplete`。部分失败时，NPZ 配套元数据的 `failed_rows` 从 0 开始标记失败行，缺失判定在浮点数组中记为 NaN。正常未通过门控的行仍是有效结果。回放时核对实际 CUDA 精度。缺少该字段的旧 GPU 结果仍可读取，不能据此确认精确回放。
