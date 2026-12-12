# Install IncFinder linux.20

## Local installation and verification

Use the **local archive** for a candidate build. Extract it and open a shell in its root. Public download and signature checks apply only to published releases.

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

Each installation must report `incfinder 0.5.0rc2.post21`. Choose an unused environment name for each run. Verify the actual package and model directory separately. Keep each environment’s output and Run records separate.

Weighted recovery keeps successful rows. A failed fragment has `NA` calls and marks the affected sequence and duplicates as `incomplete`. In a partial NPZ, `failed_rows` in the sidecar indexes failed fragments from zero. Missing calls are floating-point NaN. An ordinary gate rejection remains a valid observation. Replay checks the effective CUDA precision. Older GPU results remain readable when this information is missing, but an exact replay cannot be confirmed.

## Public installation after signing

[简体中文](install.zh-CN.md)

Use Bash on Linux x86-64 with Conda and an NVIDIA driver compatible with CUDA 12.9. After publication, the fixed URL installs engine `0.5.0rc2.post21` and its locked Python 3.12 dependencies.

## Create an environment

```bash
conda create \
  --name incfinder-linux20 \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64.lock"
```

```bash
conda activate incfinder-linux20
incfinder version
```

If you also have user-installed Python packages, run `export PYTHONNOUSERSITE=1` and `unset PYTHONPATH` in this shell after activation. Keep these settings for prediction and replay so that a user copy of NumPy cannot shadow the locked version.

The version output should include `0.5.0rc2.post21`. In a new shell, run `conda activate incfinder-linux20` again.

## Install in an existing environment

First activate the compatible environment you intend to use. This command aligns its dependencies with the release lock.

```bash
conda install \
  --prefix "$CONDA_PREFIX" \
  --file "https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64.lock"
incfinder version
```

For Python 3.11, substitute [`linux-64-py311.lock`](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/linux-64-py311.lock) for the lock filename.

Prepare the models separately. To follow the complete tutorial, get the examples, contracts and four helper scripts from the [signed release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.20). Verify and unpack them using the [English guide](README.md#conda-install). The [channel manifest](https://chrisjack007.github.io/IncFinder_showcase/channels/v0.5.0rc2-linux.20/channel-manifest.json) records the source and digests.
