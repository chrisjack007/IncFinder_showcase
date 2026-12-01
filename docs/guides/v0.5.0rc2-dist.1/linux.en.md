# IncFinder on native Linux x86-64

<!-- web-reader --> [Read the launcher guide on the homepage](https://chrisjack007.github.io/IncFinder_showcase/?lang=en&view=start#route-en-linux-launcher) · [Read the active Conda guide on the homepage](https://chrisjack007.github.io/IncFinder_showcase/?lang=en&view=start#route-en-linux-conda) · [Launcher daily use on the homepage](https://chrisjack007.github.io/IncFinder_showcase/?lang=en&view=start#route-en-linux-launcher-daily) · [CLI daily use on the homepage](https://chrisjack007.github.io/IncFinder_showcase/?lang=en&view=start#route-en-linux-conda-daily)

[First run with the launcher](#first-install) · [Install the CLI in your active Conda environment](#conda-install) · [Analyze your files with the installed launcher](#single-file) · [Analyze your files with the installed Conda CLI](#cli-single-file) · [Batch analysis with the launcher](#batch-files) · [Other platforms](README.md) · [简体中文](linux.zh-CN.md)

The recommended distribution **v0.5.0rc2-dist.1** includes engine **0.5.0rc2**. Open Bash in any directory. Start at the section for your installation method and copy its Bash blocks in order. Terminal excerpts shorten variable paths with an ellipsis. Your terminal prints the full paths.

<a id="first-install"></a>

## First run with the official launcher

Before downloading models, sign in to Hugging Face and request access to both repositories with the same account. Once approved, use a personal read token at the official login prompt. The terminal hides the token as you type. An existing verified model directory can be reused. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

The models occupy 27.36 GB. Allow at least 60 GB on the model drive for setup, plus space for the software and results. Check your quota on a shared machine. The first installation needs access to GitHub and Hugging Face, Bash, curl, GNU coreutils, tar, sed and an OpenSSH client with signature verification.

<a id="1-prepare-your-terminal"></a>

### 1. Check the platform and download location

Linux assigns a personal home directory to each account. Bash expands the system setting `$HOME` to that directory. Keep the system value. For user `lin` this is usually `/home/lin`, so `"$HOME/IncFinder"` would be `/home/lin/IncFinder`. Run this block from any directory.

```bash
uname -sm
command -v curl ssh-keygen tar sha256sum
mkdir -p "$HOME/IncFinder" && df -h "$HOME/IncFinder"
```

```text
$ uname -sm
Linux x86_64
$ command -v curl ssh-keygen tar sha256sum
/usr/bin/curl
/usr/bin/ssh-keygen
/usr/bin/tar
/usr/bin/sha256sum
```

Look for `Linux x86_64`, a path for each tool and enough available space on the drive.

<a id="2-download-and-verify-the-launcher"></a>

### 2. Download and verify the launcher

In the same Bash, download the Linux launcher to a temporary filename in your download directory. Compare its bytes to the SHA-256 from the signed distribution, then make the verified file executable.

```bash
(
  set -e
  cd "$HOME/IncFinder"
  curl -fLsS --retry 3 -o incfinder-start.download \
    'https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64'
  echo '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8  incfinder-start.download' | LC_ALL=C sha256sum -c -
  chmod u+x incfinder-start.download
  mv -- incfinder-start.download incfinder-start
)
```

```text
$ echo '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8  incfinder-start.download' | LC_ALL=C sha256sum -c -
incfinder-start.download: OK
```

Continue when the checksum says `OK`. If it fails, repeat the download block. [Signed launcher checksums](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/SHA256SUMS)

<a id="3-install-and-run-the-official-fasta-example"></a>

### 3. Install and run the official FASTA

In the same terminal, run `install`. The launcher prepares the software and models and analyzes the bundled FASTA. Bash sets `demo_log` to the new filename returned by `mktemp`, for example `/tmp/tmp.A1b2C3`. Keep the generated value. The log records just this run while `tee` shows the same output on screen.

```bash
set -o pipefail
demo_log=$(mktemp) && "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" install | tee "$demo_log"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
官方示例核验通过 / Official example verified: 2/2 · linux · CPU · ct
```

Look for `Official example verified: 2/2` and the two `test_frag` records. The printed CSV and Excel paths belong to this run under `"$HOME/IncFinder/results/v0.5.0rc2-dist.1/linux/"`. A 401 or 403 during model download calls for checking the account and its access to both repositories.

<a id="4-read-the-results-from-this-official-run"></a>

### 4. Read the CSV from this run

In the same Bash, read the full CSV path from the official run log. Display its header and first records.

```bash
head -n 4 -- "$(sed -n 's/^CSV: //p' "$demo_log")"
```

```text
$ head -n 4 -- "$(sed -n 's/^CSV: //p' "$demo_log")"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
```

The official example contains two rows. Open the workbook at the `Excel:` path in the same terminal output.

<a id="single-file"></a>

<a id="already-installed-analyze-one-file"></a>

## Analyze your files with the installed launcher

Open a fresh Bash in any directory. Linux assigns each account a home directory, which Bash expands as `$HOME`. Keep the system value. For example, user `lin` may have `/home/lin`. The installed launcher is `"$HOME/IncFinder/incfinder-start"`. Use `"$HOME/IncFinder/inputs"` for small inputs, or pass an existing data-drive path directly. This chapter creates a new log for your file.

<a id="5-download-and-verify-the-practice-fastq"></a>

### 1. Download and check the practice file

From any directory, put the official two-record FASTQ in your input directory and verify its checksum. The commands check an existing file with this name before you analyze it.

```bash
(
  set -e
  mkdir -p "$HOME/IncFinder/inputs"
  cd "$HOME/IncFinder/inputs"
  if [[ ! -e own-reads.fastq ]]; then
    curl -fLsS --retry 3 -o own-reads.fastq.download \
      'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
    mv -n -- own-reads.fastq.download own-reads.fastq
  fi
  echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
)
```

```text
$ echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
own-reads.fastq: OK
```

Look for `own-reads.fastq: OK`. If a file with this name has different contents, keep it as your own data and place the official practice download in the designated location before continuing.

<a id="6-analyze-the-practice-reads-and-read-the-new-results"></a>

### 2. Analyze one file

Run the installed launcher on the practice file in this Bash. Bash sets `run_log` to a new filename from `mktemp`, for example `/tmp/tmp.X7y8Z9`. Keep the generated value. The braces and `tee` record this run for the next step.

```bash
set -o pipefail
run_log=$(mktemp) && {
  "$HOME/IncFinder/incfinder-start" run "$HOME/IncFinder/inputs/own-reads.fastq"
} | tee "$run_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" run "$HOME/IncFinder/inputs/own-reads.fastq"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

The records appear as `read-z` then `read-a`. The printed CSV and Excel paths identify a new results directory. For your own data keep its filename and replace only the path following `run`. Large data can stay on their original drive. For example, a quoted server path can be `"/data/lin/June reads/sample A.fastq.gz"`. The launcher recognizes FASTA and FASTQ by content. A `.gz` input must be a gzip stream.

<a id="3-read-the-practice-csv"></a>

### 3. Open this run’s CSV and workbook

In the same terminal, let Bash read the two absolute paths printed in this run. It assigns them to `csv` and `excel`, for example `/home/lin/IncFinder/results/v0.5.0rc2-dist.1/linux/run-…/inc_results.csv`. Preview the CSV and use the Python 3 standard library to read `Inc_result`, the fourth sheet of this version’s workbook.

```bash
csv=$(sed -n 's/^CSV: //p' "$run_log")
excel=$(sed -n 's/^Excel: //p' "$run_log")
head -n 3 -- "$csv"
python3 - "$excel" <<'PY'
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as workbook:
    sheet = ET.fromstring(workbook.read("xl/worksheets/sheet4.xml"))
    for row in sheet.findall(".//{*}sheetData/{*}row")[:3]:
        print(*(cell.findtext("{*}is/{*}t") for cell in row.findall("{*}c")[1:3]))
PY
```

```text
$ head -n 3 -- "$csv"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
$ python3 - "$excel" <<'PY'
…
PY
Header Result
read-z Inc Unclassified
read-a IncFIA;IncFIB;IncFII
```

Both previews show `read-z` followed by `read-a`. On a Linux desktop with a spreadsheet application, `xdg-open "$excel"` opens the same workbook. [Result fields](../../../README.md#sample-results)

### 4. Run a file whose name contains a space

In the same terminal, `mktemp` assigns a fresh directory to `example_dir`, for example `/home/lin/IncFinder/inputs/demo.ABC123`. Copy the practice data there under a name containing a space. `run_log` will point to this run’s new log.

```bash
example_dir=$(mktemp -d "$HOME/IncFinder/inputs/demo.XXXXXX") &&
  cp -- "$HOME/IncFinder/inputs/own-reads.fastq" "$example_dir/sample A.fastq" &&
  run_log=$(mktemp) &&
  "$HOME/IncFinder/incfinder-start" run "$example_dir/sample A.fastq" | tee "$run_log"
```

```text
$ "$HOME/IncFinder/incfinder-start" run "$example_dir/sample A.fastq" | tee "$run_log"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
```

Repeat the preview block above to open this run’s two files. Double quotes keep the path with spaces together. Type a filename prefix and press Tab to complete it. For your data, change only the input path after `run`.

<a id="batch-files"></a>

## Optional: analyze a directory of files

### 1. Prepare two independent inputs

Start in Bash after downloading the practice FASTQ. The command creates a new directory and assigns its path to `batch_dir`, for example `/home/lin/IncFinder/batch-inputs.a1B2c3`. Keep that value for this exercise. For an existing directory, set it to the original path, for example `batch_dir="/data/lin/June reads"`.

```bash
batch_dir=$(mktemp -d "$HOME/IncFinder/batch-inputs.XXXXXX") && (
  set -e
  cd "$batch_dir"
  cp -- "$HOME/IncFinder/inputs/own-reads.fastq" .
  curl -fLsS --retry 3 -o 'official A.fasta' \
    'https://chrisjack007.github.io/IncFinder_showcase/NT_V3_650M_TSRF_SW/examples/sample.fasta'
  echo '60711fabe9ad3911a43637e0a8a6b8fb074996a7507f2dfa3007866786b1d956  official A.fasta' | LC_ALL=C sha256sum -c -
  gzip -- 'official A.fasta'
  printf '%s\n' *
)
```

```text
$ gzip -- 'official A.fasta'
$ printf '%s\n' *
official A.fasta.gz
own-reads.fastq
```

The directory now holds a gzip-compressed official FASTA and a plain practice FASTQ. Each input will have its own results.

### 2. Run each file and keep its output paths

In the same Bash, `mktemp` supplies a new `batch_log`, for example `/home/lin/IncFinder/batch-run.X7y8Z9`. Bash sets `PWD` to the working directory and `file` to one input at a time. The loop initializes `seen` and `status` to zero to track whether it found an input and whether any run failed. Keep these automatic settings. It checks regular files in this directory with FASTA, FASTQ or gzip extensions, ignoring case.

```bash
set -o pipefail
batch_log=$(mktemp "$HOME/IncFinder/batch-run.XXXXXX") && (
  printf 'Batch log: %s\n' "$batch_log"
  cd -- "$batch_dir" || exit 1
  shopt -s nullglob nocaseglob
  seen=0
  status=0
  for file in "$PWD"/*.{fa,fas,fna,fasta,fq,fastq,gz}; do
    [[ -f "$file" ]] || continue
    seen=1
    printf '\nInput: %s\n' "$file"
    if ! "$HOME/IncFinder/incfinder-start" run "$file"; then
      printf 'Failed, continuing: %s\n' "$file" >&2
      status=1
    fi
  done
  (( seen )) || printf 'No matching input files.\n'
  exit "$status"
) 2>&1 | tee "$batch_log"
```

```text
$ printf '\nInput: %s\n' "$file"
Input: …/own-reads.fastq
$ "$HOME/IncFinder/incfinder-start" run "$file"
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  read-z  →  Inc Unclassified
  read-a  →  IncFIA;IncFIB;IncFII
Input: …/official A.fasta.gz
CSV: …/inc_results.csv
Excel: …/inc_predictions.xlsx
  test_frag_000000001  →  IncFIA;IncFIB;IncFII
  test_frag_000000002  →  Inc Unclassified
```

Each input is printed directly before its CSV and Excel paths. An empty directory prints a message and succeeds. If one file fails, the loop names it, continues with the remaining files and returns status 1 for the batch.

<a id="settings-and-troubleshooting"></a>

The launcher menu also lets you select a verified model directory and change future result locations. The commands above use the default results directory.

<a id="conda-install"></a>

## Install incfinder in your active Conda environment

Start in a new Bash with your existing compatible environment. Its name is up to you. Linux installer patch **v0.5.0rc2-installer.2** installs engine **0.5.0rc2**. We tested Python 3.12.15, NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.0, joblib 1.5.3, PyTorch 2.11.0 CPU, transformers 4.57.6 and openpyxl 3.1.5.

**Personal authorization.** For the first download, request read access to both Hugging Face repositories and run `hf auth login` in your active environment. Enter your token only at the official prompt. You may reuse a verified model cache. Models occupy about 27.36 GB. Allow at least 60 GB for initial model setup plus space for software and results. [NTv3 weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Base implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) · [Hugging Face login](https://huggingface.co/docs/huggingface_hub/v0.36.0/guides/cli#hf-auth-login)

### 1. Check the active environment and free space

Open Bash anywhere and activate your usual target environment. Linux assigns each account a personal home directory. Bash expands the system value `$HOME` to that location, for example `/home/lin` for user lin. Activating Conda sets `$CONDA_PREFIX` to the full environment path, such as `/home/lin/miniforge3/envs/research-tools`. Keep both values. Check the writable prefix, required tools and free space.

```bash
test -n "${CONDA_PREFIX:-}" && test -w "$CONDA_PREFIX/conda-meta" &&
  printf 'Active prefix: %s\n' "$CONDA_PREFIX" && python -V
uname -sm
command -v curl ssh-keygen sha256sum tar
df -h "$HOME"
```

```text
$ python -V
Python 3.12.15
$ uname -sm
Linux x86_64
```

Look for your active prefix, Python version, `Linux x86_64` and four tool paths. If the prefix line is missing, activate an environment you can write to.

### 2. Download, verify and extract the signed patch

In this Bash, the block sets `release` to the fixed release URL and assigns each of the five filenames in turn to `file`, for example `SHA256SUMS`. Keep both values. Files go into the dedicated `"$HOME/IncFinder/installer.2"` directory, for example `/home/lin/IncFinder/installer.2`.

```bash
(
  set -e
  mkdir -p "$HOME/IncFinder/installer.2"
  cd "$HOME/IncFinder/installer.2"
  release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-installer.2
  for file in allowed_signers SHA256SUMS SHA256SUMS.sig installer-patch.json incfinder-0.5.0rc2-installer.2-linux-64.tar.gz; do
    curl -fLsS --retry 3 -o "$file" "$release/$file"
  done
  echo '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | LC_ALL=C sha256sum -c -
  ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
  LC_ALL=C sha256sum --check --strict SHA256SUMS
  tar -xzf incfinder-0.5.0rc2-installer.2-linux-64.tar.gz
)
```

```text
$ ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
Good "incfinder-release" signature for incfinder-release with ED25519 key SHA256:MoIhr1BXeQBxbBFtycnWNica1CWnm/uguMkVGUnJGXY
$ LC_ALL=C sha256sum --check --strict SHA256SUMS
allowed_signers: OK
incfinder-0.5.0rc2-installer.2-linux-64.tar.gz: OK
installer-patch.json: OK
```

Look for the registered fingerprint and three `OK` results. Continue after extraction succeeds. [Installer patch release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-installer.2)

### 3. Install into this environment and call the CLI

Run the installer from your current directory. Read the transaction before confirming. On the compatible test environments it added only `incfinder 0.5.0rc2`. Enter `y` if the proposed changes are what you expect.

```bash
bash "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/install.sh" &&
  test "$(command -v incfinder)" = "$CONDA_PREFIX/bin/incfinder" &&
  command -v incfinder && incfinder version
```

```text
$ bash "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/install.sh"
…
incfinder 0.5.0rc2
$ command -v incfinder
…/envs/research-tools/bin/incfinder
$ incfinder version
incfinder 0.5.0rc2
```

The executable must be in your active environment’s `bin` directory and report `0.5.0rc2`. In a new Bash, activate this same environment as usual and run `command -v incfinder` and `incfinder version` from anywhere.

### 4. Prepare models and check dependencies

Bash assigns the model directory to `models`. If you or your administrator set `INCFINDER_MODEL_DIR`, the block uses that cache. Otherwise it uses `"$HOME/IncFinder/models/0.5.0rc2"`, for example `/home/lin/IncFinder/models/0.5.0rc2`. Complete the personal login above before your first download. The block prepares missing weights, verifies the directory and checks the environment.

```bash
models="${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models/0.5.0rc2}"
if [[ ! -s "$models/ntv3/model.safetensors" || ! -s "$models/rf/stage1.joblib" || ! -s "$models/rf/stage2.joblib" ]]; then
  incfinder models install --model-dir "$models" --download-rf --download-ntv3
fi &&
  incfinder models verify --model-dir "$models" &&
  incfinder doctor --model-dir "$models"
```

```text
$ incfinder models verify --model-dir "$models"
{
  "status": "PASS",
…
$ incfinder doctor --model-dir "$models"
{
  "status": "PASS",
…
```

Both checks must report top-level `status` equal to `PASS`. The verified cache used here contained 14 files totaling 27,355,546,961 bytes. If doctor identifies a missing or incompatible dependency, compare the target environment with the released `environment.yml`, then repeat this step. In the minimal test environment version succeeded, while doctor and predict exited 2.

### 5. Analyze the official FASTA from the verified archive

Use the extracted `examples/sample.fasta`. The CLI needs an output directory that does not yet exist. Bash assigns the new temporary parent to `run_dir`, for example `/home/lin/IncFinder/results/cli/run.A1b2C3d4`. Keep the generated path. The CLI creates the `official` subdirectory. The launcher has its own default under `results/v0.5.0rc2-dist.1/linux/`.

```bash
mkdir -p "$HOME/IncFinder/results/cli"
run_dir=$(mktemp -d "$HOME/IncFinder/results/cli/run.XXXXXXXX") &&
incfinder predict "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/examples/sample.fasta" \
  --model-dir "$models" \
  --output "$run_dir/official" \
  --device cpu \
  --batch-size 1 \
  --threads 4 \
  --jobs 1 \
  --threshold-mode ct \
  --allow-encoder-drift
```

```text
$ incfinder predict "$HOME/IncFinder/installer.2/incfinder-0.5.0rc2/examples/sample.fasta" \
  --model-dir "$models" \
  --output "$run_dir/official" \
  --device cpu \
  --batch-size 1 \
  --threads 4 \
  --jobs 1 \
  --threshold-mode ct \
  --allow-encoder-drift
Verifying frozen model files (SHA-256)...
Writing and reading back the XLSX workbook...
…
  "execution_status": "PASS",
```

Look for `execution_status` equal to `PASS`. This run uses CPU, four threads, one RF job and the released ct thresholds. Encoder equivalence remains unestablished. The explicit drift flag accepts that research-preview condition.

### 6. Open the official CSV and workbook

Bash assigns the official output path to `report`, for example `/home/lin/IncFinder/results/cli/run.A1b2C3d4/official`. Keep the generated value. Print both paths, the CSV header and records, and the two rows read directly from the workbook’s `Inc_result` sheet.

```bash
report="$run_dir/official"
printf 'CSV: %s\nExcel: %s\n' "$report/inc_results.csv" "$report/inc_predictions.xlsx"
head -n 3 -- "$report/inc_results.csv"
python - "$report/inc_predictions.xlsx" <<'PY'
import sys
from openpyxl import load_workbook
book = load_workbook(sys.argv[1], read_only=True, data_only=True)
for row in book["Inc_result"].iter_rows(min_row=2, max_row=3, values_only=True):
    print(row[1], row[2])
book.close()
PY
```

```text
$ head -n 3 -- "$report/inc_results.csv"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,test_frag_000000001,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
1,test_frag_000000002,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
$ python - "$report/inc_predictions.xlsx" <<'PY'
…
PY
test_frag_000000001 IncFIA;IncFIB;IncFII
test_frag_000000002 Inc Unclassified
```

Both formats must list `test_frag_000000001` followed by `test_frag_000000002`. You can also open the printed Excel path in a spreadsheet application.

[Next time, start at the installed CLI section to analyze your files.](#cli-single-file)

<a id="cli-single-file"></a>

## Analyze your files with the installed Conda CLI

Open a new Bash in any directory and activate your usual compatible Conda environment containing `incfinder`. Linux assigns each account a home directory. Bash gets `$HOME` from the system, for example `/home/lin` for the account `lin`. Conda sets `$CONDA_PREFIX` on activation, for example `/home/lin/miniforge3/envs/research-tools`. Keep the values provided by your system.

### 1. Check which incfinder will run

Run this in your new terminal. Check that Bash will start the executable in the active environment’s `bin` directory.

```bash
test -n "${CONDA_PREFIX:-}" &&
  test "$(command -v incfinder)" = "$CONDA_PREFIX/bin/incfinder" &&
  command -v incfinder && incfinder version
```

```text
$ command -v incfinder && incfinder version
…/envs/research-tools/bin/incfinder
incfinder 0.5.0rc2
```

Continue when the path belongs to your environment and the version is `0.5.0rc2`. If these lines are missing, activate the environment containing the CLI.

### 2. Verify the installed models

The CLI uses `INCFINDER_MODEL_DIR` when configured, then the model location saved by the official installer. If neither is configured, this block sets the tutorial’s default for this Bash, for example `/home/lin/IncFinder/models/0.5.0rc2`. It verifies the installed files offline.

```bash
if [[ ! -v INCFINDER_MODEL_DIR && ! -e "$CONDA_PREFIX/share/incfinder/model-location.json" ]]; then
  export INCFINDER_MODEL_DIR="$HOME/IncFinder/models/0.5.0rc2"
fi
incfinder models verify
```

```text
$ incfinder models verify
{
  "status": "PASS",
  …
```

Proceed when the top-level `status` is `PASS`. If files are missing or verification fails, use the [model setup instructions](#conda-install) to check the location used by your installation.

<a id="7-put-the-practice-fastq-in-your-inputs-directory"></a>

### 3. Choose the practice file or your own input

Prepare and verify the practice FASTQ under `IncFinder/inputs/` in your home directory. The last line sets `input` to its path, for example `/home/lin/IncFinder/inputs/own-reads.fastq`. For your own data, set only `input` to the original path and keep the filename.

```bash
(
  set -e
  mkdir -p "$HOME/IncFinder/inputs"
  cd "$HOME/IncFinder/inputs"
  if [[ ! -e own-reads.fastq ]]; then
    curl -fLsS --retry 3 -o own-reads.fastq.download \
      'https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq'
    mv -n -- own-reads.fastq.download own-reads.fastq
  fi
  echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
) &&
  input="$HOME/IncFinder/inputs/own-reads.fastq"
```

```text
$ echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | LC_ALL=C sha256sum -c -
own-reads.fastq: OK
```

Use the practice file once its digest is OK. Personal FASTA, FASTQ and genuine gzip-compressed `.gz` files can stay on their original storage.

<a id="8-analyze-the-practice-reads"></a>

### 4. Analyze the selected file

In the same Bash, `mktemp` creates a fresh parent directory named by `run_dir`. Bash sets `report` to a new child path, for example `/home/lin/IncFinder/results/cli/run.a1b2c3d4/result`. The CLI creates that child. Copy this block again for each new analysis.

```bash
mkdir -p "$HOME/IncFinder/results/cli" &&
  run_dir=$(mktemp -d "$HOME/IncFinder/results/cli/run.XXXXXXXX") &&
  report="$run_dir/result" &&
  incfinder predict "$input" \
    --output "$report" \
    --device cpu \
    --batch-size 1 \
    --threads 4 \
    --jobs 1 \
    --threshold-mode ct \
    --allow-encoder-drift
```

```text
$ mkdir -p "$HOME/IncFinder/results/cli" &&
  run_dir=$(mktemp -d "$HOME/IncFinder/results/cli/run.XXXXXXXX") &&
  report="$run_dir/result" &&
  incfinder predict "$input" \
    --output "$report" \
    --device cpu \
    --batch-size 1 \
    --threads 4 \
    --jobs 1 \
    --threshold-mode ct \
    --allow-encoder-drift
Verifying frozen model files (SHA-256)...
Writing and reading back the XLSX workbook...
…
  "execution_status": "PASS",
```

Open the results once `execution_status` reads `PASS`. This CLI route uses `results/cli`. The official launcher prints its own run directory.

<a id="9-open-the-practice-csv-and-workbook"></a>

### 5. Open this run’s CSV and Excel workbook

Use the `report` from this run. Print both full paths, preview the CSV and open the workbook’s `Inc_result` sheet with Python from the active environment.

```bash
printf 'CSV: %s\nExcel: %s\n' "$report/inc_results.csv" "$report/inc_predictions.xlsx"
head -n 3 -- "$report/inc_results.csv"
python - "$report/inc_predictions.xlsx" <<'PY'
import sys
from openpyxl import load_workbook
book = load_workbook(sys.argv[1], read_only=True, data_only=True)
for row in book["Inc_result"].iter_rows(min_row=2, max_row=3, values_only=True):
    print(row[1], row[2])
book.close()
PY
```

```text
$ head -n 3 -- "$report/inc_results.csv"
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
$ python - "$report/inc_predictions.xlsx" <<'PY'
…
PY
read-z Inc Unclassified
read-a IncFIA;IncFIB;IncFII
```

Both previews list `read-z` followed by `read-a` for the practice input. On a desktop you can also open the workbook at the exact path printed above.

<a id="10-use-your-own-filename-including-spaces"></a>

### 6. Use a filename containing spaces

Stay in the same terminal. `mktemp` sets `example_dir` to a fresh demonstration directory, for example `/home/lin/IncFinder/inputs/demo.ABC123`. The commands create a real `sample A.fastq` and select it as `input`.

```bash
example_dir=$(mktemp -d "$HOME/IncFinder/inputs/demo.XXXXXX") &&
  cp -- "$HOME/IncFinder/inputs/own-reads.fastq" "$example_dir/sample A.fastq" &&
  input="$example_dir/sample A.fastq" &&
  printf 'Input: %s\n' "$input"
```

```text
$ printf 'Input: %s\n' "$input"
Input: …/IncFinder/inputs/demo.…/sample A.fastq
```

Copy steps 4 and 5 again. Expect new `CSV:` and `Excel:` paths and the same two practice records. For your own file change only the value of `input`. Keep the quotes around spaces, or complete a path prefix with Tab.
