"""Shared inference logic. User paths resolve against the caller's working directory."""

from contextlib import ExitStack
from .result_layout import member, organize, relative
from functools import wraps
from os import PathLike, SEEK_END, environ
from pathlib import Path
import json
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace
from typing import Callable, Literal, ParamSpec, cast

from . import __version__
from .artifact_manifest import MANIFEST, SEAL, artifact_path, write_run_artifacts
from .checkpoints import DATABASE, RESUMABLE
from .common import (
    ROOT,
    check_encoder_cuda,
    environment,
    offline_environment,
    read_json,
    sha256,
    verify_assets,
    verify_package,
    write_json,
)
from .feature_metadata import matches_feature_contract, read_feature_metadata
from .length_mode import fragment_facts, fragment_identities, plan_input, skip_report, write_plan
from .model_lineage import prediction_binding
from .record_index import identity_digest, indexed_records
from .resource_plan import (
    InputSurvey,
    check_input_range,
    plan_resources,
    survey_input,
    temporary_directory,
)
from .resources import CODE_ROOT, INSTALLED, model_location, protect_output
from .run_record import (
    RunRecord,
    _record_root,
    _run_directory,
    computation_staging,
    load_run_record,
    output_path,
    publish_output,
    reconcile_run,
    record_path_value,
    require_new_output,
    reserve_output,
)
from .run_events import utc_now
from .output_metadata import (
    OUTPUT_FORMATS,
    WORKBOOK,
    _validate_context,
    _write_sidecars,
    delivery_details,
    load_output_contract,
    parse_output_formats,
    write_input_annotations,
    write_output_metadata,
)
from .worker import run_process_tree


class IncFinderError(RuntimeError):
    """Prediction failure with optional run ID, record path and verified result directory."""

    def __init__(
        self,
        message: str,
        *,
        run_id: str | None = None,
        record_path: str | PathLike[str] | None = None,
        computed_output: str | PathLike[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.run_id = run_id
        self.record_path = record_path
        self.computed_output = computed_output


def _prediction_parameters(
    *,
    input: str | PathLike[str],
    output: str | PathLike[str] | None = None,
    if_exists: Literal['reuse', 'rerun'] | None = None,
    device: Literal['cpu', 'cuda'] = 'cuda',
    length_mode: Literal['direct', 'weighted'] = 'direct',
    batch_size: int = 1,
    threads: int = 4,
    jobs: int = 1,
    threshold_mode: Literal['ct', 'u05', 'custom'] = 'ct',
    threshold_policy: dict | None = None,
    features_dir: str | PathLike[str] | None = None,
    model_dir: str | PathLike[str] | None = None,
    max_length: int = 10000,
    allow_out_of_domain: bool = False,
    parent_run_id: str | None = None,
    resume_run_id: str | None = None,
    output_formats: str | list[str] | tuple[str, ...] = OUTPUT_FORMATS,
) -> dict[str, object]:
    """Bind explicit keywords and fill defaults for validation and the run record."""
    values = locals().copy()
    values.pop('if_exists')
    return values


_P = ParamSpec('_P')
_SCIENTIFIC_SWITCHES = ('allow_out_of_domain',)


def _prediction_signature(
    parameters: Callable[_P, dict[str, object]],
) -> Callable[[Callable[..., dict[str, object]]], Callable[_P, dict[str, object]]]:
    """Expose the binder's keyword signature while allowing failed calls to be recorded."""
    return wraps(parameters, assigned=('__annotations__',))


@_prediction_signature(_prediction_parameters)
def predict(*args: object, **kwargs: object) -> dict[str, object]:
    """Return the run summary dictionary after offline per-record Inc typing.

    Supply a FASTA/FASTQ input (optionally gzip-compressed). Omit output for a fresh directory.
    Input/output/features paths are relative to the caller's working directory.
    A verified matching output requires if_exists='reuse' or 'rerun' (a new sibling).
    An empty or unverified directory is never overwritten. The API never prompts.
    New encodings do not establish equivalence to frozen reference features.
    allow_out_of_domain accepts only Python True or False.
    Precomputed features bind the input IDs, row order and sequence digests.
    jobs is a positive integer controlling random forest workers for this input (default 1).
    Workers use this interpreter. The host CWD and environment are unchanged.
    parent_run_id optionally links a completed local run to this new prediction.
    resume_run_id verifies and reuses encoding batches from a stopped run in the same environment.
    output_formats='csv,npz' skips the optional XLSX export.
    The returned mapping contains the run ID and the fields written to run_summary.json.
    Start with sequence_results.csv, one row per original record in either mode.
    length_mode identifies the mode. The four detailed tables live in scoring/.
    input.record_count always counts original records.
    For weighted runs, weighted.counts.predicted_records counts completed records.
    Add incomplete and skipped_below_minimum to recover the original record total.
    Duplicates are already included. A missing result is distinct from a numeric zero.
    In weighted mode inc_results.csv has one row per processed fragment (fragment_count).
    The detailed fragment_scores.tsv expands fragments for each non-skipped original,
    including duplicates, so its row count may differ from fragment_count.
    When requested, inc_predictions.xlsx starts with Sequence_results in both direct
    and weighted modes. Its columns and row order match sequence_results.csv.
    Stage1, Stage2_probability, Inc_prediction and Inc_result follow scoring/inc_results.csv
    with one row per original record in direct mode or per processed fragment in
    weighted mode. Large sheets can continue in numbered parts.
    Invalid call signatures raise TypeError. Interrupts propagate as KeyboardInterrupt.
    Once a record exists, both exceptions carry its run_id and record_path.
    Operational failures raise IncFinderError with run_id and record_path when available.
    If the requested XLSX fails, computed_output identifies the verified CSV/NPZ result.
    A weighted input with no predictable fragment returns SKIPPED_NO_PREDICTABLE_FRAGMENTS
    with every original ID, length and reason, without a Run record, output or model load.
    """
    from .prediction_inputs import workspace
    from .result_choice import select_output
    from uuid import uuid4

    policy = kwargs.pop('if_exists', None)
    explicit = kwargs.get('output') is not None
    if not explicit:
        kwargs['output'] = workspace() / 'output' / ('run-' + uuid4().hex)
    requested = kwargs['output']
    if policy is not None or (
        isinstance(requested, (str, PathLike))
        and member(Path(requested).expanduser(), 'run_summary.json').is_file()
    ):
        try:
            if args:
                raise TypeError('predict requires keyword arguments')
            existing = select_output(kwargs, policy)
            if existing is not None:
                return existing
        except (OSError, RuntimeError, ValueError, KeyError) as exc:
            raise IncFinderError(str(exc)) from exc
    result = _predict(api_call=(args, kwargs))
    if (not explicit or policy is not None) and result.get('execution_status') == 'PASS':
        result = {**result, 'output_directory': str(output_path(kwargs['output'], None))}
    return result


def _parameter_snapshot(values, supplied):
    parameters: dict[str, dict[str, object]] = {
        name: {'value': None, 'source': 'explicit' if name in supplied else 'default'}
        for name in values
    }
    for name in _SCIENTIFIC_SWITCHES:
        if isinstance(values[name], bool):
            parameters[name]['value'] = values[name]
    for name in ('batch_size', 'threads', 'jobs', 'max_length'):
        value = values[name]
        if type(value) is int:
            parameters[name]['value'] = value
    for name, choices in (
        ('device', ('cpu', 'cuda')),
        ('threshold_mode', ('ct', 'u05', 'custom')),
        ('length_mode', ('direct', 'weighted')),
    ):
        parameters[name]['value'] = next(
            (choice for choice in choices if values[name] == choice), None
        )
    parameters['threshold_policy']['value'] = values.get('threshold_policy')
    return parameters


def _validate_arguments(args):
    for name in _SCIENTIFIC_SWITCHES:
        if not isinstance(getattr(args, name), bool):
            raise TypeError(f'{name} must be a Python bool (True or False)')
    if (
        args.device not in ('cpu', 'cuda')
        or args.threshold_mode not in ('ct', 'u05', 'custom')
        or args.length_mode not in ('direct', 'weighted')
    ):
        raise ValueError(
            'device must be cpu/cuda, threshold_mode must be ct/u05 and '
            'length_mode must be direct/weighted'
        )
    if args.threshold_mode == 'custom':
        from .thresholds import validate

        validate(args.threshold_policy)
    elif getattr(args, 'threshold_policy', None) is not None:
        raise ValueError('Threshold overrides require a custom policy')
    if args.length_mode == 'weighted' and args.features_dir is not None:
        raise ValueError('--features-dir cannot be combined with --length-mode weighted')
    for name in ('batch_size', 'threads', 'jobs', 'max_length'):
        value = getattr(args, name)
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f'{name} must be a positive integer')

    return parse_output_formats(args.output_formats)


def _weighted_skip_report(api_call, options, path_base):
    """Return the shared all-short report before a Run, output or model is created."""
    try:
        positional_args, explicit_kwargs = api_call if api_call is not None else ((), options)
        values = _prediction_parameters(*positional_args, **explicit_kwargs)
    except TypeError:
        return None
    if values['length_mode'] != 'weighted':
        return None
    try:
        source = artifact_path(values['input'], path_base)
        plan = plan_input(source)
    except (OSError, ValueError):
        return None
    if plan.fragments:
        return None
    # Invalid requests follow the normal error path and retain its diagnostics.
    try:
        destination = output_path(values['output'], path_base)
        require_new_output(destination)
        protect_output(destination, values['model_dir'], path_base)
        _validate_arguments(SimpleNamespace(**values))
        if values['resume_run_id'] is not None or values['parent_run_id'] is not None:
            data = {
                'parameters': _parameter_snapshot(values, explicit_kwargs),
                'parent_run_id': None,
            }
            _validate_parent(SimpleNamespace(**values), data, None)
    except (OSError, TypeError, ValueError, RuntimeError):
        return None
    report = skip_report(plan)
    report['length_mode'] = 'weighted'
    report['input_sha256'] = plan.input_sha256
    return report


def _predict(
    *,
    path_base=None,
    embedding_python=None,
    rf_python=None,
    reference_gpu_fp32=False,
    progress=None,
    entry_point='api',
    api_call=None,
    reproduction=None,
    run_scope=None,
    replacement=None,
    **options,
):
    """Record the request before binding arguments so a failed public API call has a run ID."""
    early = _weighted_skip_report(api_call, options, path_base)
    if early is not None:
        return early
    try:
        run = RunRecord(entry_point)
    except (OSError, ValueError, RuntimeError) as exc:
        raise IncFinderError(f'Cannot create the local prediction record: {exc}') from exc

    with run:
        if reproduction is not None:
            run.data['reproduction'] = reproduction
        arguments_bound = False
        try:
            positional_args, explicit_kwargs = api_call if api_call is not None else ((), options)
            resolved_parameters = _prediction_parameters(*positional_args, **explicit_kwargs)
            arguments_bound = True
            snapshot = _parameter_snapshot(resolved_parameters, explicit_kwargs)
            if resolved_parameters['device'] == 'cuda' and not resolved_parameters['features_dir']:
                reference_gpu_fp32 = (
                    reference_gpu_fp32 or environ.get('NVIDIA_TF32_OVERRIDE') == '0'
                )
                snapshot['reference_gpu_fp32'] = {
                    'value': reference_gpu_fp32,
                    'source': 'effective',
                }
            if run_scope:
                snapshot['run_scope'] = {'value': run_scope, 'source': 'effective'}
            run.data['parameters'] = snapshot
            args = SimpleNamespace(
                **resolved_parameters,
                run_scope=run_scope,
                replacement=replacement,
                path_base=path_base,
                embedding_python=embedding_python or sys.executable,
                rf_python=rf_python or sys.executable,
                reference_gpu_fp32=reference_gpu_fp32,
                single_environment=embedding_python is None and rf_python is None,
                progress=progress or (lambda message: None),
            )
            for role, configured in (
                ('embedding', embedding_python),
                ('report', embedding_python),
                ('rf', rf_python),
            ):
                cast(dict[str, dict[str, object]], run.data['interpreters'])[role] = {
                    'path': record_path_value(configured or sys.executable),
                    'source': 'explicit' if configured is not None else 'default',
                }
            summary, output, report_error = _run(args, run)
        except (Exception, KeyboardInterrupt) as exc:
            reference = run.reference
            published = run.has_verified_publication()
            try:
                if not published and not run.has_computation:
                    run.fail(exc)
            except (OSError, RuntimeError, ValueError) as record_error:
                reference += f'\nCould not finalize the local prediction record: {record_error}'
            if isinstance(exc, KeyboardInterrupt) or (
                not arguments_bound and api_call is not None and isinstance(exc, TypeError)
            ):
                # A public call-signature error is a TypeError. A TypeError raised later during
                # prediction follows the operational-error path below.
                setattr(exc, 'run_id', run.run_id)
                setattr(exc, 'record_path', run.path)
                if isinstance(exc, KeyboardInterrupt):
                    setattr(exc, 'published', published)
                exc.add_note(reference)
                raise
            message = str(exc)
            if published:
                message = f'Results were published. Run finalization was interrupted: {message}'
            elif run.has_computation:
                message += '; reconcile the sealed computation using this Run ID'
            elif 'diagnostic_directory' in run.data:
                message += f'; results were not published; diagnostic directory: {run.data["diagnostic_directory"]}'
            raise IncFinderError(
                f'{message}\n{reference}', run_id=run.run_id, record_path=run.path
            ) from exc

        try:
            run.succeed()
        except (OSError, RuntimeError, ValueError) as exc:
            raise IncFinderError(
                f'Results were published, but the local prediction record could not be finalized: {exc}\n'
                f'{run.reference}',
                run_id=run.run_id,
                record_path=run.path,
            ) from exc
        if report_error is not None:
            message = f'Verified CSV/NPZ results are available at {output}. Use incfinder report to retry.'
            if isinstance(report_error, KeyboardInterrupt):
                setattr(report_error, 'run_id', run.run_id)
                setattr(report_error, 'record_path', run.path)
                setattr(report_error, 'published', True)
                setattr(report_error, 'computed_output', output)
                report_error.add_note(message + '\n' + run.reference)
                raise report_error
            raise IncFinderError(
                f'Requested XLSX report failed. {message}\n{run.reference}',
                run_id=run.run_id,
                record_path=run.path,
                computed_output=output,
            ) from report_error
        return summary


def worker(executable, module, arguments, log, device='cpu'):
    # Installed workers must import from their own interpreter, even with a separate encoder prefix.
    flags = ['-I', '-B'] if INSTALLED else ['-B']
    command = [executable, *flags, '-m', 'ntv3_tsrf.worker', module, *map(str, arguments)]
    # Keep the diagnostic tail available to the caller. Persist only the exit code
    # because child output can include paths, input records or credentials.
    with tempfile.TemporaryFile(mode='w+b') as stream:
        returncode = run_process_tree(
            command, cwd=CODE_ROOT, env=offline_environment(device), stdout=stream
        )
        log.write_text(f'{module} exit code {returncode}\n', encoding='utf-8')
        if returncode:
            end = stream.seek(0, SEEK_END)
            stream.seek(max(0, end - 3500))
            tail = stream.read().decode('utf-8', errors='replace')
            raise RuntimeError(f'{module} failed, exit code {returncode}. See {log.name}\n{tail}')


def _classify_with_recovery(
    args,
    fragment_source,
    features,
    temporary,
    model_dir,
    index_options,
    weighted,
):
    """Run the normal classifier; recover failed weighted fragments one at a time."""
    arguments = [
        fragment_source,
        features,
        temporary,
        '--threshold-mode',
        args.threshold_mode,
        *(
            ['--threshold-policy', json.dumps(args.threshold_policy, allow_nan=False)]
            if getattr(args, 'threshold_policy', None)
            else []
        ),
        '--jobs',
        args.jobs,
        '--model-dir',
        model_dir,
        *index_options,
    ]
    try:
        worker(args.rf_python, 'ntv3_tsrf.classify', arguments, temporary / 'logs/rf.log')
    except RuntimeError as exc:
        if not weighted:
            raise
        args.progress('Classification failed; retrying one fragment at a time...')
        try:
            worker(args.rf_python, 'ntv3_tsrf.recover', arguments, temporary / 'logs/recover.log')
        except RuntimeError as recovery:
            raise RuntimeError(f'{exc}\nRecovery also failed: {recovery}') from exc


def _validate_parent(args, data, run):
    parameters = data['parameters']
    resume = None
    if args.resume_run_id is None:
        if run is not None:
            run.link_parent(args.parent_run_id)
        elif args.parent_run_id is not None:
            from .run_events import TERMINAL

            if load_run_record(args.parent_run_id)['status'] not in TERMINAL:
                raise ValueError('parent_run_id must refer to a completed run')
            data['parent_run_id'] = args.parent_run_id
    else:
        if args.features_dir is not None:
            raise ValueError('resume_run_id cannot be combined with external precomputed features')
        if args.parent_run_id not in (None, args.resume_run_id):
            raise ValueError('parent_run_id must match resume_run_id when both are supplied')
        previous = (reconcile_run if run is not None else load_run_record)(args.resume_run_id)
        allowed = RESUMABLE if run is not None else RESUMABLE | {'running'}
        if previous['status'] not in allowed:
            raise ValueError(
                'resume_run_id must refer to an interrupted, cancelled or failed encoding run'
            )
        if not (_run_directory(args.resume_run_id) / 'checkpoints' / DATABASE).is_file():
            raise ValueError('Previous run has no trustworthy checkpoint database')
        resume = {key: previous[key] for key in ('run_id', 'attempt_id')}
        data['parent_run_id'] = parameters['resume_run_id']['value'] = previous['run_id']
        if args.parent_run_id is None:
            parameters['parent_run_id']['source'] = 'resume'
    parameters['parent_run_id']['value'] = data['parent_run_id']
    return resume


def _prepare_prediction(args, data, stage, run=None):
    parameters = data['parameters']
    stage('paths')
    output = output_path(args.output, args.path_base)
    parameters['output']['value'] = record_path_value(output)
    source = artifact_path(args.input, args.path_base)
    parameters['input']['value'] = record_path_value(source)
    if getattr(args, 'replacement', None) is None:
        require_new_output(output)
    protect_output(output, args.model_dir, args.path_base)

    stage('arguments')
    formats = _validate_arguments(args)

    if run is not None and not args.features_dir and args.device == 'cuda':
        check_encoder_cuda(args.embedding_python)

    parameters['output_formats']['value'] = list(formats)

    stage('parent')
    resume = _validate_parent(args, data, run)

    stage('output_contract')
    output_contract = load_output_contract()
    data['output_contract'] = output_contract
    stage('feature_paths')
    external_features = (
        artifact_path(args.features_dir, args.path_base) if args.features_dir else None
    )
    parameters['features_dir']['value'] = (
        record_path_value(external_features) if external_features else None
    )
    data['features'] = {'external': external_features is not None}
    stage('input')
    contract_path = ROOT / 'config/contract.json'
    contract = read_json(contract_path)
    limits = contract['validated_length_bp']
    survey = survey_input(
        source,
        limits,
        unique=run is None,
        keep_outside=run is not None and args.allow_out_of_domain,
    )
    facts = survey.facts
    data['input_sha256'] = facts['sha256']
    plan = None
    if args.length_mode == 'weighted':
        plan = plan_input(source, limits)
        if not plan.fragments:
            raise ValueError(
                'No predictable fragment: every record is shorter than '
                f'{limits[0]} bp or has no scoreable segment'
            )
        data['length_mode'] = 'weighted'
        data['prepared_counts'] = plan.counts
    else:
        data['length_mode'] = 'direct'

    stage('environment')
    roles = 'rf' if external_features is not None else ('embedding', 'rf')
    launcher_environment = (
        environment(roles) if run is not None and args.single_environment else None
    )
    stage('model_location')
    selected_models = model_location(args.model_dir, args.path_base)
    model_dir = Path(selected_models['path'])
    parameters['model_dir']['value'] = record_path_value(model_dir)
    data['model'] = {
        'path': parameters['model_dir']['value'],
        'source': selected_models.get('source'),
    }
    if output.is_relative_to(model_dir):
        raise ValueError('Outputs must not be written into the model directory')
    stage('package')
    package_check = verify_package(model_dir) if run is not None else None
    data['package'] = package_check
    if run is not None:
        from .result_choice import build_identity

        data['software']['build'] = build_identity()

    stage('scientific_contract')
    contract_hash = data['contract_sha256'] = sha256(contract_path)
    runtime_hash = data['runtime_policy_sha256'] = sha256(ROOT / 'config/runtime.json')

    stage('features')
    features_metadata_sha256 = None
    if external_features is not None:
        feature_metadata = artifact_path(external_features / 'features.json')
        feature_array = artifact_path(external_features / 'features.npy')
        if not feature_array.is_file():
            raise FileNotFoundError(f'Missing precomputed feature matrix: {feature_array}')
        features_metadata_sha256 = sha256(feature_metadata)
        feature_info, count, records_sha256 = read_feature_metadata(feature_metadata)
        if count != facts['record_count'] or records_sha256 != survey.records_sha256:
            raise ValueError(
                'Precomputed features do not match input IDs, order or sequence hashes'
            )
        if feature_info.get('shape') != [count, 1536] or feature_info.get('dtype') != 'float32':
            raise ValueError(
                'Precomputed features must provide a float32 matrix with shape (record_count, 1536)'
            )
        from .feature_metadata import verify_feature_header

        verify_feature_header(feature_array, count)
        if not matches_feature_contract(
            feature_info, feature_metadata, ROOT, contract_hash, sha256(ROOT / 'config/assets.json')
        ):
            raise ValueError('Features are bound to a different encoder or model contract')
    replay = data.get('reproduction')
    if replay:
        if facts['sha256'] != replay['input_sha256']:
            raise ValueError('Replayed input SHA-256 differs from the sealed source')
        if external_features is not None and (
            features_metadata_sha256 != replay['feature_metadata_sha256']
            or feature_info['features_sha256'] != replay['features_sha256']
        ):
            raise ValueError('Replayed feature SHA-256 differs from the sealed source')
    stage('input_policy')
    data['out_of_domain_count'] = facts['outside_count']
    if plan is None:
        check_input_range(facts, limits, args.max_length, args.allow_out_of_domain)
    return SimpleNamespace(
        output=output,
        source=source,
        formats=formats,
        resume=resume,
        output_contract=output_contract,
        external_features=external_features,
        survey=survey,
        plan=plan,
        validated_length_bp=limits,
        launcher_environment=launcher_environment,
        selected_models=selected_models,
        model_dir=model_dir,
        package_check=package_check,
        contract_hash=contract_hash,
        runtime_hash=runtime_hash,
        features_metadata_sha256=features_metadata_sha256,
    )


def plan_survey(plan):
    """Synthetic survey used for a dry run before the fragments FASTA exists."""
    return InputSurvey(
        fragment_facts(plan, 0, '0' * 64), identity_digest(fragment_identities(plan)), []
    )


def _resources(args, prepared, checkpoint_directory, survey=None):
    temporary = temporary_directory()
    verify_assets(quick=True, model_dir=prepared.model_dir)
    report = plan_resources(
        survey if survey is not None else prepared.survey,
        output=prepared.output,
        run_dir=checkpoint_directory,
        temporary=temporary,
        external_features=prepared.external_features,
        formats=prepared.formats,
        asset_manifest=read_json(ROOT / 'config/assets.json'),
        device=args.device,
        batch_size=args.batch_size,
        threads=args.threads,
        jobs=args.jobs,
    )
    return temporary, report


def _dry_run(*, path_base=None, embedding_python=None, rf_python=None, **options):
    early = _weighted_skip_report(None, options, path_base)
    if early is not None:
        return early
    values = _prediction_parameters(**options)
    data = {'parameters': _parameter_snapshot(values, options), 'parent_run_id': None}
    args = SimpleNamespace(**values, path_base=path_base)
    prepared = _prepare_prediction(args, data, lambda stage: None)
    survey = plan_survey(prepared.plan) if prepared.plan is not None else None
    _, report = _resources(args, prepared, _record_root(), survey=survey)
    return report


def _run(args, run):
    prepared = _prepare_prediction(args, run.data, run.enter_stage, run)
    output, source = prepared.output, prepared.source
    model_dir, formats = prepared.model_dir, prepared.formats
    external_features, output_contract = prepared.external_features, prepared.output_contract
    survey = prepared.survey
    input_facts = survey.facts
    input_hash = input_facts['sha256']
    parameters = run.data['parameters']
    contract_hash, runtime_hash = prepared.contract_hash, prepared.runtime_hash
    features_metadata_sha256 = prepared.features_metadata_sha256
    run.enter_stage('output_reservation')
    replacement = getattr(args, 'replacement', None)
    with (
        reserve_output(output, run.run_id, replacing=replacement is not None),
        ExitStack() as stack,
    ):
        if replacement:
            from .replacement import verify_target

            verify_target(output, source, replacement, run.run_id)
        run.enter_stage('assets')
        weighted = prepared.plan is not None
        prepared_temp = None
        if weighted:
            prepared_temp = stack.enter_context(
                tempfile.TemporaryDirectory(prefix='incfinder-prepared-')
            )
            written = write_plan(prepared.plan, source, Path(prepared_temp) / 'prepared')
            fragment_source = written['fasta']
            fragment_survey = InputSurvey(written['facts'], written['records_sha256'], [])
        else:
            fragment_source, fragment_survey = source, survey
        temporary_root, resources = _resources(
            args, prepared, run.path.parent, survey=fragment_survey
        )
        records = stack.enter_context(indexed_records(fragment_source, temp_dir=temporary_root))
        if (
            len(records) != fragment_survey.facts['record_count']
            or identity_digest(records.identities()) != fragment_survey.records_sha256
        ):
            raise ValueError('Input sequence identities changed after resource preflight')
        index_options = ('--record-index', records.path, '--index-sha256', records.sha256)
        args.progress('Verifying frozen model files (SHA-256)...')
        timings = {}
        tick = time.perf_counter()
        assets = verify_assets(model_dir=model_dir)
        timings['asset_verification_seconds'] = time.perf_counter() - tick
        run.data['model']['manifest_sha256'] = assets.get('manifest_sha256')
        lineage = prediction_binding(
            ROOT, installed=INSTALLED, run_id=run.run_id, input_sha256=input_hash
        )
        run.enter_stage('staging')
        temporary = computation_staging(output, run.run_id)
        temporary.mkdir(mode=0o700, exist_ok=False)
        try:
            (temporary / 'logs').mkdir()
            if weighted:
                assert prepared_temp is not None
                shutil.move(str(Path(prepared_temp) / 'prepared'), str(temporary / 'prepared'))
                fragment_source = temporary / 'prepared' / 'fragments.fasta'
            features = external_features or temporary / 'features'
            tick = time.perf_counter()
            if external_features is None:
                run.enter_stage('embedding')
                args.progress('Encoding forward and reverse-complement sequences in FP32...')
                run.prepare_checkpoints(
                    {
                        'input_sha256': fragment_survey.facts['sha256'],
                        'records_sha256': fragment_survey.records_sha256,
                        'model_manifest_sha256': assets['manifest_sha256'],
                        'contract_sha256': contract_hash,
                        'runtime_policy_sha256': runtime_hash,
                        'output_contract_sha256': sha256(ROOT / 'config/output_contract.json'),
                        'parameters': {
                            key: parameters[key]['value']
                            for key in (
                                'device',
                                'batch_size',
                                'threads',
                                'jobs',
                                'threshold_mode',
                                *(['threshold_policy'] if args.threshold_policy else []),
                                'max_length',
                                'allow_out_of_domain',
                                *(
                                    ['reference_gpu_fp32']
                                    if 'reference_gpu_fp32' in parameters
                                    else []
                                ),
                            )
                        },
                    },
                    prepared.resume,
                )
                worker(
                    args.embedding_python,
                    'ntv3_tsrf.embedding',
                    [
                        fragment_source,
                        features,
                        '--device',
                        args.device,
                        '--batch-size',
                        args.batch_size,
                        '--threads',
                        args.threads,
                        '--model-dir',
                        model_dir,
                        '--run-id',
                        run.run_id,
                        *index_options,
                        *(['--reference-fp32'] if args.reference_gpu_fp32 else []),
                    ],
                    temporary / 'logs/embedding.log',
                    args.device,
                )
            timings['encoding_seconds'] = time.perf_counter() - tick
            run.enter_stage('classification')
            tick = time.perf_counter()
            args.progress('Running frozen two-stage random forests...')
            _classify_with_recovery(
                args,
                fragment_source,
                features,
                temporary,
                model_dir,
                index_options,
                weighted,
            )
            timings['rf_seconds'] = time.perf_counter() - tick
            prediction = read_json(temporary / 'prediction.json')
            aggregation = None
            if weighted:
                from .weighted_aggregate import aggregate

                args.progress('Aggregating fragments over each original sequence...')
                tick = time.perf_counter()
                aggregation = aggregate(
                    temporary / 'prepared',
                    temporary,
                    temporary,
                    labels=prediction['label_order'],
                    thresholds=prediction['stage2_thresholds'],
                    threshold_mode=args.threshold_mode,
                    run_id=run.run_id,
                    fragment_input_sha256=fragment_survey.facts['sha256'],
                    model_manifest_sha256=assets['manifest_sha256'],
                )
                timings['aggregation_seconds'] = time.perf_counter() - tick
            run.enter_stage('prediction_contract')
            identity = _validate_context(
                prediction,
                output_contract['output_schema_version'],
                output_contract=output_contract,
            )
            if not weighted:
                from .sequence_table import write_direct

                write_direct(temporary, records.identities(), prediction['label_order'])
            if sha256(source) != input_hash:
                raise ValueError(
                    'The input file changed during inference; results were not published'
                )
            info, feature_rows, records_sha256 = read_feature_metadata(features / 'features.json')
            if (
                feature_rows != len(records)
                or records_sha256 != fragment_survey.records_sha256
                or sha256(records.path) != records.sha256
            ):
                raise ValueError('Input sequence identities changed; results were not published')
            if 'reference_gpu_fp32' in parameters and info.get('device') == 'cuda':
                if info.get('reference_gpu_fp32') is not args.reference_gpu_fp32:
                    raise ValueError('Encoder precision differs from the requested CUDA policy')
            write_input_annotations(temporary, records.identities(), prepared.validated_length_bp)
            write_output_metadata(
                temporary, output_contract=output_contract, formats=('csv', 'npz'), lineage=lineage
            )
            if lineage is not None:
                identity['model_lineage'] = lineage
            run.data['interpreters']['report'].update(invoked=False, python_version=None)
            for role, versions in (
                ('embedding', None if external_features else info['environment']),
                ('rf', prediction.get('environment')),
            ):
                interpreter = run.data['interpreters'][role]
                interpreter['invoked'] = role != 'embedding' or external_features is None
                interpreter['python_version'] = versions.get('python') if versions else None
            run.data['features']['sha256'] = info['features_sha256']
            summary = {
                'software': 'NT_V3_650M_TSRF_SW',
                'version': __version__,
                **({'run_scope': args.run_scope} if args.run_scope else {}),
                **({'replaces': replacement} if replacement else {}),
                'run_id': run.run_id,
                'status': 'PASS',
                'execution_status': 'PASS',
                'started_utc': run.data['started_utc'],
                'completed_utc': utc_now(),
                'input': {
                    'name': source.name,
                    'sha256': input_hash,
                    'record_count': input_facts['record_count'],
                    'format': input_facts['format'],
                    'length_min': input_facts['length_min'],
                    'length_max': input_facts['length_max'],
                },
                'length_mode': 'weighted' if weighted else 'direct',
                'input_unit': 'original_sequence' if weighted else 'one_sequence_record',
                'fastq_quality_used_for_inference': False,
                'out_of_domain_rows': [] if weighted else survey.outside_rows,
                'assets': assets,
                'model_location': prepared.selected_models,
                'timings': timings,
                'package': prepared.package_check,
                'resource_plan': resources,
                'contract_sha256': contract_hash,
                'runtime_policy_sha256': runtime_hash,
                **output_contract,
                'launcher_environment': prepared.launcher_environment,
                'report_environment': None,
                'features_sha256': info['features_sha256'],
                'embedding_environment': info['environment'],
                'embedding_device': info['device'],
                **(
                    {'reference_gpu_fp32': args.reference_gpu_fp32}
                    if 'reference_gpu_fp32' in parameters
                    else {}
                ),
                **(
                    {'encoder_hardware': read_json(features / 'encoder_hardware.json')}
                    if not external_features and (features / 'encoder_hardware.json').is_file()
                    else {}
                ),
                'prediction': prediction,
                'outputs': {p.name: sha256(p) for p in temporary.iterdir() if p.is_file()},
            }
            if 'reproduction' in run.data:
                summary['reproduction'] = run.data['reproduction']
            if weighted:
                assert aggregation is not None
                summary['fragment_count'] = len(records)
                summary['weighted'] = {
                    'method': aggregation['method'],
                    'aggregation_sha256': sha256(temporary / 'aggregation.json'),
                    'sequence_table': 'sequence_results.csv',
                    'fragment_table': 'fragment_scores.tsv',
                    'prepared': aggregation['prepared'],
                    'counts': aggregation['counts'],
                }
            if lineage is not None:
                summary['model_lineage'] = lineage
            # Seal the verified computation before starting the report process.
            # Its immutable envelope also describes the result after a hard interruption.
            report_status = 'interrupted' if 'xlsx' in formats else 'not_requested'
            summary['delivery'] = delivery_details(formats, report_status, summary['outputs'])
            from .sequence_table import reject_obsolete, verify_main

            reject_obsolete(summary)
            verify_main(temporary, summary, identity)
            summary['result_paths'] = {name: relative(name) for name in summary['outputs']}
            write_json(temporary / 'run_summary.json', summary)
            organize(temporary)
            verify_assets(quick=True, model_dir=model_dir)
            manifest_sha256 = write_run_artifacts(
                temporary, summary, source, external_features, features_metadata_sha256
            )
            run.seal_computation(temporary, manifest_sha256)
            report_error = None
            if 'xlsx' in formats:
                report_status, report_error = _add_report(args, run, temporary, identity, summary)
                summary['delivery'] = delivery_details(formats, report_status, summary['outputs'])
                summary['completed_utc'] = utc_now()
                member(temporary, MANIFEST).unlink()
                member(temporary, SEAL).unlink()
                summary['result_paths'] = {name: relative(name) for name in summary['outputs']}
                write_json(member(temporary, 'run_summary.json'), summary)
                manifest_sha256 = write_run_artifacts(
                    temporary, summary, source, external_features, features_metadata_sha256
                )

            run.enter_stage('result_validation')
            run.prepare_publication(
                member(temporary, 'run_summary.json'),
                artifact_manifest_sha256=manifest_sha256,
                report_status=report_status,
            )
            if replacement:
                from .replacement import exchange

                if report_error or report_status in ('failed', 'interrupted'):
                    raise RuntimeError('Report failed. Original output retained.')
                exchange(temporary, output, source, replacement, run.run_id, manifest_sha256)
            else:
                publish_output(temporary, output)
        except (Exception, KeyboardInterrupt) as exc:
            if not run.has_computation:
                run.data['diagnostic_directory'] = record_path_value(temporary)
                try:
                    write_json(
                        temporary / 'failure.json',
                        {
                            'status': 'CANCELLED'
                            if isinstance(exc, KeyboardInterrupt)
                            else 'FAILED',
                            'run_id': run.run_id,
                            'error': run.failure_details(exc),
                        },
                    )
                except OSError:
                    pass  # Keep the original failure available through the central run record.
            raise
    return summary, output, report_error


def _add_report(args, run, core, identity, summary):
    run.data['interpreters']['report']['invoked'] = True
    run.enter_stage('report')
    tick = time.perf_counter()
    args.progress('Writing and reading back the XLSX workbook...')
    with tempfile.TemporaryDirectory(prefix='.ntv3-report-', dir=core.parent) as workspace:
        report = Path(workspace)
        try:
            worker(
                args.embedding_python,
                'ntv3_tsrf.report',
                [core, '--output', report],
                report / 'report.log',
            )
            _write_sidecars(report, identity, (WORKBOOK,))
            versions = read_json(report / 'report_environment.json')
            if not isinstance(versions, dict):
                raise ValueError('Invalid report environment receipt')
        except (Exception, KeyboardInterrupt) as exc:
            summary['timings']['report_seconds'] = time.perf_counter() - tick
            return ('interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed'), exc
        for name in (WORKBOOK, WORKBOOK + '.metadata.json', 'report_environment.json'):
            (report / name).rename(member(core, name))
            summary['outputs'][name] = sha256(member(core, name))
        if (report / 'report.log').is_file():
            (report / 'report.log').rename(member(core, 'logs/report.log'))
    summary['timings']['report_seconds'] = time.perf_counter() - tick
    summary['report_environment'] = versions
    run.data['interpreters']['report']['python_version'] = versions.get('python')
    return 'succeeded', None
