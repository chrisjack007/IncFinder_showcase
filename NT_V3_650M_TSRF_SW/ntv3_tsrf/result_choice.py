"""Resolve an explicit prediction target using only its own publication evidence."""

import csv
from .result_layout import member, relative
import json
import os
from pathlib import Path
import re
import sys
import uuid

from . import __version__
from .artifact_manifest import artifact_path, verify_published_artifacts
from .common import INSTALLED, ROOT, read_json, sha256
from .resources import model_location, protect_output
from .run_record import _record_root, load_run_record, require_new_output


def build_identity():
    """Bind the actual executable payload, not just its public version."""
    name = 'software_manifest.json' if INSTALLED else 'package_manifest.json'
    value = {'manifest': sha256(ROOT / name)}
    if INSTALLED:
        for path in sorted((Path(sys.prefix) / 'conda-meta').glob('incfinder-*.json')):
            entry = read_json(path)
            if entry['name'] == 'incfinder':
                value['conda'] = entry['sha256']
    return value


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def _read(path):
    path = artifact_path(path)
    _check(path.is_file(), f'Missing result evidence: {path}')
    obj = read_json(path)
    _check(isinstance(obj, dict), f'Invalid result evidence: {path}')
    return obj


def _effective(options):
    from .api import _prediction_parameters, _validate_arguments
    from types import SimpleNamespace

    values = _prediction_parameters(**options)
    values['output_formats'] = list(_validate_arguments(SimpleNamespace(**values)))
    for key in ('input', 'output', 'model_dir', 'features_dir'):
        values.pop(key)
    if values['device'] == 'cuda' and not options.get('features_dir'):
        values['reference_gpu_fp32'] = os.environ.get('NVIDIA_TF32_OVERRIDE') == '0'
    return values


def verify_run(folder, *, input_digest, options=None, checked_models=None):
    """A valid publication needs a complete independent record and all retained members."""
    folder = artifact_path(folder)
    summary = _read(member(folder, 'run_summary.json'))
    from .output_metadata import CURRENT_SCHEMA_VERSION, load_output_contract

    _check(summary.get('output_schema_version') == CURRENT_SCHEMA_VERSION and all(
        summary.get(k) == v for k, v in load_output_contract().items()
    ), 'The existing result uses a different output contract')
    run_id = summary.get('run_id')
    _check(isinstance(run_id, str), 'Missing run ID')
    record = load_run_record(run_id)
    _check(
        record['status'] == 'succeeded'
        and record['run_id'] == run_id
        and summary.get('execution_status') == 'PASS'
        and summary.get('status') != 'FAIL',
        'Prediction is incomplete',
    )
    _check(
        record['software'].get('build') == build_identity() and summary['version'] == __version__,
        'Software build mismatch',
    )
    params = {k: v['value'] for k, v in record['parameters'].items()}
    _check(params['output'] == str(folder), 'Run belongs to another output path')
    _check(
        record['input_sha256'] == summary['input']['sha256'] == input_digest,
        'Input SHA-256 mismatch',
    )
    publication = record['publication']
    digest = publication['artifact_manifest_sha256']
    _check(
        bool(digest) and publication['summary_sha256'] == sha256(member(folder, 'run_summary.json')),
        'Publication summary mismatch',
    )
    manifest = verify_published_artifacts(folder, run_id=run_id, manifest_sha256=digest)
    _check(
        record['model']['manifest_sha256']
        == manifest['model_manifest_sha256']
        == sha256(ROOT / 'config/assets.json'),
        'Model manifest mismatch',
    )
    if options is not None:
        from . import api

        for key, expected in _effective(options).items():
            _check(params[key] == expected, f'Prediction parameter differs: {key}')
        features = options.get('features_dir')
        _check(bool(features) == bool(params['features_dir']), 'Feature source differs')
        if features:
            location = artifact_path(features)
            _check(str(location) == params['features_dir'], 'Feature directory differs')
            _check(
                sha256(artifact_path(location / 'features.npy')) == summary['features_sha256'],
                'Feature matrix mismatch',
            )
            _check(
                any(
                    item['role'] == 'feature_metadata'
                    and item['sha256'] == sha256(artifact_path(location / 'features.json'))
                    for item in manifest['artifacts']
                ),
                'Feature metadata mismatch',
            )
        models = Path(model_location(options.get('model_dir'))['path'])
        _check(params['model_dir'] == str(models), 'Model directory differs')
        if checked_models is None or models not in checked_models:
            api.verify_package(models)
            assets = api.verify_assets(model_dir=models)
            _check(
                assets['manifest_sha256'] == record['model']['manifest_sha256'],
                'Model identity mismatch',
            )
            if checked_models is not None:
                checked_models.add(models)
    return summary, digest


def _batch_file(batch_id):
    _check(isinstance(batch_id, str) and re.fullmatch('[a-f0-9]{32}', batch_id), 'Invalid batch ID')
    return artifact_path(_record_root() / 'batch-receipts' / (batch_id + '.json'))


def _batch_seal(folder, options):
    return {
        'build': build_identity(),
        'output': str(folder),
        'parameters': _effective(options),
        'index': sha256(artifact_path(folder / 'runs.tsv')),
        'summary': sha256(artifact_path(folder / 'batch_summary.json')),
    }


def seal_batch(folder, options, batch_id):
    evidence = _batch_seal(folder, options)
    path = _batch_file(batch_id)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(evidence, stream)


def _verify_batch(folder, files, options):
    report = _read(folder / 'batch_summary.json')
    _check(
        report.get('status') == 'PASS'
        and report.get('output_directory') == str(folder)
        and not os.path.lexists(folder / 'batch_interrupted.json'),
        'Incomplete batch',
    )
    _check(
        _read(_batch_file(report['batch_id'])) == _batch_seal(folder, options),
        'Batch receipt mismatch',
    )
    with (folder / 'runs.tsv').open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    _check(len(rows) == len(files), 'Input file count differs')
    models = set()
    counts = {'PASS': 0, 'SKIPPED': 0, 'FAIL': 0}
    for i, (row, path) in enumerate(zip(rows, files), 1):
        name = f'{i:06d}'
        sha = sha256(artifact_path(path))
        _check(
            row['index'] == str(i)
            and row['input'] == path.name
            and row['batch_id'] == report['batch_id']
            and row['input_sha256'] == sha,
            f'Batch input differs at row {i}',
        )
        if row['status'] == 'PASS':
            result, _ = verify_run(
                folder / name, input_digest=sha, options=options, checked_models=models
            )
            _check(
                row['run_id'] == result['run_id'] and row['output'] == name,
                f'Child run mismatch at row {i}',
            )
            receipt = name + '/' + relative('run_summary.json')
        else:
            _check(
                row['status'] == 'SKIPPED' and not os.path.lexists(folder / name),
                f'Incomplete batch at row {i}',
            )
            receipt = name + '.skipped.json'
        _check(
            row['receipt'] == receipt
            and row['receipt_sha256'] == sha256(artifact_path(folder / receipt)),
            f'Child receipt mismatch at row {i}',
        )
        counts[row['status']] += 1
    _check(counts == report['counts'], 'Batch counts differ')
    return report


def _ask(folder, identifier):
    stream = sys.stderr
    if not (sys.stdin and sys.stdin.isatty() and stream and stream.isatty()):
        raise ValueError(
            'Verified output already exists. Specify --if-exists reuse or '
            '--if-exists rerun. Nothing was calculated.'
        )
    print(f'Verified output: {folder}\nID: {identifier}', file=stream)
    print(
        '1  Reuse verified results\n2  Recalculate in a new directory',
        file=stream,
    )
    while True:
        print('Choose [1/2] or q to cancel: ', file=stream, end='', flush=True)
        answer = sys.stdin.readline()
        if not answer or answer.strip().lower() in ('q', 'cancel'):
            raise ValueError('Cancelled. Existing results are unchanged.')
        if answer.strip() in ('1', '2'):
            return 'reuse' if answer.strip() == '1' else 'rerun'
        print('Invalid choice. Enter 1, 2 or q.', file=stream)


def select_output(options, policy, *, files=None, interactive=False):
    """Return an existing verified summary, or redirect a rerun to a new sibling."""
    if policy not in (None, 'reuse', 'rerun'):
        raise ValueError('if_exists must be reuse or rerun')
    folder = artifact_path(options['output'])
    if not os.path.lexists(folder):
        return None
    protect_output(folder, options.get('model_dir'))

    def verify():
        _check(
            artifact_path(options['output']) == folder and folder.is_dir(),
            'Expected a regular result directory',
        )
        if files is not None:
            return _verify_batch(folder, files, options)
        return verify_run(
            folder, input_digest=sha256(artifact_path(options['input'])), options=options
        )[0]

    from time import monotonic

    try:
        started = monotonic()
        visible = interactive and sys.stderr and sys.stderr.isatty()
        if visible:
            print('Checking the selected output and its evidence...', file=sys.stderr, flush=True)
        result = verify()
        if visible:
            from .identity import show_history

            show_history(folder, result, monotonic() - started, batch=files is not None)
        elapsed = monotonic() - started
        if policy is None:
            identifier = result['batch_id' if files is not None else 'run_id']
            if not interactive:
                raise ValueError('Choose if_exists="reuse" or if_exists="rerun"')
            policy = _ask(folder, identifier)
            resumed = monotonic()
            _check(verify() == result, 'Output changed while awaiting a choice')
            elapsed += monotonic() - resumed
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError(
            f'Output directory already exists: {folder}. {exc} '
            'Original retained. To start separately, specify a new output path.'
        ) from exc
    if policy == 'reuse':
        if visible:
            print(f'Reuse verification: {elapsed:.3f} s excluding input wait. No new calculation.',
                  file=sys.stderr)
        return {**result, 'output_directory': str(folder), 'reused': True}
    other = folder.with_name(f'{folder.name}-rerun-{uuid.uuid4().hex}')
    protect_output(other, options.get('model_dir'))
    require_new_output(other)
    if visible:
        print(f'New calculation requested. Original retained. New output: {other}', file=sys.stderr)
    options['output'] = str(other)
    return None


def _selection_path(route):
    _check(route in ('script', 'native'), 'Unknown tutorial entry')
    return artifact_path(_record_root() / f'tutorial-{route}.json')


def remember_selection(requested, summary):
    """Only a prepared tutorial workspace opts into per-entry selection receipts."""
    root = os.environ.get('INCFINDER_TUTORIAL_ROOT')
    if not root or not requested or not summary.get('run_id'):
        return
    target = artifact_path(requested)
    if target.parent != Path(root) / 'output' or target.name not in ('script', 'native'):
        return
    if _record_root() != Path(root) / 'run-records' or Path(sys.prefix) != Path(root) / 'env':
        raise ValueError('Tutorial environment does not match the run directory')
    folder = artifact_path(summary['output_directory'])
    run_id = summary['run_id']
    record = load_run_record(run_id)
    _check(
        record['status'] == 'succeeded' and record['parameters']['output']['value'] == str(folder),
        'Unconfirmed tutorial result',
    )
    saved = {
        'output': str(folder),
        'run_id': run_id,
        'manifest': record['publication']['artifact_manifest_sha256'],
        'reused': summary.get('reused', False),
    }
    path = _selection_path(target.name)
    temp = path.with_suffix(f'.{uuid.uuid4().hex}.tmp')
    with temp.open('x', encoding='utf-8') as stream:
        json.dump(saved, stream)
    os.replace(temp, path)


def current_selection(route, input_digest):
    saved = _read(_selection_path(route))
    folder = artifact_path(saved['output'])
    _check(
        folder.parent == Path.cwd() / 'output'
        and re.fullmatch(route + r'(?:-rerun-[0-9a-f]{32})?', folder.name),
        'Selection points to a different tutorial entry',
    )
    summary, digest = verify_run(folder, input_digest=input_digest)
    _check(
        summary['run_id'] == saved['run_id'] and digest == saved['manifest'],
        'Selected result has changed',
    )
    return folder, summary['run_id'], digest
