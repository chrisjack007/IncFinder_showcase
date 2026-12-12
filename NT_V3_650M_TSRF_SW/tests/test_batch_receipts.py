"""Directory routing and receipts with opaque placeholder bytes and fake child metadata."""

import csv
from contextlib import redirect_stderr, redirect_stdout
import io
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ntv3_tsrf import cli, prediction_inputs as batch


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def child(options):
    source, output = Path(options['input']), Path(options['output'])
    summary = {
        'execution_status': 'PASS',
        'run_id': 'child-' + output.name,
        'input': {'sha256': digest(source)},
    }
    output.mkdir()
    (output / 'run_summary.json').write_text(json.dumps(summary), encoding='utf-8')
    return summary


def skip(options):
    return {
        'status': batch.SKIPPED,
        'input_sha256': digest(Path(options['input'])),
        'record_count': 1,
        'records': [{'record_id': 'private-placeholder'}],
    }


class BatchReceiptTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.source, self.out = root / 'inputs', root / 'batch'
        self.source.mkdir()
        self.enterContext(patch.dict(os.environ, INCFINDER_MODEL_DIR=str(root / 'unused')))

    def files(self, *names):
        for name in names:
            (self.source / name).write_bytes(('placeholder-' + name).encode())

    def request(self, backend):
        options = {'input': str(self.source), 'output': str(self.out)}
        return batch.prediction_request(options, backend)

    def rows(self):
        with (self.out / 'runs.tsv').open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream, delimiter='\t')
            self.assertEqual(
                reader.fieldnames[:6], ['index', 'input', 'status', 'run_id', 'output', 'detail']
            )
            return list(reader)

    def test_completed_and_skipped_have_bound_relative_receipts(self):
        self.files('a.fa', 'b.fq.gz')
        report, code = self.request(
            lambda args: child(args) if args['input'].endswith('a.fa') else skip(args)
        )
        self.assertEqual(code, 0)
        self.assertEqual(report['counts'], {'PASS': 1, 'SKIPPED': 1, 'FAIL': 0})
        stored = json.loads((self.out / 'batch_summary.json').read_bytes())
        self.assertEqual(stored, report)
        rows = self.rows()
        self.assertEqual(len({(r['batch_id'], r['index']) for r in rows}), len(rows))
        self.assertEqual(
            stored['counts'],
            {key: sum(row['status'] == key for row in rows) for key in ('PASS', 'SKIPPED', 'FAIL')},
        )
        passed, skipped = rows
        self.assertEqual(passed['receipt'], '000001/run_summary.json')
        self.assertEqual(passed['run_id'], 'child-000001')
        self.assertEqual((skipped['run_id'], skipped['output']), ('', ''))
        for row in (passed, skipped):
            self.assertEqual(row['batch_id'], report['batch_id'])
            self.assertEqual(row['input_sha256'], digest(self.source / row['input']))
            path = self.out / row['receipt']
            self.assertTrue(path.resolve().is_relative_to(self.out))
            self.assertEqual(row['receipt_sha256'], digest(path))
        proof = json.loads((self.out / skipped['receipt']).read_bytes())
        self.assertEqual(proof['status'], batch.SKIPPED)
        self.assertEqual(proof['record_count'], 1)
        self.assertEqual(proof['batch_id'], report['batch_id'])
        self.assertEqual(proof['input_sha256'], skipped['input_sha256'])
        self.assertNotIn('private-placeholder', str(proof))
        self.assertFalse((self.out / 'batch_interrupted.json').exists())

    def test_interrupted_batch_preserves_finished_cancelled_and_pending(self):
        self.files('a.fa', 'b.fa', 'c.fa', 'd.fa', 'e.fa')

        def backend(args):
            name = Path(args['input']).stem
            if name == 'a':
                return child(args)
            if name == 'b':
                return skip(args)
            if name == 'c':
                raise ValueError('private-placeholder')
            self.assertEqual(name, 'd')
            stop = KeyboardInterrupt()
            stop.run_id = 'interrupted-child'
            raise stop

        with self.assertRaises(KeyboardInterrupt):
            self.request(backend)
        self.assertFalse((self.out / 'batch_summary.json').exists())
        self.assertEqual([row['status'] for row in self.rows()], ['PASS', 'SKIPPED', 'FAIL'])
        saved = json.loads((self.out / 'batch_interrupted.json').read_bytes())
        self.assertNotIn('private-placeholder', str(saved))
        self.assertNotIn(str(self.source), str(saved))
        self.assertEqual(saved['status'], 'INTERRUPTED')
        states = ['PASS', 'SKIPPED', 'FAIL', 'CANCELLED', 'NOT_STARTED']
        self.assertEqual(saved['counts'], dict.fromkeys(states, 1))
        self.assertEqual([row['status'] for row in saved['files']], states)
        self.assertEqual(saved['files'][3]['run_id'], 'interrupted-child')
        for row in saved['files']:
            self.assertEqual(row['batch_id'], saved['batch_id'])
            self.assertEqual(row['input_sha256'], digest(self.source / row['input']))

    def test_swapped_inputs_before_and_during_child_do_not_pass(self):
        self.files('a.fa', 'b.fa')
        original = [digest(self.source / name) for name in ('a.fa', 'b.fa')]

        def backend(args):
            self.assertEqual(Path(args['input']).name, 'a.fa')
            result = child(args)
            (self.source / 'a.fa').write_bytes(b'changed-during')
            (self.source / 'b.fa').write_bytes(b'changed-before')
            return result

        report, code = self.request(backend)
        self.assertEqual((report['counts']['FAIL'], code), (2, 1))
        rows = self.rows()
        self.assertEqual([row['input_sha256'] for row in rows], original)
        self.assertEqual([row['detail'] for row in rows], ['INPUT_CHANGED'] * 2)

    def test_bad_claims_and_foreign_child_summaries_are_rejected(self):
        self.files('a.fa', 'b.fa', 'c.fa', 'd.fa', 'e.fa')

        def backend(args):
            name = Path(args['input']).stem
            if name == 'a':
                return {**skip(args), 'input_sha256': '0' * 64}
            if name == 'b':
                return {'execution_status': 'PASS'}
            result = child(args)
            if name == 'c':
                result['run_id'] = 'other-child'
            if name == 'd':
                result['input']['sha256'] = '0' * 64
            if name == 'e':
                (Path(args['output']) / 'run_summary.json').unlink()
            return result

        report, code = self.request(backend)
        self.assertEqual((report['counts']['FAIL'], code), (5, 1))
        self.assertEqual(
            [row['detail'] for row in self.rows()],
            [
                'INPUT_CHANGED',
                'INCOMPLETE_RUN',
                'CHILD_MISMATCH',
                'INPUT_CHANGED',
                'MISSING_CHILD_SUMMARY',
            ],
        )

    def test_failure_does_not_copy_sensitive_text(self):
        self.files('token=placeholder.fa')

        def backend(args):
            error = RuntimeError(args['input'] + ' private-placeholder')
            error.run_id = 'example-child'
            raise error

        self.assertEqual(self.request(backend)[1], 1)
        (row,) = self.rows()
        self.assertEqual(row['run_id'], 'example-child')
        self.assertEqual(row['detail'], 'RuntimeError')
        self.assertNotIn('placeholder', str(row))

    def test_unreadable_input_does_not_run_or_claim_a_digest(self):
        self.files('sample.fa')
        with patch.object(batch, 'sha256', side_effect=OSError('private-placeholder')):
            self.assertEqual(self.request(lambda args: self.fail('unexpected child'))[1], 1)
        (row,) = self.rows()
        self.assertEqual(
            (row['status'], row['detail'], row['input_sha256']), ('FAIL', 'INPUT_UNREADABLE', '')
        )

    def test_interrupted_initial_digest_never_claims_a_started_child(self):
        self.files('sample.fa')
        with (
            patch.object(batch, 'sha256', side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            self.request(lambda args: self.fail('unexpected child'))
        saved = json.loads((self.out / 'batch_interrupted.json').read_bytes())
        self.assertEqual(saved['counts']['NOT_STARTED'], 1)
        self.assertEqual(saved['counts']['CANCELLED'], 0)
        self.assertEqual(saved['files'][0]['input_sha256'], '')
        self.assertEqual(self.rows(), [])

    def test_repeated_run_id_and_inconsistent_skip_counts_fail(self):
        self.files('a.fa', 'b.fa', 'c.fa')

        def backend(args):
            if args['input'].endswith('c.fa'):
                return {**skip(args), 'record_count': 2}
            summary = child(args)
            summary['run_id'] = 'same-child'
            path = Path(args['output']) / 'run_summary.json'
            path.write_text(json.dumps(summary), encoding='utf-8')
            return summary

        report, code = self.request(backend)
        self.assertEqual((report['counts']['FAIL'], code), (2, 1))
        first, repeat, invalid = self.rows()
        self.assertEqual(first['status'], 'PASS')
        self.assertEqual(repeat['detail'], 'DUPLICATE_RUN_ID')
        self.assertEqual(invalid['detail'], 'INVALID_SKIP')

    def test_cli_interruption_after_publication_is_not_batch_success(self):
        self.files('a.fa', 'b.fa')

        def stop(**kwargs):
            summary = child(kwargs)
            error = KeyboardInterrupt()
            error.run_id = summary['run_id']
            error.published = True
            raise error

        with (
            patch.object(cli, '_predict', side_effect=stop),
            redirect_stdout(io.StringIO()) as stdout,
            redirect_stderr(io.StringIO()),
        ):
            code = cli.main(['predict', str(self.source), '-o', str(self.out)])
        self.assertEqual((code, stdout.getvalue()), (130, ''))
        self.assertFalse((self.out / 'batch_summary.json').exists())
        saved = json.loads((self.out / 'batch_interrupted.json').read_bytes())
        cancelled, pending = saved['files']
        self.assertEqual(cancelled['status'], 'CANCELLED')
        self.assertEqual(cancelled['run_id'], 'child-000001')
        self.assertEqual(cancelled['output'], '000001')
        self.assertEqual(cancelled['detail'], 'INTERRUPTED_AFTER_PUBLICATION')
        self.assertEqual(pending['status'], 'NOT_STARTED')
