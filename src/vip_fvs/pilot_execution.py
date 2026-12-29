"""One-shot durable reservation and supervised pilot child execution.

This module provides an execution boundary only. It does not verify authority,
open media, load a model, select an index, or define a scheduler. An attempt ID
is permanently consumed once its exclusive reservation is created, including
when the process crashes while the reservation is still marked ``RUNNING``.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import os
from pathlib import Path
import signal
import subprocess
import time
from typing import Callable, Mapping, Sequence

from gate0.canonical_json import canonical_bytes

from ._pilot_execution_evidence import (
    _BUILD_CHECKPOINT_DOMAIN,
    _BUILD_CHECKPOINT_FIELDS,
    _TERMINAL_PHASE_DOMAIN,
    _attach_operational_finish_evidence,
    _read_completed_build_checkpoint_unlocked,
    _write_completed_build_checkpoint,
    _write_terminal_phase_evidence,
    read_completed_build_checkpoint,
    read_completed_build_checkpoint_identity,
)
from ._pilot_execution_telemetry import (
    _terminal_budget_extends,
    _validate_build_resource_ceilings,
    _validate_completed_build_budget,
    _validate_stage_c_telemetry,
    read_stage_c_telemetry,
)
from ._pilot_execution_io import (
    PilotAttemptError,
    _ATTEMPT_ID,
    _DIGEST,
    _KILL_REAP_TIMEOUT_SECONDS,
    _LOCAL_EXPLORATORY_RESERVATION_ENV,
    _LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV,
    _MAX_OPERATIONAL_HANDOFF_BYTES,
    _MAX_TERMINATION_GRACE_SECONDS,
    _MAX_TIMEOUT_SECONDS,
    _OPERATIONAL_DEADLINE_ENV,
    _OPERATIONAL_HANDOFF_KINDS,
    _canonical,
    _evidence_namespace_matches,
    _fsync_directory as _io_fsync_directory,
    _operational_namespace_matches,
    _poll_operational_handoff,
    _read_checkpoint_json,
    _reservation_lock,
    _signed_handoff_payload,
    _valid_digest,
    _valid_git_object_id,
    _write_all_and_fsync,
    _write_atomic_replacement_bytes,
)
from ._pilot_execution_lifecycle import (
    _ActualPilotLifecycleRequest,
    _execute_pilot_lifecycle_stages,
    _run_actual_pilot_lifecycle,
)
from ._pilot_execution_reservations import (
    _AttemptRunRequest,
    _abort_interrupted_process,
    _build_child_environment,
    _build_initial_attempt_records,
    _consume_local_exploratory_reservation,
    _drain_timed_out_process,
    _populate_terminal_attempt_fields,
    _prepare_and_validate_run_directory,
    _validate_attempt_commitments_and_runtime,
    _validate_attempt_identity_and_command,
    _validate_local_exploratory_for_run,
    _validate_operational_for_run,
    _validate_termination_grace,
    consume_operational_reservation,
)


@dataclass(frozen=True)
class PilotAttemptResult:
    attempt_id: str
    status: str
    returncode: int | None
    stdout: bytes
    stderr: bytes
    reservation_path: Path
    elapsed_seconds: float


def read_attempt_operational_handoff(
    reservation_dir: str | Path, *, evidence_namespace: str, attempt_id: str,
    kind: str, deadline_monotonic: float, expected_sha256: str | None = None,
    poll_interval_seconds: float = 0.1,
) -> tuple[bytes, str]:
    """Read one fixed attempt-bound issuer handoff before the original deadline."""
    return _poll_operational_handoff(
        (reservation_dir, evidence_namespace, attempt_id, kind),
        (deadline_monotonic, expected_sha256, poll_interval_seconds),
        monotonic_fn=time.monotonic,
        sleep_fn=time.sleep,
    )


def _sequence_pilot_lifecycle(
    *, start_runtime: Callable[[], object], build_and_seal: Callable[[object], object],
    verify_output: Callable[[object, object], object],
    admit_output: Callable[[object, object, object], object],
    authorize_retrieval: Callable[[object, object, object], object],
    retrieve_same_session: Callable[[object, object, object, object], object],
    deadline_check: Callable[[], None],
) -> tuple[object, object, object, object, object, object]:
    """One ordered stage sequence shared by the actual entrypoint and fixture harness."""
    callbacks = (
        start_runtime, build_and_seal, verify_output,
        admit_output, authorize_retrieval, retrieve_same_session,
    )
    return _execute_pilot_lifecycle_stages(callbacks, deadline_check)


def run_actual_pilot_lifecycle(
    *, runtime_startup: Mapping[str, object], spec: object, windows: Sequence[object],
    index_root: str | Path, query: str, top_k: int = 10,
) -> object:
    """Production child entrypoint for one supervised BUILD-to-RETRIEVAL attempt."""
    request = _ActualPilotLifecycleRequest(runtime_startup, spec, windows, index_root, query, top_k)
    return _run_actual_pilot_lifecycle(
        request, handoff_reader=read_attempt_operational_handoff, sequence_fn=_sequence_pilot_lifecycle,
    )


def _validate_and_reserve_attempt(
    runner: PilotAttemptRunner, req: _AttemptRunRequest,
) -> tuple[Path, dict[str, object], float]:
    runner._validate(
        req.attempt_id, req.command, req.input_sha256, req.config_sha256,
        req.policy_sha256, req.timeout_seconds, req.env,
    )
    if req.operational_reservation is not None and req.local_exploratory_reservation is not None:
        raise PilotAttemptError("MULTIPLE_SPECIALIZED_RESERVATIONS_REFUSED")
    _validate_local_exploratory_for_run(req, runner.reservation_dir)
    _validate_operational_for_run(req, runner.reservation_dir)
    _prepare_and_validate_run_directory(runner.reservation_dir, req.operational_reservation)
    reservation_path = runner.reservation_dir / f"{req.attempt_id}.json"
    started_wall, started_mono = time.time(), time.monotonic()
    record, workload_record = _build_initial_attempt_records(req, runner.reservation_dir, started_wall)
    workload_reservation = runner.reservation_dir / f"workload-{req.input_sha256}.json"
    with runner._reservation_lock():
        if os.path.lexists(reservation_path):
            raise PilotAttemptError("ATTEMPT_ALREADY_RESERVED")
        runner._reserve(workload_reservation, workload_record)
        runner._reserve(reservation_path, record)
    return reservation_path, record, started_mono


def _compute_communicate_timeout(req: _AttemptRunRequest, supervised_deadline: float) -> float:
    if req.operational_reservation is not None or req.local_exploratory_reservation is not None:
        return max(0.0, supervised_deadline - time.monotonic())
    return float(req.timeout_seconds)


def _spawn_and_await_child(
    runner: PilotAttemptRunner, req: _AttemptRunRequest,
) -> tuple[bytes, bytes, int | None, str]:
    supervised_deadline = time.monotonic() + float(req.timeout_seconds)
    child_env = runner._child_environment(
        req.env, req.operational_reservation, supervised_deadline, req.local_exploratory_reservation,
    )
    process = subprocess.Popen(
        list(req.command), cwd=req.cwd, env=child_env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        close_fds=True, start_new_session=True,
    )
    try:
        remaining = _compute_communicate_timeout(req, supervised_deadline)
        try:
            stdout, stderr = process.communicate(timeout=remaining)
            return stdout, stderr, process.returncode, ("SUCCEEDED" if process.returncode == 0 else "FAILED")
        except subprocess.TimeoutExpired as exc:
            stdout, stderr, returncode = _drain_timed_out_process(
                process, exc, runner.termination_grace_seconds, runner._signal_group,
            )
            return stdout, stderr, returncode, "TIMED_OUT"
    except BaseException as exc:
        exc._aborted_pilot_state = _abort_interrupted_process(  # type: ignore[attr-defined]
            process, runner.termination_grace_seconds, runner._signal_group, (b"", b""),
        )
        raise


def _record_interrupted_attempt(
    runner: PilotAttemptRunner,
    reservation_path: Path,
    record: dict[str, object],
    interrupted_info: tuple[tuple[bytes, bytes, int | None], float],
) -> None:
    (aborted_out, aborted_err, aborted_rc), started_mono = interrupted_info
    _populate_terminal_attempt_fields(record, "INTERRUPTED", (aborted_out, aborted_err), started_mono)
    record["returncode"] = aborted_rc
    record["failure_code"] = (
        "WORKER_TERMINATION_UNCONFIRMED" if aborted_rc is None else "SUPERVISION_INTERRUPTED"
    )
    runner._finish(reservation_path, record)


def _resolve_post_execution_failure_code(
    status: str, returncode: int | None, spawn_failure: str | None,
) -> str | None:
    if spawn_failure is not None:
        return spawn_failure
    if status == "TIMED_OUT" and returncode is None:
        return "WORKER_TERMINATION_UNCONFIRMED"
    return None


def _run_supervised_attempt(runner: PilotAttemptRunner, req: _AttemptRunRequest) -> PilotAttemptResult:
    reservation_path, record, started_mono = _validate_and_reserve_attempt(runner, req)
    stdout, stderr = b"", b""
    returncode: int | None = None
    spawn_failure: str | None = None
    try:
        stdout, stderr, returncode, status = _spawn_and_await_child(runner, req)
    except OSError:
        spawn_failure, status = "SPAWN_FAILED", "FAILED"
    except BaseException as exc:
        aborted_state = getattr(exc, "_aborted_pilot_state", (stdout, stderr, None))
        _record_interrupted_attempt(runner, reservation_path, record, (aborted_state, started_mono))
        raise
    failure_code = _resolve_post_execution_failure_code(status, returncode, spawn_failure)
    elapsed = _populate_terminal_attempt_fields(record, status, (stdout, stderr), started_mono)
    record["returncode"] = returncode
    if failure_code is not None:
        record["failure_code"] = failure_code
    runner._finish(reservation_path, record)
    if failure_code is not None:
        raise PilotAttemptError(failure_code)
    return PilotAttemptResult(req.attempt_id, status, returncode, stdout, stderr, reservation_path, elapsed)


class PilotAttemptRunner:
    """Reserve each attempt ID once and run one bounded child process for it."""

    def __init__(self, reservation_dir: str | Path, *, termination_grace_seconds: float = 2.0) -> None:
        self.termination_grace_seconds = _validate_termination_grace(termination_grace_seconds)
        self.reservation_dir = Path(reservation_dir)

    def run(
        self, *, attempt_id: str, command: Sequence[str], input_sha256: str,
        config_sha256: str, policy_sha256: str, timeout_seconds: float,
        cwd: str | Path | None = None, env: Mapping[str, str] | None = None,
        operational_reservation: Mapping[str, str] | None = None,
        local_exploratory_reservation: Mapping[str, str] | None = None,
    ) -> PilotAttemptResult:
        request = _AttemptRunRequest(
            attempt_id, command, input_sha256, config_sha256, policy_sha256,
            timeout_seconds, cwd, env, operational_reservation, local_exploratory_reservation,
        )
        return _run_supervised_attempt(self, request)

    def _child_environment(
        self, env: Mapping[str, str] | None, operational_reservation: Mapping[str, str] | None,
        supervised_deadline: float, local_exploratory_reservation: Mapping[str, str] | None = None,
    ) -> dict[str, str] | None:
        return _build_child_environment(
            self.reservation_dir, env, (operational_reservation, local_exploratory_reservation), supervised_deadline,
        )

    @staticmethod
    def _validate(
        attempt_id: object, command: object, input_sha256: object,
        config_sha256: object, policy_sha256: object, timeout_seconds: object, env: object,
    ) -> None:
        _validate_attempt_identity_and_command(attempt_id, command)
        _validate_attempt_commitments_and_runtime((input_sha256, config_sha256, policy_sha256), timeout_seconds, env)

    @staticmethod
    def _reserve(path: Path, record: dict[str, object]) -> None:
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(path, flags, 0o600)
        except FileExistsError as exc:
            raise PilotAttemptError("ATTEMPT_ALREADY_RESERVED") from exc
        except OSError as exc:
            raise PilotAttemptError("RESERVATION_FAILED") from exc
        try:
            _write_all_and_fsync(fd, _canonical(record) + b"\n")
        finally:
            os.close(fd)
        PilotAttemptRunner._fsync_directory(path.parent)

    @contextmanager
    def _reservation_lock(self):
        with _reservation_lock(self.reservation_dir):
            yield

    @staticmethod
    def _finish(path: Path, record: dict[str, object]) -> None:
        with _reservation_lock(path.parent):
            _attach_operational_finish_evidence(path.parent, record)
            _write_atomic_replacement_bytes(
                path, _canonical(record) + b"\n", fsync_dir_fn=PilotAttemptRunner._fsync_directory,
            )

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        _io_fsync_directory(path)

    @staticmethod
    def _signal_group(process: subprocess.Popen[bytes], signum: int) -> None:
        try:
            os.killpg(process.pid, signum)
        except ProcessLookupError:
            pass


def consume_local_exploratory_reservation(
    *, attempt_id: str, binding_sha256: str, grant_sha256: str, workload_sha256: str,
    configuration_sha256: str, command: Sequence[str], source_commit: str, source_tree: str,
    evidence_namespace: str, temp_root: str, consume: bool = True,
) -> bool:
    """Validate the live supervisor-owned attempt and durably consume its exact grant once."""
    expected_base = {
        "attempt_id": attempt_id, "binding_sha256": binding_sha256,
        "grant_sha256": grant_sha256, "workload_sha256": workload_sha256,
        "configuration_sha256": configuration_sha256, "evidence_namespace": evidence_namespace,
        "source_commit": source_commit, "source_tree": source_tree, "temp_root": temp_root,
    }
    return _consume_local_exploratory_reservation(
        expected_base, command, consume=consume, reserve_fn=PilotAttemptRunner._reserve,
    )


def write_completed_build_checkpoint(
    reservation_dir: str | Path, *, attempt_id: str, reservation_id: str,
    release_sha256: str, workload_sha256: str, build_authority_sha256: str,
    execution_identity_sha256: str, runtime_representation_identity_sha256: str,
    stage_c_telemetry: Mapping[str, object], budget_snapshot: Mapping[str, object],
    resource_ceilings: Mapping[str, object], source_window_manifest_sha256: str,
    ordered_window_fingerprints: Sequence[str], sealed_output_commitments: Mapping[str, object],
) -> tuple[Path, str]:
    """Persist one immutable BUILD checkpoint beside the existing attempt record."""
    identity = {
        "attempt_id": attempt_id, "reservation_id": reservation_id,
        "release_sha256": release_sha256, "workload_sha256": workload_sha256,
        "build_authority_sha256": build_authority_sha256,
        "execution_identity_sha256": execution_identity_sha256,
        "runtime_representation_identity_sha256": runtime_representation_identity_sha256,
        "source_window_manifest_sha256": source_window_manifest_sha256,
    }
    evidence = {
        "stage_c_telemetry": stage_c_telemetry, "budget_snapshot": budget_snapshot,
        "resource_ceilings": resource_ceilings,
        "ordered_window_fingerprints": ordered_window_fingerprints,
        "sealed_output_commitments": sealed_output_commitments,
    }
    return _write_completed_build_checkpoint(reservation_dir, identity, evidence)


def write_terminal_phase_evidence(
    reservation_dir: str | Path, *, attempt_id: str, build_checkpoint_sha256: str,
    outcome: str, reason_code: str | None, budget_snapshot: Mapping[str, object],
    retrieval_summary: Mapping[str, object] | None,
) -> tuple[Path, str]:
    """Publish child-attributable final phase evidence for supervisor Record C."""
    return _write_terminal_phase_evidence(
        reservation_dir,
        (attempt_id, build_checkpoint_sha256),
        (outcome, reason_code),
        (budget_snapshot, retrieval_summary),
    )
