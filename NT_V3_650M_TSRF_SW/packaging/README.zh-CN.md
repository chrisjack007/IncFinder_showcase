# 构建原生 Linux 发行包

[English](README.md) · [引擎说明](../README.zh-CN.md)

## 构建本地候选包

使用 [ci-build.yml](../environments/ci-build.yml) 指定的 Python 3.12 环境，在独立源码副本的引擎根目录中运行以下命令。即使输出目录位于源码树外，[构建程序](build_release.py)也会刷新源码副本中的 `package_manifest.json`。

```bash
out=$(mktemp -d)
python -B packaging/build_release.py \
  --output-dir "$out"
```

构建程序将 wheel 写入 `$out/wheels/`，将 Conda 包写入 `$out/channel/noarch/`，将安装包和 `SHA256SUMS` 写入 `$out/`。产物按 [pyproject.toml](../pyproject.toml) 的版本号命名。省略 `--output-dir` 时，默认输出目录为 `dist/`。

单独执行某一步可选 `--wheel-only`、`--conda-only` 或 `--archives-only`。用已构建的 channel 打包时，沿用同一个输出目录。只更新软件清单时使用 `--refresh-manifest`。模型分发清单和冻结的科学资产各自独立校验。

## 核对已签发的安装包

已签发的 [`v0.5.0rc2-linux.19`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.19) 使用引擎 `0.5.0rc2.post20`。安装包 `incfinder-0.5.0rc2.post20-conda-linux-64.tar.gz` 的本地 channel 里包含 `incfinder-0.5.0rc2.post20-py_0.conda`，包内还提供两套 Python 环境锁和示例。本地构建产物即使同名，仍需单独验收。

核对[发行信息](../../distribution/native_release.json)和[输出合同](../config/output_contract.json)。从[维护地图](../../distribution/IncFinder_Test.md#where-to-start)选择对应的 [Linux 测试](../../distribution/IncFinder_Test.md)，再按[发布流程](../../distribution/RELEASE.md)操作。
