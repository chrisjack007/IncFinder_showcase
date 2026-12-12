# 构建原生 Linux 发行包

从引擎根目录运行。使用 Python 3.12 和 `environments/ci-build.yml` 指定的构建依赖。默认输出目录是 `dist/`，也可用 `--output-dir` 指定独立的空目录。

```bash
python packaging/build_release.py --refresh-manifest
python packaging/build_release.py
```

独立构建的 wheel 位于 `dist/wheels/`。Conda 包为 `dist/channel/noarch/incfinder-0.5.0rc2.post19-py_0.conda`。Linux 便携环境安装同一个 Conda 包。发行构建器会核对环境中记录的 SHA-256 和小型安装包中该文件的 SHA-256。面向用户的 `dist/incfinder-0.5.0rc2.post19-conda-linux-64.tar.gz` 内含本地 channel、两套 Linux 环境锁和示例。单独执行某一步可用 `--wheel-only`、`--conda-only` 或 `--archives-only`，使用同一个输出目录。审定的源码变更后需刷新软件文件清单。模型分发清单和冻结的科学资产各自独立校验。
