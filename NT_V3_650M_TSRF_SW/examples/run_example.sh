#!/usr/bin/env bash
set -euo pipefail
usage() {
  cat <<'HELP'
Usage: bash examples/run_example.sh [INPUT [NEW_OUTPUT [MODEL_DIR]]]
  INPUT       Input file. Defaults to the bundled sample.fasta.
  NEW_OUTPUT  New result directory. By default, use a unique directory under ./results.
  MODEL_DIR   Optional model directory. Relative paths start in the caller's directory.
  -h, --h, --help  Print this help and exit.
Print a summary at the terminal or one JSON object when redirected.
Open sequence_results.csv or inc_predictions.xlsx in the reported directory.
HELP
}
case "${1:-}" in
  -h|--h|--help) usage; exit 0 ;;
esac
if (( $# > 3 )); then usage >&2; exit 2; fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
input="${1:-$root/examples/sample.fasta}"
if [[ -n "${2:-}" ]]; then
  output="$2"
else
  mkdir -p -- "$PWD/results"
  run="$(mktemp -d -- "$PWD/results/example-XXXXXXXX")"
  output="$run/prediction"
fi
models=()
if [[ -n "${3:-}" ]]; then models=(--model-dir "$3"); fi
incfinder predict \
  "$input" \
  --output "$output" \
  "${models[@]}" \
  --device cpu
