"""Bind result files to an explicit, supported output policy."""

import csv
from .sequence_table import reject_obsolete, verify_main
from .result_layout import MAIN, member, sidecar_for
import hashlib
import json
from pathlib import Path
import re

from . import __version__
from .common import ROOT, load_thresholds, read_json, sha256, write_json
from .model_lineage import validate_binding


POLICY_ID = 'external_unclassified_final21zero_v1'
LEGACY_POLICY_ID = 'legacy_v1_native_gate_flags'
CURRENT_SCHEMA_VERSION = 4
_CONTRACT_DIGESTS = {
    2: '945662b7820a743b0830a26766d04ddb18597a05731abda55f9cc0d1a9e615ce',
    3: '98f52168eb25771f6031363f38f84767f312718b84ec5eba9ead60992f3d1c33',
    4: '4fc45272e4d8aaca193fe36331480d412023c3e747ae7f7c917c49d9fcf029ef',
}
_V2_WRITERS = {'0.5.0rc2', *(f'0.5.0rc2.post{n}' for n in range(1, 21))}
_V3_WRITERS = {'0.5.0rc2.post21'}
_MIGRATION_WRITERS = {'0.4.0', __version__} | _V2_WRITERS | _V3_WRITERS
# The 0.3.0 release and 0.4.0 reference results contain a different CT table.
# Pin its ordered JSON values without making them available for new predictions.
_EARLY_CT_SHA256 = '56aeb617ebd46a606c6a6afc06a4ed2b763459fd841ba3898b2b6aa42ae5da5a'
_CONTRACT_FILES = {
    2: 'output_contract.v2.json',
    3: 'output_contract.v3.json',
    4: 'output_contract.json',
}
_CONTRACT_KEYS = ('output_schema_version', 'classification_policy_id', 'output_contract_sha256')
RESULT_FILES = (
    'layer1_decisions.csv',
    'layer2_probabilities.csv',
    'inc_label_predictions.csv',
    'inc_results.csv',
    'inc_predictions.xlsx',
    'probabilities.npz',
)
WORKBOOK = 'inc_predictions.xlsx'
INPUT_ANNOTATIONS = 'input_annotations.tsv'
WEIGHTED_RESULT_FILES = ('sequence_results.csv', 'fragment_scores.tsv', 'aggregation.json')
CORE_RESULT_FILES = tuple(name for name in RESULT_FILES if name != WORKBOOK)
CSV_RESULT_FILES = tuple(name for name in CORE_RESULT_FILES if name.endswith('.csv'))
OUTPUT_FORMATS = ('csv', 'npz', 'xlsx')
REPORT_STATES = frozenset({'not_requested', 'succeeded', 'failed', 'interrupted'})
SOURCE_VERSIONS = {'v1': 1, 'v2': 2, 'v3': 3, 'v4': 4}
_NPZ_ADDITIONS = {
    'external_unclassified': 'bool (N,)',
    'external_classified': 'bool (N,)',
    'internal_status': 'Unicode (N,); no object arrays',
}
_SUPPORTED_OUTPUT_FIELDS = {
    'classification_policy_id': POLICY_ID,
    'external_unclassified': 'all 21 final Inc calls are zero',
    'external_classified': 'at least one final Inc call is one',
    'external_display_label': 'Inc Unclassified',
    'final_status_values': ['Inc_unclassified', 'Inc_classified'],
    'internal_status_values': ['Unclassified', 'Inc_no_call', 'Inc_called'],
    'gate_operator': '>=',
    'label_operator': '>=',
    'rejected_stage2_probabilities': 'NaN in NPZ; NA in CSV/XLSX',
    'external_unclassified_continuous_score': None,
    'prediction_is_ground_truth': False,
}


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate output contract fields')
    return result


def _invalid_constant(value):
    raise ValueError(f'Invalid JSON value: {value}')


def load_output_contract(version=CURRENT_SCHEMA_VERSION):
    """Read the current contract or the exact historical V2 resource once."""
    if type(version) is not int or version not in _CONTRACT_FILES:
        raise ValueError(f'Unsupported output contract schema version: {version!r}')
    filename = _CONTRACT_FILES[version]
    try:
        payload = (ROOT / 'config' / filename).read_bytes()
        contract = json.loads(
            payload.decode('utf-8'),
            object_pairs_hook=_unique_fields,
            parse_constant=_invalid_constant,
        )
    except (OSError, ValueError) as exc:
        raise ValueError(f'Cannot read output contract: {exc}') from exc
    if not isinstance(contract, dict):
        raise ValueError('Output contract must be a JSON object')
    schema = contract.get('schema_version')
    if type(schema) is not int or schema != version:
        raise ValueError(f'Unsupported output contract schema version: {schema!r}')
    digest = hashlib.sha256(payload).hexdigest()
    if version < 4 and digest != _CONTRACT_DIGESTS[version]:
        raise ValueError('Unsupported historical output contract SHA-256')
    expected_fields = dict(_SUPPORTED_OUTPUT_FIELDS, npz_additions=_NPZ_ADDITIONS)
    if version >= 3:
        expected_fields.update(
            internal_status_values=[*_SUPPORTED_OUTPUT_FIELDS['internal_status_values'], 'failed'],
            npz_additions={
                **_NPZ_ADDITIONS,
                'external_unclassified': 'bool (N,) or float32 (N,) on partial failure',
                'external_classified': 'bool (N,) or float32 (N,) on partial failure',
            },
        )
        if not isinstance(contract.get('decision_arrays'), dict) or set(
            contract['decision_arrays']
        ) != {'normal', 'partial_failure'}:
            raise ValueError('Missing or inconsistent output contract field: decision_arrays')
    for name, expected in expected_fields.items():
        if (
            name not in contract
            or type(contract[name]) is not type(expected)
            or contract[name] != expected
        ):
            raise ValueError(f'Missing or inconsistent output contract field: {name}')
    definitions = contract.get('internal_status_definitions')
    if not isinstance(definitions, dict) or definitions.keys() != set(
        contract['internal_status_values']
    ):
        raise ValueError(
            'Missing or inconsistent output contract field: internal_status_definitions'
        )
    descriptions = dict(
        definitions,
        stage1_pred_scope=contract.get('stage1_pred_scope'),
        invalid_or_missing_prediction=contract.get('invalid_or_missing_prediction'),
    )
    for name, value in descriptions.items():
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f'Missing or invalid output contract description: {name}')
    if digest != _CONTRACT_DIGESTS[version]:
        raise ValueError('Unsupported output contract SHA-256')
    return {
        'output_schema_version': version,
        'classification_policy_id': contract['classification_policy_id'],
        'output_contract_sha256': digest,
    }


def _declared_version(source_version):
    if source_version is not None and (
        not isinstance(source_version, str) or source_version not in SOURCE_VERSIONS
    ):
        raise ValueError('source_version must be v1, v2, v3 or v4')
    return SOURCE_VERSIONS.get(source_version)


def _validate_context(prediction, version, *, output_contract=None, early=None):
    """Check only the declared policy and frozen label/threshold identities."""
    if not isinstance(prediction, dict):
        raise ValueError('Result policy metadata must be a JSON object')
    if type(version) is not int or version not in SOURCE_VERSIONS.values():
        raise ValueError('Unsupported output schema version')
    contract = read_json(ROOT / 'config/contract.json')
    mode = prediction.get('threshold_mode')
    if mode not in ('ct', 'u05', 'custom') or (mode == 'custom' and version != 4):
        raise ValueError('Missing or invalid threshold_mode; it cannot be inferred')
    thresholds = prediction.get('stage2_thresholds')
    gate_threshold = 0.5
    if mode != 'custom' and 'threshold_policy' in prediction:
        raise ValueError('Unexpected threshold overrides for a preset')
    if mode == 'custom':
        from .thresholds import validate

        policy = validate(prediction.get('threshold_policy'))
        gate_threshold = policy['stage1_threshold']
        valid_thresholds = thresholds == policy['stage2_thresholds']
    elif mode == 'u05':
        valid_thresholds = thresholds == [0.5] * 21
    else:
        # V2 spans both tables. A detached sidecar may identify either exact table.
        if version != 2:
            early = version == 1
        valid_thresholds = early is not True and thresholds == load_thresholds(contract)
        if early is not False and not valid_thresholds:
            encoded = json.dumps(thresholds, separators=(',', ':')).encode('ascii')
            valid_thresholds = hashlib.sha256(encoded).hexdigest() == _EARLY_CT_SHA256
    if (
        prediction.get('label_order') != contract['labels']
        or prediction.get('stage1_threshold') != gate_threshold
        or not valid_thresholds
    ):
        raise ValueError('Result labels or thresholds do not match the frozen contract')
    count = prediction.get('record_count')
    if type(count) is not int or count <= 0:
        raise ValueError('record_count must be a positive integer')
    historical = {}
    if version == 4:
        reject_obsolete(prediction)
    else:
        status = prediction.get('scientific_status')
        if status not in ('UNVERIFIED', 'NOT_ESTABLISHED', 'RESEARCH_PREVIEW', 'FROZEN_REFERENCE'):
            raise ValueError('Missing or invalid scientific status')
        historical['scientific_status'] = status
    schema = prediction.get('output_schema_version', 1)
    if type(schema) is not int or schema != version:
        raise ValueError('Explicit source version conflicts with the result schema')
    if version in _CONTRACT_FILES:
        if output_contract is None:
            output_contract = load_output_contract(version)
        if (
            not isinstance(output_contract, dict)
            or type(output_contract.get('output_schema_version')) is not int
            or output_contract.get('output_schema_version') != version
            or output_contract.get('classification_policy_id') != POLICY_ID
            or output_contract.get('output_contract_sha256') != _CONTRACT_DIGESTS[version]
        ):
            raise ValueError('Conflicting output contract identity')
        identity = {key: output_contract[key] for key in _CONTRACT_KEYS}
        if prediction.get('classification_policy_id') != identity['classification_policy_id']:
            raise ValueError('Unsupported or inconsistent classification policy')
        if prediction.get('output_contract_sha256') != identity['output_contract_sha256']:
            raise ValueError('Missing or unsupported output contract SHA-256')
    elif version == 1:
        if (
            prediction.get('classification_policy_id') not in (None, LEGACY_POLICY_ID)
            or prediction.get('output_contract_sha256') is not None
        ):
            raise ValueError('V1 source declaration conflicts with a newer output policy')
        identity = {
            'output_schema_version': version,
            'classification_policy_id': LEGACY_POLICY_ID,
            'output_contract_sha256': None,
        }
    else:
        raise ValueError(f'Unsupported output schema version: {version!r}')
    if 'failed_rows' in prediction:
        rows = prediction['failed_rows']
        if (
            version not in _CONTRACT_FILES
            or not isinstance(rows, list)
            or not rows
            or len(rows) >= count
            or any(type(i) is not int or not 0 <= i < count for i in rows)
            or rows != sorted(set(rows))
        ):
            raise ValueError('Invalid recovery row indices')
        identity = dict(identity, failed_rows=rows)
    if 'failed_count' in prediction and (
        type(prediction['failed_count']) is not int
        or prediction['failed_count'] != len(identity.get('failed_rows', ()))
    ):
        raise ValueError('Recovery failure count conflicts with failed_rows')
    return {
        **identity,
        'threshold_mode': mode,
        'stage1_threshold': gate_threshold,
        **({'threshold_policy': prediction['threshold_policy']} if mode == 'custom' else {}),
        'stage2_thresholds': thresholds,
        'label_order': contract['labels'],
        'record_count': count,
        **historical,
    }


def _validate_current_context(metadata, output_contract=None):
    version = metadata.get('output_schema_version') if isinstance(metadata, dict) else None
    if type(version) is not int or version not in _CONTRACT_FILES:
        raise ValueError('Unsupported output schema; migrate V1 with migrate_v1_results first')
    _validate_context(metadata, version, output_contract=output_contract)


def require_supported_policy(metadata):
    """Validate V2/V3 policy metadata. V1 retains its own native gate semantics."""
    _validate_current_context(metadata)
    return metadata


def _check_structure(path, metadata):
    """Recognize version-bearing fields without claiming full numerical QC."""
    version = metadata['output_schema_version']
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream)
            fields = next(reader, [])
            if not fields or len(fields) != len(set(fields)):
                raise ValueError('Missing or duplicated CSV columns')
            if version == 4:
                from .sequence_table import scoring_columns

                if fields != scoring_columns(metadata['label_order']).get(path.name):
                    raise ValueError('Unexpected CSV columns or order')
            count = 0
            mode_column = fields.index('threshold_mode') if 'threshold_mode' in fields else None
            for row in reader:
                if len(row) != len(fields):
                    raise ValueError('CSV row does not match its declared columns')
                if mode_column is not None and row[mode_column] != metadata['threshold_mode']:
                    raise ValueError('CSV threshold mode conflicts with its metadata')
                count += 1
            if count != metadata['record_count']:
                raise ValueError('CSV record count conflicts with its metadata')
        if {'Inc_unclassified', 'Inc_classified'}.issubset(fields) or 'final_status' in fields:
            trace = {'gate_pass', 'internal_status'}
            if (version in _CONTRACT_FILES and not trace.issubset(fields)) or (
                version == 1 and trace & set(fields)
            ):
                raise ValueError('CSV fields conflict with the declared output version')
    elif path.suffix.lower() == '.npz':
        _check_npz(path, metadata, version)
    elif path.suffix.lower() == '.xlsx':
        from openpyxl import load_workbook

        with path.open('rb') as stream:
            workbook = load_workbook(stream, read_only=True, data_only=False)
            try:
                if version == 4:
                    from .report import verify_sheet_columns

                    source = (
                        path.parent
                        if (path.parent / MAIN).is_file() and (path.parent / 'details').is_dir()
                        else None
                    )
                    verify_sheet_columns(workbook, metadata['label_order'], source)
                for name in ('Inc_prediction', 'Inc_result'):
                    if name not in workbook.sheetnames:
                        raise ValueError('Missing version-bearing XLSX sheets')
                    fields = set(next(workbook[name].values, ()))
                    trace = {'gate_pass', 'internal_status'}
                    if (version in _CONTRACT_FILES and not trace.issubset(fields)) or (
                        version == 1 and trace & fields
                    ):
                        raise ValueError('XLSX fields conflict with the declared output version')
            finally:
                workbook.close()
    else:
        raise ValueError('Result metadata supports CSV, XLSX and NPZ files')


def _check_npz(path, metadata, version):
    from math import prod
    from zipfile import BadZipFile, ZipFile

    import numpy as np

    native = {'stage1', 'stage2', 'gate', 'labels'}
    added = _NPZ_ADDITIONS.keys()
    expected = native | added if version in _CONTRACT_FILES else native
    count = metadata['record_count']
    shapes = {'stage1': (count,), 'stage2': (count, 21), 'gate': (count,), 'labels': (count, 21)}
    dtypes = {'stage1': 'float32', 'stage2': 'float32', 'gate': 'bool', 'labels': 'uint8'}
    if version in _CONTRACT_FILES:
        shapes.update({name: (count,) for name in added})
        dtypes.update(external_unclassified='bool', external_classified='bool')
    if 'failed_rows' in metadata:
        for key in ('gate', 'labels', 'external_unclassified', 'external_classified'):
            dtypes[key] = 'float32'
    try:
        with ZipFile(path) as archive:
            members = archive.namelist()
            if set(members) != {name + '.npy' for name in expected} or len(members) != len(
                expected
            ):
                raise ValueError('NPZ arrays conflict with the declared output version')
            for name in expected:
                info = archive.getinfo(name + '.npy')
                with archive.open(info) as stream:
                    magic = np.lib.format.read_magic(stream)
                    if magic == (1, 0):
                        shape, _, dtype = np.lib.format.read_array_header_1_0(stream)
                    elif magic in ((2, 0), (3, 0)):
                        # The required plain dtypes have ASCII headers in either version.
                        shape, _, dtype = np.lib.format.read_array_header_2_0(stream)
                    else:
                        raise ValueError('Unsupported NPY header in a result array')
                    if dtype.hasobject:
                        raise ValueError('Result arrays must not contain Python objects')
                    if name == 'internal_status' and dtype.kind != 'U':
                        raise ValueError('NPZ internal states must be Unicode strings')
                    if shape != shapes[name] or (
                        name in dtypes and dtype != np.dtype(dtypes[name])
                    ):
                        raise ValueError('NPZ shape or dtype conflicts with its output metadata')
                    if info.file_size != stream.tell() + prod(shape) * dtype.itemsize:
                        raise ValueError('NPZ array byte count disagrees with its header')
            if archive.testzip() is not None:
                raise ValueError('Corrupted NPZ member')
        if 'failed_rows' in metadata:
            _check_partial_arrays(path, metadata)
    except (BadZipFile, EOFError) as exc:
        raise ValueError('Invalid NPZ container') from exc


def _check_partial_arrays(path, metadata):
    """Reject invented calls or missing masks in a partial recovery, including valid rows."""
    import numpy as np
    from .classify import block_decisions

    failed = np.zeros(metadata['record_count'], dtype=bool)
    failed[metadata['failed_rows']] = True
    with np.load(path, allow_pickle=False) as archive:
        first, second = archive['stage1'], archive['stage2']
        if not np.isnan(second[failed]).all() or not np.all(
            np.isnan(first[failed])
            | (
                (first[failed].astype('float64') >= metadata['stage1_threshold'])
                & (first[failed] <= 1)
            )
        ):
            raise ValueError('Invalid failed fragment probabilities')
        for key, actual in block_decisions(
            first, second, metadata['stage2_thresholds'], failed, metadata['stage1_threshold']
        ).items():
            if not np.array_equal(archive[key], actual, equal_nan=key != 'internal_status'):
                raise ValueError(f'Inconsistent recovered decision array: {key}')


def _validate_sidecar(path, metadata, declared, *, output_contract=None):
    if (
        not isinstance(metadata, dict)
        or type(metadata.get('metadata_schema_version')) is not int
        or metadata['metadata_schema_version'] != 1
    ):
        raise ValueError('Unsupported metadata schema version')
    version = metadata.get('output_schema_version')
    if declared is not None and version != declared:
        raise ValueError('Explicit source version conflicts with existing metadata')
    _validate_current_context(metadata, output_contract)
    if 'model_lineage' in metadata:
        validate_binding(metadata['model_lineage'])
    if metadata.get('result_file') != path.name:
        raise ValueError('Metadata belongs to a different result file')
    digest = metadata.get('result_sha256')
    if (
        not isinstance(digest, str)
        or not re.fullmatch('[0-9a-f]{64}', digest)
        or digest != sha256(path)
    ):
        raise ValueError('Result SHA-256 does not match its metadata')
    _check_structure(path, metadata)
    return dict(metadata, metadata_source='sidecar')


def load_output_metadata(result_path, *, source_version=None):
    """Validate a file and its sidecar, or an explicitly declared legacy context.

    A sidecar travels with its result: ``name.csv.metadata.json``. Without it,
    an explicit version and matching prediction/run-summary JSON are required.
    V1 has no separate output contract: its returned identity is caller-declared
    and require_supported_policy rejects it until it has been migrated.
    Raises ValueError for incompatible, incomplete or conflicting identities.
    This is a version/integrity guard, not a replacement for numerical QC.
    """
    declared = _declared_version(source_version)
    path = Path(result_path).expanduser().resolve()
    if not path.is_file():
        raise ValueError(f'Result file does not exist: {path}')
    sidecar = sidecar_for(path)
    if sidecar.exists():
        return _validate_sidecar(path, read_json(sidecar), declared)
    if declared is None:
        raise ValueError("Missing output metadata; explicitly declare source_version='v1' or 'v2'")
    if declared >= 3:
        raise ValueError(
            f'Missing mandatory V{declared} sidecar for source_version={source_version!r}'
        )
    prediction_path, summary_path = (
        path.parent / 'prediction.json',
        path.parent / 'run_summary.json',
    )
    if not prediction_path.is_file() or not summary_path.is_file():
        raise ValueError(
            'Declared legacy files require prediction.json and run_summary.json; do not guess their identities'
        )
    prediction, summary = read_json(prediction_path), read_json(summary_path)
    if not isinstance(summary, dict) or not isinstance(summary.get('outputs'), dict):
        raise ValueError('The source run summary must contain an output hash mapping')
    from .migration import _check_legacy_layout

    _check_legacy_layout(path.parent, summary)
    identity = _validate_context(prediction, declared, early=True)
    if declared == 2 and summary.get('version') != '0.4.0':
        raise ValueError('Missing sidecar for an unsupported software version')
    if summary.get('prediction') != prediction or summary['outputs'].get(
        'prediction.json'
    ) != sha256(prediction_path):
        raise ValueError('The prediction conflicts with its source run summary')
    if sidecar.name in summary['outputs'] or sidecar.is_symlink():
        raise ValueError('Missing declared output metadata sidecar')
    if summary.get('contract_sha256') != sha256(ROOT / 'config/contract.json'):
        raise ValueError('Missing or inconsistent source scientific contract SHA-256')
    if declared == 1:
        if (
            summary.get('version') != '0.3.0'
            or type(summary.get('output_schema_version', 1)) is not int
            or summary.get('output_schema_version', 1) != 1
            or summary.get('output_contract_sha256') is not None
            or summary.get('classification_policy_id') not in (None, LEGACY_POLICY_ID)
        ):
            raise ValueError('The result summary conflicts with the declared V1 source')
    else:
        for name in _CONTRACT_KEYS:
            if (
                type(summary.get(name)) is not type(identity[name])
                or summary[name] != identity[name]
            ):
                raise ValueError('The result summary conflicts with the declared V2 source')
    expected = summary.get('outputs', {}).get(path.name)
    actual = sha256(path)
    if not expected or actual != expected:
        raise ValueError('The declared result does not match its source run-summary SHA-256')
    _check_structure(path, identity)
    return dict(
        identity,
        metadata_schema_version=1,
        result_file=path.name,
        result_sha256=actual,
        metadata_source='user_declared',
        source_version=source_version,
    )


def _write_sidecars(directory, identity, files):
    pending = []
    for name in files:
        path = member(directory, name)
        if not path.is_file():
            raise ValueError(f'Missing required result file: {name}')
        metadata = dict(
            identity, metadata_schema_version=1, result_file=name, result_sha256=sha256(path)
        )
        sidecar = sidecar_for(path)
        if sidecar.exists() and read_json(sidecar) != metadata:
            raise ValueError(f'Conflicting existing result metadata: {sidecar.name}')
        _check_structure(path, metadata)
        pending.append((sidecar, metadata))
    for sidecar, metadata in pending:
        write_json(sidecar, metadata)
    for sidecar, metadata in pending:
        _validate_sidecar(
            member(directory, metadata['result_file']),
            read_json(sidecar),
            identity['output_schema_version'],
            output_contract=identity,
        )
    return [name + '.metadata.json' for name in files]


def parse_output_formats(value):
    """Normalize the two supported delivery choices independently of the output schema."""
    if isinstance(value, str):
        value = value.split(',')
    if not isinstance(value, (list, tuple)) or not all(isinstance(name, str) for name in value):
        raise ValueError('output_formats must be csv,npz or csv,npz,xlsx')
    names = [name.strip() for name in value]
    if len(names) != len(set(names)) or set(names) not in (
        set(OUTPUT_FORMATS),
        set(OUTPUT_FORMATS[:2]),
    ):
        raise ValueError('output_formats must be csv,npz or csv,npz,xlsx')
    return tuple(name for name in OUTPUT_FORMATS if name in names)


def result_inventory(files):
    return {*files, *(name + '.metadata.json' for name in files), 'prediction.json'}


def write_input_annotations(directory, identities, validated_length_bp):
    """Annotate the original rows in input order using the validated length range."""
    lower, upper = validated_length_bp
    path = member(directory, INPUT_ANNOTATIONS)
    path.parent.mkdir(exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(('row_index', 'sequence_sha256', 'length_bp', 'length_domain'))
        for row in identities:
            length = row['length_bp']
            domain = 'in_domain' if lower <= length <= upper else 'out_of_domain'
            writer.writerow((row['row_index'], row['sequence_sha256'], length, domain))


def delivery_details(formats, report_status, outputs):
    digest = hashlib.sha256()
    for name in sorted(result_inventory(CORE_RESULT_FILES)):
        value = outputs.get(name)
        if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{64}', value):
            raise ValueError(f'Missing computation artifact identity: {name}')
        digest.update(f'{name} {value}\n'.encode('ascii'))
    produced = OUTPUT_FORMATS if report_status == 'succeeded' else OUTPUT_FORMATS[:2]
    return {
        'requested_formats': list(formats),
        'produced_formats': list(produced),
        'report_status': report_status,
        'computation_sha256': digest.hexdigest(),
    }


def delivered_result_files(summary):
    if 'delivery' not in summary:
        return RESULT_FILES
    delivery = summary['delivery']
    if not isinstance(delivery, dict):
        raise ValueError('Invalid result delivery declaration')
    formats = parse_output_formats(delivery.get('requested_formats'))
    status = delivery.get('report_status')
    if (
        not isinstance(status, str)
        or status not in REPORT_STATES
        or ('xlsx' in formats) == (status == 'not_requested')
        or delivery != delivery_details(formats, status, summary['outputs'])
    ):
        raise ValueError('Invalid result delivery declaration')
    return RESULT_FILES if status == 'succeeded' else CORE_RESULT_FILES


def required_result_files(summary):
    """Artifacts that must exist for the declared delivery, including weighted tables."""
    files = result_inventory(delivered_result_files(summary))
    if summary.get('output_schema_version') == 4:
        files.add(MAIN)
    if summary.get('length_mode') == 'weighted':
        files |= set(WEIGHTED_RESULT_FILES)
    return files


def verify_result_metadata(directory, summary, prediction):
    version = summary.get('output_schema_version')
    if type(version) is not int or version not in _CONTRACT_FILES:
        raise ValueError('Unsupported published result schema')
    software = summary.get('version')
    migrated = summary.get('operation') == 'v1_to_v2_output_migration'
    early = version == 2 and (software == '0.4.0' or migrated)
    if summary.get('software') != 'NT_V3_650M_TSRF_SW' or not isinstance(software, str):
        raise ValueError('Missing or unsupported result software identity')
    if early:
        from .migration import _check_legacy_layout

        _check_legacy_layout(directory, summary)
        if migrated and software not in _MIGRATION_WRITERS:
            raise ValueError('Unsupported migration source identity')
    elif (
        software
        not in {2: _V2_WRITERS, 3: _V3_WRITERS, 4: {__version__, '0.5.0rc2.post21'}}[version]
        or 'operation' in summary
    ):
        raise ValueError('Software version conflicts with the result schema')
    context = _validate_context(prediction, version, early=early)
    if version == 4:
        reject_obsolete(summary)
        from .sequence_table import scoring_columns

        if prediction.get('tables') != scoring_columns(context['label_order']):
            raise ValueError('Unexpected V4 prediction tables')
        verify_main(directory, summary, context)
    keys = _CONTRACT_KEYS
    if (
        summary.get('prediction') != prediction
        or prediction.get('status') != 'PASS'
        or any(summary.get(key) != context[key] for key in keys)
        or summary.get('contract_sha256') != sha256(ROOT / 'config/contract.json')
    ):
        raise ValueError('Published result and prediction contract disagree')
    lineage = summary.get('model_lineage')
    if 'model_lineage' in summary:
        validate_binding(lineage)
        if (
            lineage['run_id'] != summary['run_id']
            or lineage['input_sha256'] != summary['input']['sha256']
        ):
            raise ValueError('Model lineage belongs to a different prediction run or input')
    for name in delivered_result_files(summary):
        sidecar = load_output_metadata(member(directory, name), source_version=f'v{version}')
        if sidecar.get('failed_rows') != context.get('failed_rows'):
            raise ValueError(f'Inconsistent failure indices in metadata: {name}')
        if sidecar.get('model_lineage') != lineage or any(
            sidecar.get(key) != value for key, value in context.items()
        ):
            raise ValueError(f'Result metadata conflicts with the prediction context: {name}')
    return context


def verify_saved_decisions(directory, context):
    """Recheck V2–V4 decisions using saved arrays and CSVs after source verification."""
    import numpy as np
    from .lineage_evidence import _verify_rows

    root = Path(directory)
    prediction = read_json(member(root, 'prediction.json'))
    _validate_current_context(context)
    identity = _validate_context(prediction, context['output_schema_version'])
    if any(context.get(k) != v for k, v in identity.items()) or (
        context.get('failed_rows') != identity.get('failed_rows')
    ):
        raise ValueError('Prediction and verified decision context disagree')
    records = []
    with member(root, 'layer1_decisions.csv').open(encoding='utf-8-sig', newline='') as stream:
        for row in csv.DictReader(stream):
            if not row.get('Header') or not row.get('Length_bp') or int(row['Length_bp']) <= 0:
                raise ValueError('Invalid identity in saved Stage1 table')
            records.append({'header': row['Header'], 'length_bp': int(row['Length_bp'])})
    if len(records) != identity['record_count']:
        raise ValueError('Saved Stage1 row count disagrees with the verified context')
    path = member(root, 'probabilities.npz')
    _check_npz(path, identity, identity['output_schema_version'])
    with np.load(path, allow_pickle=False) as arrays:
        return _verify_rows(root, records, arrays, identity, prediction)


def _migration_input(summary):
    """Keep the recorded V1 input identity without copying machine-specific paths."""
    original = summary.get('input', {})
    if not isinstance(original, dict):
        raise ValueError('Invalid historical input identity')
    if 'sha256' not in original:
        return None
    digest = original['sha256']
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError('Invalid historical input SHA-256')
    identity = {'sha256': digest}
    if 'size_bytes' in original:
        size = original['size_bytes']
        if type(size) is not int or size < 0:
            raise ValueError('Invalid historical input size')
        identity['size_bytes'] = size
    return identity


def _verify_migration_source(root, summary, context):
    """Check the retained V1 snapshot and the unchanged native arrays in its V2 derivative."""
    import numpy as np
    from .migration import _input_files, verify_v1_results

    if (
        summary.get('operation') != 'v1_to_v2_output_migration'
        or summary.get('version') not in _MIGRATION_WRITERS
        or summary.get('source_version') != '0.3.0'
        or summary.get('inference_performed') is not False
        or summary.get('raw_original') != '00_raw_original'
        or summary.get('source_manifest') != 'migration_source_manifest.json'
    ):
        raise ValueError('Unsupported migration source identity')
    source = root / '00_raw_original'
    manifest = read_json(root / 'migration_source_manifest.json')
    expected = [{'path': name, **entry} for name, entry in sorted(_input_files(source).items())]
    if (
        not isinstance(manifest, dict)
        or manifest.get('schema') != 1
        or manifest.get('source_version') != 'v1'
        or manifest.get('files') != expected
    ):
        raise ValueError('V1 source snapshot conflicts with the migration manifest')
    original = verify_v1_results(source)
    identity = _migration_input(read_json(source / 'run_summary.json'))
    if 'input' in summary and _migration_input(summary) != identity:
        raise ValueError('Migration input identity conflicts with the V1 snapshot')
    if any(original[k] != context.get(k) for k in original if k not in _CONTRACT_KEYS):
        raise ValueError('Migration changed the original V1 context')
    if summary.get('source_scientific_status') != original['scientific_status'] or any(
        sha256(root / name) != sha256(source / name) for name in CSV_RESULT_FILES[:2]
    ):
        raise ValueError('Migration changed native V1 records')
    with (
        np.load(source / 'probabilities.npz', allow_pickle=False) as raw,
        np.load(root / 'probabilities.npz', allow_pickle=False) as migrated,
    ):
        if any(not np.array_equal(raw[k], migrated[k], equal_nan=True) for k in raw.files):
            raise ValueError('Migration changed native V1 arrays')
    return identity


def verify_legacy_v2_results(source_dir):
    """Verify a pre-manifest 0.4.0 prediction or an explicit V1 to V2 migration."""
    return _read_legacy_v2_results(source_dir)[1]


def _read_legacy_v2_results(source_dir):
    """Read the verified summary and context, including older migrations without input."""
    from .migration import _check_legacy_layout, _input_files, _unlinked_path, _validate_workbook
    from .sequence_table import scoring_columns

    root = _unlinked_path(source_dir)
    before = _input_files(root)
    if not {'run_summary.json', 'prediction.json'}.issubset(before):
        raise ValueError('Missing early V2 run summary or prediction')
    summary = read_json(root / 'run_summary.json')
    prediction = read_json(root / 'prediction.json')
    _check_legacy_layout(root, summary)
    migrated = 'operation' in summary
    if not isinstance(prediction, dict):
        raise ValueError('Malformed early V2 prediction')
    if (
        summary.get('output_schema_version') != 2
        or summary.get('execution_status') != 'PASS'
        or summary.get('status') not in ('PASS', 'RESEARCH_PREVIEW')
        or summary.get('scientific_equivalence') not in ('FROZEN_REFERENCE', 'NOT_ESTABLISHED')
        or (not migrated and summary.get('version') != '0.4.0')
        or (
            not migrated
            and any(
                k in summary
                for k in (
                    'source_version',
                    'source_manifest',
                    'raw_original',
                    'source_scientific_status',
                )
            )
        )
        or migrated != (root / '00_raw_original').exists()
        or migrated != (root / 'migration_source_manifest.json').exists()
        or 'failed_rows' in prediction
    ):
        raise ValueError('Unsupported early V2 source identity')
    required = result_inventory(RESULT_FILES)
    if migrated:
        required.add('migration_source_manifest.json')
    outputs = summary.get('outputs')
    if not isinstance(outputs, dict) or not required.issubset(outputs):
        raise ValueError('Incomplete early V2 result inventory')
    for name, digest in outputs.items():
        if '/' in name or name not in before or before[name]['sha256'] != digest:
            raise ValueError(f'Early V2 result SHA-256 mismatch: {name}')
    context = verify_result_metadata(root, summary, prediction)
    verify_saved_decisions(root, context)
    legacy_columns = {
        name: [*fields, 'Scientific_status']
        for name, fields in scoring_columns(context['label_order']).items()
    }
    _validate_workbook(root, legacy_columns, context['label_order'])
    if migrated:
        identity = _verify_migration_source(root, summary, context)
        if identity is not None:
            # Older writers omitted this field. Restore it only in memory.
            summary['input'] = identity
    if _input_files(root) != before:
        raise ValueError('Early V2 result changed during verification')
    return summary, context


def write_output_metadata(directory, *, output_contract=None, formats=OUTPUT_FORMATS, lineage=None):
    """Write and read back the sidecars for the declared result files."""
    directory = Path(directory)
    output_contract = load_output_contract() if output_contract is None else output_contract
    identity = _validate_context(
        read_json(member(directory, 'prediction.json')),
        output_contract['output_schema_version'],
        output_contract=output_contract,
    )
    if lineage is not None:
        identity['model_lineage'] = validate_binding(lineage)
    files = RESULT_FILES if 'xlsx' in parse_output_formats(formats) else CORE_RESULT_FILES
    return _write_sidecars(directory, identity, files)
