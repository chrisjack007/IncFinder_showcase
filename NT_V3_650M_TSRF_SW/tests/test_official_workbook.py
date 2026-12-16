"""Check the two native Linux examples, including independent XLSX mutations."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from openpyxl import load_workbook

from ntv3_tsrf.classify import decide, load_thresholds, write_tables
from ntv3_tsrf.common import read_json, write_json
from ntv3_tsrf.report import export_workbook
from ntv3_tsrf.sequence_io import ordered_identity, read_records
from ntv3_tsrf.sequence_table import write_direct


ENGINE = Path(__file__).resolve().parents[1]
REPO = ENGINE.parent
CHECK = runpy.run_path(str(REPO / "launcher/verify_example.py"))["verify_workbook"]


class OfficialWorkbookTests(unittest.TestCase):
    def test_both_workbooks_and_independent_cell_changes(self):
        reference = read_json(ENGINE / "examples/expected_outputs/raw_cpu.json")["platforms"]["linux"]["ct"]["arrays"]
        contract = read_json(ENGINE / "config/contract.json")
        tag = "v0.5.0rc2-linux.20"  # Source of the immutable FASTQ packaged in linux.21
        for kind, source in (("fasta", ENGINE / "examples/sample.fasta"),
                             ("fastq", REPO / "docs/guides" / tag / "examples/own-reads.fastq")):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as directory:
                out = Path(directory)
                p1, p2 = (np.array(reference[key], dtype="float32") for key in ("stage1", "stage2"))
                if kind == "fastq":
                    p1, p2 = p1[::-1], p2[::-1]
                decisions = decide(p1, p2, load_thresholds(contract))
                tables = write_tables(read_records(source), p1, p2, decisions, contract["labels"],
                                      out, "ct")
                write_json(out / "prediction.json", {"tables": tables, "label_order": contract["labels"],
                                                     "output_schema_version": 4})
                write_direct(out, ordered_identity(read_records(source)), contract["labels"])
                with patch("ntv3_tsrf.report.environment", return_value={}):
                    export_workbook(out)
                valid = out / "inc_predictions.xlsx"
                CHECK(valid, kind)
                rejected_row = 3 if kind == "fasta" else 2
                for sheet, cell, changed in (("Sequence_results", "C2", "weighted"),
                                             ("Inc_result", "C2", "wrong label"),
                                             ("Stage2_probability", f"D{rejected_row}", 0),
                                             ("Inc_result", "B2", "swapped header"),
                                             ("Stage1", "A2", "0")):
                    with self.subTest(sheet=sheet, cell=cell):
                        altered = out / "altered.xlsx"
                        workbook = load_workbook(valid)
                        workbook[sheet][cell] = changed
                        workbook.save(altered)
                        workbook.close()
                        with self.assertRaisesRegex(ValueError, "XLSX"):
                            CHECK(altered, kind)
