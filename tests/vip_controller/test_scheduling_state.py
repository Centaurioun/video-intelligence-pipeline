import unittest

from scripts.vip_controller.scheduling_state import StateError, apply_event, ready_tasks


def state():
    sha = "a" * 40
    return {"tasks": {
        "a": {"state": "PLANNED", "depends_on": [], "hard_depends_on": [], "paths": ["a.py"], "run_id": "run-1", "candidate_sha": sha, "thread_id": "thread-a", "worktree_path": "/managed/a"},
        "b": {"state": "PLANNED", "depends_on": [], "hard_depends_on": [], "paths": ["b.py"], "run_id": "run-1", "candidate_sha": sha, "thread_id": "thread-b", "worktree_path": "/managed/b"},
        "c": {"state": "PLANNED", "depends_on": [], "hard_depends_on": ["blocked"], "paths": ["c.py"], "run_id": "run-1", "candidate_sha": sha, "thread_id": "thread-c", "worktree_path": "/managed/c"},
        "blocked": {"state": "PLANNED", "depends_on": [], "hard_depends_on": [], "paths": ["x.py"], "run_id": "run-1", "candidate_sha": sha, "thread_id": "thread-blocked", "worktree_path": "/managed/blocked"},
    }, "events": {}}


def receipt(s, event, **extra):
    task = s["tasks"][event["task_id"]]
    return {
        "type": event["to"],
        "run_id": task["run_id"],
        "task_id": event["task_id"],
        "event_id": event["event_id"],
        "candidate_sha": task["candidate_sha"],
        "receipt_ref": f".orchestration/{event['event_id']}.json@{'b' * 40}",
        **extra,
    }


def transition(s, event_id, task_id, target, **receipt_fields):
    event = {"event_id": event_id, "task_id": task_id, "to": target}
    if target in {"VERIFIED", "REMOTE_DURABLE", "THREAD_CLOSED", "REMOVAL_ELIGIBLE", "WORKTREE_REMOVED"}:
        task = s["tasks"][task_id]
        receipt_fields = {
            "VERIFIED": {"result": "PASS"},
            "REMOTE_DURABLE": {"remote_ref": "refs/heads/run", "remote_sha": task["candidate_sha"]},
            "THREAD_CLOSED": {"thread_id": task["thread_id"], "thread_status": "idle"},
            "REMOVAL_ELIGIBLE": {
                "worktree_path": task["worktree_path"], "eligible": True,
                "authorization_id": "auth-1", "registered_run_id": task["run_id"],
                "remote_preserved": True, "clean": True, "inactive_thread": True,
                "inactive_lease": True, "recovery_passed": True,
            },
            "WORKTREE_REMOVED": {
                "worktree_path": task["worktree_path"], "removed": True,
                "force": False, "command": ["git", "worktree", "remove", "--", task["worktree_path"]],
                "size_before_bytes": 100, "size_after_bytes": 0,
            },
        }[target] | receipt_fields
        event["evidence"] = receipt(s, event, **receipt_fields)
    return apply_event(s, event)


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


 def test_proof_transitions_require_evidence_receipts(self):
    for target in ("VERIFIED", "REMOTE_DURABLE", "THREAD_CLOSED", "REMOVAL_ELIGIBLE", "WORKTREE_REMOVED"):
        with self.subTest(target=target):
            s = state()
            s["tasks"]["a"]["state"] = {
                "VERIFIED": "HANDOFF_READY",
                "REMOTE_DURABLE": "VERIFIED",
                "THREAD_CLOSED": "REMOTE_DURABLE",
                "REMOVAL_ELIGIBLE": "THREAD_CLOSED",
                "WORKTREE_REMOVED": "REMOVAL_ELIGIBLE",
            }[target]
            with self.assertRaises(StateError):
                apply_event(s, {"event_id": "e", "task_id": "a", "to": target})


 def test_receipt_must_match_current_run_task_event_and_candidate(self):
    s = state()
    s["tasks"]["a"]["state"] = "HANDOFF_READY"
    event = {"event_id": "verify-a", "task_id": "a", "to": "VERIFIED"}
    for change in ({"run_id": "stale-run"}, {"task_id": "b"}, {"event_id": "other"}, {"candidate_sha": "c" * 40}):
        with self.subTest(change=change):
            bad = dict(event, evidence={**receipt(s, event), **change})
            with self.assertRaises(StateError):
                apply_event(s, bad)


 def test_dependents_wait_for_remote_durable_receipt(self):
    s = state()
    s["tasks"]["b"]["depends_on"] = ["a"]
    s = apply_event(s, {"event_id": "admit", "task_id": "a", "to": "ADMITTED"})
    s = apply_event(s, {"event_id": "active", "task_id": "a", "to": "ACTIVE"})
    s = apply_event(s, {"event_id": "handoff", "task_id": "a", "to": "HANDOFF_READY"})
    s = transition(s, "verify", "a", "VERIFIED", result="PASS")
    self.assertNotIn("b", ready_tasks(s))
    s = transition(s, "durable", "a", "REMOTE_DURABLE", remote_ref="refs/heads/run", remote_sha="a" * 40)
    self.assertIn("b", ready_tasks(s))


 def test_lifecycle_terminal_states_require_matching_receipts(self):
    s = state()
    for event_id, target in (("admit", "ADMITTED"), ("active", "ACTIVE"), ("handoff", "HANDOFF_READY")):
        s = apply_event(s, {"event_id": event_id, "task_id": "a", "to": target})
    for i, target in enumerate(("VERIFIED", "REMOTE_DURABLE", "THREAD_CLOSED", "REMOVAL_ELIGIBLE", "WORKTREE_REMOVED")):
        s = transition(s, f"proof-{i}", "a", target)
    self.assertEqual(s["tasks"]["a"]["state"], "WORKTREE_REMOVED")


 def test_removal_receipt_must_prove_exact_authorized_clean_inactive_target(self):
    s = state()
    s["tasks"]["a"]["state"] = "THREAD_CLOSED"
    event = {"event_id": "eligible", "task_id": "a", "to": "REMOVAL_ELIGIBLE"}
    fields = {
        "worktree_path": "/managed/a", "eligible": True,
        "authorization_id": "auth-1", "registered_run_id": "run-1",
        "remote_preserved": True, "clean": True, "inactive_thread": True,
        "inactive_lease": True, "recovery_passed": True,
    }
    for change in ({"worktree_path": "/managed/other"}, {"clean": False}, {"registered_run_id": "old-run"}):
        with self.subTest(change=change):
            bad = dict(event, evidence=receipt(s, event, **(fields | change)))
            with self.assertRaises(StateError):
                apply_event(s, bad)


 def test_remote_receipt_must_match_candidate_and_have_exact_ref(self):
    s = state()
    s["tasks"]["a"]["state"] = "VERIFIED"
    event = {"event_id": "durable", "task_id": "a", "to": "REMOTE_DURABLE"}
    for fields in ({"remote_ref": "refs/heads/run", "remote_sha": "c" * 40},
                   {"remote_ref": "../run", "remote_sha": "a" * 40}):
        with self.subTest(fields=fields):
            bad = dict(event, evidence=receipt(s, event, **fields))
            with self.assertRaises(StateError):
                apply_event(s, bad)
