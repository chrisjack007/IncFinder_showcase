# IncFinder 原生 Linux x86-64 工程包

本包的引擎版本为 `0.5.0rc2.post4`，随 `v0.5.0rc2-linux.2` 发行。软件为已测序的 FASTA 或 FASTQ 记录预测候选质粒不相容群标签，沿用 `0.5.0rc2` 科研预览版的模型、阈值和科学参考。[Linux 启动器与首次使用](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.2/README.zh-CN.md#native-launcher)

## 安装到 Conda 环境

解压已核验的 `incfinder-0.5.0rc2.post4-conda-linux-64.tar.gz`，进入解压目录。在已激活且依赖兼容的 Conda 环境中运行下列命令。需要先创建固定 CPU 环境时，使用包内的 `environments/linux-64.lock`。

```bash
bash ./install.sh
command -v incfinder
incfinder version
```

程序路径应为 `$CONDA_PREFIX/bin/incfinder`，版本应为 `0.5.0rc2.post4`。包里包含程序、示例输入和参考输出，模型文件单独获取。[配置和校验模型](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.2/README.zh-CN.md#native-conda)

## 运行随包示例

将 `INCFINDER_MODEL_DIR` 设为已校验的模型目录，在解压目录中运行。成功后脚本打印新结果目录、CSV 和 Excel 的路径。

```bash
export INCFINDER_MODEL_DIR="/absolute/path/to/models"
bash examples/run_example.sh
```

分析自己的数据时，可向同一脚本依次传入输入文件和新输出目录。运行 `python examples/predict_example.py --help` 可查看 Python 接口示例的参数。

[模型卡](docs/MODEL_CARD.zh-CN.md) · [输出字段](docs/output_policy.md) · [软件许可](LICENSE)
