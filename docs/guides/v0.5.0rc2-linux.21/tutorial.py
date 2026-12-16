"""Set up and verify a workspace. All predictions use the native executable."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

PKG = Path(__file__).resolve().parent
RELEASE = PKG.parent
VERSION = "0.5.0rc2.post22"
TAG = "v0.5.0rc2-linux.21"
INPUT = Path("inputs/02_lengths.fasta")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(file):
    return json.loads(file.read_bytes())


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def metadata():
    public = RELEASE / "release.json"
    candidate = RELEASE / "unsigned-candidate.json"
    require(public.is_file() != candidate.is_file(), "Expected one release metadata file.")
    path = public if public.is_file() else candidate
    info = read(path)
    require(info["tag"] == TAG and info["version"] == VERSION, "Wrong release.")
    if path == candidate:
        require(info["signed"] is False, "Invalid candidate metadata.")
    return path, info


def identity(quiet=False):
    path, info = metadata()
    archive = RELEASE / f"incfinder-{VERSION}-conda-linux-64.tar.gz"
    sha = digest(archive)
    package = PKG / f"dist/channel/noarch/incfinder-{VERSION}-py_0.conda"
    records = [read(file) for file in (Path(sys.prefix) / "conda-meta").glob("incfinder-*.json")]
    engine, = [record for record in records if record["name"] == "incfinder"]
    require(engine["version"] == VERSION and engine["sha256"] == digest(package)
            == info["installed_conda_sha256"], "Installed package differs from metadata.")
    if path.name == "unsigned-candidate.json":
        require(sha == info["archive"], "Candidate archive mismatch.")
        if not quiet:
            print("Unsigned candidate", info["source_sha"])
    else:
        require(f"{sha}  {archive.name}" in (RELEASE / "SHA256SUMS").read_text().splitlines(),
                "Archive differs from the verified checksum list.")
    if not quiet:
        print("Archive SHA-256", sha)
        print("Installed", VERSION, engine["sha256"])
        from ntv3_tsrf.identity import current, describe

        print(describe(current()))
    return sha


def workspace_identity(lock, reuse, *, restore=False):
    from ntv3_tsrf.common import verify_package

    root = Path.cwd()
    require(sys.prefix == str(root / "env") and sys.version_info[:2] in ((3, 11), (3, 12)),
            "Wrong workspace environment. Return to the prepared IncFinder directory.")
    expected = "linux-64-py311.lock" if sys.version_info.minor == 11 else "linux-64.lock"
    require(lock == expected, "Python or dependency lock mismatch. Use the original setup options.")
    require(Path("run-records").is_dir() and Path("output").is_dir(), "Incomplete workspace.")
    require(restore or Path("tutorial.sh").read_bytes() == (PKG / "tutorial.sh").read_bytes(),
            "Workspace launcher mismatch. Check the original archive.")
    deps = PKG / "environments" / lock
    records = [read(path) for path in (root / "env/conda-meta").glob("*.json")]
    actual = {item["fn"]: item["sha256"] for item in records if item["name"] != "incfinder"}
    locked = dict(line.rsplit("/", 1)[1].split("#") for line in deps.read_text().splitlines()
                  if line.startswith("https://"))
    require(actual == locked and locked, "Installed dependencies differ from the lock.")
    marker = Path(".tutorial-cache")
    require(reuse in ("0", "1") and marker.exists() == (reuse == "1"),
            "Cache mode differs. Use the original setup options.")
    cache = None
    if marker.exists():
        paths = Path("cache-paths.txt")
        require(not paths.is_symlink(), "Unexpected cache-paths.txt link")
        cache = paths.read_text().splitlines()
        require(len(cache) == 2 and marker.read_text().splitlines() == cache[:1]
                and all(Path(p).is_absolute() and Path(p).is_dir() for p in cache),
                "Cache location changed. Check cache-paths.txt.")
    verify_package()
    return {"archive": identity(quiet=True), "lock": lock, "lock_sha256": digest(deps),
            "python": sys.version.split()[0], "cache": cache, "root": str(root),
            "launcher": digest(PKG / "tutorial.sh"), "helper": digest(PKG / "tutorial.py"),
            "input": digest(example_input()), "entry": digest(root / "env/bin/incfinder")}


def example_input():
    return PKG / "docs/guides" / TAG / "examples/tutorial" / INPUT.name


def verify_setup(*options, restore=False):
    info = read(Path(".tutorial-install.json"))
    if not options:
        options = (info["lock"], "1" if info["cache"] is not None else "0")
    require(len(options) == 2 and info == workspace_identity(*options, restore=restore),
            "Installation identity mismatch. Keep this workspace and start in another directory.")


def record_setup(lock, reuse):
    info = workspace_identity(lock, reuse)
    guides = PKG / "docs/guides" / TAG
    sources = [example_input(), PKG / "examples/sample.fasta", *(guides / "configs").glob("thresholds_*.json")]
    for source in sources:
        target = (Path("configs") if source.suffix == ".json" else INPUT.parent) / source.name
        if target.is_symlink() or target.exists():
            print("Kept existing:", target)
            continue
        with target.open("xb") as stream:
            stream.write(source.read_bytes())
        print("Prepared:", target)
    with Path(".tutorial-install.json").open("x", encoding="utf-8") as stream:
        json.dump(info, stream, indent=2)
        stream.write("\n")


def invoke(*arguments, capture_progress=False):
    command = [sys.executable, "-I", "-m", "ntv3_tsrf.maintenance", *map(str, arguments)]
    result = subprocess.run(command, stdout=subprocess.PIPE, text=True,
                            stderr=subprocess.PIPE if capture_progress else None)
    if result.returncode:
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        print("Exit", result.returncode, file=sys.stderr)
        raise SystemExit(result.returncode)
    return json.loads(result.stdout)


def display_size(count):
    require(type(count) is int and count >= 0, "Invalid byte count.")
    for scale, unit in ((10**9, "GB"), (10**6, "MB"), (10**3, "kB")):
        if count >= scale:
            return f"{count / scale:.2f} {unit}"
    return f"{count} B"


def check(*, download=False):
    import torch

    require(torch.cuda.is_available(), "CUDA unavailable. Check the GPU allocation first.")
    gpu = torch.cuda.get_device_name(0)
    if sys.stderr.isatty():
        print("Verifying model files. This can take several minutes…", file=sys.stderr, flush=True)
    directory = Path(os.environ["INCFINDER_MODEL_DIR"])
    cached = Path(".tutorial-cache").exists() or not download
    flags = [] if cached else ["--download-rf", "--download-ntv3"]
    if not cached:
        directory = Path("models")
    else:
        require(directory.is_dir(), "Missing preverified cache.")
        verified = invoke("models", "verify", "--model-dir", directory)
        require(verified["status"] == "PASS", "Cache is incomplete. Stop before installation.")
    # Keep first-download progress live. A preverified cache must not download anything.
    report = invoke("models", "install", "--model-dir", directory, *flags,
                    capture_progress=cached)
    transfer = report["transfer_summary"]
    require(report["status"] == "PASS" and report["models"]["status"] == "PASS",
            "Model integrity check failed.")
    require(not cached or transfer["downloaded_bytes"] == 0, "Unexpected download.")
    downloaded = display_size(transfer["downloaded_bytes"])
    reused = display_size(transfer["verified_model_reused_bytes"])
    status = invoke("doctor", "--model-dir", directory)
    require(status["status"] == "PASS", "Self-check failed.")

    now = datetime.now(timezone.utc)
    receipt = Path("run-records") / f"self-check-{now:%Y%m%dT%H%M%S%fZ}.json"
    record = {
        "checked_at": now.isoformat(), "version": VERSION, "gpu": gpu,
        "model_manifest_sha256": report["models"]["manifest_sha256"],
        "transfer_summary": transfer, "model_integrity": report["models"]["status"],
        "self_check": status["status"],
    }
    with receipt.open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")

    print("GPU:", gpu)
    print("Downloaded:", downloaded)
    print("Reused:", reused)
    print("Model integrity:", record["model_integrity"])
    print("IncFinder self-check:", record["self_check"])


def restore_launcher():
    """Recreate only the local launcher and retain the user's previous file."""
    verify_setup(restore=True)
    target = Path("tutorial.sh")
    source = PKG / "tutorial.sh"
    if target.exists():
        require(target.is_file() and not target.is_symlink(), "Unsafe launcher path.")
        if digest(source) == digest(target):
            print("Launcher already matches this release.")
            return
        backup = Path(f"tutorial.sh.{digest(target)}.bak")
        with backup.open("xb") as stream:
            stream.write(target.read_bytes())
        print("Saved:", backup)
    staging = Path(".tutorial-restoring")
    with staging.open("xb") as stream:
        stream.write(source.read_bytes())
    staging.replace(target)
    verify_setup()
    print("Launcher restored. Next: source ./tutorial.sh")


def main():
    command, *options = sys.argv[1:] or [""]
    if command == "record-setup":
        return record_setup(*options)
    if command == "verify-setup":
        return verify_setup(*options)
    if command == "update" and not options:
        return restore_launcher()
    verify_setup()
    if command in ("models", "check") and not options:
        return check(download=command == "models")
    if command == "identity" and not options:
        return identity()
    raise ValueError("Use bash tutorial.sh --help.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (ValueError, OSError, KeyError, RuntimeError, StopIteration, TypeError) as error:
        print("ERROR:", error, file=sys.stderr)
        sys.exit(2)
