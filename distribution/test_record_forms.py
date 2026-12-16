"""Discover each metadata form and exercise it through the public parser."""

from contextlib import redirect_stderr, redirect_stdout
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "provenance/check_records.py"
SPEC = importlib.util.spec_from_file_location("public_forms", SOURCE)
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


class FormTests(unittest.TestCase):
    def test_examples_and_cli(self):
        required = {"B01", "B03", "B04", "W01", "W02", "W03", "E01", "E02", "E03"}
        self.assertFalse(required.difference(tool.FORMS), "Missing a required registration form")
        with TemporaryDirectory() as folder:
            path = Path(folder) / "table.tsv"
            for key in tool.FORMS:
                with self.subTest(form=key):
                    module = tool.form(key)
                    raw = tool.render(module, module.EXAMPLE)
                    path.write_bytes(raw)
                    with redirect_stdout(io.StringIO()) as stream:
                        tool.main([key, str(path)])
                    report = json.loads(stream.getvalue())
                    self.assertEqual(report["rows"], len(module.EXAMPLE))
                    self.assertEqual(report["table_sha256"], hashlib.sha256(raw).hexdigest())
                    self.assertEqual(report["scope"], "declared metadata only")

    def test_invalid_semantics(self):
        for key in tool.FORMS:
            module = tool.form(key)
            self.assertGreaterEqual(len(module.INVALID), 3)
            for index, rows in enumerate(module.INVALID):
                with self.subTest(form=key, case=index), self.assertRaises(ValueError):
                    tool.check(key, tool.render(module, rows))

    def test_corrupt_or_empty_tables(self):
        for key in tool.FORMS:
            module = tool.form(key)
            header = tool.render(module, [])
            for data in (header, header + b"only_one\n", b"duplicate\tduplicate\nx\ty\n"):
                with self.subTest(form=key), self.assertRaises(ValueError):
                    tool.check(key, data)

    def test_no_success_summary_on_error(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bad.tsv"
            path.write_bytes(b"missing\n")
            for key in tool.FORMS:
                with self.subTest(form=key), redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as error:
                        tool.main([key, str(path)])
                    self.assertEqual(error.exception.code, 2)
                    self.assertEqual(out.getvalue(), "")
