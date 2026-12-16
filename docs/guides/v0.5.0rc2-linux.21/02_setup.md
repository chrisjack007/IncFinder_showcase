# Set up IncFinder and reconnect

[Native command](01_native.md) · **Setup** · [Results](03_results.md) · [Batch](04_batch.md) · [Evidence](06_details.md) · [CLI](cli.md)

Use Bash on an x86-64 Linux system with Conda and an available NVIDIA GPU. Start in your chosen workspace. To continue an existing installation go to [activation](#activate).

## Obtain the software

We recommend [steps 0.1–0.2 on the home page](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#conda-install). Clone `v0.5.0rc2-linux.21` with Git or download the ZIP for that tag. Both routes place the source in `source/`. The helper downloads the signed package separately, verifies it and extracts it to `release/`. Once you have a verified `release/`, [choose an installation method](#choose-one-installation).

**Alternative for users who only need the helper.** If you do not need a source checkout, run the next two commands in a new empty workspace. You need Bash, Python 3, curl, OpenSSH, tar, sha256sum, flock and Conda. Wait for `prepare-release.sh: OK` before running the second command.

```bash
curl --fail --location --show-error \
  --output prepare-release.sh \
  https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/prepare-release.sh &&
  printf '%s  %s\n' \
    57a69c2d46bab5b5155152ded555ea8c69c53678ea1e04167428143238073346 \
    prepare-release.sh | sha256sum --check -
```

```bash
bash prepare-release.sh --output release
```

Look for `Release directory` and a new `release/`. During transfer, read the resume offset, total if available, received bytes and transfer rate. `New` counts newly received bytes and `Average` gives the average rate. Leave the adjacent `release.v0.5.0rc2-linux.21.partial/` directory in place and retry the same command after an interruption. If verification or resumption fails, keep the files for inspection and use a clean workspace. An existing release directory is protected.

## Choose one installation

**With a verified cache** put the absolute paths to the model store and the Conda cache on separate lines in `cache-paths.txt`, in that order. Match the cache to the Python lock. Use a supplied file as delivered. The default is Python 3.12. Append `--py311` for Python 3.11.

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh \
  setup \
  --reuse
```

**Without a cache** use the following alternative in the workspace containing the verified `release/` and access to dependencies. Prepare models separately after activation.

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh setup
```

Wait for `Ready: env/  inputs/  configs/  tutorial.sh`. A dry run only checks dependencies. Running setup again with matching options checks the existing environment and prints `Reused verified env/`. If the environment, release, cache or lock is inconsistent, keep it intact and choose another workspace.

| New item | What to check |
|---|---|
| `env/` | One independent Conda environment |
| `inputs/` | Two examples, `02_lengths.fasta` with four records and `sample.fasta` with two |
| `configs/` | Three JSON examples. Existing inputs and configurations with matching names are preserved. Check their contents before using them |
| `output/` and `run-records/` | Empty on first setup. No predictions yet |
| Workspace root | Launcher, installation identity, readiness marker and cache location when using offline assets |

<a id="activate"></a>

## Activate or reconnect

Return to the original workspace containing `tutorial.sh` and `env/`. Load Conda and activate the environment in your current Bash session.

```bash
source "$(conda info --base)/etc/profile.d/conda.sh" &&
  source ./tutorial.sh
```

Expect `incfinder 0.5.0rc2.post22`. If the environment or launcher differs, stop and check your directory. Read existing results directly or choose a fresh destination.

### Verify the installed package

During the initial download, `bash prepare-release.sh --output release` checks the signer file digest, verifies the signature on `SHA256SUMS` using `SHA256SUMS.sig`, then checks the release files against that list. Keep the verified `release/`. After activation, compare this environment with that release in the same workspace.

```bash
bash prepare-release.sh \
  --output release \
  --verify-env env
```

```text
Verified installed engine: 0.5.0rc2.post22 19f7c59ada35f1f094ba7da4eef756733b0fbc01135a90800cf69fa18ae2cc33
```

Match the full package digest to `installed_conda_sha256` in `release/release.json`. The `--verify-env` option checks the active environment, executable, version and Conda installation record. It does not download the files or verify the signature again.

Use `bash ./tutorial.sh identity` to inspect local paths and digests. This release records the source revision as `commit` in `release.json`. The local lookup expects `source_sha`, so `tag`, `source_sha`, `archive_sha256`, `signature` and `metadata` can show `unknown`. Use the signed release record for provenance. The `identity` output alone cannot establish signature validity.

### Prepare or check the models

**When models are absent**, reserve about 60 GB for the models and download cache. Confirm access to the [NT_V3 model](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) and its [companion code](https://huggingface.co/InstaDeepAI/ntv3_base_model). If you are signed out, run the following command in the activated environment. Enter your token at the prompt. Keep tokens out of commands, screenshots and reports.

```bash
hf auth login
```

The next command downloads RF and then NTv3, assembles and verifies the files and runs the self-check. [The installation walkthrough](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#04-download-nt_v3-and-the-two-stage-random-forest-models) shows progress and the directory trees before and after the download. If interrupted, keep the workspace and the hidden `.incfinder-model-…/` directory. Activate the environment again and retry the same command. If the server supports resuming and verification data matches, check `续传起点` for the resume offset.

```bash
bash ./tutorial.sh models
```

Expected summary for a V100 with a complete first download and no previously cached data. The GPU model and byte split depend on your machine.

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 27.36 GB
Reused: 0 B
Model integrity: PASS
IncFinder self-check: PASS
```

**With cached models**, verify the GPU, software and assets before first use. A valid check need not be repeated on every connection.

```bash
incfinder version &&
  bash ./tutorial.sh check
```

```text
incfinder 0.5.0rc2.post22
GPU: Tesla V100-SXM2-16GB
Downloaded: 0 B
Reused: 27.36 GB
Model integrity: PASS
IncFinder self-check: PASS
```

These lines apply to a complete cache. The GPU line identifies the assigned device. The check adds one `run-records/self-check-*.json` and no result files. If the GPU is unavailable, check the allocation first.

[Check each line of the self-check output](https://github.com/chrisjack007/IncFinder_showcase/blob/main/README.md#incfinder-check). Model transfer totals exclude the Conda installation. Paste each block once and wait for the prompt. Check for joined commands if setup rejects an option.

## Restore this release's launcher

If the local launcher has been changed or lost, use the intact distribution.

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh update
```

A matching launcher is left intact. A changed one is backed up before restoration. Stop if an identity check or backup fails. Use a new workspace for a different software version.

```mermaid
flowchart TD
  A[Verify release] --> B{Already installed}
  B -->|Yes| C[Activate]
  B -->|No| D[Choose cache or fresh installation]
  D --> C
  C --> E{Models available}
  E -->|Yes| F[Check]
  E -->|No| G[Download and verify]
  F --> H[Choose input]
  G --> H
  H --> I[incfinder predict]
```

[Continue to the four-record example](01_native.md#2-incfinder-predict)
