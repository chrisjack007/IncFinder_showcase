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

## Positive long-sequence run (V1b PASS)

The second V1 sample is a **complete positive plasmid**, selected before the
`.6` run by a fixed rule: the shortest complete plasmid in the frozen holdout
metadata with `original_length_bp >= 25,000` and at least one non-`No_Inc`
label. It is `CP178569.1` (Klebsiella pneumoniae strain KP09 plasmid
pKP09-5), 29,477 bp, labelled **IncR** by the frozen holdout fragment labels.
The sequence was downloaded from NCBI nuccore accession `CP178569.1` and is
included as `long-positive/CP178569.1.fasta`; the file SHA-256 is
`6f7ac49d1e643c2871253a3285e2b3a812b3db44c9564f24d3013117e9c04a07`.

| Item | Value |
|---|---|
| Run ID | `331ff8cd-fdb3-4144-8ec9-194f42b89d0e` |
| Input | `CP178569.1`, 29,477 bp |
| Independent label | IncR (frozen holdout fragment labels) |
| Fragments | `1–10000`, `10001–20000`, `20001–29477` |
| Weights | `0.33924754893645892`, `0.33924754893645892`, `0.32150490212708216` |
| Fragment Stage 1 | `0.91399997472763062`, `0.98000001907348633`, `0.80800002813339233` |
| Whole-record Stage 1 | `0.90231082554640318` |
| Gate | `1` (passed) |
| Scored length ratio | `1` |
| 21 support scores | all finite |
| Calls | IncR (1 label) |
| Built-in recompute | `PASS`, `mismatches: []` |
| Independent compare | `PASS`, `mismatches: []`, 21/21 rows `match` with `abs_diff = 0` |

This closes the full-length 21-class numeric acceptance for the signed `.6`
package. The earlier synthetic 25,000 bp QC run remains in `long-sequence/` as
branch evidence for the gate-rejection path; it is **not** the acceptance run.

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

Two independent prefixes were created from the signed
`environments/linux-64.lock` with the documented `conda create --prefix ...
--file ...` command: `env-zh` and `env-en`. The signed `.6` package was
installed into each with `bash install.sh` (the standard Conda confirmation was
fed non-interactively); `incfinder version` reports `0.5.0rc2.post7` in both.

The fixed-link GitHub transfer from GX2 stalled on the 314-byte
`SHA256SUMS.sig`; the run therefore used **local signed attachments** for the
five-file download check (`3/3 OK`, signature exit 0). The same five-file set
and the earlier GX2 fixed-link receipt
(`IncFinder_Development_Log/.../固定链接复核.md`) cover the download contract;
the corrected page's download list is also checked statically by
`test_tutorial_flow`.

| Language | Prefix | Official example | Weighted Run | Recompute |
|---|---|---|---|---|
| zh-CN | `env-zh` | `2/2 OK` | `e5bfec1e-9326-41b1-a523-3c9d2cd92d98` | `PASS`, `mismatches: []` |
| en | `env-en` | `2/2 OK` | `cffcf336-21ad-4bf1-896e-57fed85c4794` | `PASS`, `mismatches: []` |

The official-example check is the inline comparison from the corrected page:
it compares the Run's `run_summary.json`, `probabilities.npz` (Stage 2
missing-value mask) and `inc_label_predictions.csv` with the packaged frozen
Linux `ct` arrays. Raw logs, Run IDs, output paths and the copied official and
weighted Runs are in `tutorial-zh/` and `tutorial-en/`.

The empty-directory shell execution was not rerun verbatim from the fixed link
because of the GX2 transfer stall; the prefix creation, installation, example
and weighted commands were executed on the two independent prefixes, and the
download list is covered by the local signed assets, the earlier fixed-link
receipt and the static test. This substitution is recorded rather than claimed
as a fully verbatim fixed-link run.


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
- `SHA256SUMS`: historical signing snapshot; current docs are in `SHA256SUMS.current`.

## How to verify

1. `SHA256SUMS` is the historical signing snapshot. The current `README.md` and
   `README.zh-CN.md` are listed in `SHA256SUMS.current`; verify the current docs
   with that file, and keep `SHA256SUMS` for the original evidence files.
2. Read `long-positive/run/artifact_manifest.sha256` and verify
   `long-positive/run/artifact_manifest.json`; then verify every artifact listed
   in it.
3. Independent materials for the **29,477 bp** acceptance Run:
   - prepared: `long-positive/prepared-independent/{prepare.json,records.tsv,fragments.tsv,fragments.fasta}`;
   - Run: `long-positive/run/{prediction.json,probabilities.npz,features/features.json,artifact_manifest.json,artifact_manifest.sha256}`;
   - fragment input digest: `prepare.json` and `long-positive/run/aggregation.json.fragment_run.input_sha256`;
   - matrix seal: the `probabilities.npz` entry in `artifact_manifest.json`;
   - ordered row identity: `features/features.json.records`.
4. Map `predicted=1` fragments to the probability rows; use the original
   length **29,477** as denominator: `weight_i = fragment_length / 29477`,
   `P = Σ weight_i * stage1_i`, `R = Σ_{stage1_i >= 0.5} weight_i`.
   Confirm `P = 0.90231082554640318`, `R = 1`, and all 21 support scores finite.
   `long-positive/independent/verification.tsv` has 21 rows and all displayed
   `abs_diff` values are `0`; a separate independent recomputation had a maximum
   absolute difference of `2.78e-17`. Calls and order match.
5. The synthetic **25,000 bp** branch uses denominator `25000`:
   `P = 0.41160000562667848`, `R = 0`, `gate_pass = 0`, 21 `NA`. It is branch
   evidence, not the acceptance Run.
6. Reproduce the 29,477 bp result with the fixed independent tool. Run this from
   the `v0.5.0rc2-linux.6` receipt directory. `BUNDLE_ROOT` is the extracted
   installer tarball directory (not `$CONDA_PREFIX`):
```bash
# 1) In the extracted post14 installer directory:
export BUNDLE_ROOT="$PWD"
# 2) In the IncFinder_showcase checkout root:
cd "$(git rev-parse --show-toplevel)"
ROOT="$PWD/docs/acceptance/v0.5.0rc2-linux.6"
OUT_ROOT="$(mktemp -d /tmp/incfinder-rehearsal.XXXXXX)"
OUT="$OUT_ROOT/result"
python3 "$BUNDLE_ROOT/share/incfinder-launcher/tools/aggregate_inc_scores.py" \
  --prepared "$ROOT/long-positive/prepared-independent" \
  --fragment-run "$ROOT/long-positive/run" \
  --output "$OUT" \
  --compare "$ROOT/long-positive/run" \
  --contract "$BUNDLE_ROOT/config"
python3 -c 'import csv,sys; rows=list(csv.DictReader(open(sys.argv[1],encoding="utf-8-sig"),delimiter="\t")); vals=[float(r["abs_diff"]) for r in rows if r["abs_diff"] not in ("NA","")]; print("no finite support scores" if not vals else max(vals))' "$OUT/verification.tsv"
```
   The tool verifies the manifest seal, all declared input digests, the feature
   row order and the frozen 21-label/threshold contract before writing output.
**Short 889/901 bp rehearsal.** From the same checkout:
```bash
SHORT="$ROOT/../v0.5.0rc2-linux.13/short-889-901"
SHORT_OUT="$(mktemp -d /tmp/incfinder-short.XXXXXX)/result"
python3 "$BUNDLE_ROOT/share/incfinder-launcher/tools/aggregate_inc_scores.py" \
  --prepared "$SHORT/run/prepared" \
  --fragment-run "$SHORT/run" \
  --output "$SHORT_OUT" \
  --compare "$SHORT/run" \
  --contract "$BUNDLE_ROOT/config"
```
It exits 0, keeps 2 rows (889 and 901 bp) and produces 42/42 class rows.

7. Compare `"$OUT/aggregation.json"` with
   `long-positive/independent/aggregation.json` for the numerical fields. The `.6`
   package's `rules.stage2` text is the known stale text; the independent tool
   writes the corrected text. Numbers and calls are unchanged.


The long-sequence biological accuracy still requires independent labelled data;
this receipt covers computation, segmentation, sealing and reproducibility only.
See the [linux.6 errata](../../errata/v0.5.0rc2-linux.6.md) for the package-level
known issues and the next-candidate fixes.

**A2 status (review 4):** the `.6/post7` tutorial was not re-run continuously in
this round. The `.6` page remains historical: “`.6` 未连续复验，`.8` 已通过”.
The accepted A2 evidence is the Chinese/English `.8/post9` receipt at
`docs/acceptance/v0.5.0rc2-linux.8/a2-zh` and `a2-en`; no `.6` A2 receipt is
claimed.

