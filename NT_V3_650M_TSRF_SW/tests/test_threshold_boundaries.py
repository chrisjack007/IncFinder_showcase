"""Protect decisions on the adjacent representable probabilities for every frozen CT."""

from pathlib import Path
import tempfile
import unittest

import numpy as np

from ntv3_tsrf.classify import _result_arrays, _table_fields, _table_row, decide
from ntv3_tsrf.common import ROOT, load_thresholds, read_json


class ThresholdBoundaryTests(unittest.TestCase):
    def test_production_dtype_brackets_each_threshold_and_exports_the_correct_label(self):
        contract = read_json(ROOT / 'config/contract.json')
        names = contract['labels']
        thresholds = np.asarray(load_thresholds(contract), dtype=np.float64)
        count = len(names)
        self.assertEqual(count, 21)
        with tempfile.TemporaryDirectory() as directory:
            with _result_arrays(Path(directory), 2 * count + 1) as arrays:
                stage1, stage2 = arrays['stage1'], arrays['stage2']
                self.assertEqual(stage2.dtype, np.float32)
                stage1[:] = 0.5
                stage1[-1] = np.nextafter(np.float32(0.5), np.float32(0))
                stage2[:] = 0
                stage2[-1] = np.nan
                for i, threshold in enumerate(thresholds):
                    nearest = np.float32(threshold)
                    below = nearest if float(nearest) < threshold else np.nextafter(nearest, np.float32(0))
                    passing = np.nextafter(below, np.float32(1))
                    self.assertLess(float(below), threshold)
                    self.assertGreaterEqual(float(passing), threshold)
                    stage2[i, i], stage2[count + i, i] = below, passing
                calls = decide(stage1, stage2, thresholds)
                np.testing.assert_array_equal(calls['labels'][:count], np.zeros((count, count)))
                np.testing.assert_array_equal(calls['labels'][count:2 * count], np.eye(count))
                self.assertFalse(calls['gate'][-1])
                fields = _table_fields(names)['layer2_probabilities.csv']
                self.assertEqual(fields, ['row_index', 'Header', 'gate_pass'] + ['probability__' + name for name in names])
                for i, label in enumerate(names):
                    tables = _table_row(count + i, 'r', 200, stage1, stage2, calls, names, 'ct')
                    self.assertEqual(tables[3][2], label)
                rejected = _table_row(2 * count, 'r', 200, stage1, stage2, calls, names, 'ct')
                self.assertEqual(rejected[1][3:], ['NA'] * count)

    def test_equal_float64_thresholds_pass_without_rounding_adjacent_values(self):
        contract = read_json(ROOT / 'config/contract.json')
        thresholds = np.asarray(load_thresholds(contract), dtype=np.float64)
        adjacent = np.stack([np.nextafter(thresholds, 0), thresholds, np.nextafter(thresholds, 1)])
        decisions = decide(np.ones(3), adjacent, thresholds)
        np.testing.assert_array_equal(decisions['labels'], np.vstack([np.zeros(21), np.ones((2, 21))]))
