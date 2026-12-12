"""Exercise replay admission only, with placeholder archive and device metadata."""

import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class ReplayEligibilityTests(unittest.TestCase):
    def setUp(self):
        engine = Path(__file__).resolve().parents[1] / "NT_V3_650M_TSRF_SW"
        self.enterContext(patch.object(sys, "path", [str(engine), *sys.path]))
        from ntv3_tsrf import reproduction, research_archive

        self.replay = reproduction
        self.archive = research_archive
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.source = root / "archive"
        self.source.mkdir()
        (self.source / "archive_manifest.json").write_bytes(b"{}")
        self.output = root / "uncreated"
        roles = ("features", "feature_metadata")
        self.view = SimpleNamespace(
            root=self.source / "payload",
            paths={},
            missing={},
            summary={
                "prediction": {"threshold_mode": "ct"},
                "embedding_device": "cuda",
                "delivery": {"requested_formats": ["csv", "npz", "xlsx"]},
            },
            manifest={
                "run_id": "placeholder",
                "model_manifest_sha256": "1" * 64,
                "artifacts": [
                    {"role": role, "stage": "embedding", "artifact_id": role, "storage": "retained"}
                    for role in roles
                ],
            },
        )
        self.snapshot = {
            "entry": "sequence",
            "parent_run_id": None,
            "parameters": {
                "device": "cuda",
                "threshold_mode": "ct",
                "length_mode": "direct",
                "output_formats": ["csv", "npz", "xlsx"],
                **dict.fromkeys(reproduction.INTEGER_SETTINGS, 1),
                **dict.fromkeys(reproduction.FLAG_SETTINGS, False),
            },
        }
        self.receipt = {
            "source_manifest_sha256": "0" * 64,
            "source_run_id": self.view.manifest["run_id"],
            "members": {"item": {}},
            "privacy": {},
            "licenses": {},
            "replay": self.snapshot,
        }
        # Archive loading and resource compatibility are separate checks. No local
        # publication can rescue missing metadata in this relocated archive.
        self.enterContext(
            patch.object(
                research_archive,
                "load_research_archive",
                return_value=(self.receipt, self.view, "2" * 64),
            )
        )
        self.enterContext(patch.object(research_archive, "_asset_requirements", return_value={}))
        self.enterContext(patch.object(reproduction, "_published_run", side_effect=ValueError))
        self.enterContext(patch.object(reproduction, "_compatible"))
        for name in ("_required", "_dry_run", "_predict"):
            self.enterContext(patch.object(reproduction, name, side_effect=AssertionError(name)))

    def check_blocked(self, reason):
        report = self.archive.verify_research_archive(self.source)
        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["parameters_recorded"], self.receipt["replay"] is not None)
        self.assertEqual(report["model_status"], "external_required")
        with self.assertRaisesRegex(ValueError, reason):
            self.replay.reproduce(self.source, self.output, dry_run=True)
        self.assertFalse(self.output.exists())

    def test_verified_archive_without_settings_is_not_replayable(self):
        self.receipt["replay"] = None
        self.check_blocked("lacks a verified replay parameter snapshot")

    def test_recorded_settings_without_precision_are_readable_but_not_replayable(self):
        self.assertIs(self.replay._validate_snapshot(self.view, self.snapshot), self.snapshot)
        self.check_blocked("CUDA precision is unknown")

    def test_precision_must_match_settings_summary_and_device_metadata(self):
        key = self.replay.PRECISION
        for forced in (True, False):
            with self.subTest(forced=forced):
                self.snapshot["parameters"][key] = forced
                self.view.summary[key] = forced
                hardware = {"cudnn_allow_tf32": not forced}
                self.view.summary["encoder_hardware"] = hardware
                self.assertIs(
                    self.replay._validate_snapshot(self.view, self.snapshot), self.snapshot
                )
                hardware["cudnn_allow_tf32"] = forced
                with self.assertRaisesRegex(ValueError, "CUDA precision conflicts"):
                    self.replay._validate_snapshot(self.view, self.snapshot)
                hardware.clear()
                self.view.summary[key] = not forced
                with self.assertRaisesRegex(ValueError, "CUDA precision conflicts"):
                    self.replay._validate_snapshot(self.view, self.snapshot)

    def test_runtime_override_cannot_silently_replace_recorded_precision(self):
        key = self.replay.PRECISION
        self.snapshot["parameters"][key] = self.view.summary[key] = False
        self.replay._validate_snapshot(self.view, self.snapshot)
        with patch.dict(os.environ, NVIDIA_TF32_OVERRIDE="0"):
            self.check_blocked("conflicts with the recorded CUDA precision")
