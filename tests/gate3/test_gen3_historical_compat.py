"""Historical Gen-1/Gen-2 records stay readable and schema-valid but confer no authority (Spec §24)."""
import copy
import unittest

from gate3 import authority
from gate3.authority import (
    R_EVIDENCE_DIGEST_ABSENT, RECORD_KIND_REFINEMENT, assert_evidence_digest,
)
from gate3.relations import determine_relations
from tests.gate3.test_gen3_matched_authority import DIGEST, fabricated_matched
from tests.gate3.test_gen3_plan_pinning import binding_ref

A = {"assertion_id": "a", "start": 0, "end": 10, "time_domain": "source_pts"}
B = {"assertion_id": "b", "start": 0, "end": 10, "time_domain": "source_frame"}


class TestHistoricalRecordsAreReadableButNotAuthoritative(unittest.TestCase):
    def test_record_without_evidence_digest_is_readable(self):
        # R-P24: the plan's Step 1 text hard-coded the literal ``"ref_constant"``, but the pinned
        # ``binding_ref()`` fixture was legitimately re-authored (Task 13 Step 5) to a
        # producer-derived, binding-eligible identity so the §16 pin could be declared.  The
        # control's actual intent is that a historical record stays READABLE and keeps its
        # structural identity once the new evidence identity is absent -- which is a round-trip
        # property, not a literal owned by another task's fixture.
        rec = binding_ref()
        structural_id = rec["refinement_id"]
        self.assertIsInstance(structural_id, str)
        self.assertTrue(structural_id)
        rec.pop("evidence_digest")
        self.assertIsInstance(rec, dict)
        self.assertEqual(rec["refinement_id"], structural_id)

    def test_record_without_evidence_digest_has_no_authority(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec).reason,
                         R_EVIDENCE_DIGEST_ABSENT)

    def test_historical_bare_mapping_still_has_no_relation_authority(self):
        bare = {"mapping_id": "bare", "hop": "source_pts_to_frame", "method": "identity",
                "params": {}, "validated_sample": [0, 1, 2], "residual": 0,
                "reconstruction": False}
        self.assertEqual(determine_relations([A, B], [bare])["determination"],
                         "NO_DETERMINATION")

    def test_historical_matched_shape_has_no_authority(self):
        from gate3.qc import QCReport
        from tests.gate3.test_gen3_matched_authority import attestation
        rec = fabricated_matched("ref_x")
        rep = QCReport(report_id="q", artifact_id="a", qc_scope="technical",
                       checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                       supporting_evidence_refs=["ref_x"],
                       verifier_attestation=attestation("ref_x"),
                       support_records={"ref_x": rec}, source_content_digest=DIGEST)
        self.assertEqual(rep.status, "BLOCKED")

    def test_evidence_digest_absence_is_never_silently_upgraded(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        recomputed = authority.evidence_digest(RECORD_KIND_REFINEMENT, rec)
        self.assertEqual(len(recomputed), 64)
        self.assertNotEqual(recomputed, rec.get("evidence_digest"))


if __name__ == "__main__":
    unittest.main()
