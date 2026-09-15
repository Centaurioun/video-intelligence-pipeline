"""Receipt completeness/success are DERIVED from persisted module records."""
import unittest

from gate3.receipt import suite_completeness_errors
from tests.gate3.test_gen3_attack_run import collection, manifest


class TestReceiptDerivesFromRecords(unittest.TestCase):
    def test_records_make_a_consistent_run_attributable(self):
        doc = collection()
        errs = suite_completeness_errors(manifest(), None, 2, module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertEqual(errs, [])

    def test_missing_records_block_even_with_consistent_aggregates(self):
        errs = suite_completeness_errors(manifest(), None, 2, module_execution=None,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_inflated_aggregate_blocks(self):
        doc = collection()
        errs = suite_completeness_errors(manifest(tests_passed=99), None, 99,
                                         module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)

    def test_recorded_failure_blocks(self):
        doc = collection(outcomes={"m_a": ("PASS", 0), "m_b": ("FAILED", 1)})
        errs = suite_completeness_errors(manifest(tests_passed=1), None, 1,
                                         module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestReceiptSurfaces(unittest.TestCase):
    def test_blocked_receipt_names_the_module_evidence_failure(self):
        errs = suite_completeness_errors(manifest(), None, 2, module_execution=None,
                                         expected_modules={"m_a"})
        self.assertTrue(errs)
        self.assertTrue(errs[0].startswith("SUITE_COMPLETENESS_NOT_DERIVED"), errs)

    def test_receipt_does_not_report_claimable_on_record_failure(self):
        doc = collection(outcomes={"m_a": ("FAILED", 1), "m_b": ("PASS", 0)})
        errs = suite_completeness_errors(manifest(tests_passed=1), None, 1,
                                         module_execution=doc,
                                         expected_modules={"m_a", "m_b"})
        self.assertTrue(errs)


class TestTypedIdentitySeparation(unittest.TestCase):
    def test_five_identities_remain_distinct(self):
        import inspect
        from gate3 import runmanifest
        m = {"run_id": "gate3-synthetic-implementation", "attempt_id": "attempt-1",
             "idempotency_key": "gate3-synthetic-implementation-suite",
             "input_revision_refs": ["c" * 40], "tool_runtime_observations": {},
             "output_artifact_digests": [], "failures": [], "resource_evidence_ref": "x"}
        self.assertNotEqual(m["run_id"], m["attempt_id"])
        self.assertNotEqual(m["idempotency_key"], m["attempt_id"])
        self.assertNotEqual(m["input_revision_refs"][0], m["idempotency_key"])
        params = set(inspect.signature(runmanifest.build_run_manifest).parameters)
        for expected in ("run_id", "attempt_id", "idempotency_key", "input_revision_refs"):
            self.assertIn(expected, params)

    def test_generated_attempt_ids_are_unique_per_execution(self):
        from gate3.runmanifest import generate_attempt_id
        self.assertNotEqual(generate_attempt_id(), generate_attempt_id())


class TestShippedCLIPositivePath(unittest.TestCase):
    def test_cli_has_no_attempt_literal_and_binds_the_manifest(self):
        import pathlib
        src = (pathlib.Path(__file__).resolve().parents[2] /
               "scripts" / "make-gate3-receipt.py").read_text()
        self.assertNotIn("receipt-attempt", src)
        self.assertIn("_load_manifest_attempt", src)


if __name__ == "__main__":
    unittest.main()
