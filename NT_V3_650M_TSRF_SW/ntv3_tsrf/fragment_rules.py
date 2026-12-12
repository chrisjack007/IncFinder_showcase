"""Shared fragment boundaries and ordered reconstruction checks for prediction and QC."""

from collections.abc import Iterator
import hashlib
from itertools import repeat


def part_lengths(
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
        >>> list(part_lengths(10_199, 200, 10_000))
        [5000, 5199]
        >>> list(part_lengths(20_199, 200, 10_000))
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


def check_reassembly(sequence, lengths, expected_digest):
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
