"""Every fault class is classified exactly once; every harnessed class is repeatable."""
import unittest

from gate2.branch_closure import REPRESENTATIVE_PAYLOADS, branch_closure_register
from gate2.faults import (
    FAULT_CLASSES,
    HARNESSED,
    NOT_YET_HARNESSED,
    UNREACHABLE_TODAY,
    inject,
)


class TestCoverage(unittest.TestCase):
    def test_register_covers_every_class_exactly_once(self):
        register = branch_closure_register()
        self.assertEqual(len(register), 13)
        self.assertEqual(tuple(sorted(row["fault_class"] for row in register)),
                         tuple(sorted(fault_class.value for fault_class in FAULT_CLASSES)))

    def test_every_harnessed_class_has_a_representative_payload(self):
        for fault_class in HARNESSED:
            self.assertIn(fault_class, REPRESENTATIVE_PAYLOADS, msg=fault_class.value)

    def test_no_unharnessed_class_has_a_payload(self):
        for fault_class in tuple(NOT_YET_HARNESSED) + tuple(UNREACHABLE_TODAY):
            self.assertNotIn(fault_class, REPRESENTATIVE_PAYLOADS, msg=fault_class.value)

    def test_every_harnessed_class_is_repeatable(self):
        for fault_class, payload in REPRESENTATIVE_PAYLOADS.items():
            self.assertEqual(inject(fault_class, payload).to_dict(),
                             inject(fault_class, payload).to_dict(), msg=fault_class.value)

    def test_no_harnessed_class_reports_false_success(self):
        for fault_class, payload in REPRESENTATIVE_PAYLOADS.items():
            self.assertFalse(inject(fault_class, payload).false_success, msg=fault_class.value)

    def test_register_records_a_reason_for_every_unharnessed_class(self):
        register = branch_closure_register()
        for row in register:
            if row["register"] != "HARNESSED":
                self.assertTrue(row["reason"], msg=row["fault_class"])
