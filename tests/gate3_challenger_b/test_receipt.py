from __future__ import annotations
import copy
import unittest

from gate3_challenger_b.receipt import bind_receipt_evidence

DIGEST = 'a' * 64
REPORT = {
    'mandatory_checks_passed': True,
    'verifier_entry_point_id': 'gate3.verify.run_verification',
    'producing_entry_point_ids': ['gate3.refinement.refine'],
    'attestation': {
        'subject_assertion_refs': ['ref1'],
        'agreement': 'AGREE',
        'independent_of_producer': True,
        'named_inputs': [DIGEST],
        'observations': [{'refinement_id': 'ref1', 'measured_source_digest': DIGEST, 'measured_stream_index': 0}],
    },
}
MEASUREMENT = {'source_bytes_sha256': DIGEST, 'stream_index': 0}


class TestReceiptBinding(unittest.TestCase):
    def test_honest_binding_is_claimable(self):
        ok, errors = bind_receipt_evidence(verifier_report=copy.deepcopy(REPORT), measurement=copy.deepcopy(MEASUREMENT), subject_ref='ref1', source_digest=DIGEST)
        self.assertTrue(ok, errors)
        self.assertEqual(errors, [])

    def test_measurement_stream_index_must_match_attestation_measurement(self):
        measurement = copy.deepcopy(MEASUREMENT)
        measurement['stream_index'] = 7
        ok, errors = bind_receipt_evidence(verifier_report=copy.deepcopy(REPORT), measurement=measurement, subject_ref='ref1', source_digest=DIGEST)
        self.assertFalse(ok)
        self.assertIn('MEASUREMENT_STREAM_INDEX_DISAGREES_WITH_ATTESTATION', errors)

    def test_wrong_subject_and_digest_fail_closed(self):
        ok, errors = bind_receipt_evidence(verifier_report=copy.deepcopy(REPORT), measurement=copy.deepcopy(MEASUREMENT), subject_ref='other', source_digest='b' * 64)
        self.assertFalse(ok)
        self.assertIn('SUBJECT_NOT_ATTESTED', errors)
        self.assertIn('MEASUREMENT_DIGEST_MISMATCH', errors)

    def test_independence_flag_cannot_override_same_entry_point_identity(self):
        report = copy.deepcopy(REPORT)
        report['verifier_entry_point_id'] = 'gate3.refinement.refine'
        report['attestation']['independent_of_producer'] = True
        ok, errors = bind_receipt_evidence(verifier_report=report, measurement=copy.deepcopy(MEASUREMENT), subject_ref='ref1', source_digest=DIGEST)
        self.assertFalse(ok)
        self.assertIn('VERIFIER_ENTRY_POINT_NOT_DISTINCT', errors)

    def test_non_agree_or_self_asserted_independence_cannot_claim(self):
        report = copy.deepcopy(REPORT)
        report['attestation']['agreement'] = 'DISAGREE'
        report['attestation']['independent_of_producer'] = False
        ok, errors = bind_receipt_evidence(verifier_report=report, measurement=copy.deepcopy(MEASUREMENT), subject_ref='ref1', source_digest=DIGEST)
        self.assertFalse(ok)
        self.assertIn('VERIFIER_AGREEMENT_NOT_AGREE', errors)
        self.assertIn('VERIFIER_NOT_INDEPENDENT', errors)


if __name__ == '__main__':
    unittest.main()
