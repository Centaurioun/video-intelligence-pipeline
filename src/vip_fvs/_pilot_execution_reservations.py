"""Attempt parameter validation, process supervision, and durable reservation consumers."""
from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import time
from typing import Any, Callable, Mapping, Sequence

from gate0.canonical_json import canonical_bytes

from ._pilot_execution_io import (
    PilotAttemptError,
    _KILL_REAP_TIMEOUT_SECONDS,
    _LOCAL_EXPLORATORY_RESERVATION_ENV,
    _LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV,
    _MAX_TERMINATION_GRACE_SECONDS,
    _MAX_TIMEOUT_SECONDS,
    _OPERATIONAL_DEADLINE_ENV,
    _canonical,
    _digests_valid,
    _is_finite_number,
    _mapping_matches,
    _operational_namespace_matches,
    _read_checkpoint_json,
    _read_operational_reservation_json,
    _reservation_lock,
    _try_write_exclusive_bytes,
    _valid_attempt_id,
    _valid_digest,
    _valid_git_object_id,
)

_LOCAL_EXPLORATORY_KEYS = frozenset({
    "attempt_id", "binding_sha256", "grant_sha256", "workload_sha256",
    "configuration_sha256", "command_sha256", "evidence_namespace",
    "source_commit", "source_tree", "temp_root",
})
_LOCAL_EXPLORATORY_DIGEST_KEYS = (
    "binding_sha256", "grant_sha256", "workload_sha256",
    "configuration_sha256", "command_sha256",
)
_LOCAL_EXPLORATORY_RESERVED_ENV_KEYS = (
    _LOCAL_EXPLORATORY_RESERVATION_ENV, _LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV,
)
_OPERATIONAL_RESERVATION_KEYS = frozenset({
    "reservation_id", "workload_sha256", "release_sha256", "execution_command",
    "configuration_sha256", "execution_identity_sha256", "build_authority_sha256",
    "evidence_namespace", "runtime_representation_identity_sha256",
})
_OPERATIONAL_RESERVATION_DIGEST_KEYS = (
    "workload_sha256", "release_sha256", "configuration_sha256",
    "execution_identity_sha256", "build_authority_sha256",
    "runtime_representation_identity_sha256",
)
_OPERATIONAL_SNAPSHOT_REQUIRED_KEYS = frozenset({
    "release_sha256", "attempt_id", "workload_sha256", "reservation_id",
    "evidence_namespace", "execution_identity_sha256",
    "runtime_representation_identity_sha256", "build_authority_sha256",
})
_OPERATIONAL_SNAPSHOT_DIGEST_KEYS = (
    "release_sha256", "workload_sha256", "execution_identity_sha256",
    "runtime_representation_identity_sha256", "build_authority_sha256",
)


@dataclass(frozen=True)
class _AttemptRunRequest:
    attempt_id: str
    command: Sequence[str]
    input_sha256: str
    config_sha256: str
    policy_sha256: str
    timeout_seconds: float
    cwd: str | Path | None
    env: Mapping[str, str] | None
    operational_reservation: Mapping[str, str] | None
    local_exploratory_reservation: Mapping[str, str] | None


def _validate_termination_grace(termination_grace_seconds: object) -> float:
    if not _is_finite_number(termination_grace_seconds):
        raise PilotAttemptError("INVALID_TERMINATION_GRACE")
    value = float(termination_grace_seconds)  # type: ignore[arg-type]
    if not 0 <= value <= _MAX_TERMINATION_GRACE_SECONDS:
        raise PilotAttemptError("INVALID_TERMINATION_GRACE")
    return value


def _is_valid_command_part(part: object) -> bool:
    return type(part) is str and bool(part) and "\x00" not in part


def _is_valid_command_sequence(command: object) -> bool:
    if not isinstance(command, (list, tuple)) or not command:
        return False
    return all(_is_valid_command_part(part) for part in command)


def _is_valid_timeout_seconds(timeout_seconds: object) -> bool:
    return _is_finite_number(timeout_seconds) and 0 < float(timeout_seconds) <= _MAX_TIMEOUT_SECONDS  # type: ignore[arg-type]


def _is_clean_env_pair(key: object, value: object) -> bool:
    if type(key) is not str or type(value) is not str:
        return False
    return "\x00" not in key and "\x00" not in value


def _is_valid_environment_mapping(env: object) -> bool:
    if env is None:
        return True
    if not isinstance(env, Mapping):
        return False
    return all(_is_clean_env_pair(key, value) for key, value in env.items())


def _validate_attempt_identity_and_command(attempt_id: object, command: object) -> None:
    if not _valid_attempt_id(attempt_id):
        raise PilotAttemptError("INVALID_ATTEMPT_ID")
    if not _is_valid_command_sequence(command):
        raise PilotAttemptError("INVALID_COMMAND")


def _validate_attempt_commitments_and_runtime(
    commitments: tuple[object, object, object], timeout_seconds: object, env: object,
) -> None:
    if not all(_valid_digest(value) for value in commitments):
        raise PilotAttemptError("INVALID_COMMITMENT")
    if not _is_valid_timeout_seconds(timeout_seconds):
        raise PilotAttemptError("INVALID_TIMEOUT")
    if not _is_valid_environment_mapping(env):
        raise PilotAttemptError("INVALID_ENVIRONMENT")


def _local_exploratory_shape_valid(res: object, attempt_id: str) -> bool:
    if not isinstance(res, Mapping) or set(res) != _LOCAL_EXPLORATORY_KEYS:
        return False
    if res.get("attempt_id") != attempt_id or not _digests_valid(res, _LOCAL_EXPLORATORY_DIGEST_KEYS):
        return False
    return _valid_git_object_id(res.get("source_commit")) and _valid_git_object_id(res.get("source_tree"))


def _local_exploratory_binding_valid(
    res: object, req: _AttemptRunRequest, reservation_dir: Path,
) -> bool:
    if not _local_exploratory_shape_valid(res, req.attempt_id):
        return False
    assert isinstance(res, Mapping)
    if req.input_sha256 != res["workload_sha256"] or req.config_sha256 != res["configuration_sha256"]:
        return False
    namespace, temp_root = res.get("evidence_namespace"), res.get("temp_root")
    if type(namespace) is not str or type(temp_root) is not str:
        return False
    if hashlib.sha256(canonical_bytes(list(req.command))).hexdigest() != res.get("command_sha256"):
        return False
    return Path(temp_root) == Path(namespace) / "tmp" and _operational_namespace_matches(reservation_dir, namespace)


def _has_reserved_exploratory_env(env: Mapping[str, str] | None) -> bool:
    return env is not None and any(key in env for key in _LOCAL_EXPLORATORY_RESERVED_ENV_KEYS)


def _validate_local_exploratory_for_run(req: _AttemptRunRequest, reservation_dir: Path) -> None:
    if req.local_exploratory_reservation is None:
        return
    if not _local_exploratory_binding_valid(req.local_exploratory_reservation, req, reservation_dir):
        raise PilotAttemptError("INVALID_LOCAL_EXPLORATORY_RESERVATION")
    if _has_reserved_exploratory_env(req.env):
        raise PilotAttemptError("LOCAL_EXPLORATORY_SUPERVISOR_ENVIRONMENT_RESERVED")


def _is_nonempty_str_sequence(values: object, *, require_list: bool) -> bool:
    if require_list and type(values) is not list:
        return False
    if not isinstance(values, Sequence) or not values:
        return False
    return all(type(item) is str and bool(item) for item in values)


def _operational_reservation_shape_valid(res: object) -> bool:
    if not isinstance(res, Mapping) or set(res) != _OPERATIONAL_RESERVATION_KEYS:
        return False
    if not _valid_attempt_id(res.get("reservation_id")) or not _digests_valid(res, _OPERATIONAL_RESERVATION_DIGEST_KEYS):
        return False
    return _is_nonempty_str_sequence(res.get("execution_command"), require_list=True)


def _operational_reservation_binding_valid(
    res: object, req: _AttemptRunRequest, reservation_dir: Path,
) -> bool:
    if not _operational_reservation_shape_valid(res):
        return False
    assert isinstance(res, Mapping)
    namespace = res.get("evidence_namespace")
    if type(namespace) is not str or not namespace:
        return False
    if list(req.command) != res["execution_command"]:
        return False
    if req.config_sha256 != res["configuration_sha256"] or req.input_sha256 != res["workload_sha256"]:
        return False
    return _operational_namespace_matches(reservation_dir, namespace)


def _validate_operational_for_run(req: _AttemptRunRequest, reservation_dir: Path) -> None:
    if req.operational_reservation is None:
        return
    if not _operational_reservation_binding_valid(req.operational_reservation, req, reservation_dir):
        raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION")
    if req.env is not None and _OPERATIONAL_DEADLINE_ENV in req.env:
        raise PilotAttemptError("OPERATIONAL_DEADLINE_ENVIRONMENT_RESERVED")


def _prepare_and_validate_run_directory(
    reservation_dir: Path, operational_reservation: Mapping[str, str] | None,
) -> None:
    reservation_dir.mkdir(parents=True, exist_ok=True)
    if reservation_dir.is_symlink() or not reservation_dir.is_dir():
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    if operational_reservation is not None:
        if not _operational_namespace_matches(reservation_dir, operational_reservation["evidence_namespace"]):
            raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")


def _build_initial_attempt_records(
    req: _AttemptRunRequest, reservation_dir: Path, started_wall: float,
) -> tuple[dict[str, object], dict[str, object]]:
    command_sha = hashlib.sha256(_canonical(list(req.command))).hexdigest()
    evidence_root_sha = hashlib.sha256(
        os.fsencode(str(reservation_dir.resolve(strict=False)))
    ).hexdigest()
    record: dict[str, object] = {
        "schema_id": "vip07.pilot-attempt.v1", "attempt_id": req.attempt_id,
        "input_sha256": req.input_sha256, "config_sha256": req.config_sha256,
        "policy_sha256": req.policy_sha256, "command_sha256": command_sha,
        "evidence_root_sha256": evidence_root_sha, "status": "RUNNING",
        "started_at_unix_seconds": started_wall,
    }
    if req.operational_reservation is not None:
        record["operational_reservation"] = dict(req.operational_reservation)
    if req.local_exploratory_reservation is not None:
        record["local_exploratory_reservation"] = dict(req.local_exploratory_reservation)
    workload_record: dict[str, object] = {
        "schema_id": "vip07.pilot-workload-reservation.v1",
        "input_sha256": req.input_sha256, "config_sha256": req.config_sha256,
        "policy_sha256": req.policy_sha256, "command_sha256": command_sha,
        "evidence_root_sha256": evidence_root_sha, "attempt_id": req.attempt_id,
        "reserved_at_unix_seconds": started_wall,
    }
    return record, workload_record


def _build_child_environment(
    reservation_dir: Path,
    env: Mapping[str, str] | None,
    reservations: tuple[Mapping[str, str] | None, Mapping[str, str] | None],
    supervised_deadline: float,
) -> dict[str, str] | None:
    operational_reservation, local_exploratory_reservation = reservations
    if operational_reservation is None and local_exploratory_reservation is None:
        return dict(env) if env is not None else None
    child_env = dict(os.environ if env is None else env)
    if operational_reservation is not None:
        child_env[_OPERATIONAL_DEADLINE_ENV] = repr(float(supervised_deadline))
    if local_exploratory_reservation is not None:
        child_env[_LOCAL_EXPLORATORY_RESERVATION_ENV] = str(reservation_dir)
        child_env[_LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV] = str(os.getpid())
    return child_env


def _close_pipe_quietly(pipe: object) -> None:
    if pipe is not None:
        try:
            pipe.close()  # type: ignore[attr-defined]
        except OSError:
            pass


def _close_process_pipes(process: subprocess.Popen[bytes]) -> None:
    _close_pipe_quietly(process.stdout)
    _close_pipe_quietly(process.stderr)


def _reap_direct_child_after_pipe_close(
    process: subprocess.Popen[bytes], reap_timeout: float,
) -> int | None:
    _close_process_pipes(process)
    if process.poll() is None:
        try:
            process.wait(timeout=reap_timeout)
        except subprocess.TimeoutExpired:
            pass
    return process.returncode


def _communicate_with_timeout_salvage(
    process: subprocess.Popen[bytes], timeout: float, fallback_io: tuple[bytes, bytes],
) -> tuple[bytes, bytes, bool]:
    stdout, stderr = fallback_io
    try:
        out, err = process.communicate(timeout=timeout)
        return out or stdout, err or stderr, True
    except subprocess.TimeoutExpired as exc:
        return exc.output or stdout, exc.stderr or stderr, False


def _kill_and_reap_after_grace(
    process: subprocess.Popen[bytes],
    fallback_io: tuple[bytes, bytes],
    signal_group_fn: Callable[[subprocess.Popen[bytes], int], None],
) -> tuple[bytes, bytes]:
    signal_group_fn(process, signal.SIGKILL)
    merged_out, merged_err, _ = _communicate_with_timeout_salvage(
        process, _KILL_REAP_TIMEOUT_SECONDS, fallback_io,
    )
    _reap_direct_child_after_pipe_close(process, _KILL_REAP_TIMEOUT_SECONDS)
    return merged_out, merged_err


def _drain_timed_out_process(
    process: subprocess.Popen[bytes],
    initial_exc: subprocess.TimeoutExpired,
    grace_seconds: float,
    signal_group_fn: Callable[[subprocess.Popen[bytes], int], None],
) -> tuple[bytes, bytes, int | None]:
    fallback = (initial_exc.output or b"", initial_exc.stderr or b"")
    signal_group_fn(process, signal.SIGTERM)
    merged_out, merged_err, completed = _communicate_with_timeout_salvage(
        process, grace_seconds, fallback,
    )
    if not completed:
        merged_out, merged_err = _kill_and_reap_after_grace(
            process, (merged_out, merged_err), signal_group_fn,
        )
    else:
        _close_process_pipes(process)
    return merged_out, merged_err, process.returncode


def _abort_interrupted_process(
    process: subprocess.Popen[bytes] | None,
    grace_seconds: float,
    signal_group_fn: Callable[[subprocess.Popen[bytes], int], None],
    prior_io: tuple[bytes, bytes],
) -> tuple[bytes, bytes, int | None]:
    if process is None:
        return prior_io[0], prior_io[1], None
    reap_budget = max(grace_seconds, _KILL_REAP_TIMEOUT_SECONDS)
    try:
        if process.poll() is None:
            signal_group_fn(process, signal.SIGKILL)
        stdout, stderr, _ = _communicate_with_timeout_salvage(process, reap_budget, prior_io)
    finally:
        returncode = _reap_direct_child_after_pipe_close(process, _KILL_REAP_TIMEOUT_SECONDS)
    return stdout, stderr, returncode


def _populate_terminal_attempt_fields(
    record: dict[str, object], status: str, io_streams: tuple[bytes, bytes], started_mono: float,
) -> float:
    stdout, stderr = io_streams
    elapsed = max(0.0, time.monotonic() - started_mono)
    record.update({
        "status": status,
        "stdout_b64": base64.b64encode(stdout).decode("ascii"),
        "stderr_b64": base64.b64encode(stderr).decode("ascii"),
        "finished_at_unix_seconds": time.time(),
        "elapsed_seconds": elapsed,
    })
    return elapsed


def _exploratory_supervisor_pid(evidence_namespace: str) -> int | None:
    directory_value = os.environ.get(_LOCAL_EXPLORATORY_RESERVATION_ENV)
    supervisor_value = os.environ.get(_LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV)
    if type(directory_value) is not str or directory_value != evidence_namespace:
        return None
    if type(supervisor_value) is not str or not supervisor_value.isdecimal():
        return None
    pid = int(supervisor_value)
    return pid if pid == os.getppid() else None


def _exploratory_commitments_valid(
    expected_local: Mapping[str, object], command: Sequence[str],
) -> bool:
    digest_keys = ("binding_sha256", "grant_sha256", "workload_sha256", "configuration_sha256")
    if not _digests_valid(expected_local, digest_keys):
        return False
    if not _valid_git_object_id(expected_local["source_commit"]):
        return False
    if not _valid_git_object_id(expected_local["source_tree"]):
        return False
    return _is_nonempty_str_sequence(command, require_list=False)


def _require_exploratory_directory(evidence_namespace: str, temp_root: str) -> Path:
    directory = Path(evidence_namespace)
    if str(directory) != evidence_namespace or not directory.is_absolute():
        raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_NAMESPACE_MISMATCH")
    if not _operational_namespace_matches(directory, evidence_namespace) or Path(temp_root) != directory / "tmp":
        raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_NAMESPACE_MISMATCH")
    return directory


def _exploratory_records_match(
    attempt: Mapping[str, object],
    workload: Mapping[str, object],
    expected_local: dict[str, object],
    supervisor_command_sha: str,
) -> bool:
    shared = {
        "attempt_id": expected_local["attempt_id"],
        "input_sha256": expected_local["workload_sha256"],
        "config_sha256": expected_local["configuration_sha256"],
        "policy_sha256": expected_local["grant_sha256"],
        "command_sha256": supervisor_command_sha,
    }
    attempt_expected = {
        **shared, "schema_id": "vip07.pilot-attempt.v1", "status": "RUNNING",
        "local_exploratory_reservation": expected_local,
    }
    workload_expected = {**shared, "schema_id": "vip07.pilot-workload-reservation.v1"}
    return _mapping_matches(attempt, attempt_expected) and _mapping_matches(workload, workload_expected)


def _load_unconsumed_exploratory_pair(
    directory: Path, attempt_id: str, workload_sha256: str, consumed_path: Path,
) -> tuple[dict[str, object], dict[str, object]]:
    try:
        attempt = _read_checkpoint_json(directory / f"{attempt_id}.json")
        workload = _read_checkpoint_json(directory / f"workload-{workload_sha256}.json")
    except PilotAttemptError as exc:
        raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_UNAVAILABLE") from exc
    if os.path.lexists(consumed_path):
        raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_MISMATCH_OR_CONSUMED")
    return attempt, workload


def _consume_local_exploratory_reservation(
    expected_base: dict[str, Any],
    command: Sequence[str],
    *,
    consume: bool,
    reserve_fn: Callable[[Path, dict[str, object]], None],
) -> bool:
    namespace = expected_base["evidence_namespace"]
    supervisor_pid = _exploratory_supervisor_pid(namespace)
    if supervisor_pid is None or not _exploratory_commitments_valid(expected_base, command):
        raise PilotAttemptError("LOCAL_EXPLORATORY_SUPERVISOR_IDENTITY_MISMATCH")
    directory = _require_exploratory_directory(namespace, expected_base["temp_root"])
    expected_local: dict[str, object] = {
        **expected_base,
        "command_sha256": hashlib.sha256(canonical_bytes(list(command))).hexdigest(),
    }
    attempt_id = expected_base["attempt_id"]
    consumed_path = directory / f"local-exploratory-{attempt_id}.consumed.json"
    supervisor_cmd_sha = hashlib.sha256(_canonical(list(command))).hexdigest()
    with _reservation_lock(directory):
        attempt, workload = _load_unconsumed_exploratory_pair(
            directory, attempt_id, expected_base["workload_sha256"], consumed_path,
        )
        if not _exploratory_records_match(attempt, workload, expected_local, supervisor_cmd_sha):
            raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_MISMATCH_OR_CONSUMED")
        if consume:
            reserve_fn(consumed_path, {
                "schema_id": "vip07.local-exploratory-reservation-consumed.v1",
                **expected_local,
                "supervisor_pid": supervisor_pid,
                "child_pid": os.getpid(),
                "consumed_at_unix_seconds": time.time(),
            })
    return True


def _is_valid_operational_snapshot(snapshot: object) -> bool:
    if not isinstance(snapshot, Mapping) or not _OPERATIONAL_SNAPSHOT_REQUIRED_KEYS.issubset(snapshot):
        return False
    if not _digests_valid(snapshot, _OPERATIONAL_SNAPSHOT_DIGEST_KEYS):
        return False
    if not _valid_attempt_id(snapshot.get("attempt_id")) or not _valid_attempt_id(snapshot.get("reservation_id")):
        return False
    namespace = snapshot.get("evidence_namespace")
    return type(namespace) is str and bool(namespace)


def _require_operational_directory(reservation_dir: str | Path, namespace: str) -> Path:
    directory = Path(reservation_dir)
    if directory.is_symlink() or not directory.is_dir():
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    if not _operational_namespace_matches(directory, namespace):
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    return directory


def _operational_record_matches_snapshot(
    record: Mapping[str, object], snapshot: Mapping[str, object], directory: Path,
) -> bool:
    bound = record.get("operational_reservation")
    if not isinstance(bound, dict):
        return False
    record_expected = {
        "schema_id": "vip07.pilot-attempt.v1",
        "attempt_id": snapshot["attempt_id"],
        "status": "RUNNING",
        "input_sha256": snapshot["workload_sha256"],
        "evidence_root_sha256": hashlib.sha256(os.fsencode(str(directory.resolve(strict=True)))).hexdigest(),
        "command_sha256": hashlib.sha256(_canonical(bound.get("execution_command"))).hexdigest(),
    }
    bound_expected = {
        "reservation_id": snapshot["reservation_id"],
        "workload_sha256": snapshot["workload_sha256"],
        "release_sha256": snapshot["release_sha256"],
        "evidence_namespace": snapshot["evidence_namespace"],
        "configuration_sha256": record.get("config_sha256"),
        "execution_identity_sha256": snapshot["execution_identity_sha256"],
        "build_authority_sha256": snapshot["build_authority_sha256"],
        "runtime_representation_identity_sha256": snapshot["runtime_representation_identity_sha256"],
    }
    return _mapping_matches(record, record_expected) and _mapping_matches(bound, bound_expected)


def consume_operational_reservation(
    snapshot: Mapping[str, object], *, reservation_dir: str | Path,
) -> bool:
    """Durably consume one signed operational reservation before model construction."""
    if not _is_valid_operational_snapshot(snapshot):
        raise PilotAttemptError("INVALID_OPERATIONAL_PROOF")
    directory = _require_operational_directory(reservation_dir, str(snapshot["evidence_namespace"]))
    with _reservation_lock(directory):
        record = _read_operational_reservation_json(directory / f"{snapshot['attempt_id']}.json")
        if not _operational_record_matches_snapshot(record, snapshot, directory):
            raise PilotAttemptError("OPERATIONAL_RESERVATION_MISMATCH")
        marker_id = hashlib.sha256(str(snapshot["reservation_id"]).encode("utf-8")).hexdigest()
        payload = _canonical({
            "schema_id": "vip07.operational-reservation-consumed.v1",
            "attempt_id": snapshot["attempt_id"],
            "workload_sha256": snapshot["workload_sha256"],
            "reservation_id": snapshot["reservation_id"],
            "release_sha256": snapshot["release_sha256"],
            "evidence_namespace": snapshot["evidence_namespace"],
            "consumed_at_unix_seconds": time.time(),
        }) + b"\n"
        return _try_write_exclusive_bytes(
            directory / f"operational-{marker_id}.consumed.json",
            payload,
            error_code="OPERATIONAL_RESERVATION_CONSUMPTION_FAILED",
        )
