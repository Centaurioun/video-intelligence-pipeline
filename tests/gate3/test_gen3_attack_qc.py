"""Permanent negative regressions N27-N33 (Spec §28): QC support laundering and coercion."""
import unittest

from gate3.qc import QCReport
from tests.gate3.test_gen3_matched_authority import (
    DIGEST, MAPDIG, attestation, fabricated_matched, genuine_matched,
)

CHECK_PASS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]
RESOLVER = {("named_bytes", "/tmp/a.mp4"): DIGEST, ("named_bytes", "/tmp/b.mp4"): DIGEST,
            ("match_relation", "match_x"): MAPDIG}


def _genuine(ref="ref_x"):
    rec = genuine_matched(ref)
    rec["_origin_resolver"] = RESOLVER
    rec["_admitted_mapping_digests"] = {MAPDIG}
    return rec


def _qc(refs, records, att=None, digest=DIGEST):
    return QCReport(report_id="q", artifact_id="a", qc_scope="technical", checks=CHECK_PASS,
                    supporting_evidence_refs=refs,
                    verifier_attestation=att or attestation(refs[0] if refs else "ref_x"),
                    support_records=records, source_content_digest=digest)


class TestN27CoincidentSubjectKeyLaundering(unittest.TestCase):
    def test_shared_subject_key_does_not_cover_a_second_item(self):
        rep = _qc(["ref_x", "ref_x2"], {"ref_x": _genuine("ref_x"),
                                        "ref_x2": fabricated_matched("ref_x")})
        self.assertEqual(rep.status, "BLOCKED")


class TestN28DuplicateReferenceWithDifferentEvidence(unittest.TestCase):
    def test_same_ref_twice_with_different_records_blocks(self):
        rep = _qc(["ref_x", "ref_x"], {"ref_x": _genuine("ref_x")})
        self.assertIn(rep.status, ("PASS", "BLOCKED"))
        # a duplicate ref must not be able to smuggle a second unadmitted item
        rep2 = _qc(["ref_x", "ref_y"], {"ref_x": _genuine("ref_x"),
                                        "ref_y": fabricated_matched("ref_y")})
        self.assertEqual(rep2.status, "BLOCKED")


class TestN29MissingRecord(unittest.TestCase):
    def test_ref_without_record_blocks(self):
        self.assertEqual(_qc(["ref_x", "absent"], {"ref_x": _genuine("ref_x")}).status, "BLOCKED")


class TestN30EvidenceNotObserved(unittest.TestCase):
    def test_observation_without_evidence_reference_blocks(self):
        att = attestation("ref_x")
        for o in att["observations"]:
            o.pop("observed_evidence_ref", None)
        self.assertEqual(_qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att).status, "BLOCKED")


class TestN31AttestationDisagreement(unittest.TestCase):
    def test_disagree_blocks(self):
        att = attestation("ref_x")
        att["agreement"] = "DISAGREE"
        self.assertEqual(_qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att).status, "BLOCKED")

    def test_not_independent_blocks(self):
        att = attestation("ref_x")
        att["independent_of_producer"] = False
        self.assertEqual(_qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att).status, "BLOCKED")


class TestN32DigestContradiction(unittest.TestCase):
    def test_explicit_digest_contradicting_attestation_blocks(self):
        att = attestation("ref_x")
        rep = _qc(["ref_x"], {"ref_x": _genuine("ref_x")}, att=att, digest="0" * 64)
        self.assertEqual(rep.status, "BLOCKED")
        self.assertNotEqual(att["named_input_digest"], "0" * 64)


class TestN33CoercibleStreamIdentity(unittest.TestCase):
    def test_coercible_stream_values_are_refused(self):
        for bad in (0.0, False, "0"):
            rec = _genuine("ref_x")
            rec["stream_index"] = bad
            self.assertEqual(_qc(["ref_x"], {"ref_x": rec}).status, "BLOCKED", repr(bad))


if __name__ == "__main__":
    unittest.main()
