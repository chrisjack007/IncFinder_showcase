"""Route files and directories to the same single-input predictor."""

import csv
import json
import os
from pathlib import Path
import uuid

from .resources import binding_path, protect_output
from .run_record import output_path, require_new_output

MODEL_NAME = 'NT_V3'
SUFFIXES = ('.fa', '.fna', '.fasta', '.fq', '.fastq')
SKIPPED = 'SKIPPED_NO_PREDICTABLE_FRAGMENTS'


def workspace():
    return (
        Path(os.environ.get('INCFINDER_HOME') or Path.home() / 'IncFinder').expanduser().resolve()
    )


def prediction_request(options, run_one, *, dry_run=False):
    """Keep model verification and input-dependent skipping inside the predictor."""
    options = options.copy()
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
    require_new_output(destination)
    destination.mkdir(parents=True, exist_ok=False)
    counts = {'PASS': 0, 'SKIPPED': 0, 'FAIL': 0}
    # Flush each finished file. A cancelled batch keeps the completed rows and
    # has no final batch_summary.json until all inputs have been visited.
    with (destination / 'runs.tsv').open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(('index', 'input', 'status', 'run_id', 'output', 'detail'))
        stream.flush()
        for index, path in enumerate(files, 1):
            kwargs = arguments(index, path)
            run_id = detail = output = ''
            try:
                summary = run_one(kwargs)
                if summary.get('status') == SKIPPED:
                    status, detail = 'SKIPPED', SKIPPED
                else:
                    if summary.get('execution_status') != 'PASS' or not summary.get('run_id'):
                        raise ValueError('Prediction did not return a completed Run')
                    status, run_id, output = 'PASS', summary['run_id'], Path(kwargs['output']).name
            except (OSError, ValueError, RuntimeError, KeyError) as exc:
                status, run_id, detail = 'FAIL', getattr(exc, 'run_id', '') or '', str(exc)
                if getattr(exc, 'computed_output', None) is not None:
                    output = Path(kwargs['output']).name
            writer.writerow((index, path.name, status, run_id, output, detail))
            stream.flush()
            counts[status] += 1
    report = {
        'status': 'FAIL' if counts['FAIL'] else 'PASS',
        'counts': counts,
        'output_directory': str(destination),
        'index': 'runs.tsv',
    }
    temporary = destination / 'batch_summary.json.tmp'
    temporary.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    temporary.replace(destination / 'batch_summary.json')
    return report, 1 if counts['FAIL'] else 0
