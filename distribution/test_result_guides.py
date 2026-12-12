"""Keep both user guides tied to the release's output and scientific contracts."""

import hashlib
from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch

import pages
import json
import re
import unittest

from pages import GUIDES, LANGUAGES, RELEASE, ROOT, TAG, guide


class ResultGuideTests(unittest.TestCase):
    def test_changed_cli_help_only_refreshes_active_guides(self):
        def inventory(base=ROOT):
            folders = [base / "docs/history", base / "docs/archive", base / "docs/guides"]
            return {
                path.relative_to(base).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                for folder in folders
                for path in folder.rglob("*")
                if path.is_file() and not path.is_relative_to(base / GUIDES)
            }

        before = inventory()
        self.assertTrue(before)
        marker = "simulated-help-update"
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = Path(tmp)
            for folder in [
                "docs",
                "distribution",
                "launcher",
                ".github/workflows",
                "NT_V3_650M_TSRF_SW/docs",
            ]:
                shutil.copytree(ROOT / folder, sandbox / folder)
            for name in (*LANGUAGES.values(), "index.html"):
                shutil.copyfile(ROOT / name, sandbox / name)
            reference = pages.cli_reference(TAG) + "\n" + marker
            with (
                patch.object(pages, "ROOT", sandbox),
                patch.object(pages, "ENGINE", sandbox / "NT_V3_650M_TSRF_SW"),
                patch.object(pages, "cli_reference", return_value=reference),
            ):
                pages.render()
            self.assertIn(marker, (sandbox / GUIDES / "cli.md").read_text(encoding="utf-8"))
            self.assertIn(
                marker, (sandbox / "NT_V3_650M_TSRF_SW/docs/usage.md").read_text(encoding="utf-8")
            )
            self.assertEqual(before, inventory(sandbox))

    def test_first_result_links_to_the_scientific_scope_and_dictionary(self):
        engine = ROOT / "NT_V3_650M_TSRF_SW"
        scope = json.loads((engine / "config/deployment_status.json").read_bytes())
        status = scope["release_status"]
        equivalence = scope["new_sequence_scientific_equivalence"]
        self.assertIsNone(scope["raw_input_requires_flag"])
        self.assertEqual(status, "VERSION_REPEATABILITY_CHECK")
        for lang in LANGUAGES:
            dictionary = ROOT / f"docs/PACKAGE-TABLES.{lang}.md"
            self.assertIn('<a id="outputs"></a>', dictionary.read_text(encoding="utf-8"))
            for versioned in (False, True):
                with self.subTest(lang=lang, versioned=versioned):
                    home = guide(lang, versioned=versioned)
                    result = home.split("2/2 OK", 1)[1].split('<a id="weighted">', 1)[0]
                    self.assertNotIn("--allow-encoder-drift", home)
                    self.assertNotIn("RESEARCH_PREVIEW", home)
                    for token in (equivalence, "execution_status=PASS", "run_summary.json"):
                        self.assertIn(token, result)
                    link = re.search(r"\]\(([^)]+)#outputs\)", result)
                    self.assertIsNotNone(link)
                    location = ROOT / GUIDES if versioned else ROOT
                    self.assertEqual((location / link.group(1)).resolve(), dictionary.resolve())
            self.assertIn(f"docs/{dictionary.name}#outputs", guide(lang, web=True))

    def test_main_tables_and_weighted_counts_across_reader_guides(self):
        required = {
            "inc_results.csv", "sequence_results.csv", "predicted_label_count", "predicted_records",
            "incomplete", "skipped_below_minimum", "duplicates",
        }
        sheets = {"Stage1", "Stage2_probability", "Inc_prediction", "Inc_result", "Sequence_results"}
        for lang in LANGUAGES:
            dictionary = ROOT / f"docs/PACKAGE-TABLES.{lang}.md"
            operating = ROOT / GUIDES / f"operating.{lang}.md"
            quickstart = ROOT / GUIDES / f"quickstart.{lang}.md"
            cards = [base / f"docs/MODEL_CARD.{lang}.md" for base in (ROOT, pages.ENGINE)]
            for path in (dictionary, operating, quickstart, *cards):
                with self.subTest(path=path):
                    text = path.read_text(encoding="utf-8")
                    # Count names also appear together in an inline arithmetic expression.
                    code = re.findall(r"`([^`\n]+)`", text)
                    tokens = set(" ".join(code).split())
                    self.assertFalse(required - tokens, required - tokens)
                    if path in (quickstart, operating):
                        self.assertIn("Output:", code)
                        self.assertIn("Main table:", code)
                    if path not in cards:
                        self.assertFalse(sheets - tokens, sheets - tokens)
                    if path in (dictionary, operating):
                        self.assertIn("| `direct` | `inc_results.csv` | `Inc_result` |", text)
                        self.assertIn("| `weighted` | `sequence_results.csv` | `Sequence_results` |", text)
                        self.assertIn(
                            "record_count = predicted_records + incomplete + skipped_below_minimum",
                            code,
                        )

    def test_sidecars_and_annotations_match_the_published_output_contract(self):
        from guide_reference import sidecar_table
        from ntv3_tsrf.output_metadata import INPUT_ANNOTATIONS, RESULT_FILES

        for lang in LANGUAGES:
            dictionary = (ROOT / f"docs/PACKAGE-TABLES.{lang}.md").read_text(encoding="utf-8")
            self.assertIn(sidecar_table(lang), dictionary)
            paired = dict(
                re.findall(r"^\| `([^`]+)` \| `([^`]+\.metadata\.json)` \|$", dictionary, re.M)
            )
            self.assertEqual(paired, {name: name + ".metadata.json" for name in RESULT_FILES})
            for value in (
                RELEASE["engine_version"],
                "schema 2",
                INPUT_ANNOTATIONS,
                "artifact_manifest.json",
                "row_index",
            ):
                self.assertIn(value, sidecar_table(lang))
            self.assertNotIn(INPUT_ANNOTATIONS, paired)

    def test_dictionary_examples_agree_with_the_frozen_contract(self):
        engine = ROOT / "NT_V3_650M_TSRF_SW"
        fixture = engine / "tests/fixtures"
        labels = json.loads((engine / "config/contract.json").read_bytes())["labels"]
        states = json.loads((engine / "config/output_contract.json").read_bytes())[
            "internal_status_values"
        ]
        modes = json.loads((fixture / "expected_output_rc2.json").read_bytes())["modes"]
        records = json.loads((fixture / "features.json").read_bytes())["records"]
        indices = {record["header"]: record["row_index"] for record in records}
        row_pattern = r"^\| `(test_[^`]+)` \| `(ct|u05)` \| ([01]) \| `([^`]+)` \| `([^`]+)` \|$"

        for lang in LANGUAGES:
            text = (ROOT / f"docs/PACKAGE-TABLES.{lang}.md").read_text(encoding="utf-8")
            # Both install layouts ship these guides. Source-only references must resolve online.
            bundled = {ROOT / name for name in LANGUAGES.values()}
            bundled.add(ROOT / GUIDES / "cli.md")
            self.assertIn(f"(guides/{TAG}/cli.md)", text)
            self.assertTrue((ROOT / GUIDES / "cli.md").is_file())
            bundled.update(ROOT / f"docs/PACKAGE-TABLES.{language}.md" for language in LANGUAGES)
            for target in re.findall(r"\]\(([^)]+)\)", text):
                file = target.split("#", 1)[0]
                if file and not file.startswith("https://"):
                    self.assertIn((ROOT / "docs" / file).resolve(), bundled, target)

            examples = re.findall(row_pattern, text, flags=re.MULTILINE)
            self.assertEqual({row[3] for row in examples}, set(states))
            for header, mode, gate, state, result in examples:
                with self.subTest(lang=lang, header=header, mode=mode):
                    row = indices[header]
                    reference = modes[mode]
                    calls = [label for label, on in zip(labels, reference["labels"][row]) if on]
                    self.assertEqual(int(gate), int(reference["gate"][row]))
                    self.assertEqual(state, reference["internal_status"][row])
                    self.assertEqual(result, ";".join(calls) or "Inc Unclassified")
