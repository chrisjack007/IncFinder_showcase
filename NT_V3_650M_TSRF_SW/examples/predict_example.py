"""Run: python examples/predict_example.py INPUT OUTPUT (paths use caller CWD)."""
import argparse
import json
import sys


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, add_help=False,
        epilog='Open sequence_results.csv or inc_predictions.xlsx. Redirect stdout for JSON.',
    )
    parser.add_argument('-h', '--h', '--help', action='help', help='Show this help and exit')
    parser.add_argument('input', help='Input file')
    parser.add_argument('output', help='New result directory')
    parser.add_argument('--model-dir', help='External models directory; relative to caller CWD')
    args = parser.parse_args()
    from incfinder import IncFinderError, predict
    from ntv3_tsrf.cli import prediction_summary

    try:
        summary = predict(input=args.input, output=args.output, model_dir=args.model_dir, device='cpu')
    except IncFinderError as exc:
        parser.exit(2, f'{exc}\n')
    if sys.stdout.isatty():
        print(prediction_summary(summary, args.input, args.output))
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
