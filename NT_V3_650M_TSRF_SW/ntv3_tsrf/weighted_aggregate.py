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
from .sequence_table import columns, reject_obsolete, review_columns
from .result_layout import member
from itertools import zip_longest
from math import isfinite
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
# The sealed V2 contract covers both layouts.  A method name alone cannot
# distinguish a 39-column v2 Run from a 42-column v2 Run.
_LEGACY_METHODS = {
    f'0.5.0rc2.post{post}': f'full_length_weighted_v{1 if post < 17 else 2}'
    for post in range(9, 20)
}
_SUPPORT_FIELDS = ['candidate_labels', 'incomplete_fragment_labels', 'fragment_support_reason']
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
    if set(prepare.get('outputs') or {}) != {'fragments.fasta', 'records.tsv', 'fragments.tsv'}:
        raise ValueError('Unexpected or missing prepared file')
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
    prediction = read_json(member(directory, 'prediction.json'))
    with np.load(member(directory, 'probabilities.npz'), allow_pickle=False) as arrays:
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
    if threshold_mode not in ('ct', 'u05', 'custom'):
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
            if (
                not finite_first
                or passes_gate(first, prediction.get('stage1_threshold', STAGE1_THRESHOLD))
                or not np.isnan(second).all()
            ):
                raise ValueError(f'{identifier}: recorded gate_rejected state is inconsistent')
            states[identifier] = 'gate_rejected'
        elif status == 'scored':
            if not finite_first:
                raise ValueError(f'{identifier}: scored fragment has a non-finite Stage 1')
            if (
                passes_gate(first, prediction.get('stage1_threshold', STAGE1_THRESHOLD))
                and not finite_second
            ):
                raise ValueError(
                    f'{identifier}: gate-passed scored fragment has non-finite Stage 2'
                )
            if (
                not passes_gate(first, prediction.get('stage1_threshold', STAGE1_THRESHOLD))
                and not np.isnan(second).all()
            ):
                raise ValueError(f'{identifier}: gate-rejected scored fragment has finite Stage 2')
            states[identifier] = 'scored'
        elif status not in (None, ''):
            raise ValueError(f'{identifier}: unknown fragment status {status!r}')
        elif not finite_first:
            states[identifier] = 'failed'
        elif passes_gate(first, prediction.get('stage1_threshold', STAGE1_THRESHOLD)):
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
        if not passes_gate(weighted, prediction.get('stage1_threshold', STAGE1_THRESHOLD)):
            results[representative] = {
                'status': 'Unclassified',
                'supported': evidence,
                'stage1': weighted,
                'scores': [None] * len(labels),
                'labels': [0] * len(labels),
                'ratio': float(
                    weights[
                        passes_gate(first, prediction.get('stage1_threshold', STAGE1_THRESHOLD))
                    ].sum()
                ),
                'gate': False,
                'reason': '',
                'failed': [],
            }
            continue
        passed = passes_gate(first, prediction.get('stage1_threshold', STAGE1_THRESHOLD))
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


def _sequence_row(row_index, record, result, labels, historical=None, *, legacy=False):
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
    if legacy and result.get('reason') != 'fragment_inference_failed':
        status = record['status']
    count = int(sum(result['labels'])) if complete else (0 if legacy else 'NA')
    row = [
        row_index,
        record['record_id'],
        *(['weighted'] if historical is None else []),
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
        count,
        calls,
        *scores,
        result.get('reason', ''),
        ';'.join(result.get('failed', [])),
        *([historical] if historical is not None else []),
    ]
    if legacy:
        return row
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
    return [*row, candidates, partial, reason]


def _sequence_fields(labels, *, legacy=False, historical=False):
    if not historical:
        return columns(labels)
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
        *([] if legacy else _SUPPORT_FIELDS),
    ]


def _sequence_rows(records, results, labels, historical=None, *, legacy=False):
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
        yield _sequence_row(
            int(record['row_index']), record, result, labels, historical, legacy=legacy
        )


def write_sequence_results(path, records, results, labels):
    fields = _sequence_fields(labels)
    with Path(path).open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(fields)
        writer.writerows(_sequence_rows(records, results, labels))
    return fields


def _fragment_fields(labels, *, historical=False):
    return [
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
        *(['scientific_status'] if historical else []),
    ]


def write_fragment_scores(path, records, fragments, stage1, stage2, labels, prediction):
    by_representative = _fragment_rows(fragments)
    predicted = [fragment for fragment in fragments if fragment['predicted'] == '1']
    order = {fragment['fragment_id']: index for index, fragment in enumerate(predicted)}
    states = _fragment_states(predicted, prediction, stage1, stage2, order)
    fields = _fragment_fields(labels)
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
                        ]
                    )
                    continue
                value = stage1[position]
                gate = int(passes_gate(value, prediction.get('stage1_threshold', STAGE1_THRESHOLD)))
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
                    ]
                )
    return fields


def _counts(records, results):
    scored = [record for record in records if record['status'] != STATUS_SKIPPED]
    return {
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


def aggregate(
    prepared_dir,
    fragment_dir,
    output,
    *,
    labels,
    thresholds,
    threshold_mode,
    run_id=None,
    fragment_input_sha256=None,
    model_manifest_sha256=None,
):
    """Write the two weighted result tables and aggregation.json."""
    prepared_dir, fragment_dir, output = Path(prepared_dir), Path(fragment_dir), Path(output)
    prepare, records, fragments = load_prepared(prepared_dir)
    prediction, stage1, stage2 = load_fragment_run(fragment_dir)
    reject_obsolete(prediction)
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
    sequence_fields = write_sequence_results(output / SEQUENCE_RESULTS, records, results, labels)
    fragment_fields = write_fragment_scores(
        output / FRAGMENT_SCORES,
        records,
        fragments,
        stage1,
        stage2,
        labels,
        prediction,
    )
    counts = _counts(records, results)
    aggregation = {
        'schema': 2,
        'output_schema_version': 4,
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
        'stage1_threshold': prediction.get('stage1_threshold', STAGE1_THRESHOLD),
        **(
            {'threshold_policy': prediction['threshold_policy']}
            if threshold_mode == 'custom'
            else {}
        ),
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


def _check_coordinates(prepare, records, fragments):
    # Check the stored boundaries against their original rule.  Never replace
    # the prepared coordinates or weights with a newly generated plan.
    lower, upper = prepare['length_range_bp']
    if not 0 < lower < upper:
        raise ValueError('Invalid prepared length range')
    groups = _fragment_rows(fragments)
    for record in records:
        key = record['record_id']
        if key != record['representative_id'] or record['status'] == STATUS_SKIPPED:
            continue
        length = int(record['length_bp'])
        rows = groups.pop(key, [])
        full, tail = divmod(length, upper)
        if not rows or len(rows) != full + bool(tail) or len(rows) != int(record['fragment_count']):
            raise ValueError(f'Fragment count differs from the recorded method: {key}')
        stop = 0
        for index, row in enumerate(rows):
            size = upper if index < full else tail
            if full and 0 < tail < lower and index >= full - 1:
                merged = tail if prepare['method'] == 'full_length_weighted_v1' else 0
                first = (upper + merged + 1) // 2
                size = first if index == full - 1 else upper + tail - first
            start, stop = stop + 1, stop + size
            weight = float(row['weight'])
            if (
                not lower <= size <= upper
                or int(row['segment_index']) != index + 1
                or int(row['length_bp']) != size
                or int(row['start_bp']) != start
                or int(row['stop_bp']) != stop
                or not isfinite(weight)
                or abs(weight - size / length) > 1e-12
            ):
                raise ValueError(
                    f'Fragment coordinates or weight differ from the recorded method: {key}'
                )
    if groups:
        raise ValueError('Prepared fragments have unknown representatives')


def _weighted_layout(root, prepare, aggregation, prediction):
    method = prepared_method(prepare)
    if aggregation.get('method') != method:
        raise ValueError('Aggregation method differs from the prepared method')
    producer = aggregation.get('fragment_run') or {}
    version = producer.get('software_version')
    if not isinstance(version, str) or (
        version not in _LEGACY_METHODS
        and version not in ('0.5.0rc2.post20', '0.5.0rc2.post21', __version__)
    ):
        raise ValueError('Unknown weighted producer version')
    legacy = version in _LEGACY_METHODS
    summary_path = member(root, 'run_summary.json')
    # The low-level aggregate() helper can also reaggregate a stored v1 plan
    # with the current writer. Sealed Runs must match the producing release.
    if (legacy or summary_path.is_file()) and method != _LEGACY_METHODS.get(
        version, 'full_length_weighted_v2'
    ):
        raise ValueError('Weighted method differs from the producer version')
    labels = aggregation.get('label_order')
    if (
        aggregation.get('schema') != 2
        or aggregation.get('length_mode') != 'weighted'
        or aggregation.get('length_range_bp') != prepare['length_range_bp']
        or aggregation.get('input_sha256') != prepare['input_sha256']
        or producer.get('input_sha256') != prepare['outputs']['fragments.fasta']
        or producer.get('record_count') != prediction.get('record_count')
        or producer.get('threshold_mode') != prediction.get('threshold_mode')
        or aggregation.get('prepared')
        != {
            'fragments_fasta_sha256': prepare['outputs']['fragments.fasta'],
            'records_tsv_sha256': prepare['outputs']['records.tsv'],
            'fragments_tsv_sha256': prepare['outputs']['fragments.tsv'],
            'prepare_sha256': sha256(member(root, 'prepared/prepare.json')),
        }
        or not isinstance(labels, list)
        or len(labels) != 21
        or not all(isinstance(name, str) and name for name in labels)
        or len(set(labels)) != len(labels)
        or labels != prediction.get('label_order')
        or aggregation.get('stage1_threshold') != prediction.get('stage1_threshold')
        or aggregation.get('threshold_policy') != prediction.get('threshold_policy')
        or (
            prediction.get('threshold_mode') != 'custom'
            and prediction.get('stage1_threshold') != STAGE1_THRESHOLD
        )
        or aggregation.get('stage2_thresholds') != prediction.get('stage2_thresholds')
        or aggregation.get('threshold_mode') != prediction.get('threshold_mode')
    ):
        raise ValueError('Inconsistent weighted aggregation contract')
    schema = prediction.get('output_schema_version')
    if schema == 4:
        reject_obsolete(aggregation)
        reject_obsolete(prediction)
        if aggregation.get('output_schema_version') != 4 or version != __version__:
            raise ValueError('Weighted V4 producer mismatch')
        status = None
    else:
        status = prediction.get('scientific_status')
        if not status or aggregation.get('scientific_status', status if legacy else None) != status:
            raise ValueError('Inconsistent weighted scientific status')
    if summary_path.is_file():
        summary = read_json(summary_path)
        bound = summary.get('weighted') or {}
        if (
            summary.get('version', version) != version
            or summary.get('length_mode') != 'weighted'
            or summary.get('run_id') != producer.get('run_id')
            or bound.get('method') != method
            or bound.get('aggregation_sha256') != sha256(member(root, AGGREGATION))
            or bound.get('counts') != aggregation.get('counts')
            or summary.get('output_schema_version') != schema
            or (
                status is not None
                and (summary.get('prediction') or {}).get('scientific_status') != status
            )
        ):
            raise ValueError(
                'Weighted producer version, method, counts or status differ from summary'
            )
    fields = _sequence_fields(labels, legacy=legacy, historical=status is not None)
    for filename, declared, expected, separator in (
        (SEQUENCE_RESULTS, 'sequence_results_fields', fields, ','),
        (
            FRAGMENT_SCORES,
            'fragment_scores_fields',
            _fragment_fields(labels, historical=status is not None),
            '\t',
        ),
    ):
        with (member(root, filename)).open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream, delimiter=separator)
            actual = next(reader, None)
            if any(len(row) != len(expected) for row in reader):
                raise ValueError(f'Invalid row width in {filename}')
        if actual != expected or aggregation.get(declared) != expected:
            raise ValueError(f'{filename} fields differ from the producer layout')
    return fields, legacy, status


def verify_weighted_layout(directory) -> list[str]:
    """Check the recorded layout and missing-value semantics, returning the original fields."""
    root = Path(directory)
    aggregation = read_json(member(root, AGGREGATION))
    prepare, records, fragments = load_prepared(member(root, 'prepared'))
    fields, legacy, status = _weighted_layout(
        root, prepare, aggregation, read_json(member(root, 'prediction.json'))
    )
    _check_coordinates(prepare, records, fragments)
    if (aggregation.get('counts') or {}).get('record_count') != len(records):
        raise ValueError('Weighted record count differs from the original rows')
    for name in (SEQUENCE_RESULTS, FRAGMENT_SCORES):
        if (aggregation.get('outputs') or {}).get(name) != sha256(member(root, name)):
            raise ValueError(f'Weighted output SHA-256 mismatch: {name}')
    with (root / SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
        for record, row in zip_longest(records, csv.DictReader(stream)):
            if record is None or row is None or None in row or None in row.values():
                raise ValueError('Missing, extra or malformed weighted row')
            if (
                any(
                    row[key] != record[key]
                    for key in (
                        'row_index',
                        'record_id',
                        'header',
                        'length_bp',
                        'representative_id',
                        'fragment_count',
                    )
                )
                or (status is None and row.get('length_mode') != 'weighted')
                or (status is not None and row.get('scientific_status') != status)
            ):
                raise ValueError('Weighted row differs from the recorded input or declared format')
            reason = row['unscoreable_reason']
            skipped = record['status'] == STATUS_SKIPPED
            failed = bool(row['failed_fragment_id'])
            expected_status = STATUS_INCOMPLETE if failed else record['status']
            missing = expected_status in (STATUS_INCOMPLETE, STATUS_SKIPPED)
            if legacy and reason == 'all_n_fragment':
                missing = True
            if (
                row['status'] != expected_status
                or skipped != (reason == 'below_minimum_length')
                or failed != ('fragment_inference_failed' in reason.split(';'))
                or missing != bool(reason)
            ):
                raise ValueError('Invalid weighted row status or missing-result reason')
            names = row['predicted_labels'].split(';') if row['predicted_labels'] else []
            count = len(names)
            expected = ('0' if legacy else 'NA') if missing else str(count)
            if (
                row['predicted_label_count'] != expected
                or names != [label for label in aggregation['label_order'] if label in names]
                or (row['result'] == 'NA') != missing
                or (missing and count)
            ):
                raise ValueError('Invalid predicted_label_count or missing weighted result')
    return fields


def recompute(run_dir, output=None, *, verify=True, expected_manifest_sha256=None):
    """Recompute a published weighted Run from its sealed raw probabilities."""
    from .artifact_manifest import verify_artifacts

    run_dir = Path(run_dir)
    if verify:
        verify_artifacts(run_dir, expected_manifest_sha256=expected_manifest_sha256)
    return _compare_saved(run_dir, output)


def _compare_saved(run_dir, output=None):
    """Compare saved tables using the caller's verified inventory and original layout."""
    prepared_dir = member(run_dir, 'prepared')
    aggregation = read_json(member(run_dir, AGGREGATION))
    prepare, records, fragments = load_prepared(prepared_dir)
    prediction, stage1, stage2 = load_fragment_run(run_dir)
    fields, legacy, status = _weighted_layout(run_dir, prepare, aggregation, prediction)
    _check_coordinates(prepare, records, fragments)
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
    if legacy:
        # The old writer stopped at an unscoreable fragment before reporting
        # any failed fragment in that same record, including in its counts.
        for result in results.values():
            if result['reason'] == 'all_n_fragment;fragment_inference_failed':
                result.update(reason='all_n_fragment', failed=[])
    mismatches = []
    if aggregation.get('counts') != _counts(records, results):
        mismatches.append({'record_id': '', 'reason': 'aggregation counts mismatch'})
    numeric = {'stage1_weighted', 'scored_length_ratio', *labels}
    expected_rows = _sequence_rows(records, results, labels, status, legacy=legacy)
    with (run_dir / SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.reader(stream)
        if next(reader, None) != fields:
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
        'sequence_results_fields': review_columns(fields),
        'tolerance': TOLERANCE,
        'record_count': len(records),
        'mismatches': mismatches,
        'aggregation_sha256': sha256(member(run_dir, AGGREGATION)),
        'sequence_results_sha256': sha256(run_dir / SEQUENCE_RESULTS),
        'fragment_scores_sha256': sha256(member(run_dir, FRAGMENT_SCORES)),
    }
    if output is not None:
        Path(output).mkdir(parents=True, exist_ok=True)
        write_json(Path(output) / 'recompute.json', report)
    return report
