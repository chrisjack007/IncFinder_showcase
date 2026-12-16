# IncFinder

[简体中文](README.zh-CN.md) · [Release and signatures](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21) · `v0.5.0rc2-linux.21` · `0.5.0rc2.post22`

IncFinder predicts plasmid incompatibility group (Inc) labels from nucleotide sequences. Try the four bundled records before using your own data.

[Installation](#conda-install) · [Prediction](#weighted) · [Guides](#native-archive)

<a id="conda-install"></a>

## 0. Install

Start in an empty directory on Linux x86-64 with Bash, Conda, Python 3, curl, OpenSSH, sha256sum, flock and an NVIDIA GPU. Verify the download helper first. To resume a workspace for this release, run only `source ./tutorial.sh` in that directory.

<!-- step:helper needs:setup expect:sha256sum OK -->

```bash
curl --fail --location --show-error \
  --output prepare-release.sh \
  https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/prepare-release.sh &&
  printf '%s  %s\n' \
    57a69c2d46bab5b5155152ded555ea8c69c53678ea1e04167428143238073346 \
    prepare-release.sh | sha256sum --check -
```

Continue after `prepare-release.sh: OK`. Run each step only after the previous one succeeds. The helper verifies the signature before extraction.

<!-- step:conda-download needs:helper expect:verified release -->

```bash
bash prepare-release.sh --output release
```

<!-- step:conda-install needs:conda-download expect:Ready -->

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh setup
```

After `Ready:`, activate the environment. Confirm model access before the first download. See [Setup](docs/guides/v0.5.0rc2-linux.21/02_setup.md) to use local model and dependency caches.

<!-- step:activate needs:conda-install expect:version -->

```bash
source ./tutorial.sh
```

<!-- step:models needs:activate expect:available -->

```bash
bash ./tutorial.sh models
```

<!-- step:check needs:models expect:IncFinder self-check PASS -->

```bash
bash ./tutorial.sh check
```

Wait for `Model integrity: PASS` and `IncFinder self-check: PASS` before continuing.

## 1. incfinder inputs

<!-- step:prepare-input needs:check expect:02_lengths.fasta -->

```bash
ls -1 inputs/
```

```text
inputs/
├── 02_lengths.fasta
└── sample.fasta
```

Use `02_lengths.fasta` for the four-record exercise and `sample.fasta` for the separate `direct` example. Place your files under `inputs/` or group them into [batches](docs/guides/v0.5.0rc2-linux.21/04_batch.md).

<a id="weighted"></a>

## 2. incfinder predict

Choose an unused output directory. If `output/001` exists, pick another name or go directly to step 4 to inspect it.

<!-- step:weighted-run needs:prepare-input expect:Records: 4, Completed: 2, Incomplete: 1, Skipped: 1 -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/001
```

Keep the full `Run` ID printed in your terminal. Check these lines.

```text
Status: PASS    Mode: weighted
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Result files: 0 -> 31
output/001/sequence_results.csv
output/001/inc_predictions.xlsx
```

The two completed records include one duplicate. One record is incomplete and one is too short. `PASS` confirms execution. Predictive accuracy requires separate evaluation.

## 3. incfinder predict output

```text
output/001/
├── sequence_results.csv
├── inc_predictions.xlsx
├── scoring/
└── details/
```

Start with the CSV, one row per input record. Its workbook counterpart is `Sequence_results`. The four scoring tables are in `scoring/` and the evidence is in `details/`. The 31 files include all subdirectories of this run.

## 4. incfinder predict output check

This is a read-only check. Run it in the activated environment. Update the path on the first line if you chose another directory.

<!-- step:read-run needs:weighted-run expect:CSV 4 x 42 -->

```bash
python -I -B - output/001 <<'PY'
import csv, json, sys
from collections import Counter
from pathlib import Path
root = Path(sys.argv[1])
meta = json.loads((root / "details/07_provenance/run_summary.json").read_bytes())
with (root / "sequence_results.csv").open(encoding="utf-8-sig", newline="") as f:
    rows = csv.DictReader(f)
    counts = Counter(row["status"] for row in rows)
    print("Run", meta["run_id"])
    print("CSV", sum(counts.values()), "x", len(rows.fieldnames))
    print(dict(counts))
PY
```

Match the ID to your terminal. Expect `CSV 4 x 42` and one row for each status below. See the [native guide](docs/guides/v0.5.0rc2-linux.21/01_native.md) for workbook checks, replacement history and other modes.

| status | Meaning |
|---|---|
| `predicted` | Completed |
| `predicted_duplicate` | Uses the representative record |
| `incomplete` | Missing a required result |
| `skipped_below_minimum` | Below the minimum length |

<a id="native-archive"></a>

### Guides

- [01 · Native command](docs/guides/v0.5.0rc2-linux.21/01_native.md)
- [02 · Installation and models](docs/guides/v0.5.0rc2-linux.21/02_setup.md)
- [03 · Reading results](docs/guides/v0.5.0rc2-linux.21/03_results.md)
- [04 · Batch inputs](docs/guides/v0.5.0rc2-linux.21/04_batch.md)
- [06 · Evidence files](docs/guides/v0.5.0rc2-linux.21/06_details.md)
- [CLI](docs/guides/v0.5.0rc2-linux.21/cli.md#cli-reference)

Linux x86-64 · Python 3.11 / 3.12 · V4

`execution_status=PASS` indicates execution success. Match `details/07_provenance/run_summary.json` to `sequence_results.csv`. [Field definitions](https://github.com/chrisjack007/IncFinder_showcase/blob/v0.5.0rc2-linux.21/docs/PACKAGE-TABLES.en.md#outputs)
