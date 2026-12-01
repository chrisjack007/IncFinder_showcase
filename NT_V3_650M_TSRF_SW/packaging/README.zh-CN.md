# 构建原生 Linux 发行包

从引擎根目录运行。使用 Python 3.12 和 `environments/ci-build.yml` 指定的构建依赖。默认输出目录是 `dist/`，也可用 `--output-dir` 指定独立的空目录。

```bash
python packaging/build_release.py --refresh-manifest
python packaging/build_release.py
```

供便携启动器使用的 wheel 位于 `dist/wheels/`。Conda 包为 `dist/channel/noarch/incfinder-0.5.0rc2.post3-py_0.conda`。面向用户的 `dist/incfinder-0.5.0rc2.post3-conda-linux-64.tar.gz` 内含本地 channel、Linux 环境锁和示例。单独执行某一步可用 `--wheel-only`、`--conda-only` 或 `--archives-only`，使用同一个输出目录。审定的源码变更后需刷新软件文件清单。模型分发清单和冻结的科学资产各自独立校验。
