"""Replace a proven standalone publication only at the final commit point."""
import os
import stat
import sys
from pathlib import Path

from .artifact_manifest import artifact_path, verify_published_artifacts
from .common import sha256
from .prediction_inputs import workspace
from .resources import protect_output
from .result_choice import verify_run
from .run_record import (
    _output_reservation, _owns_output, atomic_rename, computation_staging, load_run_record,
)


def _inventory(root):
    files, directories = {}, set()
    for path in root.rglob('*'):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            directories.add(path)
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            files[path] = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
        else:
            raise ValueError('Linked or special file in output. Original retained.')
    allowed = {root / 'details/05_report', root / 'details/06_logs'}
    for path in files:
        for parent in path.parents:
            if parent == root:
                break
            allowed.add(parent)
    if directories - allowed:
        raise ValueError('Unexpected directory. Original retained.')
    return files, directories


def count_files(root):
    return sum(stat.S_ISREG(item.lstat().st_mode) for item in root.rglob('*'))


def _guard(folder, source):
    if (folder == workspace() / 'output' or folder == Path.cwd() / 'output'
            or folder.name == 'output' or folder == source.parent
            or source.is_relative_to(folder) or folder == Path.home() or folder == Path.cwd()
            or folder.is_relative_to(workspace() / 'run-records')
            or folder.is_relative_to(workspace() / 'inputs')):
        raise ValueError('Protected path. Choose a separate single-run output directory.')
    for ancestor in (folder, *folder.parents):
        if any(os.path.lexists(ancestor / marker) for marker in ('runs.tsv', 'batch_summary.json')):
            raise ValueError('Batch roots and all descendants are protected. Use a new location.')


def _evidence(folder, source):
    _guard(folder, source)
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid():
        raise ValueError('Replacement requires an owned directory')
    digest = sha256(source)
    summary, manifest = verify_run(folder, input_digest=digest)
    run_id = summary['run_id']
    record = load_run_record(run_id)
    params = record['parameters']
    if (summary.get('run_scope') != 'standalone'
            or params.get('run_scope', {}).get('value') != 'standalone'
            or record.get('entry_point') != 'cli'):
        raise ValueError('Standalone origin not proven. Batch and historical runs are protected.')
    files, _ = _inventory(folder)
    inventory = verify_published_artifacts(folder, run_id=run_id, manifest_sha256=manifest)
    expected = {item['path'] for item in inventory['artifacts'] if item['storage'] == 'retained'}
    expected.update({'details/07_provenance/artifact_manifest.json',
                     'details/07_provenance/artifact_manifest.sha256'})
    if {f.relative_to(folder).as_posix() for f in files} != expected:
        raise ValueError('Unexpected files. Original retained.')
    return {
        'run_id': run_id, 'manifest_sha256': manifest, 'count': len(files),
        'input_sha256': digest, 'old_input': params['input']['value'],
        'new_input': str(source), 'output': str(folder),
        'device': info.st_dev, 'inode': info.st_ino,
    }


def inspect_target(options):
    folder = artifact_path(options['output'])
    source = artifact_path(options['input'])
    if not source.is_file():
        raise ValueError('--forceoutput requires one input file')
    _guard(folder, source)
    protect_output(folder, options.get('model_dir'))
    if os.path.lexists(_output_reservation(folder)):
        raise ValueError('Active or unfinished output reservation. Original retained.')
    if not os.path.lexists(folder):
        return None
    return _evidence(folder, source)


def verify_target(folder, source, evidence, run_id):
    if (artifact_path(folder) != folder or not _owns_output(_output_reservation(folder), run_id)
            or _evidence(folder, artifact_path(source)) != evidence):
        raise ValueError('Output or reservation changed. Original retained.')


def exchange(staging, output, source, evidence, run_id, manifest_sha256):
    """Use the existing reservation. Never remove a tree by a user-supplied path."""
    if staging != computation_staging(output, run_id) or staging.parent != output.parent:
        raise ValueError('Unexpected replacement staging path')
    new = verify_published_artifacts(staging, run_id=run_id, manifest_sha256=manifest_sha256)
    inputs = [a['sha256'] for a in new['artifacts'] if a['role'] == 'input']
    if inputs != [evidence['input_sha256']]:
        raise ValueError('New computation used different input bytes')
    files, dirs = _inventory(output)
    verify_target(output, source, evidence, run_id)
    atomic_rename(staging, output, exchange=True)
    # RENAME_EXCHANGE is the publication boundary. A crash cannot expose a partial Run.
    try:
        old = staging.lstat()
        if (old.st_dev, old.st_ino) != (evidence['device'], evidence['inode']):
            raise ValueError('Output changed at publication')
        verify_published_artifacts(staging, run_id=evidence['run_id'],
                                   manifest_sha256=evidence['manifest_sha256'])
        now, _ = _inventory(staging)
        if {output / f.relative_to(staging): v for f, v in now.items()} != files:
            raise ValueError('Unexpected change to original output')
    except BaseException:
        atomic_rename(staging, output, exchange=True)
        raise
    # Remove only the verified, displaced files, never unrecognized content.
    try:
        for path, original in files.items():
            item = staging / path.relative_to(output)
            info = item.lstat()
            if (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) != original:
                raise OSError('Displaced file changed')
            item.unlink()
        for path in sorted(dirs, key=lambda d: len(d.parts), reverse=True):
            (staging / path.relative_to(output)).rmdir()
        staging.rmdir()
    except OSError as exc:
        print(f'New run published. Retained displaced files in {staging}: {exc}', file=sys.stderr)
