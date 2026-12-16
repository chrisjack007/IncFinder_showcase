"""One row per input record. Never treat direct calls as weighted scores."""
import csv
from itertools import zip_longest

from .result_layout import MAIN, member


def scoring_columns(names):
    tables = {
        'layer1_decisions.csv': [
            'row_index',
            'Header',
            'Length_bp',
            'Stage1_Probability',
            'Stage1_threshold',
            'Stage1_pred',
        ],
        'layer2_probabilities.csv': ['row_index', 'Header', 'gate_pass']
        + ['probability__' + n for n in names],
        'inc_label_predictions.csv': [
            'row_index',
            'Header',
            'Inc_unclassified',
            'Inc_classified',
            'threshold_mode',
        ]
        + names
        + ['gate_pass', 'internal_status'],
        'inc_results.csv': [
            'row_index',
            'Header',
            'Result',
            'final_status',
            'predicted_label_count',
            'predicted_labels',
            'gate_pass',
            'internal_status',
        ],
    }
    return tables


def review_columns(fields):
    """Keep the source order without reissuing retired columns in new receipts."""
    return [field for field in fields if field != 'scientific_status']


def columns(labels):
    return [
        'row_index', 'record_id', 'length_mode', 'header', 'length_bp', 'status',
        'representative_id', 'fragment_count', 'scored_length_ratio', 'stage1_weighted',
        'gate_pass', 'result', 'final_status', 'internal_status', 'predicted_label_count',
        'predicted_labels', *labels, 'unscoreable_reason', 'failed_fragment_id',
        'candidate_labels', 'incomplete_fragment_labels', 'fragment_support_reason',
    ]


def _direct_row(row, ident, labels):
    def safe_text(value):
        return "'" + value if value.lstrip().startswith(('=', '+', '-', '@')) else value

    if (not ident or not row or None in row or None in row.values()
            or str(ident['row_index']) != row['row_index']
            or safe_text(ident['header']) != row['Header']):
        raise ValueError('Direct scoring rows differ from the input order')
    failed = row['internal_status'] == 'failed'
    return [
        row['row_index'], safe_text(ident['record_id']), 'direct', row['Header'],
        str(ident['length_bp']), 'incomplete' if failed else 'predicted',
        safe_text(ident['record_id']), 'NA', 'NA', 'NA', row['gate_pass'], row['Result'],
        row['final_status'], row['internal_status'], row['predicted_label_count'],
        row['predicted_labels'], *(['NA'] * len(labels)),
        'prediction_failed' if failed else '', 'NA', 'NA', 'NA', 'NA',
    ]


def write_direct(root, records, labels):
    with (root / MAIN).open('x', encoding='utf-8-sig', newline='') as output, (
        root / 'inc_results.csv'
    ).open(encoding='utf-8-sig', newline='') as source:
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(columns(labels))
        for record, row in zip_longest(records, csv.DictReader(source)):
            writer.writerow(_direct_row(row, record, labels))


def verify_main(root, summary, context):
    """Check the original-record table against its declared mode and scoring evidence."""
    labels = context['label_order']
    mode = summary.get('length_mode')
    if mode not in ('direct', 'weighted') or (mode == 'weighted') != ('weighted' in summary):
        raise ValueError('Inconsistent length mode')
    expected = summary['input']['record_count']
    if type(expected) is not int or expected <= 0:
        raise ValueError('Invalid original record count')
    with member(root, MAIN).open(encoding='utf-8-sig', newline='') as fp:
        reader = csv.DictReader(fp)
        if reader.fieldnames != columns(labels):
            raise ValueError('Invalid sequence_results.csv columns or order')
        if mode == 'weighted':
            from .weighted_aggregate import verify_weighted_layout

            from .common import read_json

            verify_weighted_layout(root)
            aggregation = read_json(member(root, 'aggregation.json'))
            if (summary['weighted'].get('method') != aggregation.get('method')
                    or summary['weighted'].get('counts') != aggregation.get('counts')):
                raise ValueError('Weighted producer version, method, counts or status differ from summary')
            if (summary['weighted']['counts']['record_count'] != expected
                    or summary['fragment_count'] != context['record_count']):
                raise ValueError('Weighted units conflict with original count')
            return
        with member(root, 'inc_results.csv').open(encoding='utf-8-sig', newline='') as detail, (
            member(root, 'layer1_decisions.csv')
        ).open(encoding='utf-8-sig', newline='') as first:
            count = 0
            for row, score, stage1 in zip_longest(reader, csv.DictReader(detail), csv.DictReader(first)):
                if not row or not score or not stage1 or None in row or None in row.values():
                    raise ValueError('Incorrect number or width of direct sequence rows')
                ident = dict(row_index=count, header=stage1['Header'], record_id=row['record_id'],
                             length_bp=stage1['Length_bp'])
                if (not row['record_id'] or stage1['row_index'] != str(count)
                        or list(row.values()) != _direct_row(score, ident, labels)):
                    raise ValueError(f'Direct field mismatch at row {count}')
                count += 1
            if count != expected or count != context['record_count']:
                raise ValueError('Direct result count differs from original input')


def reject_obsolete(value):
    """Check structural keys and schema arrays, without treating user headers as field names."""
    def reserved(name):
        folded = str(name).casefold().replace('-', '_')
        return folded.endswith(('scientific_status', 'scientific_state', 'scientific_equivalence'))

    if isinstance(value, dict):
        for key, item in value.items():
            if reserved(key):
                raise ValueError(f'Obsolete output key: {key}')
            reject_obsolete(item)
    elif isinstance(value, (tuple, list)):
        for item in value:
            if isinstance(item, str) and reserved(item):
                raise ValueError('Obsolete output column')
            reject_obsolete(item)
