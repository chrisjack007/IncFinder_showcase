"""Check file and Run identities with placeholder bytes, independent of numerical checks."""

from io import BytesIO
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

import repeatability as gate


class RepeatabilityIdentityTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.bundle = self.root / "placeholder.tar.gz"
        inner = b"opaque inner package"
        self.package_digest = gate.digest(inner)
        member = tarfile.TarInfo(
            f"incfinder-{gate.VERSION}/dist/channel/noarch/incfinder-{gate.VERSION}-py_0.conda"
        )
        member.size = len(inner)
        with tarfile.open(self.bundle, "w:gz") as archive:
            archive.addfile(member, BytesIO(inner))

        self.item = b"opaque placeholder"
        policy = {"fasta_sha256": gate.digest(self.item)}
        rules = self.root / "policy.json"
        gate.save(rules, policy)
        self.enterContext(patch.object(gate, "RULES", rules))
        self.enterContext(patch.object(gate, "RULE", policy))
        # Keep the publisher's real file, package, registration and cross-pair checks.
        # No software is installed and the contents are never interpreted as arrays.
        self.checks = {key: {"equal": True} for key in gate.CHECKS}
        self.enterContext(patch.object(gate, "evaluate", return_value=self.checks))
        self.enterContext(
            patch.object(
                gate,
                "verify_runtime",
                side_effect=lambda _, version, deps: {"sha256": gate.digest(version.encode())},
            )
        )
        self.first = self.pair("3.11")
        self.second = self.pair("3.12")

    def pair(self, minor):
        folder = self.root / ("py" + minor.replace(".", ""))
        folder.mkdir()
        (folder / "acceptance.fasta").write_bytes(self.item)
        gate.save(
            folder / "dependencies.json", [{"name": "incfinder", "sha256": self.package_digest}]
        )
        gate.save(folder / "comparison.json", {"pair": minor})
        gate.save(
            folder / "registration.json",
            {
                "python_minor": minor,
                "version": gate.VERSION,
                "tag": gate.TAG,
                "bundle_sha256": gate.sha(self.bundle),
                "conda_sha256": self.package_digest,
                "rules_sha256": gate.sha(gate.RULES),
                "policy": gate.RULE,
                "checker_sha256": gate.sha(Path(gate.__file__)),
                "dependencies_sha256": gate.sha(folder / "dependencies.json"),
                "linux_lock_sha256": gate.digest(minor.encode()),
            },
        )
        runs = []
        for index in (1, 2):
            files = {}
            for name in gate.REQUIRED_OUTPUTS:
                path = folder / f"run{index}" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f"placeholder {minor} {index} {name}".encode())
                files[name] = gate.sha(path)
            runs.append({"run_id": str(uuid4()), "files": files})
        gate.save(
            folder / "repeatability.json",
            {
                "registration_sha256": gate.sha(folder / "registration.json"),
                "comparison_sha256": gate.sha(folder / "comparison.json"),
                "runs": runs,
                "status": "PASS",
                "checks": self.checks,
                "fragment_count": 4,
                "sequence_count": 3,
            },
        )
        return folder

    def test_distinct_ids_and_receipt_digests_are_returned(self):
        result = gate.verify_environments(self.root, self.bundle)
        self.assertEqual(result["bundle_sha256"], gate.sha(self.bundle))
        for minor, folder in (("3.11", self.first), ("3.12", self.second)):
            row = result["environments"][minor]
            path = folder / "repeatability.json"
            self.assertEqual(row["run_ids"], [item["run_id"] for item in gate.read(path)["runs"]])
            self.assertEqual(row["receipt_sha256"], gate.sha(path))

    def test_duplicate_id_within_or_across_pairs_is_rejected(self):
        target = self.second / "repeatability.json"
        for source in (self.second, self.first):
            with self.subTest(source=source.name):
                receipt = gate.read(target)
                receipt["runs"][1]["run_id"] = gate.read(source / "repeatability.json")["runs"][0][
                    "run_id"
                ]
                gate.save(target, receipt)
                with self.assertRaisesRegex(ValueError, "duplicate Run"):
                    gate.verify_environments(self.root, self.bundle)

    def test_retained_file_from_another_run_cannot_substitute_for_the_original(self):
        name = "details/07_provenance/run_summary.json"
        other = self.first / "run1" / name
        (self.first / "run2" / name).write_bytes(other.read_bytes())
        with self.assertRaisesRegex(ValueError, "retained outputs changed"):
            gate.verify_environments(self.root, self.bundle)

    def test_same_path_with_changed_bytes_invalidates_evidence(self):
        for path in (
            self.bundle,
            self.first / "comparison.json",
            self.first / "dependencies.json",
            self.first / "acceptance.fasta",
            gate.RULES,
        ):
            with self.subTest(member=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b" ")
                with self.assertRaisesRegex(ValueError, "evidence or build mismatch"):
                    gate.verify_environments(self.root, self.bundle)
                path.write_bytes(original)
