"""Allowed stage entries in the version-1 Run journal."""

PREFLIGHT_STAGES = (
    'paths',
    'arguments',
    'parent',
    'output_contract',
    'feature_paths',
    'input',
    'environment',
    'model_location',
    'package',
    'scientific_contract',
    'features',
    'input_policy',
    'output_reservation',
    'assets',
)
EXECUTION_STAGES = (
    'staging',
    'embedding',
    'classification',
    'prediction_contract',
    'report',
    'result_validation',
)
STAGES = PREFLIGHT_STAGES + EXECUTION_STAGES


def validate_stage(current: str, following: str, sequence: int) -> None:
    """Reject same/backward stages and entering execution without asset preflight."""
    if current not in STAGES or following not in STAGES:
        raise ValueError('Invalid run stage')
    # A new Run records the argument snapshot before the first path check.
    if sequence == 2 and current == 'arguments' and following == 'paths':
        return
    if STAGES.index(following) <= STAGES.index(current):
        raise ValueError('Run stages must advance in order')
    if current in PREFLIGHT_STAGES and following in EXECUTION_STAGES:
        if (current, following) != ('assets', 'staging'):
            raise ValueError('Execution must start after the asset preflight')
