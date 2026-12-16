"""Offline acceptance only. The pin and target must come from outside the workspace."""
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def digest(path):
    with path.open('rb') as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
        return h.hexdigest()


def equal(label, expected, actual):
    if type(expected) is not type(actual) or actual != expected:
        raise ValueError(f'{label} mismatch. Expected {expected!r}, actual {actual!r}')


def regular(root, name):
    p = root / name
    if (not name or Path(name).is_absolute() or '..' in Path(name).parts
            or p.resolve() != p or not p.is_file()):
        raise ValueError(f'Expected a regular member, actual missing/link/unsafe path {p}')
    return p


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def inventory(root, expected):
    listing = regular(root, 'CANDIDATE.sha256')
    equal('Independent inventory SHA-256', expected, digest(listing))
    checked = {}
    for line in listing.read_text().splitlines():
        checksum, name = line.split('  ', 1)
        if name in checked or not re.fullmatch('[a-f0-9]{64}', checksum):
            raise ValueError(f'Invalid inventory member {name!r}')
        equal(name, checksum, digest(regular(root, name)))
        checked[name] = checksum
    return checked


def target_record(source, pin):
    if source.is_symlink() or not source.is_absolute() or source.resolve() != source:
        raise ValueError('Expected an absolute external handoff. Actual path is ambiguous.')
    data = source.read_bytes()
    equal('Target SHA-256', pin, hashlib.sha256(data).hexdigest())
    target = json.loads(data)
    equal('Handoff state', 'current', target['state'])
    equal('Signed', False, target['signed'])
    if not target['guide'] or not target['updated'] or not target['id']:
        raise ValueError('Incomplete handoff')
    now = datetime.now(timezone.utc)
    if not datetime.fromisoformat(target['updated']) <= now < datetime.fromisoformat(target['expires']):
        raise ValueError(f"Handoff outside validity. Expected {target['updated']} to "
                         f"{target['expires']}, actual {now.isoformat()}")
    for key in ('source_sha', 'archive', 'installed_conda_sha256', 'inventory',
                'output_contract_sha256', 'software_manifest_sha256', 'reference_sha256'):
        if not re.fullmatch(r'[a-f0-9]{40}' if key == 'source_sha' else r'[a-f0-9]{64}', target[key]):
            raise ValueError(f'Missing or invalid identity {key}')
    return target


def installed(root, t, checked, pkg):
    env = root / 'env'
    setup = load(regular(root, '.tutorial-install.json'))
    equal('Ready', t['version'], regular(root, '.tutorial-ready').read_text().strip())
    equal('Local launcher', checked[pkg + '/tutorial.sh'], digest(regular(root, 'tutorial.sh')))
    for key, expected in {
        'root': str(root), 'archive': t['archive'], 'launcher': checked[pkg + '/tutorial.sh'],
        'helper': checked[pkg + '/tutorial.py'], 'lock': t['lock'],
        'lock_sha256': checked[pkg + '/environments/' + t['lock']],
        'entry': digest(regular(root, 'env/bin/incfinder')),
    }.items():
        equal('Install record ' + key, expected, setup[key])
    packages = [load(p) for p in (env / 'conda-meta').glob('incfinder-*.json')]
    package, = [p for p in packages if p['name'] == 'incfinder']
    equal('Installed version', t['version'], package['version'])
    equal('Installed Conda SHA-256', t['installed_conda_sha256'], package['sha256'])
    # Do not trust the prompt, the name of the active environment, or a cached entry.
    return env


def display(target, root, phase, mode):
    if mode == 'quiet':
        return
    if mode == 'start' and phase == '0A':
        print('环境检查通过')
        print('服务器    ' + target['host'])
        print('软件版本  ' + target['version'] + ' · V' + str(target['output_schema_version']) + ' · 未签发')
        print('工作目录  ' + str(root))
        if (root / 'env').exists():
            print('下一步    已有安装，运行 source ./tutorial.sh 并核对 0B')
        else:
            flag = ' --py311' if '311' in target.get('lock', '') else ''
            print('下一步    首次安装，运行 bash release/incfinder-' + target['version'] + '/tutorial.sh setup --reuse' + flag)
        return
    if mode == 'active' and phase == '0B':
        print('已激活并核实本次程序。首次使用请运行 bash ./tutorial.sh check，重连可继续上次操作。')
        return
    equal('Display mode', 'details', mode)
    print(phase, 'PASS', target['id'], target['tag'], target['version'], 'unsigned',
          'V' + str(target['output_schema_version']))
    print('Expected = actual', root, target['source_sha'], target['archive'], target['installed_conda_sha256'])
    print('Guide', target['guide'], target['updated'], 'Continue with the current guide.')
    print('Inventory', target['inventory'], 'Expires', target['expires'])


def check(source, pin, phase, command, interpreter, mode='details'):
    t = target_record(source, pin)
    equal('Host', t['host'], socket.gethostname())
    root = Path.cwd()
    equal('Workspace (other locations may be historical)', t['root'], str(root))
    if source == root or root in source.parents:
        raise ValueError('Target must be independent of this workspace')
    if phase not in ('0A', '0B'):
        raise ValueError('Expected 0A or 0B')
    env = str(root / 'env')
    active = os.environ.get('CONDA_PREFIX', '')
    entry = env + '/bin/incfinder'
    if phase == '0B' or active == env:
        equal('Activated prefix', env, active)
        equal('Resolved incfinder', entry, command)
        equal('Resolved python', env + '/bin/python', interpreter)
        for name, sub in (('TUTORIAL_ROOT', root), ('RUN_DIR', root / 'run-records'), ('HOME', root)):
            equal(name, str(sub), os.environ.get('INCFINDER_' + name))
    else:
        if active not in ('', t['base']):
            raise ValueError(f'Expected base or {env}, actual prefix {active}')
        equal('Inactive workspace', '', os.environ.get('INCFINDER_TUTORIAL_ROOT', ''))
        equal('Inactive command', '', command)
        if interpreter and not (interpreter.startswith(t['base'] + '/bin/')
                                or interpreter.startswith('/usr/bin/')):
            raise ValueError(f'Expected system/base Python before activation, actual {interpreter}')
        if os.environ.get('VIRTUAL_ENV'):
            raise ValueError('Expected no active virtualenv. Open a new session.')
    checked = inventory(root, t['inventory'])
    pkg = 'release/incfinder-' + t['version']
    meta = 'release/unsigned-candidate.json'
    equal('Metadata present', True, meta in checked)
    equal('Competing release', False, os.path.lexists(root / 'release/release.json'))
    record = load(root / meta)
    for key in ('tag', 'version', 'archive', 'installed_conda_sha256', 'source_sha',
                'reference_sha256', 'signed'):
        equal(key, t[key], record[key])
    equal('Archive', t['archive'], checked[pkg + '-conda-linux-64.tar.gz'])
    equal('Target schema', 4, t['output_schema_version'])
    equal('Target contract', t['output_contract_sha256'], record['output_contract_sha256'])
    equal('Target software', t['software_manifest_sha256'], record['software_manifest_sha256'])
    equal('Package schema', t['output_schema_version'], record['output_schema_version'])
    inner = pkg + '/dist/channel/noarch/incfinder-' + t['version'] + '-py_0.conda'
    equal('Conda', t['installed_conda_sha256'], checked[inner])
    for name in ('tutorial.sh', 'tutorial.py', 'install.sh'):
        equal(name, True, pkg + '/' + name in checked)
    for name in ('env', 'run-records', 'inputs', 'output', 'tutorial.sh', '.tutorial-cache'):
        equal('Link ' + name, False, (root / name).is_symlink())
    if (root / 'env').exists():
        installed(root, t, checked, pkg)
    elif phase == '0B' or active == env:
        raise ValueError('Expected installed env/. Actual absent.')
    else:
        for name in ('tutorial.sh', '.tutorial-cache', '.tutorial-ready', '.tutorial-install.json',
                     'output', 'inputs', 'run-records'):
            equal('Fresh workspace ' + name, False, os.path.lexists(root / name))
    if phase == '0B':
        equal('PYTHONPATH', '', os.environ.get('PYTHONPATH', ''))
        info = json.loads(subprocess.check_output([entry, 'version', '--json'], timeout=60))
        for key in ('version', 'tag', 'source_sha', 'installed_conda_sha256',
                    'software_manifest_sha256', 'output_schema_version', 'output_contract_sha256'):
            equal(key, t[key], info[key])
        equal('Runtime archive', t['archive'], info['archive_sha256'])
        equal('Signature', 'unsigned', info['signature'])
        equal('Prefix', env, info['prefix'])
        equal('Entry', entry, info['command'])
        equal('Interpreter', Path(interpreter).resolve(), Path(info['python']).resolve())
        module = Path(info['module']).resolve()
        equal('Loaded module', True, Path(env) in module.parents and module.name == 'identity.py')
        equal('Model location', (root / 'cache-paths.txt').read_text().splitlines()[0],
              os.environ.get('INCFINDER_MODEL_DIR'))
        subprocess.run(['bash', 'tutorial.sh', 'verify-setup'], check=True, timeout=90)
        if mode == 'details':
            print('Resolved', entry, info['python'], module)
    display(t, root, phase, mode)


if __name__ == '__main__':
    try:
        check(Path(sys.argv[1]), *sys.argv[2:])
    except (OSError, ValueError, KeyError, IndexError, RuntimeError, TypeError,
            subprocess.SubprocessError) as error:
        print('STOP. 环境核验失败，以下是预期与实际情况。', error,
              '保留现有文件。请在指定主机重新连接 base，按当前指南从第 0 步开始。',
              file=sys.stderr)
        sys.exit(2)
