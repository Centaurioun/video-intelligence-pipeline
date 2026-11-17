"""Pure event transitions for bounded BUILD / VERIFY / REPAIR scheduling state."""

from copy import deepcopy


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
_READY_DEP_STATES = {"VERIFIED", "REMOTE_DURABLE", "THREAD_CLOSED", "REMOVAL_ELIGIBLE", "WORKTREE_REMOVED"}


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


def apply_event(state, event):
    if not isinstance(event, dict) or set(event) != {"event_id", "task_id", "to"}:
        raise StateError("event must contain exactly event_id, task_id and to")
    if any(not isinstance(event[key], str) or not event[key] for key in event):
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
