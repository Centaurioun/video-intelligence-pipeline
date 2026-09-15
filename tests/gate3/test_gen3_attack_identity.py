"""Permanent negative regressions N13-N19 (Spec §28): same-ID/different-evidence."""
import copy
import unittest

from gate3 import authority
from gate3.authority import (
    R_EVIDENCE_DIGEST_ABSENT, R_EVIDENCE_DIGEST_MISMATCH, RECORD_KIND_REFINEMENT,
    Refusal, assert_evidence_digest, evidence_digest,
)
from tests.gate3.test_gen3_plan_pinning import binding_ref


class TestN13N14N15SameIdDifferentEvidence(unittest.TestCase):
    def _variants(self):
        base = binding_ref()
        stripped = copy.deepcopy(base)
        for e in stripped["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e.pop("dts_ticks", None)
        stripped["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, stripped)
        forged = copy.deepcopy(base)
        for e in forged["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        forged["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, forged)
        return base, stripped, forged

    def test_one_structural_id_three_evidence_identities(self):
        base, stripped, forged = self._variants()
        ids = {base["refinement_id"], stripped["refinement_id"], forged["refinement_id"]}
        self.assertEqual(len(ids), 1, "all three must share one refinement_id")
        digests = {r["evidence_digest"] for r in (base, stripped, forged)}
        self.assertEqual(len(digests), 3, "all three must have distinct evidence identities")

    def test_stale_digest_after_dts_deletion_is_refused(self):
        base, stripped, _ = self._variants()
        stale = copy.deepcopy(base)
        for e in stale["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e.pop("dts_ticks", None)
        out = assert_evidence_digest(RECORD_KIND_REFINEMENT, stale)
        self.assertEqual(out.reason, R_EVIDENCE_DIGEST_MISMATCH)

    def test_forged_dts_with_stale_digest_is_refused(self):
        base, _, forged = self._variants()
        stale = copy.deepcopy(base)
        for e in stale["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, stale).reason,
                         R_EVIDENCE_DIGEST_MISMATCH)


class TestN16TwoPinsSameIdDifferentEvidence(unittest.TestCase):
    def test_plan_refuses_the_second_pin(self):
        from tests.gate3.test_gen3_plan_pinning import plan_with
        base = binding_ref()
        other = copy.deepcopy(base)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        other["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, other)
        with self.assertRaises(ValueError):
            plan_with(other, {"r": base["evidence_digest"]})


class TestN17RevisionDigestCoversEvidence(unittest.TestCase):
    def test_two_evidences_yield_two_revision_digests(self):
        from tests.gate3.test_gen3_plan_pinning import plan_with
        base = binding_ref()
        other = copy.deepcopy(base)
        for e in other["validation_results"]:
            if e.get("check") == "C2_named_byte_binding":
                e["composition_offsets"] = [0, 0, 0, 41]
        other["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, other)
        a = plan_with(base, {"r": base["evidence_digest"]})
        b = plan_with(other, {"r": other["evidence_digest"]})
        self.assertNotEqual(a.digest, b.digest)


class TestN18N19DigestShape(unittest.TestCase):
    def test_absent(self):
        rec = binding_ref()
        rec.pop("evidence_digest")
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec).reason,
                         R_EVIDENCE_DIGEST_ABSENT)

    def test_malformed_shapes_are_absent(self):
        for bad in ("", "ABC", "b" * 63, "B" * 64, 123, None, ["b" * 64]):
            rec = binding_ref()
            rec["evidence_digest"] = bad
            self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec).reason,
                             R_EVIDENCE_DIGEST_ABSENT, repr(bad))


if __name__ == "__main__":
    unittest.main()
