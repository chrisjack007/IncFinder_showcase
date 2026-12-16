"""Render or check the version archive index and per-tag manifests."""
import argparse
import hashlib
import io
import tarfile
import tempfile
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
CURRENT = json.loads((ROOT / "distribution/native_release.json").read_bytes())["homepage_tag"]
SNAPSHOT = ROOT / "docs/archive/releases.json"
GUIDE_FILES = ("README.md", "README.zh-CN.md", "cli.md", "operating.en.md",
               "operating.zh-CN.md", "research.md")
STATUS = {"current": ("当前版本", "Current"), "archived": ("归档", "Archived")}


def load():
    data = json.loads(SNAPSHOT.read_bytes())
    tags = sorted(data, key=lambda tag: (tag != CURRENT, tag), reverse=False)
    return data, tags


def _guide_label(path):
    name = Path(path).name
    if name == "README.md":
        return "README (en)"
    if name == "README.zh-CN.md":
        return "README (zh-CN)"
    return name.removesuffix(".md").replace(".zh-CN", " (zh-CN)").replace(".en", " (en)")


def guide_links(tag, lang, entry=None):
    entry = entry if entry is not None else load()[0][tag]
    declared = entry.get("guides")
    if declared:
        files = declared.get("files") or []
        if declared.get("status") == "main":
            return [
                f"[{_guide_label(path)}](../../guides/{tag}/{Path(path).name})"
                for path in files
            ]
        if declared.get("status") in ("archive", "tag"):
            ref = declared["ref"]
            return [
                f"[{_guide_label(path)}](https://github.com/chrisjack007/IncFinder_showcase/blob/{ref}/{path})"
                for path in files
            ]
        return []
    directory = ROOT / "docs/guides" / tag
    links = []
    for name in GUIDE_FILES:
        if (directory / name).is_file():
            links.append(f"[{_guide_label(name)}](guides/{tag}/{name})")
    return links


def manifest(tag, entry, lang):
    current = tag == CURRENT
    code_ref = entry.get("code_ref", "archive/" + tag)
    zh = lang == "zh-CN"
    lines = [f"# {tag}（{'归档' if not current else '当前版本'}）" if zh else
             f"# {tag} ({'archived' if not current else 'current'})", ""]
    lines.append(f"- {'状态' if zh else 'Status'}: "
                 f"{STATUS['current' if current else 'archived'][0 if zh else 1]}")
    lines.append(f"- {'提交' if zh else 'Commit'}: `{entry['commit']}`")
    lines.append(f"- {'树' if zh else 'Tree'}: `{entry['tree']}`")
    if "html_url" in entry:
        release = entry["html_url"]
        channel = "prerelease" if entry.get("prerelease") else "release"
        lines.append(f"- {'发行' if zh else 'Release'}: [{tag}]({release}) ({channel}, "
                     f"{entry.get('published_at', '')[:10]})")
    else:
        lines.append(f"- {'发行' if zh else 'Release'}: "
                     f"{'未发布；标签被 GitHub immutability 占用' if zh else entry.get('note', 'not published')}")
    if current:
        lines.append(f"- {'代码' if zh else 'Code'}: "
                     f"[{tag}](https://github.com/chrisjack007/IncFinder_showcase/tree/{tag})")
    else:
        ref_label = ("代码快照" if zh else "Source snapshot") if "code_ref" in entry else ("归档分支" if zh else "Archive branch")
        lines.append(f"- {ref_label}: "
                     f"[{code_ref}](https://github.com/chrisjack007/IncFinder_showcase/tree/{code_ref})")
    assets = entry.get("assets") or []
    if assets:
        lines += ["", f"## {'附件' if zh else 'Assets'}", "",
                  f"| {'文件' if zh else 'File'} | {'字节' if zh else 'Bytes'} | SHA-256 |",
                  "|---|---:|---|"]
        for asset in assets:
            digest = (asset.get("digest") or "").removeprefix("sha256:")
            lines.append(f"| `{asset['name']}` | {asset['size']:,} | `{digest}` |")
    links = guide_links(tag, lang, entry)
    if links:
        lines += ["", f"## {'文档与教程' if zh else 'Docs and tutorials'}", "",
                  " · ".join(links)]
    note = (entry.get("guides") or {}).get("note")
    if note:
        lines += ["", note]
    lines += ["", f"[{'返回版本索引' if zh else 'Back to the version index'}](../../versions{'.zh-CN' if zh else ''}.md)", ""]
    return "\n".join(lines)


def index(lang):
    zh = lang == "zh-CN"
    data, tags = load()
    lines = ["# 版本与归档" if zh else "# Versions and archive", ""]
    current = data[CURRENT]
    lines += [
        ("当前版本是 **{tag}**（Conda 安装包），引擎 `{engine}`，冻结模型 `{model}`。".format(
            tag=CURRENT, engine=current.get("engine_version", "0.5.0rc2.post7"),
            model="0.5.0rc2")) if zh else
        ("The current version is **{tag}** (Conda installer), engine `{engine}`, frozen models `{model}`.".format(
            tag=CURRENT, engine=current.get("engine_version", "0.5.0rc2.post7"),
            model="0.5.0rc2")),
        "",
        ("早期软件版本的索引列出代码快照、原始 GitHub Release 的签名软件、以及原有 `docs/guides/<tag>/` 文档。旧路径保持不变，便于复现。" if zh else
         "Earlier software versions link to their source snapshots, the signed software in its original GitHub release, and the original `docs/guides/<tag>/` documentation. Old paths stay stable for reproduction."),
        "",
        f"| {'版本' if zh else 'Version'} | {'状态' if zh else 'Status'} | {'代码' if zh else 'Code'} | {'发行' if zh else 'Release'} | {'文档' if zh else 'Docs'} |",
        "|---|---|---|---|---|",
    ]
    if CURRENT == "v0.5.0rc2-linux.21":
        channel = f"https://chrisjack007.github.io/IncFinder_showcase/channels/{CURRENT}"
        links = " · ".join(f"[{lock}]({channel}/{lock})" for lock in ("linux-64.lock", "linux-64-py311.lock"))
        notes = ("维护者使用 `conda create` 和 `conda install` 核对显式环境锁与本版安装包。首次使用请按首页安装。"
                 if zh else "Maintainers use `conda create` and `conda install` to verify the explicit locks and package. For first use, follow the homepage.")
        lines[-2:-2] = [notes, "", links, ""]
    for tag in tags:
        entry = data[tag]
        code_ref = entry.get("code_ref", "archive/" + tag)
        current = tag == CURRENT
        status = STATUS["current" if current else "archived"][0 if zh else 1]
        code = (f"[{tag}](https://github.com/chrisjack007/IncFinder_showcase/tree/{tag})" if current
                else f"[{code_ref}](https://github.com/chrisjack007/IncFinder_showcase/tree/{code_ref})")
        release = (f"[release]({entry['html_url']})" if "html_url" in entry
                   else "—")
        docs = f"[manifest](archive/{tag}/MANIFEST.md)"
        lines.append(f"| `{tag}` | {status} | {code} | {release} | {docs} |")
    lines += ["", f"[{'归档说明' if zh else 'Archive policy'}](archive/README{'.zh-CN' if zh else ''}.md)", ""]
    return "\n".join(lines)


def archive_readme(lang):
    zh = lang == "zh-CN"
    if zh:
        return f"""# 归档说明

本目录以软件版本 tag 为单位保存版本清单。代码由索引定位到版本标签或归档分支，签名软件在原始 GitHub Release，文档与教程保留在 `docs/guides/<tag>/`。

- 当前版本：`{CURRENT}`，Conda 安装包。
- 归档版本：已签发的历史 Linux 版本、linux.5（未发布）、dist.1、installer.1/2、portable.1、provenance.1、rf-0.5.0rc2.1、v0.5.0rc2。
- 版本总表：[versions.md](../versions.md)。
- 每个版本的提交、树、附件大小和摘要：[releases.json](releases.json)。

早期版本的文档不再更新；修复和新功能只进入当前版本。历史 Release 的标签与附件保持不变。
"""
    return f"""# Archive policy

This directory keeps one manifest per software version tag. The index links to a release tag or archive branch, signed software stays in its original GitHub release, and documentation stays at `docs/guides/<tag>/`.

- Current version: `{CURRENT}`, Conda installer.
- Archived versions: earlier Linux releases, linux.5 (never published), dist.1, installer.1/2, portable.1, provenance.1, rf-0.5.0rc2.1 and v0.5.0rc2.
- Version index: [versions.md](../versions.md).
- Commits, trees, asset sizes and digests: [releases.json](releases.json).

Older documentation is frozen; fixes and new features only enter the current version. Historical release tags and assets stay untouched.
"""


def rendered():
    data, tags = load()
    files = {}
    for lang in ("en", "zh-CN"):
        suffix = ".zh-CN" if lang == "zh-CN" else ""
        files[ROOT / f"docs/versions{suffix}.md"] = index(lang)
        files[ROOT / f"docs/archive/README{suffix}.md"] = archive_readme(lang)
        for tag in tags:
            files[ROOT / f"docs/archive/{tag}/MANIFEST{suffix}.md"] = manifest(tag, data[tag], lang)
    return files


def stage_conda_channel(tag, bundle, destination):
    """Extract the signed channel and pin its engine in both explicit dependency locks."""
    entry = load()[0][tag]
    name = "incfinder-" + entry["engine_version"]
    archive_name = name + "-conda-linux-64.tar.gz"
    expected = next(a for a in entry["assets"] if a["name"] == archive_name)
    archive = bundle.read_bytes()
    outer = hashlib.sha256(archive).hexdigest()
    if bundle.name != archive_name or "sha256:" + outer != expected["digest"]:
        raise ValueError("Archive differs from the registered release")
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        members = {}
        for member in tar.getmembers():
            if member.name in members:
                raise ValueError("Repeated archive entry: " + member.name)
            members[member.name] = member

        def read(relative):
            member = members[name + "/" + relative]
            if not member.isfile():
                raise ValueError("Expected a regular installer file: " + relative)
            return tar.extractfile(member).read()

        files = {arch + "/repodata.json": read("dist/channel/" + arch + "/repodata.json")
                 for arch in ("linux-64", "noarch")}
        records = json.loads(files["noarch/repodata.json"])["packages.conda"]
        selected = [(filename, r) for filename, r in records.items()
                    if r["name"] == "incfinder" and r["version"] == entry["engine_version"]]
        if len(selected) != 1:
            raise ValueError("Expected one engine in signed repodata")
        filename, record = selected[0]
        if Path(filename).name != filename or filename != f"{name}-{record['build']}.conda":
            raise ValueError("Unexpected engine filename")
        path = "noarch/" + filename
        payload = read("dist/channel/" + path)
        if len(payload) != record["size"] or hashlib.sha256(payload).hexdigest() != record["sha256"]:
            raise ValueError("Engine differs from the signed channel index")
        files[path] = payload
        url = "https://chrisjack007.github.io/IncFinder_showcase/channels/" + tag + "/" + path
        for lock in ("linux-64.lock", "linux-64-py311.lock"):
            dependencies = read("environments/" + lock)
            if b"@EXPLICIT" not in dependencies.splitlines():
                raise ValueError("Expected an explicit signed dependency lock")
            files[lock] = dependencies.rstrip(b"\n") + b"\n" + (url + "#" + record["sha256"] + "\n").encode()
    receipt = {"tag": tag, "source_archive_sha256": outer, "commit": entry["commit"],
               "tree": entry["tree"], "engine_sha256": record["sha256"],
               "files": {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())}}
    files["channel-manifest.json"] = (json.dumps(receipt, indent=2) + "\n").encode()
    folder = destination / "channels"
    target = folder / tag
    folder.mkdir(parents=True, exist_ok=True)
    if target.exists():
        present = {p.relative_to(target).as_posix(): p.read_bytes() for p in target.rglob("*") if p.is_file()}
        if present != files:
            raise ValueError("Existing channel differs: " + str(target))
    else:
        with tempfile.TemporaryDirectory(dir=folder) as temporary:
            stage = Path(temporary) / tag
            for relative, data in files.items():
                dest = stage / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            stage.rename(target)
    print(f"{tag}: {len(files)} channel files, engine {record['sha256']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update the archive files")
    parser.add_argument("--check", action="store_true", help="verify the committed files")
    parser.add_argument('--stage-channel', type=Path, metavar='SIGNED_TARBALL')
    parser.add_argument('--output-dir', type=Path, help='Local Pages staging directory')
    parser.add_argument('--tag', default=CURRENT)
    options = parser.parse_args()
    if options.stage_channel or options.output_dir:
        if not (options.stage_channel and options.output_dir) or options.write or options.check:
            parser.error('use --stage-channel and --output-dir together as a separate action')
        stage_conda_channel(options.tag, options.stage_channel, options.output_dir)
        return 0
    files = rendered()
    if not options.write:
        stale = [str(path.relative_to(ROOT)) for path, text in files.items()
                 if not path.is_file() or path.read_text(encoding="utf-8") != text]
        for name in stale:
            print(name)
        return 1 if stale else 0
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
    print(f"wrote {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
