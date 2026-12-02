"""The current CPU tolerance applies only to its measured reference and recorded cohort."""

from copy import deepcopy
from types import SimpleNamespace
import unittest

from ntv3_tsrf.common import ROOT, read_json
from ntv3_tsrf.comparison import LINUX_QC_PROFILE, _tolerance


class LinuxQcProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = read_json(ROOT / 'config/encoder_versions' / (LINUX_QC_PROFILE + '.json'))
        encoding = self.profile['encoding']
        validation = self.profile['validation']
        self.info = {'environment': encoding['environment'], 'device': 'cpu', 'batch_size': 1, 'threads': 4,
                     'dtype': 'float32', 'shape': [2, 1536], 'torch_build': '2.11.0', 'cuda_runtime': None,
                     'features_sha256': validation['reference_features_sha256']['native_linux']}
        self.view = SimpleNamespace(manifest={'model_manifest_sha256': self.profile['frozen_assets_manifest_sha256']},
                                    summary={'input': {'sha256': validation['input_sha256']},
                                             'prediction': {'threshold_mode': 'ct'},
                                             'contract_sha256': self.profile['baseline_scientific_contract_sha256'],
                                             'runtime_policy_sha256': self.profile['runtime_policy_sha256'],
                                             'resource_plan': {'records_sha256': validation['ordered_records_sha256'], 'jobs': 1}})

    def profile_for(self, candidate, view=None):
        return _tolerance(LINUX_QC_PROFILE, [self.info, candidate], [self.view, view or self.view])

    def test_current_qc_reference_applies_only_the_original_tolerances(self):
        known = self.profile_for(self.info)
        self.assertEqual((known['atol'], known['rtol']), (1e-4, 1e-5))
        current = {**self.info, 'features_sha256': 'a' * 64, 'platform_system': 'Linux'}
        self.assertEqual(self.profile_for(current), known)
        self.assertIsNone(_tolerance(None, [self.info, current], [self.view, self.view]))
        with self.assertRaisesRegex(ValueError, 'measured Linux QC feature reference'):
            _tolerance(LINUX_QC_PROFILE, [current, self.info], [self.view, self.view])

    def test_unmeasured_cohort_environment_or_reference_is_rejected(self):
        for changed in ({'features_sha256': 'a' * 64}, {'platform_system': 'Windows'},
                        {'environment': {**self.info['environment'], 'torch': 'other'}},
                        {'cuda_runtime': '12.0'}, {'shape': [1, 1536]}, {'batch_size': 2}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.profile_for({**self.info, **changed})
        for field, subfield, value in [('input', 'sha256', '0' * 64), ('prediction', 'threshold_mode', 'u05'),
                                       ('resource_plan', 'jobs', 2), ('resource_plan', 'records_sha256', '0' * 64)]:
            view = deepcopy(self.view)
            view.summary[field][subfield] = value
            with self.subTest(field=field, subfield=subfield), self.assertRaises(ValueError):
                self.profile_for(self.info, view)
