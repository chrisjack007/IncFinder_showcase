# v0.5.0rc2-linux.6 acceptance receipt

This receipt binds the GX2-117 run to the signed `.6` Conda package. All files
under this directory are copied from the GX2 run; the sealed `run/` directory is
the computational original. The QC input is a software quality-control record,
not a biological accuracy benchmark.

## Package and model identity

| Item | Value |
|---|---|
| Release tag | `v0.5.0rc2-linux.6` |
| Conda attachment | `incfinder-0.5.0rc2.post7-conda-linux-64.tar.gz` |
| Conda SHA-256 | `cf0df9d24eeadfb93ee6182697a3026f1e22411b368356640bee27624f230b14` |
| Engine | `0.5.0rc2.post7` |
| Frozen models | `0.5.0rc2` |
| Model manifest SHA-256 | `e45f15f534f6a16c0dca9f2197b174e0eb872ff5026c3d6e043ba066a79e75aa` |
| Installed engine package | `incfinder-0.5.0rc2.post7-py_0.conda`, SHA-256 `4b1b7840df0c3ad6cfc7b43cbf3a6522d93780fbee4d79bb019156dbfad14858` |

The run used the installed `0.5.0rc2.post7` engine from
`/data/s001/build/lw-prefix` and the read-only model cache
`/data/s001/transfer_packages/IncFinder_public_0.5.0rc2_261123/models`.

## Long-sequence run

| Item | Value |
|---|---|
| Input | `qc_long_25000.fasta`, 25,000 bp |
| Input SHA-256 | `f436f388130739b92dade565641f582bedf114b10b253bfd668ff009f7d0f1cc` |
| Run ID | `abce2037-5c9b-40ca-aa02-17f38c482ed7` |
| Started / completed (UTC) | `2026-12-06T17:36:41Z` / `2026-12-06T17:38:52Z` |
| GPU | Tesla V100-SXM2-16GB |
| Encoder devices | `model_device`, `input_device`, `output_device` all `cuda:0` |
| Peak allocated bytes | `3163099136` |
| Fragments | `1–10000`, `10001–20000`, `20001–25000`; weights `0.4`, `0.4`, `0.2` |
| Whole-record Stage 1 | `0.41160000562667848` |
| Gate | `0` (rejected) |
| Scored length ratio | `0` |
| 21 support scores | all `NA` |

**Status: gate rejected; the 21-class finite-score acceptance remains PENDING.**
The record is `predicted` at the plan level but the weighted Stage 1 is below
`0.5`, so no Stage 2 support scores exist. Per the pre-registered rule, the input
is not replaced to obtain a pass. This run is preserved as branch evidence.

## Reproducibility checks

- Built-in `incfinder weighted-recompute`: `status: PASS`, `mismatches: []`.
- Independent `prepare_inc_fragments.py`: produced the same four prepared files
  and input SHA-256.
- Independent `aggregate_inc_scores.py --compare run`: `status: PASS`,
  `mismatches: []`. Its `verification.tsv` has 21 rows; because the gate is
  rejected, both support columns are `NA` and the calls are `NA`.
- The independent tool recomputes weights from coordinates and does not call the
  package aggregation function.

## Mismatch matrix

The `.6` package was run with `recompute(verify=False)` on tampered copies; the
independent tool was run on the same copies. `mismatch/mismatch.log` is the raw
record.

| Case | `.6` package | Independent tool |
|---|---|---|
| Baseline | PASS | PASS (exit 0) |
| Input SHA-256 mismatch | REJECT (`Prepared fragments FASTA differs...`) | REJECT (exit 2) |
| Label order mismatch | REJECT (`Fragment Run label order differs...`) | REJECT (exit 2) |
| Missing `probabilities.npz` | REJECT (FileNotFoundError) | REJECT (exit 2) |
| Fragment row order swapped | **PASS (reproduced defect)** | REJECT (exit 2, FASTA/table order) |
| Cross-paired prepared/Run | REJECT (`Prepared fragments FASTA differs...`) | REJECT (exit 2) |

The `.6` package accepts a swapped `prepared/fragments.tsv` when the prepared
digest is updated because it never compares the FASTA header order with the
predicted table order. `main` adds that check to `weighted_aggregate.validate`
and the independent tool; the `.6` package remains affected until the next
candidate. This is recorded as a reproduced code defect, not a pass.

## Tutorial status

The corrected static tutorial tests pass locally (`test_tutorial_flow`,
`test_workflow_guides`): the download set is five files, the weighted input is
`examples/sample.fasta`, and the install step creates and activates one new
prefix. The GX2 fixed-link download was already verified in
`IncFinder_Development_Log/.../固定链接复核.md` (five files, 3/3 digests,
signature 0).

A fresh GX2 empty-directory rerun on 2026-12-07 was attempted twice. The GitHub
fixed-link transfer stalled on a 314-byte signature file; a local signed-asset
fallback reached the install step but hit a Conda lock conflict left by the
earlier attempt, so `incfinder` was not installed and the example step failed
with `command not found`. This is an **environmental/network block**, not a
tutorial command failure; the empty-directory GX2 tutorial receipt is therefore
**PENDING**. The corrected tutorial must be rerun from a clean host with no
concurrent Conda transaction before D1/D2 are claimed as passed.


## Directory map

- `run/`: the complete sealed Run (`run_summary.json`, `artifact_manifest.json`,
  `artifact_manifest.sha256`, `prediction.json`, `probabilities.npz`,
  `prepared/`, `features/`, `sequence_results.csv`, `fragment_scores.tsv`,
  `aggregation.json`, logs, workbook and sidecars).
- `prepared-independent/`: independent front-end output.
- `independent/`: independent back-end output and 21-row `verification.tsv`.
- `recompute/`: built-in recompute output.
- `prepare-independent.json`, `recompute.json`, `independent.json`, `gpu.txt`,
  `input.sha256`, `version.txt`, `predict.log`: command receipts.
- `SHA256SUMS`: digests of this receipt's files.

## How to verify

1. Check `SHA256SUMS` against the files in this directory.
2. Read `run/artifact_manifest.sha256` and verify `run/artifact_manifest.json`;
   then verify every artifact listed in `run/artifact_manifest.json`.
3. Map the `predicted=1` rows of `run/prepared/fragments.tsv` to the rows of
   `run/probabilities.npz`; recompute `weight_i = fragment_length / 25000`,
   `P = Σ weight_i * stage1_i`, and `R = Σ_{stage1_i >= 0.5} weight_i`.
4. Confirm `P = 0.41160000562667848`, `R = 0`, `gate_pass = 0`, and all 21
   support scores are `NA`.
5. Compare `run/aggregation.json` with `independent/aggregation.json` for the
   numerical fields. The `.6` package's `rules.stage2` text is the known stale
   text; the independent tool writes the corrected text. Numbers and calls are
   unchanged.

The long-sequence biological accuracy still requires independent labelled data;
this receipt covers computation, segmentation, sealing and reproducibility only.
See the [linux.6 errata](../../errata/v0.5.0rc2-linux.6.md) for the package-level
known issues and the next-candidate fixes.
