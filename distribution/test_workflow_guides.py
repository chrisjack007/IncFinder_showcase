"""Exercise release-specific tutorial markup, current CLI options and scientific prerequisites."""

import subprocess
import sys
import unittest

from guide_reference import ENGINE, cli_reference, tutorial_steps
from pages import GUIDES, LANGUAGES, ROOT, TAG, guide


class WorkflowGuideTests(unittest.TestCase):
    def test_cli_reference_matches_the_current_parser_and_effective_defaults(self):
        source = (ENGINE / "docs/usage.md").read_text(encoding="utf-8")
        actual = source.split("<!-- cli-reference:start -->", 1)[1].split("<!-- cli-reference:end -->", 1)[0]
        self.assertEqual(actual.strip(), cli_reference(TAG))
        for command in ("models install", "archive verify", "retention plan"):
            with self.subTest(command=command):
                result = subprocess.run([sys.executable, "-B", "-m", "incfinder", *command.split(), "--help"],
                                        cwd=ENGINE, capture_output=True, text=True, check=True)
                self.assertIn(f"incfinder {command}", result.stdout)
                self.assertIn(f"### `incfinder {command}`", actual)

    def test_bilingual_steps_and_expected_results_match(self):
        english = tutorial_steps(guide("en"), TAG)
        chinese = tutorial_steps(guide("zh-CN"), TAG)
        self.assertEqual(english, chinese)
        self.assertIn("Official example verified: 2/2", english["launcher-example"][1])
        self.assertIn("--allow-encoder-drift", english["conda-predict"][2])

    def test_guide_rejects_unknown_option_wrong_tag_and_broken_anchor(self):
        for lang in LANGUAGES:
            home = guide(lang)
            for old, new in (("--threshold-mode ct", "--no-such-option ct"),
                             (f"/releases/download/{TAG}", "/releases/download/v0.invalid"),
                             ("](#native-input)", "](#missing-input)"),
                             ("needs:launcher-platform", "needs:missing-step")):
                with self.subTest(lang=lang, old=old):
                    self.assertIn(old, home)
                    with self.assertRaises(ValueError):
                        tutorial_steps(home.replace(old, new), TAG)

    def test_research_workflow_separates_state_queries_replay_and_archive_models(self):
        research = (ROOT / GUIDES / "research.md").read_text(encoding="utf-8")
        steps = tutorial_steps(research, TAG)
        self.assertIn("artifact_manifest.sha256", steps["predict"][2])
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
