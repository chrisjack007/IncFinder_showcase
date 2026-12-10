"""Summarize input lengths and exact same-strand duplicates without loading a model."""

import argparse
from collections import Counter
from collections.abc import Iterator
import hashlib
from itertools import repeat
import json
from pathlib import Path

from .common import ROOT, read_json, sha256
from .resource_plan import _fingerprint
from .sequence_io import DUPLICATE_ID, iter_records


def _part_lengths(
    length: int,
    lower: int,
    upper: int,
) -> Iterator[int]:
    """Split an eligible record, appending a short tail after halving its predecessor.

    Earlier full fragments retain their boundaries. For a tail shorter than
    ``lower``, split the last ``upper``-length fragment first, then append the
    entire tail to its second half. An odd ``upper`` gives its extra base to
    the first half before the tail is appended.

    Args:
        length: Original record length, at least ``lower``.
        lower: Minimum allowed fragment length, in bases.
        upper: Maximum allowed fragment length, greater than ``lower``.

    Yields:
        Fragment lengths in original sequence order.

    Raises:
        ValueError: The record is ineligible, the limits are invalid, or the
            requested short-tail rule cannot keep both fragments within them.

    Examples:
        >>> list(_part_lengths(10_199, 200, 10_000))
        [5000, 5199]
        >>> list(_part_lengths(20_199, 200, 10_000))
        [10000, 5000, 5199]
    """
    if not 0 < lower < upper:
        raise ValueError('Invalid fragment length limits')
    if length < lower:
        raise ValueError('Record is shorter than the minimum fragment length')
    if length <= upper:
        yield length
        return

    full, tail = divmod(length, upper)
    if 0 < tail < lower:
        half, extra = divmod(upper, 2)
        first, second = half + extra, half + tail
        if not (lower <= first <= upper and lower <= second <= upper):
            raise ValueError('Split-before-append tail rule exceeds the fragment length limits')
        yield from repeat(upper, full - 1)
        yield first
        yield second
    else:
        yield from repeat(upper, full)
        if tail:
            yield tail


def _check_reassembly(sequence, lengths, expected_digest):
    bases = sequence.encode('ascii')
    view = memoryview(bases)
    digest = hashlib.sha256()
    start = 0
    all_n_parts = 0
    for size in lengths:
        end = start + size
        digest.update(view[start:end])
        if bases.count(b'N', start, end) == size:
            all_n_parts += 1
        start = end
    observed = digest.hexdigest()
    if start != len(bases) or observed != expected_digest:
        raise ValueError('Ordered input parts do not reconstruct the normalized record')
    return {'part_lengths_bp': lengths, 'reassembled_sha256': observed, 'all_n_parts': all_n_parts}


def audit_input(path, *, details=False):
    """Audit input without loading prediction models. Details include original-order QC per ID."""
    path = Path(path)
    before = _fingerprint(path)
    input_digest = sha256(path)
    lower, upper = read_json(ROOT / 'config/contract.json')['validated_length_bp']
    bands = {'below_minimum': 0, 'in_range': 0, 'above_maximum': 0}
    record_ids = set()
    representatives = {}
    part_sizes = Counter()
    skipped_records = []
    records = []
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
            if details:
                records.append({**skipped_records[-1], 'status': 'skipped'})
            continue
        bands['in_range' if size <= upper else 'above_maximum'] += 1
        digest = record.identity(index)['sequence_sha256']
        if digest in representatives:
            duplicates += 1
            if details:
                records.append({'record_id': record.record_id, 'length_bp': size,
                                'status': 'duplicate', 'representative_id': representatives[digest],
                                'sequence_sha256': digest})
            continue
        representatives[digest] = record.record_id
        eligible_bases += size
        lengths = _part_lengths(size, lower, upper)
        if details:
            lengths = list(lengths)
            records.append({'record_id': record.record_id, 'length_bp': size,
                            'status': 'in_range' if size <= upper else 'above_maximum',
                            'sequence_sha256': digest,
                            **_check_reassembly(record.sequence, lengths, digest)})
        part_sizes.update(lengths)
    if _fingerprint(path) != before:
        raise ValueError('Input file changed during the length audit')
    audit = {
        'input_sha256': input_digest,
        'length_range_bp': [lower, upper],
        'record_count': len(record_ids),
        'record_counts_by_length': bands,
        'skipped_records': skipped_records,
        'unique_eligible_sequences': len(representatives),
        'duplicate_eligible_records': duplicates,
        'unique_eligible_bases': eligible_bases,
        'part_counts_by_length_bp': dict(sorted(part_sizes.items())),
        'planned_bases': sum(length * count for length, count in part_sizes.items()),
    }
    if details:
        audit['records'] = records
    return audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='FASTA or FASTQ file, optionally gzipped')
    parser.add_argument('--details', action='store_true', help='Include ordered records and verify reconstruction')
    args = parser.parse_args()
    print(json.dumps(audit_input(args.input, details=args.details), indent=2))


if __name__ == '__main__':
    main()
