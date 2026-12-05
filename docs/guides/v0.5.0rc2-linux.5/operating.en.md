# Linux installation, input checks and serial batch prediction

Run the portable launcher's preflight before downloading large files. It checks host commands, OpenSSH signature verification, glibc, destination permissions and disk space. Allow 3 GiB for a new runtime, 60 GB for a cold model cache and additional space for outputs. Count both on a shared filesystem. Point `INCFINDER_MODEL_DIR` at an existing verified model directory to reuse it.

<!-- step:preflight needs:setup expect:Installation preflight passed. -->

```bash
./incfinder-start check
```

Expect `Installation preflight passed.` and continue with the installation steps on the home page. Native release validation covers Ubuntu 22.04.5 LTS, x86-64 CPU and glibc 2.35. Installation checks each model file.

## Conda

Verify the signed checksums and SHA-256 of the Linux Conda asset from this [Release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.5) using the home-page instructions. Extract it and enter the directory containing `install.sh` and `environments/linux-64.lock`. Activate an existing compatible environment if available. The first command checks the active prefix and dependency versions and previews the offline transaction.

<!-- step:install-existing needs:preflight expect:incfinder 0.5.0rc2.post7 -->

```bash
bash install.sh --check
bash install.sh
command -v incfinder
incfinder version
```

To create a separate compatible environment, choose an unused name and use the lock from the verified archive. Conda needs either access to the listed channels or a complete cache of their packages.

<!-- step:install-locked needs:preflight expect:incfinder 0.5.0rc2.post7 -->

```bash
conda create \
  --name incfinder-linux4 \
  --file environments/linux-64.lock
conda activate incfinder-linux4
bash install.sh --check
bash install.sh
incfinder version
```

Expect `incfinder 0.5.0rc2.post7`. Follow the version guide to prepare models and run the example. [Conda environment creation](https://docs.conda.io/projects/conda/en/stable/commands/create.html) · [Conda installation options](https://docs.conda.io/projects/conda/en/stable/commands/install.html)

## CPU time and memory

On a shared Ubuntu 22.04.5 x86-64 host (Xeon Platinum 8173M), each length had one fixed record and three independent processes. All used the frozen model, four CPU threads, one RF job, batch size 1 and ct thresholds. Each run had its own results, journal and temporary directory. Wall time includes inference and requested exports.

| Length (bp) | Runs | Wall time (s) | Peak RSS (GB) | Peak TMPDIR (KiB) | bp/s | Stage 2 model pages resident before run (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 3 | 106.83–500.79 | 3.82–3.90 | 72.00–72.00 | 0.40–1.87 | 81.40–100.00 |
| 1000 | 3 | 112.48–114.49 | 3.79–3.95 | 72.00–72.00 | 8.73–8.89 | 100.00–100.00 |
| 5000 | 3 | 113.68–126.17 | 3.64–3.91 | 76.00–76.00 | 39.63–43.98 | 100.00–100.00 |
| 10000 | 3 | 124.55–132.62 | 3.99–4.08 | 80.00–80.00 | 75.40–80.29 | 100.00–100.00 |

The 200 bp input is the previously measured prefix of the official FASTA. Its first two runs used a candidate whose installed runtime, entry point and 95 locked dependencies matched the signed build. The inner Conda package differed in its RECORD inventory. The other ten runs used the signed linux.3 package. The longer inputs are deterministic length controls. The raw evidence binds the inputs, model, settings, per-run cache observations and exported files. [Measurements and original receipts](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1)

RSS sums the process tree at approximately 0.4 s intervals. Shared pages may be counted more than once. TMPDIR reports sampled allocated bytes converted to KiB. Model files were present before all runs and cache occupancy was observed without eviction. Cold-start cost, minimum physical memory and multi-record scaling remain unmeasured.

## Input contract

| Check | Accepted input and validation |
|---|---|
| Format and compression | FASTA and FASTQ accept multiple records in file order. A `.gz` suffix selects gzip decompression. |
| Bases and IDs | Accept uppercase or lowercase A/C/G/T/N. Empty or all-N sequences, other bases and duplicate first header tokens within a file are rejected. Headers may include descriptions. |
| Length | The validated range is 200–10,000 bp. Outside that range, prediction needs explicit research opt-in and records out-of-domain status. |
| FASTQ qualities | Sequence and quality lengths must match. Printable quality characters use ASCII 33–126. Scores do not contribute to predictions. |
| Paths | Quote paths containing spaces in the shell. Each prediction accepts one input file and a new output directory. |

Both `--allow-out-of-domain` and a sufficiently large `--max-length` are required beyond 10,000 bp. IncFinder examines the whole record. Passing the length check does not establish accuracy outside the validated range.

| Length (bp) | Length options | Length check |
|---:|---|---|
| 150 | default (10000) | reject |
| 150 | `--allow-out-of-domain` | pass |
| 200 | default (10000) | pass |
| 10000 | default (10000) | pass |
| 100000 | `--allow-out-of-domain` | reject |
| 100000 | `--max-length 100000` | reject |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | pass |

For a raw-sequence dry run, supply the complete verified model directory (encoder, both RF stages and their manifest), the explicit preview opt-in, and a new output path under a writable parent. An existing output path, including an empty directory, is rejected. The command below checks the inputs without publishing predictions.

<!-- step:input-check needs:install-existing/install-locked expect:preflight only -->

```bash
incfinder predict "my reads.fastq.gz" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/input-check" \
  --allow-encoder-drift \
  --dry-run
```

## Run a list of files

Use [batch_predict.py](batch_predict.py) from this directory with the Python environment that has IncFinder installed. List one input path per line in UTF-8. Blank lines are ignored. Relative paths are resolved against the list's directory. The list contains filenames literally, including spaces.

<!-- step:file-list needs:input-check expect:runs.tsv -->

```bash
printf '%s\n' 'sample A/reads.fasta' 'sample B/reads.fastq.gz' > inputs.txt
python -B batch_predict.py inputs.txt \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/batch-results" \
  --allow-encoder-drift
```

Each entry runs in order in its own numbered directory. Read `runs.tsv` for the input path and SHA-256, status, exit code, run ID when available, and paths to results and logs. Read `failed.tsv` for failure reasons. Existing batch directories are refused. Repeated input paths are marked failed and skipped. Other entries continue; a batch with any failure exits 1. Submit only the corrected inputs to retry in a new batch directory. Raw predictions use CPU, ct, batch size 1, four threads, one RF worker and the scientific status `RESEARCH_PREVIEW`.

## Input QC and fixed examples

`incfinder input-qc FILE --details` records original IDs, length, same-strand duplicates and
ordered reconstruction checks. It reads FASTA or FASTQ, including gzip, without loading a model.
`incfinder example` runs the two bundled reference records and defaults to CUDA. It accepts
`--format fasta` or `--format fastq` and requires a new `--output` directory. With a separate
CUDA environment, `--encoder-python` selects its interpreter with this same engine installed.
Select `--device cpu` explicitly for CPU. The portable and Conda base runtimes use the CPU lock.

## Linux verification by platform

Each row names its release, platform and entry point. PASS records a completed check. NOT_RUN identifies a phase outside that receipt. The launcher reports its own preflight and labels unmatched platforms unverified.

| Platform / kernel | Route | Preflight | Installation | Offline suite | Model inference | Evidence |
|---|---|---|---|---|---|---|
| Ubuntu 22.04.5 LTS / native x86_64 glibc 2.35 | native / Conda 3.12 | PASS | PASS | NOT_RUN | PASS | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | native / Conda 3.12 / Conda 3.11 | PASS | PASS | NOT_RUN | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885706359) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | engine suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
| Ubuntu 24.04 / GitHub-hosted x86_64 glibc 2.39 | distribution suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
