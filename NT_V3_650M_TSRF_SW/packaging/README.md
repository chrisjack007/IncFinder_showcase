# Build the native Linux distribution

[简体中文](README.zh-CN.md) · [Engine](../README.md)

## Build a local candidate

Use the Python 3.12 environment defined in [ci-build.yml](../environments/ci-build.yml). Run the following commands from the engine directory in a disposable checkout. The [builder](build_release.py) refreshes `package_manifest.json` in the checkout even when the output directory is external.

```bash
out=$(mktemp -d)
python -B packaging/build_release.py \
  --output-dir "$out"
```

The builder writes the wheel to `$out/wheels/`, the Conda package to `$out/channel/noarch/` and the installer archive and `SHA256SUMS` to `$out/`. Filenames use the version in [pyproject.toml](../pyproject.toml). Without `--output-dir`, the default destination is `dist/`.

For a single stage, select `--wheel-only`, `--conda-only` or `--archives-only`. Reuse the same destination when assembling archives from a built channel. Use `--refresh-manifest` to update only the software manifest. Check the model delivery catalog and frozen scientific assets separately.

## Check the published package

The signed release [`v0.5.0rc2-linux.19`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.19) uses engine `0.5.0rc2.post20`. Its `incfinder-0.5.0rc2.post20-conda-linux-64.tar.gz` includes `incfinder-0.5.0rc2.post20-py_0.conda` in the local channel, both Python environment locks and examples. A local build with the same filename still requires separate verification.

Check the [release metadata](../../distribution/native_release.json) and [output contract](../config/output_contract.json). Use the [maintenance map](../../distribution/IncFinder_Test.md#where-to-start) to choose [Linux tests](../../distribution/IncFinder_Test.md), then follow the [release procedure](../../distribution/RELEASE.md).
