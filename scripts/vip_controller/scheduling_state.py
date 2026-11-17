"""Pure event transitions for bounded BUILD / VERIFY / REPAIR scheduling state."""

from copy import deepcopy
import re


class StateError(ValueError):
    pass


_EDGES = {
    "PLANNED": {"ADMITTED", "PARKED", "BLOCKED"},
    "ADMITTED": {"ACTIVE", "PARKED", "BLOCKED"},
    "ACTIVE": {"HANDOFF_READY", "PARKED", "BLOCKED"},
    "HANDOFF_READY": {"VERIFIED", "PARKED", "BLOCKED"},
    "VERIFIED": {"REMOTE_DURABLE", "PARKED"},
    "REMOTE_DURABLE": {"THREAD_CLOSED"},
    "THREAD_CLOSED": {"REMOVAL_ELIGIBLE"},
    "REMOVAL_ELIGIBLE": {"WORKTREE_REMOVED"},
    "BLOCKED": {"PLANNED", "PARKED"},
    "PARKED": set(),
    "WORKTREE_REMOVED": set(),
}
_PROOF_STATES = {"VERIFIED", "REMOTE_DURABLE", "THREAD_CLOSED", "REMOVAL_ELIGIBLE", "WORKTREE_REMOVED"}
_READY_DEP_STATES = {"REMOTE_DURABLE", "THREAD_CLOSED", "REMOVAL_ELIGIBLE", "WORKTREE_REMOVED"}
_SHA = re.compile(r"^[0-9a-f]{40}$")


def ready_tasks(state):
    tasks = state["tasks"]
    ready = []
    for task_id, task in tasks.items():
        if task["state"] != "PLANNED":
            continue
        dependencies = task.get("depends_on", []) + task.get("hard_depends_on", [])
        if all(dep in tasks and tasks[dep]["state"] in _READY_DEP_STATES for dep in dependencies):
            ready.append(task_id)
    return sorted(ready)


def _receipt_ref(value):
    if not isinstance(value, str):
        return False
    path, separator, sha = value.rpartition("@")
    return bool(
        separator and _SHA.fullmatch(sha) and not path.startswith("/") and "\\" not in path
        and all(part not in {"", ".", ".."} for part in path.split("/"))
    )


def _validate_receipt(event, task):
    target = event["to"]
    evidence = event.get("evidence")
    common = {"type", "run_id", "task_id", "event_id", "candidate_sha", "receipt_ref"}
    specific = {
        "VERIFIED": {"result"},
        "REMOTE_DURABLE": {"remote_ref", "remote_sha"},
        "THREAD_CLOSED": {"thread_id", "thread_status"},
        "REMOVAL_ELIGIBLE": {"worktree_path", "eligible", "authorization_id", "registered_run_id", "remote_preserved", "clean", "inactive_thread", "inactive_lease", "recovery_passed"},
        "WORKTREE_REMOVED": {"worktree_path", "removed", "force", "command", "size_before_bytes", "size_after_bytes"},
    }[target]
    if not isinstance(evidence, dict) or set(evidence) != common | specific:
        raise StateError(f"{target} requires an exact evidence receipt")
    if (
        evidence["type"] != target
        or evidence["run_id"] != task.get("run_id")
        or evidence["task_id"] != event["task_id"]
        or evidence["event_id"] != event["event_id"]
        or not isinstance(task.get("candidate_sha"), str)
        or not _SHA.fullmatch(task["candidate_sha"])
        or evidence["candidate_sha"] != task["candidate_sha"]
        or not _receipt_ref(evidence["receipt_ref"])
    ):
        raise StateError("evidence receipt does not match current run, task, event, or candidate")
    if target == "VERIFIED" and evidence["result"] != "PASS":
        raise StateError("verification receipt must record PASS")
    if target == "REMOTE_DURABLE":
        remote_ref = evidence["remote_ref"]
        if (
            not isinstance(remote_ref, str) or not remote_ref.startswith("refs/heads/")
            or any(part in {"", ".", ".."} for part in remote_ref.split("/"))
            or evidence["remote_sha"] != task["candidate_sha"]
        ):
            raise StateError("remote durability receipt must match the candidate on a branch ref")
    if target == "THREAD_CLOSED" and (
        evidence["thread_id"] != task.get("thread_id") or evidence["thread_status"] != "idle"
    ):
        raise StateError("thread closure receipt does not match an idle task thread")
    if target == "REMOVAL_ELIGIBLE" and (
        evidence["worktree_path"] != task.get("worktree_path")
        or evidence["eligible"] is not True
        or not isinstance(evidence["authorization_id"], str) or not evidence["authorization_id"]
        or evidence["registered_run_id"] != task.get("run_id")
        or any(evidence[name] is not True for name in ("remote_preserved", "clean", "inactive_thread", "inactive_lease", "recovery_passed"))
    ):
        raise StateError("worktree removal eligibility receipt is incomplete or mismatched")
    if target == "WORKTREE_REMOVED" and (
        evidence["worktree_path"] != task.get("worktree_path")
        or evidence["removed"] is not True or evidence["force"] is not False
        or evidence["command"] != ["git", "worktree", "remove", "--", task.get("worktree_path")]
        or type(evidence["size_before_bytes"]) is not int or evidence["size_before_bytes"] < 0
        or type(evidence["size_after_bytes"]) is not int or evidence["size_after_bytes"] != 0
    ):
        raise StateError("worktree removal receipt is incomplete or unsafe")


def apply_event(state, event):
    if not isinstance(event, dict) or set(event) not in ({"event_id", "task_id", "to"}, {"event_id", "task_id", "to", "evidence"}):
        raise StateError("event must contain event_id, task_id, to, and only an optional evidence receipt")
    if any(not isinstance(event[key], str) or not event[key] for key in ("event_id", "task_id", "to")):
        raise StateError("event fields must be nonempty strings")
    result = deepcopy(state)
    previous = result.setdefault("events", {}).get(event["event_id"])
    if previous is not None:
        if previous != event:
            raise StateError("event_id reused for different event")
        return result
    tasks = result.get("tasks", {})
    task = tasks.get(event["task_id"])
    if task is None:
        raise StateError("unknown task")
    current, target = task["state"], event["to"]
    if target not in _EDGES.get(current, set()):
        raise StateError(f"invalid transition {current} -> {target}")
    if target in _PROOF_STATES:
        _validate_receipt(event, task)
    elif "evidence" in event:
        raise StateError("evidence receipts are only valid for proof transitions")
    if target == "ADMITTED":
        paths = set(task.get("paths", []))
        if not paths:
            raise StateError("writable task must declare owned paths")
        for other_id, other in tasks.items():
            if other_id != event["task_id"] and other["state"] not in {"PARKED", "BLOCKED", "WORKTREE_REMOVED"}:
                if paths.intersection(other.get("paths", [])):
                    raise StateError("exclusive path ownership conflict")
        if event["task_id"] not in ready_tasks(result):
            raise StateError("task dependencies are not ready")
    task["state"] = target
    result["events"][event["event_id"]] = deepcopy(event)
    return result
