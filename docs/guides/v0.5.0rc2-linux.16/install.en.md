# Install IncFinder linux.16

[简体中文](install.zh-CN.md)

Use Bash on Linux x86-64 with Conda and an NVIDIA driver compatible with CUDA 12.9. The fixed URL installs signed engine `0.5.0rc2.post17` and its locked Python 3.12 dependencies.

## Create an environment

```bash
conda create \
  --name incfinder-linux16 \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.16/linux-64.lock"
```

```bash
conda activate incfinder-linux16
incfinder version
```

The version output should include `0.5.0rc2.post17`. In a new shell, run `conda activate incfinder-linux16` again.

## Install in an existing environment

First activate the compatible environment you intend to use. This command aligns its dependencies with the release lock.

```bash
conda install \
  --prefix "$CONDA_PREFIX" \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.16/linux-64.lock"
incfinder version
```

For Python 3.11, substitute [`linux-64-py311.lock`](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.16/linux-64-py311.lock) for the lock filename.

Prepare the models separately. To follow the complete tutorial, get the examples, contracts and four helper scripts from the [signed release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.16). Verify and unpack them using the [English guide](README.md#conda-install). The [channel manifest](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.16/channel-manifest.json) records the source and digests.
