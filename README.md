# IncFinder

**English** · [简体中文](README.zh-CN.md)

IncFinder predicts candidate plasmid incompatibility (Inc) labels for each FASTA or FASTQ record and writes the results to CSV and Excel in input order. This walkthrough uses native Linux x86-64, release launcher `v0.5.0rc2-dist.1` and engine `0.5.0rc2`.

<a id="release-history"></a>
<a id="rc2-architecture"></a>

**Research preview** · [Model card and performance](docs/MODEL_CARD.en.md) · [Label provenance](provenance/README.md) · [Result tables](docs/PACKAGE-TABLES.en.md) · [Release history and reproduction](docs/history/README.md) · [Research licence](NT_V3_650M_TSRF_SW/LICENSE)

<a id="quick-start"></a>
<a id="first-run"></a>
<a id="rc2-workflow"></a>
<a id="linux"></a>
<a id="manual-installation-and-use"></a>
<a id="before-installing"></a>
<a id="from-download-to-results"></a>

<!-- platform-guides -->

<a id="platform-guides"></a>

<a id="route-en-linux-launcher"></a><a id="guide-en-linux-incfinder-on-native-linux-x86-64"></a><a id="guide-en-linux-extended-guide-for-native-linux"></a><a id="guide-en-linux-first-install"></a><a id="guide-en-linux-first-run-with-the-official-launcher"></a><a id="guide-en-linux-1-prepare-your-terminal"></a><a id="guide-en-linux-1-check-the-platform-and-download-location"></a><a id="guide-en-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta-example"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-linux-4-read-the-results-from-this-official-run"></a><a id="guide-en-linux-4-read-the-csv-from-this-run"></a><a id="first-install"></a>

## Download and install

Open Bash in a writable directory on native Linux x86-64. Download the release launcher here as `incfinder-start`.

```bash
curl -fL \
  --output incfinder-start \
  https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-dist.1/incfinder-start-0.5.0rc2-dist.1-linux-amd64
```

Download the practice reads into the same directory.

```bash
curl -fL \
  --output own-reads.fastq \
  https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq
```

Verify the launcher. Continue when you see `incfinder-start: OK`.

```bash
echo '8f3a8b13e796482c7adaaf0556563d45afe30c6fad45d998d79dc2903c56f3f8  incfinder-start' | sha256sum --check
```

Make the launcher executable.

```bash
chmod +x incfinder-start
```

For the first model download, get read access to both Hugging Face repositories with the same account and use its read token at the official login prompt. The models occupy about 27.36 GB. Allow at least 60 GB on the model drive for setup, plus space for the runtime and results. You can reuse a complete, verified model directory. [Model weights](https://huggingface.co/InstaDeepAI/NTv3_650M_pre) · [Model implementation](https://huggingface.co/InstaDeepAI/ntv3_base_model)

Install the software and run the bundled official FASTA example.

```bash
./incfinder-start install
```

When both records match the signed reference, the terminal prints

```text
Official example verified: 2/2
```

<a id="sample-results"></a>

## Run the practice FASTQ and read its results

Print the full paths of the two files you just downloaded.

```bash
realpath -- incfinder-start own-reads.fastq
```

Verify the FASTQ. Continue when you see `own-reads.fastq: OK`.

```bash
echo 'f0d346fcccd696bcdbcad20e938e26f6e0f4c32b00364e38032a3584dbe7bd41  own-reads.fastq' | sha256sum --check
```

Read the first complete record.

```bash
head -n 4 -- own-reads.fastq
```

The first record starts as shown below. `@read-z` names the record. The sequence follows on line two, `+` separates it from the quality string, and each quality character corresponds to one base. The excerpt shortens the two long lines with `…`.

```text
@read-z
TGGGCGTGTCGCGTGCGCAA…
+
IIIIIIIIIIIIIIIIIIII…
```

Analyze the practice file. `tee` displays the output and saves it to `practice.log` in the current directory.

```bash
./incfinder-start run own-reads.fastq 2>&1 | tee practice.log
```

Read the full CSV and Excel paths from this log. By default the launcher creates a new subdirectory for each run under `~/IncFinder/results/v0.5.0rc2-dist.1/linux/`, where `~` means your home directory.

```bash
grep -E '^(CSV|Excel): ' practice.log
```

Preview the header and both rows of the CSV named in this log.

```bash
head -n 3 -- "$(sed -n 's/^CSV: //p' practice.log)"
```

```text
row_index,Header,Result,final_status,predicted_label_count,predicted_labels,gate_pass,internal_status,Scientific_status
0,read-z,Inc Unclassified,Inc_unclassified,0,,0,Unclassified,RESEARCH_PREVIEW
1,read-a,IncFIA;IncFIB;IncFII,Inc_classified,3,IncFIA;IncFIB;IncFII,1,Inc_called,RESEARCH_PREVIEW
```

`Header` is the input record name. `Result` reports the candidate Inc labels for that record, separated by semicolons when there are several. In input order, `read-z` gives `Inc Unclassified` and `read-a` gives `IncFIA;IncFIB;IncFII`. Open the workbook at this run’s `Excel:` path and check the same names and calls in its `Inc_result` worksheet.

[Download the practice FASTQ](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/examples/own-reads.fastq) · [Download its measured result CSV](https://chrisjack007.github.io/IncFinder_showcase/docs/guides/v0.5.0rc2-dist.1/screenshots/examples/own-fastq/inc_results.csv)

<a id="route-en-linux-launcher-daily"></a><a id="guide-en-linux-single-file"></a><a id="guide-en-linux-already-installed-analyze-one-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-launcher"></a><a id="guide-en-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-linux-1-download-and-check-the-practice-file"></a><a id="guide-en-linux-6-analyze-the-practice-reads-and-read-the-new-results"></a><a id="guide-en-linux-2-analyze-one-file"></a><a id="guide-en-linux-3-read-the-practice-csv"></a><a id="guide-en-linux-3-open-this-runs-csv-and-workbook"></a><a id="guide-en-linux-4-run-a-file-whose-name-contains-a-space"></a><a id="guide-en-linux-analyze-files-with-the-installed-launcher"></a><a id="guide-en-linux-batch-files"></a><a id="guide-en-linux-optional-analyze-a-directory-of-files"></a><a id="guide-en-linux-1-prepare-two-independent-inputs"></a><a id="guide-en-linux-2-run-each-file-and-keep-its-output-paths"></a><a id="guide-en-linux-settings-and-troubleshooting"></a><a id="single-file"></a>

## Analyze your own file

You can put a small file in the current directory under its original name. A large file can stay on its data drive. The example below uses `sample.fastq.gz`.

**Optional replay.** To reproduce the two practice records when there is no `sample.fastq.gz` in this directory, create it with the following command. Skip this step when using your own input.

```bash
(set -C; gzip -c -- own-reads.fastq > sample.fastq.gz)
```

Locate the input and store its full path in `sample`. If it lives on another drive, put its actual full path between the quotes.

```bash
sample=$(realpath -e -- "sample.fastq.gz")
```

Check which file you selected.

```bash
printf '%s\n' "$sample"
```

Check the gzip stream. A successful check prints nothing.

```bash
gzip -t -- "$sample"
```

Preview the first four decompressed lines.

```bash
gzip -cd -- "$sample" | head -n 4
```

Keep the quotes around the path. Save this run’s output to a separate `sample.log`.

```bash
./incfinder-start run "$sample" 2>&1 | tee sample.log
```

Print this run’s CSV and Excel paths.

```bash
grep -E '^(CSV|Excel): ' sample.log
```

Preview the CSV header and the first two records from this run.

```bash
head -n 3 -- "$(sed -n 's/^CSV: //p' sample.log)"
```

If you compressed the practice reads, the record order and calls should match the measured CSV above. For your own data, read the results at the paths in your `sample.log`.

<a id="route-en-linux-conda"></a><a id="route-en-linux-conda-daily"></a><a id="guide-en-linux-conda-install"></a><a id="guide-en-linux-install-incfinder-in-your-active-conda-environment"></a><a id="guide-en-linux-1-check-the-active-environment-and-free-space"></a><a id="guide-en-linux-2-download-verify-and-extract-the-signed-patch"></a><a id="guide-en-linux-3-install-into-this-environment-and-call-the-cli"></a><a id="guide-en-linux-4-prepare-models-and-check-dependencies"></a><a id="guide-en-linux-5-analyze-the-official-fasta-from-the-verified-archive"></a><a id="guide-en-linux-6-open-the-official-csv-and-workbook"></a><a id="guide-en-linux-cli-single-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-conda-cli"></a><a id="guide-en-linux-1-check-which-incfinder-will-run"></a><a id="guide-en-linux-2-verify-the-installed-models"></a><a id="guide-en-linux-7-put-the-practice-fastq-in-your-inputs-directory"></a><a id="guide-en-linux-3-choose-the-practice-file-or-your-own-input"></a><a id="guide-en-linux-8-analyze-the-practice-reads"></a><a id="guide-en-linux-4-analyze-the-selected-file"></a><a id="guide-en-linux-9-open-the-practice-csv-and-workbook"></a><a id="guide-en-linux-5-open-this-runs-csv-and-excel-workbook"></a><a id="guide-en-linux-10-use-your-own-filename-including-spaces"></a><a id="guide-en-linux-6-use-a-filename-containing-spaces"></a><a id="conda-install"></a>

## Use an existing compatible Conda environment

On native Linux you can verify and install `v0.5.0rc2-installer.2` into an active, writable Conda environment with compatible dependencies, then call `incfinder version` and `incfinder predict` directly. Choose your own environment name. The guide covers signature verification, dependency versions, model checks and a sample prediction. [Install and use incfinder in your active environment](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/linux.en.md#conda-install)

<a id="other-platforms"></a>

## Other platform guides

- <a id="route-en-windows"></a><a id="guide-en-windows-first-run-on-native-windows"></a><a id="guide-en-windows-1-check-the-host"></a><a id="guide-en-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-windows-reopen-a-workbook-or-change-settings"></a><a id="windows"></a>[Windows](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/windows.en.md)
- <a id="route-en-docker-windows"></a><a id="guide-en-docker-windows-first-run-with-docker-on-a-windows-host"></a><a id="guide-en-docker-windows-1-check-the-host"></a><a id="guide-en-docker-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-windows-reopen-a-workbook-or-change-settings"></a><a id="docker"></a>[Docker on a Windows host](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-windows.en.md)
- <a id="route-en-docker-linux"></a><a id="guide-en-docker-linux-first-run-with-docker-on-a-linux-host"></a><a id="guide-en-docker-linux-1-check-the-host"></a><a id="guide-en-docker-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-linux-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-linux-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-linux-reopen-a-workbook-or-change-settings"></a>[Docker on a Linux host](https://github.com/chrisjack007/IncFinder_showcase/blob/main/docs/guides/v0.5.0rc2-dist.1/docker-linux.en.md)

<!-- /platform-guides -->
