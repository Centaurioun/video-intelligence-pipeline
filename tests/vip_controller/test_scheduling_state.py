import unittest

from scripts.vip_controller.scheduling_state import StateError, apply_event, ready_tasks


def state():
    return {"tasks": {
        "a": {"state": "PLANNED", "depends_on": [], "hard_depends_on": [], "paths": ["a.py"]},
        "b": {"state": "PLANNED", "depends_on": [], "hard_depends_on": [], "paths": ["b.py"]},
        "c": {"state": "PLANNED", "depends_on": [], "hard_depends_on": ["blocked"], "paths": ["c.py"]},
        "blocked": {"state": "PLANNED", "depends_on": [], "hard_depends_on": [], "paths": ["x.py"]},
    }, "events": {}}


class SchedulingTests(unittest.TestCase):
 def test_ready_independent_work_survives_unrelated_hard_dependency(self):
    self.assertEqual(ready_tasks(state()), ["a", "b", "blocked"])


 def test_valid_transitions_and_duplicate_event_are_idempotent(self):
    s = state()
    event = {"event_id": "e1", "task_id": "a", "to": "ADMITTED"}
    first = apply_event(s, event)
    self.assertEqual(first["tasks"]["a"]["state"], "ADMITTED")
    self.assertEqual(apply_event(first, event), first)
    active = apply_event(first, {"event_id": "e2", "task_id": "a", "to": "ACTIVE"})
    self.assertEqual(active["tasks"]["a"]["state"], "ACTIVE")


 def test_rejects_invalid_transition_and_event_id_reuse(self):
    s = state()
    with self.assertRaises(StateError):
        apply_event(s, {"event_id": "e", "task_id": "a", "to": "VERIFIED"})
    one = apply_event(s, {"event_id": "e", "task_id": "a", "to": "ADMITTED"})
    with self.assertRaises(StateError):
        apply_event(one, {"event_id": "e", "task_id": "b", "to": "ADMITTED"})


 def test_refuses_exclusive_path_collision(self):
    s = state()
    s["tasks"]["b"]["paths"] = ["a.py"]
    with self.assertRaises(StateError):
        apply_event(s, {"event_id": "e1", "task_id": "a", "to": "ADMITTED"})
    s = apply_event(state(), {"event_id": "e1", "task_id": "a", "to": "ADMITTED"})
    s["tasks"]["b"]["paths"] = ["a.py"]
    with self.assertRaises(StateError):
        apply_event(s, {"event_id": "e2", "task_id": "b", "to": "ADMITTED"})
