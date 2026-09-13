"""BR-1..BR-9 dispositions, C1..C7 classes, nine mechanisms, none adopted."""
import unittest

from gate2.decision import MECHANISM_BY_CLASS, MECHANISMS, DeficitClass, Disposition, decide
from gate2.measure import Measurement


def measured(metric_id, value):
    return Measurement.measured(metric_id=metric_id, value=value, unit="count",
                                derivation="synthetic ledger")


def run(**overrides):
    kwargs = dict(bounds={"x": 10}, observations={"x": measured("x", 1)},
                  classification={"x": DeficitClass.C2}, protocol_valid=True)
    kwargs.update(overrides)
    return decide(**kwargs)


class TestBranches(unittest.TestCase):
    def test_clean_negative_BR1_is_the_default_and_justifies_nothing(self):
        result = run()
        self.assertIs(result.disposition, Disposition.NO_DEFICIT_OBSERVED)
        self.assertFalse(result.mechanism_eligible)
        self.assertIsNone(result.smallest_missing_mechanism)
        self.assertTrue(all(row["adoption"] is False for row in result.mechanisms))

    def test_unmet_precondition_yields_BR9(self):
        self.assertIs(run(unmet_preconditions=("P6",)).disposition,
                      Disposition.PRECONDITION_UNMET)

    def test_denied_policy_yields_BR2(self):
        self.assertIs(run(policy_decision="DENY").disposition,
                      Disposition.RUN_INVALID_POLICY_OR_IDENTITY)

    def test_invalid_protocol_yields_BR3(self):
        self.assertIs(run(protocol_valid=False).disposition, Disposition.PROTOCOL_INVALID)

    def test_non_reproduced_crossing_yields_BR4(self):
        self.assertIs(run(observations={"x": measured("x", 99)}, crossing_reproduced=False).disposition,
                      Disposition.DEFICIT_NOT_REPRODUCED)

    def test_ambiguous_classification_yields_BR5(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": (DeficitClass.C1, DeficitClass.C2)},
                     crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.CLASSIFICATION_AMBIGUOUS)

    def test_unmapped_class_yields_BR6(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": DeficitClass.C1}, crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.NO_MECHANISM_MAPPED)

    def test_missing_carrier_yields_BR7(self):
        result = run(observations={"x": Measurement.not_observed(metric_id="x",
                                                                 reason="no carrier exists")},
                     classification={"x": DeficitClass.C7})
        self.assertIs(result.disposition, Disposition.INSUFFICIENT_OBSERVABILITY)

    def test_observability_class_yields_BR7_even_after_crossing(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": DeficitClass.C7}, crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.INSUFFICIENT_OBSERVABILITY)

    def test_mapped_reproduced_deficit_yields_BR8_without_adoption(self):
        result = run(observations={"x": measured("x", 99)},
                     classification={"x": DeficitClass.C3}, crossing_reproduced=True)
        self.assertIs(result.disposition, Disposition.MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION)
        self.assertTrue(result.mechanism_eligible)
        self.assertEqual(result.smallest_missing_mechanism, "persistence")
        self.assertTrue(all(row["adoption"] is False for row in result.mechanisms))


class TestMechanismDiscipline(unittest.TestCase):
    def test_exactly_nine_mechanisms_in_declared_order(self):
        self.assertEqual(len(MECHANISMS), 9)
        self.assertEqual([row["mechanism"] for row in run().mechanisms], list(MECHANISMS))

    def test_every_class_maps_to_at_most_one_mechanism(self):
        for deficit_class in DeficitClass:
            self.assertLessEqual(len(MECHANISM_BY_CLASS.get(deficit_class, ())), 1,
                                 msg=deficit_class.value)

    def test_observability_maps_to_no_mechanism(self):
        self.assertEqual(MECHANISM_BY_CLASS[DeficitClass.C7], ())

    def test_document_carries_a_digest_and_a_known_disposition_code(self):
        document = run().to_dict()
        self.assertEqual(len(document["disposition_digest"]), 64)
        self.assertEqual(document["disposition"], "BR-1")
