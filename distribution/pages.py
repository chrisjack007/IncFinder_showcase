"""Render the two Linux guides and stage their public files on the existing Pages tree."""

import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from html import escape
from pathlib import Path
from urllib.parse import quote

import platform_matrix
from guide_reference import ENGINE, cli_reference, length_table, resource_table, sidecar_table, tutorial_steps

ROOT = Path(__file__).resolve().parents[1]
RELEASE = json.loads((ROOT / "distribution/native_release.json").read_bytes())
TAG = RELEASE["tag"]
GUIDES = Path("docs/guides") / TAG
SOURCES = ROOT / "distribution/guide_sources"
MODE = RELEASE.get("install_mode", "native")
SOURCE_DIR = SOURCES / MODE if (SOURCES / MODE).is_dir() else SOURCES
ARCHIVE = Path("docs/history/v0.5.0rc2-dist.1/home-bookmarks.tsv")
LANGUAGES = {"zh-CN": "README.zh-CN.md", "en": "README.md"}


def version_links(lang, *, web=False):
    """Keep old home bookmarks pointed at the guides for their original release."""
    base = f"https://chrisjack007.github.io/IncFinder_showcase/docs/history/v0.5.0rc2-dist.1/guide.{lang}.html"
    groups = defaultdict(list)
    with (ROOT / ARCHIVE).open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["language"] != lang:
                continue
            name = row["bookmark"]
            anchor = row["archive_anchor"]
            # Old GitHub release notes linked directly to installation and daily-use sections.
            section = anchor if name.startswith("route-") else row["section"]
            if web and not name.startswith(("guide-", "route-")):
                name = lang + "-" + name
            redirect = f' data-legacy-href="{base}#{quote(anchor)}"' if web else ""
            groups[section].append(f'<a id="{escape(name, quote=True)}"{redirect}></a>')
    names = {"home": ("首页", "Overview"), "extended": ("Linux 完整指南", "Linux guide"),
             "extended--first-install": ("Linux 首次安装", "Linux installation"),
             "extended--single-file": ("Linux 自有输入", "Linux input files"),
             "extended--conda-install": ("Conda 安装", "Conda installation"),
             "extended--cli-single-file": ("Conda CLI 自有输入", "Conda CLI input files"),
             "windows": ("Windows", "Windows"), "docker-windows": ("Windows Docker", "Docker on Windows"),
             "docker-linux": ("Linux Docker", "Docker on Linux")}
    links = []
    for section, anchors in groups.items():
        label = names[section][0 if lang == "zh-CN" else 1]
        links.append("- " + "".join(anchors) + f"[dist.1 · {label}]({base}#{section})")
    return "\n".join(links)


def release_text(text):
    for field in ("tag", "launcher_tag", "engine_version", "launcher_engine_version", "model_version", "allowed_signers_sha256", "practice_fastq_sha256"):
        text = text.replace("{{" + field + "}}", RELEASE[field])
    return text


def comparable_steps(steps):
    return {key: (needs, expect, re.sub(r"(?m)^tutorial_lang=.*$", "tutorial_lang=<lang>", script))
            for key, (needs, expect, script) in steps.items()}


def guide(lang, *, web=False, versioned=False):
    source = (SOURCE_DIR / f"home.{lang}.md.in").read_text(encoding="utf-8")
    source = release_text(source)
    # GitHub resolves relative Markdown links against the file's own directory.
    # Pages also needs a rendered, language-specific link to the versioned dictionary.
    docs = "docs" if web else ("../.." if versioned else "docs")
    source = source.replace("{{docs}}", docs)
    source = source.replace("{{cli_reference}}", f"{docs}/guides/{TAG}/cli.md#cli-reference")
    marker = "<!-- legacy-bookmarks -->"
    if source.count(marker) != 1:
        raise ValueError(f"Missing or repeated history marker in {lang}")
    # Place archive links after their heading and introduction.
    source = source.replace(marker + "\n\n", "").rstrip() + "\n\n" + version_links(lang, web=web) + "\n"
    if web:
        for name in ("native-launcher", "native-input", "native-conda"):
            source = source.replace(f'id="{name}"', f'id="{lang}-{name}"')
        # The two guides share a DOM. The older language-prefixed IDs belong to archived guides.
        for name in ("conda-install", "weighted", "native-archive"):
            anchor = f"current-{lang}-{name}"
            source = source.replace(f'id="{name}"', f'id="{anchor}"')
            source = source.replace(f"](#{name})", f"](#{anchor})")
    return source


def write_checked(target, data, check):
    if target.is_file() and target.read_bytes() == data:
        return
    if check:
        raise ValueError(f"Content differs or is missing: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def render_region(path, key, body, check):
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    original = path.read_text(encoding="utf-8")
    if original.count(start) != 1 or original.count(end) != 1:
        raise ValueError(f"Missing or repeated {key} markers in {path}")
    before, rest = original.split(start)
    _, after = rest.split(end)
    write_checked(path, (before + start + "\n\n" + body + "\n\n" + end + after).encode(), check)


def render(check=False):
    import markdown

    if markdown.__version__ != "3.8":
        raise ValueError("Install Markdown==3.8 to render or verify the Linux guides")
    platform_matrix.synchronize(ROOT, check)
    platforms = platform_matrix.read(ROOT)
    resources = json.loads((ROOT / "distribution/benchmarks/linux3-cpu.json").read_bytes())
    usage = ENGINE / "docs/usage.md"
    reference = cli_reference(TAG)
    render_region(usage, "cli-reference", reference, check)
    write_checked(ROOT / GUIDES / "cli.md", (reference + "\n").encode(), check)
    render_region(ENGINE / "docs/output_policy.md", "sidecars", sidecar_table("en"), check)
    operating_steps = None
    for lang in LANGUAGES:
        render_region(ROOT / f"docs/PACKAGE-TABLES.{lang}.md", "sidecars", sidecar_table(lang), check)
        operating = release_text((SOURCE_DIR / f"operating.{lang}.md.in").read_text(encoding="utf-8"))
        operating = operating.replace("{{docs}}", "../..")
        operating = operating.replace("{{length_table}}", length_table(lang))
        operating = operating.replace("{{platform_table}}", platform_matrix.guide_table(platforms, lang))
        operating = operating.replace("{{resource_table}}", resource_table(resources, lang))
        steps = comparable_steps(tutorial_steps(operating, TAG))
        if operating_steps is not None and operating_steps != steps:
            raise ValueError("Bilingual operating guide prerequisites, commands or expected results differ")
        operating_steps = steps
        write_checked(ROOT / GUIDES / f"operating.{lang}.md", operating.encode(), check)

    research = release_text((SOURCE_DIR / "research.md.in").read_text(encoding="utf-8"))
    research = research.replace("{{docs}}", "../..")
    tutorial_steps(research, TAG)
    write_checked(ROOT / GUIDES / "research.md", research.encode(), check)
    template = release_text((SOURCE_DIR / "index.html.in").read_text(encoding="utf-8"))
    practice = (ROOT / "docs/guides/v0.5.0rc2-linux.2/examples/own-reads.fastq").read_bytes()
    if hashlib.sha256(practice).hexdigest() != RELEASE["practice_fastq_sha256"]:
        raise ValueError("Practice FASTQ differs from its release identity")
    write_checked(ROOT / GUIDES / "examples/own-reads.fastq", practice, check)
    if MODE == "native" and RELEASE.get("homepage_tag", TAG) != TAG:
        baseline = ROOT / "docs/guides" / RELEASE["homepage_tag"] / "batch_predict.py"
        write_checked(ROOT / GUIDES / "batch_predict.py", baseline.read_text(encoding="utf-8").encode(), check)
    home_steps = None
    for lang, filename in LANGUAGES.items():
        home = guide(lang)
        steps = comparable_steps(tutorial_steps(home, TAG))
        if home_steps is not None and steps != home_steps:
            raise ValueError("Bilingual guide steps, prerequisites, commands or expected results differ")
        home_steps = steps
        write_checked(ROOT / GUIDES / filename, guide(lang, versioned=True).encode(), check)
        if RELEASE.get("homepage_tag", TAG) == TAG:
            write_checked(ROOT / filename, home.encode(), check)
        html = markdown.markdown(guide(lang, web=True), extensions=["fenced_code", "tables"])
        template = template.replace("<!-- guide:" + lang + " -->", html)
    if RELEASE.get("homepage_tag", TAG) == TAG:
        write_checked(ROOT / "index.html", template.encode(), check)
    else:
        for name in (*LANGUAGES.values(), "index.html"):
            text = (ROOT / name).read_text(encoding="utf-8")
            if f"/releases/tag/{RELEASE['homepage_tag']}" not in text or f"/releases/download/{TAG}/" in text:
                raise ValueError(f"Unexpected public release link in {name}")


def pages_files():
    fixed = [".nojekyll", "index.html", "notices.html", *LANGUAGES.values(),
             "docs/versions.md", "docs/versions.zh-CN.md", "docs/sequence-splitting.md",
             "NT_V3_650M_TSRF_SW/examples/sample.fasta", "NT_V3_650M_TSRF_SW/examples/sample.fastq"]
    for lang in LANGUAGES:
        fixed += [f"docs/MODEL_CARD.{lang}.md", f"docs/PACKAGE-TABLES.{lang}.md"]
    public = RELEASE.get("homepage_tag", TAG)
    directories = (GUIDES, Path("docs/guides") / public, Path("channels") / public,
                   Path("docs/history"), Path("docs/archive"), Path("docs/errata"), Path("docs/acceptance"))
    for directory in dict.fromkeys(directories):
        fixed.extend(path.relative_to(ROOT).as_posix() for path in sorted((ROOT / directory).rglob("*")) if path.is_file())
    return fixed


def stage_pages(directory, check):
    # Overlay the version's reader-facing files on the existing Pages checkout.
    for name in pages_files():
        write_checked(directory / name, (ROOT / name).read_bytes(), check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stage-pages", type=Path, help="Existing Pages checkout")
    options = parser.parse_args()
    render(options.check)
    if options.stage_pages:
        stage_pages(options.stage_pages, options.check)
