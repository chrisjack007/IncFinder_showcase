"""Read, verify and review existing results without running a model or rewriting the source."""

from dataclasses import dataclass
from .result_layout import member
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from .artifact_lifecycle import inspect_artifacts
from .artifact_manifest import MANIFEST, SEAL, _facts, artifact_path
from .common import read_json, sha256, write_json
from .output_metadata import WEIGHTED_RESULT_FILES, verify_result_metadata
from .resources import CODE_ROOT, INSTALLED, ROOT
from .run_record import publish_output, reserve_output
from .sequence_table import columns as main_columns, review_columns


@dataclass(frozen=True)
class ResultSource:
    root: Path
    summary: dict
    context: dict
    receipt: dict
    columns: tuple[str, ...]


def derived_target(root: Path, destination: str | Path) -> Path:
    """Protect originals, software resources and already published destinations."""
    target = artifact_path(destination)
    if target.is_relative_to(root):
        raise ValueError('Derived output must be outside the source result')
    if target.is_relative_to(ROOT) and not target.is_relative_to(ROOT / 'results'):
        raise ValueError('Outputs within the software root must be under results/')
    if INSTALLED and any(target.is_relative_to(CODE_ROOT / n) for n in ('incfinder', 'ntv3_tsrf')):
        raise ValueError('Outputs must not be written into the installed package')
    if os.path.lexists(target):
        raise FileExistsError(f'Output directory already exists: {target}')
    return target


def has_seal(root: Path) -> bool:
    # A partial or broken seal must fail closed, never select the early-format reader.
    return any(os.path.lexists(member(root, name)) for name in (MANIFEST, SEAL))


def _early(root, version, expected, input_file):
    from .migration import verify_v1_results
    from .output_metadata import _read_legacy_v2_results

    if expected is not None:
        raise ValueError('An expected manifest SHA-256 requires a sealed result')
    for name in ('prediction.json', 'run_summary.json'):
        _facts(member(root, name), name, stored=True)
    summary = read_json(member(root, 'run_summary.json'))
    if not isinstance(summary, dict):
        raise ValueError('Invalid historical run summary')
    if summary.get('version') == '0.3.0':
        if version != 'v1':
            raise ValueError('Declare source_version="v1" (--source-version v1) for 0.3.0')
        context = verify_v1_results(root)
    else:
        summary, context = _read_legacy_v2_results(root)
    original = summary.get('input', {})
    if not isinstance(original, dict):
        raise ValueError('Invalid historical input identity')
    digest = original.get('sha256')
    missing = []
    if input_file is not None:
        if not digest:
            raise ValueError('No historical input digest is available for this binding')
        size, actual = _facts(artifact_path(input_file), 'input')
        if digest != actual or original.get('size_bytes', size) != size:
            raise ValueError('Historical input size or SHA-256 mismatch')
    elif digest:
        missing.append('input')
    return (
        summary,
        context,
        {
            'manifest_sha256': None,
            'external_references': ['input'] if digest else [],
            'external_roles': {'input': 'input'} if digest else {},
            'unverified_references': missing,
            'source_kind': 'migration' if summary.get('operation') else 'early',
            'source_version': summary['version'],
        },
    )


def _sealed(root, expected, input_file, read_external, reference_paths=None):
    from .artifact_manifest import _open_manifest

    if reference_paths is not None and not isinstance(reference_paths, dict):
        raise ValueError('Reference bindings must be a dictionary of external artifact IDs')
    bindings = {} if reference_paths is None else reference_paths.copy()
    if input_file is not None:
        manifest, expected = _open_manifest(root, expected)
        inputs = [
            e['artifact_id']
            for e in manifest['artifacts']
            if e['storage'] == 'reference' and e['role'] == 'input'
        ]
        if len(inputs) != 1:
            raise ValueError('This result has no replaceable external input reference')
        if inputs[0] in bindings:
            raise ValueError(
                'Supply the original input only once, via --input-file or --reference-map'
            )
        bindings[inputs[0]] = artifact_path(input_file)
    view = inspect_artifacts(
        root,
        expected_manifest_sha256=expected,
        reference_paths=bindings,
        read_references=read_external,
    )
    absent = [key for key, reason in view.missing.items() if reason != 'external_required']
    if view.summary is None or absent:
        raise ValueError(f'Missing internal artifacts: {absent}')
    # Only an unavailable external *input* can be waived. Supplied paths are always checked.
    references = {
        e['artifact_id']: e['role']
        for e in view.manifest['artifacts']
        if e['storage'] == 'reference'
    }
    missing = sorted(references.keys() - view.paths.keys())
    if read_external and any(references[key] != 'input' for key in missing):
        raise ValueError(f'Missing external dependencies other than the original input: {missing}')
    summary = view.summary
    context = verify_result_metadata(root, summary, read_json(member(root, 'prediction.json')))
    return (
        summary,
        context,
        {
            'manifest_sha256': view.digest,
            'external_references': sorted(references),
            'external_roles': references,
            'unverified_references': missing,
            'source_kind': view.manifest['kind'],
            'source_version': summary['version'],
        },
    )


def _read(
    directory,
    source_version,
    expected,
    *,
    input_file=None,
    read_external=False,
    reference_paths=None,
):
    root = artifact_path(directory)
    if source_version not in (None, 'v1', 'v2', 'v3', 'v4'):
        raise ValueError('Unknown source version')
    sealed = has_seal(root)
    if sealed:
        summary, context, evidence = _sealed(
            root, expected, input_file, read_external, reference_paths
        )
        if reference_paths:
            for key, path in reference_paths.items():
                if evidence['external_roles'][key] == 'input':
                    input_file = path
    else:
        if reference_paths is not None:
            raise ValueError('A reference map requires a sealed result')
        summary, context, evidence = _early(root, source_version, expected, input_file)
    schema = context['output_schema_version']
    if source_version and source_version != f'v{schema}':
        raise ValueError('Declared source version conflicts with the result')
    columns: tuple[str, ...] = ()
    weighted_files = WEIGHTED_RESULT_FILES[1:] if schema == 4 else WEIGHTED_RESULT_FILES
    if any(os.path.lexists(member(root, name)) for name in weighted_files) or summary.get(
        'weighted'
    ):
        from .weighted_aggregate import verify_weighted_layout

        if not sealed or not summary.get('weighted'):
            raise ValueError('Undeclared weighted result')
        columns = tuple(verify_weighted_layout(root))
    has_refs = bool(evidence['external_references'])
    external = 'not_recorded' if not sealed else 'not_required'
    if has_refs:
        external = 'unverified' if evidence['unverified_references'] else 'verified'
    receipt = {
        **evidence,
        'run_id': summary.get('run_id'),
        'execution_status': summary.get('execution_status'),
        'summary_sha256': sha256(member(root, 'run_summary.json')),
        'input_sha256': summary.get('input', {}).get('sha256'),
        'input_relocated': input_file is not None,
        'input_file_checked': str(artifact_path(input_file)) if input_file is not None else None,
        'output_schema_version': schema,
        'output_contract_sha256': context['output_contract_sha256'],
        'classification_policy_id': context['classification_policy_id'],
        'record_count': (
            summary['weighted']['counts']['record_count'] if columns else context['record_count']
        ),
        'prediction_row_count': context['record_count'],
        'prediction_row_unit': 'fragment' if columns else 'record',
        'weighted_columns': len(columns),
        'weighted_method': summary['weighted']['method'] if columns else None,
        'internal_files': 'verified',
        'external_source': external,
        'trusted_manifest_checked': expected is not None,
        'inference_performed': False,
    }
    if schema == 4:
        receipt['length_mode'] = summary['length_mode']
        receipt['sequence_results_fields'] = main_columns(context['label_order'])
    else:
        receipt['sequence_results_fields'] = review_columns(columns)
    return ResultSource(root, summary, context, receipt, columns)


def inspect_results(
    directory: str | Path,
    *,
    source_version: str | None = None,
    expected_manifest_sha256: str | None = None,
) -> dict:
    """Check internal evidence and describe its scope without opening external paths."""
    result = _read(directory, source_version, expected_manifest_sha256)
    # Inspection deliberately does not probe the original machine's external paths.
    pending = result.receipt['unverified_references']
    roles = result.receipt['external_roles']
    requirements = {
        'verify': pending,
        'report': [],
        'recompute': pending,
        'recompute_restricted': [key for key in pending if roles[key] != 'input'],
    }
    return {
        **result.receipt,
        'operations': ['verify', 'report', 'recompute'],
        'required_external_checks': requirements,
    }


def _checked(directory, source_version, expected, input_file, restricted, reference_paths=None):
    if type(restricted) is not bool:
        raise ValueError('restricted must be a boolean')
    result = _read(
        directory,
        source_version,
        expected,
        input_file=input_file,
        read_external=True,
        reference_paths=reference_paths,
    )
    missing = result.receipt['unverified_references']
    if restricted and not missing:
        raise ValueError(
            'Restricted mode requires an unavailable external input. Omit --restricted.'
        )
    if missing and not restricted:
        raise ValueError(
            f'External input unavailable: {missing}. Supply --input-file or explicitly '
            'choose --restricted for internal-only recomputation.'
        )
    return result


def verify_results(
    directory: str | Path,
    *,
    source_version: str | None = None,
    expected_manifest_sha256: str | None = None,
    input_file: str | Path | None = None,
    reference_paths: dict[str, str | Path] | None = None,
) -> dict:
    """Verify all available historical declarations, including recorded external inputs."""
    result = _checked(
        directory, source_version, expected_manifest_sha256, input_file, False, reference_paths
    )
    return {**result.receipt, 'status': 'PASS', 'scope': 'declared_files'}


def recompute_results(
    directory: str | Path,
    output: str | Path | None = None,
    *,
    source_version: str | None = None,
    expected_manifest_sha256: str | None = None,
    input_file: str | Path | None = None,
    reference_paths: dict[str, str | Path] | None = None,
    restricted: bool = False,
    weighted_only: bool = False,
) -> dict:
    """Compare historical decisions with saved evidence. Never invoke model inference."""
    from .output_metadata import verify_saved_decisions

    result = _checked(
        directory, source_version, expected_manifest_sha256, input_file, restricted, reference_paths
    )
    target = derived_target(result.root, output) if output is not None else None
    if result.columns:
        from .weighted_aggregate import _compare_saved

        # Both strict and restricted modes use the same comparison on checked inputs.
        comparison = _compare_saved(result.root)
    elif weighted_only:
        raise ValueError('weighted-recompute requires a weighted result')
    else:
        comparison = {'status': 'PASS', 'mismatches': []}
        if result.context['output_schema_version'] != 1:
            comparison['internal_counts'] = verify_saved_decisions(result.root, result.context)
        else:
            # verify_v1_results has already checked the original gate flags.
            comparison['counts'] = result.summary['prediction']['counts']
    check = _checked(
        directory, source_version, expected_manifest_sha256, input_file, restricted, reference_paths
    )
    if check.receipt != result.receipt:
        raise ValueError('Source changed during historical recomputation')
    receipt = {
        **result.receipt,
        **comparison,
        'scope': 'restricted' if restricted else 'historical',
        'recomputation': 'match' if comparison['status'] == 'PASS' else 'different',
    }
    if restricted:
        notices = read_json(ROOT / 'config/result_review.json')
        receipt.update(
            external_source='unverified',
            notice=notices['restricted']['zh-CN'],
            notice_en=notices['restricted']['en'],
        )
    if target is not None:
        with reserve_output(target, str(uuid4())), TemporaryDirectory(dir=target.parent) as tmp:
            staged = Path(tmp) / 'review'
            staged.mkdir()
            write_json(staged / 'recompute.json', receipt)
            publish_output(staged, target)
    return receipt
