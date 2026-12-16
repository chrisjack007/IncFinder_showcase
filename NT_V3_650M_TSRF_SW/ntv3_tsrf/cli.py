"""File-based IncFinder CLI, with legacy argument and path compatibility."""

import argparse
import json
import sys
from . import __version__
from .api import IncFinderError, _dry_run, _predict
from .comparison import CPU_PROFILES
from .common import ROOT, doctor, read_json, resolve_path, verify_assets, verify_package
from .output_metadata import WORKBOOK
from .run_record import RunRecord, output_path
from .prediction_inputs import MODEL_NAME, SKIPPED, prediction_request


def prediction_arguments(parser, legacy=False):
    kind = 'FASTA/FASTQ file' if legacy else 'FASTA/FASTQ file or directory (non-recursive)'
    parser.add_argument('input_file', nargs='?', help=kind + ', optionally gzip-compressed')
    parser.add_argument(
        '--input', '--i', '-i', help=kind + '; choose this option or the positional input'
    )
    parser.add_argument(
        '--output',
        '--o',
        '-o',
        required=legacy,
        help=(
            'New output directory'
            if legacy
            else 'Result directory. Omit to create a new $INCFINDER_HOME/output/run-<id> (home: ~/IncFinder)'
        ),
    )
    parser.add_argument('--model-dir', help='Model directory containing ntv3/ and rf/')
    if not legacy:
        results = parser.add_mutually_exclusive_group()
        results.add_argument(
            '--forceoutput',
            action='store_true',
            help='Replace a verified standalone run for identical input bytes. Requires --output. Never replaces batch results.',
        )
        results.add_argument(
            '--if-exists',
            choices=('reuse', 'rerun'),
            help='Verified matching output only: reuse, or rerun beside it. Otherwise prompt in a terminal or stop in a non-interactive job.',
        )
        parser.add_argument(
            '--model', choices=[MODEL_NAME], help='Frozen NTv3 encoder and two-stage RF model'
        )
    if legacy:
        parser.add_argument(
            '--embedding-python', help='Legacy interface: interpreter for encoding and XLSX export'
        )
        parser.add_argument('--rf-python', help='Legacy interface: interpreter for RF inference')
    parser.add_argument(
        '--device',
        choices=['cpu', 'cuda'],
        help='NT_V3 device (default: cuda). Pass --device cpu for an explicit CPU run.',
    )
    parser.add_argument(
        '--length-mode',
        choices=['direct', 'weighted'],
        help='direct: one record per prediction (default); weighted: split long records and aggregate over the full length',
    )
    if not legacy:
        parser.add_argument(
            '--stage1-threshold',
            action='append',
            metavar='P',
            help='Override the Stage1 gate in (0,1]. Unspecified values inherit ct.',
        )
        parser.add_argument(
            '--stage2-threshold',
            action='append',
            metavar='LABEL=P|P',
            help='Repeat LABEL=P or supply one uniform threshold in (0,1].',
        )
        parser.add_argument(
            '--threshold-file',
            metavar='JSON',
            help='UTF-8 NT_V3 thresholds. File, manual values and explicit preset are mutually exclusive.',
        )
    parser.add_argument(
        '--batch-size', type=int, help='Records per encoder batch (positive, default 1)'
    )
    parser.add_argument('--threads', type=int, help='Encoder CPU threads (positive, default 4)')
    parser.add_argument(
        '--jobs', type=int, help='Parallel workers for each random forest prediction (default 1)'
    )
    parser.add_argument(
        '--threshold-mode',
        choices=['ct', 'u05'],
        help='Frozen per-label thresholds (ct) or uniform 0.5 (u05)',
    )
    parser.add_argument(
        '--dry-run', action='store_true', help='Survey resources without creating a run or outputs'
    )
    parser.add_argument(
        '--output-formats', help='csv,npz for calculation only; default csv,npz,xlsx'
    )
    parser.add_argument(
        '--features-dir', help='Directory containing features.npy and identity-bound features.json'
    )
    parser.add_argument(
        '--max-length', type=int, help='Maximum direct length in bases (default 10000)'
    )
    parser.add_argument(
        '--allow-out-of-domain',
        action='store_true',
        help='Explicitly allow lengths outside the validated range',
    )
    parser.add_argument('--parent-run-id', help='Link this prediction to a completed local run')
    parser.add_argument(
        '--resume-run-id', help='Reuse verified encoding batches from a stopped local run'
    )


class HelpParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs.update(add_help=False, allow_abbrev=False)
        super().__init__(*args, **kwargs)
        self.add_argument('-h', '--h', '--help', action='help', help='Show help and exit')


def build_parser(*, legacy=False, internal=False):
    """Build the parser shared by the CLI and its generated command reference."""
    parser = HelpParser(
        prog='run.py' if legacy else 'incfinder',
        description='NT-v3 650M + two-stage RF Inc typing; CUDA encoding by default; offline inference.',
        epilog=(
            'Legacy relative paths resolve from the software root.'
            if legacy
            else 'Use incfinder predict --input FILE. Relative paths resolve from the current directory.'
        ),
    )
    parser.add_argument('--version', action='version', version=f'incfinder {__version__}')
    subs = parser.add_subparsers(dest='command', title='Commands')
    commands = {}
    commands['predict'] = subs.add_parser(
        'predict',
        argument_default=argparse.SUPPRESS,
        help='Predict Inc labels from FASTA/FASTQ/gzip files',
        description='Write sequence_results.csv and optional inc_predictions.xlsx. '
        'Find scoring rows in scoring/ and run evidence in details/. '
        'Default stdout is a brief terminal summary or JSON when captured.',
    )
    prediction_arguments(commands['predict'], legacy)
    style = commands['predict'].add_mutually_exclusive_group()
    style.add_argument(
        '--json',
        dest='display',
        action='store_const',
        const='json',
        help='Write one JSON object to stdout. Send diagnostics to stderr.',
    )
    style.add_argument(
        '--summary',
        dest='display',
        action='store_const',
        const='summary',
        help='Write a human-readable summary even when redirected.',
    )
    if not (legacy or internal):
        commands['version'] = subs.add_parser('version', help='Show the software version')
        form = commands['version'].add_mutually_exclusive_group()
        form.add_argument('--details', action='store_true', help='Show build, paths and format')
        form.add_argument('--json', action='store_true', help='Print this identity as JSON')
        commands['help'] = subs.add_parser('help', help='Show general help or help for one command')
        commands['help'].add_argument('topic', nargs='?', choices=list(commands))
        _reader_help(parser)
        return parser, commands

    qc = commands['input-qc'] = subs.add_parser(
        'input-qc', help='Audit lengths and exact duplicates without loading models'
    )
    qc.add_argument('input', help='FASTA/FASTQ file, optionally gzipped')
    qc.add_argument(
        '--details', action='store_true', help='Include original record order and verify reassembly'
    )
    example = commands['example'] = subs.add_parser(
        'example', help='Run one of the two fixed reference files'
    )
    example.add_argument('--format', choices=['fasta', 'fastq'], default='fasta')
    example.add_argument('--output', required=True, help='A new output directory')
    example.add_argument('--model-dir', help='Directory containing the frozen models')
    example.add_argument(
        '--device',
        choices=['cuda', 'cpu'],
        default='cuda',
        help='NT_V3 device for the fixed example',
    )
    example.add_argument(
        '--encoder-python', help='Python in a matching installed encoder environment'
    )
    commands['doctor'] = subs.add_parser(
        'doctor',
        help='Check dependencies and model locations without loading models or probing GPUs',
    )
    commands['doctor'].add_argument('--model-dir')
    commands['check'] = subs.add_parser(
        'check', help='Verify software resources and model SHA-256 hashes'
    )
    commands['check'].add_argument('--model-dir')
    commands['check'].add_argument(
        '--quick',
        action='store_true',
        help='Check model sizes only; this is not full SHA-256 verification',
    )
    models = commands['models'] = subs.add_parser(
        'models', help='Verify or install the frozen model files'
    )
    model_actions = models.add_subparsers(dest='model_action', required=True)
    model_verify = model_actions.add_parser(
        'verify', help='Check the complete model SHA-256 hashes offline'
    )
    model_verify.add_argument('--model-dir', help='Existing model directory with ntv3/ and rf/')
    model_verify.add_argument(
        '--parts-dir', help='Optional directory of frozen RF volumes to verify'
    )
    model_install = model_actions.add_parser(
        'install', help='Stage, verify and publish missing model files'
    )
    model_install.add_argument('--model-dir', required=True, help='Destination model directory')
    model_install.add_argument('--parts-dir', help='Read-only directory of local RF volumes')
    model_install.add_argument('--ntv3-dir', help='Read-only directory of local NTv3 files')
    model_install.add_argument(
        '--cache-dir', help='Parent directory for the resumable download cache'
    )
    model_install.add_argument(
        '--download-rf',
        action='store_true',
        help='Explicitly allow downloading missing frozen RF volumes',
    )
    model_install.add_argument(
        '--download-ntv3',
        action='store_true',
        help='Explicitly allow downloading missing gated NTv3 files',
    )
    lineage = commands['lineage'] = subs.add_parser(
        'lineage', help='Inspect verified prediction lineage or export offline pages'
    )
    lineage.add_argument('directory', help='Completed prediction or verified archive directory')
    choice = lineage.add_mutually_exclusive_group()
    choice.add_argument('--row', type=int, help='Inspect one zero-based result row')
    choice.add_argument('--output', help='New directory for the JSON and offline HTML export')
    lineage.add_argument('--start', type=int, help='First row of the export')
    lineage.add_argument('--stop', type=int, help='Exclusive end of the export range')
    lineage.add_argument('--page-size', type=int, help='Maximum records per page, from 1 to 100')
    lineage.add_argument(
        '--manifest-sha256', help='Expected digest from a trusted manifest receipt'
    )
    lineage.add_argument(
        '--reference-map', help='JSON mapping of redacted artifact IDs to local paths'
    )
    report = commands['report'] = subs.add_parser(
        'report', help='Rebuild an XLSX report from verified calculation results'
    )
    report.add_argument('directory', help='Completed prediction or sealed archive directory')
    report.add_argument('--output', required=True, help='New derived report directory')
    report.add_argument('--manifest-sha256', help='Expected digest from a trusted manifest receipt')
    report.add_argument('--source-version', choices=('v1', 'v2', 'v3', 'v4'))
    review = commands['results'] = subs.add_parser(
        'results', help='Inspect, verify or recompute saved results without model inference'
    )
    actions = review.add_subparsers(dest='operation', required=True)
    reference_help = 'JSON mapping of external artifact IDs from results inspect to local paths'

    def identity_option(command):
        command.add_argument(
            '--identity',
            action='store_true',
            help='Include current software, result origin and verification in JSON',
        )

    identity_option(report)
    identity_option(lineage)
    for name in ('inspect', 'verify', 'recompute'):
        result_parser = actions.add_parser(name, allow_abbrev=False)
        identity_option(result_parser)
        result_parser.add_argument('directory')
        result_parser.add_argument('--source-version', choices=('v1', 'v2', 'v3', 'v4'))
        result_parser.add_argument('--manifest-sha256', help='Expected trusted manifest SHA-256')
        if name != 'inspect':
            result_parser.add_argument(
                '--input-file', help='Relocated original input, checked by digest'
            )
            result_parser.add_argument('--reference-map', help=reference_help)
        if name == 'recompute':
            result_parser.add_argument('--output', help='New directory for recompute.json')
            _restricted_argument(result_parser)
    recompute = commands['weighted-recompute'] = subs.add_parser(
        'weighted-recompute', help='Recompute a weighted Run from its sealed fragment probabilities'
    )
    recompute.add_argument('directory', help='Completed weighted prediction Run directory')
    recompute.add_argument('--output', help='New directory for recompute.json')
    recompute.add_argument('--input-file', help='Relocated original input, checked by digest')
    recompute.add_argument('--reference-map', help=reference_help)
    identity_option(recompute)
    _restricted_argument(recompute)
    recompute.add_argument(
        '--manifest-sha256', help='Expected digest from a trusted manifest receipt'
    )
    share = commands['export-share'] = subs.add_parser(
        'export-share', help='Export an allowlisted view of sealed artifacts'
    )
    share.add_argument('directory', help='Completed prediction or sealed archive directory')
    share.add_argument(
        '--output', required=True, help='New directory for share_manifest.json and lineage.json'
    )
    share.add_argument(
        '--replay-from', choices=('sequence', 'features', 'report'), default='features'
    )
    share.add_argument('--manifest-sha256', help='Expected digest from a trusted manifest receipt')
    share.add_argument(
        '--reference-map', help='JSON mapping of original artifact IDs to explicit local paths'
    )
    share.add_argument('--model-dir', help='Explicit local model binding for replay assessment')
    share.add_argument(
        '--result-field',
        action='append',
        default=[],
        choices=('gate_pass', 'predicted_label_count', 'internal_status'),
        help='Approve one typed column of inc_results.csv for this share',
    )
    share.add_argument('--html', action='store_true', help='Include an offline file-lineage page')
    retention = commands['retention'] = subs.add_parser(
        'retention', help='Preview or apply a local Run retention policy'
    )
    retain = retention.add_subparsers(dest='retention_action', required=True)
    for action in ('plan', 'apply'):
        item = retain.add_parser(action)
        item.add_argument('directory', help='Original locally published Run directory')
        item.add_argument('--policy', choices=('minimal', 'standard', 'full'), required=True)
        if action == 'apply':
            item.add_argument(
                '--plan-sha256', required=True, help='Digest returned by retention plan'
            )
    replay = commands['reproduce'] = subs.add_parser(
        'reproduce', help='Replay a verified Run or archive into a new Run'
    )
    replay.add_argument('source', help='Local Run ID or sealed archive directory')
    replay.add_argument('--output', required=True, help='New prediction output directory')
    replay.add_argument(
        '--model-dir', help='Explicit model directory, required when replaying an archive'
    )
    replay.add_argument(
        '--reference-map', help='JSON mapping of external artifact IDs to local paths'
    )
    replay.add_argument(
        '--manifest-sha256', help='Trusted source manifest digest from a separate receipt'
    )
    replay.add_argument(
        '--dry-run', action='store_true', help='Verify dependencies and show the replay parameters'
    )
    compare = commands['compare'] = subs.add_parser(
        'compare', help='Compare two verified Runs or archives'
    )
    compare.add_argument('baseline')
    compare.add_argument('candidate')
    compare.add_argument(
        '--output', required=True, help='New directory for comparison.json and comparison.md'
    )
    compare.add_argument(
        '--encoder-profile',
        choices=CPU_PROFILES,
        help='Apply the declared CPU FP32 embedding tolerance when the recorded settings match',
    )
    for side in ('baseline', 'candidate'):
        compare.add_argument(
            f'--{side}-reference-map', help='JSON mapping of external artifact IDs to local paths'
        )
        compare.add_argument(
            f'--{side}-manifest-sha256',
            help='Trusted source manifest digest from a separate receipt',
        )
    archive = commands['archive'] = subs.add_parser(
        'archive', help='Create or verify a private RO-Crate research archive'
    )
    actions = archive.add_subparsers(dest='archive_action', required=True)
    for action in ('create', 'verify'):
        item = actions.add_parser(action)
        item.add_argument(
            'directory', help='Completed Run result for create, or research archive for verify'
        )
        item.add_argument(
            '--reference-map', help='JSON mapping of external artifact IDs to local paths'
        )
        item.add_argument(
            '--manifest-sha256', help='Trusted source manifest digest from a separate receipt'
        )
        if action == 'create':
            item.add_argument('--output', required=True, help='New private archive directory')
            item.add_argument('--external-mode', choices=('reference', 'copy'), default='reference')
        else:
            item.add_argument(
                '--model-dir', help='Verify the referenced frozen models against a local directory'
            )
    commands['version'] = subs.add_parser('version', help='Show the software version')
    form = commands['version'].add_mutually_exclusive_group()
    form.add_argument('--details', action='store_true', help='Show build, paths and format')
    form.add_argument('--json', action='store_true', help='Print this identity as JSON')
    commands['help'] = subs.add_parser('help', help='Show general help or help for one command')
    commands['help'].add_argument('topic', nargs='?', choices=list(commands))
    if not legacy:
        _reader_help(parser)
    return parser, commands


def _reader_help(parser):
    """Make nested help useful without reaching the network or starting a Run."""

    def visit(node, purpose):
        children = [a for a in node._actions if isinstance(a, argparse._SubParsersAction)]
        if not node.description:
            node.description = purpose
        for group in children:
            titles = {a.dest: a.help for a in group._choices_actions}
            for name, child in group.choices.items():
                visit(child, titles.get(name) or f'{purpose} ({name})')
        example = {
            'incfinder': 'version --details',
            'incfinder version': '--json',
            'incfinder results': 'inspect --help',
            'incfinder results inspect': 'RUN --identity',
            'incfinder predict': '--input FILE --dry-run',
            'incfinder lineage': 'RUN --row 0 --identity',
            'incfinder report': 'RUN --output NEW --identity',
        }.get(node.prog, '--help')
        note = (
            f'Example: {node.prog} {example}. Help writes text to stdout only. '
            'See cli.md for choices and defaults, and the operating guide for files, '
            'exit codes and examples.'
        )
        node.epilog = ' '.join(filter(None, (node.epilog, note)))

    visit(parser, 'IncFinder')


def prediction_summary(summary, source, folder=None):
    """Render the selected run exactly once, including on verified reuse."""
    from datetime import datetime
    from pathlib import Path

    if summary.get('status') == SKIPPED:
        return f'Skipped {source} ({summary.get("record_count", "all")} records). No run or output.'
    directory = Path(folder or summary.get('output_directory') or '.')
    if directory.is_absolute() and directory.is_relative_to(Path.cwd()):
        directory = directory.relative_to(Path.cwd())
    if summary.get('index'):
        counts = summary['counts']
        files = summary.get('result_files', {})
        totals = ''
        if files:
            totals = (
                f'Result files: {files["before"]} -> {files["after"]} '
                f'({files["batch_files"]} batch files)\n'
            )
        return (
            f'Batch {summary["batch_id"]}  {summary["status"]}\n'
            f'{counts["PASS"]} passed, {counts["SKIPPED"]} skipped, {counts["FAIL"]} failed\n'
            f'{totals}Index: {directory / summary["index"]}'
        )
    if summary.get('execution_status') != 'PASS' or not summary.get('run_id'):
        return json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False)
    total = summary['input']['record_count']
    counts = summary.get('weighted', {}).get('counts', {})
    incomplete = counts.get('incomplete', summary.get('prediction', {}).get('failed_count', 0))
    skipped = counts.get('skipped_below_minimum', 0)
    completed = counts.get('predicted_records', total - skipped - incomplete)
    lines = [
        f'IncFinder {summary.get("version", __version__)}',
        f'Run: {summary["run_id"]}',
        f'Status: {summary["execution_status"]}    Mode: {summary["length_mode"]}',
        f'Input: {source}',
        f'Records: {total}    Completed: {completed}    Incomplete: {incomplete}    Skipped: {skipped}',
    ]
    if counts:
        lines.append(f'Duplicates: {counts["duplicates"]} (included in total)')
    if summary.get('reused'):
        lines.append('Reused verified results. No new prediction.')
    elif summary.get('started_utc') and summary.get('completed_utc'):
        start = datetime.fromisoformat(summary['started_utc'].replace('Z', '+00:00'))
        end = datetime.fromisoformat(summary['completed_utc'].replace('Z', '+00:00'))
        minutes, seconds = divmod(round((end - start).total_seconds()), 60)
        lines.append(f'Elapsed: {minutes} min {seconds} sec')
    if 'result_files' in summary:
        files = summary['result_files']
        lines.append(f'Result files: {files["before"]} -> {files["after"]}')
    for name in ('sequence_results.csv', WORKBOOK):
        if name in summary.get('outputs', {}):
            lines.append(str(directory / name))
    return '\n'.join(lines)


def main(argv=None, *, legacy=False, internal=False):
    argv = list(sys.argv[1:] if argv is None else argv)
    parser, commands = build_parser(legacy=legacy, internal=internal)
    if not argv:
        parser.print_help()
        return 0
    if (
        (internal or legacy)
        and argv[0].startswith('-')
        and argv[0] not in ('--help', '--h', '-h', '--version')
    ):
        argv.insert(0, 'predict')
    entry_point = 'legacy_cli' if legacy else 'cli'
    try:
        args = parser.parse_args(argv)
        if args.command == 'predict':
            options = vars(args)
            named, positional = options.get('input'), options.pop('input_file', None)
            if bool(named) == bool(positional):
                commands['predict'].error(
                    'Provide exactly one positional input or --input/-i; stdin is not supported'
                )
            args.input = named or positional
            if args.input == '-':
                commands['predict'].error(
                    'This release requires file input; stdin is not supported'
                )
    except SystemExit as exc:
        if argv[0] == 'predict' and exc.code == 2 and '--dry-run' not in argv:
            try:
                with RunRecord(entry_point) as run:
                    run.fail(exc)
                    print(run.reference, file=sys.stderr)
            except (OSError, RuntimeError, ValueError) as record_error:
                print(
                    f'ERROR: Cannot write the local prediction record: {record_error}',
                    file=sys.stderr,
                )
        raise
    if args.command == 'help':
        (commands[args.topic] if args.topic else parser).print_help()
        return 0
    try:
        if args.command == 'version':
            if args.details or args.json:
                from .identity import current, describe

                info = current()
                print(json.dumps(info, ensure_ascii=False) if args.json else describe(info))
            else:
                print(f'incfinder {__version__}')
            return 0
        if args.command == 'example':
            from .reference_example import run_example

            result = run_example(
                args.format, args.output, args.model_dir, args.device, args.encoder_python
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command == 'input-qc':
            from .input_length_qc import audit_input

            path = resolve_path(args.input, ROOT if legacy else None)
            print(json.dumps(audit_input(path, details=args.details), ensure_ascii=False, indent=2))
            return 0
        if args.command == 'doctor':
            result = doctor(args.model_dir)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result['status'] == 'PASS' else 2
        if args.command == 'check':
            print(
                json.dumps(
                    {
                        'package': verify_package(args.model_dir),
                        'assets': verify_assets(args.quick, args.model_dir),
                        'deployment': read_json(ROOT / 'config/deployment_status.json'),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        if args.command == 'models':
            from .model_install import install_models, verify_models

            base = ROOT if legacy else None
            if args.model_action == 'verify':
                result = verify_models(args.model_dir, args.parts_dir, base=base)
            else:
                result = install_models(
                    args.model_dir,
                    args.parts_dir,
                    args.ntv3_dir,
                    args.cache_dir,
                    download_rf=args.download_rf,
                    download_ntv3=args.download_ntv3,
                    base=base,
                    progress=lambda message: print(message, file=sys.stderr, flush=True),
                )
            print(json.dumps(result, ensure_ascii=True, indent=2))
            return 0
        if args.command in ('results', 'weighted-recompute'):
            review = _review_results(args, ROOT if legacy else None)
            _with_identity(args, review, ROOT if legacy else None)
            print(json.dumps(review, ensure_ascii=False, indent=2, allow_nan=False))
            return 0 if review.get('status', 'PASS') == 'PASS' else 2
        if args.command == 'report':
            from .artifact_manifest import artifact_path
            from .report import rebuild_report

            base = ROOT if legacy else None
            result = rebuild_report(
                artifact_path(args.directory, base),
                output_path(args.output, base),
                expected_manifest_sha256=args.manifest_sha256,
                source_version=args.source_version,
            )
            _with_identity(args, result, base)
            print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
            return 0
        if args.command in ('export-share', 'retention'):
            result = _share_or_retain(args, ROOT if legacy else None)
            print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
            return 0
        if args.command == 'lineage':
            result = _lineage(args, ROOT if legacy else None)
            _with_identity(args, result, ROOT if legacy else None)
            print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
            return 0
        if args.command in ('reproduce', 'compare', 'archive'):
            result = _research_workflow(args, ROOT if legacy else None)
            print(json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False))
            return (
                1
                if args.command == 'compare'
                and result['status'] not in ('identical', 'within_tolerance')
                else 0
            )
        options = vars(args).copy()
        options.pop('command')
        display = options.pop('display', None)
        base = ROOT if legacy else None
        dry_run = options.pop('dry_run', False)

        from .thresholds import resolve
        from pathlib import Path

        resolve(options)
        force = options.pop('forceoutput', False)
        batch = Path(options['input']).expanduser().is_dir()
        replacement = None
        if force:
            if batch or not options.get('output') or dry_run:
                raise ValueError(
                    '--forceoutput needs one input file and explicit --output, without --dry-run'
                )
            from .replacement import inspect_target

            replacement = inspect_target(options)

        def run_one(arguments):
            if dry_run:
                return _dry_run(**arguments, path_base=base)
            result = _predict(
                **arguments,
                path_base=base,
                entry_point=entry_point,
                run_scope='batch' if batch else 'standalone',
                replacement=replacement,
                progress=lambda text: print(text, file=sys.stderr, flush=True),
            )
            return result

        if legacy:
            summary, code = run_one(options), 0
        else:
            from .result_choice import remember_selection

            summary, code = prediction_request(
                options, run_one, dry_run=dry_run, interactive=True, replacing=force
            )
            if not dry_run and batch and summary.get('index') and summary.get('output_directory'):
                from .prediction_inputs import batch_files

                summary = dict(summary, result_files=batch_files(summary))
            if not dry_run and not code and summary.get('output_directory'):
                if not batch and summary.get('execution_status') == 'PASS':
                    from .replacement import count_files

                    after = count_files(Path(summary['output_directory']))
                    before = after if summary.get('reused') else (replacement or {}).get('count', 0)
                    summary = dict(summary, result_files={'before': before, 'after': after})
                remember_selection(options.get('output'), summary)
        human = display == 'summary' or (display is None and not legacy and sys.stdout.isatty())
        if human and not dry_run:
            print(
                prediction_summary(
                    summary,
                    options['input'],
                    summary.get('output_directory') or options.get('output'),
                )
            )
        else:
            print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))
        return code
    except KeyboardInterrupt as exc:
        run_id = getattr(exc, 'run_id', None)
        message = (
            'Interrupted after publication.' if getattr(exc, 'published', False) else 'Cancelled.'
        )
        computed_output = getattr(exc, 'computed_output', None)
        if computed_output is not None:
            message += f' Verified CSV/NPZ results are available at {computed_output}.'
        if run_id is not None:
            record_path = getattr(exc, 'record_path', None)
            message += f' Run ID {run_id} (record: {record_path})'
        print(message, file=sys.stderr)
        return 130
    except (IncFinderError, ValueError, OSError, RuntimeError, KeyError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2


def _restricted_argument(parser):
    parser.add_argument(
        '--restricted',
        action='store_true',
        help='Explicit internal-only recomputation when the original input is unavailable. '
        'External provenance remains unverified.',
    )


def _with_identity(args, result, base):
    if args.identity:
        from .artifact_manifest import artifact_path
        from .identity import provenance

        result.update(provenance(artifact_path(args.directory, base), result, args.manifest_sha256))


def _review_results(args, base):
    from .artifact_manifest import artifact_path
    from .result_review import inspect_results, recompute_results, verify_results

    directory = artifact_path(args.directory, base)
    options = {
        'source_version': getattr(args, 'source_version', None),
        'expected_manifest_sha256': args.manifest_sha256,
    }
    operation = getattr(args, 'operation', 'recompute')
    if operation == 'inspect':
        return inspect_results(directory, **options)
    options['reference_paths'] = _reference_map(args.reference_map, base)
    if args.input_file:
        options['input_file'] = artifact_path(args.input_file, base)
    if operation == 'verify':
        return verify_results(directory, **options)
    return recompute_results(
        directory,
        artifact_path(args.output, base) if args.output else None,
        restricted=args.restricted,
        weighted_only=args.command == 'weighted-recompute',
        **options,
    )


def _lineage(args, base):
    from .artifact_manifest import artifact_path
    from .lineage import inspect_lineage
    from .lineage_export import export_lineage

    source = artifact_path(args.directory, base)
    reference_paths = _reference_map(args.reference_map, base)
    options = {'expected_manifest_sha256': args.manifest_sha256, 'reference_paths': reference_paths}
    paging = {
        name: getattr(args, name)
        for name in ('start', 'stop', 'page_size')
        if getattr(args, name) is not None
    }
    if args.output is not None:
        return export_lineage(source, artifact_path(args.output, base), **options, **paging)
    if paging:
        raise ValueError('Row range and page size require --output')
    return inspect_lineage(source, row_index=args.row, **options)


def _reference_map(filename, base):
    from .artifact_manifest import artifact_path

    if filename is None:
        return None
    bindings = read_json(artifact_path(filename, base))
    if not isinstance(bindings, dict) or any(
        not isinstance(path, str) or not path for path in bindings.values()
    ):
        raise ValueError('Reference map must map artifact IDs to path strings')
    return {key: artifact_path(value, base) for key, value in bindings.items()}


def _share_or_retain(args, base):
    from .artifact_manifest import artifact_path

    source = artifact_path(args.directory, base)
    if args.command == 'export-share':
        from .sharing import export_share

        models = artifact_path(args.model_dir, base) if args.model_dir is not None else None
        return export_share(
            source,
            artifact_path(args.output, base),
            replay_from=args.replay_from,
            expected_manifest_sha256=args.manifest_sha256,
            reference_paths=_reference_map(args.reference_map, base),
            model_dir=models,
            result_fields=args.result_field,
            html=args.html,
        )

    from .retention import apply_retention, plan_retention

    if args.retention_action == 'plan':
        return plan_retention(source, args.policy)
    return apply_retention(source, args.policy, expected_plan_sha256=args.plan_sha256)


def _research_workflow(args, base):
    from .artifact_manifest import artifact_path
    from .comparison import compare_results
    from .reproduction import reproduce
    from .research_archive import export_research_archive, verify_research_archive
    from .run_events import canonical_uuid

    def resolve(value):
        return artifact_path(value, base) if value is not None else None

    if args.command == 'compare':
        result = compare_results(
            resolve(args.baseline),
            resolve(args.candidate),
            destination=resolve(args.output),
            baseline_reference_paths=_reference_map(args.baseline_reference_map, base),
            candidate_reference_paths=_reference_map(args.candidate_reference_map, base),
            baseline_manifest_sha256=args.baseline_manifest_sha256,
            candidate_manifest_sha256=args.candidate_manifest_sha256,
            encoder_profile=args.encoder_profile,
        )
        return {
            'status': result['status'],
            'output': str(resolve(args.output)),
            'incomparable_reasons': result['incomparable_reasons'],
        }
    options = {
        'expected_manifest_sha256': args.manifest_sha256,
        'reference_paths': _reference_map(args.reference_map, base),
    }
    if args.command == 'reproduce':
        source = args.source if canonical_uuid(args.source) else resolve(args.source)
        return reproduce(
            source,
            resolve(args.output),
            **options,
            model_dir=resolve(args.model_dir),
            dry_run=args.dry_run,
            progress=lambda text: print(text, file=sys.stderr, flush=True),
        )
    if args.archive_action == 'create':
        return export_research_archive(
            resolve(args.directory),
            resolve(args.output),
            **options,
            external_mode=args.external_mode,
        )
    return verify_research_archive(
        resolve(args.directory), **options, model_dir=resolve(args.model_dir)
    )


def legacy_main():
    return main(legacy=True)
