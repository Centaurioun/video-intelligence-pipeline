"""MEASURED admission composes the authority protocol; emitted records carry evidence_digest."""
import copy
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import (
    RECORD_KIND_REFINEMENT, R_EVIDENCE_DIGEST_MISMATCH, Refusal,
    assert_evidence_digest, evidence_digest,
)
from gate3.refinement import is_binding_eligible, is_structurally_eligible
from tests.gate3.protocol_fixtures import write_reorder, measured_reorder_record


class TestEmittedEvidenceDigest(unittest.TestCase):
    def test_measured_record_carries_evidence_digest(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        self.assertIn("evidence_digest", rec)
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, rec),
                         rec["evidence_digest"])

    def test_structural_and_binding_predicates_still_exist_and_differ(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        self.assertTrue(is_binding_eligible(rec))
        stripped = {k: v for k, v in rec.items() if k != "byte_authority"}
        for e in stripped["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e.pop("byte_authority", None)
        self.assertFalse(is_binding_eligible(stripped))

    def test_hand_written_record_without_origin_is_not_binding(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        forged = copy.deepcopy(rec)
        forged["evidence_digest"] = "0" * 64
        self.assertIsInstance(assert_evidence_digest(RECORD_KIND_REFINEMENT, forged), Refusal)

    def test_mutating_evidence_after_emission_breaks_the_digest(self):
        p = pathlib.Path(tempfile.mkdtemp()) / "r.mp4"
        write_reorder(p)
        rec = measured_reorder_record(p)
        tampered = copy.deepcopy(rec)
        for e in tampered["validation_results"]:
            if isinstance(e, dict) and e.get("check") == "C2_named_byte_binding":
                e["dts_ticks"] = [999999]
        self.assertEqual(assert_evidence_digest(RECORD_KIND_REFINEMENT, tampered).reason,
                         R_EVIDENCE_DIGEST_MISMATCH)


class TestSchemaUnchangedDiscipline(unittest.TestCase):
    def test_evidence_digest_is_added_as_an_optional_property(self):
        import json
        schema = json.load(open("schemas/gate3/refinement.json"))
        self.assertIn("evidence_digest", schema["properties"])
        self.assertNotIn("evidence_digest", schema["required"])
        self.assertIs(schema["additionalProperties"], False)


if __name__ == "__main__":
    unittest.main()
