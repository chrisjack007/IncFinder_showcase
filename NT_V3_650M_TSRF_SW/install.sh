#!/usr/bin/env bash
# Install into the activated Conda environment from this local release.
set -euo pipefail
version=0.5.0rc2.post11
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
fail() {
    printf '%s\n' "ERROR: $*" >&2
    exit 2
}
models=''
check_only=0
while (($#)); do
    case "$1" in
        --model-dir)
            (($# >= 2)) || fail '--model-dir requires a path'
            models="$2"
            shift 2
            ;;
        --check)
            check_only=1
            shift
            ;;
        -h | --help)
            printf '%s\n' 'Usage: bash install.sh [--check] [--model-dir MODELS]'
            exit 0
            ;;
        *) fail "Unknown argument: $1" ;;
    esac
done
[[ "$(uname -s)/$(uname -m)" == Linux/x86_64 ]] || fail 'This release requires Linux x86_64.'
[[ -n "${CONDA_PREFIX:-}" ]] || fail 'Activate the target Conda environment first.'
[[ -d $CONDA_PREFIX/conda-meta && -w $CONDA_PREFIX/conda-meta ]] || fail "A writable Conda environment is required: $CONDA_PREFIX"
[[ -x $CONDA_PREFIX/bin/python ]] || fail 'Target environment has no Python. Create an environment from environments/linux-64.lock.'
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
[[ -f "$root/dist/channel/noarch/incfinder-${version}-py_0.conda" ]] || fail "Missing local IncFinder Conda package for $version."
"$CONDA_PREFIX/bin/python" -I -B - "$root/config/runtime.json" <<'PY' || fail 'Create and activate a new environment from environments/linux-64.lock.'
import json
import sys
from importlib import metadata
from pathlib import Path

try:
    from packaging.specifiers import SpecifierSet
except ImportError:
    sys.exit("Missing Python dependency: packaging")

policy = json.loads(Path(sys.argv[1]).read_bytes())
errors = []
if f"{sys.version_info.major}.{sys.version_info.minor}" not in policy["python"]:
    errors.append("Python " + sys.version.split()[0] + "; supported: " + ", ".join(policy["python"]))
for name, spec in policy["requirements"].items():
    try:
        version = metadata.version(name)
    except metadata.PackageNotFoundError:
        errors.append(f"Missing dependency: {name}")
    else:
        if version not in SpecifierSet(spec):
            errors.append(f"{name}: installed {version}; requires {spec}")
if errors:
    sys.exit("\n".join(errors))
PY
# Read the local repodata even when the channel has never been cached.
install_args=(install --offline --solver classic --repodata-fn repodata.json --freeze-installed
    --override-channels --channel "$root/dist/channel" --prefix "$CONDA_PREFIX"
    "incfinder=${version}=py_0")
if ((check_only)); then
    "${conda_command[@]}" "${install_args[@]}" --dry-run || fail 'Conda dependencies are incompatible; use environments/linux-64.lock.'
    printf '%s\n' 'Conda compatibility check passed.'
    exit 0
fi
# The standard Conda transaction displays changes and retains its confirmation.
"${conda_command[@]}" "${install_args[@]}" || fail 'Conda install failed; use environments/linux-64.lock when dependency resolution fails.'
cli="$CONDA_PREFIX/bin/incfinder"
[[ -x "$cli" ]] || fail "Missing installed command: $cli"
if [[ -z "$models" ]]; then
    "$cli" version
    exit 0
fi
"$CONDA_PREFIX/bin/python" - "$models" <<'PY'
import sys
from ntv3_tsrf.resources import bind_models
print('Model binding:', bind_models(sys.argv[1]))
PY
"$cli" doctor
