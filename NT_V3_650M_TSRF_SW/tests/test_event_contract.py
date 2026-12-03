"""Independent version-1 transition tables applied to the actual event reducer."""

import itertools
import unittest

from ntv3_tsrf.run_events import STAGES, TERMINAL, _reduce


PREFLIGHT = 'paths arguments parent output_contract feature_paths input environment model_location package scientific_contract features input_policy output_reservation assets'.split()
EXECUTION = 'staging embedding classification prediction_contract report result_validation'.split()
RUN = '1532e8bd-58f0-4e43-8ff4-c4bbdc6d758c'
DIGEST = 'a' * 64


def event(kind, sequence=3, **payload):
    return dict(run_id=RUN, attempt_id=RUN, event_version=1, event_key='fixture',
                event_type=kind, sequence=sequence, recorded_utc='2026-01-01T00:00:00+00:00',
                payload={'details': {}, **payload})


def state(stage, status='running', **more):
    return dict(run_id=RUN, attempt_id=RUN, stage=stage, status=status, **more)


class EventContractTests(unittest.TestCase):
    def test_all_stage_pairs_and_first_path_exception(self):
        order = PREFLIGHT + EXECUTION
        self.assertEqual(list(STAGES), order)
        allowed = {(a, b) for group in (PREFLIGHT, EXECUTION) for a, b in itertools.combinations(group, 2)}
        allowed.add(('assets', 'staging'))
        for a, b in itertools.product(order + ['publication'], order + ['publication', 'unknown']):
            with self.subTest(current=a, following=b):
                transition = event('stage_entered', stage=b)
                if (a, b) in allowed:
                    self.assertEqual(_reduce(state(a), transition)['stage'], b)
                else:
                    with self.assertRaises(ValueError):
                        _reduce(state(a), transition)
        first = event('stage_entered', sequence=2, stage='paths')
        self.assertEqual(_reduce(state('arguments'), first)['stage'], 'paths')

    def test_publication_evidence_and_terminal_transitions(self):
        seals = dict(summary_sha256=DIGEST, artifact_manifest_sha256=DIGEST)
        checkpoint = _reduce(state('prediction_contract'), event('computation_sealed', **seals))
        checked = _reduce(checkpoint, event('stage_entered', stage='result_validation'))
        for source, attempt in [
            (state('prediction_contract'), event('publication_prepared', **seals)),
            (state('result_validation'), event('publication_prepared', report_status='failed', **seals)),
            (checked, event('publication_prepared', **seals)),
            (checked, event('publication_prepared', report_status='failed', summary_sha256=DIGEST)),
            (state('result_validation'), event('succeeded')),
        ]:
            with self.subTest(attempt=attempt), self.assertRaises(ValueError):
                _reduce(source, attempt)
        historical = _reduce(state('result_validation'), event('publication_prepared', summary_sha256=DIGEST))
        self.assertEqual(_reduce(historical, event('succeeded'))['status'], 'succeeded')
        for report, outcome in [('failed', 'execution_failed'), ('interrupted', 'interrupted')]:
            published = _reduce(checked, event('publication_prepared', report_status=report, **seals))
            with self.assertRaises(ValueError):
                _reduce(published, event('succeeded'))
            for kind in ('publication_completed', 'publication_recovered'):
                self.assertEqual(_reduce(published, event(kind))['status'], outcome)
        for terminal in TERMINAL:
            for attempt in [event('stage_entered', stage='staging'), event('succeeded'),
                            event('cancelled'), event('publication_recovered')]:
                with self.subTest(terminal=terminal, attempt=attempt), self.assertRaises(ValueError):
                    _reduce(state('complete', terminal), attempt)
