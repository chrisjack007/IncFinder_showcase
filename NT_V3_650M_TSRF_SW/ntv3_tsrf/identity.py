"""Read-only software identity and provenance for the command-line interface."""
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .common import INSTALLED, ROOT, read_json, sha256
from .output_metadata import load_output_contract
from .result_choice import build_identity
from .result_layout import member


def _valid(value, length=64):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{%d}' % length, value) is not None


def _distribution(package):
    # A local association is useful for orientation. It cannot verify a signature.
    base = Path(sys.prefix).parent
    release = base / 'release'
    name = 'incfinder-' + __version__
    meta = [p for p in (release / 'unsigned-candidate.json', release / 'release.json')
            if p.is_file()]
    if len(meta) != 1 or not _valid(package):
        return {}
    try:
        record = read_json(meta[0])
        archive = release / (name + '-conda-linux-64.tar.gz')
        inner = release / name / 'dist/channel/noarch' / (name + '-py_0.conda')
        if (record['version'] != __version__ or record['installed_conda_sha256'] != package
                or sha256(inner) != package or not _valid(record['source_sha'], 40)):
            return {}
        digest = sha256(archive)
        if meta[0].name == 'unsigned-candidate.json':
            if record['signed'] is not False or record['archive'] != digest:
                return {}
            state = 'unsigned'
        else:
            if f'{digest}  {archive.name}' not in (release / 'SHA256SUMS').read_text().splitlines():
                return {}
            state = 'unverified'
        return {'tag': record['tag'], 'source_sha': record['source_sha'],
                'archive_sha256': digest, 'signature': state, 'metadata': str(meta[0])}
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def current():
    identity = build_identity()
    contract = load_output_contract()
    return {
        'version': __version__, 'command': str(Path(sys.argv[0]).resolve()),
        'python': sys.executable, 'prefix': sys.prefix, 'module': str(Path(__file__).resolve()),
        'payload': str(ROOT), 'kind': 'installed' if INSTALLED else 'source',
        'software_manifest_sha256': identity['manifest'],
        'installed_conda_sha256': identity.get('conda'),
        'output_schema_version': contract['output_schema_version'],
        'output_contract_sha256': contract['output_contract_sha256'],
        'tag': None, 'source_sha': None, 'archive_sha256': None,
        'signature': 'unknown', 'metadata': None, **_distribution(identity.get('conda')),
    }


def describe(values):
    return '\n'.join(f'{key}: {value if value is not None else "unknown"}'
                     for key, value in values.items())


def origin(summary, path):
    lineage = summary.get('model_lineage')
    lineage = lineage if isinstance(lineage, dict) else {}
    installation = lineage.get('installation')
    installation = installation if isinstance(installation, dict) else {}
    original = installation.get('sha256') if installation.get('kind') == 'conda' else None
    info = {k: summary.get(k) for k in ('version', 'run_id', 'started_utc', 'completed_utc',
                                        'output_schema_version', 'output_contract_sha256')}
    info.update(directory=str(Path(path).resolve()), original_directory=summary.get('output_directory'),
                software_manifest_sha256=lineage.get('software_manifest_sha256'),
                installed_conda_sha256=original, original_seconds=None)
    try:
        start, stop = [datetime.fromisoformat(info[k]) for k in ('started_utc', 'completed_utc')]
        if stop >= start:
            info['original_seconds'] = round((stop - start).total_seconds(), 3)
    except (TypeError, ValueError):
        pass
    return info


def compare(active, saved):
    def match(keys):
        present = [key for key in keys if active.get(key) is not None and saved.get(key) is not None]
        if any(active[key] != saved[key] for key in present):
            return False
        if len(present) == len(keys) and all(_valid(saved[k]) for k in keys if k.endswith('sha256')):
            return True
        return None

    software = match(['version', 'software_manifest_sha256', 'installed_conda_sha256'])
    schema = match(['output_schema_version', 'output_contract_sha256'])
    return {'same_build': software, 'same_format': schema,
            'history': 'different' if False in (software, schema) else
                       'unknown' if None in (software, schema) else 'same build, saved run',
            'reuse': 'not evaluated', 'acceptance': 'requires independent target'}


def provenance(path, receipt, expected=None):
    # Use only the result inspected by the caller, never an external path from a run.
    summary_path = member(path, 'run_summary.json')
    if summary_path.is_symlink() or not summary_path.is_file():
        raise ValueError('Missing result summary')
    digest = sha256(summary_path)
    if receipt.get('summary_sha256') and receipt['summary_sha256'] != digest:
        raise ValueError('Result summary changed')
    active = current()
    saved = origin(read_json(summary_path), path)
    if sha256(summary_path) != digest or (receipt.get('run_id') and
                                          saved['run_id'] != receipt['run_id']):
        raise ValueError('Result identity changed')
    return {'current_software': active, 'result_origin': saved,
            'verification': {**compare(active, saved), 'summary_sha256': digest,
                             'internal_files': receipt.get('internal_files', 'operation scope'),
                             'external_source': receipt.get('external_source', 'not evaluated'),
                             'expected_manifest_sha256': expected,
                             'manifest_sha256': receipt.get('manifest_sha256', expected)}}


def show_history(folder, report, seconds, batch=False):
    active = current()
    saved = origin(report, folder)
    if batch:
        # The batch seal binds the current build. Individual times belong to the children.
        saved.update(batch_id=report['batch_id'], version=active['version'],
                     installed_conda_sha256=active['installed_conda_sha256'],
                     software_manifest_sha256=active['software_manifest_sha256'])
    print('Operation UTC:', datetime.now(timezone.utc).isoformat(), file=sys.stderr)
    print('Current software:', active['version'], 'V' + str(active['output_schema_version']),
          active['installed_conda_sha256']
          or active['software_manifest_sha256'], file=sys.stderr)
    print('Result origin:', saved.get('batch_id') or saved.get('run_id'), saved.get('version'),
          saved.get('started_utc') or 'batch', file=sys.stderr)
    print(f'Verification: initial check {seconds:.3f} s. Saved run, no new prediction yet.',
          file=sys.stderr)
