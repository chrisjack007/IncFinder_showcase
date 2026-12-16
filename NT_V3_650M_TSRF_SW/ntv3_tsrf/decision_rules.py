"""Numerical decision rules shared by production classifiers and aggregation."""

import csv

STAGE1_THRESHOLD = 0.5


def passes_gate(values, threshold=STAGE1_THRESHOLD):
    if threshold != STAGE1_THRESHOLD:
        import numpy as np

        return np.asarray(values, dtype=np.float64) >= threshold
    return values >= STAGE1_THRESHOLD


def label_calls(values, thresholds):
    import numpy as np

    return np.asarray(values, dtype=np.float64) >= np.asarray(thresholds, dtype=np.float64)


def called_status(called):
    return 'Inc_called' if called else 'Inc_no_call'


def external_status(called):
    return 'Inc_classified' if called else 'Inc_unclassified'


def read_thresholds(path, labels):
    with path.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    if (
        [r['model_key'] for r in rows] != ['nt_v3'] * 21
        or [int(r['label_order']) for r in rows] != list(range(21))
        or [r['label_name'] for r in rows] != labels
    ):
        raise ValueError('Threshold model, order or labels do not match the contract')
    values = [float(r['threshold']) for r in rows]
    if any(not 0 < t <= 1 for t in values):
        raise ValueError('Thresholds must be in (0, 1]')
    return values
