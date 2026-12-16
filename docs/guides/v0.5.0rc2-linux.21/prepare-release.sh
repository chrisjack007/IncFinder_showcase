#!/usr/bin/env bash
# After publication, fetch the signed linux.21 bundle or check an environment against it.
set -euo pipefail
umask 077

die() { printf 'ERROR: %s\n' "$*" >&2; exit 2; }
usage() {
  cat <<'HELP'
Usage: bash prepare-release.sh --output DIR [--verify-env PREFIX]
  --output DIR         Fetch and verify the published release in a new directory.
  --verify-env PREFIX  Check an installed environment against the existing verified DIR.
  -h, --h, --help      Print help without downloading or installing files.
HELP
}
destination=""
prefix=""
while (($#)); do
  case "$1" in
    --output|--verify-env)
      (($# >= 2)) && [[ -n "$2" && "$2" != --* ]] || die "Missing path after $1"
      if [[ "$1" == --output ]]; then destination="$2"; else prefix="$2"; fi
      shift 2 ;;
    --help|--h|-h) usage; exit 0 ;;
    *) die "Unknown argument $1" ;;
  esac
done
[[ -n "$destination" ]] || { usage >&2; exit 2; }

tag=v0.5.0rc2-linux.21
engine=0.5.0rc2.post22
archive="incfinder-$engine-conda-linux-64.tar.gz"
if [[ -n "$prefix" ]]; then
  [[ -x "$prefix/bin/python" && -f "$destination/release.json" ]] || die "Select an installed prefix and a verified release directory."
  "$prefix/bin/python" -I - "$prefix" "$destination/release.json" "$tag" "$engine" <<'PY'
import json
import sys
from pathlib import Path
from shutil import which

prefix, manifest = map(Path, sys.argv[1:3])
tag, version = sys.argv[3:]
if Path(sys.prefix).resolve() != prefix.resolve() or Path(which("incfinder") or ".").resolve().parent.parent != prefix.resolve():
    raise SystemExit("Activate the requested prefix before checking it.")
release = json.loads(manifest.read_bytes())
records = [json.loads(p.read_bytes()) for p in (prefix / "conda-meta").glob("incfinder-*.json")]
engines = [r for r in records if r["name"] == "incfinder"]
if len(engines) != 1 or release["tag"] != tag or release["version"] != version:
    raise SystemExit("Unexpected installed engine or release.")
record = engines[0]
if record["version"] != version or record["sha256"] != release["installed_conda_sha256"]:
    raise SystemExit("Installed engine differs from the signed release.")
print("Verified installed engine:", version, record["sha256"])
PY
  exit 0
fi

[[ ! -e "$destination" && ! -L "$destination" ]] || die "Output already exists: $destination"
destination=$(realpath -m -- "$destination")
parent=$(dirname -- "$destination")
mkdir -p -- "$parent"
stage="$destination.$tag.partial"
if [[ -e "$stage" || -L "$stage" ]]; then
  [[ -d "$stage" && ! -L "$stage" && -O "$stage" && $(stat -c %a "$stage") == 700 ]] ||
    die 'Use a private download directory with a different output name.'
else
  mkdir -m 700 -- "$stage"
fi
exec 9< "$stage"
flock -n 9 || die 'Another transfer is active.'
base="https://github.com/chrisjack007/IncFinder_showcase/releases/download/$tag"
(
  cd -- "$stage"
  for asset in allowed_signers SHA256SUMS SHA256SUMS.sig release.json "$archive"; do
    [[ ! -L "$asset" && ! -e "$asset" || -f "$asset" && ! -L "$asset" && $(stat -c %h "$asset") == 1 ]] ||
        die "Unsafe download target $asset"
    if [[ -f "$asset" ]]; then
        printf 'Saved %s (%s B). Verification still required.\n' "$asset" "$(stat -c %s "$asset")"
        continue
    fi
    part="$asset.part"
    [[ ! -L "$part" && ! -e "$part" || -f "$part" && ! -L "$part" && $(stat -c %h "$part") == 1 ]] ||
        die "Unsafe partial file $part"
    offset=0
    if [[ -f "$part" ]]; then offset=$(stat -c %s "$part"); fi
    printf 'Downloading %s. Resume offset: %s B. Total, received and current speed follow.\n' "$asset" "$offset"
    curl --fail --location --show-error --retry 3 --continue-at - \
      --write-out 'New %{size_download} B. Average %{speed_download} B/s.\n' \
      --output "$part" "$base/$asset" ||
        die "Transfer interrupted. Retry for resume. If ranges are unsupported, keep $stage and select a fresh output."
    mv -Tn -- "$part" "$asset"
  done
  printf '%s  %s\n' 25ad764a353930a61b951e12bf431d9a01e7a36a9136acf3331df360e0a47f4b allowed_signers | sha256sum --check -
  ssh-keygen -Y verify -f allowed_signers -I incfinder-release -n incfinder-release \
    -s SHA256SUMS.sig < SHA256SUMS
  python3 -I - "$tag" "$engine" "$archive" <<'PY'
import json
import re
import sys
from pathlib import Path

tag, engine, archive = sys.argv[1:]
lines = Path("SHA256SUMS").read_text().splitlines()
names = [m[1] for line in lines if (m := re.fullmatch(r"[0-9a-f]{64}  (.+)", line))]
if len(lines) != 3 or sorted(names) != sorted(["allowed_signers", "release.json", archive]):
    raise SystemExit("The signed checksum list does not cover the three expected assets.")
release = json.loads(Path("release.json").read_bytes())
if [release["tag"], release["version"]] != [tag, engine]:
    raise SystemExit("Signed release identity differs from the requested version.")
PY
  sha256sum --strict --check SHA256SUMS || die "Integrity mismatch. Keep $stage and select a fresh output."
  [[ ! -e "incfinder-$engine" && ! -L "incfinder-$engine" ]] || die 'Previous unpack incomplete. Select a fresh output.'
  tar -xzf "$archive"
  for member in tutorial.sh tutorial.py "docs/guides/$tag/01_原生命令.md"; do
    test -f "incfinder-$engine/$member" || die "Missing member: $member"
  done
)
mv -Tn -- "$stage" "$destination"
[[ ! -d "$stage" ]] || die "Output was created by another process: $destination"
printf 'Release directory: %s\n' "$destination"
