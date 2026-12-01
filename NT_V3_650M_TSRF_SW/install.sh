#!/usr/bin/env bash
# Install into the activated Conda environment from this local release.
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
fail() { printf '%s\n' "ERROR: $*" >&2; exit 2; }
models=''
while (($#)); do
  case "$1" in
    --model-dir) (($# >= 2)) || fail '--model-dir requires a path'; models="$2"; shift 2 ;;
    -h|--help) printf '%s\n' 'Usage: bash install.sh [--model-dir MODELS]'; exit 0 ;;
    *) fail "Unknown argument: $1" ;;
  esac
done
[[ "$(uname -s)/$(uname -m)" == Linux/x86_64 ]] || fail 'This release requires Linux x86_64.'
[[ -n "${CONDA_PREFIX:-}" ]] || fail 'Activate the target Conda environment first.'
if command -v conda >/dev/null 2>&1; then
  conda_command=(conda)
elif [[ -x "${CONDA_EXE:-}" ]]; then
  conda_command=("$CONDA_EXE")
else
  fail 'Conda is unavailable. Reactivate the target environment.'
fi
if [[ -n "$models" ]]; then
  [[ -f "$models/ntv3/model.safetensors" && -f "$models/rf/stage1.joblib" && -f "$models/rf/stage2.joblib" ]] || fail 'Incomplete directory supplied to --model-dir.'
fi
[[ -f "$root/dist/channel/noarch/repodata.json" ]] || fail 'Local release channel is missing; use packaging/build_release.py to build the distribution.'
# The standard Conda transaction displays changes and retains its confirmation.
"${conda_command[@]}" install --offline --override-channels --channel "$root/dist/channel" --prefix "$CONDA_PREFIX" "$root/dist/channel/noarch/incfinder-0.5.0rc2.post3-py_0.conda"
cli="$CONDA_PREFIX/bin/incfinder"
[[ -x "$cli" ]] || fail "Missing installed command: $cli"
if [[ -z "$models" ]]; then "$cli" version; exit 0; fi
"$CONDA_PREFIX/bin/python" - "$models" <<'PY'
import sys
from ntv3_tsrf.resources import bind_models
print('Model binding:', bind_models(sys.argv[1]))
PY
"$cli" doctor
