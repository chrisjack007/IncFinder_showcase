#!/usr/bin/env bash
# Exercise the signed Linux attachments on a fresh GitHub-hosted Ubuntu runner.
set -euo pipefail

route=${1:?select download, native, conda-3.12 or conda-3.11}
: "${RUNNER_TEMP:?}" "${GITHUB_REPOSITORY:?}" "${RELEASE_TAG:?}" "${CONDA:?}"
root=$(git rev-parse --show-toplevel)
release_commit=$(git rev-parse --verify "refs/tags/$RELEASE_TAG^{commit}")
identity=$(git show "$release_commit:distribution/native_release.json")
tag=$(jq -er '.tag' <<<"$identity")
version=$(jq -er '.engine_version' <<<"$identity")
if [[ $RELEASE_TAG != "$tag" ]]; then
    printf 'Requested tag %s differs from %s in commit %s.\n' "$RELEASE_TAG" "$tag" "$release_commit" >&2
    exit 1
fi
printf 'Verifying %s at %s (incfinder %s)\n' "$tag" "$release_commit" "$version"
[[ $(uname -m) == x86_64 && $(getconf GNU_LIBC_VERSION) == 'glibc 2.35' ]]
. /etc/os-release
[[ $ID == ubuntu && $VERSION_ID == 22.04 ]]
work="$RUNNER_TEMP/incfinder-release"
assets="$work/assets"
evidence="$work/evidence"
bundle="$work/conda/incfinder-$version"
mkdir -p -- "$evidence"

# Check the installed engine and Python minor, then record CLI help and dependency versions.
record_install() {
    local python=$1 environment=$2 minor=$3
    [[ $("$python" \
        -I \
        -B \
        -m incfinder \
        version) == "incfinder $version" ]]
    "$python" \
        -I \
        -B \
        -m incfinder \
        predict \
        --help >"$evidence/$route-help.txt"
    "$python" \
        -I \
        -B \
        - \
        "$evidence/$route.json" \
        "$environment" \
        "$minor" \
        "$tag" \
        "$version" <<'PY'
from importlib.metadata import version as package_version
import json
import os
from pathlib import Path
import platform
import sys

file, route, expected_python, tag, version = sys.argv[1:]
actual = platform.python_version()
assert actual.startswith(expected_python + "."), (actual, expected_python)
dependencies = {name: package_version(name) for name in ("numpy", "scipy", "scikit-learn", "torch", "transformers")}
with Path(file).open("x", encoding="utf-8") as report:
    json.dump({"tag": tag, "engine": version, "route": route, "python": actual, "dependencies": dependencies,
               "gpu_present": os.environ.get("GPU_PRESENT") == "true",
               "cuda_override": os.environ.get("CUDA_OVERRIDE") == "true",
               "software_install": "PASS", "model_inference": "NOT_RUN"}, report, indent=2)
print(f"{route}  Python {actual}  incfinder {version}  software_install=PASS")
PY
}

case "$route" in
    download)
        mkdir -p -- "$assets"
        base="https://github.com/$GITHUB_REPOSITORY/releases/download/$tag"
        for name in \
            allowed_signers \
            SHA256SUMS \
            SHA256SUMS.sig \
            release.json \
            "incfinder-$version-conda-linux-64.tar.gz"; do
            curl \
                --fail \
                --location \
                --show-error \
                --retry 3 \
                --output "$assets/$name" \
                "$base/$name"
        done
        native=false
        for name in \
            incfinder-start \
            "incfinder-$version-linux-x86_64.tar.gz"; do
            if curl \
                --fail \
                --location \
                --show-error \
                --retry 3 \
                --output "$assets/$name" \
                "$base/$name"; then
                native=true
            else
                rm -f -- "$assets/$name"
            fi
        done
        printf 'native_assets=%s\n' "$native" >"$evidence/asset-set.txt"
        "$CONDA/bin/python" \
            -B \
            "$root/distribution/sign_release.py" \
            --verify-release "$tag" "$version" \
            "$assets" 2>&1 | tee "$evidence/signature.log"
        [[ $(jq -er '.commit' "$assets/release.json") == "$release_commit" ]]
        [[ $(jq -er '.tree' "$assets/release.json") == "$(git rev-parse "$release_commit^{tree}")" ]]
        cp -- \
            "$assets/SHA256SUMS" \
            "$assets/SHA256SUMS.sig" \
            "$assets/release.json" \
            "$evidence/"
        uname -a >"$evidence/platform.txt"
        cat /etc/os-release >>"$evidence/platform.txt"
        getconf GNU_LIBC_VERSION >>"$evidence/platform.txt"
        mkdir -- "$work/conda"
        tar \
            -xzf "$assets/incfinder-$version-conda-linux-64.tar.gz" \
            -C "$work/conda"
        [[ $(sha256sum <"$bundle/environments/linux-64.lock" | cut -d' ' -f1) == "$(jq -er '.linux_lock_sha256' "$assets/release.json")" ]]
        ;;
    native)
        if [[ ! -s "$assets/incfinder-start" ]]; then
            echo "No native launcher in this release; skipping the native route." |
                tee "$evidence/native-skipped.txt"
            exit 0
        fi
        export XDG_DATA_HOME="$work/native-data"
        export INCFINDER_MODEL_DIR="$work/empty-models"
        export INCFINDER_RELEASE_ASSETS="$assets"
        export INCFINDER_OFFLINE=1
        # The public installer completes runtime installation, then stops at the empty model cache.
        if bash "$assets/incfinder-start" install >"$evidence/native-install.log" 2>&1; then
            echo "Unexpected inference with a fresh, offline, empty model directory." >&2
            exit 1
        fi
        grep \
            -F 'Offline model cache is incomplete:' \
            "$evidence/native-install.log"
        runtime=$(realpath -e -- "$XDG_DATA_HOME/incfinder/$tag/current")
        [[ $(cat "$runtime/.incfinder-installed") == "$version" ]]
        [[ -s "$runtime/share/incfinder-launcher/docs/guides/$tag/research.md" ]]
        record_install \
            "$runtime/bin/python" \
            native \
            3.12
        ;;
    conda-3.12 | conda-3.11)
        minor=${route#conda-}
        # The shipped lock targets a CUDA 12.9 runtime. A GPU-less runner has no
        # __cuda virtual package, so declare the lock's CUDA version for this
        # installation-only check; real inference still requires a GPU.
        cuda_override=false
        if grep -qi 'cuda' "$bundle/environments/linux-64.lock"; then
            export CONDA_OVERRIDE_CUDA=12.9
            cuda_override=true
        fi
        gpu_present=false
        if command -v nvidia-smi >/dev/null 2>&1; then
            gpu_present=true
        fi
        export GPU_PRESENT="$gpu_present" CUDA_OVERRIDE="$cuda_override"
        prefix="$work/$route"
        lock="$bundle/environments/linux-64.lock"
        if [[ $minor == 3.11 ]]; then
            lock="$bundle/environments/linux-64-py311.lock"
        fi
        if [[ -f $lock ]]; then
            "$CONDA/bin/conda" create \
                --yes \
                --prefix "$prefix" \
                --file "$lock"
        else
            python_pin=$(jq -er '."packages.conda" | to_entries[0].value.depends[]
              | select(test("^python "))' "$bundle/dist/channel/noarch/repodata.json")
            if [[ $python_pin != *3.11* ]]; then
                # Confirm the signed package's exclusion in a real environment of the requested minor.
                "$CONDA/bin/conda" create --yes --override-channels --channel conda-forge \
                    --prefix "$prefix" "python=$minor"
                actual=$("$prefix/bin/python" --version)
                [[ $actual == "Python $minor."* ]]
                if "$CONDA/bin/conda" install --yes --json --override-channels --strict-channel-priority \
                    --channel "$bundle/dist/channel" --channel conda-forge --prefix "$prefix" \
                    "python=$minor" "incfinder=$version" >"$evidence/$route-solver.json"; then
                    printf 'Conda installed incfinder %s despite its declared %s requirement.\n' "$version" "$python_pin" >&2
                    exit 1
                fi
                jq -er 'select(.exception_name | endswith("UnsatisfiableError")) | .message
                  | select(contains("incfinder") and contains("python"))' "$evidence/$route-solver.json" |
                    tee "$evidence/$route-install.log"
                printf '%s  incfinder %s  requires %s  software_install=UNSUPPORTED\n' "$actual" "$version" "$python_pin" |
                    tee "$evidence/$route-skipped.txt"
                if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then
                    cat "$evidence/$route-skipped.txt" >>"$GITHUB_STEP_SUMMARY"
                fi
                exit 0
            fi
            # Install the signed package's dependencies for the other declared Python minor.
            jq -er '."packages.conda" | select(length == 1) | .[] | .depends[]
              | select((startswith("__") or test("^python([ <>=!]|$)")) | not)' \
                "$bundle/dist/channel/noarch/repodata.json" >"$work/dependencies-3.11.txt"
            "$CONDA/bin/conda" create \
                --yes \
                --override-channels \
                --channel conda-forge \
                --prefix "$prefix" \
                --file "$work/dependencies-3.11.txt" \
                python=3.11
        fi
        export CONDA_PREFIX="$prefix" CONDA_EXE="$CONDA/bin/conda" CONDA_ALWAYS_YES=true
        export PATH="$prefix/bin:$PATH"
        bash "$bundle/install.sh" 2>&1 | tee "$evidence/$route-install.log"
        if [[ "$tag" == v0.5.0rc2-linux.21 ]]; then
            for guide in 01_native.md 01_原生命令.md 02_setup.md 02_内置脚本.md 03_results.md 03_结果与追溯.md 04_batch.md 04_批量处理.md 06_details.md 06_details追溯附录.md; do
                [[ -s "$bundle/docs/guides/$tag/$guide" ]]
            done
        else
            [[ -s "$bundle/docs/guides/$tag/research.md" ]]
        fi
        "$CONDA/bin/conda" list \
            --prefix "$prefix" \
            --explicit >"$evidence/$route-explicit.txt"
        record_install \
            "$prefix/bin/python" \
            "$route" \
            "$minor"
        ;;
    *)
        echo "Unknown release verification route: $route" >&2
        exit 2
        ;;
esac
