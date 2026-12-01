"""Small cross-platform checks for the release contract and promotion gate."""

import hashlib
import io
import os
import re
import shutil
import subprocess
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import acceptance
from release import CFG, ROOT, digest, encode, rf_index
from pipeline import check_published_models


class Gate(unittest.TestCase):
    def test_active_conda_install_uses_only_the_bundled_channel(self):
        bash = Path(shutil.which("git")).parents[1] / "bin/bash.exe" if os.name == "nt" else "bash"
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            package = work / "release kit"
            channel = package / "dist/channel/noarch"
            channel.mkdir(parents=True)
            (channel / "repodata.json").write_text("{}", encoding="utf-8")
            shutil.copyfile(ROOT / "NT_V3_650M_TSRF_SW/install.sh", package / "install.sh")
            subprocess.run(
                [str(bash), "-c", r'''set -eu
export CONDA_PREFIX="$(pwd -P)/research environment"
printf '%s\n' "$(pwd -P)" > working-directory
conda() { printf '%s\n' "$@" > arguments; }
incfinder() { test "$*" = version; }
source "./release kit/install.sh"'''],
                cwd=work,
                check=True,
            )
            root = (work / "working-directory").read_text(encoding="utf-8").strip()
            args = (work / "arguments").read_text(encoding="utf-8").splitlines()
            local_channel = root + "/release kit/dist/channel"
            self.assertEqual(args[0], "install")
            self.assertCountEqual(args[1:-1], [
                "--offline", "--override-channels", "--channel", local_channel,
                "--prefix", root + "/research environment",
            ])
            self.assertEqual(args[args.index("--channel") + 1], local_channel)
            self.assertEqual(args[args.index("--prefix") + 1], root + "/research environment")
            self.assertEqual(args[-1], local_channel + "/noarch/incfinder-0.5.0rc2-py_0.conda")

    def test_native_linux_homepages_and_platform_guides(self):
        from html.parser import HTMLParser

        import pages

        class Page(HTMLParser):
            def __init__(self):
                super().__init__()
                self.ids = {}
                self.links = []
                self.languages = []
                self.commands = {"en": [], "zh-CN": []}
                self.language = None
                self.bash = False

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == "section" and "lang" in attrs:
                    self.language = attrs["lang"]
                    self.languages.append(self.language)
                if tag == "code" and self.language:
                    self.bash = attrs.get("class") == "language-bash"
                    if self.bash:
                        self.commands[self.language].append("")
                if "id" in attrs:
                    if attrs["id"] in self.ids:
                        raise ValueError("Duplicate HTML ID: " + attrs["id"])
                    self.ids[attrs["id"]] = attrs
                if tag == "a" and "href" in attrs:
                    self.links.append((self.language, attrs["href"]))

            def handle_endtag(self, tag):
                if tag == "code":
                    self.bash = False
                if tag == "section":
                    self.language = None

            def handle_data(self, text):
                if self.bash:
                    self.commands[self.language][-1] += text

        html = Page()
        html.feed((ROOT / "index.html").read_text(encoding="utf8"))
        self.assertCountEqual(html.languages, pages.LANGUAGES)
        platforms = ("windows", "docker-windows", "docker-linux")
        for lang in pages.LANGUAGES:
            readme = "README.md" if lang == "en" else "README.zh-CN.md"
            homepage = (ROOT / readme).read_text(encoding="utf8")
            text = homepage.split("<!-- platform-guides -->")[1].split("<!-- /platform-guides -->")[0]
            source = (pages.GUIDE_SOURCES / f"home.{lang}.md.in").read_text(encoding="utf8")
            clean = re.sub(r'<a id="(?:route-[^"]*|guide-[^"]*|platform-guides|windows|docker)"></a>', "", text)
            self.assertEqual(clean.strip(), source.strip())
            self.assertNotRegex(homepage, r"(?im)\bWSL\s*2?\b|^```powershell")
            anchors = ("first-install", "sample-results", "single-file", "conda-install", "other-platforms")
            positions = [text.index(f'<a id="{a}"></a>') for a in anchors]
            self.assertEqual(positions, sorted(positions))
            commands = re.findall(r"^```bash\n(.*?)^```$", source, re.M | re.S)
            self.assertEqual(commands, html.commands[lang])
            self.assertGreater(len(commands), 10)
            links = [url for language, url in html.links if language == lang]
            self.assertEqual(links[-3:], [pages.guide_url(platform, lang) for platform in platforms])
            for anchor in anchors:
                self.assertIn(lang + "-" + anchor, html.ids)
            self.assertNotIn("<details", text)
            for platform in platforms:
                url = pages.guide_url(platform, lang)
                self.assertEqual(homepage.count(url + ")"), 1)
                self.assertIn(url, text[positions[-1]:])
                path = pages.GUIDE_DIR + f"{platform}.{lang}.md"
                self.assertIn(path, pages.pages_files())
                guide = (ROOT / path).read_text(encoding="utf8")
                self.assertIn("```", guide)
                self.assertEqual(pages.FENCED_BLOCK.findall(guide),
                                 pages.FENCED_BLOCK.findall(pages.guide_source(platform, lang)))
            for name, _, url in pages.legacy_bookmarks(lang):
                self.assertEqual(text.count(f'id="{name}"'), 1)
                self.assertEqual(html.ids[name].get("data-legacy-href"), url)
                slug, _, fragment = url.removeprefix(pages.WEB).partition("#user-content-")
                target = (ROOT / slug).read_text(encoding="utf8")
                if fragment:
                    self.assertIn(f'id="{fragment}"', target.lower())
            linux = (ROOT / pages.GUIDE_DIR / f"linux.{lang}.md").read_text(encoding="utf8")
            for fragment in ("first-install", "single-file", "batch-files", "conda-install", "cli-single-file"):
                self.assertIn(f'id="{fragment}"', linux)
            self.assertIn("v0.5.0rc2-installer.2", linux)
            self.assertNotIn("./incfinder-start run own-reads.fastq", linux)
            self.assertIn(f"../../../{readme}#first-install", linux)
            self.assertIn("docs/PACKAGE-TABLES." + lang + ".md", pages.pages_files())

    def test_current_pages_files_match_staged_bytes(self):
        import pages

        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            pages.stage_pages(directory, check=False)
            pages.stage_pages(directory, check=True)
            old = directory / pages.GUIDE_DIR / "linux.zh-CN.md"
            old.write_text("stale direct guide", encoding="utf8")
            with self.assertRaisesRegex(ValueError, "linux.zh-CN.md"):
                pages.stage_pages(directory, check=True)

    def test_historical_v2_files_have_separate_recovery_and_pages_urls(self):
        import csv
        import pages

        name = "docs/history/v2-0.4.0.tsv"
        self.assertIn(name, pages.pages_files())
        with (ROOT / name).open(encoding="utf8", newline="") as index:
            rows = list(csv.DictReader(index, delimiter="\t"))
        expected = {f"architecture.{lang}.{ext}" for lang in pages.LANGUAGES for ext in ("html", "png", "svg")}
        expected.update(f"explainer.{lang}.html" for lang in pages.LANGUAGES)
        self.assertEqual({row["original_path"] for row in rows}, expected)
        self.assertEqual(len(rows), len(expected))
        for row in rows:
            path = row["original_path"]
            self.assertFalse((ROOT / path).exists())
            self.assertNotIn(path, pages.pages_files())
            self.assertEqual(row["pages_url"], pages.SITE + path)
            self.assertRegex(row["immutable_url"], r"/[0-9a-f]{40}/" + re.escape(path) + "$")
            self.assertRegex(row["sha256"], r"^[0-9a-f]{64}$")

    def test_frozen_identity(self):
        index = rf_index()
        self.assertEqual(len(index["parts"]), 23)
        self.assertIn("ntv3/modeling_ntv3_pretrained.py", index["files"])
        self.assertEqual(sum(p["size_bytes"] for p in index["parts"]), 24748119410)
        self.assertNotEqual(CFG["tag"], index["tag"])
        self.assertTrue(
            all(
                n == n.lower() and "amd64" in n
                for n in [*CFG["packages"].values(), *CFG["launchers"].values()]
            )
        )

    def test_software_requires_every_public_rf_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            idx = root / "rf-index.json"
            idx.write_bytes(encode(rf_index()))
            sig = idx.with_suffix(".json.sig")
            sig.write_bytes(b"unit-test signature")
            assets = [
                {"name": row["name"], "digest": "sha256:" + row["sha256"]} for row in rf_index()["parts"]
            ]
            assets.extend({"name": p.name, "digest": "sha256:" + digest(p)} for p in (idx, sig))
            with (
                patch("pipeline.accepted_index", return_value=idx),
                patch.object(acceptance, "anonymous_release", return_value={"assets": assets}),
            ):
                check_published_models(root)
                assets[0]["digest"] = "sha256:" + "0" * 64
                with self.assertRaisesRegex(ValueError, "Published RF assets"):
                    check_published_models(root)
                assets.pop(0)
                with self.assertRaisesRegex(ValueError, "Published RF assets"):
                    check_published_models(root)

    def test_gate_refuses_local_repeated_or_stale_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SHA256SUMS").write_bytes(b"public-manifest")
            sha = hashlib.sha256(b"public-manifest").hexdigest()
            sigs = {name: "a" * 64 for name in [*CFG["launchers"].values(), *CFG["packages"].values()]}
            reference = "c" * 64
            (root / "SHA256SUMS.sig").write_bytes(b"test-sig")
            remote = {**sigs, "SHA256SUMS": sha, "SHA256SUMS.sig": hashlib.sha256(b"test-sig").hexdigest()}
            release = {"assets": [{"name": n, "digest": "sha256:" + h} for n, h in remote.items()]}
            paths = []
            sample = ["test_frag_000000001", "test_frag_000000002"]
            for target in acceptance.PLATFORMS:
                binary = CFG["launchers"]["windows" if target == "windows" else "linux"]
                runs = [
                    dict(
                        id=target + str(i),
                        csv=f"{target}/run{i}/inc_results.csv",
                        csv_sha256="e" * 64,
                        ids=sample if i < 2 else ["read-z", "read-a"],
                        input_sha256=digest(ROOT / "NT_V3_650M_TSRF_SW/examples/sample.fasta")
                        if i < 2
                        else "2" * 64,
                    )
                    for i in range(3)
                ]
                row = dict(
                    platform=target,
                    tag=CFG["tag"],
                    origin="public",
                    initial_cache="empty",
                    offline=True,
                    manifest_sha256=sha,
                    reference_sha256=reference,
                    launcher_url=acceptance.BASE + CFG["tag"] + "/" + binary,
                    package=CFG["packages"][target],
                    package_sha256="a" * 64,
                    launcher_sha256="a" * 64,
                    runs=runs,
                )
                path = root / (target + ".json")
                path.write_bytes(encode(row))
                paths.append(path)
            with (
                patch.object(
                    acceptance,
                    "signed_sums",
                    side_effect=lambda path, key: sigs
                    if path.name == "SHA256SUMS"
                    else {"example-reference.json": reference},
                ),
                patch.object(acceptance, "anonymous_release", return_value=release),
            ):
                with redirect_stdout(io.StringIO()):
                    acceptance.gate(root, paths)
                with self.assertRaises(ValueError):
                    acceptance.gate(root, paths[:3])
                with self.assertRaises(ValueError):
                    acceptance.gate(root, [paths[0]] * 4)
                wrong_sample = [dict(entry, input_sha256="0" * 64) for entry in runs[:2]] + runs[2:]
                for field, value in (
                    ("runs", wrong_sample),
                    ("origin", "local"),
                    ("initial_cache", "populated"),
                    ("reference_sha256", "0" * 64),
                ):
                    paths[-1].write_bytes(encode(dict(row, **{field: value})))
                    with self.assertRaises(ValueError):
                        acceptance.gate(root, paths)


if __name__ == "__main__":
    unittest.main(verbosity=2)
