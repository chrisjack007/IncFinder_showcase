# IncFinder

[简体中文](README.zh-CN.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [Release files for this tag](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.20)

IncFinder predicts candidate plasmid incompatibility (Inc) labels for each FASTA or FASTQ record and exports CSV and Excel in input order. This version is a **Conda installer** (`v0.5.0rc2-linux.20`, engine `0.5.0rc2.post21`, frozen models `0.5.0rc2`) for an existing Conda environment on Linux x86-64.

Follow your private guide for an unsigned candidate. Public download instructions apply after publication.

| What do you need? | Start here |
|---|---|
| First run | [Download and check](../../guides/v0.5.0rc2-linux.20/install.en.md) → [Install, verify and run the example](../../guides/v0.5.0rc2-linux.20/quickstart.en.md#setup) |
| Existing installation | [Reconnect and activate](../../guides/v0.5.0rc2-linux.20/quickstart.en.md#resume) |
| Saved results | [Find the main table and workbook](../../guides/v0.5.0rc2-linux.20/quickstart.en.md#read-results) · [Check a saved run](../../guides/v0.5.0rc2-linux.20/operating.en.md#history) |
| Resource settings | [Read the measured comparisons](../../guides/v0.5.0rc2-linux.20/operating.en.md#timings) |

[Model card and scope](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.20/docs/MODEL_CARD.en.md) · [Output tables](../../PACKAGE-TABLES.en.md) · [Full CLI reference](../../guides/v0.5.0rc2-linux.20/cli.md#cli-reference) · [Versions and archive](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.md)

[Install into Conda](#conda-install) · [Full-length weighted mode](#weighted) · [Earlier versions and the native launcher](#native-archive) · [Known issues and errata](../../errata/v0.5.0rc2-linux.20.md)

[English GPU quickstart](../../guides/v0.5.0rc2-linux.20/quickstart.en.md) · [中文 GPU 入门教程](../../guides/v0.5.0rc2-linux.20/quickstart.zh-CN.md) · [Download and install](../../guides/v0.5.0rc2-linux.20/install.en.md)

## What is in this version

- Ordinary prediction uses CUDA by default; without a usable GPU it prints a message and exits non-zero, and an explicit `--device cpu` retries on CPU.
- This installer locks the CUDA 12.9 runtime (V100 build). A host without an NVIDIA driver cannot install it and needs a CPU build; `--device cpu` selects CPU computation on a driver-equipped host.
- An optional full-length weighted mode: `incfinder predict --length-mode weighted`. Records of 200–10,000 bp are predicted whole; longer records are split contiguously; records below 200 bp are skipped with a recorded reason.
- Both modes write `sequence_results.csv`. See `details/04_aggregation/` for weighted detail and `incfinder weighted-recompute` for replay.

The last three weighted columns list unselected candidates, fragment support on incomplete records and the reason. Incomplete or skipped records have an `NA` call count. Use `lineage --row` with the original row index and expand fragments in the offline view.

Already installed? [Reconnect and check the current build](../../guides/v0.5.0rc2-linux.20/operating.en.md#switch) · [Read saved runs](../../guides/v0.5.0rc2-linux.20/operating.en.md#history)

<a id="conda-install"></a>

## First installation

In an empty `IncFinder/` follow the [official helper](../../guides/v0.5.0rc2-linux.20/install.en.md#auto) or [manual download](../../guides/v0.5.0rc2-linux.20/install.en.md#manual) instructions for the [release assets](https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.20/SHA256SUMS). The next command is for a verified helper only. Skip it after manual extraction.

`bash` runs the helper and `--output` names a new directory. Skip if already extracted.

<!-- step:conda-download needs:setup expect:signed Conda attachment SHA-256 -->

```bash
bash prepare-release.sh --output release
```

```text
Good "incfinder-release" signature …
Release directory: …/release
```

`setup` installs the verified bundle into a new `env/` using Python 3.12. Append `--py311` for 3.11.

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
bash release/incfinder-0.5.0rc2.post21/tutorial.sh setup
```

```text
Installed 0.5.0rc2.post21 …
Ready: env/  tutorial.sh
```

Continue with [activation, access and model checks](../../guides/v0.5.0rc2-linux.20/quickstart.en.md#setup). The model downloads separately. Return here for `example` to check both official records.

<!-- step:conda-example needs:conda-install expect:2/2 OK -->

```bash
bash tutorial.sh example
```

```text
2/2 OK
output/official/sequence_results.csv
```

In `details/07_provenance/run_summary.json`, `execution_status=PASS` means execution succeeded. Assessing performance requires independent data. See [output fields](../../PACKAGE-TABLES.en.md#outputs).

<a id="weighted"></a>

## Run the full-length weighted mode

In the same terminal, `inputs` copies the bundled example without overwriting existing files.

<!-- step:prepare-input needs:conda-example expect:input digest -->

```bash
bash tutorial.sh inputs
```

```text
inputs/02_lengths.fasta …
```

`predict` reads the `--input` file. `--model` selects the model, `--device` the GPU, `--length-mode weighted` groups by original record and `--output` names a new directory.

<!-- step:weighted-run needs:prepare-input expect:length_mode weighted -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/native
```

```text
IncFinder 0.5.0rc2.post21
Run: …
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: … min … sec
…/output/native/sequence_results.csv
…/output/native/inc_predictions.xlsx
```

`weighted-recompute` reads saved results. `--output` selects a new report directory. See [independent replay](../../guides/v0.5.0rc2-linux.20/practice.en.md).

<!-- step:weighted-recompute needs:weighted-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute output/native \
  --output output/recomputed
```

```text
"status": "PASS"
"mismatches": []
```

Length rules: shorter than 200 bp is skipped with a recorded reason; 200–10,000 bp (inclusive) is predicted whole; longer records are split contiguously from the start. For a tail of 1–199 bp, split the preceding full fragment in half, then append the entire tail to the second half. Earlier fragments keep their coordinates. For example, `10,001 → 5,000 + 5,001`. A tail of exactly 200 bp forms a separate fragment. Exact same-strand, normalized **whole original sequences** are predicted once and backfilled to every record; identical fragments at different coordinates keep their own weights. Any required fragment that cannot be scored makes the original record and its duplicate records `incomplete/NA`; a fragment that is scored but fails the gate is not an unscorable fragment.

## Review saved results

Start with `incfinder results inspect saved`, replacing `saved` with the result directory. Use `results verify` to check the source, `report` to rebuild the original workbook layout and `results recompute` to review saved decisions. Supply a relocated original with `--input-file`. If it is lost, explicitly choose `--restricted` only with complete internal evidence. The receipt reports external provenance as unverified. See the [command reference](../../guides/v0.5.0rc2-linux.20/cli.md).

## For maintainers

Check the [splitting and weighting rules](../../sequence-splitting.md#en) and [output fields](../../PACKAGE-TABLES.en.md#outputs) in the installer or repository. In the matching source checkout, open [`distribution/IncFinder_Test.md`](https://github.com/chrisjack007/IncFinder_showcase/blob/d5c107360cccbd63762f9365491c31995b7ee234/distribution/IncFinder_Test.md#where-to-start) and start with `Where to start` to find the code and Linux tests. Follow [`distribution/RELEASE.md`](https://github.com/chrisjack007/IncFinder_showcase/blob/d5c107360cccbd63762f9365491c31995b7ee234/distribution/RELEASE.md) for release checks.

<a id="native-archive"></a>

## Earlier versions and the native launcher

This release has no native launcher attachment. The last version with a native launcher is [`v0.5.0rc2-linux.4`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4):

- [linux.4 launcher guide](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/docs/guides/v0.5.0rc2-linux.4/README.md)
- [linux.4 release files](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)
- [All versions and archive](https://chrisjack007.github.io/IncFinder_showcase/docs/versions.md)

## Earlier releases

The earlier multi-platform release is [`v0.5.0rc2-dist.1`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1). [Browse installation instructions, signed assets and old documentation by version](https://chrisjack007.github.io/IncFinder_showcase/docs/history/README.md).

- <a id="route-en-linux-launcher"></a>[dist.1 · Linux installation](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--first-install)
- <a id="guide-en-linux-incfinder-on-native-linux-x86-64"></a><a id="guide-en-linux-extended-guide-for-native-linux"></a><a id="guide-en-linux-first-install"></a><a id="guide-en-linux-first-run-with-the-official-launcher"></a><a id="guide-en-linux-1-prepare-your-terminal"></a><a id="guide-en-linux-1-check-the-platform-and-download-location"></a><a id="guide-en-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta-example"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-linux-4-read-the-results-from-this-official-run"></a><a id="guide-en-linux-4-read-the-csv-from-this-run"></a><a id="guide-en-linux-single-file"></a><a id="guide-en-linux-already-installed-analyze-one-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-launcher"></a><a id="guide-en-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-linux-1-download-and-check-the-practice-file"></a><a id="guide-en-linux-6-analyze-the-practice-reads-and-read-the-new-results"></a><a id="guide-en-linux-2-analyze-one-file"></a><a id="guide-en-linux-3-read-the-practice-csv"></a><a id="guide-en-linux-3-open-this-runs-csv-and-workbook"></a><a id="guide-en-linux-4-run-a-file-whose-name-contains-a-space"></a><a id="guide-en-linux-analyze-files-with-the-installed-launcher"></a><a id="guide-en-linux-batch-files"></a><a id="guide-en-linux-optional-analyze-a-directory-of-files"></a><a id="guide-en-linux-1-prepare-two-independent-inputs"></a><a id="guide-en-linux-2-run-each-file-and-keep-its-output-paths"></a><a id="guide-en-linux-settings-and-troubleshooting"></a><a id="guide-en-linux-conda-install"></a><a id="guide-en-linux-install-incfinder-in-your-active-conda-environment"></a><a id="guide-en-linux-1-check-the-active-environment-and-free-space"></a><a id="guide-en-linux-2-download-verify-and-extract-the-signed-patch"></a><a id="guide-en-linux-3-install-into-this-environment-and-call-the-cli"></a><a id="guide-en-linux-4-prepare-models-and-check-dependencies"></a><a id="guide-en-linux-5-analyze-the-official-fasta-from-the-verified-archive"></a><a id="guide-en-linux-6-open-the-official-csv-and-workbook"></a><a id="guide-en-linux-cli-single-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-conda-cli"></a><a id="guide-en-linux-1-check-which-incfinder-will-run"></a><a id="guide-en-linux-2-verify-the-installed-models"></a><a id="guide-en-linux-7-put-the-practice-fastq-in-your-inputs-directory"></a><a id="guide-en-linux-3-choose-the-practice-file-or-your-own-input"></a><a id="guide-en-linux-8-analyze-the-practice-reads"></a><a id="guide-en-linux-4-analyze-the-selected-file"></a><a id="guide-en-linux-9-open-the-practice-csv-and-workbook"></a><a id="guide-en-linux-5-open-this-runs-csv-and-excel-workbook"></a><a id="guide-en-linux-10-use-your-own-filename-including-spaces"></a><a id="guide-en-linux-6-use-a-filename-containing-spaces"></a>[dist.1 · Linux guide](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended)
- <a id="route-en-linux-launcher-daily"></a>[dist.1 · Linux input files](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--single-file)
- <a id="route-en-linux-conda"></a>[dist.1 · Conda installation](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--conda-install)
- <a id="route-en-linux-conda-daily"></a>[dist.1 · Conda CLI input files](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--cli-single-file)
- <a id="route-en-windows"></a><a id="guide-en-windows-first-run-on-native-windows"></a><a id="guide-en-windows-1-check-the-host"></a><a id="guide-en-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-windows-reopen-a-workbook-or-change-settings"></a>[dist.1 · Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#windows)
- <a id="route-en-docker-windows"></a><a id="guide-en-docker-windows-first-run-with-docker-on-a-windows-host"></a><a id="guide-en-docker-windows-1-check-the-host"></a><a id="guide-en-docker-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-windows-reopen-a-workbook-or-change-settings"></a>[dist.1 · Docker on Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#docker-windows)
- <a id="route-en-docker-linux"></a><a id="guide-en-docker-linux-first-run-with-docker-on-a-linux-host"></a><a id="guide-en-docker-linux-1-check-the-host"></a><a id="guide-en-docker-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-linux-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-linux-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-linux-reopen-a-workbook-or-change-settings"></a>[dist.1 · Docker on Linux](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#docker-linux)
- <a id="release-history"></a><a id="rc2-architecture"></a><a id="rc2-workflow"></a><a id="linux"></a><a id="first-install"></a><a id="sample-results"></a><a id="single-file"></a><a id="conda-install"></a><a id="other-platforms"></a><a id="windows"></a><a id="docker"></a><a id="quick-start"></a><a id="first-run"></a><a id="manual-installation-and-use"></a><a id="before-installing"></a><a id="from-download-to-results"></a>[dist.1 · Overview](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#home)
