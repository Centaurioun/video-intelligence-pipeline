"""Maturity is computed from evidence and fails closed."""
import unittest

from gate2.maturity import (
    M2_CRITERIA,
    M3_CRITERIA,
    M4,
    CriterionResult,
    MaturityError,
    evaluate_maturity,
)


def passing(criteria):
    return {name: CriterionResult(name, True, "evidence-present") for name in criteria}


class TestShape(unittest.TestCase):
    def test_criteria_sets_match_the_approved_design(self):
        self.assertEqual(len(M2_CRITERIA), 9)
        self.assertEqual(len(M3_CRITERIA), 8)
        self.assertEqual((M2_CRITERIA[0], M2_CRITERIA[-1]), ("M2-1", "M2-9"))
        self.assertEqual((M3_CRITERIA[0], M3_CRITERIA[-1]), ("M3-1", "M3-8"))

    def test_the_two_sets_are_disjoint(self):
        self.assertTrue(set(M2_CRITERIA).isdisjoint(M3_CRITERIA))


class TestEvaluation(unittest.TestCase):
    def test_missing_evidence_fails_closed_to_M1(self):
        report = evaluate_maturity({})
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertFalse(report.m2_passed)
        self.assertFalse(report.m3_passed)
        self.assertEqual(len(report.failed_criteria), 17)

    def test_M2_requires_every_M2_criterion(self):
        results = passing(M2_CRITERIA)
        results["M2-4"] = CriterionResult("M2-4", False, "frozen surface altered")
        report = evaluate_maturity(results)
        self.assertFalse(report.m2_passed)
        self.assertEqual(report.maturity, "M1_CONTRACTED")
        self.assertIn("M2-4", report.failed_criteria)

    def test_M2_passes_with_all_M2_criteria(self):
        report = evaluate_maturity(passing(M2_CRITERIA))
        self.assertTrue(report.m2_passed)
        self.assertEqual(report.maturity, "M2_SCAFFOLDED")

    def test_M3_requires_M2_first(self):
        report = evaluate_maturity(passing(M3_CRITERIA))
        self.assertFalse(report.m3_passed)
        self.assertEqual(report.maturity, "M1_CONTRACTED")

    def test_M3_passes_with_M2_and_all_M3_criteria(self):
        report = evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA))
        self.assertTrue(report.m3_passed)
        self.assertEqual(report.maturity, "M3_SYNTHETIC_READY")

    def test_synthetic_readiness_implies_no_deficit_no_mechanism_and_no_M4(self):
        report = evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA))
        self.assertFalse(report.reliability_deficit_observed)
        self.assertFalse(report.mechanism_justified)
        self.assertFalse(report.m4_ready)
        self.assertEqual(report.claims, ("M3_SYNTHETIC_READY",))

    def test_M4_can_never_be_claimed(self):
        with self.assertRaises(MaturityError):
            evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA),
                              requested_maturity=M4)

    def test_report_is_digested(self):
        report = evaluate_maturity(passing(M2_CRITERIA) | passing(M3_CRITERIA))
        self.assertEqual(len(report.to_dict()["report_digest"]), 64)
