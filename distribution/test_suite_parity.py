"""Exercise local/hosted comparison with synthetic metadata only."""

import ast
from copy import deepcopy
from pathlib import Path
import unittest

from compare_suite_receipts import REQUIRED, compare


class ParityTests(unittest.TestCase):
    def pair(self, suite="engine"):
        names = list(REQUIRED[suite])
        local = dict(schema=1, source_sha="1" * 40, tree="2" * 40, overlay_sha256="3" * 64,
                     run_id="local", run_attempt="1", diagnostics=[], platform="local", python="3.11",
                     discovered_ids=names, executed_ids=names.copy(), suite=suite,
                     cases={name: {"status": "PASS"} for name in names})
        hosted = dict(deepcopy(local), run_id="999", platform="hosted", python="3.12")
        return local, hosted

    def test_selected_cases_exist_in_discovery_roots(self):
        root = Path(__file__).resolve().parents[1]
        for suite, names in REQUIRED.items():
            folder = root / ("distribution" if suite == "distribution" else "NT_V3_650M_TSRF_SW/tests")
            for name in names:
                module, cls, method = name.split(".")
                tree = ast.parse((folder / (module + ".py")).read_bytes())
                self.assertEqual(1, sum(isinstance(node, ast.FunctionDef) and node.name == method
                                        for c in tree.body if isinstance(c, ast.ClassDef) and c.name == cls
                                        for node in c.body), name)

    def test_selected_checks_must_pass_on_both_sides(self):
        for suite in REQUIRED:
            left, right = self.pair(suite)
            self.assertTrue(compare(left, right)["passed"])
            for status in ("NOT_RUN", "SKIP", "ERROR", "FAIL"):
                right["cases"][REQUIRED[suite][0]]["status"] = status
                self.assertFalse(compare(left, right)["passed"])

    def test_missing_or_duplicate_execution(self):
        for field in ("discovered_ids", "executed_ids"):
            left, right = self.pair()
            value = left[field].pop()
            self.assertFalse(compare(left, right)["passed"])
            left[field].extend([value, value])
            self.assertFalse(compare(left, right)["passed"])

    def test_incomparable_receipts(self):
        left, right = self.pair()
        for change in (dict(tree="4" * 40), dict(overlay_sha256="f" * 64), dict(run_id="local"),
                       dict(suite="distribution"), dict(source_sha="5" * 40), dict(diagnostics=["error"])):
            with self.assertRaises(ValueError):
                compare(left, dict(right, **change))
