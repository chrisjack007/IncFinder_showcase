# IncFinder

[简体中文](README.zh-CN.md) · [Release and signatures](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21) · `v0.5.0rc2-linux.21` · `0.5.0rc2.post22`

IncFinder predicts plasmid incompatibility group (Inc) labels from nucleotide sequences. Try the four bundled records before using your own data. The headings `incfinder inputs`, `incfinder predict output` and `incfinder predict output check` describe tasks. Copy the code blocks. The prediction command is `incfinder predict`.

[Installation](#conda-install) · [Prediction](#weighted) · [Guides](#native-archive)

<a id="0-install"></a>
<a id="conda-install"></a>

## 0. Install IncFinder

On Linux, we recommend **cloning the release tag with Git** and using the IncFinder script to download and extract the signed package. Once you’ve installed the software, a single command downloads both NT_V3 and the two-stage random forest models and runs the self-check.

This guide uses [Linux .21](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21), which installs `incfinder 0.5.0rc2.post22`. If you’ve already installed this version, skip to [Reconnect and run the self-check](#incfinder-check).

- **Requirements** include Linux x86-64, Bash, an available NVIDIA GPU, Conda, Python 3, curl, OpenSSH, tar, sha256sum and flock. If you don’t have Git, use the ZIP option.
- **Disk space** for both sets of models totals about **27.36 GB**. We recommend reserving **60 GB** for the models, including space for the download cache and file assembly. Allow additional space for the software environment and your results.

### 0.1 Get IncFinder from GitHub

Create a working directory where you want to install IncFinder. If a directory named `IncFinder` already exists there, choose another location. Run all subsequent commands from the new `IncFinder/` directory. Wait for each step to succeed before continuing.

<!-- step:workspace needs:setup expect:IncFinder/ -->

```bash
mkdir IncFinder && cd IncFinder
```

**Option A. Clone with Git (recommended)**

Choose either Git or ZIP. You only need one.

<!-- step:clone needs:workspace expect:source/ -->

```bash
git clone \
  --branch v0.5.0rc2-linux.21 \
  --depth 1 \
  https://github.com/chrisjack007/IncFinder_showcase.git \
  source
```

Git places the source code in `source/`. There’s nothing to extract. When you clone a tag, Git may display a `detached HEAD` message. This is expected when you check out a specific release. Continue to step 0.2.

<details>
<summary><strong>Option B. Download and extract the ZIP for the same release (expand if you don’t have Git)</strong></summary>

Run these commands from the new `IncFinder/` directory. If you already have the source ZIP for this tag, place it here, name it `IncFinder.zip` and start with the extraction command.

<!-- step:zip-download needs:workspace expect:IncFinder.zip -->

```bash
curl --fail --location --show-error \
  --output IncFinder.zip \
  https://github.com/chrisjack007/IncFinder_showcase/archive/refs/tags/v0.5.0rc2-linux.21.zip
```

<!-- step:unzip needs:zip-download expect:source/ -->

```bash
python3 -m zipfile -e IncFinder.zip . &&
  mv -T IncFinder_showcase-0.5.0rc2-linux.21 source
```

The extracted directory name omits the `v` before the version number. The second line renames that directory to `source/` so the remaining steps use the same paths as the Git option. You can leave the ZIP file in place.

</details>

### 0.2 Download the package, verify its signature and extract it

Both options create `source/`. Stay in `IncFinder/`, copy the installation helper and verify its SHA-256 checksum.

<!-- step:helper needs:clone/unzip expect:prepare-release.sh: OK -->

```bash
cp source/docs/guides/v0.5.0rc2-linux.21/prepare-release.sh . &&
  printf '%s  %s\n' \
    57a69c2d46bab5b5155152ded555ea8c69c53678ea1e04167428143238073346 \
    prepare-release.sh | sha256sum --check -
```

Wait for this confirmation before continuing.

```text
prepare-release.sh: OK
```

<!-- step:conda-download needs:helper expect:Release directory: -->

```bash
bash prepare-release.sh --output release
```

The helper downloads the assets from GitHub Releases, verifies the signature and file checksums, then extracts the `.tar.gz` archive. A successful run ends with lines like these. The last line shows your actual path.

```text
allowed_signers: OK
incfinder-0.5.0rc2.post22-conda-linux-64.tar.gz: OK
release.json: OK
Release directory: /home/user/IncFinder/release
```

If the transfer stops, keep `release.v0.5.0rc2-linux.21.partial/` and retry the command above from the same directory. Stop the installation if the signature or any checksum fails verification.

### 0.3 Install and activate IncFinder

For a first-time online installation, run the command below. If you already have a complete model cache and a complete Conda package cache, follow the [cached installation instructions](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-linux.21/02_setup.md#choose-one-installation) instead.

<!-- step:conda-install needs:conda-download expect:Ready -->

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh setup
```

Installation is complete when the terminal displays these two lines.

```text
Ready: env/  inputs/  configs/  tutorial.sh
Next: source ./tutorial.sh
```

Load Conda in your current Bash session and activate IncFinder.

<!-- step:activate needs:conda-install expect:incfinder 0.5.0rc2.post22 -->

```bash
source "$(conda info --base)/etc/profile.d/conda.sh" &&
  source ./tutorial.sh
```

You should see the following version.

```text
incfinder 0.5.0rc2.post22
```

**Before downloading the models**, a new online installation has the following layout. The tree shows only the paths relevant to this section. At this point, there is no `models/` directory and `output/` contains no results.

```text
IncFinder/
├── source/                      Source code from the Git clone or extracted ZIP
├── prepare-release.sh           Helper for downloading the release and verifying its signature
├── release/
│   ├── release.json
│   └── incfinder-0.5.0rc2.post22/
├── env/                         Conda environment for this installation
├── tutorial.sh                  Workspace script for subsequent steps
├── configs/                     Example configurations
├── inputs/
│   ├── 02_lengths.fasta
│   └── sample.fasta
├── output/                      No results yet
└── run-records/                 No self-check records yet
```

### 0.4 Download NT_V3 and the two-stage random forest models

Before the first download, make sure your Hugging Face account has access to the [NT_V3 model](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) and its [companion code](https://huggingface.co/InstaDeepAI/ntv3_base_model). If you haven’t signed in, run the following command in the activated environment and enter your token when prompted.

<!-- step:login needs:activate expect:Hugging Face login -->

```bash
hf auth login
```

**One command downloads both sets of models.** The script first downloads the two-stage random forest models (TwoStage-RandomForest) from GitHub, then NT_V3 from Hugging Face. The progress display labels them `RF` and `NTv3`, respectively. The script automatically joins the file parts and verifies the assembled files.

<!-- step:models needs:activate expect:IncFinder self-check: PASS -->

```bash
bash ./tutorial.sh models
```

**Illustrative download progress.** This example uses the script’s output format and the file sizes for this release. The transfer rate and progress values are simulated. Some intermediate updates are omitted.

```text
任务 1/5  [✓] 检查已有文件 | [>] 传输 RF | [·] 传输 NTv3 | [·] 组装并校验 | [·] 写入并最终核验
Transfer: 33,554,432 B/s, resumed from 0 B
stage1.joblib  文件 268435456/1883287385 B  总传输 268435456/27355546503 B (1.0%)  续传起点=0  本次下载=268435456 B  复用=0 B
…
任务 2/5  [✓] 检查已有文件 | [✓] 传输 RF | [>] 传输 NTv3 | [·] 组装并校验 | [·] 写入并最终核验
model.safetensors  文件 536870912/2607356620 B  总传输 25284992077/27355546503 B (92.4%)  续传起点=0  本次下载=25284992077 B  复用=0 B
…
任务 3/5  [✓] 检查已有文件 | [✓] 传输 RF | [✓] 传输 NTv3 | [>] 组装并校验 | [·] 写入并最终核验
任务 4/5  [✓] 检查已有文件 | [✓] 传输 RF | [✓] 传输 NTv3 | [✓] 组装并校验 | [>] 写入并最终核验
任务 5/5  [✓] 检查已有文件 | [✓] 传输 RF | [✓] 传输 NTv3 | [✓] 组装并校验 | [✓] 写入并最终核验
```

The script displays the task names and byte counters in Chinese. `任务` tracks the five tasks. `检查已有文件` checks existing files, `传输 RF` and `传输 NTv3` transfer the two sets of models, `组装并校验` assembles and verifies the files, and `写入并最终核验` writes the models and performs a final check.

`Transfer` shows the transfer rate. `文件` shows bytes received and total bytes for the current file. `总传输` shows overall progress. `续传起点` is the resume offset, `本次下载` counts bytes downloaded in this session, and `复用` counts bytes reused. When the transfer reaches 100%, wait for the script to assemble, verify and write the models.

**You can resume an interrupted download.** If the connection drops, keep the original working directory and the hidden `.incfinder-model-…/` directory. Return to the same `IncFinder/` directory, activate the environment again and rerun `bash ./tutorial.sh models`.

<details>
<summary>How can I tell whether the download resumed?</summary>

If the server supports resuming transfers and the file verification data still matches, `续传起点` shows how many bytes were already saved. Here’s an example of a resumed download.

```text
Transfer: 33,554,432 B/s, resumed from 268435456 B
stage1.joblib  文件 335544320/1883287385 B  总传输 335544320/27355546503 B (1.2%)  续传起点=268435456  本次下载=67108864 B  复用=268435456 B
```

In this example, the transfer resumed at 256 MiB and downloaded another 64 MiB. If a remote file or its verification data changes, the script may download the affected file again.

</details>

For a first download with no cached files, expect the following summary. The GPU model will depend on your system.

```text
GPU: Tesla V100-SXM2-16GB
Downloaded: 27.36 GB
Reused: 0 B
Model integrity: PASS
IncFinder self-check: PASS
```

### 0.5 Check the directory layout after downloading the models

A first-time online installation now includes `models/`, a hidden download cache and a self-check record. The tree shows only some of the files in `ntv3/`.

```text
IncFinder/
├── source/
├── prepare-release.sh
├── release/
│   ├── release.json
│   └── incfinder-0.5.0rc2.post22/
├── env/
├── tutorial.sh
├── configs/
├── inputs/
│   ├── 02_lengths.fasta
│   └── sample.fasta
├── models/                      New directory for verified models
│   ├── rf/
│   │   ├── stage1.joblib        First-stage random forest
│   │   └── stage2.joblib        Second-stage random forest, assembled from parts
│   └── ntv3/
│       ├── model.safetensors    NT_V3 weights
│       ├── config.json
│       ├── tokenizer_config.json
│       └── …
├── .incfinder-model-…/          New directory for caching downloads and assembling files
├── output/                      No results yet
└── run-records/
    └── self-check-*.json        New record for each successful self-check
```

If you installed from a cache, IncFinder uses the existing model directory listed in `cache-paths.txt`. Your working directory may have no `models/` directory.

<a id="incfinder-check"></a>

### 0.6 Reconnect and run the self-check

If you just ran `models` and both final checks showed `PASS`, go straight to step 1. If the models were already available or you want to verify the installation again, use the self-check below.

**After reconnecting**, return to the original `IncFinder/` directory containing `env/` and `tutorial.sh`, then activate the environment. Skip this step if it’s already active in your current session.

<!-- step:reconnect needs:conda-install expect:incfinder 0.5.0rc2.post22 -->

```bash
source "$(conda info --base)/etc/profile.d/conda.sh" &&
  source ./tutorial.sh
```

**Check the current version, models and GPU**

The `check` command runs without downloading models or starting a prediction.

<!-- step:check needs:activate/reconnect expect:IncFinder self-check: PASS -->

```bash
incfinder version &&
  bash ./tutorial.sh check
```

Here’s an example of the output on a Tesla V100 system with all model files already in place. An interactive terminal may display an additional verification message.

```text
incfinder 0.5.0rc2.post22
GPU: Tesla V100-SXM2-16GB
Downloaded: 0 B
Reused: 27.36 GB
Model integrity: PASS
IncFinder self-check: PASS
```

| Output | What it means |
|---|---|
| `incfinder 0.5.0rc2.post22` | Your current shell is using the version installed in this section. |
| `GPU` | This is the GPU assigned to your session. Its model may differ from the example. |
| `Downloaded: 0 B` and `Reused: 27.36 GB` | All model files were available locally. The check required no downloads. |
| `Model integrity: PASS` | The model files passed the integrity check. |
| `IncFinder self-check: PASS` | IncFinder passed its self-check. |

When the version matches and both final checks show **PASS**, continue to **1. incfinder inputs**. If any check fails, first check your working directory, GPU and model files.

## 1. incfinder inputs

<!-- step:prepare-input needs:models/check expect:02_lengths.fasta -->

```bash
ls -1 inputs/
```

```text
02_lengths.fasta
sample.fasta
```

Use `02_lengths.fasta` for the four-record exercise and `sample.fasta` for the separate `direct` example. Place your files under `inputs/` or group them into [batches](docs/guides/v0.5.0rc2-linux.21/04_batch.md).

<a id="weighted"></a>

## 2. incfinder predict

Choose an unused output directory. If `output/001` exists, pick another name and update both paths in step 3 and the path in step 4. To inspect existing results, start at step 3.

<!-- step:weighted-run needs:prepare-input expect:Records: 4    Completed: 2    Incomplete: 1    Skipped: 1 -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/001
```

This example shows one interactive run of the four public records with Python 3.11. Each new calculation has its own `Run` ID, and elapsed time varies. Keep your own full ID.

```text
IncFinder 0.5.0rc2.post22
Run: b134ed80-ac76-4dc3-ac2b-c1b9a574865c
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: 3 min 4 sec
Result files: 0 -> 31
output/001/sequence_results.csv
output/001/inc_predictions.xlsx
```

The two completed records include one duplicate. One record is incomplete and one is too short. `PASS` confirms execution. Predictive accuracy requires separate evaluation.

## 3. incfinder predict output

List the result directory, then the four scoring files. Both commands are read-only.

<!-- step:list-output needs:weighted-run expect:sequence_results.csv -->

```bash
LC_ALL=C ls -1p output/001/
LC_ALL=C ls -1 output/001/scoring/
```

```text
details/
inc_predictions.xlsx
scoring/
sequence_results.csv
inc_label_predictions.csv
inc_results.csv
layer1_decisions.csv
layer2_probabilities.csv
```

The first four lines list the top level. The last four list `scoring/`. Start with `sequence_results.csv`, one row per input record. Its workbook counterpart is `Sequence_results`. The four scoring tables are in `scoring/` and the evidence is in `details/`. The 31 files include all subdirectories of this run.

## 4. incfinder predict output check

This is a read-only check. Run it in the activated environment. Update the path on the first line if you chose another directory.

<!-- step:read-run needs:list-output expect:CSV 4 x 42 -->

```bash
python -I -B - output/001 <<'PY'
import csv, json, sys
from collections import Counter
from pathlib import Path
root = Path(sys.argv[1])
meta = json.loads((root / "details/07_provenance/run_summary.json").read_bytes())
with (root / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = csv.DictReader(f)
    counts = Counter(row["status"] for row in rows)
    print("Run", meta["run_id"])
    print("CSV", sum(counts.values()), "x", len(rows.fieldnames))
    print(dict(counts))
PY
```

```text
Run b134ed80-ac76-4dc3-ac2b-c1b9a574865c
CSV 4 x 42
{'predicted': 1, 'skipped_below_minimum': 1, 'incomplete': 1, 'predicted_duplicate': 1}
```

Match the ID to your terminal in step 2. The CSV has 4 records, 42 columns and one row for each status below. See the [native guide](docs/guides/v0.5.0rc2-linux.21/01_native.md) for workbook checks, replacement history and other modes.

| status | Meaning |
|---|---|
| `predicted` | Completed |
| `predicted_duplicate` | Uses the representative record |
| `incomplete` | Missing a required result |
| `skipped_below_minimum` | Below the minimum length |

<a id="native-archive"></a>

### Guides

- [01 · Native command](docs/guides/v0.5.0rc2-linux.21/01_native.md)
- [02 · Installation and models](docs/guides/v0.5.0rc2-linux.21/02_setup.md)
- [03 · Reading results](docs/guides/v0.5.0rc2-linux.21/03_results.md)
- [04 · Batch inputs](docs/guides/v0.5.0rc2-linux.21/04_batch.md)
- [06 · Evidence files](docs/guides/v0.5.0rc2-linux.21/06_details.md)
- [CLI](docs/guides/v0.5.0rc2-linux.21/cli.md#cli-reference)

Linux x86-64 · Python 3.11 / 3.12 · V4

`execution_status=PASS` indicates execution success. Match `details/07_provenance/run_summary.json` to `sequence_results.csv`. [Field definitions](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.21/docs/PACKAGE-TABLES.en.md#outputs)
