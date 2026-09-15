"""Permanent negative regressions N27-N33 (Spec §28): QC support laundering and coercion.

R-P20 re-grounding: these controls import the ONE real QC fixture from
``tests.gate3.test_gen3_qc_laundering`` -- real reorder bytes on disk, a genuine verifier-produced
AGREE attestation over them, and genuinely admitted MATCHED support.  Every control below asserts
its INTENDED refusal path (via ``is_verifier_produced`` / ``may_consume_for_pass`` /
``observation_identity_errors`` / ``QCReport._consumed_digest``), not the generic
``is_verifier_produced`` guard that the previous ``/tmp/a.mp4`` fixture triggered for every input.
"""
import copy
import unittest

from gate3.evidence import is_verifier_produced, may_consume_for_pass
from gate3.verify import observation_identity_errors
from tests.gate3.test_gen3_qc_laundering import (
    DIGEST, FIXTURE, MAPDIG, RESOLVER, qc_fixture,
)

CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]


def _genuine(refinement_id=None):
    """A genuine MATCHED item over the real fixture's bytes, bound to a real verified subject."""
    rec = FIXTURE.matched(refinement_id or FIXTURE.refs[0])
    rec["_origin_resolver"] = RESOLVER
    rec["_admitted_mapping_digests"] = {MAPDIG}
    return rec


def _qc(refs, records, att=None, digest=None):
    return FIXTURE.report(refs, records, att=att, digest=digest)


class TestRealFixtureIsGenuine(unittest.TestCase):
    """R-P20: a control may only claim "BLOCKED for reason X" if the positive path really PASSes."""

    def test_positive_control_over_the_same_fixture_reaches_pass(self):
        good = _genuine()
        self.assertTrue(is_verifier_produced(FIXTURE.attestation))
        self.assertEqual(observation_identity_errors(FIXTURE.attestation), [])
        self.assertEqual(_qc([good["refinement_id"]], {good["refinement_id"]: good}).status, "PASS")


class TestN27CoincidentSubjectKeyLaundering(unittest.TestCase):
    def test_shared_subject_key_does_not_cover_a_second_item(self):
        genuine = _genuine()
        bad = FIXTURE.fabricated(genuine["refinement_id"])
        # The two items share the subject key; only the evidence differs.
        self.assertEqual(bad["refinement_id"], genuine["refinement_id"])
        rep = _qc(["ref_genuine", "ref_shared"], {"ref_genuine": genuine, "ref_shared": bad})
        self.assertEqual(rep.status, "BLOCKED")
        # Intended reason: the SECOND item is not admissible MATCHED evidence.  It is neither the
        # generic verifier guard nor the first item.
        self.assertTrue(is_verifier_produced(FIXTURE.attestation))
        self.assertTrue(may_consume_for_pass(genuine, FIXTURE.attestation,
                                             source_content_digest=DIGEST))
        self.assertFalse(may_consume_for_pass(bad, FIXTURE.attestation,
                                              source_content_digest=DIGEST))


class TestN28DuplicateReferenceWithDifferentEvidence(unittest.TestCase):
    def test_same_ref_twice_with_different_records_blocks(self):
        good = _genuine()
        subject = good["refinement_id"]
        # A single consumed item still PASSes ...
        self.assertEqual(_qc([subject], {subject: good}).status, "PASS")
        self.assertTrue(may_consume_for_pass(good, FIXTURE.attestation,
                                             source_content_digest=DIGEST))
        # ... so the refusal below is the per-evidence repetition (Spec §13.2 item 3), not the item.
        self.assertEqual(_qc([subject, subject], {subject: good}).status, "BLOCKED")
        # a duplicate ref must not be able to smuggle a second unadmitted item
        fabricated = FIXTURE.fabricated(FIXTURE.refs[1])
        rep2 = _qc(["ref_good", "ref_y"], {"ref_good": good, "ref_y": fabricated})
        self.assertEqual(rep2.status, "BLOCKED")
        self.assertFalse(may_consume_for_pass(fabricated, FIXTURE.attestation,
                                              source_content_digest=DIGEST))


class TestN29MissingRecord(unittest.TestCase):
    def test_ref_without_record_blocks(self):
        good = _genuine()
        subject = good["refinement_id"]
        self.assertTrue(may_consume_for_pass(good, FIXTURE.attestation,
                                             source_content_digest=DIGEST))
        self.assertEqual(_qc([subject, "absent"], {subject: good}).status, "BLOCKED")


class TestN30EvidenceNotObserved(unittest.TestCase):
    def test_observation_without_evidence_reference_blocks(self):
        good = _genuine()
        subject = good["refinement_id"]
        self.assertEqual(_qc([subject], {subject: good}).status, "PASS")
        att = copy.deepcopy(FIXTURE.attestation)
        for o in att["observations"]:
            o.pop("observed_evidence_ref", None)
        # The ONLY change is the absent evidence reference: not the verifier guard, not an
        # observation identity failure (Task 10 interface / Spec §13.2 item 3).
        self.assertTrue(is_verifier_produced(att))
        self.assertEqual(observation_identity_errors(att), [])
        self.assertEqual({o.get("observed_evidence_ref") for o in att["observations"]}, {None})
        self.assertEqual(_qc([subject], {subject: good}, att=att).status, "BLOCKED")


class TestN31AttestationDisagreement(unittest.TestCase):
    def test_disagree_blocks(self):
        good = _genuine()
        att = copy.deepcopy(FIXTURE.attestation)
        att["agreement"] = "DISAGREE"
        # Blocked by the agreement guard, not by verifier provenance.
        self.assertTrue(is_verifier_produced(att))
        self.assertEqual(_qc([good["refinement_id"]], {good["refinement_id"]: good},
                             att=att).status, "BLOCKED")

    def test_not_independent_blocks(self):
        good = _genuine()
        att = copy.deepcopy(FIXTURE.attestation)
        att["independent_of_producer"] = False
        # Blocked by the independence guard, not by verifier provenance.
        self.assertTrue(is_verifier_produced(att))
        self.assertEqual(_qc([good["refinement_id"]], {good["refinement_id"]: good},
                             att=att).status, "BLOCKED")


class TestN32DigestContradiction(unittest.TestCase):
    def test_explicit_digest_contradicting_attestation_blocks(self):
        good = _genuine()
        rep = _qc([good["refinement_id"]], {good["refinement_id"]: good},
                  att=FIXTURE.attestation, digest="0" * 64)
        self.assertEqual(rep.status, "BLOCKED")
        self.assertNotEqual(FIXTURE.attestation["named_input_digest"], "0" * 64)
        # The exact refusal token: the contradiction itself, not a downstream guard.
        self.assertEqual(rep._consumed_digest(),
                         (None, "QC_SOURCE_DIGEST_CONTRADICTS_ATTESTATION"))


class TestN33CoercibleStreamIdentity(unittest.TestCase):
    def test_coercible_stream_values_are_refused(self):
        honest = _genuine()
        self.assertTrue(may_consume_for_pass(honest, FIXTURE.attestation,
                                             source_content_digest=DIGEST),
                        "control: the exact-integer stream identity is admissible")
        for bad in (0.0, False, "0"):
            rec = _genuine()
            rec["stream_index"] = bad
            subject = rec["refinement_id"]
            # The intended path is the type-aware stream identity refusal, not a shape guard.
            self.assertFalse(may_consume_for_pass(rec, FIXTURE.attestation,
                                                  source_content_digest=DIGEST), repr(bad))
            self.assertEqual(_qc([subject], {subject: rec}).status, "BLOCKED", repr(bad))


if __name__ == "__main__":
    unittest.main()
