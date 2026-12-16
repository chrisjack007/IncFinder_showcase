"""Build small, relocatable distributions; all intermediate files use system temp."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parents[1]
USER_TOOLS = ('prepare_inc_fragments.py', 'aggregate_inc_scores.py', 'verify_gpu_example.py', 'weighted_batch.py')
with (ROOT / 'pyproject.toml').open('rb') as project_file:
    VERSION = tomllib.load(project_file)['project']['version']
EXCLUDED = {'.git', '.github', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', '.cache', 'dist', 'build', 'results',
            'AGENTS.md', 'projectprocess.md', 'model_assets', 'archive', '.env'}
PUBLIC_DOCS = {'docs/usage.md', 'docs/scientific_validation.md', 'docs/output_policy.md', 'docs/run_events_v1.md',
               'docs/MODEL_CARD.en.md', 'docs/MODEL_CARD.zh-CN.md',
               'docs/per_class_metrics.tsv', 'docs/holdout_metrics.json'}


sys.path.insert(0, str(ROOT))
try:
    from ntv3_tsrf import encoder_source
    from ntv3_tsrf.model_lineage import POINTER, identity as file_identity, validate_pointer
finally:
    sys.path.remove(str(ROOT))


def _object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise ValueError('Duplicate JSON object keys in release evidence')
    return value


def _json_object(payload):
    value = json.loads(payload.decode('utf-8'), object_pairs_hook=_object)
    if not isinstance(value, dict):
        raise ValueError('Expected a JSON object')
    return value


def json_object(path):
    return _json_object(path.read_bytes())


def _wheel_lineage(wheel, source_manifest):
    expected = [row for row in json_object(source_manifest)['files'] if row['path'] == POINTER]
    if not expected:
        return None
    with zipfile.ZipFile(wheel) as archive:
        name = 'ntv3_tsrf/_resources/' + POINTER
        entries = [entry for entry in archive.infolist() if entry.filename == name]
        if len(entries) != 1 or len(expected) != 1 or entries[0].file_size > 10_000_000:
            raise ValueError('Expected one model lineage pointer in the wheel and the source manifest')
        payload = archive.read(entries[0])
        facts = {'size_bytes': len(payload), 'sha256': hashlib.sha256(payload).hexdigest()}
        if facts != file_identity(expected[0]):
            raise ValueError('Wheel model lineage differs from the source identity')
        pointer = validate_pointer(_json_object(payload))
        assets = _json_object(archive.read('ntv3_tsrf/_resources/config/assets.json'))['files']
        asset_facts = {row['path']: file_identity(row) for row in assets}
        if len(asset_facts) != len(assets) or any(asset_facts.get(name) != row for name, row in pointer['assets'].items()):
            raise ValueError('Wheel model lineage is bound to different assets')
        return payload


def excluded_sources():
    return encoder_source.distribution_paths(ROOT, VERSION)


def members():
    external = excluded_sources()
    for path in sorted(ROOT.rglob('*')):
        relative = path.relative_to(ROOT)
        if relative.as_posix() == 'config/model_sources.json' and (ROOT / 'config/model_delivery.json').is_file():
            continue
        if relative.as_posix() in external:
            continue
        if relative.parts[0] == 'docs' and relative.as_posix() not in PUBLIC_DOCS:
            continue
        if path.is_file() and not any(p in EXCLUDED or p.endswith('.egg-info') for p in relative.parts) and path.suffix != '.pyc':
            yield path


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def refresh_manifest():
    assets = {x['path']: x for x in json.loads((ROOT / 'config/assets.json').read_text(encoding='utf-8'))['files']}
    # A source checkout deliberately omits weights. Keep their frozen identities
    # so check/predict can validate a separately supplied complete model folder.
    rows = {name: {key: entry[key] for key in ('path', 'size_bytes', 'sha256')}
            for name, entry in assets.items()}
    external = excluded_sources()
    if external - assets.keys():
        raise RuntimeError('Incomplete candidate inventory for the upstream NTv3 sources')
    for name in external:
        rows[name]['delivery'] = encoder_source.DELIVERY
        source = ROOT / name
        if source.exists() and (source.stat().st_size != assets[name]['size_bytes'] or digest(source) != assets[name]['sha256']):
            raise RuntimeError('Upstream NTv3 source differs from its signed identity: ' + name)
    for name in assets:
        external_weight = name.startswith('models/') and Path(name).suffix in {'.joblib', '.safetensors'}
        if not (ROOT / name).is_file() and not external_weight and name not in external:
            raise RuntimeError(f'Missing immutable asset: {name}')
    for path in members():
        name = path.relative_to(ROOT).as_posix()
        if name == 'package_manifest.json':
            continue
        size = path.stat().st_size
        if name in assets and size != assets[name]['size_bytes']:
            raise RuntimeError(f'Frozen asset size changed: {name}')
        actual_hash = digest(path)
        if name in assets and actual_hash != assets[name]['sha256']:
            raise RuntimeError(f'Frozen asset SHA-256 changed: {name}')
        rows[name] = {'path': name, 'size_bytes': size,
                      'sha256': actual_hash}
    (ROOT / 'package_manifest.json').write_text(json.dumps({'schema': 1, 'files': [rows[name] for name in sorted(rows)]}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')


def verify_conda_build(channel, temporary):
    """Read the newly built Conda package's name, build string and target contract."""
    from conda_package_handling.api import extract

    expected = channel / 'noarch' / f'incfinder-{VERSION}-py_0.conda'
    candidates = sorted(expected.parent.glob(f'incfinder-{VERSION}-*.conda'))
    if candidates != [expected]:
        raise ValueError(f'Expected {expected.name}, found {[p.name for p in candidates]}')
    metadata_dir = temporary / 'conda-metadata'
    extract(str(expected), dest_dir=str(metadata_dir), components='info')
    record = json.loads((metadata_dir / 'info/index.json').read_bytes())
    if (record['name'], record['version'], record['build'], record['build_number'],
        record['subdir'], record['noarch']) != ('incfinder', VERSION, 'py_0', 0, 'noarch', 'python'):
        raise ValueError(f'Conda package metadata differs from the installer contract: {expected.name}')
    if '__linux' not in record['depends']:
        raise ValueError('Missing Linux runtime constraint in the Conda package')


def check_bundle_links(paths):
    """Check inline Markdown file links against the installer inventory, including rendered guides."""
    for name, path in paths.items():
        if not name.endswith('.md'):
            continue
        fenced = False
        for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
            if line.lstrip().startswith('```'):
                fenced = not fenced
                continue
            if fenced:
                continue
            for href in re.findall(r'\[[^\]]*\]\(([^)]+)\)', line):
                url = urlsplit(href.strip('<>'))
                if url.scheme or url.netloc or not url.path:
                    continue
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), unquote(url.path)))
                if target not in paths:
                    raise ValueError(f'{name}:{number}: missing installer link target: {href}')


def conda_archive(dist):
    """Package the exact noarch build, its local channel, Linux lock and user examples."""
    artifact = f'incfinder-{VERSION}-py_0.conda'
    package = dist / 'channel/noarch' / artifact
    indexed = json.loads((package.parent / 'repodata.json').read_text(encoding='utf-8'))
    if indexed.get('packages.conda', {}).get(artifact, {}).get('sha256') != digest(package):
        raise ValueError(f'Local channel does not index the exact {artifact}')
    repository = ROOT.parent
    subprocess.run([sys.executable, '-B', str(repository / 'distribution/pages.py'), '--check'],
                   cwd=repository, check=True)
    release = json_object(repository / 'distribution/native_release.json')
    if release['engine_version'] != VERSION:
        raise ValueError('Engine and native release versions differ')
    guide = 'docs/guides/' + release['tag']
    sys.path.insert(0, str(repository / 'distribution'))
    try:
        from pages import NATIVE_DOCS
    finally:
        sys.path.pop(0)
    docs = [f'{guide}/{name}' for files in NATIVE_DOCS.values() for name in files]
    docs.extend(f'{guide}/configs/thresholds_{label}.json' for label in ('stage1', 'IncC', '001'))
    paths = {name: repository / name for name in
             ('README.md', 'README.zh-CN.md', *docs, f'{guide}/README.md', f'{guide}/README.zh-CN.md',
              f'{guide}/cli.md', f'{guide}/prepare-release.sh', f'{guide}/run-batches.sh', f'{guide}/examples/own-reads.fastq',
              f'{guide}/examples/batch/01_mixed.fasta', f'{guide}/examples/batch/02_all_short.fa')}
    # The tutorial runs from the unpacked installer, including before Conda exists in the workspace.
    for name in ('tutorial.sh', 'tutorial.py'):
        paths[name] = repository / guide / name
    for example in ('01_mixed.fasta', '02_lengths.fasta', 'batch-demo/fasta/01_sample.fasta',
                    'batch-demo/fasta/02_all_short.fa', 'batch-demo/fastq/01_sample.fastq',
                    'batch-demo/fastq/02 all short.fq.gz'):
        name = f'{guide}/examples/tutorial/{example}'
        paths[name] = repository / name
    # The immutable small teaching files come from the retained, checked V4 release.
    for name in list(paths):
        if name.startswith(guide + '/examples/'):
            paths[name] = repository / name.replace(guide, 'docs/guides/v0.5.0rc2-linux.20')
    paths['docs/sequence-splitting.md'] = repository / 'docs/sequence-splitting.md'
    paths.update({name: ROOT / name for name in
             ('LICENSE', 'models/ntv3/MODEL-LICENSE.md',
              'install.sh', 'environments/linux-64.lock', 'environments/linux-64-py311.lock',
              'config/research_index.json', 'config/runtime.json',
              'docs/usage.md', 'docs/output_policy.md', 'docs/run_events_v1.md',
              'docs/MODEL_CARD.en.md', 'docs/MODEL_CARD.zh-CN.md')})
    for name in ('config/output_contract.json', 'config/output_contract.v2.json', 'config/output_contract.v3.json', 'config/result_review.json'):
        paths[name] = ROOT / name
    for name in ('config/contract.json', 'config/thresholds.tsv'):
        if (ROOT / name).is_file():
            paths[name] = ROOT / name
    for path in sorted((ROOT / 'examples').rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            paths[path.relative_to(ROOT).as_posix()] = path
    paths['dist/channel/noarch/' + artifact] = package
    for subdir in ('noarch', 'linux-64'):
        channel = dist / 'channel' / subdir
        paths[f'dist/channel/{subdir}/repodata.json'] = channel / 'repodata.json'
    for name in USER_TOOLS:
        tool = repository / 'distribution' / name
        paths[f'share/incfinder-launcher/tools/{name}'] = tool
    prefix = f'incfinder-{VERSION}'
    with tempfile.TemporaryDirectory() as readme_dir:
        if release.get('homepage_tag', release['tag']) != release['tag']:
            # Keep the bundle's root links on its own tag while the site serves an earlier release.
            sys.path.insert(0, str(repository / 'distribution'))
            try:
                from pages import LANGUAGES, guide as render_home
            finally:
                sys.path.remove(str(repository / 'distribution'))
            for language, filename in LANGUAGES.items():
                path = Path(readme_dir) / filename
                path.write_bytes(render_home(language).encode('utf-8'))
                paths[filename] = path
        check_bundle_links(paths)
        with (dist / (prefix + '-conda-linux-64.tar.gz')).open('wb') as raw, \
                gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode='w') as archive:
                for name, path in sorted(paths.items()):
                    info = tarfile.TarInfo(prefix + '/' + name)
                    info.size = path.stat().st_size
                    info.mode = 0o755 if name.endswith('.sh') else 0o644
                    with path.open('rb') as stream:
                        archive.addfile(info, stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    for flag in ('wheel-only', 'conda-only', 'archives-only', 'refresh-manifest'):
        mode.add_argument('--' + flag, action='store_true')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'dist',
                        help='Build destination (default: dist/ under the engine)')
    parser.add_argument('--build-channel', default='conda-forge',
                        help='Conda channel for the locked builder dependencies')
    args = parser.parse_args()
    refresh_manifest()
    if args.refresh_manifest:
        return
    dist = args.output_dir.resolve()
    if dist != ROOT / 'dist' and dist.is_relative_to(ROOT):
        parser.error('Choose dist/ or a directory outside the source tree')
    dist.mkdir(parents=True, exist_ok=True)
    if not args.archives_only:
        with tempfile.TemporaryDirectory(prefix='incfinder-build-') as temporary:
            temporary = Path(temporary)
            source = temporary / 'source'
            for path in members():
                if path.stat().st_size > 10_000_000:
                    raise ValueError('Unexpected large software file: ' + str(path))
                target = source / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
            if not args.conda_only:
                subprocess.run([sys.executable, '-m', 'pip', 'wheel', '--no-deps', '--no-build-isolation',
                                '--wheel-dir', str(dist / 'wheels'), str(source)], check=True,
                               env={'SOURCE_DATE_EPOCH': '315532800', **os.environ})
                wheel = dist / 'wheels' / f'incfinder_ntv3_tsrf-{VERSION}-py3-none-any.whl'
                _wheel_lineage(wheel, source / 'package_manifest.json')
            if not args.wheel_only:
                channel = dist / 'channel'
                tools_dir = source / 'packaging/conda/tools'
                tools_dir.mkdir()
                for name in USER_TOOLS:
                    shutil.copyfile(ROOT.parent / 'distribution' / name, tools_dir / name)
                subprocess.run([sys.executable, '-m', 'conda', 'build', str(source / 'packaging/conda'),
                                '--croot', str(temporary / 'conda-build'), '--output-folder', str(channel),
                                '--no-anaconda-upload', '--override-channels', '-c', args.build_channel, '--python', '3.12'],
                               check=True)
                asset = channel / 'noarch' / f'incfinder-{VERSION}-py_0.conda'
                epoch = os.environ.get('SOURCE_DATE_EPOCH', '315532800')
                normalizer = Path(__file__).with_name('build_conda.py')
                subprocess.run([sys.executable, '-B', str(normalizer), str(asset),
                                '--version', VERSION, '--epoch', epoch], check=True)
                verify_conda_build(channel, temporary)
                (channel / 'linux-64').mkdir(parents=True, exist_ok=True)
                subprocess.run([sys.executable, '-m', 'conda_index', str(channel), '--subdir', 'linux-64',
                                '--subdir', 'noarch'], check=True)
                record = json_object(channel / 'noarch/repodata.json')['packages.conda'][asset.name]
                if record['sha256'] != digest(asset) or record['size'] != asset.stat().st_size:
                    raise ValueError('Conda channel index differs from the normalized package')
    if not args.wheel_only and not args.conda_only:
        conda_archive(dist)
    outputs = [path for pattern in ('*.tar.gz', 'wheels/*.whl', 'channel/noarch/*.conda')
               for path in sorted(dist.glob(pattern))]
    checksums = [f'{digest(p)}  {p.relative_to(dist).as_posix()}' for p in outputs]
    (dist / 'SHA256SUMS').write_text('\n'.join(checksums) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
