from __future__ import annotations

import pytest

from gate0.failure import rollback_status
from gate0.stages.lifecycle import advance_stage, LifecycleError


def test_rollback_is_idempotent_and_cleanup_failure_stays_blocked():
    assert rollback_status("AVAILABLE", cleanup_succeeded=False) == "QUARANTINED"
    assert rollback_status("QUARANTINED", cleanup_succeeded=False) == "CLEANUP_PENDING"
    assert rollback_status("CLEANUP_PENDING", cleanup_succeeded=False) == "CLEANUP_PENDING"
    assert rollback_status("CLEANUP_PENDING", cleanup_succeeded=True, rebuildable=True) == "CLEANED"
    assert rollback_status("CLEANUP_PENDING", cleanup_succeeded=True, rebuildable=False) == "TOMBSTONED"


def test_stage_controller_emits_ordered_transitions_and_rejects_bad_predecessor():
    running = advance_stage("run_1", "attempt_1", "prepare", "PLANNED", "RUNNING", "input", "cfg", now="2026-01-01T00:00:00Z")
    done = advance_stage("run_1", "attempt_1", "prepare", "RUNNING", "SUCCEEDED", "input", "cfg", now="2026-01-01T00:00:01Z")
    assert (running.from_status, running.to_status) == ("PLANNED", "RUNNING")
    assert done.from_status == "RUNNING"
    with pytest.raises(LifecycleError):
        advance_stage("run_1", "attempt_1", "prepare", "PLANNED", "SUCCEEDED", "input", "cfg")

