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

    def test_errno8_is_not_classified_as_capacity_from_its_signals(self):
        from gate2.discrimination import errno8_verdict
        self.assertEqual(errno8_verdict(), "NOT_CAPACITY")

    def test_errno8_would_be_capacity_if_the_resource_were_named_and_bounded(self):
        from gate2.discrimination import errno8_verdict
        self.assertEqual(
            errno8_verdict({"named_resource": True, "bounded": True,
                            "coverage_complete": True, "resolver_errno": True}),
            "CAPACITY")

    def test_there_are_at_least_seven_cases(self):
        self.assertGreaterEqual(len(DISCRIMINATION_CASES), 7)


class TestDerivedClassification(unittest.TestCase):
    """The class must be DERIVED from signals, not read from the declared label."""

    def test_every_case_derives_its_declared_class_from_its_positive_signals(self):
        from gate2.decision import classify_signals
        for case in DISCRIMINATION_CASES:
            self.assertIs(classify_signals(case.positive_signals), case.deficit_class,
                          msg=case.case_id)

    def test_every_false_suggestion_set_derives_to_a_different_class(self):
        from gate2.decision import classify_signals
        for case in DISCRIMINATION_CASES:
            self.assertIsNot(classify_signals(case.false_signals), case.deficit_class,
                             msg=case.case_id)

    def test_flipping_one_signal_changes_the_derived_class(self):
        from gate2.decision import DeficitClass, classify_signals
        case = next(c for c in DISCRIMINATION_CASES if c.deficit_class is DeficitClass.C4)
        flipped = dict(case.positive_signals) | {"divergent_state": False}
        self.assertIsNot(classify_signals(flipped), DeficitClass.C4)

    def test_a_case_declaring_the_wrong_class_is_not_detected(self):
        from gate2.decision import DeficitClass
        from gate2.discrimination import DiscriminationCase, run_discrimination
        wrong = DiscriminationCase("wrong", DeficitClass.C1, "e", "f", "d",
                                   {"named_resource": False, "bounded": False},
                                   {"named_resource": True, "bounded": True})
        self.assertFalse(run_discrimination(wrong).positive_detected)
