"""Render or check the version declarations needed by standalone Linux installers."""

import argparse
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
ENGINE = "NT_V3_650M_TSRF_SW/"


def synchronize(root, *, write=False):
    release = json.loads((root / "distribution/native_release.json").read_bytes())
    version = release["engine_version"]
    launcher_tag = release.get("launcher_tag", release["tag"])
    launcher_version = release.get("launcher_engine_version", version)
    declarations = {
        "launcher/incfinder-start": (
            (r"^tag=.*$", "tag=" + launcher_tag),
            (r"^version=.*$", "version=" + launcher_version),
            (r"^reference_sha=.*$", "reference_sha=" + release["reference_sha256"]),
            (r"^signers_sha=.*$", "signers_sha=" + release["allowed_signers_sha256"]),
            (r"^model_version=.*$", "model_version=" + release["model_version"]),
        ),
        ENGINE + "pyproject.toml": ((r'^version = "[^"]+"$', f'version = "{version}"'),),
        ENGINE + "ntv3_tsrf/__init__.py": (
            (r"""^__version__ = (['"])[^'"]+\1$""", f"__version__ = '{version}'"),
        ),
        ENGINE + "packaging/conda/meta.yaml": (
            (r'^  version: "[^"]+"$', f'  version: "{version}"'),
        ),
        ENGINE + "install.sh": ((r"^version=.*$", "version=" + version),),
    }
    stale = []
    for relative, fields in declarations.items():
        path = root / relative
        original = path.read_text(encoding="utf-8")
        result = original
        for pattern, value in fields:
            result, count = re.subn(pattern, lambda _: value, result, flags=re.MULTILINE)
            if count != 1:
                raise ValueError(
                    f"{relative}: expected one declaration matching {pattern!r}, found {count}"
                )
        if result != original:
            stale.append(relative)
            if write:
                path.write_bytes(result.encode("utf-8"))
    return stale


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update standalone declarations")
    options = parser.parse_args()
    changed = synchronize(ROOT, write=options.write)
    for name in changed:
        print(name)
    sys.exit(1 if changed and not options.write else 0)
