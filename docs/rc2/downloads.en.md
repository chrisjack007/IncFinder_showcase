# Download and install

| Platform | Entry point | New device | Prepared device |
| --- | --- | --- | --- |
| Native Linux | Launcher | [Install from scratch](tutorial.en.md#linux-script-fresh) | [Use existing components](tutorial.en.md#linux-script-reuse) |
| Native Linux | Native CLI | [Install from scratch](tutorial.en.md#linux-cli-fresh) | [Use existing components](tutorial.en.md#linux-cli-reuse) |
| Docker | Launcher | [Install from scratch](tutorial.en.md#docker-script-fresh) | [Use existing components](tutorial.en.md#docker-script-reuse) |
| Docker | Native CLI | [Install from scratch](tutorial.en.md#docker-cli-fresh) | [Use existing components](tutorial.en.md#docker-cli-reuse) |

For the launcher route, save one file for your terminal. The script verifies its helper and the signed rc2 distribution.

| Platform | Architecture | Download | Runtime choice |
| --- | --- | --- | --- |
| Linux | x86-64 | [incfinder-start.sh](launchers/incfinder-start.sh) | Enter for native |
| Windows · Docker | linux/amd64 | [IncFinder-Start.cmd](launchers/IncFinder-Start.cmd) | Choose 2 |
| Linux · Docker | linux/amd64 | [incfinder-start.sh](launchers/incfinder-start.sh) | Choose 2 |

[Launcher checksums](launchers/SHA256SUMS) · [Original rc2 release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2)

<a id="install-command"></a>
## Install and run the bundled example

```bash
bash incfinder-start.sh install  # Use Conda on Linux.
```

```bash
bash incfinder-start.sh --docker install  # Use the linux/amd64 Docker engine from a Linux host.
```

```powershell
.\IncFinder-Start.cmd --docker install  # Use Docker Desktop from Windows PowerShell.
```

Run the line for your host. The final RESULT_DIR identifies the two-record demo. The original GitHub launcher has bilingual prompts. The review launchers above show a single language. [Directory trees, menus and completed checks](tutorial.en.md)

<a id="models"></a>
## Prepare the model

Native x86-64 uses Conda. Docker requires a running linux/amd64 engine. The authorized NTv3 files and the two forests occupy about 27.36 GB. Allow 60 GB free on the model filesystem during first preparation, plus space for the environment and results. A complete, verified model directory can be reused offline.

[Official NTv3 access](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Hardware requirements](benchmark.en.md#hardware) · [Download, installation and verification screenshots](tutorial.en.md)

<a id="candidate"></a>
## Install the native CLI candidate

For Linux, activate the working rc2 Conda environment first. Download the wheel to the current directory. The following commands create the separate Bash environment used for the candidate checks. Python 3.11 or 3.12 and the rc2 dependencies are required.

[incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl](candidate/incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl) · [SHA256SUMS](candidate/SHA256SUMS) · [Candidate installation screenshots](tutorial.en.md#candidate-install)

```bash
python -m venv --system-site-packages --symlinks incfinder-cli-env  # Create an isolated prefix that can use the active rc2 dependencies.
```

```bash
source incfinder-cli-env/bin/activate  # Select this environment for native commands.
```

```bash
python -m pip install --no-deps --no-index --ignore-installed ./incfinder_ntv3_tsrf-0.5.0rc2+cli.1-py3-none-any.whl  # Install only the local candidate wheel into the new environment.
```

```bash
incfinder --version  # Check for 0.5.0rc2+cli.1.
```

Use the verified model path when setup asks. For explicit A, set the existing INCFINDER_MODEL_DIR binding in this environment or pass --model-dir. The launcher uses the signed public rc2 package. [Native CLI](cli.en.md)

<a id="research-install"></a>
## Install the two-threshold research candidate

[Research kit for Linux](candidate/incfinder-research-kit.zip)

After the public rc2 installation, extract the kit into a new working directory. It contains its own wheel, installers, two input formats and the project settings. The installer finds the native rc2 environment created by the launcher. For a manual installation, activate the verified rc2 Conda environment first.

```bash
bash install.sh  # Verify the wheel and install the candidate into incfinder-research-env.
```

```bash
source incfinder-research-env/bin/activate  # Use the isolated research build in the current Bash shell.
```

```bash
incfinder setup  # Choose the model directory and explicitly confirm research-preview encoding.
```

The installer prints `0.5.0rc2+research.1`. Setup prints the path to `research-native.json`. The results root chosen in setup applies to short-form `predict`. The `research` subcommand uses the project result root described below.

[Run the input and cutoff templates](research.en.md) · [See the installation in Bash](tutorial.en.md#research-gallery) · [Wheel](candidate/incfinder_ntv3_tsrf-0.5.0rc2+research.1-py3-none-any.whl) · [SHA256SUMS](candidate/SHA256SUMS)

<a id="completion"></a>
## Bash completion

Available in the local CLI candidate. The current shell completes subcommands and option names. Bash also completes file paths.

```bash
source <(incfinder completion bash)  # Enable completion for this Bash session.
```

<a id="assets"></a>

## Release asset index

The release page lists 50 entries. There are 48 uploaded assets and two GitHub-generated source archives. The index retains the original filenames and capitalization. The machine-readable file includes the byte count, SHA-256 and download URL for each uploaded asset. The source archives are identified by the tag commit. [Asset inventory TSV](data/assets.tsv) · [Expanded GitHub asset list](https://github.com/chrisjack007/IncFinder_showcase/releases/expanded_assets/v0.5.0rc2)

| File | Contents | When needed | How to use | Launcher handling |
|---|---|---|---|---|
| [allowed_signers](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/allowed_signers) | Release signer identity and public key | Manual signature verification | Compare to the pinned registered key and pass to `ssh-keygen -Y verify -f`. | Trust material is embedded |
| [example-reference.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/example-reference.json) | Per-platform reference for both examples | Verifying a sample run | Match platform and ct/u05, then compare IDs, probabilities, gates and labels. | Independent reference |
| [holdout_metrics.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/holdout_metrics.json) | Aggregate holdout prediction metrics | Reviewing model evaluation | Interpret metrics for the stated cohort and threshold mode. | Reference |
| [incfinder-0.5.0rc2-linux-64.tar.gz](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-linux-64.tar.gz) | Linux / Docker distribution archive | Manual installation or offline provisioning | Verify the signature and archive hash, then extract. For a local cache use `INCFINDER_START_ASSETS`. | Selected for target automatically |
| [incfinder-0.5.0rc2-py_0.conda](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-py_0.conda) | Conda software package | Manual deployment into a matching environment | Install the verified local file in the locked Conda environment. | Native installation uses the bundled copy |
| [incfinder-0.5.0rc2-win-64.zip](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-0.5.0rc2-win-64.zip) | Windows distribution archive | Manual installation or offline provisioning | Verify the signature and archive hash, then extract. For a local cache use `INCFINDER_START_ASSETS`. | Selected for target automatically |
| [incfinder-start-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-start-linux-amd64) | Linux launcher executable | Provisioning an offline host | Keep the original filename beside the matching script. | Script retrieves and hashes it |
| [incfinder-start-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-start-windows-amd64.exe) | Windows launcher executable | Provisioning an offline host | Keep the original filename beside the matching script. | Script retrieves and hashes it |
| [IncFinder-Start.cmd](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/IncFinder-Start.cmd) | Windows host launcher script | Windows or Docker Desktop setup | Run in PowerShell or double-click. | Download this entry point |
| [incfinder-start.sh](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder-start.sh) | Bash launcher script | First use on WSL2, Linux or a Linux Docker host | Save it and run `bash incfinder-start.sh`. | Download this entry point |
| [incfinder_ntv3_tsrf-0.5.0rc2-py3-none-any.whl](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/incfinder_ntv3_tsrf-0.5.0rc2-py3-none-any.whl) | Python wheel | Manual wheel deployment | Install with pip from an environment satisfying the rc2 dependency contract. | Separate manual route |
| [LAUNCHER-SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/LAUNCHER-SHA256SUMS) | SHA-256 list for four launcher assets | Manual download verification | Verify its signature first, then compare each selected file against its named entry. | Launcher follows the embedded trust chain |
| [LAUNCHER-SHA256SUMS.sig](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/LAUNCHER-SHA256SUMS.sig) | Detached signature on the four launcher assets list | Authenticating the manifest | Pass it to `ssh-keygen -Y verify -s` with the unmodified list on standard input. | Available for manual verification |
| [MODEL-LICENSE.md](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL-LICENSE.md) | Model licence terms | Before use or redistribution | Read the usage conditions and upstream terms. | Read directly |
| [MODEL_CARD.en.md](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL_CARD.en.md) | English model card | Understanding validation and limitations | Read the data, scope and class-level notes. | Reference |
| [MODEL_CARD.zh-CN.md](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL_CARD.zh-CN.md) | Simplified Chinese model card | Understanding validation and limitations | Read the data, scope and class-level notes. | Reference |
| [per_class_metrics.tsv](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/per_class_metrics.tsv) | Per-class prediction metrics | Inspecting an individual class | Read as a tab-separated table and interpret with support and threshold mode. | Reference |
| [public-source-tree.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/public-source-tree.json) | Public inference source inventory | Auditing tagged code | Compare source paths and digests with its entries. | Reference |
| [release-manifest.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/release-manifest.json) | Release scope and component manifest | Deployment or reproduction | Inspect the software, model, source and validation entries. | Reference |
| [SBOM-linux-64-conda.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-linux-64-conda.cdx.json) | CycloneDX bill of materials for linux-64 conda | Auditing that build's dependencies | Inspect component names and versions in a JSON or CycloneDX reader. | Reference |
| [SBOM-linux-64-wheel.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-linux-64-wheel.cdx.json) | CycloneDX bill of materials for linux-64 wheel | Auditing that build's dependencies | Inspect component names and versions in a JSON or CycloneDX reader. | Reference |
| [SBOM-win-64-conda.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-win-64-conda.cdx.json) | CycloneDX bill of materials for win-64 conda | Auditing that build's dependencies | Inspect component names and versions in a JSON or CycloneDX reader. | Reference |
| [SBOM-win-64-wheel.cdx.json](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SBOM-win-64-wheel.cdx.json) | CycloneDX bill of materials for win-64 wheel | Auditing that build's dependencies | Inspect component names and versions in a JSON or CycloneDX reader. | Reference |
| [SHA256SUMS](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS) | SHA-256 list for distribution payloads | Manual download verification | Verify its signature first, then compare each selected file against its named entry. | Launcher follows the embedded trust chain |
| [SHA256SUMS.sig](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/SHA256SUMS.sig) | Detached signature on the distribution payloads list | Authenticating the manifest | Pass it to `ssh-keygen -Y verify -s` with the unmodified list on standard input. | Available for manual verification |
| [stage1.joblib](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage1.joblib) | Complete stage-one random forest | Offline RF setup or verification | Keep the filename and place with stage-two volumes in the local parts directory. | Handled by model setup |
| [stage2.joblib.part-001](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-001) | Stage-two forest part 1 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-002](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-002) | Stage-two forest part 2 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-003](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-003) | Stage-two forest part 3 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-004](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-004) | Stage-two forest part 4 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-005](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-005) | Stage-two forest part 5 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-006](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-006) | Stage-two forest part 6 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-007](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-007) | Stage-two forest part 7 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-008](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-008) | Stage-two forest part 8 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-009](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-009) | Stage-two forest part 9 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-010](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-010) | Stage-two forest part 10 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-011](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-011) | Stage-two forest part 11 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-012](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-012) | Stage-two forest part 12 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-013](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-013) | Stage-two forest part 13 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-014](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-014) | Stage-two forest part 14 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-015](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-015) | Stage-two forest part 15 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-016](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-016) | Stage-two forest part 16 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-017](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-017) | Stage-two forest part 17 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-018](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-018) | Stage-two forest part 18 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-019](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-019) | Stage-two forest part 19 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-020](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-020) | Stage-two forest part 20 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-021](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-021) | Stage-two forest part 21 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [stage2.joblib.part-022](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/stage2.joblib.part-022) | Stage-two forest part 22 of 22 | Offline setup or replacing a missing part | Check this part against the signed list. Keep all 22 together for `models install --parts-dir`. | Handled by model setup |
| [Source code (zip)](https://github.com/chrisjack007/IncFinder_showcase/archive/refs/tags/v0.5.0rc2.zip) | GitHub-generated zip archive of the tagged code | Inspecting or archiving source | Choose either format and verify contents against the tagged commit. | Generated by GitHub |
| [Source code (tar.gz)](https://github.com/chrisjack007/IncFinder_showcase/archive/refs/tags/v0.5.0rc2.tar.gz) | GitHub-generated tar.gz archive of the tagged code | Inspecting or archiving source | Choose either format and verify contents against the tagged commit. | Generated by GitHub |

For offline setup, put `stage1.joblib` and all 22 stage-two parts together and keep the licensed NTv3 files in a separate directory. Use the installer to validate and assemble the model, then verify the completed installation. Online script users can start with the platform section above. [Registered signing key](https://github.com/chrisjack007/IncFinder_showcase/blob/046307df31d02dd5e66986f73f22bcad0b58eab7/licenses/incfinder-release-allowed-signers)

```bash
incfinder models install --model-dir "$PWD/models" --parts-dir "$PWD/rf-parts" --ntv3-dir "$PWD/ntv3-official"  # Verify the parts and assemble the licensed model cache.
incfinder models verify --model-dir "$PWD/models" --parts-dir "$PWD/rf-parts"  # Verify the installed model and parts.
```

Raw encoding is a research preview. Its run summary reports `NOT_ESTABLISHED` for scientific equivalence. The paired experiment reports the numerical differences observed on the tested devices. Consult the original sources for the model's validation scope and the origins of the 21 Inc labels. [English model card](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2/MODEL_CARD.en.md) · [Provenance of the 21 labels](https://github.com/chrisjack007/IncFinder_showcase/blob/2c459af6795eac200a4ccbf45b9537bd2ff792bd/provenance/README.md) · [Signed data release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-provenance.1)

Download the frozen row-level data and its checksum manifest directly. [Frozen data archive](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-provenance.1/IncFinder-0.5.0rc2-provenance.1-frozen.tar.gz) · [Provenance checksums](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-provenance.1/PROVENANCE-SHA256SUMS)
