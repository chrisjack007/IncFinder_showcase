# Running, devices and results

[Install](README.md) · [CLI reference](cli.md) · [Research and reproduction](research.md) · [Versions and archive]({{docs}}/versions.md)

This guide covers an installed `v0.5.0rc2-linux.6` (engine `0.5.0rc2.post7`). Check the entry point first.

<!-- step:operating-install needs:setup expect:engine version -->

```bash
incfinder version
incfinder doctor --model-dir "$INCFINDER_MODEL_DIR"
```

`doctor` reports the model, encoder and dependency state; when models are missing, sign in with an authorized Hugging Face account and download them as prompted.

## Device selection

- CUDA is the default. Without a usable GPU the command exits non-zero instead of silently switching to CPU.
- This installer locks the CUDA 12.9 runtime; a host without an NVIDIA driver cannot install it and needs a CPU build.
- An explicit `--device cpu` reruns the same input on CPU on a driver-equipped host.
- `--batch-size`, `--threads` and `--jobs` control memory and parallelism; on CPU prefer `--batch-size 1`.

## Length routing

| Length (bp) | Length options | Length check |
|---:|---|---|
| 150 | default (10000) | reject |
| 150 | `--allow-out-of-domain` | pass |
| 200 | default (10000) | pass |
| 10000 | default (10000) | pass |
| 100000 | `--allow-out-of-domain` | reject |
| 100000 | `--max-length 100000` | reject |
| 100000 | `--max-length 100000` `--allow-out-of-domain` | pass |

Weighted mode routes by original length: shorter than 200 bp is skipped; 200–10,000 bp is predicted whole; longer records are split contiguously from the start and a tail below 200 bp joins the previous fragment; identical same-strand fragments are predicted once and backfilled to every record. All-N fragments do not score, and a record with no scorable fragment is `incomplete`.

## Weighted run

<!-- step:operating-run needs:operating-install expect:length_mode weighted -->

```bash
run_dir=$(mktemp -d)
incfinder predict reads.fastq \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cuda \
  --allow-encoder-drift
```

Drop `--length-mode weighted` for ordinary mode; its output contract matches earlier versions.

## Outputs

- `inc_results.csv`, `inc_predictions.xlsx`: one row per original record, in input order.
- `sequence_results.csv`: whole-record results in weighted mode (status, calls, 21 support scores, coverage).
- `fragment_scores.tsv`, `aggregation.json`: fragment detail and aggregation lineage.
- `run_summary.json`, `artifact_manifest.json`: run identity, parameters, inputs and artifact digests.
- `probabilities.npz`, `prepared/`: computation intermediates read by recomputation.

## Independent recomputation

<!-- step:operating-recompute needs:operating-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

`status: PASS` with `mismatches: []` means the sealed artifacts reproduce the same aggregation. Changing inputs, fragments or weights fails the check.

## Resources and platform

| Length (bp) | Runs | Wall time (s) | Peak RSS (GB) | Peak TMPDIR (KiB) | bp/s | Stage 2 model pages resident before run (%) |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 3 | 106.83–500.79 | 3.82–3.90 | 72.00–72.00 | 0.40–1.87 | 81.40–100.00 |
| 1000 | 3 | 112.48–114.49 | 3.79–3.95 | 72.00–72.00 | 8.73–8.89 | 100.00–100.00 |
| 5000 | 3 | 113.68–126.17 | 3.64–3.91 | 76.00–76.00 | 39.63–43.98 | 100.00–100.00 |
| 10000 | 3 | 124.55–132.62 | 3.99–4.08 | 80.00–80.00 | 75.40–80.29 | 100.00–100.00 |

| Platform / kernel | Route | Preflight | Installation | Offline suite | Model inference | Evidence |
|---|---|---|---|---|---|---|
| Ubuntu 22.04.5 LTS / native x86_64 glibc 2.35 | native / Conda 3.12 | PASS | PASS | NOT_RUN | PASS | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/audit-v0.5.0rc2-linux3.1) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | native / Conda 3.12 / Conda 3.11 | PASS | PASS | NOT_RUN | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885706359) |
| Ubuntu 22.04 / GitHub-hosted x86_64 glibc 2.35 | engine suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |
| Ubuntu 24.04 / GitHub-hosted x86_64 glibc 2.39 | distribution suite | NOT_RUN | NOT_RUN | PASS | NOT_RUN | [v0.5.0rc2-linux.3](https://github.com/chrisjack007/IncFinder_showcase/actions/runs/46885582670) |

## Failures and recovery

- `SKIPPED_NO_PREDICTABLE_FRAGMENTS`: the input has no predictable 200–10,000 bp fragment; the exit code is 0 and stdout lists each reason.
- No GPU: check `CUDA_VISIBLE_DEVICES`, or use an explicit `--device cpu`.
- Model verification fails: rerun `incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"` and confirm the model directory is complete.
- Interrupted runs: an existing output directory is never overwritten; rerun into a new output directory, or restore from a run record as described in `research.md`.
