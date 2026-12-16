"""Bind whole-sequence rows to the verified fragment table and feature order."""

import csv
from .result_layout import member, logical
from dataclasses import dataclass
from math import isfinite

from .common import read_json, sha256
from .length_mode import METHOD, STATUS_INCOMPLETE, STATUS_SKIPPED, Plan, fragment_identities, plan_input
from .weighted_aggregate import AGGREGATION, FRAGMENT_SCORES, SEQUENCE_RESULTS, load_prepared, recompute


def _names(value):
    if value == 'NA':
        return None
    return value.split(';') if value else []


def _gate(value):
    return bool(value) if isfinite(value) else None


def _verify_mapping(plan, records, fragments):
    """Compare coordinates and identities, including rows absent from features."""
    if len(records) != len(plan.records) or len(fragments) != len(plan.representative_fragments):
        raise ValueError('Prepared mapping has missing or extra records or fragments')
    for record, stored in zip(plan.records, records):
        expected = (
            record.row_index, record.record_id, record.header, record.length,
            record.sequence_sha256, record.status, record.representative_id,
            len(record.fragments), record.reason or '',
        )
        if list(stored.values()) != list(map(str, expected)):
            raise ValueError('Prepared original record mapping differs from verified input')
    for part, stored in zip(plan.representative_fragments, fragments):
        expected = (
            part.fragment_id, part.record_id, part.segment_index, part.start, part.stop,
            part.length, format(part.weight, '.17g'), int(part.predicted),
        )
        if list(stored.values()) != list(map(str, expected)):
            raise ValueError('Prepared fragment mapping differs from verified input')


@dataclass
class WeightedEvidence:
    plan: Plan
    rows: list
    representatives: dict
    positions: dict

    def verify_features(self, records):
        if records != fragment_identities(self.plan):
            raise ValueError('Feature row order, identifiers or digests differ from planned fragments')

    def status_counts(self):
        keys = ('Unclassified', 'Inc_no_call', 'Inc_called', STATUS_INCOMPLETE, STATUS_SKIPPED)
        counts = dict.fromkeys(keys, 0)
        for row in self.rows:
            key = row['internal_status'] if row['internal_status'] != 'NA' else row['status']
            counts[key] += 1
        return counts

    def fragment(self, part, data, names):
        index = self.positions.get(part.fragment_id)
        detail = {
            'fragment_id': part.fragment_id, 'segment_index': part.segment_index,
            'start_bp': part.start, 'stop_bp': part.stop, 'length_bp': part.length,
            'weight': part.weight, 'sequence_sha256': part.sequence_sha256,
            'feature_row_index': index, 'stage1_probability': None, 'gate_pass': None,
            'called_labels': None, 'stage2_probabilities': None,
            'status': 'not_scored', 'reason': 'all_n_fragment',
        }
        if index is None:
            return detail
        first = float(data['stage1'][index])
        passed = _gate(float(data['gate'][index]))
        state = str(data['internal_status'][index])
        detail.update(stage1_probability=first if isfinite(first) else None, gate_pass=passed,
                      status=state, reason='')
        if state == 'failed':
            detail['reason'] = 'fragment_inference_failed'
            detail['failed_stage'] = 'stage1' if passed is None else 'stage2'
            return detail
        if passed:
            detail['stage2_probabilities'] = data['stage2'][index].tolist()
        else:
            detail['reason'] = 'gate_rejected'
        detail['called_labels'] = [name for name, hit in zip(names, data['labels'][index]) if hit]
        return detail

    def original(self, index, data, names):
        row = self.rows[index]
        record = self.plan.records[index]
        first = row['stage1_weighted']
        gate = row['gate_pass']
        count = row['predicted_label_count']
        return {
            'record_id': record.record_id, 'length_bp': record.length,
            'representative_id': record.representative_id,
            'representative_row_index': self.representatives[record.representative_id],
            'status': row['status'], 'internal_status': row['internal_status'],
            'final_status': row['final_status'], 'result': row['result'],
            'stage1_probability': None if first == 'NA' else float(first),
            'gate_pass': None if gate == 'NA' else gate == '1',
            'predicted_label_count': None if count == 'NA' else int(count),
            'called_labels': None if count == 'NA' else _names(row['predicted_labels']),
            'candidate_labels': _names(row['candidate_labels']),
            'incomplete_fragment_labels': _names(row['incomplete_fragment_labels']),
            'fragment_support_reason': row['fragment_support_reason'],
            'unscoreable_reason': row['unscoreable_reason'],
            'failed_fragment_id': _names(row['failed_fragment_id']),
            'fragments': [self.fragment(part, data, names) for part in record.fragments],
        }


def verified_plan(root, source, summary, prediction):
    """Replan the authenticated original without writing over any run evidence."""
    metadata = read_json(member(root, AGGREGATION))
    if 'candidate_labels' not in (metadata.get('sequence_results_fields') or []):
        raise ValueError('Historical weighted layouts do not support row lineage')
    prepared, records, fragments = load_prepared(member(root, 'prepared'))
    plan = plan_input(source)
    bound = summary['weighted']
    if (
        prepared['method'] != METHOD or bound['method'] != METHOD
        or tuple(prepared['length_range_bp']) != plan.limits
        or prepared['counts'] != plan.counts
        or summary['input']['sha256'] != plan.input_sha256
        or prepared['input_sha256'] != plan.input_sha256
        or metadata['input_sha256'] != plan.input_sha256
        or (prediction.get('output_schema_version') != 4 and
            metadata['scientific_status'] != prediction['scientific_status'])
        or metadata['threshold_mode'] != prediction['threshold_mode']
        or metadata['fragment_run']['run_id'] != summary['run_id']
        or summary['fragment_count'] != len(plan.fragments)
        or prediction['input']['sha256'] != prepared['outputs']['fragments.fasta']
        or bound['aggregation_sha256'] != sha256(member(root, AGGREGATION))
        or any(metadata['outputs'][name] != sha256(member(root, name))
               for name in (SEQUENCE_RESULTS, FRAGMENT_SCORES))
    ):
        raise ValueError('Weighted lineage input, run or aggregate identity mismatch')
    _verify_mapping(plan, records, fragments)
    if recompute(root, verify=False)['status'] != 'PASS':
        raise ValueError('Weighted sequence results disagree with verified fragment probabilities')
    with (root / SEQUENCE_RESULTS).open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    return WeightedEvidence(
        plan, rows, {r.record_id: r.row_index for r in plan.records},
        {part.fragment_id: index for index, part in enumerate(plan.fragments)},
    )


def weighted_record_graph(graph, evidence, index):
    plan = evidence.weighted
    row = plan.original(index, evidence.arrays, evidence.context['label_order'])
    prefix = f'row/{index}'
    paths = {'prepared/records.tsv', 'prepared/fragments.tsv', 'probabilities.npz',
             'fragment_scores.tsv', 'aggregation.json', 'sequence_results.csv'}
    files = {logical(item['path']): graph.artifact(item) for item in evidence.manifest['artifacts']
             if item['storage'] == 'retained' and logical(item['path']) in paths}
    source = graph.entity(graph.key(prefix + '/input'), 'Original record', kind='record',
                          row_index=index, record_id=row['record_id'],
                          sequence_sha256=plan.plan.records[index].sequence_sha256)
    graph.derive(source, graph.artifact(evidence.inputs['input']))
    graph.derive(source, files['prepared/records.tsv'])
    representative = row['representative_row_index']
    if representative != index:
        parent = graph.entity(graph.key(f'row/{representative}/input'), 'Representative record',
                              kind='record', row_index=representative, record_id=row['representative_id'])
        graph.derive(parent, files['prepared/records.tsv'])
        graph.derive(source, parent)
    else:
        parent = source
    parents = [source, files['aggregation.json'], graph.policy('output')]
    for part in row['fragments']:
        label = f"Fragment {part['segment_index']}"
        key = f"row/{representative}/part/{part['segment_index']}"
        fragment = graph.entity(graph.key(key), label, kind='record', **part)
        inputs = [parent, files['prepared/fragments.tsv'], files['fragment_scores.tsv']]
        position = part['feature_row_index']
        if position is not None:
            features = graph.artifact(evidence.inputs['features'])
            feature = graph.entity(graph.key(key + '/feature'), f'Feature row {position}',
                                   kind='record', artifact_id=features, row_index=position)
            action = graph.activity(key + '/feature', f'Bind feature row {position}',
                                    evidence.inputs['features']['stage'], 'feature_metadata')
            origins = [parent, features, graph.artifact(evidence.inputs['feature_metadata'])]
            if evidence.inputs['features']['stage'] == 'embedding':
                origins.append(graph.model('encoder'))
            graph.generate(action, feature, origins)
            inputs.extend([feature, files['probabilities.npz'], graph.model('stage1'),
                           graph.gate_threshold(), graph.policy('scientific'), graph.policy('runtime')])
            if part['gate_pass']:
                inputs.extend([graph.model('stage2'), graph.label_thresholds()])
        action = graph.activity(key, f'Trace {label}', 'classification', 'verified_fragment_mapping')
        graph.generate(action, fragment, inputs)
        parents.append(fragment)
    result = graph.entity(graph.key(prefix + '/result'), 'Full-length result', kind='record',
                          row_index=index, artifact_id=files['sequence_results.csv'],
                          **{key: value for key, value in row.items() if key != 'fragments'})
    action = graph.activity(prefix + '/result', 'Report original record', 'classification', 'verified_aggregation')
    graph.generate(action, result, parents)
    graph.derive(result, files['sequence_results.csv'])
    return graph.result(row_index=index, row=row)
