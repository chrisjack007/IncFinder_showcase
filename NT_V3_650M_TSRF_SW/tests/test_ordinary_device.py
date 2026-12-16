"""Device selection for ordinary prediction, without model execution."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ntv3_tsrf import api, cli, common


class OrdinaryDeviceTests(unittest.TestCase):
    def test_ordinary_cli_and_shorthand_preserve_explicit_device(self):
        for prefix in (['predict'], []):
            for extra, expected, origin in (([], 'cuda', 'default'), (['--device', 'cpu'], 'cpu', 'explicit')):
                with self.subTest(prefix=prefix, device=expected):
                    with patch.object(cli, '_predict', return_value={}) as call, contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(cli.main([*prefix, '--input', 'sample.fasta', '--output', 'out', *extra], internal=not prefix), 0)
                    values = call.call_args.kwargs
                    user_values = {k: values[k] for k in ('input', 'output', 'device') if k in values}
                    settings = api._prediction_parameters(**user_values)
                    self.assertEqual(api._parameter_snapshot(settings, user_values)['device'],
                                     {'value': expected, 'source': origin})

    def test_unavailable_cuda_gives_cause_and_explicit_cpu_choice(self):
        for built, expected in ((True, 'no usable CUDA device'), (False, 'CPU-only build')):
            with self.subTest(built=built):
                reply = subprocess.CompletedProcess([], 0, json.dumps([built, False]), '')
                with patch.object(common.subprocess, 'run', return_value=reply) as check:
                    with self.assertRaisesRegex(ValueError, expected + '.*--device cpu'):
                        common.check_encoder_cuda('selected-python')
                check.assert_called_once()
                self.assertEqual(check.call_args.args[0][0], 'selected-python')

    def test_available_device_and_broken_interpreter_are_distinct(self):
        with patch.object(common.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '[true, true]', '')):
            common.check_encoder_cuda('selected-python')
        with patch.object(common.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, '', 'import error')):
            with self.assertRaisesRegex(ValueError, 'Could not check CUDA.*import error'):
                common.check_encoder_cuda('selected-python')
