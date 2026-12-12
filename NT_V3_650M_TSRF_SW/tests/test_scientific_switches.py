"""Public prediction API checks for explicit scientific overrides."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from incfinder import IncFinderError, load_run_record, predict


class ScientificSwitchTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, INCFINDER_RUN_DIR=str(self.root / 'state')))
        self.output = self.root / 'result'

    def test_non_boolean_values_fail_before_input_and_leave_a_record(self):
        valid_input = Path(__file__).resolve().parents[1] / 'examples/sample.fasta'
        self.assertTrue(valid_input.is_file())
        worker = self.enterContext(patch('ntv3_tsrf.api.worker', side_effect=AssertionError('worker started')))
        for name in ('allow_out_of_domain',):
            for value in ('false', 'true', 0, 1, None, []):
                with self.subTest(name=name, value=value):
                    with self.assertRaises(IncFinderError) as caught:
                        predict(input=valid_input, output=self.output, device='cpu', **{name: value})
                    error = caught.exception
                    record = load_run_record(error.run_id)
                    self.assertEqual(record['error']['stage'], 'arguments')
                    self.assertEqual(record['status'], 'preflight_failed')
                    self.assertIn(name, str(error))
                    self.assertTrue(Path(error.record_path).is_file())
                    self.assertEqual(record['parameters'][name], {'value': None, 'source': 'explicit'})
                    self.assertFalse(self.output.exists())
                    worker.assert_not_called()

    def test_boolean_values_and_defaults_reach_input_validation(self):
        for options in ({}, {'allow_out_of_domain': True}, {'allow_out_of_domain': False}):
            with self.subTest(options=options):
                with self.assertRaises(IncFinderError) as caught:
                    predict(input=self.root / 'missing.fa', output=self.output, device='cpu', **options)
                record = load_run_record(caught.exception.run_id)
                self.assertEqual(record['error']['stage'], 'input')
                for name in ('allow_out_of_domain',):
                    self.assertEqual(record['parameters'][name], {
                        'value': options.get(name, False),
                        'source': 'explicit' if name in options else 'default',
                    })

    def test_retired_keyword_is_not_an_option(self):
        with self.assertRaises(TypeError):
            predict(input='sample.fa', output=self.output, allow_encoder_drift=True)
