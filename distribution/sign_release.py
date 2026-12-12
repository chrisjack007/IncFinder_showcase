"""Sign or verify the SHA-256 manifest for one native Linux release directory."""
import argparse
from pathlib import Path
import subprocess
import tempfile
import shutil
import json
from build_native import ROOT, SIGNER_SHA, TAG, VERSION, sha


def verify_files(directory, tag=TAG, version=VERSION):
    core = {"allowed_signers", "release.json", f"incfinder-{version}-conda-linux-64.tar.gz"}
    native = {"incfinder-start", f"incfinder-{version}-linux-x86_64.tar.gz"}
    lines = (directory / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    fields = [row.split("  ", 1) for row in lines]
    names = {row[1] for row in fields if len(row) == 2}
    if (len(fields) != len(names) or names not in (core, core | native)
            or any(len(row) != 2 for row in fields)):
        raise ValueError("Release manifest members differ.")
    for wanted, name in fields:
        path = directory / name
        if path.is_symlink() or not path.is_file() or sha(path) != wanted:
            raise ValueError(f"Release checksum mismatch: {name}")
    manifest = json.loads((directory / "release.json").read_bytes())
    if manifest["tag"] != tag or manifest["version"] != version or sha(directory / "allowed_signers") != SIGNER_SHA:
        raise ValueError("Signed identity or release signer differs.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--key", type=Path, help="Registered signing identity or public key backed by the agent; omit to verify only")
    mode.add_argument("--verify-release", nargs=2, metavar=("TAG", "ENGINE_VERSION"),
                      help="Verify against the identity read from the published tag's commit")
    parser.add_argument("--repeatability", type=Path, help="Complete exact double-run evidence for new signatures")
    args = parser.parse_args()
    directory = args.directory.resolve()
    tag, version = args.verify_release or (TAG, VERSION)
    verify_files(directory, tag, version)
    sums = directory / "SHA256SUMS"
    signature = directory / "SHA256SUMS.sig"
    def verify(path):
        with sums.open("rb") as source:
            subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(ROOT / "launcher/trust/allowed_signers"),
                            "-I", "incfinder-release", "-n", "incfinder-release", "-s", str(path)],
                           stdin=source, check=True)

    if args.key and not signature.exists():
        if not args.repeatability:
            parser.error("Signing a new build requires --repeatability DIRECTORY")
        from repeatability import verify_receipt

        verify_receipt(args.repeatability, directory / f"incfinder-{version}-conda-linux-64.tar.gz")
        with tempfile.TemporaryDirectory(dir=directory) as tmp:
            signing_input = Path(tmp) / "SHA256SUMS"
            shutil.copyfile(sums, signing_input)
            subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(args.key), "-n", "incfinder-release",
                            str(signing_input)], check=True)
            result = Path(tmp) / "SHA256SUMS.sig"
            verify(result)
            result.replace(signature)
    else:
        verify(signature)


if __name__ == "__main__":
    main()
