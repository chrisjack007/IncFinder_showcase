"""Full-length weighted aggregation math, multi-label calls and recomputation."""
import csv
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import random
import tempfile
import unittest

import numpy as np

from ntv3_tsrf import length_mode as lm
from ntv3_tsrf import weighted_aggregate as wa
from ntv3_tsrf.common import ROOT, read_json, sha256


def _sequence(length, seed=3):
    generator = random.Random(seed)
    return ''.join(generator.choice('ACGT') for _ in range(length))


def _labels():
    return read_json(ROOT / 'config/contract.json')['labels']


class WeightedAggregateTests(unittest.TestCase):
    def setUp(self):
        self._temporary = tempfile.TemporaryDirectory(prefix='incfinder-weighted-')
        self.root = Path(self._temporary.name)
        self.labels = _labels()
        self.thresholds = [0.5] * 21

    def tearDown(self):
        self._temporary.cleanup()

    def _plan(self):
        records = [
            ('tiny', _sequence(199, 9)),
            ('long', _sequence(25000, 1)),
            ('short', _sequence(250, 2)),
            ('lowgate', _sequence(300, 3)),
            ('mixed', _sequence(20000, 4) + 'N' * 5000),
        ]
        records.append(('dup', records[1][1]))
        source = self.root / 'input.fasta'
        with source.open('w', encoding='ascii', newline='\n') as stream:
            for record_id, sequence in records:
                stream.write(f'>{record_id}\n{sequence}\n')
        plan = lm.plan_input(source)
        prepared = lm.write_plan(plan, source, self.root / 'prepared')
        return plan, prepared

    def _run(self, plan, stage1_values, stage2_values, *, fragment_status=None, failed_keys=(), prepared_dir=None):
        prepared_dir = prepared_dir or (self.root / 'prepared')
        stage1 = np.zeros(len(plan.fragments), dtype=np.float32)
        stage2 = np.full((len(plan.fragments), 21), np.nan, dtype=np.float32)
        for position, fragment in enumerate(plan.fragments):
            key = (fragment.record_id, fragment.segment_index)
            if key in failed_keys:
                stage1[position] = np.nan
                continue
            value = stage1_values[key]
            stage1[position] = value
            if value >= 0.5 and key in stage2_values:
                stage2[position] = stage2_values[key]
        np.savez(self.root / 'probabilities.npz', stage1=stage1, stage2=stage2)
        prediction = {
            'status': 'PASS', 'output_schema_version': 4,
            'record_count': len(plan.fragments), 'threshold_mode': 'u05',
            'stage1_threshold': 0.5, 'stage2_thresholds': self.thresholds,
            'label_order': self.labels, 'assets': {'manifest_sha256': '0' * 64},
            'input': {'name': 'fragments.fasta', 'sha256': sha256(prepared_dir / 'fragments.fasta'),
                      'record_count': len(plan.fragments), 'format': 'fasta',
                      'length_min': min(fragment.length for fragment in plan.fragments),
                      'length_max': max(fragment.length for fragment in plan.fragments)},
        }
        if fragment_status is not None:
            prediction['fragment_status'] = fragment_status
        (self.root / 'prediction.json').write_text(json.dumps(prediction), encoding='utf-8')
        return prediction

    def _aggregate(self, plan):
        stage1 = {('long', 1): 0.80, ('long', 2): 0.25, ('long', 3): 0.90,
                  ('short', 1): 0.90, ('lowgate', 1): 0.40,
                  ('mixed', 1): 0.90, ('mixed', 2): 0.90}
        scores = {}
        scores[('long', 1)] = [0.0] * 21
        scores[('long', 3)] = [0.0] * 21
        scores[('long', 1)][0] = 0.90
        scores[('long', 3)][0] = 0.60
        scores[('short', 1)] = [0.0] * 21
        scores[('short', 1)][1] = 0.5
        scores[('short', 1)][2] = 0.49
        scores[('mixed', 1)] = [0.0] * 21
        scores[('mixed', 2)] = [0.0] * 21
        scores[('mixed', 1)][0] = 0.9
        scores[('mixed', 2)][0] = 0.9
        self._run(plan, stage1, scores)
        return wa.aggregate(self.root / 'prepared', self.root, self.root, labels=self.labels,
                            thresholds=self.thresholds, threshold_mode='u05',
                            run_id='00000000-0000-4000-8000-000000000000')

    def _rows(self):
        with (self.root / wa.SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
            return {row['record_id']: row for row in csv.DictReader(stream)}

    def _legacy_tail_plan(self) -> lm.Plan:
        """Build a v1 fixture with frozen 5,100/5,099 bp coordinates."""
        sequence = _sequence(10199)
        source = self.root / 'legacy.fasta'
        source.write_text(f'>legacy\n{sequence}\n', encoding='ascii')
        plan = lm.plan_input(source)
        original = plan.records[0]
        fragments = []
        start = 1
        for index, size in enumerate((5100, 5099), start=1):
            stop = start + size - 1
            fragment = lm.FragmentPlan(
                fragment_id=f'legacy:{start}-{stop}',
                record_id='legacy',
                segment_index=index,
                start=start,
                stop=stop,
                length=size,
                weight=size / len(sequence),
                predicted=True,
                sequence_sha256=hashlib.sha256(
                    sequence[start - 1:stop].encode('ascii')
                ).hexdigest(),
            )
            fragments.append(fragment)
            start = stop + 1
        frozen_fragments = tuple(fragments)
        legacy = replace(
            plan,
            records=(replace(original, fragments=frozen_fragments),),
            fragments=frozen_fragments,
            representative_fragments=frozen_fragments,
        )
        lm.write_plan(legacy, source, self.root / 'prepared')
        metadata = read_json(self.root / 'prepared/prepare.json')
        metadata['method'] = 'full_length_weighted_v1'
        metadata['rules']['tail_merge'] = (
            'merge_short_tail_into_last_full_fragment_then_split_evenly'
        )
        (self.root / 'prepared/prepare.json').write_text(
            json.dumps(metadata), encoding='utf-8'
        )
        return legacy

    def _historical_table(self, aggregation, post):
        # Freeze the 39-column publication independently of the current writer.
        fields = [
            'row_index', 'record_id', 'header', 'length_bp', 'status', 'representative_id',
            'fragment_count', 'scored_length_ratio', 'stage1_weighted', 'gate_pass', 'result',
            'final_status', 'internal_status', 'predicted_label_count', 'predicted_labels',
            *self.labels, 'unscoreable_reason', 'failed_fragment_id', 'scientific_status',
        ]
        rows = list(self._rows().values())
        table = self.root / wa.SEQUENCE_RESULTS
        with table.open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fields, extrasaction='ignore')
            writer.writeheader()
            for row in rows:
                if row['result'] == 'NA':
                    row['predicted_label_count'] = '0'
                if row['unscoreable_reason'] == 'all_n_fragment;fragment_inference_failed':
                    row.update(unscoreable_reason='all_n_fragment', failed_fragment_id='')
                    aggregation['counts']['fragment_failures'] -= 1
                writer.writerow(dict(row, scientific_status='RESEARCH_PREVIEW'))
        aggregation.pop('output_schema_version')
        pred = read_json(self.root / 'prediction.json')
        pred.update(output_schema_version=2, scientific_status='RESEARCH_PREVIEW')
        (self.root / 'prediction.json').write_text(json.dumps(pred), encoding='utf-8')
        fragment_path = self.root / wa.FRAGMENT_SCORES
        with fragment_path.open(encoding='utf-8-sig', newline='') as stream:
            original = list(csv.reader(stream, delimiter='\t'))
        with fragment_path.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
            writer.writerow([*original[0], 'scientific_status'])
            writer.writerows([*row, 'RESEARCH_PREVIEW'] for row in original[1:])
        aggregation['fragment_scores_fields'] = [*original[0], 'scientific_status']
        aggregation['outputs'][wa.FRAGMENT_SCORES] = sha256(fragment_path)
        aggregation['rules'].pop('candidate_labels')
        aggregation['rules'].pop('incomplete_fragment_labels')
        aggregation['fragment_run']['software_version'] = f'0.5.0rc2.post{post}'
        aggregation['sequence_results_fields'] = fields
        aggregation['outputs'][wa.SEQUENCE_RESULTS] = sha256(table)
        (self.root / wa.AGGREGATION).write_text(json.dumps(aggregation), encoding='utf-8')
        return fields

    def test_review_receipt_keeps_legacy_source_intact(self):
        plan, _ = self._plan()
        fields = self._historical_table(self._aggregate(plan), 19)
        source = self.root / wa.SEQUENCE_RESULTS
        before = sha256(source)
        target = self.root / 'review'
        report = wa.recompute(self.root, target, verify=False)
        self.assertEqual(report, read_json(target / 'recompute.json'))
        self.assertEqual(report['status'], 'PASS')
        self.assertNotIn('scientific_status', json.dumps(report))
        self.assertEqual(report['sequence_results_fields'], fields[:-1])
        self.assertEqual(sha256(source), before)
        self.assertEqual(wa.verify_weighted_layout(self.root), fields)

    def test_39_column_v1_preserves_split_and_rejects_relabelled_coordinates(self):
        plan = self._legacy_tail_plan()
        self._run(
            plan,
            {('legacy', 1): 0.75, ('legacy', 2): 0.75},
            {('legacy', 1): [1.0] + [0.0] * 20, ('legacy', 2): [0.0] * 21},
        )
        info = wa.aggregate(self.root / 'prepared', self.root, self.root, labels=self.labels,
                            thresholds=self.thresholds, threshold_mode='u05',
                            )
        fields = self._historical_table(info, 15)
        self.assertEqual(wa.verify_weighted_layout(self.root), fields)
        report = wa.recompute(self.root, verify=False)
        self.assertEqual((report['status'], report['method']), ('PASS', 'full_length_weighted_v1'))
        self.assertEqual(report['sequence_results_fields'], fields[:-1])
        self.assertAlmostEqual(float(self._rows()['legacy'][self.labels[0]]), 5100 / 10199)
        # Relabel both manifests while keeping the sealed v1 coordinates.
        path = self.root / 'prepared/prepare.json'
        prepare = read_json(path)
        prepare['method'] = info['method'] = 'full_length_weighted_v2'
        prepare['rules']['tail_merge'] = 'split_last_full_fragment_then_append_short_tail_to_second_half'
        path.write_text(json.dumps(prepare), encoding='utf-8')
        info['prepared']['prepare_sha256'] = sha256(path)
        info['fragment_run']['software_version'] = '0.5.0rc2.post18'
        (self.root / wa.AGGREGATION).write_text(json.dumps(info), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'coordinates'):
            wa.recompute(self.root, verify=False)

    def test_39_column_v2_preserves_missing_status_and_blocks_new_lineage(self):
        from ntv3_tsrf.weighted_lineage import verified_plan

        plan, _ = self._plan()
        for post in (18, 19):
            with self.subTest(post=post):
                fields = self._historical_table(self._aggregate(plan), post)
                before = {p: sha256(p) for p in self.root.rglob('*') if p.is_file()}
                self.assertEqual(wa.verify_weighted_layout(self.root), fields)
                report = wa.recompute(self.root, verify=False)
                self.assertEqual(report['status'], 'PASS')
                self.assertEqual(report['method'], 'full_length_weighted_v2')
                self.assertEqual(len(fields), 39)
                self.assertEqual(report['sequence_results_fields'], fields[:-1])
                rows = self._rows()
                self.assertEqual(rows['tiny']['status'], 'skipped_below_minimum')
                self.assertEqual(rows['mixed']['status'], 'incomplete')
                for key in ('tiny', 'mixed', 'lowgate'):
                    self.assertEqual(rows[key]['predicted_label_count'], '0')
                    self.assertNotIn('candidate_labels', rows[key])
                with self.assertRaisesRegex(ValueError, 'lineage'):
                    verified_plan(self.root, self.root / 'input.fasta', {}, {})
                self.assertEqual(before, {p: sha256(p) for p in self.root.rglob('*') if p.is_file()})

    def test_missing_count_cannot_cross_layouts(self):
        plan, _ = self._plan()
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                info = self._aggregate(plan)
                if legacy:
                    self._historical_table(info, 19)
                fields = wa.verify_weighted_layout(self.root)
                rows = self._rows()
                rows['tiny']['predicted_label_count'] = 'NA' if legacy else '0'
                path = self.root / wa.SEQUENCE_RESULTS
                with path.open('w', encoding='utf-8-sig', newline='') as handle:
                    writer = csv.DictWriter(handle, fields)
                    writer.writeheader()
                    writer.writerows(rows.values())
                info['outputs'][wa.SEQUENCE_RESULTS] = sha256(path)
                (self.root / wa.AGGREGATION).write_text(json.dumps(info), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'predicted_label_count'):
                    wa.verify_weighted_layout(self.root)
                self.assertEqual(wa.recompute(self.root, verify=False)['mismatches'], [
                    {'record_id': 'tiny', 'reason': 'predicted_label_count mismatch'},
                ])

    def test_unknown_producer_and_mismatched_declared_or_stored_fields_are_rejected(self):
        plan, _ = self._plan()
        info = self._aggregate(plan)
        version = info['fragment_run']['software_version']
        for wrong in ('0.5.0rc2.post15', '0.5.0rc2.post18', '0.5.0rc2.post999'):
            info['fragment_run']['software_version'] = wrong
            (self.root / wa.AGGREGATION).write_text(json.dumps(info), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'producer'):
                wa.verify_weighted_layout(self.root)
        info['fragment_run']['software_version'] = version
        fields = info['sequence_results_fields']
        info['sequence_results_fields'] = fields[:-3]
        (self.root / wa.AGGREGATION).write_text(json.dumps(info), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'fields'):
            wa.verify_weighted_layout(self.root)
        info['sequence_results_fields'] = fields
        (self.root / wa.AGGREGATION).write_text(json.dumps(info), encoding='utf-8')
        path = self.root / wa.SEQUENCE_RESULTS
        path.write_text(','.join(fields[:-3]) + '\n', encoding='utf-8-sig')
        with self.assertRaisesRegex(ValueError, 'fields'):
            wa.recompute(self.root, verify=False)

    def test_candidate_columns_and_recomputation(self):
        plan, _ = self._plan()
        cases = [
            ((0.8, 0.1, 0.1), False, '0', 'full_length_gate_rejected'),
            ((0.8, 0.8, 0.8), False, '0', 'below_full_length_label_threshold'),
            ((0.8, 0.8, 0.8), True, '1', 'below_full_length_label_threshold'),
        ]
        for gates, full, count, reason in cases:
            first = {(f.record_id, f.segment_index): 0.3 for f in plan.fragments}
            second = {}
            for number, value in enumerate(gates, 1):
                first['long', number] = value
                # Calls exactly at threshold, including repeated support on fragments 1 and 3.
                second['long', number] = [float(full), 0.5 if number != 2 else 0,
                                         0.5 if number == 1 else 0] + [0.0] * 18
            self._run(plan, first, second)
            wa.aggregate(self.root / 'prepared', self.root, self.root, labels=self.labels,
                         thresholds=self.thresholds, threshold_mode='u05',
                         )
            rows = self._rows()
            for item in ('long', 'dup'):
                row = rows[item]
                self.assertEqual(row['candidate_labels'], ';'.join(self.labels[1:3]))
                self.assertEqual(row['fragment_support_reason'], reason)
                self.assertEqual(row['incomplete_fragment_labels'], '')
                self.assertEqual(row['predicted_label_count'], count)
                self.assertEqual(row['predicted_labels'], self.labels[0] if full else '')
            self.assertEqual(rows['tiny']['predicted_label_count'], 'NA')
            self.assertEqual(rows['lowgate']['predicted_label_count'], '0')
            self.assertEqual(rows['lowgate']['candidate_labels'], '')
            self.assertEqual(wa.recompute(self.root, verify=False)['status'], 'PASS')
        path = self.root / wa.SEQUENCE_RESULTS
        with path.open(encoding='utf-8-sig', newline='') as stream:
            original = list(csv.reader(stream))
        for key in ('candidate_labels', 'fragment_support_reason', 'predicted_label_count',
                    'incomplete_fragment_labels', 'gate_pass', 'row_index'):
            rows = [row.copy() for row in original]
            rows[2][rows[0].index(key)] = 'wrong'
            with path.open('w', encoding='utf-8-sig', newline='') as stream:
                csv.writer(stream).writerows(rows)
            self.assertEqual(wa.recompute(self.root, verify=False)['mismatches'],
                             [{'record_id': 'long', 'reason': key + ' mismatch'}])

    def test_combined_incomplete_reasons_keep_successful_support(self):
        plan, _ = self._plan()
        first = {(f.record_id, f.segment_index): 0.75 for f in plan.fragments}
        second = {k: [0.5] + [0.0] * 20 for k in first}
        failed = {('mixed', 2), ('long', 2)}
        statuses = {f.fragment_id: 'failed' for f in plan.fragments
                    if (f.record_id, f.segment_index) in failed}
        self._run(plan, first, second, fragment_status=statuses, failed_keys=failed)
        meta = wa.aggregate(self.root / 'prepared', self.root, self.root, labels=self.labels,
                            thresholds=self.thresholds, threshold_mode='u05',
                            )
        self.assertEqual(meta['counts']['fragment_failures'], 2)
        self.assertEqual(meta['counts']['incomplete'], 3)
        rows = self._rows()
        for key in ('mixed', 'long', 'dup'):
            self.assertEqual(rows[key]['candidate_labels'], 'NA')
            self.assertEqual(rows[key]['incomplete_fragment_labels'], self.labels[0])
            self.assertEqual(rows[key]['predicted_label_count'], 'NA')
            self.assertEqual(rows[key]['fragment_support_reason'], 'full_length_incomplete')
        self.assertEqual(rows['mixed']['unscoreable_reason'], 'all_n_fragment;fragment_inference_failed')
        self.assertEqual(wa.recompute(self.root, verify=False)['status'], 'PASS')
        self._historical_table(meta, 18)
        self.assertEqual(wa.recompute(self.root, verify=False)['status'], 'PASS')
        self.assertEqual(self._rows()['mixed']['unscoreable_reason'], 'all_n_fragment')
        self.assertEqual(meta['counts']['fragment_failures'], 1)

    def test_full_length_weighted_scores(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        rows = self._rows()
        long_row = rows['long']
        self.assertAlmostEqual(float(long_row['stage1_weighted']), 0.60, delta=1e-7)
        self.assertAlmostEqual(float(long_row['scored_length_ratio']), 0.60, delta=1e-7)
        self.assertAlmostEqual(float(long_row[self.labels[0]]), 0.48, delta=1e-7)
        self.assertEqual(long_row['gate_pass'], '1')
        self.assertEqual(long_row['final_status'], 'Inc_unclassified')
        self.assertEqual(long_row['internal_status'], 'Inc_no_call')
        self.assertFalse(long_row['predicted_labels'])

    def test_threshold_equality_and_multi_label(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        row = self._rows()['short']
        self.assertEqual(row[self.labels[1]], '0.5')
        self.assertEqual(row['predicted_labels'], self.labels[1])
        self.assertEqual(row['final_status'], 'Inc_classified')

    def test_gate_rejected_requires_all_21_na(self):
        predicted = [{'fragment_id': 'f'}]
        positions = {'f': 0}
        all_na = np.full((1, 21), np.nan)
        partial = np.full((1, 21), np.nan)
        partial[0, 0] = 0.1
        infinite = np.full((1, 21), np.nan)
        infinite[0, 3] = np.inf
        for row in (partial, infinite):
            with self.assertRaises(ValueError):
                wa._fragment_states(predicted, {}, np.asarray([0.4]), row, positions)
            with self.assertRaises(ValueError):
                wa._fragment_states(predicted, {'fragment_status': {'f': 'gate_rejected'}},
                                    np.asarray([0.4]), row, positions)
        self.assertEqual(wa._fragment_states(predicted, {}, np.asarray([0.4]), all_na, positions), {'f': 'gate_rejected'})

    def test_gate_rejected_record_keeps_scores_na(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        row = self._rows()['lowgate']
        self.assertAlmostEqual(float(row['stage1_weighted']), 0.40, delta=1e-7)
        self.assertEqual(row['gate_pass'], '0')
        self.assertEqual(row['final_status'], 'Inc_unclassified')
        self.assertEqual(row['internal_status'], 'Unclassified')
        self.assertEqual(row['scored_length_ratio'], '0')
        self.assertTrue(all(row[label] == 'NA' for label in self.labels))

    def test_unscoreable_fragment_makes_record_incomplete(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        row = self._rows()['mixed']
        self.assertEqual(row['status'], lm.STATUS_INCOMPLETE)
        self.assertEqual(row['final_status'], 'NA')
        self.assertTrue(all(row[label] == 'NA' for label in self.labels))
        fragment_rows = wa.read_tsv(self.root / wa.FRAGMENT_SCORES)
        mixed = [fragment for fragment in fragment_rows if fragment['record_id'] == 'mixed']
        self.assertEqual([fragment['stage1'] == 'NA' for fragment in mixed], [False, False, True])
        self.assertEqual(mixed[2]['stage1'], 'NA')

    def test_duplicate_record_is_backfilled(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        rows = self._rows()
        self.assertEqual(rows['dup']['status'], lm.STATUS_DUPLICATE)
        self.assertEqual(rows['dup']['representative_id'], 'long')
        self.assertAlmostEqual(float(rows['dup']['stage1_weighted']), 0.60, delta=1e-7)
        self.assertAlmostEqual(float(rows['dup'][self.labels[0]]), 0.48, delta=1e-7)

    def test_skipped_record_is_listed(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        with (self.root / wa.SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]['record_id'], 'tiny')
        self.assertEqual(rows[0]['status'], lm.STATUS_SKIPPED)
        self.assertEqual(rows[0]['final_status'], 'NA')

    def test_recompute_round_trip_and_tamper(self):
        plan, _ = self._plan()
        self._aggregate(plan)
        report = wa.recompute(self.root, verify=False)
        self.assertEqual(report['status'], 'PASS', report['mismatches'])
        table = self.root / wa.SEQUENCE_RESULTS
        with table.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = list(reader)
        for row in rows:
            if row['record_id'] == 'short':
                row['predicted_labels'] = ''
        with table.open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        tampered = wa.recompute(self.root, verify=False)
        self.assertEqual(tampered['status'], 'FAIL')
        self.assertTrue(tampered['mismatches'])

    def test_new_runs_and_recomputation_preserve_v2_method(self) -> None:
        """New metadata keeps v2 through aggregation and recomputation."""
        plan, _ = self._plan()
        aggregation = self._aggregate(plan)
        self.assertEqual(aggregation['method'], 'full_length_weighted_v2')
        report = wa.recompute(self.root, verify=False)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['method'], 'full_length_weighted_v2')

    def test_legacy_tail_recomputation_keeps_coordinates_and_method(self) -> None:
        """Recompute stored v1 evidence without applying the new tail split."""
        plan = self._legacy_tail_plan()
        self._run(
            plan,
            {('legacy', 1): 0.75, ('legacy', 2): 0.75},
            {('legacy', 1): [1.0] + [0.0] * 20, ('legacy', 2): [0.0] * 21},
        )
        aggregation = wa.aggregate(
            self.root / 'prepared',
            self.root,
            self.root,
            labels=self.labels,
            thresholds=self.thresholds,
            threshold_mode='u05',

        )
        self.assertEqual(aggregation['method'], 'full_length_weighted_v1')
        before = {
            path.relative_to(self.root): sha256(path)
            for path in self.root.rglob('*') if path.is_file()
        }
        report = wa.recompute(self.root, verify=False)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['method'], 'full_length_weighted_v1')
        self.assertEqual(
            [int(row['length_bp']) for row in wa.read_tsv(self.root / 'prepared/fragments.tsv')],
            [5100, 5099],
        )
        row = self._rows()['legacy']
        self.assertAlmostEqual(float(row[self.labels[0]]), 5100 / 10199)
        self.assertEqual(row['predicted_labels'], self.labels[0])
        self.assertEqual(
            before,
            {path.relative_to(self.root): sha256(path)
             for path in self.root.rglob('*') if path.is_file()},
        )

    def test_prepared_rejects_unknown_method_or_mismatched_tail_rule(self) -> None:
        """Unknown methods and mixed v1/v2 rule identities fail closed."""
        self._plan()
        path = self.root / 'prepared/prepare.json'
        baseline = read_json(path)
        invalid = (
            ('full_length_weighted_v3', baseline['rules']['tail_merge']),
            ('full_length_weighted_v1', baseline['rules']['tail_merge']),
            ('full_length_weighted_v2',
             'merge_short_tail_into_last_full_fragment_then_split_evenly'),
        )
        for method, rule in invalid:
            with self.subTest(method=method, rule=rule):
                metadata = json.loads(json.dumps(baseline))
                metadata['method'] = method
                metadata['rules']['tail_merge'] = rule
                path.write_text(json.dumps(metadata), encoding='utf-8')
                with self.assertRaises(ValueError):
                    wa.load_prepared(path.parent)

    def test_recompute_rejects_mismatched_aggregation_method(self) -> None:
        """A v1 label cannot be attached to a v2 prepared Run."""
        plan, _ = self._plan()
        aggregation = self._aggregate(plan)
        aggregation['method'] = 'full_length_weighted_v1'
        (self.root / wa.AGGREGATION).write_text(
            json.dumps(aggregation), encoding='utf-8'
        )
        output = self.root / 'recomputed'
        with self.assertRaisesRegex(ValueError, 'Aggregation method differs'):
            wa.recompute(self.root, output=output, verify=False)
        self.assertFalse(output.exists())

    def test_rules_describe_normalized_weights(self):
        plan, _ = self._plan()
        aggregation = self._aggregate(plan)
        self.assertEqual(aggregation['schema'], 2)
        self.assertEqual(aggregation['rules']['weights'], 'fragment_length_over_original_length')
        self.assertNotIn('/original_length', aggregation['rules']['stage2'])
        self.assertIn('fragment_failure', aggregation['rules'])

    def test_failed_fragment_marks_only_its_records_incomplete(self):
        plan, _ = self._plan()
        failed_id = plan.records[1].fragments[0].fragment_id
        scores = {
            ('long', 3): [0.0] * 21,
            ('short', 1): [0.0] * 21,
            ('mixed', 1): [0.0] * 21,
            ('mixed', 2): [0.0] * 21,
        }
        scores[('long', 3)][0] = 0.60
        scores[('short', 1)][1] = 0.5
        scores[('short', 1)][2] = 0.49
        self._run(
            plan,
            {('long', 1): 0.80, ('long', 2): 0.25, ('long', 3): 0.90,
             ('short', 1): 0.90, ('lowgate', 1): 0.40,
             ('mixed', 1): 0.90, ('mixed', 2): 0.90},
            scores,
            fragment_status={failed_id: 'failed'},
            failed_keys=(('long', 1),),
        )
        wa.aggregate(self.root / 'prepared', self.root, self.root, labels=self.labels,
                     thresholds=self.thresholds, threshold_mode='u05',
                     run_id='00000000-0000-4000-8000-000000000000')
        rows = self._rows()
        for record_id in ('long', 'dup'):
            self.assertEqual(rows[record_id]['status'], lm.STATUS_INCOMPLETE)
            self.assertEqual(rows[record_id]['final_status'], 'NA')
            self.assertEqual(rows[record_id]['unscoreable_reason'], 'fragment_inference_failed')
            self.assertEqual(rows[record_id]['failed_fragment_id'], failed_id)
        self.assertEqual(rows['short']['final_status'], 'Inc_classified')
        fragment_rows = wa.read_tsv(self.root / wa.FRAGMENT_SCORES)
        failed = [row for row in fragment_rows if row['fragment_id'] == failed_id]
        self.assertEqual({row['record_id'] for row in failed}, {'long', 'dup'})
        self.assertTrue(all(row['failure_reason'] == 'fragment_inference_failed' for row in failed))

    def test_nine_fragments_with_one_failure_keep_other_records(self):
        source = self.root / 'nine.fasta'
        with source.open('w', encoding='ascii', newline='\n') as stream:
            stream.write('>nine\n' + _sequence(90000, 33) + '\n')
            stream.write('>ok\n' + _sequence(300, 34) + '\n')
        plan = lm.plan_input(source)
        lm.write_plan(plan, source, self.root / 'prepared-nine')
        nine = next(record for record in plan.records if record.record_id == 'nine')
        self.assertEqual(len(nine.fragments), 9)
        failed = nine.fragments[4]
        stage1 = {('nine', index): 0.9 for index in range(1, 10)}
        stage1[('ok', 1)] = 0.9
        stage2 = {('nine', index): [0.0] * 21 for index in range(1, 10)}
        stage2[('ok', 1)] = [0.0] * 21
        self._run(plan, stage1, stage2, fragment_status={failed.fragment_id: 'failed'},
                  failed_keys={('nine', 5)}, prepared_dir=self.root / 'prepared-nine')
        wa.aggregate(self.root / 'prepared-nine', self.root, self.root, labels=self.labels,
                     thresholds=self.thresholds, threshold_mode='u05',
                     run_id='00000000-0000-4000-8000-000000000000')
        rows = self._rows()
        self.assertEqual(rows['nine']['status'], lm.STATUS_INCOMPLETE)
        self.assertEqual(rows['ok']['status'], lm.STATUS_PREDICTED)
        self.assertEqual(rows['nine']['failed_fragment_id'], failed.fragment_id)

    def test_fragment_run_mismatch_is_rejected(self):
        plan, _ = self._plan()
        self._run(plan, {('long', 1): 0.8, ('long', 2): 0.25, ('long', 3): 0.9,
                         ('short', 1): 0.9, ('lowgate', 1): 0.4,
                         ('mixed', 1): 0.9, ('mixed', 2): 0.9}, {})
        with self.assertRaisesRegex(ValueError, 'differs from the fragment Run input'):
            wa.aggregate(self.root / 'prepared', self.root, self.root, labels=self.labels,
                         thresholds=self.thresholds, threshold_mode='u05',
                         fragment_input_sha256='f' * 64)


if __name__ == '__main__':
    unittest.main()
