# Linux installation, input checks and serial batch prediction

Run the portable launcher's preflight before downloading large files. It checks host commands, OpenSSH signature verification, glibc, destination permissions and disk space. Allow 3 GiB for a new runtime, 60 GB for a cold model cache and additional space for outputs. Count both on a shared filesystem. Point `INCFINDER_MODEL_DIR` at an existing verified model directory to reuse it.

```bash
./incfinder-start check
```

Expect `Installation preflight passed.` and continue with the installation steps on the home page. Native release validation covers Ubuntu 22.04.5 LTS, x86-64 CPU and glibc 2.35. Installation checks each model file.

## Conda

Verify the signed checksums and SHA-256 of the Linux Conda asset from this [Release](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.3) using the home-page instructions. Extract it and enter the directory containing `install.sh` and `environments/linux-64.lock`. Activate an existing compatible environment if available. The first command checks the active prefix and dependency versions and previews the offline transaction.

```bash
bash install.sh --check
bash install.sh
command -v incfinder
incfinder version
```

To create a separate compatible environment, choose an unused name and use the lock from the verified archive. Conda needs either access to the listed channels or a complete cache of their packages.

```bash
conda create \
  --name incfinder-linux3 \
  --file environments/linux-64.lock
conda activate incfinder-linux3
bash install.sh --check
bash install.sh
incfinder version
```

Expect `incfinder 0.5.0rc2.post5`. Follow the version guide to prepare models and run the example. [Conda environment creation](https://docs.conda.io/projects/conda/en/stable/commands/create.html) · [Conda installation options](https://docs.conda.io/projects/conda/en/stable/commands/install.html)

## CPU time and memory

On a shared Ubuntu 22.04.5 x86-64 CPU host, we ran each input twice with four encoder threads, RF jobs 1 and batch size 1. Each run started a fresh process with verified models already on disk and their pages resident in the operating system cache. The measurements cover prediction and standard exports.

| Engine | FASTA records | Stage 1 passed | Wall time (s) | Sampled peak process-tree RSS (GB) | Throughput (bp/s) |
|---|---|---:|---|---|---|
| 0.5.0rc2.post5 | 1 × 200 bp | 0/1 | 106.83–109.63 | 3.819–3.824 | 1.82–1.87 |
| 0.5.0rc2.post4 | 1 × 200 bp | 0/1 | 108.84–118.90 | 3.697–3.714 | 1.68–1.84 |
| 0.5.0rc2.post4 | 889 bp and 901 bp | 1/2 | 147.48–149.88 | 45.50–45.75 | 11.94–12.14 |

The short input was the first 200 bp of the first official FASTA record. The two-record input was the complete official FASTA. The sampled peak in the dedicated temporary directory was 67,584 bytes for all six runs. RSS sums processes at approximately 0.4-second intervals, with 1 GB equal to 10⁹ bytes. Shared pages can appear in more than one process. These observations do not establish a minimum RAM requirement or a cold-start time. See the [release notes](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.3) for the additional measurements on the official two-record input.

## Input contract

| Check | Accepted input and validation |
|---|---|
| Format and compression | FASTA and FASTQ accept multiple records in file order. A `.gz` suffix selects gzip decompression. |
| Bases and IDs | Accept uppercase or lowercase A/C/G/T/N. Empty or all-N sequences, other bases and duplicate first header tokens within a file are rejected. Headers may include descriptions. |
| Length | The validated range is 200–10,000 bp. Outside that range, prediction needs explicit research opt-in and records out-of-domain status. |
| FASTQ qualities | Sequence and quality lengths must match. Printable quality characters use ASCII 33–126. Scores do not contribute to predictions. |
| Paths | Quote paths containing spaces in the shell. Each prediction accepts one input file and a new output directory. |

For an input and resource survey, supply a readable model directory and a new output path under a writable parent. Replace the example input with your path. Dry-run does not publish a prediction.

```bash
incfinder predict "my reads.fastq.gz" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/input-check" \
  --allow-encoder-drift \
  --dry-run
```

## Run a list of files

Use [batch_predict.py](batch_predict.py) from this directory with the Python environment that has IncFinder installed. List one input path per line in UTF-8. Blank lines are ignored. Relative paths are resolved against the list's directory. The list contains filenames literally, including spaces.

```bash
printf '%s\n' 'sample A/reads.fasta' 'sample B/reads.fastq.gz' > inputs.txt
python -B batch_predict.py inputs.txt \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$PWD/batch-results" \
  --allow-encoder-drift
```

Each entry runs in order in its own numbered directory. Read `runs.tsv` for the input path and SHA-256, status, exit code, run ID when available, and paths to results and logs. Read `failed.tsv` for failure reasons. Existing batch directories are refused. Repeated input paths are marked failed and skipped. Other entries continue; a batch with any failure exits 1. Submit only the corrected inputs to retry in a new batch directory. Raw predictions use CPU, ct, batch size 1, four threads, one RF worker and the scientific status `RESEARCH_PREVIEW`.
