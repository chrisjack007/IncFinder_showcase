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
