"""Check destination guards with inert files and no running backend."""

from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch


def inventory(root):
    return {
        path.relative_to(root): None if path.is_dir() else sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
    }


class ProtectedOutputTests(unittest.TestCase):
    def test_rejected_destinations_leave_the_whole_tree_unchanged(self):
        engine = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
        with patch.object(sys, "path", [str(engine), *sys.path]):
            from ntv3_tsrf import api, prediction_inputs, resources

        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        source, models, package, code = (root / name for name in ("in", "models", "assets", "lib"))
        source.mkdir()
        item = source / "placeholder.fa"
        item.write_bytes(b"opaque")
        guards = {
            models: "model directory",
            package / "config": "software root",
            code / "ntv3_tsrf": "installed package",
        }
        for directory in guards:
            directory.mkdir(parents=True)
            (directory / "sentinel").write_bytes(b"keep")
        self.enterContext(patch.multiple(resources, ROOT=package, CODE_ROOT=code, INSTALLED=True))
        backend = Mock(side_effect=AssertionError("backend called for a protected destination"))
        before = inventory(root)
        for directory, reason in guards.items():
            options = {"output": directory / "new" / "result", "model_dir": models}
            with self.subTest(directory=directory.name, route="file preflight"):
                with self.assertRaisesRegex(ValueError, reason):
                    api._dry_run(input=item, **options)
                self.assertEqual(inventory(root), before)
            for preview in (False, True):
                with self.subTest(directory=directory.name, route="batch", preview=preview):
                    with self.assertRaisesRegex(ValueError, reason):
                        prediction_inputs.prediction_request(
                            dict(options, input=source), backend, dry_run=preview
                        )
                    self.assertEqual(inventory(root), before)
        backend.assert_not_called()

        # A sibling whose name shares the prefix is outside the protected directory.
        allowed = root / "models-copy"
        report, status = prediction_inputs.prediction_request(
            {"input": source, "output": allowed, "model_dir": models},
            lambda _: {"status": prediction_inputs.SKIPPED, "record_count": 1},
        )
        self.assertEqual((status, report["counts"]["SKIPPED"]), (0, 1))
        self.assertTrue((allowed / "runs.tsv").is_file())
