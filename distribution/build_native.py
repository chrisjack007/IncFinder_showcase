"""Build the native Linux distribution from a prepared, isolated Conda prefix."""
import argparse
from copy import copy
import hashlib
import gzip
import io
import json
from pathlib import Path
import platform
import posixpath
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "NT_V3_650M_TSRF_SW"
RELEASE = json.loads((ROOT / "distribution/native_release.json").read_bytes())
VERSION = RELEASE["engine_version"]
TAG = RELEASE["tag"]
REFERENCE_SHA = RELEASE["reference_sha256"]
SIGNER_SHA = RELEASE["allowed_signers_sha256"]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run(args, **options):
    return subprocess.run([str(arg) for arg in args], check=True, **options)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def inspect_runtime(archive, owned_files, private_prefixes=()):
    """Check file identities and provenance by member name without reading credential content."""
    required = {"bin/python", "bin/conda-unpack", "bin/incfinder", "bin/hf",
                "share/incfinder-launcher/sample.fasta", "share/incfinder-launcher/verify_example.py",
                "share/incfinder-launcher/example-reference.json",
                "share/incfinder-launcher/licenses/IncFinder-LICENSE",
                "share/incfinder-launcher/licenses/conda-packages.json",
                "share/incfinder-launcher/README.md", "share/incfinder-launcher/README.zh-CN.md",
                "share/incfinder-launcher/tools/prepare_inc_fragments.py",
                "share/incfinder-launcher/tools/aggregate_inc_scores.py"}
    guide_prefix = f"share/incfinder-launcher/docs/guides/{TAG}"
    required.update(f"{guide_prefix}/{name}" for name in
                    ("README.md", "README.zh-CN.md", "research.md", "cli.md", "operating.en.md", "operating.zh-CN.md",
                     "batch_predict.py", "examples/own-reads.fastq"))
    required.update(f"share/incfinder-launcher/docs/PACKAGE-TABLES.{lang}.md" for lang in ("en", "zh-CN"))
    top, installed, third_party, found = set(), 0, 0, set()
    with tarfile.open(archive, "r|gz") as stream:
        for member in stream:
            name = member.name.removeprefix("./").rstrip("/")
            if not name:
                continue
            path = Path(name)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Unsafe archive path: {name}")
            parts = {part.lower() for part in path.parts}
            if (path.parts[0] in {"home", "root", "tmp", ".config", ".cache", "data"}
                    or name == "etc/aau_token"
                    or {".ssh", ".aws", ".gnupg", ".netrc", ".pypirc"} & parts
                    or (".cache" in parts and "huggingface" in parts)
                    or path.name in {"stage1.joblib", "stage2.joblib", "model.safetensors"}
                    or (path.name.startswith("stage2.joblib.part-") and member.size > 0)):
                raise ValueError(f"Unexpected account or model payload member: {name}")
            if name.startswith("conda-meta/") and member.isfile() and path.name != "history" and path.suffix != ".json":
                raise ValueError(f"Unexpected Conda transaction metadata: {name}")
            if member.isfile() and (name == "bin/conda-unpack" or name.startswith("conda-meta/")):
                with stream.extractfile(member) as source:
                    data = source.read()
                if any(prefix in data for prefix in private_prefixes) or b"file://" in data:
                    raise ValueError(f"Build-machine path in portable metadata: {name}")
            top.add(path.parts[0])
            if name in required:
                found.add(name)
            if member.isdir():
                continue
            if name in owned_files or name.startswith("share/incfinder-launcher/"):
                installed += 1
                if path.suffix.lower() in {".bat", ".cmd", ".ps1"} or path.name == "Dockerfile":
                    raise ValueError(f"Unexpected application platform entry: {name}")
            else:
                third_party += 1
    if found != required:
        raise ValueError(f"Native runtime members missing: {sorted(required - found)}")
    return {"top_level": sorted(top), "checked_required_members": sorted(found),
            "project_members": installed, "other_runtime_members": third_party,
            "credential_or_model_payload_paths_detected": False,
            "project_non_linux_entry_points_detected": False,
            "local_conda_identifier_present": False, "build_paths_in_runtime_metadata": False}


def write_resources(resources, meta, reference):
    resources.mkdir(parents=True, exist_ok=True)
    (resources / "tools").mkdir(exist_ok=True)
    for name, source in [
        ("sample.fasta", ENGINE / "examples/sample.fasta"),
        ("example-reference.json", reference),
        ("verify_example.py", ROOT / "launcher/verify_example.py"),
        ("tools/prepare_inc_fragments.py", ROOT / "distribution/prepare_inc_fragments.py"),
        ("tools/aggregate_inc_scores.py", ROOT / "distribution/aggregate_inc_scores.py"),
    ]:
        shutil.copyfile(source, resources / name)
    (resources / "docs").mkdir(exist_ok=True)
    for name in ("README.md", "README.zh-CN.md", "docs/PACKAGE-TABLES.en.md", "docs/PACKAGE-TABLES.zh-CN.md"):
        shutil.copyfile(ROOT / name, resources / name)
    guides = Path("docs/guides") / TAG
    shutil.copytree(ROOT / guides, resources / guides, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    practice = resources / guides / "examples/own-reads.fastq"
    if sha(practice) != RELEASE["practice_fastq_sha256"]:
        raise ValueError("Bundled practice FASTQ differs from the fixed input.")
    licenses = resources / "licenses"
    licenses.mkdir(exist_ok=True)
    shutil.copyfile(ENGINE / "LICENSE", licenses / "IncFinder-LICENSE")
    for package in meta:
        source = Path(package["link"]["source"]) / "info/licenses"
        if source.is_dir():
            shutil.copytree(source, licenses / package["name"], dirs_exist_ok=True)
    license_index = [{"name": d["name"], "version": d["version"], "build": d["build"],
                      "license": d.get("license"), "sha256": d.get("sha256")} for d in meta]
    (licenses / "conda-packages.json").write_text(
        json.dumps(sorted(license_index, key=lambda row: row["name"]), indent=2) + "\n", encoding="utf-8")



def public_record(record, sources):
    # Conda can inventory the installed files without the builder's installation transaction.
    local_fields = {"extracted_package_dir", "package_tarball_full_path", "link", "requested_spec", "channel", "url"}
    public = {key: value for key, value in record.items() if key not in local_fields}
    if "paths_data" in public:
        paths = public["paths_data"]
        # Relocation invalidates hashes of files after prefix substitution.
        # Keep the source package hashes and every other file inventory field.
        public["paths_data"] = {**paths, "paths": [
            {field: value for field, value in entry.items() if field != "sha256_in_prefix"}
            for entry in paths["paths"]
        ]}
    if record["name"] != "incfinder":
        url = sources[record["fn"]]
        if record["sha256"] != url.fragment:
            raise ValueError(f"Conda lock mismatch for {record['fn']}")
        public["url"] = url._replace(fragment="").geturl()
        public["channel"] = public["url"].rsplit("/", 1)[0]
    return (json.dumps(public, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_portable_tar(raw, native):
    """Preserve runtime bytes, modes and links while making tar headers reproducible."""
    with tarfile.open(raw, "r:") as source:
        members = {}
        for member in source:
            name = posixpath.normpath(member.name)
            if name in members and not (member.isdir() and members[name].isdir()):
                raise ValueError(f"Duplicate runtime member: {name}")
            members[name] = member
        with native.open("wb") as output:
            with gzip.GzipFile(filename="", fileobj=output, mode="wb", compresslevel=3, mtime=0) as packed:
                with tarfile.open(fileobj=packed, mode="w|", format=tarfile.PAX_FORMAT) as archive:
                    emitted = set()
                    for name in sorted(members):
                        # Tar hardlinks refer to members already emitted. Preserve link
                        # topology even when bytewise name order puts the alias first.
                        pending = []
                        current = name
                        while current not in emitted:
                            if current in pending or current not in members:
                                raise ValueError(f"Unresolvable runtime hardlink: {name}")
                            pending.append(current)
                            member = members[current]
                            if not member.islnk():
                                break
                            current = posixpath.normpath(member.linkname)
                        for current in reversed(pending):
                            member = copy(members[current])
                            member.uid = member.gid = member.mtime = 0
                            member.uname = member.gname = ""
                            member.pax_headers = {k: v for k, v in sorted(member.pax_headers.items())
                                                  if k not in {"mtime", "atime", "ctime", "uid", "gid", "uname", "gname"}}
                            if member.isfile():
                                with source.extractfile(members[current]) as data:
                                    archive.addfile(member, data)
                            else:
                                archive.addfile(member)
                            emitted.add(current)


def pack_runtime(conda_pack, prefix, native, resources, meta, sources):
    # Exclude the machine-local Conda identifier by name before conda-pack sees its data.
    raw = resources.parent / "runtime.tar"
    # Recreate portable metadata from the lock. Local transaction files can record the build prefix in conda-unpack.
    excluded = ["etc/aau_token", "conda-meta/*",
                "*/__pycache__/*.pyc", "share/incfinder-launcher/*"]
    options = [item for pattern in excluded for item in ("--exclude", pattern)]
    run([conda_pack, "-p", prefix, "-o", raw, "--format", "tar", *options])
    with tarfile.open(raw, "a") as archive:
        archive.add(resources, arcname="share/incfinder-launcher")
        archive.addfile(tarfile.TarInfo("conda-meta/history"))
        for record in sorted(meta, key=lambda row: row["name"]):
            data = public_record(record, sources)
            name = f"{record['name']}-{record['version']}-{record['build']}.json"
            member = tarfile.TarInfo("conda-meta/" + name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    write_portable_tar(raw, native)


def build(args):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("The packed runtime must be built on Linux x86-64.")
    if args.commit != git("rev-parse", "HEAD") or git("status", "--porcelain"):
        raise ValueError("Use an exact, clean candidate checkout.")
    prefix, bundle, target = (p.resolve() for p in (args.prefix, args.conda_bundle, args.output))
    if target.exists() or target.is_relative_to(ROOT) or prefix.is_relative_to(ROOT):
        raise ValueError("Use a new external output directory and an isolated external prefix.")
    conda_name = f"incfinder-{VERSION}-conda-linux-64.tar.gz"
    if bundle.name != conda_name:
        raise ValueError(f"Expected {conda_name}")
    run([sys.executable, "-B", ROOT / "distribution/pages.py", "--check"])
    python = prefix / "bin/python"
    actual = subprocess.check_output([python, "-I", "-B", "-m", "incfinder", "version"], text=True).strip()
    if actual != f"incfinder {VERSION}":
        raise ValueError(f"Unexpected installed CLI version: {actual}")
    meta = [json.loads(p.read_bytes()) for p in (prefix / "conda-meta").glob("*.json")]
    lock = ENGINE / "environments/linux-64.lock"
    urls = [urlsplit(line) for line in lock.read_text().splitlines() if line.startswith("https://")]
    expected = {Path(url.path).name: url.fragment for url in urls}
    installed = {d["fn"]: d["sha256"] for d in meta if d["name"] != "incfinder"}
    if sha(lock) != RELEASE["linux_lock_sha256"]:
        raise ValueError("The Linux runtime lock differs from the candidate release manifest.")
    if not expected or len(expected) != len(urls) or expected != installed:
        raise ValueError("The installed runtime dependencies differ from the Linux explicit lock.")
    own = [p for p in meta if p["name"] == "incfinder"]
    if len(own) != 1 or own[0]["version"] != VERSION:
        raise ValueError("The isolated prefix must contain the candidate .conda package.")
    shipped = f"incfinder-{VERSION}/dist/channel/noarch/incfinder-{VERSION}-py_0.conda"
    with tarfile.open(bundle, "r:gz") as tar:
        member = tar.getmember(shipped)
        with tar.extractfile(member) as stream:
            packaged = hashlib.file_digest(stream, "sha256").hexdigest()
    if own[0].get("sha256") != packaged:
        raise ValueError("The package installed in the runtime differs from the Conda release.")
    signer = ROOT / "launcher/trust/allowed_signers"
    reference = ENGINE / "examples/expected_outputs/raw_cpu.json"
    if sha(signer) != SIGNER_SHA or sha(reference) != REFERENCE_SHA:
        raise ValueError("The signer or frozen scientific reference differs.")
    signed = ROOT / "launcher/trust/rc2-SHA256SUMS"
    with signed.open("rb") as source:
        run(["ssh-keygen", "-Y", "verify", "-f", signer, "-I", "incfinder-release",
             "-n", "incfinder-release", "-s", Path(str(signed) + ".sig")], stdin=source)
    if f"{REFERENCE_SHA}  example-reference.json" not in signed.read_text().splitlines():
        raise ValueError("Missing signed scientific reference.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".incfinder-build-", dir=target.parent) as staging:
        out = Path(staging) / "release"
        out.mkdir()
        if not getattr(args, "conda_only", False):
            native = out / f"incfinder-{VERSION}-linux-x86_64.tar.gz"
            resources = Path(staging) / "reader-resources"
            write_resources(resources, meta, reference)
            sources = {Path(url.path).name: url for url in urls}
            pack_runtime(args.conda_pack, prefix, native, resources, meta, sources)
            shutil.copyfile(ROOT / "launcher/incfinder-start", out / "incfinder-start")
            (out / "incfinder-start").chmod(0o755)
        shutil.copyfile(signer, out / "allowed_signers")
        shutil.copyfile(bundle, out / conda_name)
        manifest = {
            "tag": TAG, "version": VERSION, "model_version": RELEASE["model_version"],
            "platform": "linux-x86_64", "commit": args.commit,
            "tree": git("rev-parse", "HEAD^{tree}"), "reference_sha256": REFERENCE_SHA,
            "linux_lock_sha256": sha(lock), "verified_runtime_dependencies": len(installed),
            "installed_conda_sha256": packaged, "installed_conda_source": {"asset": conda_name, "member": shipped},
            "archive_review": ({"status": "NOT_BUILT", "reason": "conda-only release"}
                               if getattr(args, "conda_only", False) else
                               inspect_runtime(native, set(own[0]["files"]), (bytes(prefix), bytes(ROOT)))),
            "packages": sorted([{"name": d["name"], "version": d["version"], "build": d["build"]}
                                for d in meta], key=lambda d: d["name"]),
        }
        (out / "release.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        manifest_lines = [f"{sha(p)}  {p.name}" for p in sorted(out.iterdir())]
        (out / "SHA256SUMS").write_text("\n".join(manifest_lines) + "\n", encoding="ascii")
        out.rename(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--conda-bundle", type=Path, required=True)
    parser.add_argument("--prefix", type=Path, required=True, help="New isolated prefix containing the candidate .conda package")
    parser.add_argument("--conda-pack", default="conda-pack")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--conda-only", action="store_true",
                        help="Write the core Conda release identity and checksums without packing the native runtime")
    build(parser.parse_args())
