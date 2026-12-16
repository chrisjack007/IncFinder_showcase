# Process batches

[Native command](01_native.md) · [Setup](02_setup.md) · [Results](03_results.md) · **Batch** · [Evidence](06_details.md) · [CLI](cli.md)

Prepare a separate directory per experiment and keep caches and installation files outside it. For this example the following inputs must already exist. Neither output folder should exist.

```text
inputs/
├── river_001/
│   ├── reads_001.fasta
│   └── reads_002.fasta
└── river_002/
    └── reads_003.fasta
```

The engine reads the top level only, in bytewise filename order. It accepts .fa, .fna, .fasta, .fq and .fastq with optional .gz, ignoring suffix case. Numbers padded with zeroes make the order predictable. Record order is preserved within each file.

**For just one batch**, run this command. Skip it if you will run both batches below.

```bash
incfinder predict \
  --input inputs/river_001 \
  --model NT_V3 \
  --device cuda \
  --length-mode weighted \
  --output output/river_001
```

Start with `output/river_001/runs.tsv`. With two successful files, expect two numbered directories plus a batch index and summary.

## Run both batches in order

The [editable shell example](run-batches.sh) below lists the checks before launching each new prediction. Its name convention is stricter than the engine's. Start with a letter, use letters, numbers, underscores or hyphens, and end with an underscore and at least three digits.

```bash
#!/usr/bin/env bash
# One new output per input folder. Run from an activated IncFinder workspace.
set -euo pipefail
if [[ ${1:-} == -h || ${1:-} == --help ]]; then
  printf 'bash run-batches.sh lake_001 [lake_002 ...]\n'
  exit 0
fi
(( $# )) || { printf 'Specify batch names, e.g. lake_001 lake_002\n' >&2; exit 2; }
[[ $(command -v incfinder || true) == "$PWD/env/bin/incfinder" &&
    ${CONDA_PREFIX:-} == "$PWD/env" && -f .tutorial-ready &&
    -d inputs && ! -L inputs && ! -L output ]] || {
  printf 'Check the workspace and activate its env/ first.\n' >&2
  exit 2
}
declare -A seen=()
for batch in "$@"; do
  [[ $batch =~ ^[A-Za-z][A-Za-z0-9_-]*_[0-9]{3,}$ ]] || {
    printf 'Use a name such as lake_001. Received %s\n' "$batch" >&2
    exit 2
  }
  [[ -d inputs/$batch && ! -L inputs/$batch && ! -e output/$batch &&
     ! -L output/$batch && -z ${seen[$batch]+yes} ]] || {
    printf 'Missing input, duplicate name or occupied output for %s. Stopped.\n' "$batch" >&2
    exit 2
  }
  seen[$batch]=1
done
for batch in "$@"; do
  out=output/$batch
  printf '%s  before=0\n' "$out"
  if incfinder predict \
    --input "inputs/$batch" \
    --model NT_V3 \
    --device cuda \
    --length-mode weighted \
    --output "$out" \
    --summary </dev/null
  then
    [[ -f "$out/runs.tsv" && -f "$out/batch_summary.json" ]] || {
      printf 'Missing batch index or summary under %s\n' "$out" >&2
      exit 1
    }
    printf '%s  files=' "$out"
    find "$out" -type f -printf . | wc -c
    printf 'Index  %s/runs.tsv\n' "$out"
  else
    rc=$?
    printf 'Stopped at %s, exit %s. Keep any partial results.\n' "$batch" "$rc" >&2
    exit "$rc"
  fi
done
```

Run the bundled script from the activated workspace. It checks for duplicate names, missing directories and existing outputs before starting, prints file counts, stops on a failed command and preserves partial results.

```bash
bash release/incfinder-0.5.0rc2.post22/docs/guides/v0.5.0rc2-linux.21/run-batches.sh \
  river_001 \
  river_002
```

Look for each `Index` line. Read the corresponding status, Run ID and actual destination.

```bash
cat output/river_001/runs.tsv
cat output/river_002/runs.tsv
```

| Successful input | Main table |
|---|---|
| `river_001/reads_001.fasta` | `output/river_001/000001/sequence_results.csv` |
| `river_001/reads_002.fasta` | `output/river_001/000002/sequence_results.csv` |
| `river_002/reads_003.fasta` | `output/river_002/000001/sequence_results.csv` |

```mermaid
flowchart LR
  A[Batch arguments] --> B[Read in argument order]
  B --> C[Sort each directory]
  C --> D[Assign file indices]
  D --> E[PASS with tables]
  D --> F[SKIPPED or FAIL with detail]
  E --> G[Index and summary]
  F --> G
```

Read `detail` for skipped files and failures. An all-skipped batch can exit successfully. Read `batch_summary.json` at completion. After interruption, inspect the existing index and any `batch_interrupted.json`. Use a fresh destination for outstanding files and keep previous indexes intact.
