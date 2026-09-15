"""One attempt-bound per-module execution collection; aggregates are DERIVED (Spec §17)."""
import copy
import unittest

from gate3 import authority
from gate3.authority import RECORD_KIND_RUN_EVIDENCE, assert_evidence_digest, evidence_digest
from gate3.runmanifest import (
    MODULE_OUTCOMES, build_module_execution_records, derive_module_totals,
    module_execution_errors, record_digest,
)
from tests.gate3.test_gen3_attack_run import collection, manifest


class TestProducer(unittest.TestCase):
    def test_record_carries_attempt_bound_digest(self):
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-1", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=0, outcome="PASS",
                          stdout="ok", stderr="")])
        rec = doc["records"][0]
        self.assertEqual(rec["record_digest"], record_digest(attempt_id="att-1", record=rec))
        self.assertEqual(rec["outcome"], "PASS")

    def test_outputs_are_digested_not_persisted_raw(self):
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-1", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=1,
                          outcome="FAILED", stdout="x" * 10, stderr="y" * 10)])
        rec = doc["records"][0]
        self.assertNotIn("stdout", rec)
        self.assertIn("stdout_sha256", rec)

    def test_collection_carries_a_recomputable_evidence_digest(self):
        doc = build_module_execution_records(
            run_id="r", attempt_id="att-1", idempotency_key="k", candidate_revision="c" * 40,
            records=[dict(module="m_a", phase="B", executed=True, returncode=0, outcome="PASS",
                          stdout="", stderr="")])
        self.assertEqual(assert_evidence_digest(RECORD_KIND_RUN_EVIDENCE, doc),
                         doc["evidence_digest"])

    def test_unknown_outcome_is_rejected(self):
        with self.assertRaises(ValueError):
            build_module_execution_records(
                run_id="r", attempt_id="a", idempotency_key="k", candidate_revision="c" * 40,
                records=[dict(module="m", phase="B", executed=True, returncode=0,
                              outcome="MAYBE", stdout="", stderr="")])

    def test_outcomes_vocabulary(self):
        self.assertEqual(set(MODULE_OUTCOMES),
                         {"PASS", "FAILED", "TIMEOUT", "SKIPPED", "WALL_CLOCK_EXCEEDED"})


class TestDerivation(unittest.TestCase):
    def test_totals_are_derived_from_records(self):
        doc = collection(modules=("m_a", "m_b", "m_c"),
                         outcomes={"m_a": ("PASS", 0), "m_b": ("FAILED", 1),
                                   "m_c": ("PASS", 0)})
        totals = derive_module_totals(doc)
        self.assertEqual(totals["modules_executed"], 3)
        self.assertEqual(totals["modules_passed"], 2)
        self.assertEqual(totals["failures"], ["m_b"])

    def test_aggregate_cross_check_disagreement_is_refused(self):
        doc = collection()
        errs = module_execution_errors(doc, manifest(tests_passed=99),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(any("PASS_COUNT" in e or "NOT_ATTRIBUTABLE" in e for e in errs), errs)


class TestFailClosed(unittest.TestCase):
    def test_missing_collection(self):
        errs = module_execution_errors(None, manifest(), expected_modules={"m_a"})
        self.assertTrue(errs)

    def test_empty_records(self):
        doc = collection()
        doc["records"] = []
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a"})
        self.assertTrue(errs)

    def test_module_in_inventory_without_record(self):
        errs = module_execution_errors(collection(modules=("m_a",)), manifest(),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_duplicate_records(self):
        doc = collection()
        doc = copy.deepcopy(doc)
        doc["records"].append(dict(doc["records"][0]))
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_wrong_attempt(self):
        errs = module_execution_errors(collection(attempt="other"), manifest(attempt="att-1"),
                                       expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_tampered_record_after_the_fact(self):
        doc = collection()
        doc["records"][0]["returncode"] = 1
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_tampered_collection_evidence(self):
        doc = collection()
        doc["candidate_revision"] = "d" * 40
        errs = module_execution_errors(doc, manifest(), expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


if __name__ == "__main__":
    unittest.main()
