"""V4 presentation and file layout checks, using the shared synthetic fixture."""
import argparse
import csv
import io
import json
import sys
import unittest
from unittest.mock import patch

from openpyxl import load_workbook
import test_lineage as fixtures
from ntv3_tsrf import cli, report
from ntv3_tsrf.result_layout import member, logical, relative, validate_layout
from ntv3_tsrf.sequence_table import reject_obsolete, verify_main


class TerminalTests(unittest.TestCase):
    def test_public_predict_help_describes_both_workbook_modes(self):
        from incfinder import predict

        help_text = ' '.join(predict.__doc__.split())
        self.assertIn('Sequence_results in both direct and weighted modes', help_text)
        self.assertIn('scoring/inc_results.csv', help_text)
        self.assertNotIn('weighted-only', help_text)

    def test_help_tree(self):
        def walk(parser, command=()):
            for flag in ('-h', '--h', '--help'):
                with self.subTest(command=command, flag=flag), patch('sys.stdout', new_callable=io.StringIO) as output:
                    with self.assertRaises(SystemExit) as stop:
                        parser.parse_args([flag])
                    self.assertEqual(stop.exception.code, 0)
                    self.assertIn('usage:', output.getvalue())
                    self.assertIn('--help', output.getvalue())
            for action in parser._actions:
                if isinstance(action, argparse._SubParsersAction):
                    for name, sub in action.choices.items():
                        walk(sub, (*command, name))
        walk(cli.build_parser()[0])

    def test_summary_json_and_progress(self):
        result = dict(run_id='current-id', execution_status='PASS', length_mode='direct',
                      input={'record_count': 1}, outputs={'sequence_results.csv': 'checksum'})
        def request(options, execute, **kwargs):
            self.assertNotIn('display', options)
            return execute(options), 0

        def prediction(**kwargs):
            kwargs['progress']('working')
            return result

        cases = [(True, [], False), (False, [], True), (True, ['--json'], True),
                 (False, ['--summary'], False)]
        for terminal, flags, machine in cases:
            with (
                self.subTest(terminal=terminal, flags=flags),
                patch.object(cli, 'prediction_request', side_effect=request) as run,
                patch.object(cli, '_predict', side_effect=prediction),
                patch.object(sys, 'stdout', new_callable=io.StringIO) as out,
                patch.object(sys, 'stderr', new_callable=io.StringIO) as err,
            ):
                out.isatty = lambda: terminal
                self.assertEqual(cli.main(['predict', '--input', 'example.fa', *flags]), 0)
                run.assert_called_once()
                self.assertEqual(err.getvalue(), 'working\n')
                value = out.getvalue()
                if machine:
                    self.assertEqual(json.loads(value), result)
                else:
                    self.assertEqual(value.count('Run: current-id'), 1)
                    self.assertIn('sequence_results.csv', value)
                    self.assertNotIn('.xlsx', value)
                    self.assertNotIn('{', value)
        with patch('sys.stderr', new_callable=io.StringIO), self.assertRaises(SystemExit) as stop:
            cli.build_parser()[0].parse_args(['predict', '--summary', '--json'])
        self.assertEqual(stop.exception.code, 2)

    def test_reject_structural_aliases_without_modifying_user_content(self):
        reject_obsolete({'header': 'Scientific_status', 'record_id': 'NOT_ESTABLISHED'})
        for old in ('Scientific_status', 'SCIENTIFIC_EQUIVALENCE', 'source_scientific_status',
                    'new_sequence_scientific_equivalence', 'scientific-state'):
            for obj in ({'prediction': {old: None}}, {'tables': {'sample': [old]}}):
                with self.assertRaisesRegex(ValueError, 'Obsolete'):
                    reject_obsolete(obj)


class LayoutTests(unittest.TestCase):
    setUp = fixtures.LineageTests.setUp
    seal = fixtures.LineageTests.seal

    def make(self, weighted):
        self.folder = self.base / ('weighted' if weighted else 'direct')
        fixtures.LineageTests.make_run(self, internal=True, weighted=weighted)
        validate_layout(self.folder, self.summary)
        self.assertEqual({p.name for p in self.folder.iterdir() if p.is_file()},
                         {'sequence_results.csv', 'inc_predictions.xlsx'})
        for item in self.folder.rglob('*'):
            if item.is_file():
                path = item.relative_to(self.folder).as_posix()
                self.assertEqual(relative(logical(path)), path)
                if item.suffix == '.json':
                    reject_obsolete(json.loads(item.read_bytes()))
        with member(self.folder, 'sequence_results.csv').open(encoding='utf-8-sig', newline='') as stream:
            return list(csv.reader(stream))

    def test_common_headers_units_and_tampering(self):
        direct = self.make(False)
        self.assertEqual(len(direct[0]), 42)
        self.assertEqual(direct[0][:3], ['row_index', 'record_id', 'length_mode'])
        self.assertEqual(direct[0][-3:], ['candidate_labels', 'incomplete_fragment_labels', 'fragment_support_reason'])
        self.assertTrue(all(row[2] == 'direct' and row[7:10] == ['NA'] * 3 for row in direct[1:]))
        verify_main(self.folder, self.summary, self.summary['prediction'])
        for index, value in ((2, 'weighted'), (7, '0'), (16, '0')):
            changed = list(direct[1])
            changed[index] = value
            with member(self.folder, 'sequence_results.csv').open('w', encoding='utf-8', newline='') as stream:
                csv.writer(stream).writerows([direct[0], changed, *direct[2:]])
            with self.assertRaisesRegex(ValueError, 'Direct field mismatch'):
                verify_main(self.folder, self.summary, self.summary['prediction'])
        weighted = self.make(True)
        self.assertEqual(weighted[0], direct[0])
        self.assertEqual(len(weighted), self.summary['input']['record_count'] + 1)
        self.assertTrue(all(row[2] == 'weighted' for row in weighted[1:]))
        verify_main(self.folder, self.summary, self.summary['prediction'])
        with self.assertRaisesRegex(ValueError, 'length mode'):
            verify_main(self.folder, dict(self.summary, length_mode='direct'), self.summary['prediction'])

    def test_workbook_continuations_retain_every_row(self):
        for weighted in (False, True):
            table = self.make(weighted)
            dest = self.base / ('report-' + self.folder.name)
            dest.mkdir()
            with patch.object(report, 'MAX_SHEET_RECORDS', 2), patch.object(report, 'environment', return_value={}):
                report.export_workbook(self.folder, dest)
            workbook = load_workbook(dest / 'inc_predictions.xlsx', read_only=True)
            try:
                self.assertEqual(workbook.sheetnames, [
                    title + suffix for title in ('Sequence_results', *report.SHEETS) for suffix in ('', '_2')])
                report.verify_sheet_columns(workbook, self.summary['prediction']['label_order'], self.folder)
                for title in ('Sequence_results', 'Sequence_results_2'):
                    self.assertEqual(next(workbook[title].values), tuple(table[0]))
            finally:
                workbook.close()
