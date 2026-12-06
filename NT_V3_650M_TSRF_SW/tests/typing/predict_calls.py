"""Static consumer of the public import. Unused ignores expose a weakened signature."""

from pathlib import Path
from typing import assert_type

from incfinder import predict


def check_calls(source: Path, output: Path) -> None:
    assert_type(predict(input=source, output=output, jobs=2), dict[str, object])
    predict(source, output)  # type: ignore[misc]
    predict(input=source, output=output, jobs='two')  # type: ignore[arg-type]
    predict(input=source, output=output, length_mode='weighted')
    predict(input=source, output=output, length_mode='other')  # type: ignore[arg-type]
