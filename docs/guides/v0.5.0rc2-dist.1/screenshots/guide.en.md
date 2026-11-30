# Download one launcher for your platform

IncFinder `v0.5.0rc2-dist.1` includes the `0.5.0rc2` inference engine. Choose the launcher for the host where you will open it.

| Host | Download | Start |
|---|---|---|
| Linux x86-64 / WSL2 x86-64 | [incfinder-start-0.5.0rc2-dist.1-linux-amd64](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64) | Use the Bash commands below. |
| Windows x64 | [incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-windows-amd64.exe) | Double-click the downloaded .exe. |

**Docker** uses the same host launcher. On a Windows host, open the .exe. On a Linux host, run the Linux executable. Start the Docker engine first, then select **2** at the first **Runtime** prompt for Linux/amd64 containers. For native Linux, WSL2 or Windows, press **Enter** at that prompt.

### Start on Linux or WSL2

```bash
curl -fLO https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64  # Download the public launcher into the current directory.
```

```bash
chmod +x incfinder-start-0.5.0rc2-dist.1-linux-amd64  # Give the downloaded file execute permission.
```

```bash
./incfinder-start-0.5.0rc2-dist.1-linux-amd64  # Start the launcher and choose the runtime.
```

[Already have the official models? Choose menu 4](#models) · [Original rc2 manual Conda installation](#advanced) · [简体中文](guide.zh-CN.md)

<a id="demo"></a>

## Menu 2 · Install and check the bundled example

At the **action menu** choose **2** (*Install + demo*). The launcher fetches and verifies the matching runtime and prepares the models. For a first installation, allow 60 GB on the model filesystem for approximately 27.36 GB of official model files. Request access to both the NTv3 weights and the base implementation with the same Hugging Face account, then follow the login prompt. The independent RF release is `rf-0.5.0rc2.1`. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [RF release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/rf-0.5.0rc2.1)

A successful native Linux run printed the following line. The launcher displays its own bilingual prompts in both guides.

> 官方示例核验通过 / Official example verified: 2/2 · linux · CPU · ct

`2/2` means both example records matched the signed reference for the selected platform, including input order, probabilities and final calls. `CPU` is the encoding device. `ct` uses the released class-specific cutoffs. In the CSV, the second record has `gate_pass=0` and is reported as `Inc Unclassified`.

| Header | gate_pass | Result |
|---|---:|---|
| `test_frag_000000001` | 1 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 0 | `Inc Unclassified` |

Find **`CSV:`** in the output and copy the full path following it. `RESULT_DIR` gives the host directory for this run. In Windows, paste the CSV path into File Explorer and open it. In a second Linux terminal on the same server, use the two commands below.

```bash
read -r -p "Paste the CSV path and press Enter: " csv  # Save the path printed by this run, including any spaces.
```

```bash
head -n 3 -- "$csv"  # Read the CSV header and the first two records.
```

[Open the menu 2 CSV from the dist.1 Linux run](examples/demo/inc_results.csv)

The default results root is `~/IncFinder/results/v0.5.0rc2-dist.1/<platform>/`. The example CSV path ended in `run-20261126-223349-1333f69611cf/inc_results.csv`. Use the full path printed on your device.

<a id="own"></a>

## Menu 3 · Analyse your own FASTA or FASTQ

Return to the **action menu** and enter **3**. At **Input file**, paste the full path to one FASTA or FASTQ on the machine running the launcher. In Termius this is a file on the server. For Docker use the host path. On Windows, pressing Enter at this prompt also opens the file picker.

When the analysis finishes, copy the **new `CSV:` path** and open it as above. Each run has a separate `run-…` directory; the filename inside is always `inc_results.csv`. The tested FASTQ produced `read-z` followed by `read-a`. Your own CSV should follow your file’s record order.

[Open the menu 3 CSV from the dist.1 Linux FASTQ run](examples/own-fastq/inc_results.csv)

The FASTQ run wrote its CSV to a path ending in `run-20261126-224437-388e6752ccff/inc_results.csv`. Runs on your own input carry the `RESEARCH_PREVIEW / NOT_ESTABLISHED` status. Menu 2 checks the two bundled records against the signed reference.

<a id="models"></a>

## Menu 4 · Select an existing model directory

Before the first demo, choose **4** (*Config*) from the action menu. In the configuration menu choose **10** (*Models*). At **Value or path**, enter the full path of the model root containing `rf/` and `ntv3/`. Docker also takes a path on the host here.

At **Save default** press **Enter** to keep this location. The launcher checks the official model SHA-256 hashes and then prints **Saved** with the configuration path. If the check reports an incomplete directory, check that you selected the parent of both subdirectories. Return to menu **2** for the reference check, or menu **3** on a prepared installation.

<a id="advanced"></a>

## Advanced · Original rc2 and research builds

[Install original rc2 from a server home directory with Conda](../../IncFinder_0.5.0rc2/截图指南发布稿/tutorial.en.md#linux-cli-fresh)

| Feature or evidence | Applicable version |
|---|---|
| [Installation preflight with plan](../../IncFinder_0.5.0rc2/截图指南发布稿/tutorial.en.md#linux-script-reuse) | Local single-language rc2 launcher build. The public dist.1 action menu provides install, run and configuration. |
| [Native B after incfinder setup](../../IncFinder_0.5.0rc2/截图指南发布稿/cli.en.md#native-b) | Local native CLI candidate `0.5.0rc2+cli.1` |
| [Adjust both forest cutoffs](../../IncFinder_0.5.0rc2/截图指南发布稿/research.en.md#tune-both) | Local research candidate `0.5.0rc2+research.1` |
| [Four reports from the historical native A run](../../IncFinder_0.5.0rc2/截图指南发布稿/usage.en.md#files) | `0.5.0rc2+cli.1` · `ct` · `d7ec94b4-e003-4e6f-b261-5db06e98ec12` |

The historical 1,024-record CPU/GPU comparison used the original rc2 CLI in one V100 host environment with PyTorch 2.11.0+cu126, FP32, `ct`, batch size 1, four threads and one RF job. The published launcher runs on CPU. The original benchmark page also identifies the separate official CPU-lock baseline and the precomputed-feature runs. [Original benchmark and methods](../../IncFinder_0.5.0rc2/截图指南发布稿/benchmark.en.md#performance)

<a id="evidence"></a>

## Verification and release files

The public four-platform gate passed on Windows, WSL2, native Linux and Docker. Each receipt identifies three runs: the first demo, an offline repeat and a separate FASTQ. The downloadable CSVs above come from the native Linux receipt.

[Four-platform run IDs and CSV hashes](verification.json) · [Public release assets](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1) · [Version and asset definitions at 71ff680](https://github.com/chrisjack007/IncFinder_showcase/blob/71ff680bdce589598c1d2ba401efc0d4ec0197f2/launcher/distribution.json)
