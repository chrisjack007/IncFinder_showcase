# IncFinder

[简体中文](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/README.zh-CN.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [Release files for this tag](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)

IncFinder predicts candidate plasmid incompatibility (Inc) labels for each FASTA or FASTQ record and exports CSV and Excel in input order. This guide covers native Ubuntu 22.04.5 LTS on x86-64 CPU (glibc 2.35), distribution `v0.5.0rc2-linux.4`, engine `0.5.0rc2.post6` and frozen models `0.5.0rc2`.

[Model card and scope](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/docs/MODEL_CARD.en.md) · [Output tables](../../PACKAGE-TABLES.en.md) · [Licence](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/NT_V3_650M_TSRF_SW/LICENSE) · [Full CLI reference](../../guides/v0.5.0rc2-linux.4/cli.md#cli-reference)

[Portable launcher](#native-launcher) · [Install in an existing Conda environment](#native-conda) · [Analyze your own file](#native-input)

<a id="native-launcher"></a>

## Install and run the official example

With Bash, curl, OpenSSH (ssh-keygen -Y), tar, sha256sum and flock installed, create a fresh download directory. Check that the last line reads `Linux x86_64`. The launcher installs the bundled CPU runtime.

<!-- step:launcher-platform needs:setup expect:Linux x86_64 -->

```bash
mkdir -p "$HOME/IncFinder/downloads" &&
  cd "$HOME/IncFinder/downloads" &&
  work=$(mktemp -d linux.XXXXXXXX) &&
  cd "$work" &&
  uname -sm
```

Download the [launcher](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.4/incfinder-start), signed checksums and release public key from the same tag. Look for a good signature and `incfinder-start: OK` before continuing.

<!-- step:launcher-download needs:launcher-platform expect:incfinder-start: OK -->

```bash
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.4
asset=incfinder-start
(
set -e
for file in allowed_signers SHA256SUMS SHA256SUMS.sig "$asset"; do
  curl --fail --location --show-error \
    --output "$file" \
    "$release/$file"
done
printf '%s\n' '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | sha256sum --check - &&
  ssh-keygen -Y verify \
    -f allowed_signers \
    -I incfinder-release \
    -n incfinder-release \
    -s SHA256SUMS.sig < SHA256SUMS &&
  awk -v asset="$asset" '$2 == asset { print; found++ } END { if (found != 1) exit 1 }' SHA256SUMS > selected.sha256 &&
  sha256sum --check selected.sha256
)
```

The models occupy about 27.36 GB. Allow at least 60 GB on the model drive during setup, plus space for software and results. Request access to the [weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) and [implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model) with the same Hugging Face account and sign in at the install prompt. To reuse verified models, set `INCFINDER_MODEL_DIR` to their absolute path before the first launch.

<!-- step:launcher-example needs:launcher-download expect:Official example verified: 2/2 -->

```bash
chmod +x incfinder-start
./incfinder-start install
```

Look for `Official example verified: 2/2` and open the `CSV:` or `Excel:` path from this run. The official FASTA records should appear as `test_frag_000000001` followed by `test_frag_000000002`.

The `2/2` check compares these two records with the signed example reference. Raw-sequence runs use `--allow-encoder-drift`. In this run’s `run_summary.json`, `execution_status=PASS` means computation finished, while `status=RESEARCH_PREVIEW` and `scientific_equivalence=NOT_ESTABLISHED` record the evidence for new sequences. The example does not measure predictive accuracy. [Current output dictionary](../../PACKAGE-TABLES.en.md#outputs).

<a id="native-input"></a>

## Run the practice FASTQ and inspect its exports

From the launcher directory, download the fixed FASTQ and verify its SHA-256.

<!-- step:practice-download needs:launcher-example expect:own-reads.fastq: OK -->

```bash
curl --fail --location \
  --output own-reads.fastq \
  https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/v0.5.0rc2-linux.4/docs/guides/v0.5.0rc2-linux.4/examples/own-reads.fastq
printf '%s\n' 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | sha256sum --check -
```

Run the FASTQ. For your own data, replace `own-reads.fastq` with the quoted path to your file.

<!-- step:practice-run needs:practice-download expect:inc_results.csv and inc_predictions.xlsx -->

```bash
set -o pipefail
./incfinder-start run own-reads.fastq 2>&1 | tee practice.log
grep -E '^(CSV|Excel): ' practice.log
head -n 3 -- "$(sed -n 's/^CSV: //p' practice.log)"
```

For this FASTQ, `read-z` is `Inc Unclassified` and `read-a` is `IncFIA;IncFIB;IncFII`, in that order. The `Inc_result` worksheet in Excel should match the CSV.

<a id="native-conda"></a>

## Install in an existing compatible Conda environment

Activate a writable environment with the compatible dependencies. The installer includes the exact dependency versions in `environments/linux-64.lock`. In a fresh directory, download and verify the [Conda installer for this tag](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.4/incfinder-0.5.0rc2.post6-conda-linux-64.tar.gz).

<!-- step:conda-download needs:setup expect:signed Conda attachment SHA-256 -->

```bash
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.4
asset=incfinder-0.5.0rc2.post6-conda-linux-64.tar.gz
(
set -e
for file in allowed_signers SHA256SUMS SHA256SUMS.sig "$asset"; do
  curl --fail --location --show-error \
    --output "$file" \
    "$release/$file"
done
printf '%s\n' '25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b  allowed_signers' | sha256sum --check - &&
  ssh-keygen -Y verify \
    -f allowed_signers \
    -I incfinder-release \
    -n incfinder-release \
    -s SHA256SUMS.sig < SHA256SUMS &&
  awk -v asset="$asset" '$2 == asset { print; found++ } END { if (found != 1) exit 1 }' SHA256SUMS > selected.sha256 &&
  sha256sum --check selected.sha256
)
```

Extract and install the package. `command -v incfinder` should resolve inside the active `$CONDA_PREFIX/bin`, and the reported version should be `0.5.0rc2.post6`.

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
tar -xzf "$asset"
bash incfinder-0.5.0rc2.post6/install.sh
command -v incfinder
incfinder version
```

Select the model directory and check its contents. If verification passes, continue to the sample prediction.

<!-- step:conda-verify needs:conda-install expect:model SHA-256 -->

```bash
models="${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models/0.5.0rc2}"
incfinder models verify --model-dir "$models"
```

For a first download or missing files, sign in to the approved Hugging Face account from this environment, then install and verify the models.

<!-- step:conda-models needs:conda-install expect:verified models -->

```bash
hf auth login
incfinder models install \
  --model-dir "$models" \
  --download-rf \
  --download-ntv3
incfinder models verify --model-dir "$models"
incfinder doctor --model-dir "$models"
```

Run a CPU prediction on the packaged FASTA. Each run uses a fresh output directory and writes both exports under `official`.

<!-- step:conda-predict needs:conda-verify/conda-models expect:inc_results.csv and inc_predictions.xlsx -->

```bash
run_dir=$(mktemp -d)
incfinder predict "incfinder-0.5.0rc2.post6/examples/sample.fasta" \
  --model-dir "$models" \
  --output "$run_dir/official" \
  --device cpu \
  --batch-size 1 \
  --threads 4 \
  --jobs 1 \
  --threshold-mode ct \
  --allow-encoder-drift
head -n 3 -- "$run_dir/official/inc_results.csv"
printf '%s\n' "$run_dir/official/inc_predictions.xlsx"
```

[Environment checks, inputs and batch runs](../../guides/v0.5.0rc2-linux.4/operating.en.md) · [Research results, replay and recovery](../../guides/v0.5.0rc2-linux.4/research.md)

## Earlier releases

Read the [original Linux.2 guide](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.2/docs/guides/v0.5.0rc2-linux.2/README.md) for that signed release.

The last multiplatform distribution is [`v0.5.0rc2-dist.1`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1). [Browse versioned installation guides, original signed files and earlier documentation](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/docs/history/README.md).

- <a id="route-en-linux-launcher"></a>[dist.1 · Linux installation](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--first-install)
- <a id="guide-en-linux-incfinder-on-native-linux-x86-64"></a><a id="guide-en-linux-extended-guide-for-native-linux"></a><a id="guide-en-linux-first-install"></a><a id="guide-en-linux-first-run-with-the-official-launcher"></a><a id="guide-en-linux-1-prepare-your-terminal"></a><a id="guide-en-linux-1-check-the-platform-and-download-location"></a><a id="guide-en-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta-example"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-linux-4-read-the-results-from-this-official-run"></a><a id="guide-en-linux-4-read-the-csv-from-this-run"></a><a id="guide-en-linux-single-file"></a><a id="guide-en-linux-already-installed-analyze-one-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-launcher"></a><a id="guide-en-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-linux-1-download-and-check-the-practice-file"></a><a id="guide-en-linux-6-analyze-the-practice-reads-and-read-the-new-results"></a><a id="guide-en-linux-2-analyze-one-file"></a><a id="guide-en-linux-3-read-the-practice-csv"></a><a id="guide-en-linux-3-open-this-runs-csv-and-workbook"></a><a id="guide-en-linux-4-run-a-file-whose-name-contains-a-space"></a><a id="guide-en-linux-analyze-files-with-the-installed-launcher"></a><a id="guide-en-linux-batch-files"></a><a id="guide-en-linux-optional-analyze-a-directory-of-files"></a><a id="guide-en-linux-1-prepare-two-independent-inputs"></a><a id="guide-en-linux-2-run-each-file-and-keep-its-output-paths"></a><a id="guide-en-linux-settings-and-troubleshooting"></a><a id="guide-en-linux-conda-install"></a><a id="guide-en-linux-install-incfinder-in-your-active-conda-environment"></a><a id="guide-en-linux-1-check-the-active-environment-and-free-space"></a><a id="guide-en-linux-2-download-verify-and-extract-the-signed-patch"></a><a id="guide-en-linux-3-install-into-this-environment-and-call-the-cli"></a><a id="guide-en-linux-4-prepare-models-and-check-dependencies"></a><a id="guide-en-linux-5-analyze-the-official-fasta-from-the-verified-archive"></a><a id="guide-en-linux-6-open-the-official-csv-and-workbook"></a><a id="guide-en-linux-cli-single-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-conda-cli"></a><a id="guide-en-linux-1-check-which-incfinder-will-run"></a><a id="guide-en-linux-2-verify-the-installed-models"></a><a id="guide-en-linux-7-put-the-practice-fastq-in-your-inputs-directory"></a><a id="guide-en-linux-3-choose-the-practice-file-or-your-own-input"></a><a id="guide-en-linux-8-analyze-the-practice-reads"></a><a id="guide-en-linux-4-analyze-the-selected-file"></a><a id="guide-en-linux-9-open-the-practice-csv-and-workbook"></a><a id="guide-en-linux-5-open-this-runs-csv-and-excel-workbook"></a><a id="guide-en-linux-10-use-your-own-filename-including-spaces"></a><a id="guide-en-linux-6-use-a-filename-containing-spaces"></a>[dist.1 · Linux guide](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended)
- <a id="route-en-linux-launcher-daily"></a>[dist.1 · Linux input files](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--single-file)
- <a id="route-en-linux-conda"></a>[dist.1 · Conda installation](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--conda-install)
- <a id="route-en-linux-conda-daily"></a>[dist.1 · Conda CLI input files](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--cli-single-file)
- <a id="route-en-windows"></a><a id="guide-en-windows-first-run-on-native-windows"></a><a id="guide-en-windows-1-check-the-host"></a><a id="guide-en-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-windows-reopen-a-workbook-or-change-settings"></a>[dist.1 · Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#windows)
- <a id="route-en-docker-windows"></a><a id="guide-en-docker-windows-first-run-with-docker-on-a-windows-host"></a><a id="guide-en-docker-windows-1-check-the-host"></a><a id="guide-en-docker-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-windows-reopen-a-workbook-or-change-settings"></a>[dist.1 · Docker on Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#docker-windows)
- <a id="route-en-docker-linux"></a><a id="guide-en-docker-linux-first-run-with-docker-on-a-linux-host"></a><a id="guide-en-docker-linux-1-check-the-host"></a><a id="guide-en-docker-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-linux-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-linux-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-linux-reopen-a-workbook-or-change-settings"></a>[dist.1 · Docker on Linux](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#docker-linux)
- <a id="release-history"></a><a id="rc2-architecture"></a><a id="rc2-workflow"></a><a id="linux"></a><a id="first-install"></a><a id="sample-results"></a><a id="single-file"></a><a id="conda-install"></a><a id="other-platforms"></a><a id="windows"></a><a id="docker"></a><a id="quick-start"></a><a id="first-run"></a><a id="manual-installation-and-use"></a><a id="before-installing"></a><a id="from-download-to-results"></a>[dist.1 · Overview](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#home)
