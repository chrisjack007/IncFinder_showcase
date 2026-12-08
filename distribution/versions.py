"""Render or check the version archive index and per-tag manifests."""
import argparse
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
CURRENT = "v0.5.0rc2-linux.13"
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
        if declared.get("status") == "archive":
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
        lines.append(f"- {'归档分支' if zh else 'Archive branch'}: "
                     f"[archive/{tag}](https://github.com/chrisjack007/IncFinder_showcase/tree/archive/{tag})")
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
        ("每个早期软件版本保留三份材料：`archive/<tag>` 代码分支、原始 GitHub Release 的签名软件、以及原有 `docs/guides/<tag>/` 文档。旧路径保持不变，便于复现。" if zh else
         "Every earlier software version keeps three artifacts: an `archive/<tag>` code branch, the signed software in its original GitHub release, and the original `docs/guides/<tag>/` documentation. Old paths stay stable for reproduction."),
        "",
        f"| {'版本' if zh else 'Version'} | {'状态' if zh else 'Status'} | {'代码' if zh else 'Code'} | {'发行' if zh else 'Release'} | {'文档' if zh else 'Docs'} |",
        "|---|---|---|---|---|",
    ]
    for tag in tags:
        entry = data[tag]
        current = tag == CURRENT
        status = STATUS["current" if current else "archived"][0 if zh else 1]
        code = (f"[{tag}](https://github.com/chrisjack007/IncFinder_showcase/tree/{tag})" if current
                else f"[archive/{tag}](https://github.com/chrisjack007/IncFinder_showcase/tree/archive/{tag})")
        release = (f"[release]({entry['html_url']})" if "html_url" in entry
                   else "—")
        docs = f"[manifest](archive/{tag}/MANIFEST.md)"
        lines.append(f"| `{tag}` | {status} | {code} | {release} | {docs} |")
    lines += ["", f"[{'归档说明' if zh else 'Archive policy'}](archive/README{'.zh-CN' if zh else ''}.md)", ""]
    return "\n".join(lines)


def archive_readme(lang):
    zh = lang == "zh-CN"
    if zh:
        return """# 归档说明

本目录以软件版本 tag 为单位保存版本清单。代码在 `archive/<tag>` 分支，签名软件在原始 GitHub Release，文档与教程保留在 `docs/guides/<tag>/`。

- 当前版本：`v0.5.0rc2-linux.13`，Conda 安装包。
- 归档版本：linux.2–linux.12、linux.5（未发布）、dist.1、installer.1/2、portable.1、provenance.1、rf-0.5.0rc2.1、v0.5.0rc2。
- 版本总表：[versions.md](../versions.md)。
- 每个版本的提交、树、附件大小和摘要：[releases.json](releases.json)。

早期版本的文档不再更新；修复和新功能只进入当前版本。历史 Release 的标签与附件保持不变。
"""
    return """# Archive policy

This directory keeps one manifest per software version tag. Code lives on `archive/<tag>` branches, signed software stays in its original GitHub release, and documentation stays at `docs/guides/<tag>/`.

- Current version: `v0.5.0rc2-linux.13`, Conda installer.
- Archived versions: linux.2–linux.12, linux.5 (never published), dist.1, installer.1/2, portable.1, provenance.1, rf-0.5.0rc2.1 and v0.5.0rc2.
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update the archive files")
    parser.add_argument("--check", action="store_true", help="verify the committed files")
    options = parser.parse_args()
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





