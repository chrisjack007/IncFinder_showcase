"""Full-length weighted aggregation of fragment-level IncFinder predictions.

The first layer is the length-weighted mean of every fragment's Stage1
probability.  The weights are ``fragment_length / original_length`` and already
sum to one, so the Stage2 support is the length-weighted sum over fragments that
passed the first layer without dividing by the original length again.  A normal
gate-rejected fragment contributes zero and keeps its raw score as NA.  A
locatable failed fragment makes the whole original sequence incomplete instead
of contributing zero.
"""

import csv
from itertools import zip_longest
from pathlib import Path

import numpy as np

from . import __version__
from .common import read_json, sha256, write_json
from .decision_rules import (
    STAGE1_THRESHOLD,
    called_status,
    external_status,
    label_calls,
    passes_gate,
)
from .length_mode import STATUS_INCOMPLETE, STATUS_SKIPPED

TOLERANCE = 1e-7
SEQUENCE_RESULTS = 'sequence_results.csv'
FRAGMENT_SCORES = 'fragment_scores.tsv'
AGGREGATION = 'aggregation.json'
_TAIL_RULES = {
    'full_length_weighted_v1': ('merge_short_tail_into_last_full_fragment_then_split_evenly'),
    'full_length_weighted_v2': ('split_last_full_fragment_then_append_short_tail_to_second_half'),
}


def read_tsv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def _number(value):
    return None if value == 'NA' else float(value)


def prepared_method(prepare: dict[str, object]) -> str:
    """Validate the recorded splitting method without replanning fragments.

    Args:
        prepare: Metadata loaded from the original ``prepare.json``.

    Returns:
        The supported method recorded by the original preparation.

    Raises:
        ValueError: The method is unknown or its tail rule is inconsistent.
    """
    method = prepare.get('method')
    if not isinstance(method, str) or method not in _TAIL_RULES:
        raise ValueError('Unknown prepared weighted method')
    rules = prepare.get('rules')
    if not isinstance(rules, dict) or rules.get('tail_merge') != _TAIL_RULES[method]:
        raise ValueError('Prepared tail rule differs from the recorded method')
    return method


def load_prepared(directory):
    directory = Path(directory)
    prepare = read_json(directory / 'prepare.json')
    prepared_method(prepare)
    records = read_tsv(directory / 'records.tsv')
    fragments = read_tsv(directory / 'fragments.tsv')
    for name, digest in prepare['outputs'].items():
        if sha256(directory / name) != digest:
            raise ValueError(f'Prepared file SHA-256 mismatch: {name}')
    if (
        len(records) != prepare['record_count']
        or len(fragments) != prepare['representative_fragment_count']
    ):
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


def validate(
    prepare,
    records,
    fragments,
    prediction,
    stage1,
    stage2,
    prepared_fasta,
    labels,
    thresholds,
    threshold_mode,
    fragment_input_sha256=None,
):
    predicted = [fragment for fragment in fragments if fragment['predicted'] == '1']
    digest = sha256(prepared_fasta)
    if fragment_input_sha256 is not None and digest != fragment_input_sha256:
        raise ValueError('Prepared fragments FASTA differs from the fragment Run input')
    if prediction['record_count'] != len(predicted) or len(stage1) != len(predicted):
        raise ValueError('Fragment Run row count differs from the prepared table')
    identifiers = [fragment['fragment_id'] for fragment in predicted]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError('Prepared predicted fragment identifiers are not unique')
    if _fasta_ids(prepared_fasta) != identifiers:
        raise ValueError('Prepared fragments FASTA order differs from predicted fragments.tsv rows')
    positions = {fragment['fragment_id']: index for index, fragment in enumerate(predicted)}
    _fragment_states(predicted, prediction, stage1, stage2, positions)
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


def _fasta_ids(path):
    identifiers = []
    with Path(path).open(encoding='utf-8') as stream:
        for line in stream:
            if line.startswith('>'):
                identifiers.append(line[1:].strip().split()[0])
    return identifiers


def _fragment_states(predicted, prediction, stage1, stage2, positions):
    """Return scored/gate_rejected/failed for each predicted fragment.

    ``gate_rejected`` is a normal result and its Stage 2 row is NaN.  A
    recorded ``failed`` fragment may have non-finite values.  Old .6 Runs have
    no ``fragment_status``; infer it from the arrays.
    """
    recorded = prediction.get('fragment_status') or {}
    states = {}
    for fragment in predicted:
        identifier = fragment['fragment_id']
        position = positions[identifier]
        first = stage1[position]
        second = stage2[position]
        finite_first = bool(np.isfinite(first))
        finite_second = bool(np.isfinite(second).all())
        status = recorded.get(identifier)
        if status == 'failed':
            states[identifier] = 'failed'
        elif status == 'gate_rejected':
            if not finite_first or passes_gate(first) or not np.isnan(second).all():
                raise ValueError(f'{identifier}: recorded gate_rejected state is inconsistent')
            states[identifier] = 'gate_rejected'
        elif status == 'scored':
            if not finite_first:
                raise ValueError(f'{identifier}: scored fragment has a non-finite Stage 1')
            if passes_gate(first) and not finite_second:
                raise ValueError(
                    f'{identifier}: gate-passed scored fragment has non-finite Stage 2'
                )
            if not passes_gate(first) and not np.isnan(second).all():
                raise ValueError(f'{identifier}: gate-rejected scored fragment has finite Stage 2')
            states[identifier] = 'scored'
        elif status not in (None, ''):
            raise ValueError(f'{identifier}: unknown fragment status {status!r}')
        elif not finite_first:
            states[identifier] = 'failed'
        elif passes_gate(first):
            if not finite_second:
                states[identifier] = 'failed'
            else:
                states[identifier] = 'scored'
        else:
            if not np.isnan(second).all():
                raise ValueError(
                    f'{identifier}: gate-rejected fragment has a partial finite Stage 2'
                )
            states[identifier] = 'gate_rejected'
    return states


def compute(records, fragments, stage1, stage2, labels, thresholds, prediction):
    """Return per-record results keyed by representative identifier."""
    predicted = [fragment for fragment in fragments if fragment['predicted'] == '1']
    positions = {fragment['fragment_id']: index for index, fragment in enumerate(predicted)}
    if len(positions) != len(predicted) or len(predicted) != len(stage1):
        raise ValueError('Fragment identifiers do not match the probability rows')
    states = _fragment_states(predicted, prediction, stage1, stage2, positions)
    by_representative = _fragment_rows(fragments)
    results = {}
    for representative in {
        record['representative_id'] for record in records if record['status'] != STATUS_SKIPPED
    }:
        planned = by_representative[representative]
        unscored = any(fragment['predicted'] != '1' for fragment in planned)
        failed = [
            fragment['fragment_id']
            for fragment in planned
            if states.get(fragment['fragment_id']) == 'failed'
        ]
        # Support requires a successful Stage 2 label call. Partial evidence
        # survives even when a different fragment could not be scored.
        valid = [
            positions[f['fragment_id']] for f in planned if states.get(f['fragment_id']) == 'scored'
        ]
        supported = label_calls(stage2[valid], thresholds).any(axis=0)
        evidence = [name for name, hit in zip(labels, supported) if hit]
        if unscored or failed:
            reasons = []
            if unscored:
                reasons.append('all_n_fragment')
            if failed:
                reasons.append('fragment_inference_failed')
            results[representative] = {
                'status': STATUS_INCOMPLETE,
                'stage1': None,
                'scores': None,
                'labels': None,
                'ratio': None,
                'gate': None,
                'reason': ';'.join(reasons),
                'supported': evidence,
                'failed': failed,
            }
            continue
        rows = [positions[fragment['fragment_id']] for fragment in planned]
        weights = np.asarray([float(fragment['weight']) for fragment in planned], dtype=np.float64)
        first = stage1[rows]
        weighted = float(np.dot(weights, first))
        if not passes_gate(weighted):
            results[representative] = {
                'status': 'Unclassified',
                'supported': evidence,
                'stage1': weighted,
                'scores': [None] * len(labels),
                'labels': [0] * len(labels),
                'ratio': float(weights[passes_gate(first)].sum()),
                'gate': False,
                'reason': '',
                'failed': [],
            }
            continue
        passed = passes_gate(first)
        support = np.where(passed[:, None], stage2[rows], 0.0)
        support = (weights[:, None] * support).sum(axis=0)
        calls = [int(value) for value in label_calls(support, thresholds)]
        results[representative] = {
            'status': called_status(any(calls)),
            'supported': evidence,
            'stage1': weighted,
            'scores': [float(value) for value in support],
            'labels': calls,
            'ratio': float(weights[passed].sum()),
            'gate': True,
            'reason': '',
            'failed': [],
        }
    return results


def _flat(value, digits=17):
    return 'NA' if value is None else format(float(value), f'.{digits}g')


def _sequence_row(row_index, record, result, labels, scientific_status):
    calls = ';'.join(name for name, active in zip(labels, result['labels'] or []) if active)
    classified = bool(calls)
    final_status = 'NA' if result['scores'] is None else external_status(classified)
    internal = 'NA' if result['scores'] is None else result['status']
    result_label = (
        'NA' if result['scores'] is None else (calls if classified else 'Inc Unclassified')
    )
    scores = [_flat(value) for value in (result['scores'] or [None] * len(labels))]
    complete = result['labels'] is not None
    status = STATUS_INCOMPLETE if result['status'] == STATUS_INCOMPLETE else record['status']
    candidates, partial, reason = 'NA', '', ''
    if complete:
        selected = {name for name, hit in zip(labels, result['labels']) if hit}
        candidates = ';'.join(name for name in result['supported'] if name not in selected)
        if candidates:
            reason = (
                'below_full_length_label_threshold'
                if result['gate']
                else 'full_length_gate_rejected'
            )
    elif status == STATUS_INCOMPLETE:
        partial = ';'.join(result['supported']) or 'NA'
        reason = 'full_length_incomplete'
    else:
        reason = 'below_minimum_length'
    return [
        row_index,
        record['record_id'],
        record['header'],
        int(record['length_bp']),
        status,
        record['representative_id'],
        int(record['fragment_count']),
        _flat(result['ratio']),
        _flat(result['stage1']),
        'NA' if result['gate'] is None else int(bool(result['gate'])),
        result_label,
        final_status,
        internal,
        int(sum(result['labels'])) if complete else 'NA',
        calls,
        *scores,
        result.get('reason', ''),
        ';'.join(result.get('failed', [])),
        scientific_status,
        candidates,
        partial,
        reason,
    ]


def _sequence_fields(labels):
    return [
        'row_index',
        'record_id',
        'header',
        'length_bp',
        'status',
        'representative_id',
        'fragment_count',
        'scored_length_ratio',
        'stage1_weighted',
        'gate_pass',
        'result',
        'final_status',
        'internal_status',
        'predicted_label_count',
        'predicted_labels',
        *labels,
        'unscoreable_reason',
        'failed_fragment_id',
        'scientific_status',
        'candidate_labels',
        'incomplete_fragment_labels',
        'fragment_support_reason',
    ]


def _sequence_rows(records, results, labels, scientific_status):
    skipped = {
        'status': STATUS_SKIPPED,
        'stage1': None,
        'scores': None,
        'labels': None,
        'ratio': None,
        'gate': None,
        'reason': 'below_minimum_length',
        'failed': [],
    }
    for record in records:
        result = (
            skipped if record['status'] == STATUS_SKIPPED else results[record['representative_id']]
        )
        yield _sequence_row(int(record['row_index']), record, result, labels, scientific_status)


def write_sequence_results(path, records, results, labels, scientific_status):
    fields = _sequence_fields(labels)
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(_sequence_rows(records, results, labels, scientific_status))
    return fields


def write_fragment_scores(
    path, records, fragments, stage1, stage2, labels, scientific_status, prediction
):
    by_representative = _fragment_rows(fragments)
    predicted = [fragment for fragment in fragments if fragment['predicted'] == '1']
    order = {fragment['fragment_id']: index for index, fragment in enumerate(predicted)}
    states = _fragment_states(predicted, prediction, stage1, stage2, order)
    fields = [
        'record_id',
        'representative_id',
        'fragment_id',
        'segment_index',
        'start_bp',
        'stop_bp',
        'length_bp',
        'weight',
        'stage1',
        'gate_pass',
        *labels,
        'failure_reason',
        'scientific_status',
    ]
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(fields)
        for record in records:
            if record['status'] == STATUS_SKIPPED:
                continue
            for planned in by_representative[record['representative_id']]:
                base = [
                    record['record_id'],
                    record['representative_id'],
                    planned['fragment_id'],
                    planned['segment_index'],
                    planned['start_bp'],
                    planned['stop_bp'],
                    planned['length_bp'],
                    planned['weight'],
                ]
                if planned['predicted'] != '1':
                    writer.writerow(
                        [
                            *base,
                            'NA',
                            'NA',
                            *(['NA'] * len(labels)),
                            'all_n_fragment',
                            scientific_status,
                        ]
                    )
                    continue
                position = order[planned['fragment_id']]
                if states.get(planned['fragment_id']) == 'failed':
                    writer.writerow(
                        [
                            *base,
                            'NA',
                            'NA',
                            *(['NA'] * len(labels)),
                            'fragment_inference_failed',
                            scientific_status,
                        ]
                    )
                    continue
                value = stage1[position]
                gate = int(passes_gate(value))
                scores = (
                    [format(float(v), '.17g') for v in stage2[position]]
                    if gate
                    else ['NA'] * len(labels)
                )
                writer.writerow(
                    [
                        *base,
                        format(float(value), '.17g'),
                        gate,
                        *scores,
                        '' if gate else 'gate_rejected',
                        scientific_status,
                    ]
                )
    return fields


def aggregate(
    prepared_dir,
    fragment_dir,
    output,
    *,
    labels,
    thresholds,
    threshold_mode,
    scientific_status,
    run_id=None,
    fragment_input_sha256=None,
    model_manifest_sha256=None,
):
    """Write the two weighted result tables and aggregation.json."""
    prepared_dir, fragment_dir, output = Path(prepared_dir), Path(fragment_dir), Path(output)
    prepare, records, fragments = load_prepared(prepared_dir)
    prediction, stage1, stage2 = load_fragment_run(fragment_dir)
    if prediction.get('scientific_status', scientific_status) != scientific_status:
        raise ValueError('Aggregation scientific status differs from the fragment prediction')
    fragments_digest = sha256(prepared_dir / 'fragments.fasta')
    validate(
        prepare,
        records,
        fragments,
        prediction,
        stage1,
        stage2,
        prepared_dir / 'fragments.fasta',
        labels,
        thresholds,
        threshold_mode,
        fragment_input_sha256=fragment_input_sha256,
    )
    results = compute(records, fragments, stage1, stage2, labels, thresholds, prediction)
    sequence_fields = write_sequence_results(
        output / SEQUENCE_RESULTS, records, results, labels, scientific_status
    )
    fragment_fields = write_fragment_scores(
        output / FRAGMENT_SCORES,
        records,
        fragments,
        stage1,
        stage2,
        labels,
        scientific_status,
        prediction,
    )
    scored = [record for record in records if record['status'] != STATUS_SKIPPED]
    counts = {
        'record_count': len(records),
        'skipped_below_minimum': sum(1 for r in records if r['status'] == STATUS_SKIPPED),
        'predicted_records': sum(
            1 for r in scored if results[r['representative_id']]['scores'] is not None
        ),
        'incomplete': sum(1 for r in scored if results[r['representative_id']]['scores'] is None),
        'duplicates': sum(1 for r in records if r['representative_id'] != r['record_id']),
        'gate_passed': sum(1 for r in scored if results[r['representative_id']]['gate']),
        'unclassified': sum(1 for r in scored if results[r['representative_id']]['gate'] is False),
        'inc_called': sum(
            1
            for r in scored
            if results[r['representative_id']]['gate']
            and any(results[r['representative_id']]['labels'])
        ),
        'inc_no_call': sum(
            1
            for r in scored
            if results[r['representative_id']]['gate']
            and not any(results[r['representative_id']]['labels'])
        ),
        'fragment_failures': sum(len(result['failed']) for result in results.values()),
    }
    aggregation = {
        'schema': 2,
        'scientific_status': scientific_status,
        'method': prepare['method'],
        'length_mode': 'weighted',
        'length_range_bp': prepare['length_range_bp'],
        'input_sha256': prepare['input_sha256'],
        'prepared': {
            'fragments_fasta_sha256': sha256(prepared_dir / 'fragments.fasta'),
            'records_tsv_sha256': sha256(prepared_dir / 'records.tsv'),
            'fragments_tsv_sha256': sha256(prepared_dir / 'fragments.tsv'),
            'prepare_sha256': sha256(prepared_dir / 'prepare.json'),
        },
        'fragment_run': {
            'run_id': run_id,
            'input_sha256': fragments_digest,
            'record_count': prediction['record_count'],
            'threshold_mode': prediction.get('threshold_mode'),
            'software_version': __version__,
            'model_manifest_sha256': model_manifest_sha256,
            'recovery_sha256': prediction.get('recovery_sha256'),
        },
        'threshold_mode': threshold_mode,
        'stage1_threshold': STAGE1_THRESHOLD,
        'stage2_thresholds': [float(value) for value in thresholds],
        'label_order': list(labels),
        'counts': counts,
        'rules': {
            'weights': 'fragment_length_over_original_length',
            'stage1': 'sum(weight*stage1_over_all_fragments)',
            'stage2': 'sum(weight*stage2_over_fragments_with_stage1>=stage1_threshold)',
            'gate_rejected': 'contributes zero; raw score stays NA',
            'unscoreable_fragment': 'any required fragment unscorable => original sequence and duplicates incomplete; scores NA',
            'fragment_failure': 'a locatable fragment failure => affected original sequence and duplicates incomplete; other records continue',
            'candidate_labels': 'called fragment labels minus full-length calls, in model order',
            'incomplete_fragment_labels': 'known fragment calls when full length is incomplete',
            'operator': '>=',
            'rounding': 'none',
        },
        'sequence_results_fields': sequence_fields,
        'fragment_scores_fields': fragment_fields,
        'outputs': {
            SEQUENCE_RESULTS: sha256(output / SEQUENCE_RESULTS),
            FRAGMENT_SCORES: sha256(output / FRAGMENT_SCORES),
        },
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
    if aggregation.get('method') != prepare['method']:
        raise ValueError('Aggregation method differs from the prepared method')
    prediction, stage1, stage2 = load_fragment_run(run_dir)
    labels = aggregation['label_order']
    thresholds = aggregation['stage2_thresholds']
    validate(
        prepare,
        records,
        fragments,
        prediction,
        stage1,
        stage2,
        prepared_dir / 'fragments.fasta',
        labels,
        thresholds,
        aggregation['threshold_mode'],
        fragment_input_sha256=aggregation['fragment_run'].get('input_sha256'),
    )
    results = compute(records, fragments, stage1, stage2, labels, thresholds, prediction)
    mismatches = []
    fields = _sequence_fields(labels)
    numeric = {'stage1_weighted', 'scored_length_ratio', *labels}
    expected_rows = _sequence_rows(records, results, labels, aggregation['scientific_status'])
    with (run_dir / SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream)
        if next(reader, None) != fields or aggregation.get('sequence_results_fields') != fields:
            mismatches.append({'record_id': '', 'reason': 'sequence result fields mismatch'})
        for expected, actual in zip_longest(expected_rows, reader):
            if expected is None or actual is None or len(actual) != len(fields):
                mismatches.append(
                    {
                        'record_id': expected[1] if expected else '',
                        'reason': 'missing, extra or malformed result row',
                    }
                )
                continue
            for name, value, stored in zip(fields, expected, actual):
                if str(value) == stored:
                    continue
                if name in numeric and value != 'NA' and stored != 'NA':
                    try:
                        if abs(float(value) - float(stored)) <= TOLERANCE:
                            continue
                    except ValueError:
                        pass
                mismatches.append({'record_id': expected[1], 'reason': f'{name} mismatch'})
    report = {
        'status': 'PASS' if not mismatches else 'FAIL',
        'run_id': aggregation['fragment_run'].get('run_id'),
        'method': prepare['method'],
        'tolerance': TOLERANCE,
        'record_count': len(records),
        'mismatches': mismatches,
        'aggregation_sha256': sha256(run_dir / AGGREGATION),
        'sequence_results_sha256': sha256(run_dir / SEQUENCE_RESULTS),
        'fragment_scores_sha256': sha256(run_dir / FRAGMENT_SCORES),
    }
    if output is not None:
        Path(output).mkdir(parents=True, exist_ok=True)
        write_json(Path(output) / 'recompute.json', report)
    return report
