"""Verify the named check on the isolated GitHub ruleset proof branch."""

from pathlib import Path
import unittest


class RequiredCheckProbeTests(unittest.TestCase):
    def test_required_job_name(self):
        workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "distribution.yml"
        expected = "name: Intentional failure to prove the main required check"
        lines = workflow.read_text(encoding="utf-8").splitlines()
        self.assertIn(expected, [line.strip() for line in lines],
                      "Intentional assertion failure in the isolated ruleset proof")
