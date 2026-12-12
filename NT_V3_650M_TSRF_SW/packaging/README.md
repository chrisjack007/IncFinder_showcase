# Build the native Linux distribution

Run from the engine directory with Python 3.12. The build environment in `environments/ci-build.yml` supplies pip, setuptools, wheel, conda-build and conda-index. Release files go under `dist/`. An empty external destination can be supplied with `--output-dir`.

```bash
python packaging/build_release.py --refresh-manifest
python packaging/build_release.py
```

The internal wheel lives in `dist/wheels/`. The Conda package is `dist/channel/noarch/incfinder-0.5.0rc2.post19-py_0.conda`. The portable runtime installs this same Conda package. The release builder checks that its installed SHA-256 matches the package inside the Linux Conda bundle. The Linux Conda installer bundle `dist/incfinder-0.5.0rc2.post19-conda-linux-64.tar.gz` contains its own local channel, both Python runtime locks and examples. For individual stages use `--wheel-only`, `--conda-only` or `--archives-only` with the same destination. Rebuild the manifest when reviewed source files change. The model delivery catalog and the frozen science assets are checked separately.
