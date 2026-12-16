"""Exercise release-specific tutorial markup, current CLI options and scientific prerequisites."""

import hashlib
import inspect
import re
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from guide_reference import ENGINE, LENGTH_EXAMPLES, cli_reference, length_table, tutorial_steps
from ntv3_tsrf.api import predict
from ntv3_tsrf.resource_plan import check_input_range
from pages import (GUIDES, LANGUAGES, RELEASE, ROOT, TAG, NATIVE_DOCS, SOURCE_DIR,
                   comparable_steps, guide, release_text)


def research_steps():
    # The legacy operations are maintained internally. Validate the source template
    # with the maintenance parser without exposing these commands to new users.
    text = release_text((SOURCE_DIR / "research.md.in").read_text(encoding="utf-8"))
    return tutorial_steps(text, TAG, internal=True)


class WorkflowGuideTests(unittest.TestCase):
    def test_quickstart_verifies_the_shipped_release_helper(self):
        helper = ROOT / GUIDES / "prepare-release.sh"
        checksum = hashlib.sha256(helper.read_bytes()).hexdigest()
        for lang in LANGUAGES:
            with self.subTest(language=lang):
                guide_text = (helper.parent / NATIVE_DOCS[lang][1]).read_text(encoding="utf-8")
                self.assertIn("sha256sum --check -", guide_text)
                self.assertIn(f"/{TAG}/docs/guides/{TAG}/prepare-release.sh", guide_text)
                hashes = re.findall(r"\b[a-f0-9]{64}\b", guide_text)
                expected = [checksum]
                if TAG == "v0.5.0rc2-linux.21" and RELEASE["homepage_tag"] == TAG:
                    self.assertIn("--verify-env env", guide_text)
                    channel = ROOT / "channels" / TAG / "channel-manifest.json"
                    digest = json.loads(channel.read_bytes())["engine_sha256"]
                    self.assertIn(f"Verified installed engine: {RELEASE['engine_version']} {digest}", guide_text)
                    expected.append(digest)
                self.assertEqual(hashes, expected)

    def test_cli_reference_matches_the_current_parser_and_effective_defaults(self):
        source = (ENGINE / "docs/usage.md").read_text(encoding="utf-8")
        actual = source.split("<!-- cli-reference:start -->", 1)[1].split("<!-- cli-reference:end -->", 1)[0]
        self.assertEqual(actual.strip(), cli_reference(TAG))
        for command in ("predict", "models install", "archive verify", "retention plan"):
            with self.subTest(command=command):
                args = [*command.split(), "--help"]
                result = subprocess.run([sys.executable, "-B", "-m", "incfinder", *args],
                                        cwd=ENGINE, capture_output=True, text=True)
                if command == "predict":
                    self.assertEqual(result.returncode, 0)
                    self.assertIn("incfinder predict", result.stdout)
                    self.assertIn("### `incfinder predict`", actual)
                else:
                    self.assertEqual(result.returncode, 2)
                    self.assertNotIn(f"### `incfinder {command}`", actual)
                    private = subprocess.run([sys.executable, "-B", "-m", "ntv3_tsrf.maintenance", *args],
                                             cwd=ENGINE, capture_output=True, text=True, check=True)
                    self.assertIn(command, private.stdout)

    def test_web_home_links_stay_in_the_selected_language(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        ids = re.findall(r'\bid="([^"]+)"', html)
        self.assertEqual(len(ids), len(set(ids)))
        for lang in LANGUAGES:
            article = html.split(f'<article lang="{lang}"', 1)[1].split("</article>", 1)[0]
            for name in ("conda-install", "incfinder-check", "weighted", "native-archive"):
                with self.subTest(language=lang, section=name):
                    self.assertIn(f'href="#current-{lang}-{name}"', article)
                    self.assertIn(f'id="current-{lang}-{name}"', article)
                    self.assertIn(f"](#{name})", guide(lang))

    def test_home_links_operating_steps_and_length_examples(self):
        contract = json.loads((ENGINE / "config/contract.json").read_bytes())
        limits = contract["validated_length_bp"]
        default = inspect.signature(predict).parameters["max_length"].default
        for size, maximum, opt_in, expected in LENGTH_EXAMPLES:
            facts = {"length_max": size, "outside_count": int(not limits[0] <= size <= limits[1])}
            with self.subTest(size=size, maximum=maximum, opt_in=opt_in):
                if expected:
                    check_input_range(facts, limits, maximum or default, opt_in)
                else:
                    with self.assertRaises(ValueError):
                        check_input_range(facts, limits, maximum or default, opt_in)
        shared_steps = []
        usage = ROOT / GUIDES / "cli.md"
        self.assertIn('<a id="cli-reference"></a>', usage.read_text(encoding="utf-8"))
        for lang in LANGUAGES:
            for versioned in (False, True):
                match = re.search(r"\]\(([^)]+)#cli-reference\)", guide(lang, versioned=versioned))
                self.assertIsNotNone(match)
                base = ROOT / GUIDES if versioned else ROOT
                self.assertEqual((base / match.group(1)).resolve(), usage.resolve())
            self.assertIn(f"docs/guides/{TAG}/cli.md#cli-reference", guide(lang, web=True))
            native = (ROOT / GUIDES / NATIVE_DOCS[lang][0]).read_text(encoding="utf-8")
            self.assertIn("--length-mode weighted", native)
            self.assertIn("--length-mode direct", native)
            self.assertIn(length_table(lang), (ROOT / GUIDES / NATIVE_DOCS[lang][4]).read_text(encoding="utf-8"))
            shared_steps.append(tutorial_steps(guide(lang), TAG))
            with self.assertRaises(ValueError):
                tutorial_steps(guide(lang).replace("--length-mode weighted", "--option-does-not-exist weighted"), TAG)
        self.assertEqual(*shared_steps)

    def test_bilingual_steps_and_expected_results_match(self):
        english = comparable_steps(tutorial_steps(guide("en"), TAG))
        chinese = comparable_steps(tutorial_steps(guide("zh-CN"), TAG))
        self.assertEqual(list(english.items()), list(chinese.items()))
        self.assertEqual(list(english), [
            "workspace", "clone", "zip-download", "unzip", "helper", "conda-download",
            "conda-install", "activate", "login", "models", "reconnect", "check",
            "prepare-input", "weighted-run", "list-output", "read-run",
        ])
        self.assertEqual(english["workspace"][2], "mkdir IncFinder && cd IncFinder")
        self.assertEqual(english["activate"][2], 'source "$(conda info --base)/etc/profile.d/conda.sh" &&\n'
                                                '  source ./tutorial.sh')
        self.assertEqual(english["reconnect"][2], english["activate"][2])
        self.assertEqual(english["login"][2], "hf auth login")
        self.assertEqual(english["models"][2], "bash ./tutorial.sh models")
        self.assertEqual(english["check"][2], "incfinder version &&\n  bash ./tutorial.sh check")
        self.assertIn("CSV 4 x 42", english["read-run"][1])
        self.assertNotIn("--allow-encoder-drift", english["weighted-run"][2])

    def test_guide_rejects_unknown_option_wrong_tag_and_broken_anchor(self):
        for lang in LANGUAGES:
            home = guide(lang)
            for old, new in (("--length-mode weighted", "--no-such-option weighted"),
                             (f"--branch {TAG}", "--branch v0.invalid"),
                             (f"/archive/refs/tags/{TAG}.zip", "/archive/refs/tags/v0.invalid.zip"),
                             (f"IncFinder_showcase-{TAG[1:]} source", f"IncFinder_showcase-{TAG} source"),
                             (f"source/docs/guides/{TAG}/", "source/docs/guides/v0.invalid/"),
                             ("](#incfinder-check)", "](#missing-check)"),
                             ("](#weighted)", "](#missing-input)"),
                             ("needs:conda-download", "needs:missing-step")):
                with self.subTest(lang=lang, old=old):
                    self.assertIn(old, home)
                    with self.assertRaises(ValueError):
                        tutorial_steps(home.replace(old, new), TAG)

    def test_research_workflow_separates_state_queries_replay_and_archive_models(self):
        steps = research_steps()
        self.assertIn("--dry-run", steps["replay-plan"][2])
        self.assertNotIn("--dry-run", steps["replay"][2])
        self.assertIn("incfinder compare", steps["compare"][2])
        self.assertIn("--external-mode copy", steps["archive-create"][2])
        archive = steps["archive-verify"][2].split("incfinder reproduce", 1)[1]
        self.assertIn('--model-dir "$models"', archive)
        for token in ("load_run_record", "load_run_events"):
            self.assertIn(token, steps["query"][2])
        for token in ("rebuild_run_state", "reconcile_run"):
            self.assertNotIn(token, steps["query"][2])

    def test_research_receipt_contains_only_the_manifest_digest(self):
        block = research_steps()["predict"][2]
        receipt_code = block.split("<<'PY'\n", 1)[1].split("\nPY", 1)[0]
        with tempfile.TemporaryDirectory() as tmp:
            study = Path(tmp)
            output = study / "source"
            audit = output / "details/07_provenance"
            audit.mkdir(parents=True)
            (audit / "run_summary.json").write_text('{"run_id":"fixture"}', encoding="utf-8")
            manifest = b'{"artifacts":[]}\n'
            digest = hashlib.sha256(manifest).hexdigest()
            (audit / "artifact_manifest.json").write_bytes(manifest)
            (audit / "artifact_manifest.sha256").write_text(
                f"{digest}  artifact_manifest.json\n", encoding="ascii")
            subprocess.run([sys.executable, "-B", "-", str(study)], input=receipt_code,
                           text=True, capture_output=True, check=True)
            receipt = json.loads((study / "source-receipt.json").read_bytes())
            self.assertEqual(receipt["manifest_sha256"], digest)

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux run journals require flock")
    def test_query_prints_only_verified_published_results_and_never_writes(self):
        from ntv3_tsrf.run_record import RunRecord

        script = research_steps()["query"][2]
        code = script.split("<<'PY'\n", 1)[1].split("\nPY", 1)[0]
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, INCFINDER_RUN_DIR=str(folder / "journal")))
        output = folder / "publication outside study"
        audit = output / "details/07_provenance"
        audit.mkdir(parents=True)
        with RunRecord("api") as run:
            def query(check=True):
                journal_files = (run.path, run.path.parent / "run.sqlite3")
                before = [p.read_bytes() for p in journal_files]
                result = subprocess.run([sys.executable, "-B", "-", run.run_id], cwd=ENGINE, input=code,
                                        text=True, capture_output=True, check=check)
                self.assertEqual(before, [p.read_bytes() for p in journal_files])
                return result

            live = json.loads(query().stdout)
            self.assertEqual((live["publication_status"], live["available_outputs"]), ("no_verified_publication", []))
            run.data["parameters"] = {"output": {"value": str(output), "source": "explicit"}}
            for stage in ("paths", "assets", "staging", "prediction_contract"):
                run.enter_stage(stage)
            hashes = {}
            paths = {"sequence_results.csv": "sequence_results.csv",
                     "inc_results.csv": "scoring/inc_results.csv",
                     "probabilities.npz": "details/03_prediction/probabilities.npz"}
            for name in paths:
                data = name.encode()
                target = output / paths[name]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                hashes[name] = hashlib.sha256(data).hexdigest()
            summary = audit / "run_summary.json"
            summary.write_text(json.dumps({"run_id": run.run_id, "outputs": hashes, "result_paths": paths, "delivery": {
                "requested_formats": ["csv", "npz", "xlsx"], "produced_formats": ["csv", "npz"],
                "report_status": "interrupted"}}), encoding="utf-8")
            digest = hashlib.sha256(b"{}").hexdigest()
            (audit / "artifact_manifest.json").write_bytes(b"{}")
            (audit / "artifact_manifest.sha256").write_text(f"{digest}  artifact_manifest.json\n", encoding="ascii")
            run.seal_computation(output, digest)
            run.enter_stage("result_validation")
            run.prepare_publication(summary, artifact_manifest_sha256=digest, report_status="interrupted")
            self.assertEqual(json.loads(query().stdout)["publication_status"], "no_verified_publication")
            run.succeed()
            partial = json.loads(query().stdout)
            self.assertEqual(partial["status"], "interrupted")
            self.assertEqual(partial["missing_formats"], ["xlsx"])
            self.assertEqual(partial["available_outputs"], [str(output / paths[name]) for name in hashes])
            (output / paths["inc_results.csv"]).write_bytes(b"changed")
            self.assertIn("Published output SHA-256 mismatch", query(check=False).stderr)
            summary.write_text("{}", encoding="utf-8")
            self.assertIn("Published run summary SHA-256 mismatch", query(check=False).stderr)
