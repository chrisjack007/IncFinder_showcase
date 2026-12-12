"""Recover a weighted classification one fragment at a time.

The normal classifier processes all fragments in chunks.  When that worker
fails, this module loads each frozen RF once, retries one fragment at a time and
records the fragments that still fail.  The caller keeps the successful rows and
marks the failed fragments ``failed`` so the aggregation can mark only their
original records and duplicates ``incomplete``.
"""

import argparse
import gc
import json
from pathlib import Path
import sys
import warnings
from tempfile import TemporaryDirectory

from .classify import (
    _result_arrays,
    prepare_model_loading,
    positive_probability,
    validate_features,
    write_block_results,
)
from .decision_rules import STAGE1_THRESHOLD, passes_gate
from .common import ROOT, environment, load_thresholds, read_json, sha256, write_json
from .output_metadata import load_output_contract
from .record_index import indexed_records
from .resources import model_root


def recover(
    input_path,
    features_dir,
    output,
    mode='ct',
    jobs=1,
    scientific_status='UNVERIFIED',
    model_dir=None,
    *,
    index_path=None,
    index_sha256=None,
):
    import joblib
    import numpy as np
    from sklearn.exceptions import InconsistentVersionWarning

    warnings.simplefilter('error', InconsistentVersionWarning)
    output_contract = load_output_contract()
    descriptor_limit = prepare_model_loading()
    directory = model_root(model_dir)
    versions = environment('rf')
    contract = read_json(ROOT / 'config/contract.json')
    thresholds = load_thresholds(contract) if mode == 'ct' else [0.5] * 21
    with indexed_records(input_path, index_path=index_path, index_sha256=index_sha256) as records:
        features = validate_features(features_dir, records, scientific_status=scientific_status)
        count = len(records)
        stage1 = np.full(count, np.nan, dtype=np.float32)
        stage2 = np.full((count, 21), np.nan, dtype=np.float32)
        failures = {}
        model = joblib.load(directory / 'rf/stage1.joblib', mmap_mode='r')
        if model.n_features_in_ != 1536 or model.n_outputs_ != 1 or len(model.estimators_) != 500:
            raise ValueError('Stage1 model structure does not match the frozen contract')
        model.n_jobs = jobs
        for index in range(count):
            try:
                stage1[index] = positive_probability(model, features[index : index + 1])[0]
            except Exception as exc:  # one fragment must not abort the others
                failures[index] = f'stage1: {type(exc).__name__}: {exc}'
        del model
        gc.collect()
        gate = np.isfinite(stage1) & (passes_gate(stage1))
        if gate.any():
            model = joblib.load(directory / 'rf/stage2.joblib', mmap_mode='r')
            if (
                model.n_features_in_ != 1536
                or model.n_outputs_ != 21
                or len(model.estimators_) != 500
            ):
                raise ValueError('Stage2 model structure does not match the frozen contract')
            model.n_jobs = jobs
            for index in np.flatnonzero(gate):
                try:
                    stage2[index] = positive_probability(
                        model, features[index : index + 1], multilabel=True
                    )[0]
                except Exception as exc:
                    failures[int(index)] = f'stage2: {type(exc).__name__}: {exc}'
            del model
            gc.collect()
        if len(failures) == count:
            raise RuntimeError('Every fragment failed during classification recovery')
        identities = list(records.identities())
        fragment_status = {}
        for index, identity in enumerate(identities):
            if index in failures:
                fragment_status[identity['record_id']] = 'failed'
            elif np.isfinite(stage1[index]) and passes_gate(stage1[index]):
                fragment_status[identity['record_id']] = 'scored'
            else:
                fragment_status[identity['record_id']] = 'gate_rejected'
        output.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='.incfinder-recover-', dir=output.parent) as location:
            scratch = Path(location)
            with _result_arrays(scratch, count, partial=bool(failures)) as arrays:
                arrays['stage1'][:] = stage1
                arrays['stage2'][:] = stage2
                tables, status, passed = write_block_results(
                    output,
                    scratch,
                    arrays,
                    records,
                    contract['labels'],
                    thresholds,
                    mode,
                    scientific_status,
                    1024,
                    failures=failures,
                )
        valid = count - len(failures)
        missing_gate = int(np.isnan(stage1).sum())
        gate_counts = {'passed': passed, 'rejected': count - missing_gate - passed}
        if missing_gate:
            gate_counts['missing'] = missing_gate
        recovery = {
            'stage': 'classification',
            'record_count': count,
            'failed_count': len(failures),
            'failed_fragments': {
                identities[index]['record_id']: reason for index, reason in failures.items()
            },
            'scope': 'one fragment at a time; successful fragments retained',
        }
        write_json(output / 'recovery.json', recovery)
        write_json(
            output / 'prediction.json',
            {
                'status': 'PASS',
                'scientific_status': scientific_status,
                'record_count': count,
                'threshold_mode': mode,
                **output_contract,
                'stage1_threshold': STAGE1_THRESHOLD,
                'stage2_thresholds': thresholds,
                'label_order': contract['labels'],
                'counts': {
                    'Inc_unclassified': valid - status['Inc_called'],
                    'Inc_classified': status['Inc_called'],
                },
                'internal_counts': status,
                'gate_counts': gate_counts,
                'tables': tables,
                'input': {
                    'name': Path(input_path).name,
                    'sha256': sha256(input_path),
                    'record_count': count,
                },
                'failed_count': len(failures),
                **({'failed_rows': sorted(failures)} if failures else {}),
                'fragment_status': fragment_status,
                'failures': recovery['failed_fragments'],
                'recovery_sha256': sha256(output / 'recovery.json'),
                'environment': versions,
                'file_descriptor_limit': descriptor_limit,
            },
        )
        return {
            'record_count': count,
            'failed_count': len(failures),
            'failed_fragments': recovery['failed_fragments'],
        }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('features', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--threshold-mode', choices=['ct', 'u05'], default='ct')
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument(
        '--scientific-status',
        choices=['UNVERIFIED', 'NOT_ESTABLISHED', 'RESEARCH_PREVIEW', 'FROZEN_REFERENCE'],
        default='UNVERIFIED',
    )
    parser.add_argument('--model-dir', type=Path)
    parser.add_argument('--record-index', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--index-sha256', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        result = recover(
            args.input,
            args.features,
            args.output,
            args.threshold_mode,
            jobs=args.jobs,
            scientific_status=args.scientific_status,
            model_dir=args.model_dir,
            index_path=args.record_index,
            index_sha256=args.index_sha256,
        )
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
