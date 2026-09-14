from __future__ import annotations
import copy
import unittest

from gate3_challenger_b.ingress import validate_m8_constraints

BASE = {
    'start': 1, 'end': 5, 'evidence_assertion_refs': ['e1'], 'provider_status': 'SUCCESS',
    'config_digest': 'cfg-top',
    'invocation_provenance': {'method_kind': 'deterministic', 'tool': 'probe', 'derivation': 'pts', 'config_digest': 'cfg-inv'},
}


class TestM8IngressConstraints(unittest.TestCase):
    def test_honest_baseline_is_accepted(self):
        self.assertEqual(validate_m8_constraints(copy.deepcopy(BASE)), [])

    def test_six_reproduced_mutations_fail_without_exceptions(self):
        cases = []
        x = copy.deepcopy(BASE); x['invocation_provenance']['method_kind'] = 'bogus'; cases.append((x, 'INVOCATION_METHOD_KIND_INVALID'))
        x = copy.deepcopy(BASE); x['provider_status'] = None; cases.append((x, 'PROVIDER_STATUS_NULL'))
        x = copy.deepcopy(BASE); x['invocation_provenance'] = {}; cases.append((x, 'INVOCATION_PROVENANCE_METHOD_KIND_INVALID'))
        x = copy.deepcopy(BASE); x['evidence_assertion_refs'] = [1, 2]; cases.append((x, 'EVIDENCE_ASSERTION_REF_NOT_STRING'))
        x = copy.deepcopy(BASE); x['start'] = '1'; x['end'] = '5'; cases.append((x, 'START_NOT_INTEGER'))
        x = copy.deepcopy(BASE); x['config_digest'] = 123; cases.append((x, 'CONFIG_DIGEST_NOT_STRING'))
        for raw, expected in cases:
            with self.subTest(expected=expected):
                try:
                    errors = validate_m8_constraints(raw)
                except Exception as exc:
                    self.fail(f'validator raised {type(exc).__name__}: {exc}')
                self.assertTrue(errors)
                self.assertTrue(any(e.startswith(expected) for e in errors), errors)

    def test_bool_endpoints_are_not_accepted_as_integers(self):
        raw = copy.deepcopy(BASE); raw['start'] = True
        self.assertTrue(any(e.startswith('START_NOT_INTEGER') for e in validate_m8_constraints(raw)))


if __name__ == '__main__':
    unittest.main()
