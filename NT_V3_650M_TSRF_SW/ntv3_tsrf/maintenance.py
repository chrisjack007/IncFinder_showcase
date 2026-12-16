"""Internal maintenance entry for the distribution and its test suite."""

from .cli import main

if __name__ == '__main__':
    raise SystemExit(main(internal=True))
