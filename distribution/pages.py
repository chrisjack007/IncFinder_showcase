"""Generate the bilingual homepages and synchronize current guides to the Pages branch."""

import argparse
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from html import escape

from release import CFG, ROOT

GUIDE_DIR = "docs/guides/" + CFG["tag"] + "/"
WEB = "https://github.com/" + CFG["repository"] + "/blob/main/"
SITE = "https://chrisjack007.github.io/IncFinder_showcase/"
LANGUAGES = ("zh-CN", "en")
GUIDES = (
    ("windows", "windows", "", "Windows", "Windows"),
    ("linux-launcher", "linux", "first-install", "原生 Linux · 使用官方启动器", "Native Linux · use the official launcher"),
    ("linux-launcher-daily", "linux", "single-file", "原生 Linux · 已安装官方启动器，分析自己的文件", "Native Linux · analyze your files with the installed launcher"),
    ("linux-conda", "linux", "conda-install", "原生 Linux · 安装到当前已激活的兼容 Conda 环境", "Native Linux · install into your active compatible Conda environment"),
    ("linux-conda-daily", "linux", "cli-single-file", "原生 Linux · 已安装 Conda CLI，分析自己的文件", "Native Linux · analyze your files with the installed Conda CLI"),
    ("docker-windows", "docker-windows", "", "Windows 宿主 Docker", "Docker on a Windows host"),
    ("docker-linux", "docker-linux", "", "Linux 宿主 Docker", "Docker on a Linux host"),
)
MARKDOWN_VERSION = "3.8"


GUIDE_SOURCES = ROOT / "distribution" / "guide_sources"
FENCED_BLOCK = re.compile(r"(^```[^\n]*\n.*?^```[ \t]*$)", re.M | re.S)
ANCHOR = re.compile(r'^<a id="([^"]+)"></a>$', re.M)
HEADING = re.compile(r"^#{1,6} (.+)$", re.M)


def bookmark_target(fragment):
    # GitHub in-page navigation is reliable with ASCII fragments. Preserve Unicode
    # aliases for existing bookmarks, and give new links a stable ASCII target.
    return fragment if fragment.isascii() else "bookmark-" + sha256(fragment.encode()).hexdigest()[:16]


def guide_source(platform, lang):
    source = (GUIDE_SOURCES / f"{platform}.{lang}.md.in").read_text(encoding="utf8")
    # The original standalone guides included a shortcut to the Pages homepage.
    source = re.sub(r"^<!-- web-reader -->.*\n\n", "", source, flags=re.M)
    blocks = FENCED_BLOCK.split(source)
    aliases = {a for prose in blocks[::2] for a in ANCHOR.findall(prose)}
    used = set()

    def bookmark(match):
        # Translate the old GitHub heading slug to an explicit, reusable bookmark.
        base = re.sub(r"[^\w -]", "", match[1].lower()).replace(" ", "-")
        fragment = base
        suffix = 1
        while fragment in used:
            fragment = f"{base}-{suffix}"
            suffix += 1
        used.add(fragment)
        if fragment in aliases:
            return match[0]
        return f'<a id="{fragment}"></a>\n\n' + match[0]

    for i in range(0, len(blocks), 2):
        blocks[i] = HEADING.sub(bookmark, blocks[i])
    return "".join(blocks)


def guide_url(platform, lang, fragment=""):
    path = WEB + GUIDE_DIR + f"{platform}.{lang}.md"
    return path if not fragment else path + "#user-content-" + quote(bookmark_target(fragment).lower())


def short_links(lang):
    links = []
    for _, platform, fragment, zh, en in GUIDES:
        label = zh if lang == "zh-CN" else en
        links.append(f"- [{label}]({guide_url(platform, lang, fragment)})")
    return "\n".join(links)


def guide_entry(platform, lang):
    source = guide_source(platform, lang)

    def aliases(match):
        name = match[1]
        target = bookmark_target(name)
        return match[0] if target == name else match[0] + f'\n<a id="{target}"></a>'

    return ANCHOR.sub(aliases, source)


def legacy_bookmarks(lang):
    """Map each old home fragment to a home section and its exact standalone destination."""
    for route, platform, fragment, _, _ in GUIDES:
        section = fragment or platform
        if route == "linux-conda-daily":
            section = "conda-install"
        yield f"route-{lang}-{route}", section, guide_url(platform, lang, fragment)
    for platform in dict.fromkeys(row[1] for row in GUIDES):
        section = "first-install" if platform == "linux" else platform
        for fragment in ANCHOR.findall(guide_source(platform, lang)):
            if platform == "linux":
                if fragment in ("first-install", "single-file", "conda-install"):
                    section = fragment
                elif fragment == "cli-single-file":
                    section = "conda-install"
            for old in dict.fromkeys([fragment, bookmark_target(fragment)]):
                yield f"guide-{lang}-{platform}-{old}", section, guide_url(platform, lang, fragment)


def contents_for(lang, *, html_renderer=None):
    source = (GUIDE_SOURCES / f"home.{lang}.md.in").read_text(encoding="utf8").strip()
    sections = ANCHOR.findall(source)
    aliases = {}
    for name, section, url in legacy_bookmarks(lang):
        attr = f' data-legacy-href="{escape(url, quote=True)}"' if html_renderer else ""
        aliases.setdefault(section, []).append(f'<a id="{name}"{attr}></a>')
    if html_renderer is None:
        aliases["windows"].append('<a id="windows"></a>')
        aliases["docker-windows"].append('<a id="docker"></a>')
    for section, anchors in aliases.items():
        block = "".join(anchors)
        if section in ("windows", "docker-windows", "docker-linux"):
            link = re.compile(r"^- (\[[^\n]+?\]\(" + re.escape(guide_url(section, lang)) + r"\))$", re.M)
            source, count = link.subn(lambda m: "- " + block + m[1], source)
        else:
            marker = f'<a id="{section}"></a>'
            count = source.count(marker)
            source = source.replace(marker, block + marker)
        if count != 1:
            raise ValueError(f"Expected one {section} destination in home.{lang}.md.in, found {count}")
    if not html_renderer:
        return '<a id="platform-guides"></a>\n\n' + source
    # Both languages share the HTML page. Give new section IDs a language prefix.
    for fragment in sections:
        source = source.replace(f'<a id="{fragment}"></a>', f'<a id="{lang}-{fragment}"></a>')
        source = source.replace(f'](#{fragment})', f'](#{lang}-{fragment})')
    return f'<section lang="{lang}">\n' + html_renderer(source, extensions=["fenced_code", "tables"]) + "\n</section>"


def html_guides(previous, check):
    sources = "\n".join(contents_for(lang) for lang in LANGUAGES)
    contract = Path(__file__).read_text(encoding="utf8") + "\n" + MARKDOWN_VERSION + "\n" + sources
    digest = sha256(contract.encode()).hexdigest()
    try:
        import markdown
    except ImportError:
        markdown = None
    if markdown is None or markdown.__version__ != MARKDOWN_VERSION:
        if check:
            header, _, rendered = previous.strip().partition("\n")
            checksum = sha256(rendered.encode()).hexdigest()
            if header == f"<!-- rendered-guides {digest} {checksum} -->":
                return previous.strip()
        raise RuntimeError(f"To regenerate or repair the HTML, install Markdown=={MARKDOWN_VERSION}.")
    rendered = '<div id="platform-guides">\n' + "\n".join(
        contents_for(lang, html_renderer=markdown.markdown) for lang in LANGUAGES
    ) + "\n</div>"
    checksum = sha256(rendered.encode()).hexdigest()
    return f"<!-- rendered-guides {digest} {checksum} -->\n" + rendered


def pages_files():
    root = ["index.html", "README.md", "README.zh-CN.md", "docs/dist.1.md"]
    for lang in LANGUAGES:
        readme = "README.zh-CN.md" if lang == "zh-CN" else "README.md"
        root.extend(["docs/PACKAGE-TABLES." + lang + ".md", "NT_V3_650M_TSRF_SW/" + readme,
                     GUIDE_DIR + readme, "docs/history/" + readme,
                     "docs/history/v0.5.0rc2/install." + lang + ".md"])
        root.extend(GUIDE_DIR + name + "." + lang + ".md" for name in dict.fromkeys(g[1] for g in GUIDES))
        root.extend(GUIDE_DIR + f"screenshots/guide.{lang}.{ext}" for ext in ("md", "html"))
    return root + ["docs/history/v0.5.0rc2-dist.1/.gitattributes",
                   "docs/history/v0.5.0rc2-dist.1/release-body-2e87436cb7b3.txt", "docs/history/files.tsv", "docs/history/v2-0.4.0.tsv", "docs/history/homepage-archives.tsv",
                   GUIDE_DIR + "examples/own-reads.fastq",
                   "NT_V3_650M_TSRF_SW/examples/sample.fasta", "NT_V3_650M_TSRF_SW/examples/sample.fastq"]


def stage_pages(directory, check):
    for name in pages_files():
        expected = (ROOT / name).read_bytes()
        target = directory / name
        if target.is_file() and target.read_bytes() == expected:
            continue
        if check:
            raise ValueError("Stale or missing Pages file: " + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(expected)


def render_guides(check):
    for lang in LANGUAGES:
        for platform in dict.fromkeys(row[1] for row in GUIDES):
            path = ROOT / GUIDE_DIR / f"{platform}.{lang}.md"
            body = guide_entry(platform, lang)
            if path.is_file() and path.read_text(encoding="utf8") == body:
                continue
            if check:
                raise ValueError(f"Stale guide entry: {path.relative_to(ROOT)}")
            path.write_bytes(body.encode())


def render(check=False):
    render_guides(check)
    documents = ("index.html", "README.md", "README.zh-CN.md", GUIDE_DIR + "README.md", GUIDE_DIR + "README.zh-CN.md")
    for name in documents:
        path = ROOT / name
        current = path.read_text(encoding="utf8")
        begin, end = "<!-- platform-guides -->", "<!-- /platform-guides -->"
        if current.count(begin) != 1 or current.count(end) != 1:
            raise ValueError("Missing or repeated platform guides in " + name)
        before, remaining = current.split(begin)
        previous, after = remaining.split(end)
        lang = "zh-CN" if name.endswith(".zh-CN.md") else "en"
        if name == "index.html":
            navigation = html_guides(previous, check)
        elif name.startswith(GUIDE_DIR):
            navigation = short_links(lang)
        else:
            navigation = contents_for(lang)
        body = before + begin + "\n\n" + navigation + "\n\n" + end + after
        if body != current:
            if check:
                raise ValueError("Stale generated content: " + name)
            path.write_bytes(body.encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stage-pages", type=Path, help="Copy or verify the current reader-facing Pages files in this directory.")
    args = parser.parse_args()
    render(args.check)
    if args.stage_pages:
        stage_pages(args.stage_pages, args.check)
