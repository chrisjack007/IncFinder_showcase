"""Resolve a prediction policy once, before any output selection or model access."""

import hashlib
import json
import math
import re
from pathlib import Path

from .common import ROOT, load_thresholds, read_json, sha256


def _object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'Duplicate threshold key: {key}')
        obj[key] = value
    return obj


def _number(value):
    if type(value) not in (int, float) or not 0 < value <= 1 or not math.isfinite(value):
        raise ValueError('Thresholds must be finite numbers in (0, 1]')
    return float(value)


def _argument(value):
    if not re.fullmatch(r'[+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?', value):
        raise ValueError(f'Invalid threshold number: {value!r}')
    return _number(float(value))


def _policy(doc, source, digest=None):
    if not isinstance(doc, dict) or set(doc) - {
        'model', 'schema_version', 'base_mode', 'stage1_threshold', 'stage2_thresholds'
    }:
        raise ValueError('Expected a JSON object with only documented threshold keys')
    if type(doc.get('schema_version')) is not int or doc['schema_version'] != 1:
        raise ValueError('Expected schema_version 1')
    if doc.get('model') != 'NT_V3':
        raise ValueError('Threshold model must be NT_V3')
    contract = read_json(ROOT / 'config/contract.json')
    labels = contract['labels']
    defaults = load_thresholds(contract)
    if 'base_mode' in doc and doc['base_mode'] != 'ct':
        raise ValueError('The only supported base_mode is ct')
    changes = doc.get('stage2_thresholds', {})
    if not isinstance(changes, dict) or ('stage2_thresholds' in doc and not changes):
        raise ValueError('stage2_thresholds must be a nonempty object')
    unknown = set(changes) - set(labels)
    if unknown:
        raise ValueError('Unknown threshold labels: ' + ', '.join(sorted(unknown)))
    if 'base_mode' not in doc and ('stage1_threshold' not in doc or set(changes) != set(labels)):
        raise ValueError('Without base_mode supply Stage1 and all 21 Stage2 thresholds')
    if not changes and 'stage1_threshold' not in doc:
        raise ValueError('At least one threshold is required')
    first = _number(doc.get('stage1_threshold', 0.5))
    second = [_number(changes.get(label, value)) for label, value in zip(labels, defaults)]
    if source not in ('manual', 'file') or (
        source == 'file' and not re.fullmatch('[0-9a-f]{64}', str(digest))
    ) or (source == 'manual' and digest is not None):
        raise ValueError('Invalid source for custom thresholds')
    return {
        'source': source,
        'file_sha256': digest,
        'default_table': 'NT_V3/ct',
        'default_sha256': sha256(ROOT / 'config/thresholds.tsv'),
        'specified': doc,
        'stage1_threshold': first,
        'stage2_thresholds': second,
    }


def validate(policy):
    if not isinstance(policy, dict):
        raise ValueError('Missing custom threshold policy')
    actual = _policy(policy.get('specified'), policy.get('source'), policy.get('file_sha256'))
    if actual != policy or any(type(x) is not float for x in (
        policy['stage1_threshold'], *policy['stage2_thresholds']
    )):
        raise ValueError('Custom threshold policy differs from the resolved values')
    return actual


def resolve(options):
    """Consume CLI-only inputs. Preserve explicit preset selection for conflict checks."""
    first = options.pop('stage1_threshold', None)
    second = options.pop('stage2_threshold', None)
    file = options.pop('threshold_file', None)
    manual = first is not None or second is not None
    if sum((manual, file is not None, 'threshold_mode' in options)) > 1:
        raise ValueError('Choose only one of --threshold-mode, manual thresholds or --threshold-file')
    if file is not None:
        path = Path(file).expanduser()
        if not path.is_file():
            raise ValueError('Expected a regular UTF-8 threshold JSON file')
        raw = path.read_bytes()
        try:
            doc = json.loads(raw.decode('utf-8'), object_pairs_hook=_object)
        except RecursionError as exc:
            raise ValueError('Threshold JSON nesting is too deep') from exc
        policy = _policy(doc, 'file', hashlib.sha256(raw).hexdigest())
    elif manual:
        doc = {'schema_version': 1, 'model': 'NT_V3', 'base_mode': 'ct'}
        if first is not None:
            if len(first) != 1:
                raise ValueError('Specify --stage1-threshold only once')
            doc['stage1_threshold'] = _argument(first[0])
        if second:
            if len(second) == 1 and '=' not in second[0]:
                labels = read_json(ROOT / 'config/contract.json')['labels']
                doc['stage2_thresholds'] = dict.fromkeys(labels, _argument(second[0]))
            else:
                pairs = []
                for item in second:
                    label, sep, value = item.partition('=')
                    if not sep or not label:
                        raise ValueError('Use one uniform value or repeat LABEL=VALUE, never both')
                    pairs.append((label, _argument(value)))
                doc['stage2_thresholds'] = _object(pairs)
        policy = _policy(doc, 'manual')
    else:
        return
    options.update(threshold_mode='custom', threshold_policy=policy)


def for_worker(mode, serialized, contract):
    if mode == 'custom':
        policy = validate(json.loads(serialized or 'null', object_pairs_hook=_object))
        return policy['stage1_threshold'], policy['stage2_thresholds'], {'threshold_policy': policy}
    if serialized is not None or mode not in ('ct', 'u05'):
        raise ValueError('Invalid preset or unexpected threshold overrides')
    return 0.5, load_thresholds(contract) if mode == 'ct' else [0.5] * 21, {}
