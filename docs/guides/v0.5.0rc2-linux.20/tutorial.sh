#!/usr/bin/env bash
# Run from the IncFinder workspace. Source the installed copy for the native CLI.
if [[ ${BASH_SOURCE[0]} != "$0" ]]; then
    if [[ ! ${BASH_SOURCE[0]} -ef "$PWD/tutorial.sh" ]]; then
        printf 'Wrong launcher. Open the intended workspace and source its tutorial.sh.\n' >&2
        return 2
    fi
    if [[ ! -x env/bin/incfinder || ! -f tutorial.sh || ! -f .tutorial-ready ]]; then
        printf 'Open the prepared IncFinder directory first.\n' >&2
        return 2
    fi
    bash tutorial.sh verify-setup || return 2
    conda activate "$PWD/env" || return 2
    export INCFINDER_TUTORIAL_ROOT="$PWD"
    export PYTHONNOUSERSITE=1 INCFINDER_RUN_DIR="$PWD/run-records" INCFINDER_HOME="$PWD"
    unset PYTHONPATH
    if [[ -n ${INCFINDER_TUTORIAL_OFFLINE:-} ]]; then
        unset HF_HUB_OFFLINE INCFINDER_OFFLINE INCFINDER_TUTORIAL_OFFLINE
    fi
    export INCFINDER_MODEL_DIR="$PWD/models"
    if [[ -f .tutorial-cache ]]; then
        IFS= read -r INCFINDER_MODEL_DIR < .tutorial-cache || return 2
        export HF_HUB_OFFLINE=1 INCFINDER_OFFLINE=1 INCFINDER_TUTORIAL_OFFLINE=1
    fi
    if [[ $(command -v incfinder) != "$PWD/env/bin/incfinder" ]]; then
        printf 'Wrong incfinder entry. Reconnect and check the selected workspace.\n' >&2
        return 2
    fi
    incfinder version
    return
fi
for option in "$@"; do
    case "$option" in
        -h|--h|--help)
            cat <<'HELP'
Usage: bash tutorial.sh ACTION [script|native] [options]
  setup [--py311] [--reuse]   Install the package into env/ (default Python 3.12).
                               --reuse uses verified caches listed in cache-paths.txt.
  source tutorial.sh           Activate this workspace after setup or reconnecting.
  identity                     Check package and environment identity.
  check                        Verify models and software. Save output/self-check-*.json.
  example                      Check two reference records under output/official/.
  inputs                       Prepare the fixed inputs/02_lengths.fasta practice data.
  predict [--if-exists reuse|rerun]
                               Run the practice input and show the selected result path.
                               Choose interactively or specify how to handle a matching run.
  view script|native           Compare the selected main CSV with its Excel sheet.
  trace script|native          Show the fragments for practice row zero.
  conflict script|native       Test refusal to overwrite an occupied report directory.
  recover script|native        Rebuild the workbook in a new directory.
  receipt script|native        Print a practice acceptance record for this route only.
For your own input, use incfinder predict --help. No tutorial receipt is needed.
HELP
            exit 0 ;;
    esac
done
set -euo pipefail
umask 077
die() { printf 'ERROR: %s\n' "$*" >&2; exit 2; }
version=0.5.0rc2.post21
pkg="$PWD/release/incfinder-$version"
[[ -f "$pkg/tutorial.py" && -f "$pkg/install.sh" && ! -L release && ! -L "$pkg" ]] ||
    die 'Start in IncFinder/ with the verified package in release/.'
export PYTHONNOUSERSITE=1 INCFINDER_RUN_DIR="$PWD/run-records" INCFINDER_HOME="$PWD"
unset PYTHONPATH
export INCFINDER_TUTORIAL_ROOT="$PWD"
for name in env run-records output inputs models tutorial.sh .tutorial-cache .tutorial-ready .tutorial-install.json; do
    [[ ! -L "$name" ]] || die "Unexpected link: $name. Use a separate workspace."
done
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
    if [[ -e env ]]; then
        [[ -x env/bin/python && -x env/bin/incfinder && -f .tutorial-ready && -f tutorial.sh ]] ||
            die 'Incomplete installation in env/. Keep it and prepare a new workspace.'
        [[ $(<.tutorial-ready) == "$version" ]] || die 'Version mismatch. Use a new workspace.'
        "$PWD/env/bin/python" -I "$pkg/tutorial.py" verify-setup "$lock" "$reuse"
        printf 'Reused verified env/. Next: source tutorial.sh\n'
        exit 0
    fi
    for file in tutorial.sh .tutorial-cache .tutorial-ready .tutorial-install.json run-records inputs output; do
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
    # Dependencies may use shared caches. Isolate the release itself so an older
    # build with the same Conda name, version and build string cannot win.
    mkdir "$PWD/env/.incfinder-pkgs"
    export CONDA_PKGS_DIRS="$PWD/env/.incfinder-pkgs" CONDA_ALWAYS_YES=true
    bash "$pkg/install.sh" --check
    bash "$pkg/install.sh"
    if (( reuse )); then
        ( set -C; printf '%s\n' "${cache[0]}" > .tutorial-cache )
    fi
    ( set -C; cat "$pkg/tutorial.sh" > tutorial.sh )
    mkdir run-records output
    "$PWD/env/bin/python" -I "$pkg/tutorial.py" record-setup "$lock" "$reuse"
    ( set -C; printf '%s\n' "$version" > .tutorial-ready )
    printf 'Ready: env/  tutorial.sh\n'
    exit 0
fi
[[ -f .tutorial-ready && $(<.tutorial-ready) == "$version" && -x env/bin/incfinder ]] ||
    die 'Run setup in a fresh directory first.'
cmp -s tutorial.sh "$pkg/tutorial.sh" || die 'Tutorial copy differs from the unpacked release.'
if [[ ${1:-} == verify-setup ]]; then
    exec "$PWD/env/bin/python" -I "$pkg/tutorial.py" verify-setup
fi
export PATH="$PWD/env/bin:$PATH" INCFINDER_MODEL_DIR="$PWD/models"
if [[ -f .tutorial-cache ]]; then
    IFS= read -r INCFINDER_MODEL_DIR < .tutorial-cache
    export HF_HUB_OFFLINE=1 INCFINDER_OFFLINE=1
fi
exec "$PWD/env/bin/python" -I "$pkg/tutorial.py" "$@"
