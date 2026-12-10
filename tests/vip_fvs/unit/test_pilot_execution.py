from __future__ import annotations

import json
import hashlib
import os
import sys
import time

import pytest

from vip_fvs.pilot_execution import (
    PilotAttemptError,
    PilotAttemptRunner,
    consume_operational_reservation,
)


def _run(runner, attempt_id, code, *, timeout=5.0):
    return runner.run(
        attempt_id=attempt_id,
        command=[sys.executable, "-c", code],
        input_sha256="1" * 64,
        config_sha256="2" * 64,
        policy_sha256="3" * 64,
        timeout_seconds=timeout,
    )


def test_success_is_durably_recorded_and_cannot_be_replayed_after_reconstruction(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts")
    result = _run(runner, "attempt-001", "print('done')")

    assert result.status == "SUCCEEDED"
    assert result.returncode == 0
    assert result.stdout == b"done\n"
    record = json.loads((tmp_path / "attempts" / "attempt-001.json").read_text())
    assert record["status"] == "SUCCEEDED"
    assert record["input_sha256"] == "1" * 64
    assert record["command_sha256"]
    assert record["config_sha256"] == "2" * 64
    assert record["policy_sha256"] == "3" * 64
    assert record["evidence_root_sha256"] == hashlib.sha256(
        os.fsencode(str((tmp_path / "attempts").resolve()))
    ).hexdigest()
    assert record["stdout_b64"]

    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(PilotAttemptRunner(tmp_path / "attempts"), "attempt-001", "print('again')")


def test_same_authorized_workload_cannot_be_replayed_with_changed_attempt_id(tmp_path):
    root = tmp_path / "attempts"
    _run(PilotAttemptRunner(root), "attempt-001", "print('done')")
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(PilotAttemptRunner(root), "attempt-002", "print('done')")
    assert not (root / "attempt-002.json").exists()


def test_reused_attempt_id_does_not_consume_a_different_workload(tmp_path):
    root = tmp_path / "attempts"
    _run(PilotAttemptRunner(root), "attempt-001", "print('first')")
    kwargs = {
        "attempt_id": "attempt-001",
        "command": [sys.executable, "-c", "print('second')"],
        "input_sha256": "4" * 64,
        "config_sha256": "5" * 64,
        "policy_sha256": "6" * 64,
        "timeout_seconds": 5.0,
    }
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        PilotAttemptRunner(root).run(**kwargs)
    assert not (root / f"workload-{'4' * 64}.json").exists()


def test_nonzero_exit_preserves_partial_stdout_and_stderr(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts")
    result = _run(runner, "attempt-failed", "import sys; print('partial'); print('oops', file=sys.stderr); sys.exit(7)")

    assert result.status == "FAILED"
    assert result.returncode == 7
    assert result.stdout == b"partial\n"
    assert result.stderr == b"oops\n"
    record = json.loads((tmp_path / "attempts" / "attempt-failed.json").read_text())
    assert record["status"] == "FAILED"
    assert record["stdout_b64"]
    assert record["stderr_b64"]


def test_timeout_terminates_child_and_preserves_output_emitted_before_timeout(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts", termination_grace_seconds=0.1)
    code = "import sys,time; print('started', flush=True); time.sleep(30)"
    started = time.monotonic()
    result = _run(runner, "attempt-timeout", code, timeout=0.15)

    assert time.monotonic() - started < 3.0
    assert result.status == "TIMED_OUT"
    assert result.stdout == b"started\n"
    record = json.loads((tmp_path / "attempts" / "attempt-timeout.json").read_text())
    assert record["status"] == "TIMED_OUT"
    assert record["stdout_b64"]


def test_timeout_escalates_to_kill_when_child_ignores_termination(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts", termination_grace_seconds=0.1)
    code = "import signal,time; signal.signal(signal.SIGTERM, lambda *_: None); print('ready', flush=True); time.sleep(30)"
    started = time.monotonic()
    result = _run(runner, "attempt-kill", code, timeout=0.2)

    assert time.monotonic() - started < 3.0
    assert result.status == "TIMED_OUT"
    assert result.stdout == b"ready\n"
    assert result.returncode is not None and result.returncode < 0


def test_interrupted_running_reservation_is_never_reused(tmp_path):
    root = tmp_path / "attempts"
    root.mkdir()
    (root / "attempt-interrupted.json").write_text(json.dumps({"status": "RUNNING"}), encoding="utf-8")

    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(PilotAttemptRunner(root), "attempt-interrupted", "print('unsafe retry')")


@pytest.mark.parametrize("field,value", [
    ("input_sha256", "bad"),
    ("config_sha256", "bad"),
    ("policy_sha256", "bad"),
])
def test_invalid_commitment_is_rejected_before_reserving(tmp_path, field, value):
    root = tmp_path / "attempts"
    runner = PilotAttemptRunner(root)
    kwargs = {
        "attempt_id": "attempt-invalid",
        "command": [sys.executable, "-c", "print('never')"],
        "input_sha256": "1" * 64,
        "config_sha256": "2" * 64,
        "policy_sha256": "3" * 64,
        "timeout_seconds": 1.0,
    }
    kwargs[field] = value

    with pytest.raises(PilotAttemptError, match="INVALID"):
        runner.run(**kwargs)
    assert not (root / "attempt-invalid.json").exists()


def test_spawn_failure_is_terminal_and_does_not_release_reservation(tmp_path):
    runner = PilotAttemptRunner(tmp_path / "attempts")
    with pytest.raises(PilotAttemptError, match="SPAWN_FAILED"):
        runner.run(
            attempt_id="attempt-spawn-failure",
            command=[str(tmp_path / "missing-executable")],
            input_sha256="1" * 64,
            config_sha256="2" * 64,
            policy_sha256="3" * 64,
            timeout_seconds=1.0,
        )
    record = json.loads((tmp_path / "attempts" / "attempt-spawn-failure.json").read_text())
    assert record["status"] == "FAILED"
    assert record["failure_code"] == "SPAWN_FAILED"
    with pytest.raises(PilotAttemptError, match="ALREADY_RESERVED"):
        _run(runner, "attempt-spawn-failure", "print('retry')")


def test_operational_reservation_is_atomically_consumed_once_without_refund(tmp_path):
    root = tmp_path / "attempts"
    root.mkdir()
    operational = {
        "reservation_id": "reservation-001", "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64,
    }
    record = {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": "attempt-001",
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(
            os.fsencode(str(root.resolve()))
        ).hexdigest(), "operational_reservation": operational,
    }
    PilotAttemptRunner._reserve(root / "attempt-001.json", record)
    snapshot = {
        **operational, "attempt_id": "attempt-001", "evidence_namespace": "r234/test-only",
    }

    assert consume_operational_reservation(snapshot, reservation_dir=root) is True
    assert consume_operational_reservation(snapshot, reservation_dir=root) is False
    marker = list(root.glob("operational-*.consumed.json"))
    assert len(marker) == 1
    consumed = json.loads(marker[0].read_text())
    assert consumed["attempt_id"] == "attempt-001"
    assert consumed["release_sha256"] == "5" * 64


def test_operational_reservation_rejects_identity_substitution(tmp_path):
    root = tmp_path / "attempts"
    root.mkdir()
    PilotAttemptRunner._reserve(root / "attempt-001.json", {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": "attempt-001",
        "status": "RUNNING", "evidence_root_sha256": hashlib.sha256(
            os.fsencode(str(root.resolve()))
        ).hexdigest(), "operational_reservation": {
            "reservation_id": "reservation-001", "workload_sha256": "4" * 64,
            "release_sha256": "5" * 64,
        },
    })
    substituted = {
        "reservation_id": "reservation-001", "workload_sha256": "4" * 64,
        "release_sha256": "0" * 64, "attempt_id": "attempt-001",
        "evidence_namespace": "r234/test-only",
    }
    with pytest.raises(PilotAttemptError, match="MISMATCH"):
        consume_operational_reservation(substituted, reservation_dir=root)
    assert list(root.glob("operational-*.consumed.json")) == []
