"""Full-length weighted aggregation of fragment-level IncFinder predictions.

The first layer is the length-weighted mean of every fragment's Stage1
probability.  Once that reaches 0.5, each of the 21 Stage2 support scores is
the length-weighted sum over fragments that passed the first layer, divided by
the original sequence length.  Gate-rejected fragments contribute zero and keep
their raw score as NA.  A fragment that cannot be scored (all N) makes the
whole original sequence incomplete instead of contributing zero.
"""

import csv
import json
from pathlib import Path

import numpy as np

from . import __version__
from .common import load_thresholds, read_json, sha256, write_json
from .length_mode import METHOD, STATUS_DUPLICATE, STATUS_INCOMPLETE, STATUS_SKIPPED

STAGE1_THRESHOLD = 0.5
TOLERANCE = 1e-7
SEQUENCE_RESULTS = 'sequence_results.csv'
FRAGMENT_SCORES = 'fragment_scores.tsv'
AGGREGATION = 'aggregation.json'


def read_tsv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def _number(value):
    return None if value == 'NA' else float(value)


def load_prepared(directory):
    directory = Path(directory)
    prepare = read_json(directory / 'prepare.json')
    records = read_tsv(directory / 'records.tsv')
    fragments = read_tsv(directory / 'fragments.tsv')
    for name, digest in prepare['outputs'].items():
        if sha256(directory / name) != digest:
            raise ValueError(f'Prepared file SHA-256 mismatch: {name}')
    if len(records) != prepare['record_count'] or len(fragments) != prepare['representative_fragment_count']:
        raise ValueError('Prepared tables disagree with prepare.json counts')
    return prepare, records, fragments


def load_fragment_run(directory):
    directory = Path(directory)
    prediction = read_json(directory / 'prediction.json')
    with np.load(directory / 'probabilities.npz', allow_pickle=False) as arrays:
        stage1 = np.asarray(arrays['stage1'], dtype=np.float64)
        stage2 = np.asarray(arrays['stage2'], dtype=np.float64)
    size = int(prediction['record_count'])
    if stage1.shape != (size,) or stage2.shape != (size, 21):
        raise ValueError('Fragment probability arrays do not match prediction.json')
    return prediction, stage1, stage2


def validate(prepare, records, fragments, prediction, stage1, stage2, prepared_fasta, labels, thresholds,
             threshold_mode, fragment_input_sha256=None):
    predicted = [fragment for fragment in fragments if fragment['predicted'] == '1']
    digest = sha256(prepared_fasta)
    if fragment_input_sha256 is not None and digest != fragment_input_sha256:
        raise ValueError('Prepared fragments FASTA differs from the fragment Run input')
    if prediction['record_count'] != len(predicted) or len(stage1) != len(predicted):
        raise ValueError('Fragment Run row count differs from the prepared table')
    identifiers = [fragment['fragment_id'] for fragment in predicted]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError('Prepared predicted fragment identifiers are not unique')
    if list(prediction.get('label_order', [])) != list(labels):
        raise ValueError('Fragment Run label order differs from the model contract')
    recorded = [float(value) for value in prediction.get('stage2_thresholds') or []]
    if recorded != [float(value) for value in thresholds]:
        raise ValueError('Fragment Run thresholds differ from this aggregation')
    if threshold_mode not in ('ct', 'u05'):
        raise ValueError('Unknown threshold mode')
    by_record = _fragment_rows(fragments)
    for record in records:
        if record['status'] == STATUS_SKIPPED:
            continue
        own = by_record.get(record['representative_id'])
        if not own:
            raise ValueError(f'Missing representative fragments for {record["record_id"]}')
        total = sum(int(fragment['length_bp']) for fragment in own)
        if total != int(record['length_bp']):
            raise ValueError(f'Fragment lengths do not cover {record["record_id"]}')
        weight = sum(float(fragment['weight']) for fragment in own)
        if abs(weight - 1.0) > 1e-12:
            raise ValueError(f'Fragment weights do not sum to one for {record["record_id"]}')


def _fragment_rows(fragments):
    by_record = {}
    for fragment in fragments:
        by_record.setdefault(fragment['record_id'], []).append(fragment)
    return by_record


def compute(records, fragments, stage1, stage2, labels, thresholds):
    """Return per-record results keyed by representative identifier."""
    predicted = [fragment for fragment in fragments if fragment['predicted'] == '1']
    positions = {fragment['fragment_id']: index for index, fragment in enumerate(predicted)}
    if len(positions) != len(predicted) or len(predicted) != len(stage1):
        raise ValueError('Fragment identifiers do not match the probability rows')
    by_representative = _fragment_rows(fragments)
    results = {}
    for representative in {record['representative_id'] for record in records
                           if record['status'] != STATUS_SKIPPED}:
        planned = by_representative[representative]
        if any(fragment['predicted'] != '1' for fragment in planned):
            results[representative] = {'status': STATUS_INCOMPLETE, 'stage1': None, 'scores': None,
                                       'labels': None, 'ratio': None, 'gate': None}
            continue
        rows = [positions[fragment['fragment_id']] for fragment in planned]
        weights = np.asarray([float(fragment['weight']) for fragment in planned], dtype=np.float64)
        first = stage1[rows]
        weighted = float(np.dot(weights, first))
        if weighted < STAGE1_THRESHOLD:
            results[representative] = {'status': 'Unclassified', 'stage1': weighted,
                                       'scores': [None] * len(labels), 'labels': [0] * len(labels),
                                       'ratio': float(weights[first >= STAGE1_THRESHOLD].sum()),
                                       'gate': False}
            continue
        passed = first >= STAGE1_THRESHOLD
        support = np.where(passed[:, None], stage2[rows], 0.0)
        support = (weights[:, None] * support).sum(axis=0)
        calls = [int(value) for value in (support >= np.asarray(thresholds, dtype=np.float64))]
        results[representative] = {
            'status': 'Inc_called' if any(calls) else 'Inc_no_call',
            'stage1': weighted, 'scores': [float(value) for value in support], 'labels': calls,
            'ratio': float(weights[passed].sum()), 'gate': True,
        }
    return results


def _flat(value, digits=17):
    return 'NA' if value is None else format(float(value), f'.{digits}g')


def _sequence_row(row_index, record, result, labels, scientific_status):
    calls = ';'.join(name for name, active in zip(labels, result['labels'] or []) if active)
    classified = bool(calls)
    final_status = 'NA' if result['scores'] is None else ('Inc_classified' if classified else 'Inc_unclassified')
    internal = 'NA' if result['scores'] is None else result['status']
    result_label = 'NA' if result['scores'] is None else (calls if classified else 'Inc Unclassified')
    scores = [_flat(value) for value in (result['scores'] or [None] * len(labels))]
    return [row_index, record['record_id'], record['header'], int(record['length_bp']), record['status'],
            record['representative_id'], int(record['fragment_count']),
            _flat(result['ratio']), _flat(result['stage1']),
            'NA' if result['gate'] is None else int(bool(result['gate'])),
            result_label, final_status, internal,
            int(sum(result['labels'] or [0] * len(labels))), calls, *scores, scientific_status]


def write_sequence_results(path, records, results, labels, scientific_status):
    fields = ['row_index', 'record_id', 'header', 'length_bp', 'status', 'representative_id',
              'fragment_count', 'scored_length_ratio', 'stage1_weighted', 'gate_pass', 'result',
              'final_status', 'internal_status', 'predicted_label_count', 'predicted_labels',
              *labels, 'scientific_status']
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(fields)
        for record in records:
            if record['status'] == STATUS_SKIPPED:
                result = {'status': STATUS_SKIPPED, 'stage1': None, 'scores': None,
                          'labels': None, 'ratio': None, 'gate': None}
            else:
                result = results[record['representative_id']]
            writer.writerow(_sequence_row(int(record['row_index']), record, result, labels, scientific_status))
    return fields


def write_fragment_scores(path, records, fragments, stage1, stage2, labels, scientific_status):
    by_representative = _fragment_rows(fragments)
    order = {fragment['fragment_id']: index for index, fragment in enumerate(
        fragment for fragment in fragments if fragment['predicted'] == '1')}
    fields = ['record_id', 'representative_id', 'fragment_id', 'segment_index', 'start_bp', 'stop_bp',
              'length_bp', 'weight', 'stage1', 'gate_pass', *labels, 'scientific_status']
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(fields)
        for record in records:
            if record['status'] == STATUS_SKIPPED:
                continue
            for planned in by_representative[record['representative_id']]:
                base = [record['record_id'], record['representative_id'], planned['fragment_id'],
                        planned['segment_index'], planned['start_bp'], planned['stop_bp'],
                        planned['length_bp'], planned['weight']]
                if planned['predicted'] != '1':
                    writer.writerow([*base, 'NA', 'NA', *(['NA'] * len(labels)), scientific_status])
                    continue
                position = order[planned['fragment_id']]
                value = stage1[position]
                gate = int(value >= STAGE1_THRESHOLD)
                scores = [format(float(v), '.17g') for v in stage2[position]] if gate else ['NA'] * len(labels)
                writer.writerow([*base, format(float(value), '.17g'), gate, *scores, scientific_status])
    return fields


def aggregate(prepared_dir, fragment_dir, output, *, labels, thresholds, threshold_mode, scientific_status,
              run_id=None, fragment_input_sha256=None, model_manifest_sha256=None):
    """Write the two weighted result tables and aggregation.json."""
    prepared_dir, fragment_dir, output = Path(prepared_dir), Path(fragment_dir), Path(output)
    prepare, records, fragments = load_prepared(prepared_dir)
    prediction, stage1, stage2 = load_fragment_run(fragment_dir)
    fragments_digest = sha256(prepared_dir / 'fragments.fasta')
    validate(prepare, records, fragments, prediction, stage1, stage2,
             prepared_dir / 'fragments.fasta', labels, thresholds, threshold_mode,
             fragment_input_sha256=fragment_input_sha256)
    results = compute(records, fragments, stage1, stage2, labels, thresholds)
    sequence_fields = write_sequence_results(output / SEQUENCE_RESULTS, records, results, labels, scientific_status)
    fragment_fields = write_fragment_scores(output / FRAGMENT_SCORES, records, fragments, stage1, stage2,
                                            labels, scientific_status)
    scored = [record for record in records if record['status'] != STATUS_SKIPPED]
    counts = {'record_count': len(records),
              'skipped_below_minimum': sum(1 for r in records if r['status'] == STATUS_SKIPPED),
              'predicted_records': sum(1 for r in scored if results[r['representative_id']]['scores'] is not None),
              'incomplete': sum(1 for r in scored if results[r['representative_id']]['scores'] is None),
              'duplicates': sum(1 for r in records if r['representative_id'] != r['record_id']),
              'gate_passed': sum(1 for r in scored if results[r['representative_id']]['gate']),
              'unclassified': sum(1 for r in scored if results[r['representative_id']]['gate'] is False),
              'inc_called': sum(1 for r in scored if results[r['representative_id']]['gate']
                                and any(results[r['representative_id']]['labels'])),
              'inc_no_call': sum(1 for r in scored if results[r['representative_id']]['gate']
                                 and not any(results[r['representative_id']]['labels']))}
    aggregation = {
        'schema': 1, 'method': METHOD, 'length_mode': 'weighted',
        'length_range_bp': prepare['length_range_bp'],
        'input_sha256': prepare['input_sha256'],
        'prepared': {'fragments_fasta_sha256': sha256(prepared_dir / 'fragments.fasta'),
                     'records_tsv_sha256': sha256(prepared_dir / 'records.tsv'),
                     'fragments_tsv_sha256': sha256(prepared_dir / 'fragments.tsv'),
                     'prepare_sha256': sha256(prepared_dir / 'prepare.json')},
        'fragment_run': {'run_id': run_id,
                         'input_sha256': fragments_digest,
                         'record_count': prediction['record_count'],
                         'threshold_mode': prediction.get('threshold_mode'),
                         'software_version': __version__,
                         'model_manifest_sha256': model_manifest_sha256},
        'threshold_mode': threshold_mode, 'stage1_threshold': STAGE1_THRESHOLD,
        'stage2_thresholds': [float(value) for value in thresholds],
        'label_order': list(labels), 'counts': counts,
        'rules': {'stage1': 'sum(weight*stage1_over_all_fragments)',
                  'stage2': 'sum(weight*stage2_over_gate_passed_fragments)/original_length',
                  'gate_rejected': 'contributes zero; raw score stays NA',
                  'unscoreable_fragment': 'original sequence marked incomplete; scores NA',
                  'operator': '>=', 'rounding': 'none'},
        'sequence_results_fields': sequence_fields,
        'fragment_scores_fields': fragment_fields,
        'outputs': {SEQUENCE_RESULTS: sha256(output / SEQUENCE_RESULTS),
                    FRAGMENT_SCORES: sha256(output / FRAGMENT_SCORES)},
    }
    write_json(output / AGGREGATION, aggregation)
    return aggregation


def recompute(run_dir, output=None, *, verify=True, expected_manifest_sha256=None):
    """Recompute a published weighted Run from its sealed raw probabilities."""
    from .artifact_manifest import verify_artifacts

    run_dir = Path(run_dir)
    if verify:
        verify_artifacts(run_dir, expected_manifest_sha256=expected_manifest_sha256)
    prepared_dir = run_dir / 'prepared'
    aggregation = read_json(run_dir / AGGREGATION)
    prepare, records, fragments = load_prepared(prepared_dir)
    prediction, stage1, stage2 = load_fragment_run(run_dir)
    labels = aggregation['label_order']
    thresholds = aggregation['stage2_thresholds']
    validate(prepare, records, fragments, prediction, stage1, stage2,
             prepared_dir / 'fragments.fasta', labels, thresholds, aggregation['threshold_mode'],
             fragment_input_sha256=aggregation['fragment_run'].get('input_sha256'))
    results = compute(records, fragments, stage1, stage2, labels, thresholds)
    mismatches = []
    expected = {}
    with (run_dir / SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            expected[row['record_id']] = row
    for record in records:
        row = expected.get(record['record_id'])
        if row is None:
            mismatches.append({'record_id': record['record_id'], 'reason': 'missing result row'})
            continue
        if record['status'] == STATUS_SKIPPED:
            if row['final_status'] != 'NA':
                mismatches.append({'record_id': record['record_id'], 'reason': 'skipped row has a result'})
            continue
        result = results[record['representative_id']]
        if result['scores'] is None:
            if row['final_status'] != 'NA':
                mismatches.append({'record_id': record['record_id'], 'reason': 'incomplete row has a result'})
            continue
        if row['final_status'] == 'NA':
            mismatches.append({'record_id': record['record_id'], 'reason': 'predicted row is incomplete'})
            continue
        if abs(float(row['stage1_weighted']) - result['stage1']) > TOLERANCE:
            mismatches.append({'record_id': record['record_id'], 'reason': 'stage1 mismatch'})
            continue
        if abs(float(row['scored_length_ratio']) - result['ratio']) > TOLERANCE:
            mismatches.append({'record_id': record['record_id'], 'reason': 'coverage mismatch'})
            continue
        stored = [_number(row[label]) for label in labels]
        for label, actual, candidate in zip(labels, stored, result['scores']):
            if (actual is None) != (candidate is None) or (actual is not None and abs(actual - candidate) > TOLERANCE):
                mismatches.append({'record_id': record['record_id'], 'reason': f'support mismatch: {label}'})
                break
        calls = ';'.join(label for label, active in zip(labels, result['labels']) if active)
        stored_calls = row['predicted_labels']
        if calls != stored_calls:
            mismatches.append({'record_id': record['record_id'], 'reason': 'label call mismatch'})
    report = {'status': 'PASS' if not mismatches else 'FAIL',
              'run_id': aggregation['fragment_run'].get('run_id'),
              'method': METHOD, 'tolerance': TOLERANCE, 'record_count': len(records),
              'mismatches': mismatches, 'aggregation_sha256': sha256(run_dir / AGGREGATION),
              'sequence_results_sha256': sha256(run_dir / SEQUENCE_RESULTS),
              'fragment_scores_sha256': sha256(run_dir / FRAGMENT_SCORES)}
    if output is not None:
        Path(output).mkdir(parents=True, exist_ok=True)
        write_json(Path(output) / 'recompute.json', report)
    return report
