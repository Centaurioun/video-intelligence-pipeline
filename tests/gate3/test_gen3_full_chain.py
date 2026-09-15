"""Honest synthetic full chain through the authority protocol (Spec §27 P14).

source -> refinement -> decision -> plan -> placement -> render -> mapping -> reverse mapping
-> verifier -> technical QC -> run evidence -> receipt.  Synthetic/non-production only.
"""
import json
import pathlib
import tempfile
import unittest

from gate3 import authority
from gate3.authority import (
    RECORD_KIND_REFINEMENT, RECORD_KIND_RUN_EVIDENCE, evidence_digest,
)
from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import scratch_dir
from gate3.plan import EditPlanRevision
from gate3.pts import PtsTable
from gate3.qc import QCReport
from gate3.rational import TimeBase
from gate3.receipt import measurement_record
from gate3.refinement import refine
from gate3.verify import run_verification
from tests.gate3.protocol_fixtures import TOOL, honest_measured


class TestHonestSyntheticChain(unittest.TestCase):
    def test_refinement_to_plan_to_verifier_to_qc(self):
        with scratch_dir("gen3-chain") as d:
            o, rec = honest_measured(out_name="chain.mp4", interval=(0, 50),
                                     attempt_id="att-chain", revision="rev-chain")
            from gate3.editorial import EditorialDecision
            decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "synthetic-1",
                                         rec["refinement_id"], 1, "ACCEPT", "synthetic structural",
                                         ["keep"], fixture_scope="SYNTHETIC_FIXTURE")
            # R-P23: the pin key IS the record's own refinement_id.  The plan's Step 1 text used the
            # literal key "r" while the authoritative producer emits "ref_<hash>"; `EditPlanRevision`
            # requires `refinement_key == refinement["refinement_id"]` (plan.py:74), so the literal
            # key contradicts the plan's own producer-derived fixture.
            rid = rec["refinement_id"]
            plan = EditPlanRevision("P", 1, [{"placement_id": "p1", "track": "V1"}],
                                    {rid: rec}, {rid: decision},
                                    source_revision_ids=["rev-chain"],
                                    plan_scope="SYNTHETIC_FIXTURE", policy_decision_ref=rid,
                                    pinned_evidence_digests={rid: rec["evidence_digest"]})
            self.assertTrue(plan.export_plan_structurally_valid)
            self.assertFalse(plan.export_eligible)

            att = run_verification(evidence_dir=d, subjects=[rec], container_path=o["path"],
                                   attempt_id="att-chain")["attestation"]
            self.assertEqual(att["agreement"], "AGREE")
            qc = QCReport(report_id="q", artifact_id="a", qc_scope="technical",
                          checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
                          supporting_evidence_refs=[rec["refinement_id"]],
                          verifier_attestation=att,
                          support_records={rec["refinement_id"]: rec},
                          source_content_digest=o["sha256"])
            self.assertEqual(qc.status, "PASS")

    def test_chain_evidence_is_recomputable_at_every_hop(self):
        with scratch_dir("gen3-chain-2") as d:
            o, rec = honest_measured(out_name="chain2.mp4", attempt_id="att-2", revision="rev-2")
            self.assertEqual(authority.assert_evidence_digest(RECORD_KIND_REFINEMENT, rec),
                             rec["evidence_digest"])
            att = run_verification(evidence_dir=d, subjects=[rec], container_path=o["path"],
                                   attempt_id="att-2")["attestation"]
            self.assertEqual(authority.assert_evidence_digest(
                authority.RECORD_KIND_ATTESTATION, att), att["evidence_digest"])

    def test_chain_remains_synthetic_and_non_production(self):
        with scratch_dir("gen3-chain-3") as d:
            o, rec = honest_measured(out_name="chain3.mp4")
            att = run_verification(evidence_dir=d, subjects=[rec], container_path=o["path"],
                                   attempt_id="att")["attestation"]
            self.assertIn("real-media execution", att["NOT_OBSERVED"])
            self.assertNotIn("production", json.dumps(att.get("observed_result", [])).lower())


class TestRunEvidenceToReceipt(unittest.TestCase):
    def test_collection_recomputes_and_derives_totals(self):
        from gate3.runmanifest import (build_module_execution_records, derive_module_totals)
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-x", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=0, outcome="PASS",
                          stdout="", stderr="")])
        self.assertEqual(authority.assert_evidence_digest(RECORD_KIND_RUN_EVIDENCE, doc),
                         doc["evidence_digest"])
        self.assertEqual(derive_module_totals(doc)["modules_passed"], 1)


if __name__ == "__main__":
    unittest.main()
