"""Plan and materialize full-length weighted typing for mixed-length input.

The validated model band is 200-10,000 bp.  Long records are split into
contiguous, non-overlapping fragments; the last full fragment is halved before
a short tail is appended to its second half.  Short records are
skipped with a reason, and exact same-strand duplicate sequences are predicted
once and mapped back to every original identifier.
"""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

from .common import ROOT, read_json, sha256
from .fragment_rules import check_reassembly, part_lengths
from .record_index import identity_digest
from .resource_plan import _fingerprint
from .sequence_io import DUPLICATE_ID, iter_records


STATUS_SKIPPED = 'skipped_below_minimum'
STATUS_PREDICTED = 'predicted'
STATUS_DUPLICATE = 'predicted_duplicate'
STATUS_INCOMPLETE = 'incomplete'
METHOD = 'full_length_weighted_v2'
_PREDICTABLE = (STATUS_PREDICTED, STATUS_INCOMPLETE)


@dataclass(frozen=True)
class FragmentPlan:
    """One planned fragment with 1-based inclusive coordinates."""

    fragment_id: str
    record_id: str
    segment_index: int
    start: int
    stop: int
    length: int
    weight: float
    predicted: bool
    sequence_sha256: str


@dataclass(frozen=True)
class RecordPlan:
    row_index: int
    record_id: str
    header: str
    length: int
    sequence_sha256: str
    status: str
    representative_id: str
    fragments: tuple
    reason: str | None


@dataclass(frozen=True)
class Plan:
    """Read-only plan; sequences are re-read from the source when writing."""

    input_sha256: str
    input_format: str
    limits: tuple
    records: tuple
    fragments: tuple
    representative_fragments: tuple
    counts: dict


def _limits(limits=None):
    lower, upper = (
        limits
        if limits is not None
        else read_json(ROOT / 'config/contract.json')['validated_length_bp']
    )
    if not (isinstance(lower, int) and isinstance(upper, int) and 0 < lower < upper):
        raise ValueError('Invalid validated length band')
    return lower, upper


def _fragment_id(record_id, start, stop):
    return f'{record_id}:{start}-{stop}'


def _fragment(record, segment_index, start, stop, total):
    sequence = record.sequence[start - 1 : stop]
    length = stop - start + 1
    if len(sequence) != length:
        raise ValueError('Fragment coordinates exceed the record length')
    return FragmentPlan(
        fragment_id=_fragment_id(record.record_id, start, stop),
        record_id=record.record_id,
        segment_index=segment_index,
        start=start,
        stop=stop,
        length=length,
        weight=length / total,
        predicted=set(sequence) != {'N'},
        sequence_sha256=hashlib.sha256(sequence.encode('ascii')).hexdigest(),
    )


def _plan_record(record, row_index, lower, upper):
    lengths = list(part_lengths(len(record.sequence), lower, upper))
    if not lengths or sum(lengths) != len(record.sequence):
        raise ValueError('Fragment lengths do not cover the original record')
    fragments, start, index = [], 1, 0
    for size in lengths:
        index += 1
        stop = start + size - 1
        fragments.append(_fragment(record, index, start, stop, len(record.sequence)))
        start = stop + 1
    digest = record.identity(row_index)['sequence_sha256']
    reassembly = check_reassembly(record.sequence, lengths, digest)
    all_n = sum(1 for fragment in fragments if not fragment.predicted)
    if all_n != reassembly['all_n_parts']:
        raise ValueError('All-N fragment detection disagrees with the reassembly check')
    weight = sum(fragment.weight for fragment in fragments)
    if abs(weight - 1.0) > 1e-12:
        raise ValueError('Fragment weights do not sum to one')
    identifiers = [fragment.fragment_id for fragment in fragments]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError('Fragment identifiers are not unique')
    return tuple(fragments), all_n


def plan_input(path, limits=None):
    """Build a deterministic fragment plan without writing any files."""
    lower, upper = _limits(limits)
    path = Path(path)
    before = _fingerprint(path)
    input_digest = sha256(path)
    identifiers = set()
    representatives = {}
    records, fragments, all_representative = [], [], []
    counts = {
        'below_minimum': 0,
        'in_range': 0,
        'above_maximum': 0,
        'unique_eligible_sequences': 0,
        'duplicate_eligible_records': 0,
        'incomplete_eligible_records': 0,
    }
    kind = None
    for row_index, record in enumerate(iter_records(path)):
        if record.record_id in identifiers:
            raise ValueError(DUPLICATE_ID)
        identifiers.add(record.record_id)
        kind = record.input_format
        size = len(record.sequence)
        digest = record.identity(row_index)['sequence_sha256']
        if size < lower:
            counts['below_minimum'] += 1
            records.append(
                RecordPlan(
                    row_index,
                    record.record_id,
                    record.header,
                    size,
                    digest,
                    STATUS_SKIPPED,
                    record.record_id,
                    (),
                    'below_minimum_length',
                )
            )
            continue
        counts['in_range' if size <= upper else 'above_maximum'] += 1
        previous = representatives.get(digest)
        if previous is not None:
            counts['duplicate_eligible_records'] += 1
            representative_id, representative_fragments = previous
            copied = tuple(
                FragmentPlan(
                    fragment.fragment_id,
                    record.record_id,
                    fragment.segment_index,
                    fragment.start,
                    fragment.stop,
                    fragment.length,
                    fragment.weight,
                    fragment.predicted,
                    fragment.sequence_sha256,
                )
                for fragment in representative_fragments
            )
            status = (
                STATUS_INCOMPLETE
                if any(not fragment.predicted for fragment in copied)
                else STATUS_DUPLICATE
            )
            records.append(
                RecordPlan(
                    row_index,
                    record.record_id,
                    record.header,
                    size,
                    digest,
                    status,
                    representative_id,
                    copied,
                    None,
                )
            )
            continue
        planned, all_n = _plan_record(record, row_index, lower, upper)
        representatives[digest] = (record.record_id, planned)
        counts['unique_eligible_sequences'] += 1
        counts['incomplete_eligible_records'] += int(bool(all_n))
        status = STATUS_INCOMPLETE if all_n else STATUS_PREDICTED
        records.append(
            RecordPlan(
                row_index,
                record.record_id,
                record.header,
                size,
                digest,
                status,
                record.record_id,
                planned,
                None,
            )
        )
        all_representative.extend(planned)
        fragments.extend(fragment for fragment in planned if fragment.predicted)
    if _fingerprint(path) != before:
        raise ValueError('Input file changed while planning fragments')
    if kind is None:
        raise ValueError('The input is empty or is not FASTA/FASTQ')
    return Plan(
        input_digest,
        kind,
        (lower, upper),
        tuple(records),
        tuple(fragments),
        tuple(all_representative),
        counts,
    )


def fragment_identities(plan):
    """Identity rows matching the fragments FASTA order for resource planning."""
    rows = []
    for row_index, fragment in enumerate(plan.fragments):
        rows.append(
            {
                'row_index': row_index,
                'record_id': fragment.fragment_id,
                'header': fragment.fragment_id,
                'length_bp': fragment.length,
                'input_format': 'fasta',
                'sequence_sha256': fragment.sequence_sha256,
            }
        )
    return rows


def fragment_facts(plan, stored_bytes, digest):
    """Build the same fact dictionary that survey_input would report for the FASTA."""
    fragments = plan.fragments
    bins = (128, 512, 2048, 8192, 10000)
    histogram = {str(limit): 0 for limit in bins}
    histogram['above_10000'] = 0
    for fragment in fragments:
        key = next((limit for limit in bins if fragment.length <= limit), 'above_10000')
        histogram[str(key)] += 1
    return {
        'sha256': digest,
        'stored_bytes': stored_bytes,
        'format': 'fasta',
        'gzip': False,
        'record_count': len(fragments),
        'total_bases': sum(fragment.length for fragment in fragments),
        'header_utf8_bytes': sum(
            len(fragment.fragment_id.encode('utf-8')) for fragment in fragments
        ),
        'record_id_utf8_bytes': sum(
            len(fragment.fragment_id.encode('utf-8')) for fragment in fragments
        ),
        'length_min': min((fragment.length for fragment in fragments), default=None),
        'length_max': max((fragment.length for fragment in fragments), default=0),
        'outside_count': 0,
        'length_buckets_by_upper_bp': histogram,
    }


def _write_tsv(path, header, rows):
    path.write_text(
        '\n'.join(['\t'.join(header)] + ['\t'.join(str(value) for value in row) for row in rows])
        + '\n',
        encoding='utf-8',
        newline='\n',
    )


def write_plan(plan, source, directory):
    """Write fragments FASTA and the prepared tables; return file digests and facts."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=False)
    representatives = {
        record.record_id: record
        for record in plan.records
        if record.representative_id == record.record_id and record.status in _PREDICTABLE
    }
    fasta = directory / 'fragments.fasta'
    written = 0
    with fasta.open('w', encoding='utf-8', newline='\n') as stream:
        for record in iter_records(source):
            planned = representatives.get(record.record_id)
            if planned is None:
                continue
            for fragment in planned.fragments:
                if not fragment.predicted:
                    continue
                stream.write('>' + fragment.fragment_id + '\n')
                stream.write(record.sequence[fragment.start - 1 : fragment.stop] + '\n')
                written += 1
    if written != len(plan.fragments):
        raise ValueError('Written fragment count differs from the plan')
    record_rows = []
    for record in plan.records:
        record_rows.append(
            (
                record.row_index,
                record.record_id,
                record.header,
                record.length,
                record.sequence_sha256,
                record.status,
                record.representative_id,
                len(record.fragments),
                record.reason or '',
            )
        )
    _write_tsv(
        directory / 'records.tsv',
        (
            'row_index',
            'record_id',
            'header',
            'length_bp',
            'sequence_sha256',
            'status',
            'representative_id',
            'fragment_count',
            'unscoreable_reason',
        ),
        record_rows,
    )
    fragment_rows = []
    for fragment in plan.representative_fragments:
        fragment_rows.append(
            (
                fragment.fragment_id,
                fragment.record_id,
                fragment.segment_index,
                fragment.start,
                fragment.stop,
                fragment.length,
                format(fragment.weight, '.17g'),
                int(fragment.predicted),
            )
        )
    _write_tsv(
        directory / 'fragments.tsv',
        (
            'fragment_id',
            'record_id',
            'segment_index',
            'start_bp',
            'stop_bp',
            'length_bp',
            'weight',
            'predicted',
        ),
        fragment_rows,
    )
    digest = sha256(fasta)
    prepare = {
        'schema': 1,
        'method': METHOD,
        'input_sha256': plan.input_sha256,
        'input_format': plan.input_format,
        'length_range_bp': list(plan.limits),
        'record_count': len(plan.records),
        'fragment_count': len(plan.fragments),
        'representative_fragment_count': len(plan.representative_fragments),
        'counts': plan.counts,
        'rules': {
            'split': 'contiguous_non_overlapping_from_start',
            'tail_merge': 'split_last_full_fragment_then_append_short_tail_to_second_half',
            'dedup': 'exact_same_strand_uppercase_sequence',
            'weights': 'fragment_length_over_original_length',
        },
        'outputs': {
            'fragments.fasta': digest,
            'records.tsv': sha256(directory / 'records.tsv'),
            'fragments.tsv': sha256(directory / 'fragments.tsv'),
        },
    }
    (directory / 'prepare.json').write_text(
        json.dumps(prepare, ensure_ascii=False, indent=2, allow_nan=False) + '\n',
        encoding='utf-8',
        newline='\n',
    )
    facts = fragment_facts(plan, fasta.stat().st_size, digest)
    return {
        'directory': directory,
        'fasta': fasta,
        'facts': facts,
        'records_sha256': identity_digest(fragment_identities(plan)),
        'prepare': prepare,
    }


def skip_report(plan):
    """Ordered skip reasons for an input with no predictable fragment."""
    rows = [
        {
            'row_index': record.row_index,
            'record_id': record.record_id,
            'length_bp': record.length,
            'status': record.status,
            'reason': record.reason or record.status,
        }
        for record in plan.records
    ]
    return {
        'status': 'SKIPPED_NO_PREDICTABLE_FRAGMENTS',
        'reason': 'no record has a predictable fragment in the validated length band',
        'length_range_bp': list(plan.limits),
        'record_count': len(rows),
        'records': rows,
    }
