"""Generate the bilingual homepages and synchronize current guides to the Pages branch."""

import argparse
import re
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from html import escape

from release import CFG, ROOT

URL = "https://github.com/" + CFG["repository"] + "/releases/download/" + CFG["tag"] + "/"
ROWS = [
    ("Windows", "Windows", "windows"),
    ("原生 Linux", "Native Linux", "linux"),
    ("Docker", "Docker", "docker"),
]
HEAD = (
    ("平台（x86-64）", "Platform (x86-64)"),
    ("下载启动器", "Download the launcher"),
    ("打开菜单", "Open the menu"),
)


def dual(zh, en):
    return f'<span lang="zh-CN">{zh}</span><span lang="en">{en}</span>'


def table(lang):
    html = lang is None

    def words(pair):
        return dual(*pair) if html else pair[lang]

    def code(text):
        return f"<code>{escape(text)}</code>" if html else f"`{text}`"

    def link(name, title):
        return f'<a href="{URL}{name}">{title}</a>' if html else f"[{title}]({URL}{name})"

    head = [words(p) for p in HEAD]
    tab = (
        ["<table><thead><tr>" + "".join(f'<th scope="col">{v}</th>' for v in head) + "</tr></thead><tbody>"]
        if html
        else ["| " + " | ".join(head) + " |", "| --- | --- | --- |"]
    )
    for zh, en, system in ROWS:
        title = words((zh, en)) if zh != en else en
        if system == "docker":
            a = link(CFG["launchers"]["windows"], words(("Windows 宿主", "Windows host")))
            b = link(CFG["launchers"]["linux"], words(("Linux 宿主", "Linux host")))
            action = words(
                (
                    "启动 Linux 容器引擎，运行宿主启动器，在运行方式中选择 2。",
                    "Start the Linux container engine. Run the host launcher and choose runtime 2.",
                )
            )
            links = a + " · " + b
        else:
            binary = CFG["launchers"][system]
            links = link(binary, binary)
            if system == "windows":
                action = words(
                    (
                        "双击下载的程序，按 Enter 选择本机运行。",
                        "Double-click the downloaded program. Press Enter for native.",
                    )
                )
            else:
                mode = code("chmod +x " + binary)
                run = code("./" + binary)
                action = words((f"在终端运行 {mode}，再运行 {run}。", f"Run {mode}, then {run}."))
        cells = [title, links, action]
        tab.append(
            f'<tr><th scope="row">{title}</th><td>{links}</td><td>{action}</td></tr>'
            if html
            else "| " + " | ".join(cells) + " |"
        )
    if html:
        tab.append("</tbody></table>")
    return "\n".join(tab)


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


def home_url(lang, fragment="platform-guides", *, github):
    if github:
        readme = "README.md" if lang == "en" else "README.zh-CN.md"
        return readme + "#user-content-" + quote(fragment.lower())
    return SITE + f"?lang={lang}&view=start#" + quote(fragment)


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


def guide_sections(lang):
    for route, platform, fragment, zh, en in GUIDES:
        source = guide_source(platform, lang)
        if platform == "linux":
            anchors = [g[2] for g in GUIDES if g[1] == "linux"]
            markers = [f'<a id="{anchor}"></a>' for anchor in anchors]
            if any(source.count(marker) != 1 for marker in markers):
                raise ValueError("Missing or repeated Linux section in " + filename)
            positions = [source.index(marker) for marker in markers]
            if positions != sorted(positions):
                raise ValueError("Unexpected Linux section order in " + filename)
            positions[0] = 0  # Include the guide introduction in the first section.
            positions.append(len(source))
            section = anchors.index(fragment)
            source = source[positions[section]:positions[section + 1]]
        title = zh if lang == "zh-CN" else en
        yield route, platform, title, f"route-{lang}-{route}", source.strip()


def homepage_body(source, platform, lang, *, github_readme):
    prefix = f"guide-{lang}-{platform}-"

    def href(match):
        target = match[1]
        if target.startswith("#"):
            fragment = prefix + target[1:]
            if github_readme:
                # GitHub lowercases custom anchor IDs and prefixes them in the rendered README.
                fragment = "user-content-" + fragment.lower()
            return f"](#{fragment})"
        other_guide = re.fullmatch(r"(README|windows|linux|docker-windows|docker-linux)(\.zh-CN|\.en)?\.md", target)
        if other_guide:
            name, language = other_guide.groups()
            other = "zh-CN" if language == ".zh-CN" else "en"
            destination = name if name != "linux" else "linux-launcher"
            section = "platform-guides" if name == "README" else f"route-{other}-{destination}"
            return f"]({home_url(other, section, github=github_readme)})"
        if urlsplit(target).scheme or target.startswith("//"):
            return match[0]
        absolute = urljoin(WEB + GUIDE_DIR, target)
        return "](" + absolute + ")"

    def anchor(match):
        fragment = match[1]
        canonical = f'<a id="{prefix}{fragment}"></a>'
        target = bookmark_target(fragment)
        if target != fragment:
            canonical += f'\n<a id="{prefix}{target}"></a>'
        return canonical

    # Keep every character of shell commands and terminal transcripts intact.
    blocks = FENCED_BLOCK.split(source)
    for i in range(0, len(blocks), 2):
        prose = re.sub(r'\]\(([^()\s]+)\)', href, blocks[i])
        prose = re.sub(r'(</a>)\n\n(?=<a id=)', r'\1\n', prose)
        blocks[i] = re.sub(r'<a id="([^"]+)"></a>', anchor, prose)
    return "".join(blocks)


def contents_for(lang, *, html_renderer=None):
    result = []
    for _, platform, title, element, source in guide_sections(lang):
        body = homepage_body(source, platform, lang, github_readme=html_renderer is None)
        if html_renderer is None:
            result.append(f'<details>\n<summary>{escape(title)}</summary>\n\n'
                          f'<a id="{element}"></a>\n\n{body}\n\n</details>')
        else:
            result.append(f'<details lang="{lang}" id="{element}"><summary>{escape(title)}</summary>\n'
                          + html_renderer(body, extensions=["fenced_code", "tables"]) + "\n</details>")
    return "\n\n".join(result)


def entry_links(lang, fragment):
    github = "../../../" + home_url(lang, fragment, github=True)
    pages = home_url(lang, fragment, github=False)
    return f"[GitHub]({github}) · [Pages]({pages})"


def short_links(lang):
    return "\n".join(f"- {title} · {entry_links(lang, element)}"
                     for _, _, title, element, _ in guide_sections(lang))


def guide_entry(platform, lang):
    source = guide_source(platform, lang)
    zh = lang == "zh-CN"
    title = "在首页阅读 IncFinder 教程" if zh else "Read the IncFinder guide on the homepage"
    chapters = [
        f"- {label} · {entry_links(lang, element)}"
        for _, target, label, element, _ in guide_sections(lang) if target == platform
    ]
    entries = [f"# {title}", "\n".join(chapters),
               "## 原章节链接" if zh else "## Section bookmarks"]
    # Keep each legacy URL fragment at a single entry that leads to the matching step.
    marker = r'<a id="[^"]+"></a>\n\n'
    for prose in FENCED_BLOCK.split(source)[::2]:
        for match in re.finditer(rf"((?:{marker})+)(?:^#{{1,6}} (.+)$)?", prose, re.M):
            anchors, heading = match.groups()
            fragment = ANCHOR.findall(anchors)[-1]
            label = heading or fragment.replace("-", " ")
            destination = f"guide-{lang}-{platform}-{bookmark_target(fragment)}"
            entries.append(f"{anchors.rstrip()}\n\n{label} · {entry_links(lang, destination)}")
    return "\n\n".join(entries) + "\n"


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
    return root + ["docs/history/files.tsv", "docs/history/v2-0.4.0.tsv", "docs/history/homepage-archives.tsv",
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
            navigation = '<a id="platform-guides"></a>\n\n' + contents_for(lang)
        body = before + begin + "\n\n" + navigation + "\n\n" + end + after
        for label, language in (("html", None), ("en", 1), ("zh", 0)):
            start, finish = f"<!-- dist-table-{label} -->", f"<!-- /dist-table-{label} -->"
            if start in body:
                if body.count(start) != 1 or body.count(finish) != 1:
                    raise ValueError("Ambiguous platform table in " + name)
                first, tail = body.split(start)
                _, last = tail.split(finish)
                body = first + start + "\n" + table(language) + "\n" + finish + last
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
