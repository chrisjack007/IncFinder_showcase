"""Check read-only length accounting, including mixed records and short tails."""

import gzip
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ntv3_tsrf.input_length_qc import _part_lengths, audit_input


class InputLengthQCTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / 'input.fasta'

    def test_boundaries_and_base_conservation(self):
        cases = {
            199: {},
            200: {200: 1},
            10_000: {10_000: 1},
            10_001: {5_000: 1, 5_001: 1},
            10_002: {5_000: 1, 5_002: 1},
            10_199: {5_000: 1, 5_199: 1},
            10_200: {200: 1, 10_000: 1},
            20_000: {10_000: 2},
            20_001: {5_000: 1, 5_001: 1, 10_000: 1},
            20_199: {5_000: 1, 5_199: 1, 10_000: 1},
            20_200: {200: 1, 10_000: 2},
            25_000: {5_000: 1, 10_000: 2},
        }
        for size, expected in cases.items():
            with self.subTest(size=size):
                self.source.write_text('>r\n' + 'A' * size + '\n', encoding='ascii')
                result = audit_input(self.source)
                self.assertEqual(result['part_counts_by_length_bp'], expected)
                skipped = [{'record_id': 'r', 'length_bp': 199, 'reason': 'below_minimum_length'}]
                self.assertEqual(result['skipped_records'], skipped if size == 199 else [])
                self.assertEqual(result['planned_bases'], 0 if size < 200 else size)
                self.assertEqual(result['unique_eligible_bases'], result['planned_bases'])

    def test_mixed_records_same_direction_and_input_bytes(self):
        raw = ('>short\nA\n>first\n' + 'C' * 200 + '\n>duplicate\n' + 'c' * 200
               + '\n>reverse_complement\n' + 'G' * 200 + '\n>long\n' + 'T' * 10_001 + '\n')
        self.source.write_bytes(raw.encode('ascii'))
        result = audit_input(self.source)
        self.assertEqual(result['input_sha256'], hashlib.sha256(raw.encode('ascii')).hexdigest())
        self.assertEqual(self.source.read_bytes(), raw.encode('ascii'))
        self.assertEqual(result['record_count'], 5)
        self.assertEqual(result['record_counts_by_length'],
                         {'below_minimum': 1, 'in_range': 3, 'above_maximum': 1})
        self.assertEqual(result['unique_eligible_sequences'], 3)
        self.assertEqual(result['duplicate_eligible_records'], 1)
        self.assertEqual(result['skipped_records'], [
            {'record_id': 'short', 'length_bp': 1, 'reason': 'below_minimum_length'},
        ])
        self.assertEqual(result['planned_bases'], 10_401)

    def test_details_reconstruct_in_order_and_keep_duplicate_ids(self):
        bases = 'ACG' * 3_333 + 'T' * 2
        self.source.write_text('>short\nAA\n>long\n' + bases + '\n>copy\n' + bases.lower() + '\n')
        records = audit_input(self.source, details=True)['records']
        self.assertEqual([row['record_id'] for row in records], ['short', 'long', 'copy'])
        self.assertEqual(records[0]['status'], 'skipped')
        self.assertEqual(records[1]['part_lengths_bp'], [5_000, 5_001])
        expected = hashlib.sha256(bases.encode('ascii')).hexdigest()
        self.assertEqual(records[1]['reassembled_sha256'], expected)
        self.assertEqual(records[1]['sequence_sha256'], expected)
        self.assertEqual(records[2]['sequence_sha256'], expected)
        self.assertEqual(records[2]['representative_id'], 'long')
        self.assertNotIn('records', audit_input(self.source))

    def test_every_short_tail_preserves_bases_and_earlier_fragments(self) -> None:
        """Keep the prescribed split point for every supported short-tail length."""
        for full_count in (1, 2, 3):
            for tail in range(1, 200):
                size = full_count * 10_000 + tail
                with self.subTest(size=size):
                    parts = list(_part_lengths(size, 200, 10_000))
                    self.assertEqual(parts[:-2], [10_000] * (full_count - 1))
                    self.assertEqual(parts[-2], 5_000)
                    self.assertEqual(parts[-1], 5_000 + tail)
                    self.assertEqual(sum(parts), size)
                    self.assertTrue(all(200 <= part <= 10_000 for part in parts))

    def test_odd_maximum_is_halved_before_appending_the_tail(self) -> None:
        """Assign the odd full fragment's extra base before adding the tail."""
        cases = {
            7: [7],
            8: [4, 4],
            9: [4, 5],
            10: [7, 3],
            14: [7, 7],
            15: [7, 4, 4],
            16: [7, 4, 5],
        }
        for size, expected in cases.items():
            with self.subTest(size=size):
                self.assertEqual(list(_part_lengths(size, 3, 7)), expected)

    def test_custom_limits_reject_only_an_invalid_adjusted_split(self) -> None:
        """Never silently emit fragments outside custom length limits."""
        self.assertEqual(list(_part_lengths(10, 6, 10)), [10])
        self.assertEqual(list(_part_lengths(16, 6, 10)), [10, 6])
        self.assertEqual(list(_part_lengths(8, 4, 7)), [4, 4])
        with self.assertRaisesRegex(ValueError, 'tail rule exceeds'):
            list(_part_lengths(11, 6, 10))
        with self.assertRaisesRegex(ValueError, 'shorter than the minimum'):
            list(_part_lengths(199, 200, 10_000))
        with self.assertRaisesRegex(ValueError, 'Invalid fragment length limits'):
            list(_part_lengths(200, 200, 200))

    def test_entirely_masked_part_is_identified_in_quality_report(self):
        self.source.write_text('>masked\n' + 'N' * 10_000 + 'C' * 200 + '\n')
        row = audit_input(self.source, details=True)['records'][0]
        self.assertEqual(row['part_lengths_bp'], [10_000, 200])
        self.assertEqual(row['all_n_parts'], 1)

    def test_all_short_gzipped_fastq(self):
        source = self.source.with_name('reads.fastq.gz')
        with gzip.open(source, 'wt', encoding='ascii') as stream:
            stream.write('@a\nACGT\n+\nIIII\n@b\nG\n+\nI\n')
        result = audit_input(source)
        self.assertEqual(result['record_count'], 2)
        self.assertEqual(result['record_counts_by_length']['below_minimum'], 2)
        self.assertEqual(result['skipped_records'], [
            {'record_id': 'a', 'length_bp': 4, 'reason': 'below_minimum_length'},
            {'record_id': 'b', 'length_bp': 1, 'reason': 'below_minimum_length'},
        ])
        self.assertEqual(result['unique_eligible_sequences'], 0)
        self.assertEqual(result['part_counts_by_length_bp'], {})

    def test_duplicate_id_rejected(self):
        self.source.write_text('>a one\nA\n>a two\nC\n', encoding='ascii')
        with self.assertRaisesRegex(ValueError, 'Duplicate sequence ID'):
            audit_input(self.source)

    def test_invalid_fasta_uses_existing_validation(self):
        self.source.write_text('>a\nNNN\n', encoding='ascii')
        with self.assertRaisesRegex(ValueError, 'all-N'):
            audit_input(self.source)
