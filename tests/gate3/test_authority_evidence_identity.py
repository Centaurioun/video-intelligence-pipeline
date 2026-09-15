"""Evidence identity -- same-ID/different-evidence distinguishability (Spec §15, ADJ-1)."""
import copy
import hashlib
import unittest

from gate3.authority import (
    R_EVIDENCE_DIGEST_ABSENT, R_EVIDENCE_DIGEST_MISMATCH, Refusal,
    assert_evidence_digest, canonical_json, evidence_digest, evidence_projection,
    RECORD_KIND_MAPPING, RECORD_KIND_REFINEMENT,
)

C2 = {
    "check": "C2_named_byte_binding",
    "derivation": "named_bytes_remeasured",
    "source_bytes_sha256": "a" * 64,
    "measured_stream_index": 0,
    "media_timescale": 1000,
    "nb_frames": 4,
    "pts_ticks": [0, 40, 80, 120],
    "ordinal_space": False,
    "has_b_frames": 1,
    "pts_equals_dts": False,
    "dts_evidence_required": True,
    "composition_offsets": [0, 0, 0, 40],
    "dts_ticks": [0, 40, 80, 120],
    "byte_authority": {"container_path": "/tmp/a.mp4", "measurement_artifact_path": None,
                       "selected_stream_index": None},
}


def record(dts_ticks=C2["dts_ticks"], digest_field=None):
    c2 = dict(C2)
    if dts_ticks is None:
        c2.pop("dts_ticks", None)
    else:
        c2["dts_ticks"] = list(dts_ticks)
    rec = {
        "refinement_id": "ref_constant",  # deliberately identical across variants
        "attempt_id": "att", "source_revision_id": "rev",
        "source_content_digest": "a" * 64, "stream_index": 0,
        "evidence_class": "MEASURED", "time_domain": "source_pts",
        "precision": "source-pts", "start_ticks": 0, "end_ticks": 80,
        "endpoint_semantics": "half_open", "end_is_stream_tail": False,
        "time_base": {"num": 1, "den": 1000},
        "method": {"tool": {"name": "t"}, "derivation": "pts_start_tick->pts_end_tick",
                   "retained_enumeration": True},
        "validation_results": [
            {"check": "T7_vfr_classification", "vfr": "CFR"},
            c2,
            {"check": "T8_dts_reorder_evidence", "result": "DTS_EVIDENCE_RECORDED"},
        ],
        "method_kind": "deterministic", "replay_availability": "replayable",
        "frame_ordinal_basis": None, "uncertainty": [],
        "produced_by_gate3_refinement_attempt": True,
    }
    if digest_field is not None:
        rec["evidence_digest"] = digest_field
    return rec


class TestProjectionShape(unittest.TestCase):
    def test_projection_never_contains_the_digest_field(self):
        rec = record(digest_field="b" * 64)
        self.assertNotIn("evidence_digest", evidence_projection(RECORD_KIND_REFINEMENT, rec))

    def test_projection_excludes_recomputable_status_entries(self):
        proj = evidence_projection(RECORD_KIND_REFINEMENT, record())
        self.assertNotIn("T7_vfr_classification", canonical_json(proj))
        self.assertNotIn("T8_dts_reorder_evidence", canonical_json(proj))

    def test_projection_includes_the_c2_binding_entry(self):
        proj = evidence_projection(RECORD_KIND_REFINEMENT, record())
        self.assertIn("C2_named_byte_binding", canonical_json(proj))

    def test_projection_excludes_custody_fields(self):
        proj = canonical_json(evidence_projection(RECORD_KIND_MAPPING, {
            "mapping_id": "m", "artifact_type": "mapping_artifact", "digest": "c" * 64,
            "parents": ["p"], "producer_attempt_id": "att", "retention": "run",
            "availability": "available", "hop": "source_pts_to_frame", "method": "identity",
            "mapping_form": "piecewise_segments", "params": {}, "validated_sample": [0, 1],
            "residual": 0, "reconstruction": False, "exactness": "exact",
        }))
        for custody in ("parents", "producer_attempt_id", "retention", "availability",
                        "artifact_type"):
            self.assertNotIn(f'"{custody}"', proj, custody)
        self.assertNotIn('"exactness"', proj)


class TestSameIdDifferentEvidence(unittest.TestCase):
    def test_identical_evidence_yields_identical_digest(self):
        self.assertEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                         evidence_digest(RECORD_KIND_REFINEMENT, record()))

    def test_deleting_dts_ticks_changes_the_digest(self):
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                            evidence_digest(RECORD_KIND_REFINEMENT, record(dts_ticks=None)))

    def test_forged_dts_ticks_change_the_digest(self):
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                            evidence_digest(RECORD_KIND_REFINEMENT, record(dts_ticks=[999999])))

    def test_reordered_enumeration_changes_the_digest(self):
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, record()),
                            evidence_digest(RECORD_KIND_REFINEMENT,
                                            record(dts_ticks=[40, 0, 80, 120])))

    def test_same_refinement_id_across_different_evidence(self):
        a, b = record(), record(dts_ticks=[999999])
        self.assertEqual(a["refinement_id"], b["refinement_id"])
        self.assertNotEqual(evidence_digest(RECORD_KIND_REFINEMENT, a),
                            evidence_digest(RECORD_KIND_REFINEMENT, b))

    def test_digest_is_64_lowercase_hex(self):
        d = evidence_digest(RECORD_KIND_REFINEMENT, record())
        self.assertEqual(len(d), 64)
        self.assertEqual(d, d.lower())
        int(d, 16)


class TestAssertEvidenceDigest(unittest.TestCase):
    def test_absent_is_refused(self):
        out = assert_evidence_digest(RECORD_KIND_REFINEMENT, record())
        self.assertIsInstance(out, Refusal)
        self.assertEqual(out.reason, R_EVIDENCE_DIGEST_ABSENT)

    def test_matching_is_accepted(self):
        rec = record()
        rec["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, rec)
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec),
                         rec["evidence_digest"])

    def test_mismatch_is_refused(self):
        rec = record(digest_field="b" * 64)
        out = assert_evidence_digest(RECORD_KIND_REFINEMENT, rec)
        self.assertEqual(out.reason, R_EVIDENCE_DIGEST_MISMATCH)

    def test_wrong_shape_is_absent_not_usable(self):
        for bad in ("", "ABC", "b" * 63, "B" * 64, 123, None):
            rec = record()
            rec["evidence_digest"] = bad
            out = assert_evidence_digest(RECORD_KIND_REFINEMENT, rec)
            self.assertEqual(out.reason, R_EVIDENCE_DIGEST_ABSENT, repr(bad))

    def test_tampering_with_evidence_after_the_fact_is_refused(self):
        rec = record()
        rec["evidence_digest"] = evidence_digest(RECORD_KIND_REFINEMENT, rec)
        tampered = copy.deepcopy(rec)
        for entry in tampered["validation_results"]:
            if entry.get("check") == "C2_named_byte_binding":
                entry.pop("dts_ticks", None)
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, tampered).reason,
                         R_EVIDENCE_DIGEST_MISMATCH)


if __name__ == "__main__":
    unittest.main()
