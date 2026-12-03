"""Keep both user guides tied to the release's output and scientific contracts."""

import json
import re
import unittest

from pages import GUIDES, LANGUAGES, ROOT, TAG, guide


class ResultGuideTests(unittest.TestCase):
    def test_first_result_links_to_the_scientific_scope_and_dictionary(self):
        engine = ROOT / "NT_V3_650M_TSRF_SW"
        scope = json.loads((engine / "config/deployment_status.json").read_bytes())
        status = scope["release_status"]
        equivalence = scope["new_sequence_scientific_equivalence"]
        flag = scope["raw_input_requires_flag"]
        launcher = (ROOT / "launcher/incfinder-start").read_text(encoding="utf-8")
        result_text = launcher.split("Incomplete export.", 1)[1].split("case ", 1)[0]
        for token in (flag, status, equivalence, "run_summary.json"):
            self.assertIn(token, result_text)

        for lang in LANGUAGES:
            dictionary = ROOT / f"docs/PACKAGE-TABLES.{lang}.md"
            self.assertIn('<a id="outputs"></a>', dictionary.read_text(encoding="utf-8"))
            for versioned in (False, True):
                with self.subTest(lang=lang, versioned=versioned):
                    home = guide(lang, versioned=versioned)
                    result = home.split("Official example verified: 2/2", 1)[1].split('<a id="native-input">', 1)[0]
                    for token in (flag, status, equivalence, "execution_status=PASS", "run_summary.json"):
                        self.assertIn(token, result)
                    link = re.search(r"\]\(([^)]+)#outputs\)", result)
                    self.assertIsNotNone(link)
                    location = ROOT / GUIDES if versioned else ROOT
                    self.assertEqual((location / link.group(1)).resolve(), dictionary.resolve())
            self.assertIn(f"/blob/{TAG}/docs/{dictionary.name}#outputs", guide(lang, web=True))

    def test_sidecars_and_annotations_match_the_published_output_contract(self):
        from guide_reference import sidecar_table
        from ntv3_tsrf.output_metadata import INPUT_ANNOTATIONS, RESULT_FILES
        for lang in LANGUAGES:
            dictionary = (ROOT / f"docs/PACKAGE-TABLES.{lang}.md").read_text(encoding="utf-8")
            self.assertIn(sidecar_table(lang), dictionary)
            paired = dict(re.findall(r"^\| `([^`]+)` \| `([^`]+\.metadata\.json)` \|$", dictionary, re.M))
            self.assertEqual(paired, {name: name + ".metadata.json" for name in RESULT_FILES})
            for value in ("0.5.0rc2.post5", "schema 2", INPUT_ANNOTATIONS, "artifact_manifest.json", "row_index"):
                self.assertIn(value, sidecar_table(lang))
            self.assertNotIn(INPUT_ANNOTATIONS, paired)

    def test_dictionary_examples_agree_with_the_frozen_contract(self):
        engine = ROOT / "NT_V3_650M_TSRF_SW"
        fixture = engine / "tests/fixtures"
        labels = json.loads((engine / "config/contract.json").read_bytes())["labels"]
        states = json.loads((engine / "config/output_contract.json").read_bytes())["internal_status_values"]
        modes = json.loads((fixture / "expected_output_rc2.json").read_bytes())["modes"]
        records = json.loads((fixture / "features.json").read_bytes())["records"]
        indices = {record["header"]: record["row_index"] for record in records}
        row_pattern = r"^\| `(test_[^`]+)` \| `(ct|u05)` \| ([01]) \| `([^`]+)` \| `([^`]+)` \|$"

        for lang in LANGUAGES:
            text = (ROOT / f"docs/PACKAGE-TABLES.{lang}.md").read_text(encoding="utf-8")
            # Both install layouts ship these guides. Source-only references must resolve online.
            bundled = {ROOT / name for name in LANGUAGES.values()}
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
