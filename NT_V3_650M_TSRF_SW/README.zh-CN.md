# IncFinder 原生 Linux x86-64 工程包

本包的引擎版本为 `0.5.0rc2.post19`，随 `v0.5.0rc2-linux.18` 发行。软件为已测序的 FASTA 或 FASTQ 记录预测候选质粒不相容群标签，沿用 `0.5.0rc2` 的模型、阈值和科学参考。[Linux 安装与首次使用](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.18/README.zh-CN.md#conda-install)

## 安装到 Conda 环境

解压已核验的 `incfinder-0.5.0rc2.post19-conda-linux-64.tar.gz`，进入解压目录。在已激活且依赖兼容的 Conda 环境中运行下列命令。需要先创建固定 CPU 环境时，使用包内的 `environments/linux-64.lock`。

```bash
bash ./install.sh
command -v incfinder
incfinder version
```

程序路径应为 `$CONDA_PREFIX/bin/incfinder`，版本应为 `0.5.0rc2.post19`。包里包含程序、示例输入和参考输出，模型文件单独获取。[配置和校验模型](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.18/README.zh-CN.md#native-conda)

## 运行随包示例

将 `INCFINDER_MODEL_DIR` 设为已校验的模型目录，在解压目录中运行。成功后脚本打印新结果目录、CSV 和 Excel 的路径。

```bash
export INCFINDER_MODEL_DIR="/absolute/path/to/models"
bash examples/run_example.sh
```

分析自己的数据时，可向同一脚本依次传入输入文件和新输出目录。运行 `python examples/predict_example.py --help` 可查看 Python 接口示例的参数。

[模型卡](docs/MODEL_CARD.zh-CN.md) · [输出字段](docs/output_policy.md) · [软件许可](LICENSE)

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

两套环境都应显示 `incfinder 0.5.0rc2.post19`。环境名如已占用，请分别改用新名称。核对安装包和模型目录，分开保留两套输出和运行记录。

加权模式恢复后保留成功行。失败片段的判定为 `NA`，受影响的原记录及其重复记录标为 `incomplete`。部分失败时，NPZ 配套元数据的 `failed_rows` 从 0 开始标记失败行，缺失判定在浮点数组中记为 NaN。正常未通过门控的行仍是有效结果。回放时核对实际 CUDA 精度。缺少该字段的旧 GPU 结果仍可读取，不能据此确认精确回放。
