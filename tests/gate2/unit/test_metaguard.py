"""The protocol must be able to return the clean negative, and must not preselect."""
import unittest

from gate2.decision import Disposition
from gate2.metaguard import CLEAN_NEGATIVE, check_clean_negative_reachable

ALL = tuple(member.value for member in Disposition)


class TestMetaGuard(unittest.TestCase):
    def test_complete_protocol_passes(self):
        result = check_clean_negative_reachable(declared_dispositions=ALL,
                                                bounds={"duplicate_work_count": 0},
                                                observations_are_complete=True)
        self.assertTrue(result.reachable)
        self.assertIsNone(result.reason)

    def test_clean_negative_constant_is_BR1(self):
        self.assertEqual(CLEAN_NEGATIVE, "BR-1")

    def test_protocol_without_a_bound_fails(self):
        self.assertFalse(check_clean_negative_reachable(declared_dispositions=ALL, bounds={},
                                                        observations_are_complete=True).reachable)

    def test_protocol_missing_the_clean_negative_branch_fails(self):
        result = check_clean_negative_reachable(declared_dispositions=["BR-2", "BR-3"],
                                                bounds={"x": 1}, observations_are_complete=True)
        self.assertFalse(result.reachable)
        self.assertIn("BR-1", result.reason)

    def test_incomplete_observations_fail(self):
        self.assertFalse(check_clean_negative_reachable(declared_dispositions=ALL,
                                                        bounds={"x": 1},
                                                        observations_are_complete=False).reachable)

    def test_preselected_mechanism_is_rejected(self):
        result = check_clean_negative_reachable(declared_dispositions=ALL, bounds={"x": 1},
                                                observations_are_complete=True,
                                                requested_outcome="BR-8 persistence")
        self.assertFalse(result.reachable)
        self.assertIn("preselection", result.reason)
