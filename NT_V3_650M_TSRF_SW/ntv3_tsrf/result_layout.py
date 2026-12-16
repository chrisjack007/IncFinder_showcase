"""One mapping for published V4 files. Earlier results and staging use flat names."""
from pathlib import Path

SCORING = ('layer1_decisions.csv', 'layer2_probabilities.csv', 'inc_label_predictions.csv',
           'inc_results.csv')
MAIN = 'sequence_results.csv'
SUMMARY = 'run_summary.json'
FRONT = (MAIN, 'inc_predictions.xlsx')
STAGES = {
    'prepared': '01_input', 'input_annotations.tsv': '01_input',
    'features': '02_features', 'probabilities.npz': '03_prediction',
    'prediction.json': '03_prediction', 'recovery.json': '03_prediction',
    'fragment_scores.tsv': '04_aggregation', 'aggregation.json': '04_aggregation',
    'report_environment.json': '05_report', 'logs': '06_logs',
    SUMMARY: '07_provenance', 'artifact_manifest.json': '07_provenance',
    'artifact_manifest.sha256': '07_provenance',
}


def relative(name):
    """Map a logical inventory key to its sole allowed V4 location."""
    if name in FRONT:
        return name
    if name in SCORING:
        return 'scoring/' + name
    first, _, rest = name.partition('/')
    stage = '07_provenance' if name.endswith('.metadata.json') else STAGES.get(first)
    if not stage:
        raise ValueError(f'Unknown V4 output member: {name}')
    tail = rest if first in ('logs', 'features') else name
    return 'details/' + stage + (('/' + tail) if tail else '')


def logical(path):
    if path.startswith(('scoring/', 'details/')):
        prefix, _, tail = path.partition('/')
        if prefix == 'details':
            stage, _, tail = tail.partition('/')
            if stage in ('02_features', '06_logs'):
                tail = ('features/' if stage == '02_features' else 'logs/') + tail
        if relative(tail) != path:
            raise ValueError(f'File in wrong result stage: {path}')
        return tail
    return path


def grouped(root):
    return (Path(root) / 'details').is_dir()


def member(root, name):
    root = Path(root)
    if not grouped(root):
        return root / name
    path = root / relative(name)
    for part in path.relative_to(root).parts:
        root = root / part
        if root.is_symlink():
            raise ValueError(f'Linked result member: {root}')
    return path


def sidecar_for(path):
    name = path.name + '.metadata.json'
    if path.name in SCORING and path.parent.name == 'scoring':
        root = path.parent.parent
    elif path.name == 'probabilities.npz' and path.parent.name == '03_prediction':
        root = path.parents[2]
    else:
        root = path.parent
    if grouped(root) and member(root, path.name) == path:
        return member(root, name)
    return path.with_name(name)


def organize(root):
    """Only move within unpublished staging. Checkpoints stay outside the result."""
    for item in list(root.iterdir()):
        if item.is_symlink():
            raise ValueError(f'Linked staging member: {item.name}')
        target = root / relative(item.name)
        if target != item:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise FileExistsError(target)
            item.rename(target)
    (root / 'details/05_report').mkdir(exist_ok=True)


def validate_layout(root, summary, *, archive=False):
    version = summary.get('output_schema_version')
    if grouped(root) != (version == 4):
        raise ValueError('Directory layout conflicts with declared output version')
    if version == 4:
        paths = {key: relative(key) for key in summary['outputs']}
        if paths != summary.get('result_paths'):
            raise ValueError('Missing or invalid result paths')
        if not archive and set(p.name for p in Path(root).iterdir()) != (
                {'details', 'scoring', MAIN} | ({FRONT[1]} if FRONT[1] in paths else set())):
            raise ValueError('Unexpected V4 result root inventory')
