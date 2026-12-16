"""Exercise public preflight and skip eligibility with an inert plan."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class SkipValidationTests(unittest.TestCase):
    def test_cli_preflight_and_api_skip_agree_on_worker_count(self):
        engine = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
        with patch.object(sys, "path", [str(engine), *sys.path]):
            from ntv3_tsrf import api, cli
            from ntv3_tsrf.prediction_inputs import SKIPPED

        root = Path(self.enterContext(TemporaryDirectory()))
        source, output, state = root / "placeholder.txt", root / "out", root / "state"
        source.touch()
        self.enterContext(patch.dict(os.environ, INCFINDER_RUN_DIR=str(state)))
        row = SimpleNamespace(
            row_index=0, record_id="item", length=1, status="skipped", reason="short"
        )
        plan = SimpleNamespace(fragments=(), records=[row], limits=(2, 3), input_sha256="0" * 64)
        self.enterContext(patch.object(api, "plan_input", return_value=plan))
        for name in ("worker", "verify_assets", "RunRecord", "survey_input"):
            self.enterContext(patch.object(api, name, side_effect=AssertionError(name)))

        options = dict(
            input=source, output=output, model_dir=root / "unused", length_mode="weighted"
        )
        command = [
            "predict",
            str(source),
            "--output",
            str(output),
            "--model-dir",
            str(options["model_dir"]),
            "--length-mode",
            "weighted",
            "--dry-run",
            "--jobs",
        ]
        for jobs in (0, -1, 1):
            with self.subTest(jobs=jobs):
                request = dict(options, jobs=jobs)
                early = api._weighted_skip_report(((), request), {}, None)
                stdout, stderr = StringIO(), StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = cli.main([*command, str(jobs)])
                if jobs < 1:
                    self.assertIsNone(early)
                    self.assertEqual(code, 2)
                    self.assertIn("jobs must be a positive integer", stderr.getvalue())
                    self.assertEqual(stdout.getvalue(), "")
                else:
                    self.assertEqual(code, 0)
                    self.assertEqual(json.loads(stdout.getvalue()), early)
                    self.assertEqual(early["status"], SKIPPED)
                    self.assertEqual(early["records"][0]["reason"], "short")
                self.assertFalse(output.exists())
                self.assertFalse(state.exists())
