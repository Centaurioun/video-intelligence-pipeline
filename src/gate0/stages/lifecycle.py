"""Fail-closed stage transition controller."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from gate0.identity import opaque_id

class LifecycleError(ValueError):
    pass

LEGAL = {"PLANNED": {"RUNNING"}, "RUNNING": {"SUCCEEDED", "PARTIAL", "FAILED", "BLOCKED", "CANCELLED"}}

@dataclass(frozen=True)
class StageTransitionRecord:
    transition_id: str
    run_id: str
    attempt_id: str
    stage: str
    from_status: str
    to_status: str
    input_digest: str
    config_digest: str
    policy_decision_id: str | None
    event_time: str
    failure_event_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {"transition_id": self.transition_id, "run_id": self.run_id, "attempt_id": self.attempt_id, "stage": self.stage, "from_status": self.from_status, "to_status": self.to_status, "input_digest": self.input_digest, "config_digest": self.config_digest, "policy_decision_id": self.policy_decision_id, "event_time": self.event_time, "failure_event_ids": list(self.failure_event_ids)}

def advance_stage(run_id: str, attempt_id: str, stage: str, expected_predecessor: str, next_status: str, input_digest: str, config_digest: str, *, policy_decision_id: str | None = None, failure_event_ids: tuple[str, ...] = (), now: str = "1970-01-01T00:00:00Z") -> StageTransitionRecord:
    if next_status not in LEGAL.get(expected_predecessor, set()):
        raise LifecycleError(f"illegal stage transition {expected_predecessor}->{next_status}")
    return StageTransitionRecord(opaque_id("transition", {"run_id": run_id, "attempt_id": attempt_id, "stage": stage, "from": expected_predecessor, "to": next_status, "input": input_digest, "config": config_digest, "time": now}), run_id, attempt_id, stage, expected_predecessor, next_status, input_digest, config_digest, policy_decision_id, now, tuple(failure_event_ids))

