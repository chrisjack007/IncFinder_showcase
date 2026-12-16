"""Route files and directories to the same single-input predictor."""

import csv
from .result_layout import member
import hashlib
import json
import os
from pathlib import Path
import uuid

from .common import record_path_value, sha256
from .resources import binding_path, protect_output
from .run_record import output_path, require_new_output

MODEL_NAME = 'NT_V3'
SUFFIXES = ('.fa', '.fna', '.fasta', '.fq', '.fastq')
SKIPPED = 'SKIPPED_NO_PREDICTABLE_FRAGMENTS'


def workspace():
    return (
        Path(os.environ.get('INCFINDER_HOME') or Path.home() / 'IncFinder').expanduser().resolve()
    )


def prediction_request(options, run_one, *, dry_run=False, interactive=False, replacing=False):
    """Keep model verification and input-dependent skipping inside the predictor."""
    from .result_choice import select_output, seal_batch

    options = options.copy()
    policy = options.pop('if_exists', None)
    explicit = bool(options.get('output'))
    name = options.pop('model', None)
    if (
        name == MODEL_NAME
        and 'model_dir' not in options
        and 'INCFINDER_MODEL_DIR' not in os.environ
        and not binding_path().is_file()
    ):
        options['model_dir'] = str(workspace() / 'models')
    source = Path(options['input']).expanduser()
    if not options.get('output'):
        options['output'] = str(workspace() / 'output' / ('run-' + uuid.uuid4().hex))
    destination = output_path(options['output'], None)
    if not source.is_dir():
        if explicit and not dry_run and not replacing:
            existing = select_output(options, policy, interactive=interactive)
            if existing is not None:
                return existing, 0
            destination = output_path(options['output'], None)
        summary = run_one(options)
        if not dry_run and summary.get('execution_status') == 'PASS':
            summary = {**summary, 'output_directory': str(destination)}
        return summary, 0

    if any(key in options for key in ('features_dir', 'resume_run_id')):
        raise ValueError('--features-dir and --resume-run-id require one input file')
    files = sorted(
        (
            p
            for p in source.iterdir()
            if p.is_file() and p.name.lower().removesuffix('.gz').endswith(SUFFIXES)
        ),
        key=lambda p: os.fsencode(p.name),
    )
    if not files:
        raise ValueError(f'No FASTA or FASTQ files in {source}')
    protect_output(destination, options.get('model_dir'))

    def arguments(index, path):
        return {**options, 'input': str(path), 'output': str(destination / f'{index:06d}')}

    if dry_run:
        return {
            'status': 'DRY_RUN',
            'files': [run_one(arguments(i, p)) for i, p in enumerate(files, 1)],
        }, 0
    if explicit:
        existing = select_output(options, policy, files=files, interactive=interactive)
        if existing is not None:
            return existing, 0
        destination = output_path(options['output'], None)
    require_new_output(destination)
    destination.mkdir(parents=True, exist_ok=False)
    batch_id = uuid.uuid4().hex
    rows = [
        {
            'index': i,
            'input': record_path_value(path.name),
            'status': 'NOT_STARTED',
            'batch_id': batch_id,
            'input_sha256': '',
        }
        for i, path in enumerate(files, 1)
    ]
    header = {
        'batch_id': batch_id,
        'index': 'runs.tsv',
        'output_directory': record_path_value(destination),
    }
    counts = {'PASS': 0, 'SKIPPED': 0, 'FAIL': 0}
    completed_ids = set()
    try:
        with (destination / 'runs.tsv').open('x', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(
                stream, fieldnames=BATCH_FIELDS, delimiter='\t', lineterminator='\n'
            )
            writer.writeheader()
            stream.flush()
            # Bind even the pending files before running the first child. Hash the stored
            # bytes, including any compression, using the same contract as the child.
            for row, path in zip(rows, files):
                try:
                    row['input_sha256'] = sha256(path)
                except OSError:
                    row['detail'] = 'INPUT_UNREADABLE'

            for row, path in zip(rows, files):
                _visit_file(row, path, arguments(row['index'], path), run_one)
                if row['status'] == 'PASS':
                    if row['run_id'] in completed_ids:
                        row.update(status='FAIL', detail='DUPLICATE_RUN_ID')
                    completed_ids.add(row['run_id'])
                writer.writerow(row)
                stream.flush()
                counts[row['status']] += 1
        report = {**header, 'status': 'FAIL' if counts['FAIL'] else 'PASS', 'counts': counts}
        _publish_receipt(destination / 'batch_summary.json', report)
        if not counts['FAIL'] and all(row.get('receipt') for row in rows):
            seal_batch(destination, options, batch_id)
    except KeyboardInterrupt as exc:
        # No final success claim. The separate snapshot covers files absent from runs.tsv.
        interrupted = {key: 0 for key in (*counts, 'CANCELLED', 'NOT_STARTED')}
        for row in rows:
            interrupted[row['status']] += 1
        try:
            _publish_receipt(
                destination / 'batch_interrupted.json',
                {
                    'batch_id': batch_id,
                    'index': 'runs.tsv',
                    'status': 'INTERRUPTED',
                    'counts': interrupted,
                    'files': rows,
                },
            )
        except OSError:
            exc.add_note('Could not save batch_interrupted.json. Check the flushed runs.tsv rows.')
        raise
    return report, 1 if counts['FAIL'] else 0


BATCH_FIELDS = (
    'index',
    'input',
    'status',
    'run_id',
    'output',
    'detail',
    'batch_id',
    'input_sha256',
    'receipt',
    'receipt_sha256',
)


def batch_files(summary):
    """Count actual output files for each indexed child without following links."""
    from .replacement import count_files

    root = Path(summary['output_directory'])
    reuse = summary.get('reused', False)
    children = []
    with (root / 'runs.tsv').open(encoding='utf-8', newline='') as stream:
        for index, row in enumerate(csv.DictReader(stream, delimiter='\t'), 1):
            child = root / f'{index:06d}'
            files = count_files(child) if not child.is_symlink() else 0
            children.append(
                {
                    'index': index,
                    'run_id': row['run_id'],
                    'status': row['status'],
                    'before': files if reuse else 0,
                    'after': files,
                }
            )
    after = count_files(root)
    return {
        'before': after if reuse else 0,
        'after': after,
        'children': children,
        'batch_files': after - sum(child['after'] for child in children),
    }


def _publish_receipt(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    with temporary.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')
    temporary.replace(path)


def _safe_run_id(value):
    if not isinstance(value, str) or not value.strip() or '/' in value or '\\' in value:
        return ''
    return value if record_path_value(value) == value else ''


def _visit_file(row, path, options, run_one):
    """Commit a terminal state only after checking the input and any child receipt."""
    digest = row['input_sha256']
    if not digest:
        row['status'] = 'FAIL'
        return
    output = Path(options['output'])
    row['status'] = 'CANCELLED'
    try:
        if sha256(path) != digest:
            row.update(status='FAIL', detail='INPUT_CHANGED')
            return
        summary = run_one(options)
        if not isinstance(summary, dict):
            row.update(status='FAIL', detail='INVALID_RESPONSE')
            return
        run_id = _safe_run_id(summary.get('run_id'))
        row['run_id'] = run_id
        skipped = summary.get('status') == SKIPPED
        declared = (
            summary.get('input_sha256') if skipped else summary.get('input', {}).get('sha256')
        )
        if sha256(path) != digest or (declared is not None and declared != digest):
            row.update(status='FAIL', detail='INPUT_CHANGED')
            return
        if skipped:
            if (
                summary.get('run_id')
                or output.exists()
                or summary.get('execution_status') == 'FAIL'
            ):
                row.update(status='FAIL', detail='INVALID_SKIP')
                return
            _skip_receipt(row, output, summary)
        elif (
            summary.get('execution_status') == 'PASS' and summary.get('status') != 'FAIL' and run_id
        ):
            _completed_receipt(row, output, declared)
        else:
            row.update(status='FAIL', detail='INCOMPLETE_RUN')
    except KeyboardInterrupt as exc:
        run_id = _safe_run_id(getattr(exc, 'run_id', None)) or row.get('run_id', '')
        row.update(status='CANCELLED', run_id=run_id)
        if getattr(exc, 'published', False) or getattr(exc, 'computed_output', None) is not None:
            row.update(output=output.name, detail='INTERRUPTED_AFTER_PUBLICATION')
        raise
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
        # Free-form messages may contain local paths, record IDs or credentials.
        run_id = _safe_run_id(getattr(exc, 'run_id', None)) or row.get('run_id', '')
        row.update(status='FAIL', run_id=run_id, detail=type(exc).__name__)
        if getattr(exc, 'computed_output', None) is not None:
            row['output'] = output.name


def _skip_receipt(row, output, summary):
    """Keep the reason and count without copying potentially sensitive record names."""
    count = summary.get('record_count')
    records = summary.get('records')
    if (
        count is not None
        and (type(count) is not int or count < 0)
        or records is not None
        and (not isinstance(records, list) or len(records) != count)
    ):
        row.update(status='FAIL', detail='INVALID_SKIP')
        return
    path = output.with_suffix('.skipped.json')
    _publish_receipt(
        path,
        {
            'batch_id': row['batch_id'],
            'index': row['index'],
            'input_sha256': row['input_sha256'],
            'status': SKIPPED,
            'record_count': count,
        },
    )
    row.update(status='SKIPPED', detail=SKIPPED, receipt=path.name, receipt_sha256=sha256(path))


def _completed_receipt(row, output, declared):
    path = member(output, 'run_summary.json')
    if declared is None and not path.exists() and not path.is_symlink() and not output.is_symlink():
        # Older adapters only supply a Run ID. Do not invent a published summary.
        row.update(status='PASS', output=output.name, detail='RUN_ID_ONLY')
        return
    if path.is_symlink() or output.is_symlink() or not path.is_file():
        row.update(status='FAIL', detail='MISSING_CHILD_SUMMARY')
        return
    data = path.read_bytes()
    child = json.loads(data)
    if (
        child.get('execution_status') != 'PASS'
        or child.get('status') == 'FAIL'
        or child.get('run_id') != row['run_id']
        or child.get('input', {}).get('sha256') != row['input_sha256']
    ):
        row.update(status='FAIL', detail='CHILD_MISMATCH')
        return
    row.update(
        status='PASS',
        output=output.name,
        receipt=path.relative_to(output.parent).as_posix(),
        receipt_sha256=hashlib.sha256(data).hexdigest(),
    )
