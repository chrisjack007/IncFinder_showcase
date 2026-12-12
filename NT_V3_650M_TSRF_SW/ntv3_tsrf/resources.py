"""Locate immutable package resources and explicitly configured external models."""

from importlib.resources import files
import json
import os
from pathlib import Path
import stat
import sys

CODE_ROOT = Path(__file__).resolve().parents[1]
PACKAGED_ROOT = Path(str(files('ntv3_tsrf').joinpath('_resources')))
INSTALLED = PACKAGED_ROOT.is_dir()
ROOT = PACKAGED_ROOT if INSTALLED else CODE_ROOT


def path_is_link(path):
    """Recognize a symlink without dereferencing it."""
    try:
        info = path.lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    return stat.S_ISLNK(info.st_mode)


def checked_child(base, relative):
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError(
            f'Resource paths must be relative and remain within their directory: {relative}'
        )
    base = Path(base)
    path = base / relative
    for current in (path, *path.parents):
        if current.is_symlink() or (hasattr(current, 'is_junction') and current.is_junction()):
            raise ValueError(f'Resource paths must not contain links: {current}')
    if not path.resolve().is_relative_to(base.resolve()):
        raise ValueError(f'Resource path escapes its directory: {relative}')
    return path


def binding_path():
    return Path(sys.prefix) / 'share/incfinder/model-location.json'


def configured_models(explicit=None, base=None):
    """Fail at an invalid higher-priority location; never silently fall back."""
    if explicit is not None:
        value, source = explicit, 'argument'
    elif 'INCFINDER_MODEL_DIR' in os.environ:
        value, source = os.environ['INCFINDER_MODEL_DIR'], 'INCFINDER_MODEL_DIR'
    elif binding_path().is_file():
        binding = json.loads(binding_path().read_text(encoding='utf-8'))
        if binding.get('schema') != 1 or not Path(binding['model_dir']).is_absolute():
            raise ValueError(
                'Invalid environment model binding; rerun install.sh or specify --model-dir'
            )
        value, source = binding['model_dir'], 'environment_binding'
    elif not INSTALLED:
        value, source = CODE_ROOT / 'models', 'software_directory'
    else:
        return None
    if not str(value).strip():
        raise ValueError('model directory must not be empty')
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = (Path.cwd() if base is None else Path(base)) / path
    return path, source


def protect_output(output, model_dir=None, base=None):
    """Check output boundaries before a skip, batch index, or worker can write anything."""
    destination = output.resolve()
    if destination.is_relative_to(ROOT) and not destination.is_relative_to(ROOT / 'results'):
        raise ValueError('Outputs within the software root must be under results/')
    if INSTALLED and any(
        destination.is_relative_to(CODE_ROOT / name) for name in ('incfinder', 'ntv3_tsrf')
    ):
        raise ValueError('Outputs must not be written into the installed package')
    selected = configured_models(model_dir, base)
    if selected and destination.is_relative_to(selected[0].resolve()):
        raise ValueError('Outputs must not be written into the model directory')


def model_location(explicit=None, base=None):
    selected = configured_models(explicit, base)
    if selected is None:
        raise ValueError('Models are not configured; specify --model-dir or INCFINDER_MODEL_DIR')
    path, source = selected
    checked_child(path, '.')
    path = path.resolve()
    if not path.is_dir() or not all((path / name).is_dir() for name in ('ntv3', 'rf')):
        raise ValueError(f'model directory must contain ntv3/ and rf/: {path}')
    return {'path': str(path), 'source': source}


def model_root(explicit=None, base=None):
    return Path(model_location(explicit, base)['path'])


def bind_models(directory):
    """Installer helper: write only inside the current Python/Conda environment."""
    selected = model_root(directory)
    from .common import verify_assets

    verify_assets(quick=True, model_dir=selected)
    destination = binding_path()
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix('.json.tmp')
    temporary.write_text(
        json.dumps({'schema': 1, 'model_dir': str(selected)}, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    temporary.replace(destination)
    return str(destination)
