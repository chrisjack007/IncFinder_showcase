"""Length planning, fragment materialization and reassembly checks."""
import gzip
import json
from pathlib import Path
import random
import tempfile
import unittest

from ntv3_tsrf import length_mode as lm


def _sequence(length, seed=7):
    generator = random.Random(seed)
    return ''.join(generator.choice('ACGT') for _ in range(length))


class LengthPlanTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix='incfinder-length-')
        self.root = Path(self._temporary.name)

    def tearDown(self):
        self._temporary.cleanup()

    def _write(self, records, name='input.fasta', gzip_format=False):
        path = self.root / name
        opener = gzip.open if gzip_format else open
        with opener(path, 'wt', encoding='utf-8', newline='\n') as stream:
            for record_id, sequence in records:
                stream.write(f'>{record_id}\n{sequence}\n')
        return path

    def test_boundary_splits_and_tail_append(self) -> None:
        """Check fixed examples on both sides of each routing boundary."""
        cases = [
            ('r199', 199, []),
            ('r200', 200, [200]),
            ('r9999', 9999, [9999]),
            ('r10000', 10000, [10000]),
            ('r10001', 10001, [5000, 5001]),
            ('r10002', 10002, [5000, 5002]),
            ('r10198', 10198, [5000, 5198]),
            ('r10199', 10199, [5000, 5199]),
            ('r10200', 10200, [10000, 200]),
            ('r19999', 19999, [10000, 9999]),
            ('r20000', 20000, [10000, 10000]),
            ('r20001', 20001, [10000, 5000, 5001]),
            ('r20199', 20199, [10000, 5000, 5199]),
            ('r20200', 20200, [10000, 10000, 200]),
            ('r25000', 25000, [10000, 10000, 5000]),
            ('r30001', 30001, [10000, 10000, 5000, 5001]),
        ]
        path = self._write([(name, _sequence(size, index)) for index, (name, size, _) in enumerate(cases)])
        plan = lm.plan_input(path)
        by_id = {record.record_id: record for record in plan.records}
        for name, size, expected in cases:
            record = by_id[name]
            self.assertEqual([fragment.length for fragment in record.fragments], expected, name)
            if expected:
                self.assertEqual(sum(fragment.length for fragment in record.fragments), size)
                self.assertAlmostEqual(sum(fragment.weight for fragment in record.fragments), 1.0, places=12)
        self.assertEqual(by_id['r199'].status, lm.STATUS_SKIPPED)
        self.assertEqual(by_id['r199'].reason, 'below_minimum_length')
        self.assertEqual(by_id['r200'].status, lm.STATUS_PREDICTED)
        self.assertEqual(len(by_id['r25000'].fragments), 3)

    def test_fragment_coordinates_and_reassembly(self):
        path = self._write([('long', _sequence(25000))])
        plan = lm.plan_input(path)
        spans = [(fragment.start, fragment.stop) for fragment in plan.records[0].fragments]
        self.assertEqual(spans, [(1, 10000), (10001, 20000), (20001, 25000)])
        self.assertEqual([fragment.segment_index for fragment in plan.records[0].fragments], [1, 2, 3])
        output = lm.write_plan(plan, path, self.root / 'prepared')
        table = (self.root / 'prepared' / 'fragments.tsv').read_text(encoding='utf-8').splitlines()
        self.assertEqual(table[0].split('\t'), ['fragment_id', 'record_id', 'segment_index', 'start_bp',
                                                'stop_bp', 'length_bp', 'weight', 'predicted'])
        self.assertEqual(len(table), 4)
        self.assertEqual(output['prepare']['fragment_count'], 3)

    def test_short_tail_coordinates_materialization_and_method(self) -> None:
        """Bind the v2 split to actual bases, coordinates, weights and metadata."""
        sequence = _sequence(20_199)
        path = self._write([('long', sequence)])
        plan = lm.plan_input(path)
        fragments = plan.records[0].fragments
        self.assertEqual(
            [(fragment.start, fragment.stop) for fragment in fragments],
            [(1, 10_000), (10_001, 15_000), (15_001, 20_199)],
        )
        self.assertEqual(
            [fragment.fragment_id for fragment in fragments],
            ['long:1-10000', 'long:10001-15000', 'long:15001-20199'],
        )
        for fragment, expected_length in zip(fragments, (10_000, 5_000, 5_199)):
            self.assertEqual(fragment.length, expected_length)
            self.assertAlmostEqual(fragment.weight, expected_length / 20_199)
        self.assertAlmostEqual(sum(fragment.weight for fragment in fragments), 1.0)

        output = lm.write_plan(plan, path, self.root / 'prepared')
        fasta_lines = output['fasta'].read_text(encoding='ascii').splitlines()
        self.assertEqual(
            fasta_lines[1::2],
            [sequence[:10_000], sequence[10_000:15_000], sequence[15_000:]],
        )
        self.assertEqual(''.join(fasta_lines[1::2]), sequence)
        self.assertEqual(output['prepare']['method'], 'full_length_weighted_v2')
        self.assertEqual(
            output['prepare']['rules']['tail_merge'],
            'split_last_full_fragment_then_append_short_tail_to_second_half',
        )

    def test_short_tail_duplicate_keeps_the_new_coordinates(self) -> None:
        """Backfill duplicate original records without repeating inference fragments."""
        sequence = _sequence(10_199)
        path = self._write([('first', sequence), ('copy', sequence.lower())])
        plan = lm.plan_input(path)
        self.assertEqual(len(plan.fragments), 2)
        self.assertEqual(plan.records[1].representative_id, 'first')
        self.assertEqual(plan.records[1].status, lm.STATUS_DUPLICATE)
        for record in plan.records:
            self.assertEqual(
                [(fragment.start, fragment.stop) for fragment in record.fragments],
                [(1, 5000), (5001, 10199)],
            )

    def test_exact_dedup_keeps_each_original_id(self):
        sequence = _sequence(2000, 11)
        path = self._write([('first', sequence), ('second', sequence.lower())])
        plan = lm.plan_input(path)
        first, second = plan.records
        self.assertEqual(first.status, lm.STATUS_PREDICTED)
        self.assertEqual(second.status, lm.STATUS_DUPLICATE)
        self.assertEqual(second.representative_id, 'first')
        self.assertEqual([fragment.fragment_id for fragment in second.fragments],
                         [fragment.fragment_id for fragment in first.fragments])
        self.assertEqual(len(plan.fragments), 1)
        lm.write_plan(plan, path, self.root / 'prepared')
        rows = (self.root / 'prepared' / 'records.tsv').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(rows), 3)

    def test_unscoreable_all_n_fragment_marks_record_incomplete(self):
        path = self._write([('mixed', _sequence(20000) + 'N' * 5000)])
        plan = lm.plan_input(path)
        record = plan.records[0]
        self.assertEqual(record.status, lm.STATUS_INCOMPLETE)
        self.assertEqual([fragment.predicted for fragment in record.fragments], [True, True, False])
        self.assertEqual([fragment.fragment_id for fragment in plan.fragments],
                         [fragment.fragment_id for fragment in record.fragments if fragment.predicted])
        lm.write_plan(plan, path, self.root / 'prepared')
        fasta = (self.root / 'prepared' / 'fragments.fasta').read_text(encoding='ascii')
        self.assertEqual(fasta.count('>'), 2)

    def test_all_short_input_has_no_predictable_fragment(self):
        path = self._write([('a', _sequence(100)), ('b', _sequence(199, 2))])
        plan = lm.plan_input(path)
        self.assertEqual(plan.fragments, ())
        report = lm.skip_report(plan)
        self.assertEqual(report['status'], 'SKIPPED_NO_PREDICTABLE_FRAGMENTS')
        self.assertEqual([row['record_id'] for row in report['records']], ['a', 'b'])

    def test_gzip_input(self):
        path = self._write([('gz', _sequence(12000))], name='input.fasta.gz', gzip_format=True)
        plan = lm.plan_input(path)
        self.assertEqual([fragment.length for fragment in plan.records[0].fragments], [10000, 2000])

    def test_duplicate_identifiers_are_rejected(self):
        path = self._write([('same', _sequence(300)), ('same', _sequence(400, 3))])
        with self.assertRaisesRegex(ValueError, 'Duplicate sequence ID'):
            lm.plan_input(path)

    def test_invalid_base_is_rejected(self):
        path = self._write([('bad', 'ACGT' * 100 + 'X')])
        with self.assertRaises(ValueError):
            lm.plan_input(path)

    def test_prepared_metadata_is_deterministic(self):
        path = self._write([('p', _sequence(25000))])
        first = lm.plan_input(path)
        second = lm.plan_input(path)
        self.assertEqual(first.fragments, second.fragments)
        one = lm.write_plan(first, path, self.root / 'one')
        two = lm.write_plan(second, path, self.root / 'two')
        self.assertEqual(one['facts'], two['facts'])
        self.assertEqual(one['records_sha256'], two['records_sha256'])
        self.assertEqual(json.dumps(one['prepare'], sort_keys=True), json.dumps(two['prepare'], sort_keys=True))


if __name__ == '__main__':
    unittest.main()
