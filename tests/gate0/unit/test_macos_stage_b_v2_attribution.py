import json

import pytest

from gate0.feasibility.macos_stage_b_network import HOSTNAME_PROBE_KEY_V2
from gate0.feasibility.macos_stage_b_worker import (
    build_probe_attempt_plan, spawn_probe_execution,
)

LITERAL = "stage-b-synthetic-resolver-probe.invalid"


class FakeHandle:
    def __init__(self, pid): self.pid = pid; self.returncode = 0


class MarkerHandle:
    """A fake process handle whose stdout carries the child's own window markers.

    No child process and no socket is ever started: ``communicate`` replays a
    captured stdout string through the same seam a real ``Popen`` uses.
    """

    def __init__(self, pid, stdout=""):
        self.pid = pid
        self.returncode = 0
        self._stdout = stdout

    def communicate(self):
        return (self._stdout, "")


def _marker(kind, monotonic_ns):
    return json.dumps({"marker": kind, "monotonic_ns": monotonic_ns}, sort_keys=True) + "\n"


def test_v2_probe_key_replaces_the_vendor_hostname():
    assert HOSTNAME_PROBE_KEY_V2 == "hostname_resolver_shaped"


def test_only_the_hostname_attempt_is_scheduled_for_a_dedicated_process():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    assert [a.probe_key for a in plan] == ["remote_tcp", "loopback_tcp", "dns_udp",
                                           "proxy_shaped", "hostname_resolver_shaped"]
    assert [a.dedicated_process for a in plan] == [False, False, False, False, True]
    assert all(a.probe_execution_id != plan[-1].probe_execution_id for a in plan[:-1])
    assert plan[-1].destination_literal == LITERAL
    assert "openai" not in plan[-1].destination_literal.lower()


def test_spawn_captures_a_real_distinct_pid():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    pids = iter([7001, 7002])
    first = spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: FakeHandle(next(pids)),
                                  parent_pid=7000)
    second = spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: FakeHandle(next(pids)),
                                   parent_pid=7000)
    assert first.pid == 7001 and second.pid == 7002
    assert first.pid != second.pid
    assert first.probe_execution_id == second.probe_execution_id   # same logical probe, distinct executions
    assert first.boundary_evidence_ref and first.boundary in {"APP_SANDBOX", "NOT_OBSERVED"}


def test_spawn_rejects_a_non_distinct_process_identity():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    with pytest.raises(ValueError, match="EXECUTION_IDENTITY_NOT_DISTINCT"):
        spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: FakeHandle(7000), parent_pid=7000)


def test_a_logical_execution_id_alone_is_not_accepted_as_isolation():
    """The interface must expose pid as a required field; a label-only value must not typecheck."""
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    with pytest.raises((TypeError, ValueError)):
        spawn_probe_execution(attempt=plan[-1], spawner=lambda argv: object(), parent_pid=7000)


# ---------------------------------------------------------------------------
# I2: the attribution window must come from the child's own markers.  A missing,
# one-sided, or inverted marker pair is NOT_OBSERVED, never parent-timed.
# ---------------------------------------------------------------------------

def test_spawn_window_comes_from_the_child_stdout_markers():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    stdout = _marker("PROBE_START", 111_111_111) + _marker("PROBE_END", 222_222_222)
    execution = spawn_probe_execution(attempt=plan[-1],
                                      spawner=lambda argv: MarkerHandle(7001, stdout),
                                      parent_pid=7000)
    assert execution.window_state == "OBSERVED"
    assert execution.started_monotonic_ns == 111_111_111
    assert execution.finished_monotonic_ns == 222_222_222


def test_single_sided_child_markers_leave_the_window_not_observed():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    stdout = _marker("PROBE_START", 111_111_111)
    execution = spawn_probe_execution(attempt=plan[-1],
                                      spawner=lambda argv: MarkerHandle(7001, stdout),
                                      parent_pid=7000)
    assert execution.window_state == "NOT_OBSERVED"
    assert execution.started_monotonic_ns is None
    assert execution.finished_monotonic_ns is None


def test_absent_child_markers_leave_the_window_not_observed():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    execution = spawn_probe_execution(attempt=plan[-1],
                                      spawner=lambda argv: MarkerHandle(7001, ""),
                                      parent_pid=7000)
    assert execution.window_state == "NOT_OBSERVED"
    assert execution.started_monotonic_ns is None
    assert execution.finished_monotonic_ns is None


def test_inverted_child_markers_leave_the_window_not_observed():
    plan = build_probe_attempt_plan(hostname_literal=LITERAL)
    stdout = _marker("PROBE_START", 222_222_222) + _marker("PROBE_END", 111_111_111)
    execution = spawn_probe_execution(attempt=plan[-1],
                                      spawner=lambda argv: MarkerHandle(7001, stdout),
                                      parent_pid=7000)
    assert execution.window_state == "NOT_OBSERVED"
    assert execution.started_monotonic_ns is None
    assert execution.finished_monotonic_ns is None
