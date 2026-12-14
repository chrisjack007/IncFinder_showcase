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
        self.assertNotIn("new_sequence_scientific_equivalence", scope)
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
                    self.assertNotIn("NOT_ESTABLISHED", result)
                    for token in (
                        "sequence_results.csv",
                        "execution_status=PASS",
                        "details/07_provenance/run_summary.json",
                    ):
                        self.assertIn(token, result)
                    link = re.search(r"\]\(([^)]+)#outputs\)", result)
                    self.assertIsNotNone(link)
                    location = ROOT / GUIDES if versioned else ROOT
                    self.assertEqual((location / link.group(1)).resolve(), dictionary.resolve())
            self.assertIn(f"docs/{dictionary.name}#outputs", guide(lang, web=True))

    def test_main_tables_and_weighted_counts_across_reader_guides(self):
        required = {
            "inc_results.csv",
            "sequence_results.csv",
            "predicted_label_count",
            "predicted_records",
            "incomplete",
            "skipped_below_minimum",
            "duplicates",
        }
        sheets = {
            "Stage1",
            "Stage2_probability",
            "Inc_prediction",
            "Inc_result",
            "Sequence_results",
        }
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
                        self.assertIn("--summary", code)
                        self.assertIn("--json", code)
                    if path not in cards:
                        self.assertFalse(sheets - tokens, sheets - tokens)
                    if path in (dictionary, operating):
                        self.assertIn(
                            "| `direct` | `sequence_results.csv` | `Sequence_results` |", text
                        )
                        self.assertIn(
                            "| `weighted` | `sequence_results.csv` | `Sequence_results` |", text
                        )
                        self.assertIn(
                            "record_count = predicted_records + incomplete + skipped_below_minimum",
                            code,
                        )

    def test_sidecars_and_annotations_match_the_published_output_contract(self):
        from guide_reference import sidecar_table
        from ntv3_tsrf.result_layout import relative
        from ntv3_tsrf.output_metadata import (
            CURRENT_SCHEMA_VERSION,
            INPUT_ANNOTATIONS,
            RESULT_FILES,
        )

        contract = json.loads((pages.ENGINE / "config/output_contract.json").read_bytes())
        self.assertEqual(contract["schema_version"], CURRENT_SCHEMA_VERSION)
        arrays = contract["decision_arrays"]

        for lang in LANGUAGES:
            dictionary = (ROOT / f"docs/PACKAGE-TABLES.{lang}.md").read_text(encoding="utf-8")
            self.assertIn(sidecar_table(lang), dictionary)
            paired = dict(
                re.findall(r"^\| `([^`]+)` \| `([^`]+\.metadata\.json)` \|$", dictionary, re.M)
            )
            self.assertEqual(
                paired, {relative(name): relative(name + ".metadata.json") for name in RESULT_FILES}
            )
            for value in (
                RELEASE["engine_version"],
                f"schema {CURRENT_SCHEMA_VERSION}",
                "output_schema_version",
                "classification_policy_id",
                "output_contract_sha256",
                "metadata_schema_version=1",
                INPUT_ANNOTATIONS,
                "artifact_manifest.json",
                "row_index",
            ):
                self.assertIn(value, sidecar_table(lang))
            self.assertNotIn(INPUT_ANNOTATIONS, paired)
            for name in ("gate", "labels", "external_unclassified", "external_classified"):
                normal = arrays["normal"][name]
                partial = arrays["partial_failure"][name]
                self.assertIn(f"| `{name}` | `{normal}` | `{partial}` |", dictionary)

    def test_dictionary_separates_output_versions_and_partial_failures(self):
        for lang in LANGUAGES:
            with self.subTest(lang=lang):
                text = (ROOT / f"docs/PACKAGE-TABLES.{lang}.md").read_text(encoding="utf-8")
                versions = dict(re.findall(r"^\| (V\d+) \| (.+) \|$", text, re.M))
                self.assertIn("`--source-version v1`", versions["V1"])
                self.assertIn("/blob/v0.5.0rc2-linux.19/", versions["V2"])
                self.assertIn("`result_sha256`", versions["V3"])
                self.assertIn("`length_mode`", versions["V4"])
                for name in (
                    "failed_rows",
                    "internal_status=failed",
                    "NA",
                    "NaN",
                    "--restricted",
                    "scope=restricted",
                    "external_source=unverified",
                ):
                    self.assertIn(f"`{name}`", text)

    def test_dictionary_examples_agree_with_the_frozen_contract(self):
        engine = ROOT / "NT_V3_650M_TSRF_SW"
        fixture = engine / "tests/fixtures"
        labels = json.loads((engine / "config/contract.json").read_bytes())["labels"]
        # The frozen rc2 examples cover completed calls. Failure is a separate V3 state.
        legacy = json.loads((engine / "config/output_contract.v2.json").read_bytes())
        current = json.loads((engine / "config/output_contract.json").read_bytes())
        states = set(legacy["internal_status_values"])
        self.assertEqual(set(current["internal_status_values"]), states | {"failed"})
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
            self.assertEqual({row[3] for row in examples}, states)
            for header, mode, gate, state, result in examples:
                with self.subTest(lang=lang, header=header, mode=mode):
                    row = indices[header]
                    reference = modes[mode]
                    calls = [label for label, on in zip(labels, reference["labels"][row]) if on]
                    self.assertEqual(int(gate), int(reference["gate"][row]))
                    self.assertEqual(state, reference["internal_status"][row])
                    self.assertEqual(result, ";".join(calls) or "Inc Unclassified")
