"""One-shot durable reservation and supervised pilot child execution.

This module provides an execution boundary only. It does not verify authority,
open media, load a model, select an index, or define a scheduler. An attempt ID
is permanently consumed once its exclusive reservation is created, including
when the process crashes while the reservation is still marked ``RUNNING``.
"""
from __future__ import annotations

from dataclasses import dataclass
import base64
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import time
from typing import Mapping, Sequence
from uuid import uuid4


_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_ATTEMPT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_MAX_TIMEOUT_SECONDS = 24 * 60 * 60
_MAX_TERMINATION_GRACE_SECONDS = 30
_KILL_REAP_TIMEOUT_SECONDS = 1.0


class PilotAttemptError(RuntimeError):
    """Invalid or previously consumed attempt, or a terminal spawn failure."""


@dataclass(frozen=True)
class PilotAttemptResult:
    attempt_id: str
    status: str
    returncode: int | None
    stdout: bytes
    stderr: bytes
    reservation_path: Path
    elapsed_seconds: float


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def _valid_digest(value: object) -> bool:
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _evidence_namespace_matches(directory: Path, namespace: str) -> bool:
    parts = Path(namespace).parts
    return bool(parts) and all(part not in {".", "..", "/", "\\"} for part in parts) and tuple(directory.parts[-len(parts):]) == parts


def _operational_namespace_matches(directory: Path, namespace: str) -> bool:
    """Bind an operational reservation namespace to one absolute canonical path."""
    if type(namespace) is not str or not namespace or not Path(namespace).is_absolute():
        return False
    signed_path = Path(namespace)
    if str(signed_path) != namespace or any(part in {".", ".."} for part in signed_path.parts):
        return False
    raw_directory = os.fspath(directory)
    requested = Path(raw_directory)
    if (not requested.is_absolute() or str(requested) != raw_directory
            or any(part in {".", ".."} for part in requested.parts)
            or requested != signed_path):
        return False
    # Existing symlink ancestors can redirect creation or later access to another root.
    cursor = signed_path
    while True:
        if cursor.is_symlink():
            return False
        if cursor.parent == cursor:
            break
        cursor = cursor.parent
    try:
        return requested.resolve(strict=False) == signed_path
    except OSError:
        return False


class PilotAttemptRunner:
    """Reserve each attempt ID once and run one bounded child process for it."""

    def __init__(self, reservation_dir: str | Path, *, termination_grace_seconds: float = 2.0):
        if (type(termination_grace_seconds) not in (int, float)
                or not math.isfinite(termination_grace_seconds)
                or not 0 <= termination_grace_seconds <= _MAX_TERMINATION_GRACE_SECONDS):
            raise PilotAttemptError("INVALID_TERMINATION_GRACE")
        self.reservation_dir = Path(reservation_dir)
        self.termination_grace_seconds = float(termination_grace_seconds)

    def run(self, *, attempt_id: str, command: Sequence[str], input_sha256: str,
            config_sha256: str, policy_sha256: str, timeout_seconds: float,
            cwd: str | Path | None = None, env: Mapping[str, str] | None = None,
            operational_reservation: Mapping[str, str] | None = None) -> PilotAttemptResult:
        self._validate(attempt_id, command, input_sha256, config_sha256,
                       policy_sha256, timeout_seconds, env)
        if operational_reservation is not None and (
            not isinstance(operational_reservation, Mapping)
            or set(operational_reservation) != {
                "reservation_id", "workload_sha256", "release_sha256", "execution_command",
                "configuration_sha256", "execution_identity_sha256", "build_authority_sha256",
                "evidence_namespace", "runtime_representation_identity_sha256",
            }
            or type(operational_reservation.get("reservation_id")) is not str
            or not _ATTEMPT_ID.fullmatch(operational_reservation["reservation_id"])
            or not all(_valid_digest(operational_reservation.get(key)) for key in (
                "workload_sha256", "release_sha256", "configuration_sha256",
                "execution_identity_sha256", "build_authority_sha256", "runtime_representation_identity_sha256",
            ))
            or type(operational_reservation.get("execution_command")) is not list
            or not operational_reservation["execution_command"]
            or any(type(item) is not str or not item for item in operational_reservation["execution_command"])
            or type(operational_reservation.get("evidence_namespace")) is not str
            or not operational_reservation["evidence_namespace"]
            or list(command) != operational_reservation["execution_command"]
            or config_sha256 != operational_reservation["configuration_sha256"]
            or input_sha256 != operational_reservation["workload_sha256"]
            or not _operational_namespace_matches(self.reservation_dir, operational_reservation["evidence_namespace"])
        ):
            raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION")
        self.reservation_dir.mkdir(parents=True, exist_ok=True)
        if (self.reservation_dir.is_symlink() or not self.reservation_dir.is_dir()
                or (operational_reservation is not None and not _operational_namespace_matches(
                    self.reservation_dir, operational_reservation["evidence_namespace"]
                ))):
            raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
        reservation = self.reservation_dir / f"{attempt_id}.json"
        started_wall = time.time()
        started_mono = time.monotonic()
        record: dict[str, object] = {
            "schema_id": "vip07.pilot-attempt.v1",
            "attempt_id": attempt_id,
            "input_sha256": input_sha256,
            "config_sha256": config_sha256,
            "policy_sha256": policy_sha256,
            "command_sha256": hashlib.sha256(_canonical(list(command))).hexdigest(),
            "evidence_root_sha256": hashlib.sha256(
                os.fsencode(str(self.reservation_dir.resolve(strict=False)))
            ).hexdigest(),
            "status": "RUNNING",
            "started_at_unix_seconds": started_wall,
        }
        if operational_reservation is not None:
            record["operational_reservation"] = dict(operational_reservation)
        # The BUILD authority is the one-shot identity for its signed workload.
        # A caller cannot repeat it by choosing another attempt label or rebuilding
        # the launcher after the original process has exited.
        workload_reservation = self.reservation_dir / f"workload-{input_sha256}.json"
        with self._reservation_lock():
            if os.path.lexists(reservation):
                raise PilotAttemptError("ATTEMPT_ALREADY_RESERVED")
            self._reserve(workload_reservation, {
                "schema_id": "vip07.pilot-workload-reservation.v1",
                "input_sha256": input_sha256,
                "config_sha256": config_sha256,
                "policy_sha256": policy_sha256,
                "command_sha256": record["command_sha256"],
                "evidence_root_sha256": record["evidence_root_sha256"],
                "attempt_id": attempt_id,
                "reserved_at_unix_seconds": started_wall,
            })
            self._reserve(reservation, record)

        process: subprocess.Popen[bytes] | None = None
        stdout = b""
        stderr = b""
        returncode: int | None = None
        status = "FAILED"
        failure_code: str | None = None
        try:
            process = subprocess.Popen(
                list(command), cwd=cwd, env=dict(env) if env is not None else None,
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                close_fds=True, start_new_session=True,
            )
            try:
                stdout, stderr = process.communicate(timeout=float(timeout_seconds))
                returncode = process.returncode
                status = "SUCCEEDED" if returncode == 0 else "FAILED"
            except subprocess.TimeoutExpired as exc:
                stdout = exc.output or b""
                stderr = exc.stderr or b""
                self._signal_group(process, signal.SIGTERM)
                try:
                    final_stdout, final_stderr = process.communicate(
                        timeout=self.termination_grace_seconds
                    )
                except subprocess.TimeoutExpired as final_exc:
                    stdout = final_exc.output or stdout
                    stderr = final_exc.stderr or stderr
                    self._signal_group(process, signal.SIGKILL)
                    try:
                        final_stdout, final_stderr = process.communicate(
                            timeout=_KILL_REAP_TIMEOUT_SECONDS
                        )
                    except subprocess.TimeoutExpired as killed_exc:
                        final_stdout = killed_exc.output or stdout
                        final_stderr = killed_exc.stderr or stderr
                stdout = final_stdout or stdout
                stderr = final_stderr or stderr
                returncode = process.returncode
                status = "TIMED_OUT"
        except OSError:
            failure_code = "SPAWN_FAILED"
            status = "FAILED"
        except BaseException:
            if process is not None and process.poll() is None:
                self._signal_group(process, signal.SIGKILL)
                try:
                    stdout, stderr = process.communicate(timeout=self.termination_grace_seconds)
                except subprocess.TimeoutExpired:
                    pass
            record.update({
                "status": "INTERRUPTED",
                "failure_code": "SUPERVISION_INTERRUPTED",
                "stdout_b64": base64.b64encode(stdout).decode("ascii"),
                "stderr_b64": base64.b64encode(stderr).decode("ascii"),
                "finished_at_unix_seconds": time.time(),
                "elapsed_seconds": max(0.0, time.monotonic() - started_mono),
            })
            self._finish(reservation, record)
            raise

        elapsed = max(0.0, time.monotonic() - started_mono)
        record.update({
            "status": status,
            "returncode": returncode,
            "stdout_b64": base64.b64encode(stdout).decode("ascii"),
            "stderr_b64": base64.b64encode(stderr).decode("ascii"),
            "finished_at_unix_seconds": time.time(),
            "elapsed_seconds": elapsed,
        })
        if failure_code is not None:
            record["failure_code"] = failure_code
        self._finish(reservation, record)
        if failure_code is not None:
            raise PilotAttemptError(failure_code)
        return PilotAttemptResult(attempt_id, status, returncode, stdout, stderr, reservation, elapsed)

    @staticmethod
    def _validate(attempt_id: object, command: object, input_sha256: object,
                  config_sha256: object, policy_sha256: object,
                  timeout_seconds: object, env: object) -> None:
        if type(attempt_id) is not str or not _ATTEMPT_ID.fullmatch(attempt_id) or attempt_id in {".", ".."}:
            raise PilotAttemptError("INVALID_ATTEMPT_ID")
        if (not isinstance(command, (list, tuple)) or not command
                or any(type(part) is not str or not part or "\x00" in part for part in command)):
            raise PilotAttemptError("INVALID_COMMAND")
        if not all(_valid_digest(value) for value in (input_sha256, config_sha256, policy_sha256)):
            raise PilotAttemptError("INVALID_COMMITMENT")
        if (type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
                or timeout_seconds <= 0 or timeout_seconds > _MAX_TIMEOUT_SECONDS):
            raise PilotAttemptError("INVALID_TIMEOUT")
        if env is not None and (not isinstance(env, Mapping)
                                or any(type(key) is not str or type(value) is not str
                                       or "\x00" in key or "\x00" in value
                                       for key, value in env.items())):
            raise PilotAttemptError("INVALID_ENVIRONMENT")

    @staticmethod
    def _reserve(path: Path, record: dict[str, object]) -> None:
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            fd = os.open(path, flags, 0o600)
        except FileExistsError as exc:
            raise PilotAttemptError("ATTEMPT_ALREADY_RESERVED") from exc
        except OSError as exc:
            raise PilotAttemptError("RESERVATION_FAILED") from exc
        try:
            payload = _canonical(record) + b"\n"
            offset = 0
            while offset < len(payload):
                offset += os.write(fd, payload[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)
        PilotAttemptRunner._fsync_directory(path.parent)

    @contextmanager
    def _reservation_lock(self):
        lock_path = self.reservation_dir / ".pilot-attempt-reservation.lock"
        flags = os.O_CREAT | os.O_RDWR
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            fd = os.open(lock_path, flags, 0o600)
        except OSError as exc:
            raise PilotAttemptError("RESERVATION_LOCK_FAILED") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise PilotAttemptError("INVALID_RESERVATION_LOCK")
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            finally:
                os.close(fd)

    @staticmethod
    def _finish(path: Path, record: dict[str, object]) -> None:
        temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(temporary, flags, 0o600)
        try:
            payload = _canonical(record) + b"\n"
            offset = 0
            while offset < len(payload):
                offset += os.write(fd, payload[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)
        os.replace(temporary, path)
        PilotAttemptRunner._fsync_directory(path.parent)

    @staticmethod
    def _fsync_directory(path: Path) -> None:
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    @staticmethod
    def _signal_group(process: subprocess.Popen[bytes], signum: int) -> None:
        try:
            os.killpg(process.pid, signum)
        except ProcessLookupError:
            pass


def consume_operational_reservation(snapshot: Mapping[str, object], *, reservation_dir: str | Path) -> bool:
    """Durably consume one signed operational reservation before model construction."""
    required = {
        "release_sha256", "attempt_id", "workload_sha256", "reservation_id", "evidence_namespace",
        "execution_identity_sha256", "runtime_representation_identity_sha256", "build_authority_sha256",
    }
    if (not isinstance(snapshot, Mapping) or not required.issubset(snapshot)
            or not all(_valid_digest(snapshot.get(key)) for key in (
                "release_sha256", "workload_sha256", "execution_identity_sha256",
                "runtime_representation_identity_sha256", "build_authority_sha256",
            ))
            or type(snapshot.get("attempt_id")) is not str
            or not _ATTEMPT_ID.fullmatch(snapshot["attempt_id"])
            or type(snapshot.get("reservation_id")) is not str
            or not _ATTEMPT_ID.fullmatch(snapshot["reservation_id"])
            or type(snapshot.get("evidence_namespace")) is not str
            or not snapshot["evidence_namespace"]):
        raise PilotAttemptError("INVALID_OPERATIONAL_PROOF")
    directory = Path(reservation_dir)
    if (directory.is_symlink() or not directory.is_dir()
            or not _operational_namespace_matches(directory, snapshot["evidence_namespace"])):
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    lock_path = directory / ".pilot-attempt-reservation.lock"
    flags = os.O_CREAT | os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        lock_fd = os.open(lock_path, flags, 0o600)
    except OSError as exc:
        raise PilotAttemptError("RESERVATION_LOCK_FAILED") from exc
    try:
        lock_info = os.fstat(lock_fd)
        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_nlink != 1:
            raise PilotAttemptError("INVALID_RESERVATION_LOCK")
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        reservation = directory / f"{snapshot['attempt_id']}.json"
        if reservation.is_symlink() or not reservation.is_file():
            raise PilotAttemptError("OPERATIONAL_RESERVATION_NOT_FOUND")
        read_flags = os.O_RDONLY
        if hasattr(os, "O_NOFOLLOW"):
            read_flags |= os.O_NOFOLLOW
        try:
            reservation_fd = os.open(reservation, read_flags)
        except OSError as exc:
            raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION") from exc
        try:
            info = os.fstat(reservation_fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION")
            with os.fdopen(reservation_fd, "r", encoding="utf-8") as stream:
                reservation_fd = -1
                def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
                    parsed: dict[str, object] = {}
                    for key, value in pairs:
                        if key in parsed:
                            raise ValueError("duplicate reservation field")
                        parsed[key] = value
                    return parsed
                record = json.load(
                    stream, object_pairs_hook=unique_object,
                    parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("invalid number")),
                )
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION") from exc
        except ValueError as exc:
            raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION") from exc
        finally:
            if reservation_fd >= 0:
                os.close(reservation_fd)
        if type(record) is not dict:
            raise PilotAttemptError("INVALID_OPERATIONAL_RESERVATION")
        bound = record.get("operational_reservation")
        expected_command_sha256 = hashlib.sha256(_canonical(bound.get("execution_command"))).hexdigest() if isinstance(bound, dict) else None
        if (record.get("schema_id") != "vip07.pilot-attempt.v1"
                or record.get("attempt_id") != snapshot["attempt_id"]
                or record.get("status") != "RUNNING"
                or record.get("evidence_root_sha256") != hashlib.sha256(
                    os.fsencode(str(directory.resolve(strict=True)))
                ).hexdigest()
                or not isinstance(bound, dict)
                or bound.get("reservation_id") != snapshot["reservation_id"]
                or bound.get("workload_sha256") != snapshot["workload_sha256"]
                or bound.get("release_sha256") != snapshot["release_sha256"]
                or bound.get("evidence_namespace") != snapshot["evidence_namespace"]
                or bound.get("configuration_sha256") != record.get("config_sha256")
                or bound.get("execution_identity_sha256") != snapshot["execution_identity_sha256"]
                or bound.get("build_authority_sha256") != snapshot["build_authority_sha256"]
                or bound.get("runtime_representation_identity_sha256") != snapshot["runtime_representation_identity_sha256"]
                or record.get("input_sha256") != snapshot["workload_sha256"]
                or record.get("command_sha256") != expected_command_sha256
                ):
            raise PilotAttemptError("OPERATIONAL_RESERVATION_MISMATCH")
        marker_id = hashlib.sha256(snapshot["reservation_id"].encode("utf-8")).hexdigest()
        marker = directory / f"operational-{marker_id}.consumed.json"
        payload = _canonical({
            "schema_id": "vip07.operational-reservation-consumed.v1",
            "attempt_id": snapshot["attempt_id"], "workload_sha256": snapshot["workload_sha256"],
            "reservation_id": snapshot["reservation_id"], "release_sha256": snapshot["release_sha256"],
            "evidence_namespace": snapshot["evidence_namespace"], "consumed_at_unix_seconds": time.time(),
        }) + b"\n"
        marker_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        if hasattr(os, "O_NOFOLLOW"):
            marker_flags |= os.O_NOFOLLOW
        try:
            fd = os.open(marker, marker_flags, 0o600)
        except FileExistsError:
            return False
        except OSError as exc:
            raise PilotAttemptError("OPERATIONAL_RESERVATION_CONSUMPTION_FAILED") from exc
        try:
            offset = 0
            while offset < len(payload):
                offset += os.write(fd, payload[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)
        PilotAttemptRunner._fsync_directory(directory)
        return True
    finally:
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
        finally:
            os.close(lock_fd)
