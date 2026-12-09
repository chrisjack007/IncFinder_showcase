"""Make the engine's own noarch Conda package reproducible before indexing it."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
import zipfile


def read_component(archive, name):
    import zstandard

    entries = {}
    with archive.open(name) as packed, zstandard.ZstdDecompressor().stream_reader(packed) as source:
        with tarfile.open(fileobj=source, mode="r|") as tar:
            for member in tar:
                if member.name in entries:
                    raise ValueError(f"Duplicate Conda member: {member.name}")
                payload = tar.extractfile(member).read() if member.isfile() else None
                entries[member.name] = (member, payload)
    return entries


def write_component(entries, *, metadata=False):
    import zstandard

    buffer = io.BytesIO()
    with zstandard.ZstdCompressor(level=19).stream_writer(buffer, closefd=False) as compressed:
        with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as tar:
            emitted = set()
            for name in sorted(entries):
                pending = []
                while name not in emitted:
                    if name not in entries or name in pending:
                        raise ValueError(f"Invalid Conda hardlink: {name}")
                    pending.append(name)
                    member, _ = entries[name]
                    if not member.islnk():
                        break
                    name = member.linkname
                for name in reversed(pending):
                    member, payload = entries[name]
                    if metadata and (member.isfile() or member.isdir()):
                        # Host umasks vary. Preserve executable metadata scripts and directory traversal.
                        member.mode = 0o755 if member.isdir() or member.mode & 0o100 else 0o644
                    member.mtime = member.uid = member.gid = 0
                    member.uname = member.gname = ""
                    member.pax_headers = {key: value for key, value in sorted(member.pax_headers.items())
                                          if key not in {"mtime", "atime", "ctime", "uid", "gid", "uname", "gname", "size"}}
                    if payload is not None:
                        member.size = len(payload)
                    tar.addfile(member, io.BytesIO(payload) if payload is not None else None)
                    emitted.add(name)
    return buffer.getvalue()


def json_bytes(data):
    return (json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def normalize_metadata(payload, info, version, epoch):
    index = json.loads(info["info/index.json"][1])
    link = json.loads(info["info/link.json"][1])["noarch"]
    if ((index["name"], index["version"], index["build"], index["subdir"])
            != ("incfinder", version, "py_0", "noarch") or link["type"] != "python"
            or "incfinder = ntv3_tsrf.cli:main" not in link["entry_points"]):
        raise ValueError("Package identity or noarch entry point differs")
    if "info/about.json" in info:
        member, data = info["info/about.json"]
        about = json.loads(data)
        # These fields describe the build machine. Keep the recipe's public about fields.
        for key in ("channels", "conda_build_version", "conda_version", "env_vars", "root_pkgs"):
            about.pop(key, None)
        info["info/about.json"] = (member, json_bytes(about))

    index["timestamp"] = epoch * 1000
    info["info/index.json"] = (info["info/index.json"][0], json_bytes(index))

    # Conda creates this console script in each target prefix. Its build-time
    # shebang fingerprint cannot describe the generated, installed script.
    record = f"site-packages/incfinder_ntv3_tsrf-{version}.dist-info/RECORD"
    member, original_record = payload[record]
    rows = list(csv.reader(io.StringIO(original_record.decode("utf-8"))))
    entry = "../../../bin/incfinder"
    if sum(row[0] == entry for row in rows) != 1:
        raise ValueError("Expected one Conda-generated entry point in pip RECORD")
    text = io.StringIO(newline="")
    writer = csv.writer(text, lineterminator="\n")
    writer.writerows(([entry, "", ""] if row[0] == entry else row) for row in rows)
    data = text.getvalue().encode("utf-8")
    payload[record] = (member, data)
    paths = json.loads(info["info/paths.json"][1])
    matches = [item for item in paths["paths"] if item["_path"] == record]
    if len(matches) != 1 or matches[0]["sha256"] != hashlib.sha256(original_record).hexdigest():
        raise ValueError("Conda paths.json does not identify the input pip RECORD")
    matches[0].update(sha256=hashlib.sha256(data).hexdigest(), size_in_bytes=len(data))
    info["info/paths.json"] = (info["info/paths.json"][0], json_bytes(paths))


def normalize(package, version, epoch):
    dist = f"incfinder-{version}-py_0"
    if package.name != dist + ".conda":
        raise ValueError(f"Expected the project's noarch package: {dist}.conda")
    pkg_name, info_name = f"pkg-{dist}.tar.zst", f"info-{dist}.tar.zst"
    with zipfile.ZipFile(package) as original:
        if sorted(original.namelist()) != sorted(("metadata.json", pkg_name, info_name)):
            raise ValueError("Unexpected Conda v2 package components")
        metadata = original.read("metadata.json")
        if json.loads(metadata).get("conda_pkg_format_version") != 2:
            raise ValueError("Expected Conda package format 2")
        payload = read_component(original, pkg_name)
        info = read_component(original, info_name)
    normalize_metadata(payload, info, version, epoch)

    with tempfile.TemporaryDirectory(dir=package.parent) as work:
        destination = Path(work) / package.name
        with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_STORED) as archive:
            for name, content in (("metadata.json", metadata), (pkg_name, write_component(payload)),
                                  (info_name, write_component(info, metadata=True))):
                item = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
                item.create_system = 3
                item.external_attr = 0o100644 << 16
                archive.writestr(item, content)
        os.replace(destination, package)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--epoch", type=int, required=True)
    args = parser.parse_args()
    normalize(args.package, args.version, args.epoch)
