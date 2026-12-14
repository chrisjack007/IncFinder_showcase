"""Portable XLSX exporter used by the software, independent of desktop tools."""
import argparse
from .result_layout import member, MAIN, logical
import csv
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path
from .common import environment, read_json, sha256, write_json
from .output_metadata import CSV_RESULT_FILES, WORKBOOK, _write_sidecars, verify_result_metadata

from .sequence_table import columns

MAX_SHEET_RECORDS = 1_048_575
SHEETS = ('Stage1', 'Stage2_probability', 'Inc_prediction', 'Inc_result')


NUMERIC = {'row_index', 'Length_bp', 'Stage1_Probability', 'Stage1_threshold', 'gate_pass',
               'Inc_unclassified', 'Inc_classified', 'predicted_label_count', 'length_bp',
               'fragment_count', 'scored_length_ratio', 'stage1_weighted'}


def _cell_value(name, value, labels):
    if value != 'NA' and (name in NUMERIC or name in labels or name.startswith('probability__')):
        return float(value) if '.' in value or 'e' in value.lower() else int(value)
    return value


def verify_sheet_columns(book, labels, source=None):
    from contextlib import ExitStack
    from math import isclose
    from .sequence_table import scoring_columns

    expected = [(MAIN, 'Sequence_results', columns(labels))]
    expected.extend((filename, title, fields) for title, (filename, fields)
                    in zip(SHEETS, scoring_columns(labels).items(), strict=True))
    names = iter(book.sheetnames)
    current = next(names, None)
    label_set = set(labels)
    for filename, title, fields in expected:
        if current != title:
            raise ValueError(f'Missing or reordered XLSX sheet: {title}')
        with ExitStack() as stack:
            reader = None
            if source is not None:
                stream = stack.enter_context(member(source, filename).open(encoding='utf-8-sig', newline=''))
                reader = csv.reader(stream)
                if next(reader, None) != fields:
                    raise ValueError(f'Unexpected report input columns: {filename}')
            part = 1
            while current == (title if part == 1 else f'{title}_{part}'):
                rows = book[current].values
                if tuple(fields) != next(rows, None):
                    raise ValueError(f'Unexpected XLSX columns: {current}')
                if reader is not None:
                    count = 0
                    for count, values in enumerate(rows, 1):
                        data = next(reader, None)
                        if data is None or len(data) != len(fields) or len(values) != len(fields):
                            raise ValueError(f'XLSX row count or width mismatch: {current} row {count}')
                        for key, raw, value in zip(fields, data, values, strict=True):
                            wanted = _cell_value(key, raw, label_set) if raw else None
                            if isinstance(wanted, float):
                                same = type(value) in (int, float) and isclose(value, wanted, rel_tol=1e-14)
                            else:
                                same = type(wanted) is type(value) and wanted == value
                            if not same:
                                raise ValueError(f'XLSX value mismatch: {current} row {count} field {key}')
                    if part > 1 and count == 0:
                        raise ValueError(f'Empty continuation sheet: {current}')
                current = next(names, None)
                part += 1
            if reader is not None and next(reader, None) is not None:
                raise ValueError(f'Missing XLSX rows: {title}')
    if current is not None:
        raise ValueError('Unexpected workbook sheet')


def export_workbook(source, destination=None, *, historical_copy=False):
    """Create report files only in fresh staging, including pre-publication migrations."""
    from .artifact_manifest import MANIFEST, SEAL

    source = Path(source)
    destination = (source if destination is None else Path(destination)).resolve()
    if source.resolve() in destination.parents:
        raise ValueError('Report staging must be outside the source result')
    for name in ('run_summary.json', MANIFEST, SEAL, 'report_receipt.json',
                 WORKBOOK, WORKBOOK + '.metadata.json', 'report_environment.json'):
        existing = destination / name if name == 'report_receipt.json' else member(destination, name)
        if os.path.lexists(existing):
            raise FileExistsError(f'Refusing to modify existing results: {existing}')
    versions = environment('report')
    from openpyxl import Workbook, load_workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    prediction = read_json(member(source, 'prediction.json'))
    tables = prediction['tables']
    if not isinstance(tables, dict) or set(tables) != set(CSV_RESULT_FILES):
        raise ValueError('Prediction must declare the four supported CSV tables')
    sheet_names = SHEETS
    workbook = Workbook(write_only=True)
    labels = set(prediction['label_order'])
    specs = []
    schema = prediction.get('output_schema_version', 1)
    if historical_copy and schema not in (1, 2, 3):
        raise ValueError('Historical workbook copies require a historical schema')
    if schema == 4:
        specs.append((MAIN, 'Sequence_results', columns(prediction['label_order'])))
    elif (source / MAIN).is_file():
        from .weighted_aggregate import verify_weighted_layout

        specs.append((MAIN, 'Sequence_results', verify_weighted_layout(source)))
    specs.extend((filename, title, tables[filename]) for filename, title in zip(CSV_RESULT_FILES, sheet_names))
    sheet_counts = {}
    sheet_fields = {}
    for filename, title, original_fields in specs:
        fields = [field for field in original_fields if historical_copy or field.casefold() != 'scientific_status']
        def new_sheet(part):
            sheet = workbook.create_sheet(title if part == 1 else f'{title}_{part}')
            sheet.freeze_panes = 'C2'
            for index, name in enumerate(fields, 1):
                wide = {'header', 'record_id', 'representative_id', 'Header', 'Result', 'predicted_labels', 'candidate_labels',
                        'incomplete_fragment_labels', 'fragment_support_reason',
                        'unscoreable_reason', 'failed_fragment_id'}
                sheet.column_dimensions[get_column_letter(index)].width = (
                    42 if name in wide else max(14, min(28, len(name) + 2))
                )
            cells = []
            for name in fields:
                cell = WriteOnlyCell(sheet, name)
                cell.font = Font(name='Calibri', bold=True, color='FFFFFF')
                cell.fill = PatternFill('solid', fgColor='244A64')
                cell.alignment = Alignment(wrap_text=True, vertical='center')
                cells.append(cell)
            sheet.append(cells)
            sheet.row_dimensions[1].height = 32
            sheet_fields[sheet.title] = tuple(fields)
            return sheet
        part, rows = 1, 0
        sheet = new_sheet(part)
        with (member(source, filename)).open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != original_fields:
                raise ValueError(f'Unexpected report input columns: {filename}')
            for row in reader:
                if None in row or None in row.values():
                    raise ValueError(f'Invalid row width in {filename}')
                if rows == MAX_SHEET_RECORDS:
                    sheet.auto_filter.ref = f'A1:{get_column_letter(len(fields))}{rows + 1}'
                    sheet_counts[sheet.title] = rows
                    part, rows = part + 1, 0
                    sheet = new_sheet(part)
                cells = []
                for name in fields:
                    value = _cell_value(name, row[name], labels)
                    cell = WriteOnlyCell(sheet, value)
                    if isinstance(value, str):
                        cell.data_type = 's'
                    elif name.startswith('probability__') or name == 'Stage1_Probability':
                        cell.number_format = '0.000000'
                    cells.append(cell)
                sheet.append(cells)
                rows += 1
        sheet.auto_filter.ref = f'A1:{get_column_letter(len(fields))}{rows + 1}'
        sheet_counts[sheet.title] = rows
    path = destination / WORKBOOK
    with path.open('xb') as stream:
        workbook.save(stream)
    check = load_workbook(path, read_only=True, data_only=False)
    try:
        if check.sheetnames != list(sheet_counts):
            raise ValueError('XLSX read-back sheet order mismatch')
        if schema == 4:
            verify_sheet_columns(check, prediction['label_order'], source)
        else:
            for sheet in check:
                rows = sheet.values
                if next(rows, None) != sheet_fields[sheet.title] or sum(1 for _ in rows) != sheet_counts[sheet.title]:
                    raise ValueError(f'XLSX read-back row count or columns mismatch: {sheet.title}')
    finally:
        check.close()
    with (destination / 'report_environment.json').open('x', encoding='utf-8') as stream:
        json.dump(versions, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def _early_report(source, target, source_version, expected):
    """Derive an early workbook only from a complete, verified historical table set."""
    from uuid import uuid4

    from .result_review import _read
    from .run_events import utc_now
    from .run_record import publish_output, reserve_output

    original = _read(source, source_version, expected)
    names = ('prediction.json', *CSV_RESULT_FILES)
    inputs = {name: sha256(member(source, name)) for name in names}
    with reserve_output(target, str(uuid4())), TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / 'report'
        staged.mkdir()
        export_workbook(source, staged)
        files = [WORKBOOK, 'report_environment.json']
        if _read(source, source_version, expected).receipt != original.receipt or any(
            sha256(member(source, name)) != digest for name, digest in inputs.items()
        ):
            raise ValueError('Historical result changed during report generation')
        receipt = {
            'schema_version': 1, 'kind': 'derived_xlsx_report', 'completed_utc': utc_now(),
            'source': original.receipt, 'inputs': inputs,
            'outputs': {name: sha256(staged / name) for name in files},
        }
        write_json(staged / 'report_receipt.json', receipt)
        publish_output(staged, target)
    return receipt


def rebuild_report(directory, destination, *, expected_manifest_sha256=None, source_version=None):
    """Publish a separate original-layout workbook, without migrating or predicting."""
    from .artifact_lifecycle import inspect_artifacts
    from .artifact_manifest import MANIFEST, SEAL, _facts, artifact_path
    from .result_review import derived_target, has_seal
    from .run_events import utc_now
    from .run_record import publish_output, reserve_output

    source = artifact_path(directory)
    target = derived_target(source, destination)
    if not has_seal(source):
        return _early_report(source, target, source_version, expected_manifest_sha256)

    view = inspect_artifacts(source, expected_manifest_sha256=expected_manifest_sha256, read_references=False)
    if view.summary is None or any(reason != 'retention' for reason in view.missing.values()):
        raise ValueError('Missing artifact required by the sealed report source')
    manifest, digest, summary = view.manifest, view.digest, view.summary
    journal = view.publication
    prediction = read_json(member(source, 'prediction.json'))
    identity = verify_result_metadata(source, summary, prediction)
    if source_version is not None and source_version != f"v{identity['output_schema_version']}":
        raise ValueError('Declared source version conflicts with the result')
    names = ('prediction.json', *CSV_RESULT_FILES)
    if summary.get('length_mode') == 'weighted':
        from .weighted_aggregate import verify_weighted_layout
        verify_weighted_layout(source)
    if summary.get('length_mode') == 'weighted' or identity['output_schema_version'] == 4:
        names = (*names, MAIN)
    source_entries = {logical(item['path']): item for item in manifest['artifacts'] if item['storage'] == 'retained'}
    seal_digest = sha256(member(source, SEAL))
    with reserve_output(target, manifest['run_id']), TemporaryDirectory(prefix='.incfinder-report-', dir=target.parent) as tmp:
        staged = Path(tmp) / 'report'
        staged.mkdir()
        export_workbook(source, staged)
        if identity['output_schema_version'] == 4:
            _write_sidecars(staged, identity, (WORKBOOK,))
        if sha256(member(source, MANIFEST)) != digest or sha256(member(source, SEAL)) != seal_digest:
            raise ValueError('Source artifact seal changed during report generation')
        for name in names:
            entry = source_entries[name]
            if _facts(member(source, name), name, stored=True) != (entry['size_bytes'], entry['sha256']):
                raise ValueError(f'Source artifact changed during report generation: {name}')
        files = [WORKBOOK, 'report_environment.json']
        if identity['output_schema_version'] == 4:
            files.append(WORKBOOK + '.metadata.json')
        receipt = {
            'schema_version': 1, 'kind': 'derived_xlsx_report', 'completed_utc': utc_now(),
            'source': {'run_id': manifest['run_id'], 'kind': manifest['kind'], 'manifest_sha256': digest,
                       'publication_event_bound': journal is not None,
                       'source_version': summary['version'],
                       'output_schema_version': identity['output_schema_version'],
                       'external_references_checked': False,
                       'inference_performed': False,
                       **({'run_manifest_sha256': manifest['source_manifest_sha256']}
                          if manifest['kind'] == 'archive' else {})},
            'inputs': {name: source_entries[name]['sha256'] for name in names},
            'outputs': {name: sha256(staged / name) for name in files},
            'relations': [{'type': 'wasDerivedFrom', 'generated_entity': WORKBOOK,
                           'used_entity': source_entries[name]['artifact_id']} for name in names],
        }
        write_json(staged / 'report_receipt.json', receipt)
        publish_output(staged, target)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    export_workbook(args.source, args.output)
