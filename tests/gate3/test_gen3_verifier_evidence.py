"""Verifier observations must cover the consumed EVIDENCE, not only a coincident subject key."""
import json
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_REFINEMENT, evidence_digest
from gate3.verify import run_verification
from tests.gate3.protocol_fixtures import write_reorder, measured_reorder_record


class TestObservationCarriesEvidenceReference(unittest.TestCase):
    def setUp(self):
        self.p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(self.p)
        self.rec = measured_reorder_record(self.p)
        self.att = run_verification(evidence_dir=tempfile.mkdtemp(), subjects=[self.rec],
                                    container_path=str(self.p), attempt_id="att")["attestation"]

    def test_each_observation_names_the_evidence_it_verified(self):
        for obs in self.att["observations"]:
            self.assertIn("observed_evidence_ref", obs)

    def test_observation_evidence_ref_equals_the_record_evidence_digest(self):
        expected = evidence_digest(RECORD_KIND_REFINEMENT, self.rec)
        refs = {o["observed_evidence_ref"] for o in self.att["observations"]}
        self.assertEqual(refs, {expected})

    def test_evidence_digest_of_attestation_recomputes(self):
        d = evidence_digest(authority.RECORD_KIND_ATTESTATION, self.att)
        self.assertEqual(len(d), 64)

    def test_attestation_remains_valid_under_existing_mandatory_checks(self):
        # T10 plan-defect repair (owner-authorized re-shape, Global Constraint 21 / plan Step 5):
        # `mandatory_checks_passed` fail-closes on report["checks"] (verify.py:126-127) and the
        # frozen FR-06 control `test_fr06_bare_forged_report_without_attestation_fails_closed`
        # forbids relaxing that, so `mandatory_checks_passed({"attestation": att})` can never be
        # True. Exercise the same property against the REAL report instead -- strictly stronger.
        from gate3.verify import mandatory_checks_passed
        report = run_verification(evidence_dir=tempfile.mkdtemp(), subjects=[self.rec],
                                  container_path=str(self.p), attempt_id="att")
        ok, fails = mandatory_checks_passed(report)
        self.assertTrue(ok, fails)


class TestSchemaDiscipline(unittest.TestCase):
    def test_observed_evidence_ref_is_optional(self):
        schema = json.load(open("schemas/gate3/verifier_attestation.json"))
        self.assertNotIn("evidence_digest", schema.get("required", []))
        self.assertIs(schema["additionalProperties"], False)
        # the observation shape must admit the new field
        blob = json.dumps(schema)
        self.assertIn("observed_evidence_ref", blob)


if __name__ == "__main__":
    unittest.main()
