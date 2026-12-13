#!/usr/bin/env bash
# Run from the IncFinder workspace. Source the installed copy for the native CLI.
if [[ ${BASH_SOURCE[0]} != "$0" ]]; then
    if [[ ! -x env/bin/incfinder || ! -f tutorial.sh || ! -f .tutorial-ready ]]; then
        printf 'Open the prepared IncFinder directory first.\n' >&2
        return 2
    fi
    conda activate "$PWD/env" || return 2
    export PYTHONNOUSERSITE=1 INCFINDER_RUN_DIR="$PWD/run-records" INCFINDER_HOME="$PWD"
    unset PYTHONPATH
    export INCFINDER_MODEL_DIR="$PWD/models"
    if [[ -f .tutorial-cache ]]; then
        IFS= read -r INCFINDER_MODEL_DIR < .tutorial-cache || return 2
        export HF_HUB_OFFLINE=1 INCFINDER_OFFLINE=1
    fi
    incfinder version
    return
fi
set -euo pipefail
umask 077
die() { printf 'ERROR: %s\n' "$*" >&2; exit 2; }
version=0.5.0rc2.post21
pkg="$PWD/release/incfinder-$version"
[[ -f "$pkg/tutorial.py" && -f "$pkg/install.sh" && ! -L release && ! -L "$pkg" ]] ||
    die 'Start in IncFinder/ with the verified package in release/.'
export PYTHONNOUSERSITE=1 INCFINDER_RUN_DIR="$PWD/run-records" INCFINDER_HOME="$PWD"
unset PYTHONPATH
if [[ ${1:-} == setup ]]; then
    shift
    lock=linux-64.lock
    reuse=0
    while (( $# )); do
        case "$1" in
            --reuse) reuse=1 ;;
            --py311) lock=linux-64-py311.lock ;;
            *) die "Unknown setup option: $1" ;;
        esac
        shift
    done
    for file in env tutorial.sh .tutorial-cache .tutorial-ready run-records inputs output; do
        [[ ! -e "$file" && ! -L "$file" ]] || die "Already exists: $file. Start in a fresh directory."
    done
    opts=()
    if (( reuse )); then
        # Two data lines supplied by the operator. Never evaluate this file as shell code.
        [[ -f cache-paths.txt && ! -L cache-paths.txt ]] || die 'Missing cache-paths.txt'
        mapfile -t cache < cache-paths.txt
        [[ ${#cache[@]} == 2 && ${cache[0]} == /* && ${cache[1]} == /* &&
            -d ${cache[0]} && -d ${cache[1]} ]] || die 'Expected two existing absolute cache directories.'
        export CONDA_PKGS_DIRS="${cache[1]}" CONDA_OFFLINE=true
        opts=(--offline --override-channels --channel "$pkg/dist/channel")
    fi
    conda create --yes --prefix "$PWD/env" --file "$pkg/environments/$lock" "${opts[@]}"
    # Activate only inside this process. The native route sources the verified copy below.
    source "$(conda info --base)/etc/profile.d/conda.sh"
    conda activate "$PWD/env"
    bash "$pkg/install.sh" --check
    bash "$pkg/install.sh"
    "$PWD/env/bin/python" -I "$pkg/tutorial.py" identity
    if (( reuse )); then
        ( set -C; printf '%s\n' "${cache[0]}" > .tutorial-cache )
    fi
    ( set -C; cat "$pkg/tutorial.sh" > tutorial.sh )
    mkdir run-records output
    ( set -C; printf '%s\n' "$version" > .tutorial-ready )
    printf 'Ready: env/  tutorial.sh\n'
    exit 0
fi
[[ -f .tutorial-ready && $(<.tutorial-ready) == "$version" && -x env/bin/incfinder ]] ||
    die 'Run setup in a fresh directory first.'
cmp -s tutorial.sh "$pkg/tutorial.sh" || die 'Tutorial copy differs from the unpacked release.'
for name in env run-records output inputs models .tutorial-cache; do
    [[ ! -L "$name" ]] || die "Unexpected link: $name"
done
export PATH="$PWD/env/bin:$PATH" INCFINDER_MODEL_DIR="$PWD/models"
if [[ -f .tutorial-cache ]]; then
    IFS= read -r INCFINDER_MODEL_DIR < .tutorial-cache
    export HF_HUB_OFFLINE=1 INCFINDER_OFFLINE=1
fi
exec "$PWD/env/bin/python" -I "$pkg/tutorial.py" "$@"
