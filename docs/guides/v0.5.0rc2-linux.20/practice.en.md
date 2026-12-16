# IncFinder extended exercises and independent replay

Start with the [short tutorial](quickstart.en.md). Use a separate empty directory for the exercises below. Keep the parameters and outputs for review.

Use this page for independent replays. For daily work, finish at [the main table and workbook](quickstart.en.md#read-results). Follow the separate handoff for unsigned candidates and skip the public download, signature and channel steps here. [Check the origin](operating.en.md#history) before using saved results.

[简体中文](practice.zh-CN.md) · `v0.5.0rc2-linux.20` · `0.5.0rc2.post21 / py_0`

Open a Conda-initialized Bash on Linux x86-64 with an NVIDIA driver compatible with CUDA 12.9. You need `curl`, `ssh-keygen`, `sha256sum` and `tar`; the historical check also uses Git. Stay in this shell. Paths beginning with `./inputs` or `./output` are relative to your work directory.

## 1. Install the dedicated Conda environment

The downloads, signature checks and public channel in this step require a published release. For an unsigned candidate follow the separate handoff.

Start in Conda base and choose an empty work directory outside any source checkout. The default is `~/IncFinder`. If it is in use, set `export INCFINDER_WORK_DIR="$HOME/IncFinder-linux20"` to an unused directory. To install the program alone, see the [one-command Conda install](install.en.md).

The full exercise uses the official examples and tools. The commands below fetch and check the versioned helper. Running `bash prepare-release.sh --output ./release` saves the five assets in `release/`, verifies the ED25519 signature and three SHA-256 checksums, and unpacks the archive.

<!-- run:prepare -->

```bash
set -eo pipefail
work="${INCFINDER_WORK_DIR:-$HOME/IncFinder}"
mkdir -p "$work"
cd "$work"
test -z "$(ls -A)"
export INCFINDER_HOME="$PWD" INCFINDER_RUN_DIR="$PWD/run-records"
tag=v0.5.0rc2-linux.20
engine=0.5.0rc2.post21
curl -fsSLo prepare-release.sh \
  "https://chrisjack007.github.io/IncFinder_showcase/docs/guides/$tag/prepare-release.sh"
printf '%s  %s\n' 753c0d6631489964fdd75e95da3a22d7806d63ff43b4dad65e14593268771c81 prepare-release.sh | sha256sum --check -
bash prepare-release.sh --output ./release
export BUNDLE_ROOT="$PWD/release/incfinder-$engine"
guide="$BUNDLE_ROOT/docs/guides/$tag"
mkdir inputs
cp "$BUNDLE_ROOT/examples/sample.fasta" "$BUNDLE_ROOT/examples/sample.fastq" ./inputs/
cp -R "$guide/examples/tutorial/." ./inputs/
```

After the signature passes and all three checksums report `OK`, create a dedicated Python 3.12 environment. The fixed HTTPS lock covers the dependencies and released Conda engine. The default environment name is `IncFinder`. If it is taken, first set `export INCFINDER_ENV_NAME=IncFinder20` to an unused name.

<!-- run:environment -->

```bash
env_name="${INCFINDER_ENV_NAME:-IncFinder}"
lock_url="https://chrisjack007.github.io/IncFinder_showcase/channels/$tag/linux-64.lock"
conda create \
  --name "$env_name" \
  --file "$lock_url" \
  --yes
conda activate "$env_name"
incfinder version
command -v python incfinder
bash prepare-release.sh --output ./release --verify-env "$CONDA_PREFIX"
```

If you also have user-installed Python packages, run `export PYTHONNOUSERSITE=1` and `unset PYTHONPATH` in this shell after activation. Keep these settings for prediction and replay so that a user copy of NumPy cannot shadow the locked version.

Expect `incfinder 0.5.0rc2.post21`. Both printed executable paths should belong to your new prefix. The final line reports the installed engine version and SHA-256 checked against the signed release. To resume in a new Bash, activate the same named environment and return to the same work directory.

## 2. Prepare the models and check the GPU

The CLI name `NT_V3` selects the NTv3 encoder and the paired two-stage random forest. The encoder generates features. The forest uses them to compute Stage 1 scores and class support. The model root contains both `ntv3/` and `rf/`. The following command uses your existing setting or defaults to `models` in the workspace.

<!-- run:model-root -->

```bash
export INCFINDER_MODEL_DIR="${INCFINDER_MODEL_DIR:-$PWD/models}"
```

For a first download of the gated model, confirm that your Hugging Face account has access and sign in privately in your terminal. Skip this sign-in block when using a verified cache.

<!-- run:account -->

```bash
hf auth login
hf auth whoami
```

<!-- run:model-install -->

```bash
incfinder models install \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --download-rf \
  --download-ntv3
```

The progress display shows the task list, file, bytes transferred, total bytes and resume offset. After an interruption, keep the same directory and cache, then run the same install command again. Check the new offset and the final digest. A complete cached model can report zero bytes transferred.

<!-- run:device -->

```bash
incfinder models verify --model-dir "$INCFINDER_MODEL_DIR"
python -c 'import torch; print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CUDA unavailable")'
```

The device check prints the GPU assigned to your process. The reference device on GX2-117 is a Tesla V100-SXM2-16GB. If the command prints `CUDA unavailable`, check the active environment and allocation before proceeding.

## 3. Run the official FASTA through predict

Section 1 copied `./inputs/sample.fasta` from the signed release. A FASTA record begins with a header line starting with `>` followed by its sequence. Give each record an identifiable first field. A FASTQ record has an `@` header, the sequence, a `+` line and a quality string of matching length. One file can contain multiple records. Inspect the sample.

<!-- run:input-qc -->

```bash
incfinder input-qc ./inputs/sample.fasta
```

The example contains two records, 889 and 901 bp. Both fit direct mode. Raw sequences are encoded directly. The release report records independent double-run checks separately from accuracy and historical equivalence. Frozen precomputed features have a separate identity check.

<!-- run:official-direct -->

```bash
incfinder predict \
  --input ./inputs/sample.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode direct
```

Omitting `--output` creates a new directory. Paste the directory containing this run's `sequence_results.csv` when prompted below. Keep it for section 6.

<!-- run:open-direct -->

```bash
read -r -p 'Paste the directory containing the main table and press Enter ' direct_run
ls "$direct_run/sequence_results.csv"
head -n 3 "$direct_run/sequence_results.csv"
```

## 4. Compare direct and weighted on the same input

Weighted mode plans fragments by length and produces a whole-record table. The following command names a new output directory. On another run choose a new name or omit the output argument.

<!-- run:official-weighted -->

```bash
incfinder predict \
  --input ./inputs/sample.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/official-weighted
```

| Input and mode | Unit of one row | How to read this example |
|---|---|---|
| Official FASTA, direct | One original record per row in `sequence_results.csv` | `length_mode` is `direct`. |
| The same FASTA, weighted | One original record in `sequence_results.csv` | Each record has one fragment of weight 1 |
| `02_lengths.fasta`, direct | An out-of-range record raises a length error | The command reports exit code 2 |
| The same length fixture, weighted | One row per original record plus a separate fragment table | `demo_10001` has one whole-record row and two fragment rows |

Inspect the direct-mode length check first.

<!-- run:lengths-direct -->

```bash
if incfinder predict \
  --input ./inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode direct \
  --output ./output/lengths-direct; then
  echo 'Expected a direct-mode length error' >&2
  exit 1
else
  code=$?
  printf 'direct exit=%s\n' "$code"
  test "$code" -eq 2 && test ! -e ./output/lengths-direct
fi
```

Run the same file in weighted mode.

<!-- run:lengths-weighted -->

```bash
export INCFINDER_RUN_DIR="$PWD/run-records"
incfinder predict \
  --input ./inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/lengths-weighted
```

The default valid fragment lengths are 200–10,000 bp. With `full_length_weighted_v2`, a tail of 1–199 bp is appended to the second half of the preceding full fragment after that fragment has been split in half. All earlier full fragments retain their coordinates. A tail of exactly 200 bp is retained as a separate fragment. [Splitting specification and boundary examples](../../sequence-splitting.md)

The sealed teaching fixture gives reference values for `demo_10001`. Expect intervals 1–5000 and 5001–10001. Whole-record Stage 1 in the reference was `0.50699889939399423`. Only the first fragment passed its gate, so coverage was `0.49995000499950004`. All 21 support scores were finite, with a whole-record call of `Inc_no_call`. Read your own results for the current values. The fixture also includes a skipped short record, an incomplete record and a duplicate.

<details>
<summary>Independent check of the two fragments</summary>

| Inclusive interval | Length (bp) | Weight | Stage 1 |
|---|---:|---:|---:|
| 1–5000 | 5,000 | 5,000 / 10,001 | 0.51800000667572021 |
| 5001–10001 | 5,001 | 5,001 / 10,001 | 0.49599999189376831 |

Stage 1 uses every fragment. Each class support score sums the contributions of fragments that passed their gates. The denominator for every weight is the original length of 10,001. Use the following steps to recalculate from your sealed matrix. All 21 finite class scores should match within an absolute difference of `1e-7`.

`incfinder weighted-recompute` is the built-in replay. The separately implemented arithmetic is available in `share/incfinder-launcher/tools/aggregate_inc_scores.py`. It checks the Run UUID and externally retained manifest digest. The preceding command set `INCFINDER_RUN_DIR` before prediction. The production journal is therefore outside the result directory. Paste the UUID from the length exercise when prompted.

<!-- run:verify-lengths -->

```bash
read -r -p 'Paste the Run UUID of the length exercise and press Enter: ' RUN_ID
journal="$INCFINDER_RUN_DIR/$RUN_ID/run.json"
MANIFEST_SHA256=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["publication"]["artifact_manifest_sha256"])' "$journal")
run=./output/lengths-weighted
tools_root="$CONDA_PREFIX/share/incfinder-launcher"
python "$tools_root/tools/aggregate_inc_scores.py" \
  --prepared "$run/details/01_input/prepared" \
  --fragment-run "$run" \
  --source-input ./inputs/02_lengths.fasta \
  --run-id "$RUN_ID" \
  --manifest-sha256 "$MANIFEST_SHA256" \
  --contract "$tools_root/config" \
  --compare "$run" \
  --output ./output/lengths-verified
```

Check `verification.json` from your run for `status=PASS` and `mismatches=[]`. Each row of `verification.tsv` records the program score, independent score, difference and threshold call. A new run has its own UUID and external manifest digest.

</details>

## 5. Read a FASTA file, FASTQ file or folder

[File and directory defaults, outputs and exit codes](operating.en.md#input-modes) · [Legacy manifest script](operating.en.md#legacy-manifest)

Return to the working directory. `./inputs/sample_A.fastq` is a relative input path. An absolute path such as `/data/project/inputs/sample_A.fastq` can point to a different drive. Use the installed practice file for this walkthrough.

<!-- run:practice-fastq -->

```bash
incfinder input-qc ./inputs/sample.fastq
incfinder predict \
  --input ./inputs/sample.fastq \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted
```

The FASTQ command above omits the output argument and reports a second fresh output directory. Use the same command for a directory. The next two commands exercise the supplied FASTA and FASTQ folders.

<!-- run:folder-fasta -->

```bash
incfinder predict \
  --input ./inputs/batch-demo/fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/batch-fasta
```

<!-- run:folder-fastq -->

```bash
incfinder predict \
  --input ./inputs/batch-demo/fastq \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/batch-fastq
```

Supported filename endings are `.fa`, `.fasta`, `.fna`, `.fq`, `.fastq` and the corresponding `.gz` forms. The command visits supported files directly in the directory in filename byte order and creates numbered output folders. Open `runs.tsv` to find the output for each file. The batch totals are in `batch_summary.json`.

The supplied three-record fixture places a 120 bp record before the two official records. The commands check the current output order, the 21 missing values for the short row and the support scores of the two scored rows.

<!-- run:mixed-three -->

```bash
incfinder predict \
  --input ./inputs/01_mixed.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/mixed-three
python - <<'PY'
import csv
from pathlib import Path
with Path("output/mixed-three/sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream))
if [r["record_id"] for r in rows] != ["short_120","test_frag_000000001","test_frag_000000002"]:
    raise SystemExit("mixed input order differs")
with Path("output/official-weighted/sequence_results.csv").open(encoding="utf-8-sig", newline="") as stream:
    official = list(csv.DictReader(stream))
classes = list(rows[0])[list(rows[0]).index("predicted_labels")+1:list(rows[0]).index("unscoreable_reason")]
if len(classes) != 21 or rows[0]["status"] != "skipped_below_minimum" or any(rows[0][c] != "NA" for c in classes):
    raise SystemExit("short record differs")
if any([r[c] for c in classes] != [ref[c] for c in classes] or r["result"] != ref["result"] for r,ref in zip(rows[1:],official)):
    raise SystemExit("scored records differ from the current official table")
print("3/3 records retained; short record 21/21 NA")
PY
```

<!-- run:batch-tables -->

```bash
cat ./output/batch-fasta/runs.tsv ./output/batch-fastq/runs.tsv
cat ./output/batch-fasta/batch_summary.json ./output/batch-fastq/batch_summary.json
incfinder predict \
  --input ./inputs/batch-demo/fasta/02_all_short.fa \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output ./output/all-short
test ! -e ./output/all-short
```

Each practice directory contains one scorable file and one all-short file. Each reports one pass, one skip and zero failures. Passing the all-short file on its own reports a skip, exits zero and leaves the requested result directory absent.

## 6. Open the current CSV and interpret the two records

<!-- run:open-whole -->

```bash
ls -1 ./output/official-weighted
head -n 3 ./output/official-weighted/sequence_results.csv
```

| File or directory | Contents |
|---|---|
| `sequence_results.csv` | Original-record length, Stage 1 score, coverage, 21 class scores and the final call |
| `details/04_aggregation/fragment_scores.tsv`, `details/01_input/prepared/` | Fragment coordinates and original records |
| `scoring/inc_results.csv`, `inc_predictions.xlsx` | Weighted detail counts fragments. `Sequence_results` counts originals. |
| `details/02_features/`, `details/03_prediction/probabilities.npz` | Ordered features and raw arrays |
| `details/04_aggregation/aggregation.json`, `details/07_provenance/run_summary.json` | Method, counts, run ID and device |
| `details/06_logs/`, `details/07_provenance/artifact_manifest.json` | Logs and artifact inventory |

For both modes read the `sequence_results.csv` printed by this invocation, then check `length_mode`. In a directory batch follow the successful rows in `runs.tsv`.

In weighted mode, `weighted.counts` in `details/07_provenance/run_summary.json` splits originals into completed (`predicted_records`), incomplete (`incomplete`) and skipped (`skipped_below_minimum`) records. Their sum equals `record_count`. It already includes `duplicates`. For the fraction of completed records with calls, use all completed records as the denominator, including zero-call records. Report `NA` for a zero denominator. The top-level `fragment_count` in the summary counts processed fragments. Unknown reference labels cannot count as negatives in an independent evaluation.

The table below gives reference values for the sealed teaching input. Open the newly generated `sequence_results.csv` for the values from your run. Direct and weighted predictions each have their own UUID in their current `run_summary.json`.

| Original record | Length (bp) | Whole Stage 1 | Coverage | Whole gate | Reported call |
|---|---:|---:|---:|---:|---|
| `test_frag_000000001` | 889 | 0.51599997282028198 | 1 | 1 | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 | 0.34599998593330383 | 0 | 0 | `Inc Unclassified` |

Each original record has one fragment. The first has 21 finite support values and three calls. The second received a Stage 1 score below the gate, giving 21 missing Stage 2 values. A numeric zero is a calculated value. `NA` marks an unavailable score. For an `incomplete` row, read `unscoreable_reason` and locate the matching record in `fragment_scores.tsv`. `NOT_ESTABLISHED` means equivalence to the historical reference is unconfirmed. Execution success does not establish accuracy on a new labelled cohort.

<details>
<summary>Definitions of the 42 sequence_results.csv columns</summary>

| Field | Meaning |
|---|---|
| `row_index` | Zero-based position in the original input. |
| `record_id` | Record identifier derived from the first whitespace-delimited field of the header. |
| `length_mode` | `direct` or `weighted` on every row. |
| `header` | Full original header. |
| `length_bp` | Length of the original record in base pairs. |
| `status` | Processing state. Possible values include `predicted`, `skipped_below_minimum` and `incomplete`. |
| `representative_id` | Record used for computation. An identical same-strand record can point to the first occurrence. |
| `fragment_count` | Number of planned fragments of this record. |
| `scored_length_ratio` | Fraction of the original length covered by fragments that passed the fragment gate. |
| `stage1_weighted` | Sum of Stage 1 scores of all required fragments, weighted by their fraction of the original length. |
| `gate_pass` | Whole-record Stage 1 gate. `1` means pass, `0` means below threshold and `NA` means unavailable. |
| `result` | Reported whole-record call. Multiple labels are separated by semicolons. |
| `final_status` | Final classification state, such as `Inc_classified` or `Inc_unclassified`. |
| `internal_status` | Internal call state, such as `Inc_called` or `Unclassified`. |
| `predicted_label_count` | Full-length calls. Zero for a completed decision with no calls, `NA` for incomplete or skipped records. |
| `predicted_labels` | Names of the reported classes in frozen class order. |
| `Inc18` | Whole-record weighted support for the frozen Inc18 class. |
| `IncC` | Whole-record weighted support for the frozen IncC class. |
| `IncFIA` | Whole-record weighted support for the frozen IncFIA class. |
| `IncFIB` | Whole-record weighted support for the frozen IncFIB class. |
| `IncFIC` | Whole-record weighted support for the frozen IncFIC class. |
| `IncFII` | Whole-record weighted support for the frozen IncFII class. |
| `IncHI1` | Whole-record weighted support for the frozen IncHI1 class. |
| `IncHI2` | Whole-record weighted support for the frozen IncHI2 class. |
| `IncI` | Whole-record weighted support for the frozen IncI class. |
| `IncK` | Whole-record weighted support for the frozen IncK class. |
| `IncL` | Whole-record weighted support for the frozen IncL class. |
| `IncN` | Whole-record weighted support for the frozen IncN class. |
| `IncP` | Whole-record weighted support for the frozen IncP class. |
| `IncQ` | Whole-record weighted support for the frozen IncQ class. |
| `IncR` | Whole-record weighted support for the frozen IncR class. |
| `IncU` | Whole-record weighted support for the frozen IncU class. |
| `IncX1` | Whole-record weighted support for the frozen IncX1 class. |
| `IncX3` | Whole-record weighted support for the frozen IncX3 class. |
| `IncX_other` | Whole-record weighted support for the frozen IncX_other class. |
| `IncY` | Whole-record weighted support for the frozen IncY class. |
| `Inc_other` | Whole-record weighted support for the frozen Inc_other class. |
| `unscoreable_reason` | Recorded reason a complete score is unavailable. |
| `failed_fragment_id` | Fragment identifier to look up in fragment_scores.tsv. |
| `candidate_labels` | Labels called on successful fragments but absent from the completed full-length call. Blank means none. `NA` means undetermined. |
| `incomplete_fragment_labels` | Known fragment calls on an incomplete record. `NA` when no supported label is available. Blank for other records. |
| `fragment_support_reason` | Reason for an unselected label or an unavailable decision, explained below. |

</details>

### Read full-length results and fragment evidence

Open this run's `sequence_results.csv` or the workbook sheet `Sequence_results`. The last three show fragment evidence. A fragment must pass the first gate and reach the label threshold in Stage 2. Both label lists use model order, omit duplicates and use semicolons as separators. Neither contributes to the full-length count.

Check `status` and `predicted_label_count` first. For completed results with `candidate_labels`, `full_length_gate_rejected` means the whole record failed the first gate. With `below_full_length_label_threshold`, the gate passed but these labels fell below their full-length thresholds. Other full-length calls may still be present.

For `full_length_incomplete`, check `incomplete_fragment_labels`, `unscoreable_reason` and `failed_fragment_id`. Both `all_n_fragment` and `fragment_inference_failed` can occur on the same record. Short records show `below_minimum_length`. One failed fragment counts once even if it affects duplicates.

In the workspace from the length exercise, inspect row 0 and export the original rows to a new directory.

```bash
incfinder lineage \
  ./output/lengths-weighted \
  --row 0
incfinder lineage \
  ./output/lengths-weighted \
  --output ./output/lengths-lineage
```

Open `./output/lengths-lineage/index.html`, browse rows and expand **Fragments**. Zero-based `row_index` identifies an original row. Row 0 has two fragments, row 1 is skipped, row 2 has an unscored fragment and row 3 refers to row 0. Only fragments with features have a `feature_row_index`. JSON `null` marks unknown or unavailable values. Direct mode still uses direct prediction rows.

<details>
<summary>Check the official two-record reference and replay this weighted result</summary>

This check uses the signed reference digest to compare four arrays, two result tables, record IDs, class order, gates and final calls from your direct run.

<!-- run:reference-two -->

```bash
python - "$direct_run" <<'PY'
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from ntv3_tsrf import __version__
from ntv3_tsrf.resources import ROOT

def check(condition, field):
    if not condition:
        raise SystemExit("Official example differs: " + field)

def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)

run = Path(sys.argv[1])
summary = json.loads((run / "details/07_provenance/run_summary.json").read_bytes())
release_file = Path("release/release.json")
signed = {name: digest for digest, name in (line.split() for line in Path("release/SHA256SUMS").read_text().splitlines())}
check(hashlib.sha256(release_file.read_bytes()).hexdigest() == signed["release.json"], "signed release record")
release = json.loads(release_file.read_bytes())
check(release["tag"] == "v0.5.0rc2-linux.20", "release tag")
reference_file = ROOT / "examples/expected_outputs/raw_cpu.json"
check(hashlib.sha256(reference_file.read_bytes()).hexdigest() == release["reference_sha256"], "reference SHA-256")
ref = json.loads(reference_file.read_bytes())
classes = json.loads((ROOT / "config/contract.json").read_bytes())["labels"]
check(summary["version"] == __version__ == release["version"] == "0.5.0rc2.post21", "released engine")
check(summary["input"]["sha256"] == ref["input_sha256"]["fasta"], "official FASTA")
check(summary["embedding_device"] == "cuda" and summary["execution_status"] == "PASS", "completed CUDA run")
expected = ref["platforms"]["linux"]["ct"]["arrays"]
with np.load(run / "details/03_prediction/probabilities.npz", allow_pickle=False) as arrays:
    for name in ("stage1", "stage2", "labels", "gate"):
        values = arrays[name]
        target = np.asarray(expected[name], dtype=float)
        kinds = "f" if name in ("stage1", "stage2") else "biu"
        check(values.dtype.kind in kinds and values.shape == target.shape, name + " format")
        check(np.array_equal(np.isnan(values), np.isnan(target)), name + " missingness")
        match = np.allclose(values, target, rtol=1e-5, atol=1e-6, equal_nan=True) if name == "stage2" else np.array_equal(values, target)
        check(match, name)
header, labels = read_table(run / "scoring/inc_label_predictions.csv")
_, results = read_table(run / "scoring/inc_results.csv")
expected_header = ["row_index", "Header", "Inc_unclassified", "Inc_classified", "threshold_mode",
                   *classes, "gate_pass", "internal_status"]
check(len(set(classes)) == 21 and header == expected_header, "class order")
for table in (labels, results):
    check(len(table) == 2 and [r["Header"] for r in table] == ref["record_ids"], "record IDs and order")
for i, row in enumerate(results):
    flags = [int(v) for v in expected["labels"][i]]
    calls = ";".join(c for c, flag in zip(classes, flags) if flag)
    gate = int(expected["gate"][i])
    check([int(labels[i][c]) for c in classes] == flags, "class calls")
    check(labels[i]["gate_pass"] == row["gate_pass"] == str(gate), "gate")
    check(row["Result"] == (calls or "Inc Unclassified") and row["predicted_labels"] == calls, "result")
    check(row["predicted_label_count"] == str(sum(flags)), "call count")
    check(row["final_status"] == ("Inc_classified" if calls else "Inc_unclassified"), "final status")
    internal = ("Inc_called" if calls else "Inc_no_call") if gate else "Unclassified"
    check(row["internal_status"] == internal, "internal status")
print("2/2 OK")
PY
```

The next command replays the package aggregation. Section 4 uses a separate implementation to calculate the scores.

<!-- run:replay -->

```bash
incfinder weighted-recompute ./output/official-weighted \
  --output ./output/official-replay
```

</details>

<details>
<summary>Check the original English short Run and the archived all-NA table from outside the repository</summary>

This section verifies the original sealed short Run without modifying it. If you already have the fixed evidence checkout, set `QA_REPO` to its absolute path. Otherwise the commands fetch the required historical files from the public repository into a subdirectory of your work directory. They check the evidence commit, original UUID and preregistered manifest digest.

<!-- run:archive -->

```bash
qa_commit=237c7730a59869de45a380cc52d28f1d4a243d9c
if [ -z "${QA_REPO:-}" ]; then
  export QA_REPO="$PWD/qa-evidence"
  test ! -e "$QA_REPO"
  git clone --quiet --filter=blob:none --no-checkout --depth=1 \
    https://github.com/chrisjack007/IncFinder_showcase.git "$QA_REPO"
  git -C "$QA_REPO" fetch --depth=1 --filter=blob:none origin "$qa_commit"
  git -C "$QA_REPO" sparse-checkout set "docs/acceptance/v0.5.0rc2-linux.8/a2-en/weighted"
  git -C "$QA_REPO" checkout --quiet --detach FETCH_HEAD
fi
test "$(git -C "$QA_REPO" rev-parse HEAD)" = "$qa_commit"
qa_root=$(git -C "$QA_REPO" rev-parse --show-toplevel)
archived="$qa_root/docs/acceptance/v0.5.0rc2-linux.8/a2-en/weighted"
python "$CONDA_PREFIX/share/incfinder-launcher/tools/aggregate_inc_scores.py" \
  --prepared "$archived/prepared" \
  --fragment-run "$archived" \
  --run-id c606f969-70d6-45df-9119-14eb5683dbd5 \
  --manifest-sha256 34bc6e6bc5081db3afb4f08c63ca064e50afe22b1640952cd67f77b444044fc5 \
  --contract "$CONDA_PREFIX/share/incfinder-launcher/config" \
  --compare "$archived" \
  --output ./output/archived-short-verified
python - <<'PY'
import csv, json
from pathlib import Path
folder = Path("output/archived-short-verified")
check = json.loads((folder / "verification.json").read_bytes())
with (folder / "verification.tsv").open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
if len(rows) != 42 or any(r["match"] != "True" for r in rows) or check["mismatches"]:
    raise SystemExit("archived short Run differs")
print("42/42 PASS")
PY
git -C "$QA_REPO" show "$qa_commit:docs/acceptance/v0.5.0rc2-linux.6/long-sequence/independent/verification.tsv" > ./output/archived-gate.tsv
python - <<'PY'
import csv
from pathlib import Path
with Path("output/archived-gate.tsv").open(encoding="utf-8-sig", newline="") as stream:
    rows = list(csv.DictReader(stream, delimiter="\t"))
fields = ("software_support", "independent_support", "abs_diff", "software_call", "independent_call")
if len(rows) != 21 or any(r["record_id"] != "qc_long_25000" or r["match"] != "True" or any(r[k] != "NA" for k in fields) for r in rows):
    raise SystemExit("archived gate table differs")
print("no finite support scores")
PY
```

</details>
