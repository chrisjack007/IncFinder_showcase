"""Check active release documentation without fetching, building or running examples."""

import hashlib
from html import unescape
import re
import tomllib
import unittest
from unittest.mock import patch

import pages
from pages import ENGINE, LANGUAGES, RELEASE, ROOT, SOURCE_DIR, TAG

GUIDES = ROOT / pages.GUIDES
VERSION = RELEASE["engine_version"]
BASH = re.compile(r"^```bash\n(.*?)\n```$", re.M | re.S)
RUN = re.compile(r"^<!-- run:([\w-]+) -->\n\n(?=```bash\n)", re.M)


def read(path):
    return path.read_text(encoding="utf-8")


def quickstart_blocks(text):
    """Keep unmarked examples too. Only the prompt text may differ between languages."""
    markers = {match.end(): match[1] for match in RUN.finditer(text)}
    blocks = []
    for match in BASH.finditer(text):
        prompt = r"(?m)^read -r -p '[^'\n]+' ([\w]+)$"
        command = re.sub(prompt, r"read -r -p '<prompt>' \1", match[1])
        blocks.append((markers.get(match.start()), command))
    names = [name for name, _ in blocks if name]
    if len(set(names)) != len(names) or len(names) != text.count("<!-- run:"):
        raise ValueError("Duplicate or unpaired quickstart run marker")
    if len(blocks) != text.count("```bash\n"):
        raise ValueError("Unclosed quickstart command block")
    return blocks


def current_index(name):
    """Read the public introduction and stop at the first release row."""
    intro = []
    with (ROOT / "docs" / name).open(encoding="utf-8") as source:
        for line in source:
            if line.startswith("| `v"):
                return "".join(intro), line
            intro.append(line)
    raise ValueError(f"Missing current release in {name}")


ENGINE_PATTERN = r"\d+\.\d+\.\w+\.post\d+"


class ActiveGuideTests(unittest.TestCase):
    def check_versions(self, text, tag=TAG, engine=VERSION):
        self.assertEqual(set(re.findall(r"v[\w.]+-linux\.\d+", text)), {tag})
        self.assertEqual(set(re.findall(ENGINE_PATTERN, text)), {engine})

    def public_version(self):
        # During candidate work only the index knows the published engine version.
        if RELEASE["homepage_tag"] == TAG:
            return VERSION
        intro, _ = current_index("versions.md")
        versions = set(re.findall(ENGINE_PATTERN, intro))
        self.assertEqual(len(versions), 1)
        return versions.pop()

    def test_release_identity_and_current_version_rows(self):
        from ntv3_tsrf import __version__

        self.assertEqual(pages.MODE, "conda")
        self.assertEqual(
            tomllib.loads(read(ENGINE / "pyproject.toml"))["project"]["version"], VERSION
        )
        self.assertEqual(__version__, VERSION)
        published = RELEASE["homepage_tag"]
        for name in ("versions.md", "versions.zh-CN.md"):
            with self.subTest(name=name):
                intro, row = current_index(name)
                self.check_versions(intro, published, self.public_version())
                self.assertTrue(row.startswith(f"| `{published}` |"))
                self.assertIn(f"/releases/tag/{published})", row)
                self.assertIn(f"/tree/{published})", row)
                if published == TAG:
                    self.assertIn(f"`{RELEASE['model_version']}`", intro)

    def check_maintenance_links(self, folder, prefix, links):
        for name in ("IncFinder_Test.md", "IncFinder_Test.md#where-to-start", "RELEASE.md"):
            self.assertIn(f"{prefix}/distribution/{name}", links)
        for url in links:
            if "://" in url:
                continue
            relative, _, anchor = url.partition("#")
            target = folder / relative
            self.assertTrue(target.is_file(), target)
            if anchor == "where-to-start":
                self.assertIn("## Where to start", read(target).splitlines())
            elif anchor:
                self.assertIn(f'<a id="{anchor}">', read(target))

    def test_engine_and_packaging_readmes(self):
        # A candidate may have its own tag while these links still serve the signed release.
        published = RELEASE["homepage_tag"]
        engine = self.public_version()
        repo = "https://github.com/chrisjack007/IncFinder_showcase"
        guide = f"{repo}/blob/{published}/docs/guides/{published}"
        public_docs = ROOT / "docs/guides" / published
        commands = {}
        for lang, filename in LANGUAGES.items():
            for folder, prefix in ((ENGINE, ".."), (ENGINE / "packaging", "../..")):
                with self.subTest(path=folder / filename):
                    text = read(folder / filename)
                    self.check_versions(text, published, engine)
                    self.assertIn(f"`incfinder-{engine}-conda-linux-64.tar.gz`", text)
                    links = set(re.findall(r"\]\(([^)\s]+)\)", text))
                    external = {f"{repo}/releases/tag/{published}"}
                    if folder == ENGINE:
                        self.assertIn(f"`incfinder {engine}`", text)
                        self.assertIn(f"packaging/{filename}", links)
                        self.assertIn(f"../docs/sequence-splitting.md#{lang.lower()}", links)
                        public_names = (f"install.{lang}.md", f"quickstart.{lang}.md")
                        if published == "v0.5.0rc2-linux.21":
                            public_names = tuple(pages.NATIVE_DOCS[lang][:2])
                        for name in (filename, *public_names):
                            self.assertTrue((public_docs / name).is_file(), name)
                            anchor = "#conda-install" if name == filename else ""
                            external.add(f"{guide}/{name}{anchor}")
                        self.assertIn('<a id="conda-install">', read(public_docs / filename))
                    else:
                        self.assertIn(f"`incfinder-{engine}-py_0.conda`", text)
                        self.assertIn(f"../{filename}", links)
                    self.assertEqual({url for url in links if url.startswith(repo)}, external)
                    self.check_maintenance_links(folder, prefix, links)
                    commands[folder, lang] = BASH.findall(text)
                    self.assertTrue(commands[folder, lang])
        for folder in (ENGINE, ENGINE / "packaging"):
            self.assertEqual(commands[folder, "en"], commands[folder, "zh-CN"])

    @patch.object(pages, "version_links", return_value="")
    def test_home_maintenance_paths_in_bundle_and_source(self, _bookmarks):
        builder = read(ENGINE / "packaging/build_release.py")
        if TAG == "v0.5.0rc2-linux.21":
            self.assertIn("NATIVE_DOCS", builder)
            for lang, filenames in pages.NATIVE_DOCS.items():
                for versioned in (False, True):
                    intro = pages.guide(lang, versioned=versioned)
                    prefix = "" if versioned else pages.GUIDES.as_posix() + "/"
                    expected = {prefix + f for f in [*filenames, "cli.md#cli-reference"]}
                    expected.add(f"https://github.com/chrisjack007/IncFinder_showcase/blob/{TAG}/docs/PACKAGE-TABLES.{lang}.md#outputs")
                    expected.add("README.md" if lang == "zh-CN" else "README.zh-CN.md")
                    if not versioned:
                        legacy = "0-安装" if lang == "zh-CN" else "0-install"
                        self.assertIn(f'<a id="{legacy}"></a>', intro)
                        repo = "https://github.com/chrisjack007/IncFinder_showcase"
                        anchor = "安装只选一种" if lang == "zh-CN" else "choose-one-installation"
                        expected.update({
                            "#conda-install", "#incfinder-check", "#weighted", "#native-archive",
                            f"{repo}/releases/tag/{TAG}",
                            f"{repo}/blob/main/{prefix}{filenames[1]}#{anchor}",
                            "https://huggingface.co/InstaDeepAI/NTv3_650M_pre",
                            "https://huggingface.co/InstaDeepAI/ntv3_base_model",
                        })
                        for i, section in enumerate(("安装 IncFinder" if lang == "zh-CN" else "Install IncFinder",
                                                     "incfinder inputs", "incfinder predict",
                                                     "incfinder predict output", "incfinder predict output check")):
                            self.assertIn(f"## {i}. {section}", intro.splitlines())
                        self.assertIn(hashlib.sha256((GUIDES / "prepare-release.sh").read_bytes()).hexdigest(), intro)
                        self.assertEqual(BASH.findall(pages.guide("en")), BASH.findall(pages.guide("zh-CN")))
                        sections = re.split(r"(?m)^## [0-4]\. ", intro)[1:]
                        self.assertEqual(len(sections), 5)
                        for section in sections:
                            self.assertTrue(BASH.findall(section), section.splitlines()[0])
                            self.assertIn("```text\n", section)
                        self.assertIn("02_lengths.fasta\nsample.fasta\n", sections[1])
                        self.assertIn("ls -1p output/001/", sections[3])
                        other = "en" if lang == "zh-CN" else "zh-CN"
                        web = pages.guide(lang, web=True)
                        self.assertIn(f"](?lang={other})", web)
                        for guide in filenames:
                            self.assertIn(f"/blob/main/{prefix}{guide})", web)
                    self.assertEqual(set(re.findall(r"\]\(([^)]+)\)", intro)), expected)
                    for filename in filenames:
                        self.assertTrue((GUIDES / filename).is_file())
                    self.assertNotIn("incfinder_accept", intro)
            return
        for lang in LANGUAGES:
            bundled = {
                "sequence-splitting.md": lang.lower(),
                f"PACKAGE-TABLES.{lang}.md": "outputs",
            }
            for versioned in (False, True):
                with self.subTest(lang=lang, versioned=versioned):
                    home = pages.guide(lang, versioned=versioned).split('<a id="native-archive">')[0]
                    docs = "../.." if versioned else "docs"
                    for name, anchor in bundled.items():
                        self.assertIn(f"]({docs}/{name}#{anchor})", home)
                        self.assertIn(f'<a id="{anchor}">', read(ROOT / "docs" / name))
                        self.assertIn(f"'docs/{name}'", builder)
                    for name in ("IncFinder_Test.md", "RELEASE.md"):
                        anchor = "#where-to-start" if name == "IncFinder_Test.md" else ""
                        self.assertRegex(
                            home,
                            rf"\[`distribution/{re.escape(name)}`\]\("
                            rf"https://github.com/chrisjack007/IncFinder_showcase/blob/"
                            rf"[0-9a-f]{{40}}/distribution/{re.escape(name)}{anchor}\)",
                        )
                        self.assertTrue((ROOT / "distribution" / name).is_file())
                    self.assertIn("`Where to start`", home)
                    self.assertIn("## Where to start", read(ROOT / "distribution/IncFinder_Test.md"))

    @patch.object(pages, "version_links", return_value="")
    def test_root_packaged_home_and_website_match_templates(self, _bookmarks):
        # Render only active content. Do not open the legacy bookmark inventory.
        html = read(ROOT / "index.html")
        published = RELEASE["homepage_tag"]
        public_version = self.public_version()
        for lang, filename in LANGUAGES.items():
            with self.subTest(lang=lang):
                versioned = read(GUIDES / filename)
                self.assertTrue(versioned.startswith(pages.guide(lang, versioned=True).rstrip()))
                active = versioned.split('<a id="native-archive">', 1)[0]
                if TAG == "v0.5.0rc2-linux.21":
                    active += "\n" + read(GUIDES / pages.NATIVE_DOCS[lang][1])
                self.check_versions(active)
                home = read(ROOT / filename)
                article = re.search(
                    rf'<article lang="{lang}" [^>]+>\n(.*?)\n</article>', html, re.S
                )
                self.assertIsNotNone(article)
                for current in (
                    home.split('<a id="native-archive">', 1)[0],
                    article[1].split(f'<a id="current-{lang}-native-archive">', 1)[0],
                ):
                    self.check_versions(current, published, public_version)
                    self.assertIn(f"/releases/tag/{published}", current)
                    first_guide = (pages.NATIVE_DOCS[lang][0] if published == "v0.5.0rc2-linux.21"
                                   else f"quickstart.{lang}.md")
                    self.assertIn(f"guides/{published}/{first_guide}", current)
                # The candidate templates replace public content only on promotion.
                if published == TAG:
                    self.assertTrue(home.startswith(pages.guide(lang).rstrip()), filename)
                    body = pages.render_web_guide(lang)
                    self.assertTrue(article[1].startswith(body), f"Stale website article: {lang}")
                    if TAG == "v0.5.0rc2-linux.21":
                        self.check_installation_html(home, article[1])
                    html = (
                        html[: article.start(1)] + f"<!-- guide:{lang} -->" + html[article.end(1) :]
                    )
        if published == TAG:
            self.assertEqual(html, pages.release_text(read(SOURCE_DIR / "index.html.in")))

    def check_installation_html(self, home, article):
        """Check the actual rendered output independently of the page generator."""
        source = home.split("## 1. incfinder inputs", 1)[0]
        published = article.split("<h2>1. incfinder inputs</h2>", 1)[0]
        blocks = re.findall(r"^```(bash|text)\n(.*?)\n```$", source, re.M | re.S)
        rendered = re.findall(r'<pre><code class="language-(bash|text)">(.*?)\n</code></pre>', published, re.S)
        self.assertEqual(blocks, [(kind, unescape(value)) for kind, value in rendered])
        details = re.findall(r"<details>(.*?)</details>", published, re.S)
        self.assertEqual(len(details), 2)
        for section in details:
            self.assertRegex(section, r"<summary>.+?</summary>")
            self.assertIn("<p>", section)
            self.assertIn("<code>", section)
            self.assertNotIn("`", section)
        self.assertEqual(details[0].count('class="language-bash"'), 2)
        self.assertIn("IncFinder.zip", details[0])
        self.assertEqual(details[1].count('class="language-text"'), 1)
        self.assertIn("resumed from 268435456 B", details[1])

    def test_step_commands_in_both_languages_and_installation(self):
        if TAG == "v0.5.0rc2-linux.21":
            translations = {}
            for lang, names in pages.NATIVE_DOCS.items():
                translated = [read(GUIDES / file) for file in names]
                for body in translated:
                    for stale in ("incfinder_accept", "output/script", "output/native", "/data/",
                                  "test -r inputs/", "test ! -L output/", "test ! -e output/",
                                  "拟新增", "待实现", "接口提案", "还没有这行回显"):
                        self.assertNotIn(stale, body)
                    quickstart_blocks(body)
                for count in (25, 31, 95):
                    self.assertIn(f"Result files: 0 -> {count}", translated[0])
                values = [[command for _, command in quickstart_blocks(body)] for body in translated]
                home = pages.tutorial_steps(pages.guide(lang), TAG)
                for step in ("conda-download", "conda-install", "activate", "login", "models", "check"):
                    self.assertIn(home[step][2], values[1], step)
                self.assertIn(read(GUIDES / "run-batches.sh").strip(), values[3])
                native = [cmd for cmd in values[0] if cmd.startswith("incfinder predict")
                          and "inputs/lake_001" not in cmd]
                self.assertEqual(len(native), 12)
                self.assertEqual(len(set(native)), 12)
                self.assertTrue(any("--forceoutput" in cmd for cmd in native))
                self.assertEqual(sum("--threshold-file" in cmd for cmd in native), 3)
                self.assertTrue(any("--input inputs/lake_001 " in cmd for cmd in values[0]))
                translations[lang] = values
            self.assertEqual(translations["en"], translations["zh-CN"])
            return
        translations = {}
        for lang, filename in LANGUAGES.items():
            with self.subTest(lang=lang):
                install = read(GUIDES / f"install.{lang}.md")
                self.check_versions(install)
                for lock in RELEASE["runtime_locks"].values():
                    self.assertIn(f"/channels/{TAG}/{lock['filename']}", install)
                commands = {"install": BASH.findall(install)}
                self.assertTrue(commands["install"])
                for guide, name in (("home", filename), ("operating", f"operating.{lang}.md")):
                    text = read(GUIDES / name)
                    if guide == "operating":
                        self.check_versions(text.split("## ", 1)[0])
                    source = pages.release_text(read(SOURCE_DIR / f"{guide}.{lang}.md.in"))
                    steps = pages.tutorial_steps(text, TAG)
                    self.assertTrue(steps)
                    self.assertEqual(len(steps), text.count("<!-- step:"))
                    self.assertEqual(
                        list(steps.items()), list(pages.tutorial_steps(source, TAG).items())
                    )
                    commands[guide] = list(pages.comparable_steps(steps).items())
                translations[lang] = commands
        self.assertEqual(translations["zh-CN"], translations["en"])

    def test_quickstart_commands_and_helper_digest(self):
        if TAG == "v0.5.0rc2-linux.21":
            helper = read(GUIDES / "prepare-release.sh")
            for token in ("--continue-at -", "size_download", "speed_download",
                          ".partial", "ssh-keygen -Y verify", "sha256sum", "allowed_signers"):
                self.assertIn(token, helper)
            for names in pages.NATIVE_DOCS.values():
                self.assertIn("bash prepare-release.sh --output release", read(GUIDES / names[1]))
            return
        helper = GUIDES / "prepare-release.sh"
        digest = hashlib.sha256(helper.read_bytes()).hexdigest()
        routes = {}
        for lang in LANGUAGES:
            downloaded = read(GUIDES / f"install.{lang}.md")
            quick = read(GUIDES / f"quickstart.{lang}.md")
            extended = read(GUIDES / f"practice.{lang}.md").split("<!-- run:archive -->", 1)[0]
            for section in (downloaded, quick, extended):
                self.check_versions(section)
            routes[lang] = [quickstart_blocks(md) for md in (downloaded, quick, extended)]
            download, commands, practice = [dict(entries) for entries in routes[lang]]
            self.assertTrue({"setup", "environment", "inputs", "check", "script", "native",
                             "view", "trace", "conflict", "recover", "receipt"} <= commands.keys())
            self.assertTrue({"prepare", "environment", "open-whole", "replay"} <= practice.keys())
            for script in (practice["prepare"], read(helper)):
                self.assertEqual(re.findall(r"^tag=(.*)$", script, re.M), [TAG])
                self.assertEqual(re.findall(r"^engine=(.*)$", script, re.M), [VERSION])
            self.assertIn(f"{digest} prepare-release.sh | sha256sum --check", practice["prepare"])
            self.assertIn("docs/guides/$tag/prepare-release.sh", practice["prepare"])
            self.assertIn(f"{digest}  prepare-release.sh' | sha256sum --check", download["helper-check"])
            self.assertIn(f"docs/guides/{TAG}/prepare-release.sh", download["helper"])
            self.assertIn("--progress-bar", read(helper))
            self.assertIn("--progress-bar", download["assets"])
            for text in (downloaded, quick):
                for match in BASH.finditer(text):
                    self.assertTrue(text[match.end():].startswith("\n\n```text\n"))
                    command = match[1].replace("\\\n", " ")
                    self.assertLessEqual(len(command.splitlines()), 2)
                    self.assertNotIn("<<", command)
                    self.assertNotIn("read -r", command)
        self.assertEqual(routes["zh-CN"], routes["en"])

    def test_bundled_reference_and_guide_sources(self):
        reference = pages.cli_reference(TAG)
        self.assertEqual(read(GUIDES / "cli.md").strip(), reference)
        self.assertIn(reference, read(ENGINE / "docs/usage.md"))
        builder = read(ENGINE / "packaging/build_release.py").split("def conda_archive(", 1)[1]
        self.assertIn("guide = 'docs/guides/' + release['tag']", builder)
        if TAG == "v0.5.0rc2-linux.21":
            for lang, names in pages.NATIVE_DOCS.items():
                self.assertIn(f"'docs/MODEL_CARD.{lang}.md'", builder)
                self.assertIn("(cli.md#cli-reference)", read(GUIDES / LANGUAGES[lang]))
                self.assertEqual(len(names), 5)
                body = "\n".join(read(GUIDES / name) for name in names)
                for name in ("sequence_results.csv", "inc_predictions.xlsx", "layer1_decisions.csv",
                             "layer2_probabilities.csv", "inc_label_predictions.csv", "inc_results.csv",
                             "threshold_policy", "artifact_manifest.json", "runs.tsv"):
                    self.assertIn(name, body)
                for key in ("stage1", "IncC", "001"):
                    name = f"configs/thresholds_{key}.json"
                    self.assertIn(name, body)
                    self.assertTrue((GUIDES / name).is_file())
            return
        for lang, filename in LANGUAGES.items():
            with self.subTest(lang=lang):
                dictionary = read(ROOT / f"docs/PACKAGE-TABLES.{lang}.md")
                self.assertIn(f"(guides/{TAG}/cli.md)", dictionary)
                self.assertIn(pages.sidecar_table(lang), dictionary)
                self.assertIn(f"'docs/PACKAGE-TABLES.{lang}.md'", builder)
                self.assertIn(f"'{filename}'", builder)
                self.assertIn(f"'docs/MODEL_CARD.{lang}.md'", builder)
                card = read(ENGINE / f"docs/MODEL_CARD.{lang}.md")
                self.assertIn(RELEASE["model_version"], card.splitlines()[0])
                for name in (
                    filename,
                    f"operating.{lang}.md",
                    f"practice.{lang}.md",
                    f"install.{lang}.md",
                    f"quickstart.{lang}.md",
                    "cli.md",
                    "prepare-release.sh",
                ):
                    self.assertIn(f"'{{guide}}/{name}'", builder)
