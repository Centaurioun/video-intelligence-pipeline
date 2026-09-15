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


if __name__ == "__main__":
    unittest.main()
