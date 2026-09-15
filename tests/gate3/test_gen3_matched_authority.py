"""MATCHED support requires BOTH subject evidence and an attributable match artifact (R-9)."""
import unittest

from gate3.evidence import may_consume_for_pass, matched_support_authority
from gate3.authority import ORIGIN_MATCH_RELATION, ORIGIN_NAMED_BYTES

DIGEST = "a" * 64
MAPDIG = "b" * 64


def attestation(subject_ref, digest=DIGEST):
    return {
        "attestation_id": "att_" + "0" * 16, "verifier_attempt_id": "att",
        "verifier_entry_point_id": "gate3.verify:re-derivation",
        "producing_entry_point_ids": ["gate3.refinement:refine"],
        "named_inputs": ["/tmp/a.mp4"], "named_input_digest": digest,
        "method": "re-derive-source-pts-stream-tail-from-container",
        "configuration_digest": "gate3-default",
        "tool_and_runtime_identity": {"verifier": "gate3.verify:re-derivation"},
        "observations": [{"refinement_id": subject_ref, "measured_source_digest": digest,
                          "measured_stream_index": 0, "source_bytes_match": True,
                          "stream_identity_matches": True, "endpoints_are_pts_members": True,
                          "tail_matches_measured_tail": None,
                          "observed_evidence_ref": DIGEST}],
        "observed_result": [], "subject_assertion_refs": [subject_ref],
        "agreement": "AGREE", "independent_of_producer": True, "residual": 0,
        "NOT_OBSERVED": ["real-media execution"],
    }


def fabricated_matched(subject_ref="ref_x"):
    """The exact GEN2-BLK-1 nine-scalar caller-authored record."""
    return {"refinement_id": subject_ref, "evidence_class": "MATCHED",
            "method_kind": "deterministic", "replay_availability": "replayable",
            "source_content_digest": DIGEST, "stream_index": 0, "start": 0, "end": 50,
            "time_domain": "source_pts"}


def genuine_matched(subject_ref="ref_x"):
    return {"refinement_id": subject_ref, "evidence_class": "MATCHED",
            "method_kind": "deterministic", "replay_availability": "replayable",
            "source_content_digest": DIGEST, "stream_index": 0, "start": 0, "end": 50,
            "time_domain": "source_pts",
            "subject_origins": [{"kind": ORIGIN_NAMED_BYTES, "ref": "/tmp/a.mp4"},
                                {"kind": ORIGIN_NAMED_BYTES, "ref": "/tmp/b.mp4"}],
            "origin": {"kind": ORIGIN_MATCH_RELATION, "ref": "match_x"},
            "match_relation_ref": "match_x", "mapping_artifact_ref": "map-1",
            "mapping_evidence_digest": MAPDIG, "subjects": ["ref_a", "ref_b"],
            "relation": "DUPLICATE"}


class TestFabricatedMatchedIsRefused(unittest.TestCase):
    def test_nine_scalar_record_is_not_admitted(self):
        out = matched_support_authority(fabricated_matched(), origin_resolver={},
                                        admitted_mapping_digests={MAPDIG})
        self.assertFalse(out.admitted)

    def test_nine_scalar_record_cannot_reach_pass(self):
        att = attestation("ref_x")
        self.assertFalse(may_consume_for_pass(fabricated_matched(), att,
                                              source_content_digest=DIGEST))


class TestRelabelIsRefused(unittest.TestCase):
    def test_measured_record_relabelled_matched_is_not_admitted(self):
        """A byte-bound MEASURED/C2 record relabelled MATCHED has no match artifact."""
        relabelled = fabricated_matched()
        relabelled["validation_results"] = [{"check": "C2_named_byte_binding",
                                             "derivation": "named_bytes_remeasured"}]
        out = matched_support_authority(relabelled, origin_resolver={},
                                        admitted_mapping_digests=set())
        self.assertFalse(out.admitted)


class TestGenuineMatchedIsAdmitted(unittest.TestCase):
    def test_subject_origins_plus_match_artifact_is_admitted(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertTrue(out.admitted)
        self.assertIsNotNone(out.origin)

    def test_pass_is_reachable_for_genuine_matched(self):
        """The positive control must use a GENUINE attestation.

        The module-level ``attestation()`` helper names ``/tmp/a.mp4`` with a fabricated digest, so
        ``is_verifier_produced`` -> ``_named_inputs_digest_ok`` re-hashes those bytes and returns
        ``False``: no record (honest or fabricated) can reach ``may_consume_for_pass`` through it.
        A reachable positive control therefore needs real fixture bytes and a real AGREE
        attestation, with the match artifact origin and mapping digest genuinely admitted.
        """
        from gate3.container import parse_iso_bmff_timing
        from gate3.fixturegen import generate_fixture, scratch_dir
        from gate3.pts import PtsTable
        from gate3.rational import TimeBase
        from gate3.refinement import refine
        from gate3.verify import run_verification

        with scratch_dir("gen3-t8-genuine") as d:
            o = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            m = parse_iso_bmff_timing(o["path"])
            table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
            subject = refine(table, (0, 50), attempt_id="gen3-t8-genuine",
                             tool_identity={"name": "g3-t8", "version": "0.1"},
                             time_domain="source_pts", precision="source-pts",
                             source_revision_id="rev", source_content_digest=o["sha256"],
                             stream_index=0, container_path=o["path"])
            att = run_verification(evidence_dir=d, subjects=[subject],
                                   container_path=o["path"])["attestation"]
            self.assertEqual(att["agreement"], "AGREE")
            resolver = {("named_bytes", "/tmp/a.mp4"): o["sha256"],
                        ("named_bytes", "/tmp/b.mp4"): o["sha256"],
                        ("match_relation", "match_x"): MAPDIG}
            rec = genuine_matched(subject_ref=subject["refinement_id"])
            rec["source_content_digest"] = o["sha256"]
            self.assertTrue(
                matched_support_authority(rec, origin_resolver=resolver,
                                          admitted_mapping_digests={MAPDIG}).admitted
            )
            rec["_origin_resolver"] = resolver
            rec["_admitted_mapping_digests"] = {MAPDIG}
            self.assertTrue(may_consume_for_pass(rec, att, source_content_digest=o["sha256"]),
                            "a genuinely attributable MATCHED support item must reach PASS")

    def test_unresolvable_subject_origin_is_refused(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertFalse(out.admitted)

    def test_unresolvable_match_artifact_is_refused(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests={MAPDIG})
        self.assertFalse(out.admitted)

    def test_mapping_digest_not_admitted_is_refused(self):
        resolver = {("named_bytes", "/tmp/a.mp4"): DIGEST,
                    ("named_bytes", "/tmp/b.mp4"): DIGEST,
                    ("match_relation", "match_x"): MAPDIG}
        out = matched_support_authority(genuine_matched(), origin_resolver=resolver,
                                        admitted_mapping_digests=set())
        self.assertFalse(out.admitted)


class TestGenuineAttestationExploitReproduction(unittest.TestCase):
    """The GEN2-BLK-1 exploit needs a GENUINE attestation, not the synthetic one above.

    ``attestation()`` above names ``/tmp/a.mp4`` and a fabricated digest, so
    ``is_verifier_produced`` -> ``_named_inputs_digest_ok`` re-hashes the named bytes and returns
    ``False``.  The record is therefore refused one guard EARLIER than the ``MATCHED`` exemption,
    and the plan's predicted ``test_nine_scalar_record_cannot_reach_pass`` failure cannot occur.
    The exploit is only reachable once the subject is genuinely attested: then the nine-scalar
    record rides the old unconditional ``return True``.
    """

    def _genuine_attested_subject(self, d):
        from gate3.container import parse_iso_bmff_timing
        from gate3.fixturegen import generate_fixture
        from gate3.pts import PtsTable
        from gate3.rational import TimeBase
        from gate3.refinement import refine
        from gate3.verify import run_verification

        o = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
        m = parse_iso_bmff_timing(o["path"])
        table = PtsTable(TimeBase(1, m["media_timescale"]), m["pts_ticks"])
        subject = refine(table, (0, 50), attempt_id="gen3-t8", tool_identity={"name": "g3-t8", "version": "0.1"},
                         time_domain="source_pts", precision="source-pts",
                         source_revision_id="rev", source_content_digest=o["sha256"],
                         stream_index=0, container_path=o["path"])
        att = run_verification(evidence_dir=d, subjects=[subject],
                               container_path=o["path"])["attestation"]
        self.assertEqual(att["agreement"], "AGREE", "fixture must yield a genuine AGREE attestation")
        self.assertTrue(att["independent_of_producer"])
        return o, subject, att

    def test_nine_scalar_record_cannot_reach_pass_with_genuine_attestation(self):
        """RED at the base SHA: the old exemption returned ``True`` for this record."""
        from gate3.fixturegen import scratch_dir

        with scratch_dir("gen3-t8-exploit") as d:
            o, subject, att = self._genuine_attested_subject(d)
            fabricated = fabricated_matched(subject_ref=subject["refinement_id"])
            fabricated["source_content_digest"] = o["sha256"]
            self.assertFalse(
                may_consume_for_pass(fabricated, att, source_content_digest=o["sha256"]),
                "GEN2-BLK-1: a nine-scalar caller-authored MATCHED record must not reach technical PASS",
            )

    def test_measured_relabel_cannot_reach_pass_with_genuine_attestation(self):
        """R-9: the byte-bound MEASURED/C2 subject relabelled ``MATCHED`` is refused."""
        from gate3.fixturegen import scratch_dir

        with scratch_dir("gen3-t8-relabel") as d:
            o, subject, att = self._genuine_attested_subject(d)
            self.assertTrue(
                may_consume_for_pass(subject, att, source_content_digest=o["sha256"]),
                "the honest MEASURED subject itself remains admissible",
            )
            relabelled = dict(subject, evidence_class="MATCHED")
            self.assertFalse(
                may_consume_for_pass(relabelled, att, source_content_digest=o["sha256"]),
                "R-9: relabelling a byte-bound MEASURED record must not confer MATCHED authority",
            )


if __name__ == "__main__":
    unittest.main()
