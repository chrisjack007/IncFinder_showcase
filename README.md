# IncFinder

[简体中文](README.zh-CN.md) · [Release and signatures](https://github.com/chrisjack007/IncFinder_showcase/releases/tag/v0.5.0rc2-linux.21) · `v0.5.0rc2-linux.21` · `0.5.0rc2.post22`

IncFinder predicts plasmid incompatibility group (Inc) labels from nucleotide sequences. Try the four bundled records before using your own data. The headings `incfinder inputs`, `incfinder predict output` and `incfinder predict output check` describe tasks. Copy the code blocks. The prediction command is `incfinder predict`.

[Installation](#conda-install) · [Prediction](#weighted) · [Guides](#native-archive)

<a id="conda-install"></a>

## 0. Install

Start in an empty directory on Linux x86-64 with Bash, Conda, Python 3, curl, OpenSSH, sha256sum, flock and an NVIDIA GPU. Verify the download helper first. The current Bash session must support `conda activate`. If only the `conda` executable is available, run `source "$(conda info --base)/etc/profile.d/conda.sh"` first.

**To reconnect**, return to the original workspace containing `env/` and `tutorial.sh`. Run `source ./tutorial.sh`, check the version, then continue at step 1 or inspect existing results.

<!-- step:helper needs:setup expect:prepare-release.sh: OK -->

```bash
curl --fail --location --show-error \
  --output prepare-release.sh \
  https://raw.githubusercontent.com/chrisjack007/IncFinder_showcase/v0.5.0rc2-linux.21/docs/guides/v0.5.0rc2-linux.21/prepare-release.sh &&
  printf '%s  %s\n' \
    57a69c2d46bab5b5155152ded555ea8c69c53678ea1e04167428143238073346 \
    prepare-release.sh | sha256sum --check -
```

Continue after `prepare-release.sh: OK`. Run each step only after the previous one succeeds. The helper verifies the signature before extraction.

<!-- step:conda-download needs:helper expect:Release directory: -->

```bash
bash prepare-release.sh --output release
```

Wait for `Release directory` and the absolute path to this workspace’s `release/`. Use the command below for a fresh install. With complete local caches, choose [the cached setup](docs/guides/v0.5.0rc2-linux.21/02_setup.md) here. Use only one method.

<!-- step:conda-install needs:conda-download expect:Ready -->

```bash
bash release/incfinder-0.5.0rc2.post22/tutorial.sh setup
```

Activate the environment when you see these lines.

```text
Ready: env/  inputs/  configs/  tutorial.sh
Next: source ./tutorial.sh
```

<!-- step:activate needs:conda-install expect:incfinder 0.5.0rc2.post22 -->

```bash
source ./tutorial.sh
```

After `incfinder 0.5.0rc2.post22`, choose one of the next two commands. **If the models are missing**, confirm access and sign in to Hugging Face, then download the models and run the self-check.

<!-- step:models needs:activate expect:IncFinder self-check: PASS -->

```bash
bash ./tutorial.sh models
```

**If the models are ready**, run the self-check directly.

<!-- step:check needs:activate expect:IncFinder self-check PASS -->

```bash
bash ./tutorial.sh check
```

Both routes end with these lines. Check your installation and models if either check fails.

```text
Model integrity: PASS
IncFinder self-check: PASS
```

## 1. incfinder inputs

<!-- step:prepare-input needs:models/check expect:02_lengths.fasta -->

```bash
ls -1 inputs/
```

```text
02_lengths.fasta
sample.fasta
```

Use `02_lengths.fasta` for the four-record exercise and `sample.fasta` for the separate `direct` example. Place your files under `inputs/` or group them into [batches](docs/guides/v0.5.0rc2-linux.21/04_batch.md).

<a id="weighted"></a>

## 2. incfinder predict

Choose an unused output directory. If `output/001` exists, pick another name and update both paths in step 3 and the path in step 4. To inspect existing results, start at step 3.

<!-- step:weighted-run needs:prepare-input expect:Records: 4    Completed: 2    Incomplete: 1    Skipped: 1 -->

```bash
incfinder predict \
  --input inputs/02_lengths.fasta \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/001
```

This example shows one interactive run of the four public records with Python 3.11. Each new calculation has its own `Run` ID, and elapsed time varies. Keep your own full ID.

```text
IncFinder 0.5.0rc2.post22
Run: b134ed80-ac76-4dc3-ac2b-c1b9a574865c
Status: PASS    Mode: weighted
Input: inputs/02_lengths.fasta
Records: 4    Completed: 2    Incomplete: 1    Skipped: 1
Duplicates: 1 (included in total)
Elapsed: 3 min 4 sec
Result files: 0 -> 31
output/001/sequence_results.csv
output/001/inc_predictions.xlsx
```

The two completed records include one duplicate. One record is incomplete and one is too short. `PASS` confirms execution. Predictive accuracy requires separate evaluation.

## 3. incfinder predict output

List the result directory, then the four scoring files. Both commands are read-only.

<!-- step:list-output needs:weighted-run expect:sequence_results.csv -->

```bash
LC_ALL=C ls -1p output/001/
LC_ALL=C ls -1 output/001/scoring/
```

```text
details/
inc_predictions.xlsx
scoring/
sequence_results.csv
inc_label_predictions.csv
inc_results.csv
layer1_decisions.csv
layer2_probabilities.csv
```

The first four lines list the top level. The last four list `scoring/`. Start with `sequence_results.csv`, one row per input record. Its workbook counterpart is `Sequence_results`. The four scoring tables are in `scoring/` and the evidence is in `details/`. The 31 files include all subdirectories of this run.

## 4. incfinder predict output check

This is a read-only check. Run it in the activated environment. Update the path on the first line if you chose another directory.

<!-- step:read-run needs:list-output expect:CSV 4 x 42 -->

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

```text
Run b134ed80-ac76-4dc3-ac2b-c1b9a574865c
CSV 4 x 42
{'predicted': 1, 'skipped_below_minimum': 1, 'incomplete': 1, 'predicted_duplicate': 1}
```

Match the ID to your terminal in step 2. The CSV has 4 records, 42 columns and one row for each status below. See the [native guide](docs/guides/v0.5.0rc2-linux.21/01_native.md) for workbook checks, replacement history and other modes.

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
