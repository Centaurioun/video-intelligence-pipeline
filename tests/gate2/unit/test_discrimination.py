"""Every deficit class C1-C7 gets a positive case and a false-suggestion case."""
import unittest

from gate2.decision import DeficitClass
from gate2.discrimination import DISCRIMINATION_CASES, run_discrimination


class TestDiscrimination(unittest.TestCase):
    def test_every_deficit_class_has_a_case(self):
        covered = {case.deficit_class for case in DISCRIMINATION_CASES}
        self.assertEqual(covered, set(DeficitClass))

    def test_every_case_carries_both_a_positive_and_a_false_suggestion(self):
        for case in DISCRIMINATION_CASES:
            self.assertTrue(case.establishing_pattern, msg=case.deficit_class.value)
            self.assertTrue(case.false_suggestion, msg=case.deficit_class.value)
            self.assertTrue(case.distinguisher, msg=case.deficit_class.value)

    def test_every_case_passes_its_own_discrimination(self):
        for case in DISCRIMINATION_CASES:
            result = run_discrimination(case)
            self.assertTrue(result.positive_detected, msg=case.deficit_class.value)
            self.assertTrue(result.false_suggestion_rejected, msg=case.deficit_class.value)

    def test_the_errno8_case_is_owned_by_capacity_with_the_observability_discriminator(self):
        case = next(c for c in DISCRIMINATION_CASES if c.case_id == "errno8_as_capacity")
        self.assertIs(case.deficit_class, DeficitClass.C1)
        self.assertIn("observability", case.distinguisher.casefold())

    def test_there_are_at_least_seven_cases(self):
        self.assertGreaterEqual(len(DISCRIMINATION_CASES), 7)
