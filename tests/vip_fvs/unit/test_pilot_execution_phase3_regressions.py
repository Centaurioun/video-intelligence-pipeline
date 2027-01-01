"""Falsifiable regression tests for Task 6 Phase 3 optional correctness fixes.

Covers:
1. File descriptor cleanup when checkpoint validation rejects hardlinked files.
2. Lock validation (symlink/hardlink refusal) and lock-serialized transaction
   consistency between write_completed_build_checkpoint, write_terminal_phase_evidence,
   and PilotAttemptRunner._finish.
3. Single-descriptor O_NOFOLLOW reads without symlink traversal or dual-open TOCTOU
   in PilotAttemptRunner._finish and _read_completed_build_checkpoint_unlocked.
4. Pipe closure, direct-child reaping when grandchildren hold pipes open, partial
   output recovery and zero-grace reaping on supervisor interruption, and fail-closed
   WORKER_TERMINATION_UNCONFIRMED handling when a worker refuses to terminate.
"""
from __future__ import annotations

import base64
import gc
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
import warnings

import pytest

import vip_fvs.pilot_execution as pe


def _open_fd_set() -> set[str]:
    if Path("/proc/self/fd").is_dir():
        return set(os.listdir("/proc/self/fd"))
    return set(os.listdir("/dev/fd"))


def _seed_running_operational_attempt(directory: Path, attempt_id: str = "att-1") -> tuple[dict[str, object], dict[str, object]]:
    directory.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-c", "pass"]
    config_sha = "b" * 64
    policy_sha = "c" * 64
    operational_res = {
        "reservation_id": "res-1",
        "workload_sha256": "4" * 64,
        "release_sha256": "5" * 64,
        "execution_command": command,
        "configuration_sha256": config_sha,
        "execution_identity_sha256": "6" * 64,
        "build_authority_sha256": "7" * 64,
        "evidence_namespace": str(directory),
        "runtime_representation_identity_sha256": "8" * 64,
    }
    attempt_record: dict[str, object] = {
        "schema_id": "vip07.pilot-attempt.v1",
        "attempt_id": attempt_id,
        "input_sha256": "4" * 64,
        "config_sha256": config_sha,
        "policy_sha256": policy_sha,
        "command_sha256": hashlib.sha256(pe._canonical(command)).hexdigest(),
        "evidence_root_sha256": hashlib.sha256(
            os.fsencode(str(directory.resolve(strict=True)))
        ).hexdigest(),
        "status": "RUNNING",
        "started_at_unix_seconds": 1.0,
        "operational_reservation": operational_res,
    }
    pe.PilotAttemptRunner._reserve(directory / f"{attempt_id}.json", attempt_record)
    snapshot = {
        "release_sha256": "5" * 64,
        "attempt_id": attempt_id,
        "workload_sha256": "4" * 64,
        "reservation_id": "res-1",
        "evidence_namespace": str(directory),
        "execution_identity_sha256": "6" * 64,
        "runtime_representation_identity_sha256": "8" * 64,
        "build_authority_sha256": "7" * 64,
    }
    assert pe.consume_operational_reservation(snapshot, reservation_dir=directory) is True
    return attempt_record, snapshot


def _valid_checkpoint_inputs(attempt_id: str = "att-1") -> dict[str, object]:
    telemetry = {
        "model_loads": 1,
        "image_inputs": 0,
        "video_inputs": 1,
        "text_inputs": 0,
        "is_test_double": False,
        "terminal_stopped": False,
        "stop_reason": None,
        "operations": [{"operation": "video", "unit_count": 1}],
        "resource_snapshots": [{
            "elapsed_seconds": 0.5,
            "peak_rss_bytes": 100,
            "mps_allocated_bytes": 0,
            "mps_driver_bytes": 0,
            "temp_bytes": 0,
        }],
        "peak_rss_bytes": 100,
        "peak_mps_driver_bytes": 0,
    }
    budget = {
        "authority_id": "auth-1",
        "authority_sha256": "9" * 64,
        "limits": {"max_queries": 1},
        "query_invocations": 0,
        "asset_count": 1,
        "window_count": 1,
        "elapsed_seconds": 0.5,
        "refusal_count": 0,
        "refusal_reasons": [],
        "terminal": False,
        "stop_reason": None,
    }
    ceilings = {
        "max_model_loads": 1,
        "max_encoded_inputs": 2,
        "max_wall_clock_seconds": 10,
        "max_rss_bytes": 1000,
        "max_mps_driver_bytes": 1000,
        "max_temp_bytes": 1000,
    }
    commitments = {
        "generation_id": "gen-1",
        "revision_id": "rev-1",
        "observed_index_representation_sha256": "a" * 64,
        "observed_inventory_coverage_sha256": "b" * 64,
        "execution_output_evidence_sha256": "c" * 64,
        "artifact_inventory": {
            "manifest": "d" * 64,
            "database": "e" * 64,
            "vectors": "f" * 64,
            "seal": "0" * 64,
        },
    }
    return {
        "attempt_id": attempt_id,
        "reservation_id": "res-1",
        "release_sha256": "5" * 64,
        "workload_sha256": "4" * 64,
        "build_authority_sha256": "7" * 64,
        "execution_identity_sha256": "6" * 64,
        "runtime_representation_identity_sha256": "8" * 64,
        "stage_c_telemetry": telemetry,
        "budget_snapshot": budget,
        "resource_ceilings": ceilings,
        "source_window_manifest_sha256": "1" * 64,
        "ordered_window_fingerprints": ["2" * 64],
        "sealed_output_commitments": commitments,
    }


def test_defect1_read_checkpoint_json_closes_fd_on_hardlink_rejection(tmp_path: Path) -> None:
    base = tmp_path.resolve(strict=True)
    source = base / "source.json"
    source.write_bytes(b'{"ok":true}\n')
    hardlinked = base / "hardlinked.json"
    os.link(source, hardlinked)

    before = _open_fd_set()
    for _ in range(16):
        with pytest.raises(pe.PilotAttemptError, match="COMPLETED_BUILD_EVIDENCE_INVALID"):
            pe._read_checkpoint_json(hardlinked)
    after = _open_fd_set()
    assert after == before


def test_defect2a_write_completed_build_checkpoint_rejects_hardlinked_and_symlinked_locks(
    tmp_path: Path,
) -> None:
    base = tmp_path.resolve(strict=True)
    d_hard = base / "ns_hard"
    _seed_running_operational_attempt(d_hard)
    os.link(d_hard / ".pilot-attempt-reservation.lock", d_hard / "extra.lock")
    with pytest.raises(pe.PilotAttemptError, match="INVALID_RESERVATION_LOCK"):
        pe.write_completed_build_checkpoint(d_hard, **_valid_checkpoint_inputs())

    d_sym = base / "ns_sym"
    _seed_running_operational_attempt(d_sym)
    (d_sym / ".pilot-attempt-reservation.lock").unlink()
    target = base / "outside.lock"
    target.write_bytes(b"")
    (d_sym / ".pilot-attempt-reservation.lock").symlink_to(target)
    with pytest.raises(pe.PilotAttemptError, match="RESERVATION_LOCK_FAILED"):
        pe.write_completed_build_checkpoint(d_sym, **_valid_checkpoint_inputs())


def test_defect2b_checkpoint_write_and_supervisor_finish_serialize_under_reservation_lock(
    tmp_path: Path,
) -> None:
    directory = (tmp_path / "ns_race").resolve()
    attempt_record, _ = _seed_running_operational_attempt(directory, attempt_id="att-race")
    inputs = _valid_checkpoint_inputs(attempt_id="att-race")

    lock_acquired = threading.Event()
    writer_started = threading.Event()
    checkpoint_outcome: list[tuple[str, object]] = []

    def hold_lock_and_transition_to_timed_out() -> None:
        with pe._reservation_lock(directory):
            lock_acquired.set()
            writer_started.wait(timeout=5.0)
            # Allow concurrent writer to reach lock acquisition (or unlocked pre-read on unfixed baselines)
            time.sleep(0.08)
            terminal_rec = {
                **attempt_record,
                "status": "TIMED_OUT",
                "returncode": -9,
                "completed_build_checkpoint_sha256": "NOT_OBSERVED",
                "terminal_stage_c_telemetry_sha256": "NOT_OBSERVED",
                "terminal_stage_c_telemetry": "NOT_OBSERVED",
                "terminal_phase_evidence_sha256": "NOT_OBSERVED",
                "terminal_phase_evidence": "NOT_OBSERVED",
            }
            (directory / "att-race.json").write_bytes(pe._canonical(terminal_rec) + b"\n")

    def concurrent_checkpoint_writer() -> None:
        lock_acquired.wait(timeout=5.0)
        writer_started.set()
        try:
            res = pe.write_completed_build_checkpoint(directory, **inputs)
            checkpoint_outcome.append(("OK", res))
        except pe.PilotAttemptError as exc:
            checkpoint_outcome.append(("ERR", str(exc)))

    t_sup = threading.Thread(target=hold_lock_and_transition_to_timed_out)
    t_chk = threading.Thread(target=concurrent_checkpoint_writer)
    t_sup.start()
    t_chk.start()
    t_sup.join(timeout=5.0)
    t_chk.join(timeout=5.0)

    assert checkpoint_outcome == [("ERR", "COMPLETED_BUILD_ATTEMPT_BINDING_MISMATCH")]
    assert not (directory / "build-checkpoint-att-race.json").exists()


def test_defect3_finish_and_checkpoint_reader_never_follow_symlinks_via_path_read_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    base = tmp_path.resolve(strict=True)
    secret = base / "secret.json"
    secret.write_bytes(b'{"secret":true}\n')
    directory = base / "ns_sym_read"
    attempt_record, _ = _seed_running_operational_attempt(directory, attempt_id="att-sym")
    _, cp_sha = pe.write_completed_build_checkpoint(
        directory, **_valid_checkpoint_inputs(attempt_id="att-sym"),
    )
    (directory / "stage-c-telemetry-att-sym.json").symlink_to(secret)

    original_read_bytes = Path.read_bytes
    symlink_reads: list[str] = []

    def guarded_read_bytes(self_path: Path) -> bytes:
        if self_path.is_symlink():
            symlink_reads.append(str(self_path))
        return original_read_bytes(self_path)

    monkeypatch.setattr(Path, "read_bytes", guarded_read_bytes)
    finished = {**attempt_record, "status": "FAILED", "returncode": 1}
    pe.PilotAttemptRunner._finish(directory / "att-sym.json", finished)
    assert symlink_reads == []
    saved = json.loads(original_read_bytes(directory / "att-sym.json").decode("utf-8"))
    assert saved["terminal_stage_c_telemetry_sha256"] == "NOT_OBSERVED"
    assert saved["completed_build_checkpoint_sha256"] == cp_sha

    payload = pe.read_completed_build_checkpoint(
        directory, attempt_id="att-sym", expected_checkpoint_sha256=cp_sha,
    )
    assert payload["attempt_id"] == "att-sym"
    assert symlink_reads == []


@pytest.fixture
def supervised_children(monkeypatch):
    # Keep the actual child alive as a Python object so GC cannot mask a pipe
    # leak. Other tests may release unrelated descriptors during gc.collect().
    children = []
    initialize = subprocess.Popen.__init__

    def capture(child, *args, **kwargs):
        initialize(child, *args, **kwargs)
        children.append(child)

    monkeypatch.setattr(subprocess.Popen, "__init__", capture)
    return children


def _assert_child_cleanup(children):
    child, = children
    assert child.returncode == -signal.SIGKILL
    assert child.stdout.closed
    assert child.stderr.closed


def test_defect4a_timeout_reaps_killed_child_and_closes_pipes_despite_detached_grandchild(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, supervised_children,
) -> None:
    directory = (tmp_path / "ns_gc").resolve()
    runner = pe.PilotAttemptRunner(directory, termination_grace_seconds=0.05)
    if hasattr(pe, "_KILL_REAP_TIMEOUT_SECONDS"):
        monkeypatch.setattr(pe, "_KILL_REAP_TIMEOUT_SECONDS", 0.1)
    res_submod = sys.modules.get(f"{pe.__package__}._pilot_execution_reservations")
    if res_submod is not None:
        monkeypatch.setattr(res_submod, "_KILL_REAP_TIMEOUT_SECONDS", 0.1)

    grandchild_cmd = [
        sys.executable,
        "-c",
        "import signal, subprocess, sys, time; "
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(0.8)'], start_new_session=True); "
        "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
        "sys.stdout.write('before-kill\\n'); sys.stdout.flush(); "
        "time.sleep(5)",
    ]
    with warnings.catch_warnings(record=True) as caught_warnings:
        warnings.simplefilter("always")
        result = runner.run(
            attempt_id="att-gc",
            command=grandchild_cmd,
            input_sha256="1" * 64,
            config_sha256="2" * 64,
            policy_sha256="3" * 64,
            timeout_seconds=0.1,
        )
        gc.collect()

    assert result.status == "TIMED_OUT"
    assert result.returncode == -signal.SIGKILL
    assert b"before-kill" in result.stdout
    _assert_child_cleanup(supervised_children)
    assert [w for w in caught_warnings if issubclass(w.category, ResourceWarning)] == []


def test_defect4b_interrupt_with_zero_grace_reaps_child_closes_pipes_and_preserves_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, supervised_children,
) -> None:
    directory = (tmp_path / "ns_int").resolve()
    runner = pe.PilotAttemptRunner(directory, termination_grace_seconds=0.0)
    cmd = [
        sys.executable,
        "-c",
        "import subprocess, sys, time; "
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(0.6)'], start_new_session=True); "
        "sys.stdout.write('ready\\n'); sys.stdout.flush(); "
        "time.sleep(10)",
    ]
    # Interrupt only after the child has written to stdout. Signalling the
    # pytest process after a fixed sleep races slow CI startup and teardown.
    import select

    communicate = subprocess.Popen.communicate

    def interrupt_once(process, *args, **kwargs):
        monkeypatch.setattr(subprocess.Popen, "communicate", communicate)
        readable, _, _ = select.select([process.stdout], [], [], 5.0)
        assert readable, "child did not report readiness"
        raise KeyboardInterrupt

    monkeypatch.setattr(subprocess.Popen, "communicate", interrupt_once)
    gc.collect()
    with warnings.catch_warnings(record=True) as caught_warnings:
        warnings.simplefilter("always")
        with pytest.raises(KeyboardInterrupt):
            runner.run(
                attempt_id="att-int",
                command=cmd,
                input_sha256="1" * 64,
                config_sha256="2" * 64,
                policy_sha256="3" * 64,
                timeout_seconds=5.0,
            )
        gc.collect()

    record = json.loads((directory / "att-int.json").read_text(encoding="utf-8"))
    assert record["status"] == "INTERRUPTED"
    assert record["failure_code"] == "SUPERVISION_INTERRUPTED"
    assert record["returncode"] == -signal.SIGKILL
    assert base64.b64decode(record["stdout_b64"]) == b"ready\n"
    _assert_child_cleanup(supervised_children)
    assert [w for w in caught_warnings if issubclass(w.category, ResourceWarning)] == []


def test_defect4c_unconfirmed_worker_termination_fails_closed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    directory = (tmp_path / "ns_unkillable").resolve()
    runner = pe.PilotAttemptRunner(directory, termination_grace_seconds=0.05)
    res_submod = sys.modules.get(f"{pe.__package__}._pilot_execution_reservations")
    if res_submod is not None:
        monkeypatch.setattr(res_submod, "_KILL_REAP_TIMEOUT_SECONDS", 0.05)
    if hasattr(pe, "_KILL_REAP_TIMEOUT_SECONDS"):
        monkeypatch.setattr(pe, "_KILL_REAP_TIMEOUT_SECONDS", 0.05)

    spawned: list[subprocess.Popen[bytes]] = []
    real_popen = subprocess.Popen

    def tracking_popen(*args, **kwargs):
        proc = real_popen(*args, **kwargs)
        spawned.append(proc)
        return proc

    monkeypatch.setattr(pe.subprocess, "Popen", tracking_popen)
    # Simulate signal delivery failure where the child refuses/survives termination signals
    monkeypatch.setattr(runner, "_signal_group", lambda _proc, _sig: None)

    try:
        with pytest.raises(pe.PilotAttemptError, match="WORKER_TERMINATION_UNCONFIRMED"):
            runner.run(
                attempt_id="att-unkillable",
                command=[sys.executable, "-c", "import time; time.sleep(5)"],
                input_sha256="a" * 64,
                config_sha256="b" * 64,
                policy_sha256="c" * 64,
                timeout_seconds=0.05,
            )
        record = json.loads((directory / "att-unkillable.json").read_text(encoding="utf-8"))
        assert record["status"] == "TIMED_OUT"
        assert record["returncode"] is None
        assert record["failure_code"] == "WORKER_TERMINATION_UNCONFIRMED"
        # Attempt and workload remain permanently consumed
        with pytest.raises(pe.PilotAttemptError, match="ATTEMPT_ALREADY_RESERVED"):
            runner.run(
                attempt_id="att-unkillable-retry",
                command=[sys.executable, "-c", "pass"],
                input_sha256="a" * 64,
                config_sha256="b" * 64,
                policy_sha256="c" * 64,
                timeout_seconds=1.0,
            )
    finally:
        for proc in spawned:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait(timeout=2.0)
