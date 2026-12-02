"""Check input identity and length annotations at the validated domain boundaries."""

import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from ntv3_tsrf.common import ROOT, read_json
from ntv3_tsrf.output_metadata import INPUT_ANNOTATIONS, write_input_annotations
from ntv3_tsrf.record_index import indexed_records
from ntv3_tsrf.resource_plan import check_input_range, survey_input


class InputAnnotationTests(unittest.TestCase):
    def test_accepted_rows_retain_order_normalized_hash_and_length_domain(self):
        limits = read_json(ROOT / 'config/contract.json')['validated_length_bp']
        lower, upper = limits
        lengths = (upper + 1, lower, upper, lower - 1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'in.fa'
            source.write_text(''.join(f'>r{i}\n{"a" * n}\n' for i, n in enumerate(lengths)))
            survey = survey_input(source, limits, unique=True, keep_outside=True)
            with self.assertRaisesRegex(ValueError, 'outside the benchmark length range'):
                check_input_range(survey.facts, limits, upper + 1, False)
            check_input_range(survey.facts, limits, upper + 1, True)
            with indexed_records(source) as records:
                write_input_annotations(root, records.identities(), limits)
            with (root / INPUT_ANNOTATIONS).open(encoding='utf-8', newline='') as stream:
                reader = csv.DictReader(stream, delimiter='\t')
                self.assertEqual(reader.fieldnames, ['row_index', 'sequence_sha256', 'length_bp', 'length_domain'])
                rows = list(reader)
        self.assertEqual([row['row_index'] for row in rows], ['0', '1', '2', '3'])
        self.assertEqual([int(row['length_bp']) for row in rows], list(lengths))
        self.assertEqual([row['sequence_sha256'] for row in rows],
                         [hashlib.sha256(b'A' * n).hexdigest() for n in lengths])
        self.assertEqual([row['length_domain'] for row in rows],
                         ['out_of_domain', 'in_domain', 'in_domain', 'out_of_domain'])
        self.assertEqual(survey.outside_rows, [0, 3])
