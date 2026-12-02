#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
if [[ "${1:-}" == --help || $# -gt 3 ]]; then
  printf '%s\n' 'Usage: bash examples/run_example.sh [INPUT [NEW_OUTPUT [MODEL_DIR]]]'
  [[ $# -le 3 ]]
  exit
fi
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
  --device cpu \
  --allow-encoder-drift
printf 'Results: %s\nCSV: %s\nExcel: %s\n' "$output" "$output/inc_results.csv" "$output/inc_predictions.xlsx"
