#!/usr/bin/env bash
# Install in an independent prefix. The development wheel is supplied with the review kit.
set -euo pipefail
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 2; }
usage() { printf '%s\n' 'bash install-incfinder.sh [--install-dir DIR] [--download-dir DIR] [--development]'; }
root="$HOME/IncFinder"
cache=""
development=0
while (($#)); do
  case "$1" in
    --install-dir|--download-dir)
      (($# >= 2)) && [[ -n "$2" && "$2" != --* ]] || fail "$1 requires a directory"
      if [[ "$1" == --install-dir ]]; then root="$2"; else cache="$2"; fi
      shift 2 ;;
    --development) development=1; shift ;;
    -h|--h|--help) usage; exit 0 ;;
    *) fail "Unknown option: $1" ;;
  esac
done
[[ "$(uname -sm)" == 'Linux x86_64' ]] || fail 'Linux x86_64 is required'
kit=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
conda_command="${CONDA_EXE:-conda}"
command -v "$conda_command" >/dev/null || fail 'Open a Conda-enabled shell first'
root=$(realpath -m -- "$root")
cache=$(realpath -m -- "${cache:-$root/downloads}")
suffix=8
engine=0.5.0rc2.post9
signed_sha=9262040a79030512decddbb0a72d7ee5e02f03555a025bfe8d8938a9554d9644
if ((development)); then
  suffix=15
  engine=0.5.0rc2.post16
  signed_sha=a96825e8a365712a1304185c5fca93f4d62c94c88c52c9d04377a69a17dbe6ad
fi
tag=v0.5.0rc2-linux.$suffix
expected="$engine"
if ((development)); then
  expected="$engine+cli.1"
  wheel="incfinder_ntv3_tsrf-$expected-py3-none-any.whl"
  read -r wheel_sha declared < "$kit/development.sha256"
  [[ "$wheel_sha" =~ ^[0-9a-f]{64}$ && "$declared" == "$wheel" ]] || fail 'Invalid development wheel receipt'
  (cd "$kit" && printf '%s  %s\n' "$wheel_sha" "$wheel" | sha256sum --check -)
fi
archive="incfinder-$engine-conda-linux-64.tar.gz"
release="https://github.com/chrisjack007/IncFinder_showcase/releases/download/$tag"
download="$cache/$tag"
mkdir -p -- "$download" "$root"
(
  cd -- "$download"
  flock -x 8
  for name in allowed_signers SHA256SUMS SHA256SUMS.sig release.json "$archive"; do
    if [[ ! -f "$name" ]]; then
      for attempt in 1 2 3; do
        printf 'Downloading %s (%s/3)\n' "$name" "$attempt"
        if curl --fail --location --silent --show-error --connect-timeout 12 --max-time 120 \
            --output "$name.part" "$release/$name"; then
          break
        fi
        [[ "$attempt" != 3 ]] || fail "Download interrupted: $name. Run the same command to retry."
        sleep 2
      done
      mv -- "$name.part" "$name"
    fi
  done
  printf '%s  %s\n' 25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b allowed_signers | sha256sum --check -
  ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release -s SHA256SUMS.sig <SHA256SUMS
  sha256sum --check SHA256SUMS
  printf '%s  %s\n' "$signed_sha" "$archive" | sha256sum --check -
) 8>"$download/.download.lock"
exec 9>"$root/.install.lock"
flock -x 9
prefix="$root/env"
if [[ -e "$prefix" || -L "$prefix" ]]; then
  fail "Environment already exists: $prefix. Activate it or use a new --install-dir."
fi
for item in sample.fasta sample.fastq; do
  [[ ! -e "$root/inputs/$item" && ! -L "$root/inputs/$item" ]] || fail "Input already exists: $root/inputs/$item"
done
stage=$(mktemp -d -- "$root/.install.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
tar -xzf "$download/$archive" -C "$stage"
bundle="$stage/incfinder-$engine"
"$conda_command" create --yes --prefix "$prefix" --file "$bundle/environments/linux-64.lock"
if ((development)); then
  "$prefix/bin/python" -m pip install --no-index --no-deps "$kit/$wheel"
else
  CONDA_ALWAYS_YES=true "$conda_command" run --no-capture-output --prefix "$prefix" bash "$bundle/install.sh"
fi
[[ "$("$prefix/bin/incfinder" version)" == "incfinder $expected" ]] || fail 'Installed engine version differs'
"$conda_command" env config vars set --prefix "$prefix" "INCFINDER_HOME=$root" "INCFINDER_MODEL_DIR=$root/models"
mkdir -p -- "$root/inputs"
for item in sample.fasta sample.fastq; do
  # Do not replace a user file if another program created it during installation.
  (set -C; cat -- "$bundle/examples/$item" > "$root/inputs/$item")
done
printf 'incfinder %s\n' "$expected"
printf 'conda activate %q\n' "$prefix"
printf 'Inputs: %s/inputs\nModels: %s/models\n' "$root" "$root"
