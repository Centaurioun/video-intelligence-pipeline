import unittest
from supervisor import supervise


class SupervisorTests(unittest.TestCase):
    def test_recovers_and_stops_with_parent(self):
        events = []
        def check():
            events.append("check")
            if len(events) == 2:
                raise RuntimeError("lost")
        supervise(check, lambda: len(events) == 3, lambda: None)
        self.assertEqual(len(events), 3)

    def test_persistent_failure_is_bounded(self):
        calls = []
        def check():
            calls.append(1)
            if len(calls) > 1:
                raise RuntimeError("offline")
        with self.assertRaises(RuntimeError):
            supervise(check, lambda: False, lambda: None)
        self.assertEqual(len(calls), 4)

    def test_initial_failure_never_signals_ready(self):
        def fail():
            raise PermissionError()
        with self.assertRaises(PermissionError):
            supervise(fail, lambda: False, lambda: self.fail("ready"))
