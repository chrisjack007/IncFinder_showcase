# IncFinder

[简体中文](README.zh-CN.md) · [GitHub Latest](https://github.com/chrisjack007/IncFinder_showcase/releases/latest) · [Release files for this tag](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.10)

IncFinder predicts candidate plasmid incompatibility (Inc) labels for each FASTA or FASTQ record and exports CSV and Excel in input order. This version is a **Conda installer** (`v0.5.0rc2-linux.10`, engine `0.5.0rc2.post11`, frozen models `0.5.0rc2`) for an existing Conda environment on Linux x86-64.

[Model card and scope](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.10/docs/MODEL_CARD.en.md) · [Output tables](../../PACKAGE-TABLES.en.md) · [Full CLI reference](../../guides/v0.5.0rc2-linux.10/cli.md#cli-reference) · [Versions and archive](../../versions.md)

[Install into Conda](#conda-install) · [Full-length weighted mode](#weighted) · [Earlier versions and the native launcher](#native-archive) · [Known issues and errata](../../errata/v0.5.0rc2-linux.10.md)

## What is in this version

- Ordinary prediction uses CUDA by default; without a usable GPU it prints a message and exits non-zero, and an explicit `--device cpu` retries on CPU.
- This installer locks the CUDA 12.9 runtime (V100 build). A host without an NVIDIA driver cannot install it and needs a CPU build; `--device cpu` selects CPU computation on a driver-equipped host.
- An optional full-length weighted mode: `incfinder predict --length-mode weighted`. Records of 200–10,000 bp are predicted whole; longer records are split contiguously; records below 200 bp are skipped with a recorded reason.
- New `sequence_results.csv`, `fragment_scores.tsv` and `aggregation.json` outputs; `incfinder weighted-recompute` independently recomputes them from the sealed artifacts.

<a id="conda-install"></a>

## Install into a compatible Conda environment

Prepare Bash, curl, OpenSSH (with `ssh-keygen -Y`), tar and sha256sum. Create a download directory and fetch the signed Conda installer for this tag, then check its digest and signature.

<!-- step:conda-download needs:setup expect:signed Conda attachment SHA-256 -->

```bash
set -e
set -o pipefail
tutorial_lang=en
work_dir=$(mktemp -d "${TMPDIR:-/tmp}/incfinder-${tutorial_lang}.XXXXXXXX")
prefix="$work_dir/env"
run_dir="$work_dir/results"
mkdir "$work_dir/downloads" "$run_dir"
cd "$work_dir/downloads"
release=https://github.com/chrisjack007/IncFinder_showcase/releases/download/v0.5.0rc2-linux.10
for file in allowed_signers SHA256SUMS SHA256SUMS.sig release.json \
    incfinder-0.5.0rc2.post11-conda-linux-64.tar.gz; do
  curl --fail --location --show-error --retry 3 --retry-delay 2 --connect-timeout 15 \
    --output "$file" "$release/$file"
done
sha256sum --check SHA256SUMS
ssh-keygen -Y verify -f allowed_signers -I incfinder-release \
  -n incfinder-release -s SHA256SUMS.sig < SHA256SUMS
```

The manifest lists three files. `sha256sum --check` must report all three as `OK`; the signature check must exit 0.

Extract the archive and create and activate a writable Conda environment from the shipped lock file. `install.sh --check` performs the read-only compatibility check, then `install.sh` installs the engine.

<!-- step:conda-install needs:conda-download expect:engine version -->

```bash
tar -xzf incfinder-0.5.0rc2.post11-conda-linux-64.tar.gz &&
  cd "incfinder-0.5.0rc2.post11" &&
  conda create --yes --prefix "$prefix" \
    --file environments/linux-64.lock &&
  conda activate "$prefix" &&
  bash install.sh --check &&
  bash install.sh &&
  command -v incfinder &&
  incfinder version
```

Each language run uses its own fresh prefix. A cloned environment is a substitute check, not a first-install pass. The reported `incfinder` must resolve inside this prefix.

Models are not distributed in the installer. Follow the installation prompt to download the 27.36 GB weights with an authorized Hugging Face account, or point `INCFINDER_MODEL_DIR` at a complete cache.

<!-- step:conda-example needs:conda-install expect:2/2 OK -->

```bash
export INCFINDER_MODEL_DIR=${INCFINDER_MODEL_DIR:-$HOME/IncFinder/models}
incfinder example --model-dir "$INCFINDER_MODEL_DIR" --output "$run_dir/official" \
  --device cpu | tee "$run_dir/example.json"
run_id=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run_id"])' "$run_dir/example.json")
python3 - "$run_dir/official" "examples/expected_outputs/raw_cpu.json" "$run_id" <<'PY'
import csv, json, math, sys
from pathlib import Path
import numpy as np
from ntv3_tsrf.common import ROOT, read_json


def fail(message):
    raise SystemExit("2/2 FAILED: " + message)


run = Path(sys.argv[1]); reference = json.loads(Path(sys.argv[2]).read_bytes()); run_id = sys.argv[3]
try:
    summary = json.loads((run / "run_summary.json").read_bytes())
except (OSError, ValueError) as exc:
    fail(f"run_summary.json unreadable: {exc}")
if summary.get("run_id") != run_id:
    fail("run ID differs from the example output")
contract = read_json(ROOT / "config/contract.json")
labels = [str(label) for label in contract.get("labels") or []]
if len(labels) != 21 or len(set(labels)) != 21:
    fail("frozen contract does not declare 21 unique labels")
expected = reference["platforms"]["linux"]["ct"]["arrays"]; identifiers = reference["record_ids"]
if len(identifiers) != 2:
    fail("frozen reference must contain exactly two records")
with np.load(run / "probabilities.npz", allow_pickle=False) as arrays:
    for name in ("stage1", "stage2", "gate", "labels"):
        if name not in arrays.files:
            fail(f"probabilities.npz lacks {name}")
        actual = arrays[name]; target = expected[name]
        if name in ("stage1", "stage2"):
            if not np.issubdtype(actual.dtype, np.floating):
                fail(f"{name} must be floating point, got {actual.dtype}")
            target = np.asarray([math.nan if value is None else value for value in target], dtype=np.float64)
            if actual.shape != target.shape:
                fail(f"{name} shape differs")
            if name == "stage2":
                if not np.array_equal(np.isnan(actual), np.isnan(target)):
                    fail(f"{name} missing-value mask differs")
                if not np.allclose(actual[~np.isnan(actual)], target[~np.isnan(target)], atol=1e-6):
                    fail(f"{name} differs")
            elif not np.array_equal(actual.astype(np.float64), target):
                fail(f"{name} differs")
        else:
            if np.issubdtype(actual.dtype, np.floating):
                fail(f"{name} must be integer or boolean, got {actual.dtype}")
            target = np.asarray(target)
            if actual.shape != target.shape:
                fail(f"{name} shape differs")
            if not np.array_equal(actual, target):
                fail(f"{name} differs")
with (run / "inc_label_predictions.csv").open(encoding="utf-8-sig", newline="") as stream:
    reader = csv.DictReader(stream); names = list(reader.fieldnames or [])[5:-3]; rows = list(reader)
with (run / "inc_results.csv").open(encoding="utf-8-sig", newline="") as stream:
    results = list(csv.DictReader(stream))
if names != labels:
    fail("inc_label_predictions.csv class order differs from the frozen contract")
if len(rows) != len(results) or len(rows) != len(identifiers):
    fail("both result tables must contain exactly the reference record count")
if [row["Header"] for row in rows] != identifiers:
    fail("inc_label_predictions.csv row IDs differ")
if [row["Header"] for row in results] != identifiers:
    fail("inc_results.csv row IDs differ")
for index, row in enumerate(rows):
    if [int(row[name]) for name in names] != [int(value) for value in expected["labels"][index]]:
        fail(f"row {index} labels differ")
    if row["gate_pass"] != str(int(expected["gate"][index])):
        fail(f"row {index} label-table gate differs")
for index, row in enumerate(results):
    flags = [int(value) for value in expected["labels"][index]]; calls = ";".join(name for name, flag in zip(names, flags) if flag)
    gate = int(expected["gate"][index]); count = sum(flags)
    final_status = "Inc_classified" if calls else "Inc_unclassified"
    result = calls if calls else "Inc Unclassified"
    internal = ("Inc_called" if calls else "Inc_no_call") if gate else "Unclassified"
    checks = {
        "Result": result, "final_status": final_status,
        "predicted_label_count": str(count), "predicted_labels": calls,
        "gate_pass": str(gate), "internal_status": internal,
    }
    for field, expected_value in checks.items():
        if row[field] != expected_value:
            fail(f"row {index} {field} differs")
print("2/2 OK")
PY
```

`incfinder example` prints a Run summary and writes the result to the `--output` directory just given; do not look for the output path inside the summary. The inline comparison checks this Run's `run_summary.json`, `probabilities.npz` (including the Stage 2 missing-value mask) and `inc_label_predictions.csv` against the frozen Linux `ct` arrays in the packaged `raw_cpu.json`. It names the field and exits non-zero on a difference; only a zero exit followed by `2/2 OK` is a pass. Raw sequences use `--allow-encoder-drift`. In `run_summary.json`, `execution_status=PASS` means the computation completed, `status=RESEARCH_PREVIEW` means the result is a research preview, and `scientific_equivalence=NOT_ESTABLISHED` means scientific equivalence of the new sequence encoding is not established. [See the output fields and the three decision examples](../../PACKAGE-TABLES.en.md#outputs).

<a id="weighted"></a>

## Run the full-length weighted mode

Add `--length-mode weighted` to the same entry point to route records by original length. The example input is the packaged official FASTA; the output directory additionally contains `sequence_results.csv`, `fragment_scores.tsv` and `aggregation.json`.

<!-- step:weighted-run needs:conda-install expect:length_mode weighted -->

```bash
incfinder predict "examples/sample.fasta" \
  --model-dir "$INCFINDER_MODEL_DIR" \
  --output "$run_dir/weighted" \
  --length-mode weighted \
  --device cpu \
  --allow-encoder-drift
```

Recompute independently from the read-only sealed artifacts. The check passes only when `mismatches` is empty and `status` is `PASS`.

<!-- step:weighted-recompute needs:weighted-run expect:weighted-recompute PASS -->

```bash
incfinder weighted-recompute "$run_dir/weighted" \
  --output "$run_dir/weighted-recompute"
```

Length rules: shorter than 200 bp is skipped with a recorded reason; 200–10,000 bp (inclusive) is predicted whole; longer records are split contiguously from the start. A tail of 1–199 bp joins the previous fragment and the merged block is split evenly, with the extra base in the earlier fragment (`10,001 → 5,001 + 5,000`). Exact same-strand, normalized **whole original sequences** are predicted once and backfilled to every record; identical fragments at different coordinates keep their own weights. Any required fragment that cannot be scored makes the original record and its duplicate records `incomplete/NA`; a fragment that is scored but fails the gate is not an unscorable fragment.

<a id="native-archive"></a>

## Earlier versions and the native launcher

linux.6 has no native launcher attachment. The last version with a native launcher is [`v0.5.0rc2-linux.4`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4):

- [linux.4 launcher guide](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.4/docs/guides/v0.5.0rc2-linux.4/README.md)
- [linux.4 release files](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.4)
- [All versions and archive](../../versions.md)

## Earlier releases

The earlier multi-platform release is [`v0.5.0rc2-dist.1`](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-dist.1). [Browse installation instructions, signed assets and old documentation by version](../../history/README.md).

- <a id="route-en-linux-launcher"></a>[dist.1 · Linux installation](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--first-install)
- <a id="guide-en-linux-incfinder-on-native-linux-x86-64"></a><a id="guide-en-linux-extended-guide-for-native-linux"></a><a id="guide-en-linux-first-install"></a><a id="guide-en-linux-first-run-with-the-official-launcher"></a><a id="guide-en-linux-1-prepare-your-terminal"></a><a id="guide-en-linux-1-check-the-platform-and-download-location"></a><a id="guide-en-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta-example"></a><a id="guide-en-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-linux-4-read-the-results-from-this-official-run"></a><a id="guide-en-linux-4-read-the-csv-from-this-run"></a><a id="guide-en-linux-single-file"></a><a id="guide-en-linux-already-installed-analyze-one-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-launcher"></a><a id="guide-en-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-linux-1-download-and-check-the-practice-file"></a><a id="guide-en-linux-6-analyze-the-practice-reads-and-read-the-new-results"></a><a id="guide-en-linux-2-analyze-one-file"></a><a id="guide-en-linux-3-read-the-practice-csv"></a><a id="guide-en-linux-3-open-this-runs-csv-and-workbook"></a><a id="guide-en-linux-4-run-a-file-whose-name-contains-a-space"></a><a id="guide-en-linux-analyze-files-with-the-installed-launcher"></a><a id="guide-en-linux-batch-files"></a><a id="guide-en-linux-optional-analyze-a-directory-of-files"></a><a id="guide-en-linux-1-prepare-two-independent-inputs"></a><a id="guide-en-linux-2-run-each-file-and-keep-its-output-paths"></a><a id="guide-en-linux-settings-and-troubleshooting"></a><a id="guide-en-linux-conda-install"></a><a id="guide-en-linux-install-incfinder-in-your-active-conda-environment"></a><a id="guide-en-linux-1-check-the-active-environment-and-free-space"></a><a id="guide-en-linux-2-download-verify-and-extract-the-signed-patch"></a><a id="guide-en-linux-3-install-into-this-environment-and-call-the-cli"></a><a id="guide-en-linux-4-prepare-models-and-check-dependencies"></a><a id="guide-en-linux-5-analyze-the-official-fasta-from-the-verified-archive"></a><a id="guide-en-linux-6-open-the-official-csv-and-workbook"></a><a id="guide-en-linux-cli-single-file"></a><a id="guide-en-linux-analyze-your-files-with-the-installed-conda-cli"></a><a id="guide-en-linux-1-check-which-incfinder-will-run"></a><a id="guide-en-linux-2-verify-the-installed-models"></a><a id="guide-en-linux-7-put-the-practice-fastq-in-your-inputs-directory"></a><a id="guide-en-linux-3-choose-the-practice-file-or-your-own-input"></a><a id="guide-en-linux-8-analyze-the-practice-reads"></a><a id="guide-en-linux-4-analyze-the-selected-file"></a><a id="guide-en-linux-9-open-the-practice-csv-and-workbook"></a><a id="guide-en-linux-5-open-this-runs-csv-and-excel-workbook"></a><a id="guide-en-linux-10-use-your-own-filename-including-spaces"></a><a id="guide-en-linux-6-use-a-filename-containing-spaces"></a>[dist.1 · Linux guide](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended)
- <a id="route-en-linux-launcher-daily"></a>[dist.1 · Linux input files](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--single-file)
- <a id="route-en-linux-conda"></a>[dist.1 · Conda installation](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--conda-install)
- <a id="route-en-linux-conda-daily"></a>[dist.1 · Conda CLI input files](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#extended--cli-single-file)
- <a id="route-en-windows"></a><a id="guide-en-windows-first-run-on-native-windows"></a><a id="guide-en-windows-1-check-the-host"></a><a id="guide-en-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-windows-reopen-a-workbook-or-change-settings"></a>[dist.1 · Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#windows)
- <a id="route-en-docker-windows"></a><a id="guide-en-docker-windows-first-run-with-docker-on-a-windows-host"></a><a id="guide-en-docker-windows-1-check-the-host"></a><a id="guide-en-docker-windows-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-windows-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-windows-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-windows-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-windows-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-windows-reopen-a-workbook-or-change-settings"></a>[dist.1 · Docker on Windows](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#docker-windows)
- <a id="route-en-docker-linux"></a><a id="guide-en-docker-linux-first-run-with-docker-on-a-linux-host"></a><a id="guide-en-docker-linux-1-check-the-host"></a><a id="guide-en-docker-linux-2-download-and-verify-the-launcher"></a><a id="guide-en-docker-linux-3-install-and-run-the-official-fasta"></a><a id="guide-en-docker-linux-4-view-this-runs-csv-and-excel"></a><a id="guide-en-docker-linux-5-download-and-verify-the-practice-fastq"></a><a id="guide-en-docker-linux-6-analyze-the-practice-file-and-view-its-results"></a><a id="guide-en-docker-linux-reopen-a-workbook-or-change-settings"></a>[dist.1 · Docker on Linux](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#docker-linux)
- <a id="release-history"></a><a id="rc2-architecture"></a><a id="rc2-workflow"></a><a id="linux"></a><a id="first-install"></a><a id="sample-results"></a><a id="single-file"></a><a id="conda-install"></a><a id="other-platforms"></a><a id="windows"></a><a id="docker"></a><a id="quick-start"></a><a id="first-run"></a><a id="manual-installation-and-use"></a><a id="before-installing"></a><a id="from-download-to-results"></a>[dist.1 · Overview](https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.en.html#home)
