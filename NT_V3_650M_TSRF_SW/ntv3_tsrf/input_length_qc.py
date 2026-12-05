"""Summarize input lengths and exact same-strand duplicates without loading a model."""

import argparse
from collections import Counter
import json
from pathlib import Path

from .common import ROOT, read_json, sha256
from .resource_plan import _fingerprint
from .sequence_io import DUPLICATE_ID, iter_records


def _size_counts(length, lower, upper):
    """Count part sizes only; a short tail shares the preceding full part."""
    counts = Counter()
    if length < lower:
        return counts
    full, tail = divmod(length, upper)
    if 0 < tail < lower:
        full -= 1
        half, extra = divmod(upper + tail, 2)
        counts.update((half + extra, half))
    elif tail:
        counts[tail] += 1
    if full:
        counts[upper] += full
    return counts


def audit_input(path):
    """Count all valid records by length and count part sizes once per distinct sequence."""
    path = Path(path)
    before = _fingerprint(path)
    input_digest = sha256(path)
    lower, upper = read_json(ROOT / 'config/contract.json')['validated_length_bp']
    bands = {'below_minimum': 0, 'in_range': 0, 'above_maximum': 0}
    record_ids = set()
    seen_digests = set()
    part_sizes = Counter()
    skipped_records = []
    eligible_bases = 0
    duplicates = 0
    for index, record in enumerate(iter_records(path)):
        if record.record_id in record_ids:
            raise ValueError(DUPLICATE_ID)
        record_ids.add(record.record_id)
        size = len(record.sequence)
        if size < lower:
            bands['below_minimum'] += 1
            skipped_records.append({
                'record_id': record.record_id,
                'length_bp': size,
                'reason': 'below_minimum_length',
            })
            continue
        bands['in_range' if size <= upper else 'above_maximum'] += 1
        digest = record.identity(index)['sequence_sha256']
        if digest in seen_digests:
            duplicates += 1
            continue
        seen_digests.add(digest)
        eligible_bases += size
        part_sizes.update(_size_counts(size, lower, upper))
    if _fingerprint(path) != before:
        raise ValueError('Input file changed during the length audit')
    return {
        'input_sha256': input_digest,
        'length_range_bp': [lower, upper],
        'record_count': len(record_ids),
        'record_counts_by_length': bands,
        'skipped_records': skipped_records,
        'unique_eligible_sequences': len(seen_digests),
        'duplicate_eligible_records': duplicates,
        'unique_eligible_bases': eligible_bases,
        'part_counts_by_length_bp': dict(sorted(part_sizes.items())),
        'planned_bases': sum(length * count for length, count in part_sizes.items()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='FASTA or FASTQ file, optionally gzipped')
    args = parser.parse_args()
    print(json.dumps(audit_input(args.input), indent=2))


if __name__ == '__main__':
    main()
