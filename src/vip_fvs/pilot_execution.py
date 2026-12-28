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
from datetime import datetime, timezone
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
from types import MappingProxyType
from typing import Callable, Mapping, Sequence
from uuid import uuid4

from gate0.canonical_json import canonical_bytes


_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_ATTEMPT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_MAX_TIMEOUT_SECONDS = 24 * 60 * 60
_MAX_TERMINATION_GRACE_SECONDS = 30
_KILL_REAP_TIMEOUT_SECONDS = 1.0
_MAX_OPERATIONAL_HANDOFF_BYTES = 1024 * 1024
_OPERATIONAL_HANDOFF_KINDS = frozenset({"output-attestation", "retrieval-authority"})
_OPERATIONAL_DEADLINE_ENV = "VIP_PILOT_DEADLINE_MONOTONIC"
_LOCAL_EXPLORATORY_RESERVATION_ENV = "VIP_LOCAL_EXPLORATORY_RESERVATION_DIR"
_LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV = "VIP_LOCAL_EXPLORATORY_SUPERVISOR_PID"


class PilotAttemptError(RuntimeError):
    """Invalid or previously consumed attempt, or a terminal spawn failure."""


@contextmanager
def _reservation_lock(reservation_dir: Path):
    lock_path = reservation_dir / ".pilot-attempt-reservation.lock"
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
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


def _valid_git_object_id(value: object) -> bool:
    return (type(value) is str and len(value) in {40, 64}
            and all(char in "0123456789abcdef" for char in value))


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


def read_attempt_operational_handoff(
    reservation_dir: str | Path,
    *,
    evidence_namespace: str,
    attempt_id: str,
    kind: str,
    deadline_monotonic: float,
    expected_sha256: str | None = None,
    poll_interval_seconds: float = 0.1,
) -> tuple[bytes, str]:
    """Read one fixed attempt-bound issuer handoff before the original deadline.

    The returned bytes are only an envelope candidate. Callers must still run
    the existing pinned signature, status, role, and independent-commitment
    verification before using it as authority.
    """
    if (type(attempt_id) is not str or not _ATTEMPT_ID.fullmatch(attempt_id)
            or attempt_id in {".", ".."}):
        raise PilotAttemptError("INVALID_ATTEMPT_ID")
    if kind not in _OPERATIONAL_HANDOFF_KINDS:
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_KIND")
    if (type(deadline_monotonic) not in (int, float) or not math.isfinite(deadline_monotonic)
            or type(poll_interval_seconds) not in (int, float)
            or not math.isfinite(poll_interval_seconds) or not 0 < poll_interval_seconds <= 1):
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_DEADLINE")
    if expected_sha256 is not None and not _valid_digest(expected_sha256):
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_DIGEST")

    directory = Path(reservation_dir)
    namespace = evidence_namespace
    if (directory.is_symlink() or not directory.is_dir()
            or type(namespace) is not str or str(directory) != namespace
            or not _operational_namespace_matches(directory, namespace)):
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    path = directory / f"{kind}-{attempt_id}.json"
    while True:
        if time.monotonic() >= deadline_monotonic:
            raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_EXPIRED")
        if os.path.lexists(path):
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            try:
                fd = os.open(path, flags)
            except OSError as exc:
                raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF") from exc
            try:
                info = os.fstat(fd)
                if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                        or info.st_size <= 0 or info.st_size > _MAX_OPERATIONAL_HANDOFF_BYTES):
                    raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF")
                chunks = []
                remaining = _MAX_OPERATIONAL_HANDOFF_BYTES + 1
                while remaining:
                    chunk = os.read(fd, min(65536, remaining))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    remaining -= len(chunk)
                raw = b"".join(chunks)
                if len(raw) > _MAX_OPERATIONAL_HANDOFF_BYTES or time.monotonic() >= deadline_monotonic:
                    raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_OR_SIZE_EXCEEDED")
            finally:
                os.close(fd)
            digest = hashlib.sha256(raw).hexdigest()
            if expected_sha256 is not None and digest != expected_sha256:
                raise PilotAttemptError("OPERATIONAL_HANDOFF_DIGEST_MISMATCH")
            return raw, digest
        time.sleep(min(float(poll_interval_seconds), max(0.0, deadline_monotonic - time.monotonic())))


def _signed_handoff_payload(raw: bytes) -> tuple[dict[str, object], str]:
    from gate0.canonical_json import canonical_bytes

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate signed handoff field")
            result[key] = value
        return result

    try:
        document = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_object,
                              parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("invalid constant")))
        if (type(document) is not dict or set(document) != {"algorithm", "payload", "signature"}
                or canonical_bytes(document) != raw or type(document.get("payload")) is not dict):
            raise ValueError("signed handoff envelope invalid")
        payload = document["payload"]
        return payload, hashlib.sha256(canonical_bytes(payload)).hexdigest()
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_ENVELOPE") from exc


def _sequence_pilot_lifecycle(
    *,
    start_runtime: Callable[[], object],
    build_and_seal: Callable[[object], object],
    verify_output: Callable[[object, object], object],
    admit_output: Callable[[object, object, object], object],
    authorize_retrieval: Callable[[object, object, object], object],
    retrieve_same_session: Callable[[object, object, object, object], object],
    deadline_check: Callable[[], None],
) -> tuple[object, object, object, object, object, object]:
    """One ordered stage sequence shared by the actual entrypoint and fixture harness."""
    deadline_check()
    runtime = start_runtime()
    deadline_check()
    build = build_and_seal(runtime)
    if (getattr(build, "runtime", None) is not runtime
            or getattr(build, "run_budget", None) is not getattr(runtime, "run_budget", object())):
        raise PilotAttemptError("PILOT_LIFECYCLE_RUNTIME_IDENTITY_CHANGED_AFTER_BUILD")
    deadline_check()
    verified_output = verify_output(runtime, build)
    deadline_check()
    admission = admit_output(runtime, build, verified_output)
    deadline_check()
    retrieval_authority = authorize_retrieval(runtime, build, admission)
    if (getattr(retrieval_authority, "run_budget", None)
            is not getattr(runtime, "run_budget", object())):
        raise PilotAttemptError("PILOT_LIFECYCLE_BUDGET_CHANGED_BEFORE_RETRIEVAL")
    deadline_check()
    result = retrieve_same_session(runtime, build, admission, retrieval_authority)
    if getattr(result, "execution_budget", None) is not getattr(runtime, "run_budget", object()):
        raise PilotAttemptError("PILOT_LIFECYCLE_BUDGET_CHANGED_DURING_RETRIEVAL")
    deadline_check()
    return runtime, build, verified_output, admission, retrieval_authority, result


def run_actual_pilot_lifecycle(
    *, runtime_startup: Mapping[str, object], spec: object, windows: Sequence[object],
    index_root: str | Path, query: str, top_k: int = 10,
) -> object:
    """Production child entrypoint for one supervised BUILD-to-RETRIEVAL attempt.

    The caller invokes this function from the exact child command committed by
    the operational release and supervised by ``PilotAttemptRunner``. The
    parent supplies the sole deadline through its private child environment;
    the child accepts issuer envelopes only at fixed names in the release's
    evidence namespace and verifies each through the existing pinned APIs.
    """
    from .pilot_authority import (
        PilotRetrievalAuthority, VerifiedPilotOperationalRelease,
        revalidate_pinned_pilot_build_authority, verify_actual_pilot_operational_authority,
        verify_pinned_pilot_output_attestation, verify_pinned_pilot_retrieval_authority,
    )
    from .pilot_index import build_actual_pilot_index
    from .pilot_output_evidence import ObservedPilotBuildOutput
    from .pilot_retrieval import authenticate_actual_pilot_video_snapshot, retrieve_actual_pilot_video_windows
    from .pilot_runtime import PilotRuntime, load_receipt_first_pilot_runtime
    from persistent_local_index.video_persistence import (
        ActualPilotAdmissionTrustExpectation, publish_actual_pilot_video_admission,
    )

    try:
        deadline = float(os.environ[_OPERATIONAL_DEADLINE_ENV])
    except (KeyError, TypeError, ValueError) as exc:
        raise PilotAttemptError("OPERATIONAL_SUPERVISOR_DEADLINE_REQUIRED") from exc
    if not math.isfinite(deadline) or deadline <= time.monotonic():
        raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_EXPIRED")
    if not isinstance(runtime_startup, Mapping):
        raise PilotAttemptError("ACTUAL_PILOT_RUNTIME_STARTUP_INPUTS_REQUIRED")
    startup = dict(runtime_startup)
    release = startup.get("operational_release")
    if (type(release) is not VerifiedPilotOperationalRelease or release.test_only
            or startup.get("execution_mode") != "ACTUAL_PILOT"):
        raise PilotAttemptError("ACTUAL_PILOT_VERIFIED_RELEASE_REQUIRED")
    payload = release.payload
    namespace, attempt_id = payload.get("evidence_namespace"), payload.get("attempt_id")
    if type(namespace) is not str or type(attempt_id) is not str:
        raise PilotAttemptError("ACTUAL_PILOT_ATTEMPT_BINDING_INVALID")
    directory = Path(namespace)
    record_path = directory / f"{attempt_id}.json"
    attempt = _read_checkpoint_json(record_path)
    bound = attempt.get("operational_reservation")
    if (attempt.get("status") != "RUNNING" or attempt.get("attempt_id") != attempt_id
            or not isinstance(bound, Mapping)
            or bound.get("release_sha256") != release.digest
            or bound.get("reservation_id") != payload.get("reservation_id")
            or bound.get("workload_sha256") != payload.get("workload_sha256")
            or bound.get("evidence_namespace") != namespace):
        raise PilotAttemptError("ACTUAL_PILOT_SUPERVISED_ATTEMPT_BINDING_INVALID")

    def before_deadline():
        if time.monotonic() >= deadline:
            raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_EXPIRED")

    def start_runtime():
        runtime = load_receipt_first_pilot_runtime(**startup)
        if (type(runtime) is not PilotRuntime or runtime.operational_release is not release
                or runtime.run_budget is not runtime.phase_build_authority.run_budget
                or runtime.phase_build_authority.test_only):
            raise PilotAttemptError("ACTUAL_PILOT_QUALIFIED_RUNTIME_REQUIRED")
        return runtime

    def build_and_seal(runtime):
        build = build_actual_pilot_index(
            runtime, spec, windows, index_root,
            authority_revalidator=revalidate_pinned_pilot_build_authority,
        )
        if (build.runtime is not runtime or build.run_budget is not runtime.run_budget
                or build.build_authority is not runtime.phase_build_authority
                or type(build.output_observation) is not ObservedPilotBuildOutput
                or not build.execution_checkpoint_sha256):
            runtime.run_budget.terminate("ACTUAL_PILOT_BUILD_HANDOFF_INVALID")
            raise PilotAttemptError("ACTUAL_PILOT_BUILD_HANDOFF_INVALID")
        return build

    def verify_output(runtime, build):
        output_raw, _output_file_sha = read_attempt_operational_handoff(
            directory, evidence_namespace=namespace, attempt_id=attempt_id,
            kind="output-attestation", deadline_monotonic=deadline,
        )
        output_payload, output_digest = _signed_handoff_payload(output_raw)
        return verify_pinned_pilot_output_attestation(
            output_raw, expected_digest=output_digest, expected_payload=output_payload,
            operational_release=release, build_authority=runtime.phase_build_authority,
            observed_output=build.output_observation, now=datetime.now(timezone.utc),
        )

    def admit_output(runtime, build, output_attestation):
        admission_receipt, admission_sha = publish_actual_pilot_video_admission(
            build.paths, build.seal, operational_authorization=output_attestation,
            operational_authority_verifier=verify_actual_pilot_operational_authority,
            output_evidence_sha256=build.output_observation.execution_output_evidence_sha256,
        )
        if (admission_receipt.get("decision") != "ACTUAL_PILOT_ONLY_ADMITTED"
                or admission_receipt.get("generation_id") != build.identity.video_generation_id
                or admission_receipt.get("revision_id") != build.identity.video_revision_id
                or not _valid_digest(admission_sha)):
            runtime.run_budget.terminate("ACTUAL_PILOT_ADMISSION_HANDOFF_INVALID")
            raise PilotAttemptError("ACTUAL_PILOT_ADMISSION_HANDOFF_INVALID")
        return admission_receipt, admission_sha, output_attestation

    def authorize_retrieval(runtime, build, admission):
        admission_receipt, admission_sha, _output_attestation = admission
        retrieval_raw, _retrieval_file_sha = read_attempt_operational_handoff(
            directory, evidence_namespace=namespace, attempt_id=attempt_id,
            kind="retrieval-authority", deadline_monotonic=deadline,
        )
        retrieval_payload, retrieval_digest = _signed_handoff_payload(retrieval_raw)
        retrieval_authority = verify_pinned_pilot_retrieval_authority(
            retrieval_raw, expected_digest=retrieval_digest, expected_payload=retrieval_payload,
            build_authority=runtime.phase_build_authority, operational_release=release,
            now=datetime.now(timezone.utc),
        )
        if (type(retrieval_authority) is not PilotRetrievalAuthority
                or retrieval_authority.test_only
                or retrieval_authority.build_authority is not runtime.phase_build_authority
                or retrieval_authority.run_budget is not runtime.run_budget
                or retrieval_authority.operational_release is not release
                or retrieval_authority.payload.get("pilot_admission_receipt_sha256") != admission_sha
                or retrieval_authority.payload.get("artifact_inventory")
                    != admission_receipt.get("artifact_inventory")):
            runtime.run_budget.terminate("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_HANDOFF_INVALID")
            raise PilotAttemptError("ACTUAL_PILOT_RETRIEVAL_AUTHORITY_HANDOFF_INVALID")
        return retrieval_authority

    def retrieve_same_session(runtime, build, admission, retrieval_authority):
        admission_receipt, admission_sha, output_attestation = admission
        trust = ActualPilotAdmissionTrustExpectation(
            build.identity.video_generation_id, build.identity.video_revision_id,
            admission_sha, output_attestation, verify_actual_pilot_operational_authority,
        )
        authenticated = authenticate_actual_pilot_video_snapshot(index_root, retrieval_authority, trust)
        result = retrieve_actual_pilot_video_windows(
            authenticated, runtime, query, retrieval_authority, top_k=top_k,
        )
        if result.execution_budget is not runtime.run_budget:
            runtime.run_budget.terminate("ACTUAL_PILOT_RETRIEVAL_BUDGET_HANDOFF_INVALID")
            raise PilotAttemptError("ACTUAL_PILOT_RETRIEVAL_BUDGET_HANDOFF_INVALID")
        return result

    _runtime, _build, _output, _admission, _retrieval, result = _sequence_pilot_lifecycle(
        start_runtime=start_runtime, build_and_seal=build_and_seal,
        verify_output=verify_output, admit_output=admit_output,
        authorize_retrieval=authorize_retrieval, retrieve_same_session=retrieve_same_session,
        deadline_check=before_deadline,
    )
    return result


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
            operational_reservation: Mapping[str, str] | None = None,
            local_exploratory_reservation: Mapping[str, str] | None = None) -> PilotAttemptResult:
        self._validate(attempt_id, command, input_sha256, config_sha256,
                       policy_sha256, timeout_seconds, env)
        if operational_reservation is not None and local_exploratory_reservation is not None:
            raise PilotAttemptError("MULTIPLE_SPECIALIZED_RESERVATIONS_REFUSED")
        if local_exploratory_reservation is not None and (
            not isinstance(local_exploratory_reservation, Mapping)
            or set(local_exploratory_reservation) != {
                "attempt_id", "binding_sha256", "grant_sha256", "workload_sha256",
                "configuration_sha256", "command_sha256", "evidence_namespace",
                "source_commit", "source_tree", "temp_root",
            }
            or local_exploratory_reservation.get("attempt_id") != attempt_id
            or not all(_valid_digest(local_exploratory_reservation.get(key)) for key in (
                "binding_sha256", "grant_sha256", "workload_sha256", "configuration_sha256",
                "command_sha256",
            ))
            or not _valid_git_object_id(local_exploratory_reservation.get("source_commit"))
            or not _valid_git_object_id(local_exploratory_reservation.get("source_tree"))
            or input_sha256 != local_exploratory_reservation["workload_sha256"]
            or config_sha256 != local_exploratory_reservation["configuration_sha256"]
            or type(local_exploratory_reservation.get("evidence_namespace")) is not str
            or type(local_exploratory_reservation.get("temp_root")) is not str
            or hashlib.sha256(canonical_bytes(list(command))).hexdigest()
            != local_exploratory_reservation.get("command_sha256")
            or Path(local_exploratory_reservation["temp_root"]) != Path(local_exploratory_reservation["evidence_namespace"]) / "tmp"
            or not _operational_namespace_matches(self.reservation_dir, local_exploratory_reservation["evidence_namespace"])
        ):
            raise PilotAttemptError("INVALID_LOCAL_EXPLORATORY_RESERVATION")
        if local_exploratory_reservation is not None and env is not None and any(
            key in env for key in (_LOCAL_EXPLORATORY_RESERVATION_ENV, _LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV)
        ):
            raise PilotAttemptError("LOCAL_EXPLORATORY_SUPERVISOR_ENVIRONMENT_RESERVED")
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
        if operational_reservation is not None and env is not None and _OPERATIONAL_DEADLINE_ENV in env:
            raise PilotAttemptError("OPERATIONAL_DEADLINE_ENVIRONMENT_RESERVED")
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
        if local_exploratory_reservation is not None:
            record["local_exploratory_reservation"] = dict(local_exploratory_reservation)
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
            supervised_deadline = time.monotonic() + float(timeout_seconds)
            process = subprocess.Popen(
                list(command), cwd=cwd, env=self._child_environment(
                    env, operational_reservation, supervised_deadline,
                    local_exploratory_reservation,
                ),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                close_fds=True, start_new_session=True,
            )
            try:
                remaining = (max(0.0, supervised_deadline - time.monotonic())
                             if operational_reservation is not None or local_exploratory_reservation is not None
                             else float(timeout_seconds))
                stdout, stderr = process.communicate(timeout=remaining)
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

    def _child_environment(self, env, operational_reservation, supervised_deadline,
                           local_exploratory_reservation=None):
        if operational_reservation is None and local_exploratory_reservation is None:
            return dict(env) if env is not None else None
        child_env = dict(os.environ if env is None else env)
        if operational_reservation is not None:
            child_env[_OPERATIONAL_DEADLINE_ENV] = repr(float(supervised_deadline))
        if local_exploratory_reservation is not None:
            child_env[_LOCAL_EXPLORATORY_RESERVATION_ENV] = str(self.reservation_dir)
            child_env[_LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV] = str(os.getpid())
        return child_env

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
        with _reservation_lock(self.reservation_dir):
            yield

    @staticmethod
    def _finish(path: Path, record: dict[str, object]) -> None:
        # Record C is supervisor-owned. It links (but never overwrites) the
        # child-published immutable BUILD checkpoint and retains final telemetry.
        bound = record.get("operational_reservation")
        if isinstance(bound, Mapping):
            attempt_id = record.get("attempt_id")
            checkpoint_path = path.parent / f"build-checkpoint-{attempt_id}.json"
            if checkpoint_path.is_file() and not checkpoint_path.is_symlink():
                try:
                    checkpoint = _read_checkpoint_json(checkpoint_path)
                    payload = checkpoint.get("payload")
                    digest = checkpoint.get("checkpoint_sha256")
                    if (isinstance(payload, Mapping) and _valid_digest(digest)
                            and hashlib.sha256(_BUILD_CHECKPOINT_DOMAIN + _canonical(payload)).hexdigest() == digest
                            and payload.get("attempt_id") == attempt_id):
                        record["completed_build_checkpoint_sha256"] = digest
                    else:
                        record["completed_build_checkpoint_sha256"] = "INVALID"
                except PilotAttemptError:
                    record["completed_build_checkpoint_sha256"] = "INVALID"
            else:
                record["completed_build_checkpoint_sha256"] = "NOT_OBSERVED"
            telemetry_path = path.parent / f"stage-c-telemetry-{attempt_id}.json"
            try:
                raw_telemetry = telemetry_path.read_bytes()
                telemetry = _read_checkpoint_json(telemetry_path)
                record["terminal_stage_c_telemetry_sha256"] = hashlib.sha256(raw_telemetry).hexdigest()
                record["terminal_stage_c_telemetry"] = telemetry
            except (OSError, PilotAttemptError):
                record["terminal_stage_c_telemetry_sha256"] = "NOT_OBSERVED"
                record["terminal_stage_c_telemetry"] = "NOT_OBSERVED"
            terminal_path = path.parent / f"terminal-phase-{attempt_id}.json"
            try:
                terminal_phase = _read_checkpoint_json(terminal_path)
                raw_terminal = terminal_path.read_bytes()
                terminal_payload = terminal_phase.get("payload")
                terminal_digest = terminal_phase.get("terminal_evidence_sha256")
                if (raw_terminal == _canonical(terminal_phase) + b"\n"
                        and isinstance(terminal_payload, Mapping) and _valid_digest(terminal_digest)
                        and hashlib.sha256(_TERMINAL_PHASE_DOMAIN + _canonical(terminal_payload)).hexdigest()
                            == terminal_digest
                        and terminal_payload.get("attempt_id") == attempt_id):
                    record["terminal_phase_evidence_sha256"] = terminal_digest
                    record["terminal_phase_evidence"] = terminal_payload
                else:
                    record["terminal_phase_evidence_sha256"] = "INVALID"
                    record["terminal_phase_evidence"] = "INVALID"
            except (OSError, PilotAttemptError):
                record["terminal_phase_evidence_sha256"] = "NOT_OBSERVED"
                record["terminal_phase_evidence"] = "NOT_OBSERVED"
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


def consume_local_exploratory_reservation(
    *, attempt_id: str, binding_sha256: str, grant_sha256: str, workload_sha256: str,
    configuration_sha256: str, command: Sequence[str], source_commit: str, source_tree: str,
    evidence_namespace: str, temp_root: str, consume: bool = True,
) -> bool:
    """Validate the live supervisor-owned attempt and durably consume its exact grant once."""
    directory_value = os.environ.get(_LOCAL_EXPLORATORY_RESERVATION_ENV)
    supervisor_value = os.environ.get(_LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV)
    if (type(directory_value) is not str or directory_value != evidence_namespace
            or type(supervisor_value) is not str or not supervisor_value.isdecimal()
            or int(supervisor_value) != os.getppid()
            or not all(_valid_digest(value) for value in (
                binding_sha256, grant_sha256, workload_sha256, configuration_sha256,
            ))
            or not _valid_git_object_id(source_commit) or not _valid_git_object_id(source_tree)
            or not command or any(type(part) is not str or not part for part in command)):
        raise PilotAttemptError("LOCAL_EXPLORATORY_SUPERVISOR_IDENTITY_MISMATCH")
    directory = Path(directory_value)
    if (str(directory) != directory_value or not directory.is_absolute()
            or not _operational_namespace_matches(directory, evidence_namespace)
            or Path(temp_root) != directory / "tmp"):
        raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_NAMESPACE_MISMATCH")
    expected = {
        "attempt_id": attempt_id,
        "binding_sha256": binding_sha256,
        "grant_sha256": grant_sha256,
        "workload_sha256": workload_sha256,
        "configuration_sha256": configuration_sha256,
        "command_sha256": hashlib.sha256(canonical_bytes(list(command))).hexdigest(),
        "evidence_namespace": evidence_namespace,
        "source_commit": source_commit,
        "source_tree": source_tree,
        "temp_root": temp_root,
    }
    reservation_path = directory / f"{attempt_id}.json"
    workload_path = directory / f"workload-{workload_sha256}.json"
    consumed_path = directory / f"local-exploratory-{attempt_id}.consumed.json"
    with _reservation_lock(directory):
        try:
            attempt = _read_checkpoint_json(reservation_path)
            workload = _read_checkpoint_json(workload_path)
        except PilotAttemptError as exc:
            raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_UNAVAILABLE") from exc
        local = attempt.get("local_exploratory_reservation")
        expected_supervisor_command_sha = hashlib.sha256(_canonical(list(command))).hexdigest()
        if (attempt.get("schema_id") != "vip07.pilot-attempt.v1"
                or attempt.get("status") != "RUNNING"
                or attempt.get("attempt_id") != attempt_id
                or attempt.get("input_sha256") != workload_sha256
                or attempt.get("config_sha256") != configuration_sha256
                or attempt.get("policy_sha256") != grant_sha256
                or attempt.get("command_sha256") != expected_supervisor_command_sha
                or local != expected
                or workload.get("schema_id") != "vip07.pilot-workload-reservation.v1"
                or workload.get("input_sha256") != workload_sha256
                or workload.get("config_sha256") != configuration_sha256
                or workload.get("policy_sha256") != grant_sha256
                or workload.get("command_sha256") != expected_supervisor_command_sha
                or workload.get("attempt_id") != attempt_id
                or (consume and os.path.lexists(consumed_path))
                or (not consume and os.path.lexists(consumed_path))):
            raise PilotAttemptError("LOCAL_EXPLORATORY_RESERVATION_MISMATCH_OR_CONSUMED")
        if consume:
            marker = {
                "schema_id": "vip07.local-exploratory-reservation-consumed.v1",
                **expected,
                "supervisor_pid": int(supervisor_value),
                "child_pid": os.getpid(),
                "consumed_at_unix_seconds": time.time(),
            }
            PilotAttemptRunner._reserve(consumed_path, marker)
    return True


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


_BUILD_CHECKPOINT_DOMAIN = b"VIP07:PILOT-COMPLETED-BUILD-CHECKPOINT:v1\x00"
_BUILD_CHECKPOINT_FIELDS = frozenset({
    "schema_id", "attempt_id", "reservation_id", "release_sha256", "workload_sha256",
    "build_authority_sha256", "execution_identity_sha256", "runtime_representation_identity_sha256",
    "command_sha256", "configuration_sha256", "source_window_manifest_sha256",
    "ordered_window_fingerprints", "budget_snapshot", "resource_ceilings", "stage_c_telemetry",
    "sealed_output_commitments", "phase_state",
})


def write_completed_build_checkpoint(
    reservation_dir: str | Path, *, attempt_id: str, reservation_id: str,
    release_sha256: str, workload_sha256: str, build_authority_sha256: str,
    execution_identity_sha256: str, runtime_representation_identity_sha256: str,
    stage_c_telemetry: Mapping[str, object], budget_snapshot: Mapping[str, object],
    resource_ceilings: Mapping[str, object],
    source_window_manifest_sha256: str, ordered_window_fingerprints: Sequence[str],
    sealed_output_commitments: Mapping[str, object],
) -> tuple[Path, str]:
    """Persist one immutable BUILD checkpoint beside the existing attempt record.

    The checkpoint is phase evidence only. It neither changes the supervisor-owned
    attempt record nor authorizes admission. The supervisor may still have the
    process in RUNNING state so that a separately authorized RETRIEVAL phase can
    reuse the same loaded runtime.
    """
    directory = Path(reservation_dir)
    digests = (release_sha256, workload_sha256, build_authority_sha256,
               execution_identity_sha256, runtime_representation_identity_sha256,
               source_window_manifest_sha256)
    if (not _ATTEMPT_ID.fullmatch(attempt_id) or not _ATTEMPT_ID.fullmatch(reservation_id)
            or not all(_valid_digest(value) for value in digests)
            or not isinstance(stage_c_telemetry, Mapping) or not isinstance(budget_snapshot, Mapping)
            or not isinstance(resource_ceilings, Mapping)
            or not isinstance(sealed_output_commitments, Mapping)
            or type(ordered_window_fingerprints) not in (tuple, list)
            or not ordered_window_fingerprints
            or any(not _valid_digest(value) for value in ordered_window_fingerprints)):
        raise PilotAttemptError("INVALID_COMPLETED_BUILD_CHECKPOINT")
    if (directory.is_symlink() or not directory.is_dir()
            or not _operational_namespace_matches(directory, str(directory))):
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    attempt_record = _read_checkpoint_json(directory / f"{attempt_id}.json")
    operational = attempt_record.get("operational_reservation")
    consumed_path = directory / (
        "operational-" + hashlib.sha256(reservation_id.encode("utf-8")).hexdigest() + ".consumed.json"
    )
    consumed = _read_checkpoint_json(consumed_path)
    if (attempt_record.get("schema_id") != "vip07.pilot-attempt.v1"
            or attempt_record.get("status") != "RUNNING"
            or attempt_record.get("attempt_id") != attempt_id
            or not isinstance(operational, Mapping)
            or operational.get("reservation_id") != reservation_id
            or operational.get("release_sha256") != release_sha256
            or operational.get("workload_sha256") != workload_sha256
            or operational.get("build_authority_sha256") != build_authority_sha256
            or operational.get("execution_identity_sha256") != execution_identity_sha256
            or operational.get("runtime_representation_identity_sha256") != runtime_representation_identity_sha256
            or consumed.get("schema_id") != "vip07.operational-reservation-consumed.v1"
            or consumed.get("attempt_id") != attempt_id
            or consumed.get("reservation_id") != reservation_id
            or consumed.get("release_sha256") != release_sha256
            or consumed.get("workload_sha256") != workload_sha256
            or consumed.get("evidence_namespace") != operational.get("evidence_namespace")):
        raise PilotAttemptError("COMPLETED_BUILD_ATTEMPT_BINDING_MISMATCH")
    telemetry = _validate_stage_c_telemetry(stage_c_telemetry)
    budget = _validate_completed_build_budget(budget_snapshot)
    if budget["query_invocations"] != 0 or budget["terminal"] is not False:
        raise PilotAttemptError("PILOT_BUILD_BUDGET_SNAPSHOT_INVALID")
    ceilings = _validate_build_resource_ceilings(resource_ceilings, telemetry)
    if not isinstance(sealed_output_commitments, Mapping) or set(sealed_output_commitments) != {
        "generation_id", "revision_id", "observed_index_representation_sha256",
        "observed_inventory_coverage_sha256", "execution_output_evidence_sha256",
        "artifact_inventory",
    }:
        raise PilotAttemptError("INVALID_SEALED_OUTPUT_COMMITMENTS")
    if any(not _valid_digest(sealed_output_commitments.get(key)) for key in (
        "observed_index_representation_sha256", "observed_inventory_coverage_sha256",
        "execution_output_evidence_sha256",
    )):
        raise PilotAttemptError("INVALID_SEALED_OUTPUT_COMMITMENTS")
    if (not isinstance(sealed_output_commitments.get("artifact_inventory"), Mapping)
            or set(sealed_output_commitments["artifact_inventory"]) != {"manifest", "database", "vectors", "seal"}
            or any(not _valid_digest(value) for value in sealed_output_commitments["artifact_inventory"].values())):
        raise PilotAttemptError("INVALID_SEALED_OUTPUT_COMMITMENTS")
    payload: dict[str, object] = {
        "schema_id": "vip07.pilot-completed-build-checkpoint.v1",
        "attempt_id": attempt_id,
        "reservation_id": reservation_id,
        "release_sha256": release_sha256,
        "workload_sha256": workload_sha256,
        "build_authority_sha256": build_authority_sha256,
        "execution_identity_sha256": execution_identity_sha256,
        "runtime_representation_identity_sha256": runtime_representation_identity_sha256,
        "command_sha256": attempt_record.get("command_sha256"),
        "configuration_sha256": attempt_record.get("config_sha256"),
        "source_window_manifest_sha256": source_window_manifest_sha256,
        "ordered_window_fingerprints": list(ordered_window_fingerprints),
        "budget_snapshot": budget,
        "resource_ceilings": ceilings,
        "stage_c_telemetry": telemetry,
        "sealed_output_commitments": dict(sealed_output_commitments),
        "phase_state": "BUILD_COMPLETED",
    }
    digest = hashlib.sha256(_BUILD_CHECKPOINT_DOMAIN + _canonical(payload)).hexdigest()
    envelope = _canonical({"payload": payload, "checkpoint_sha256": digest}) + b"\n"
    checkpoint = directory / f"build-checkpoint-{attempt_id}.json"
    lock_path = directory / ".pilot-attempt-reservation.lock"
    flags = os.O_CREAT | os.O_RDWR | (getattr(os, "O_NOFOLLOW", 0))
    lock_fd = os.open(lock_path, flags, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
        fd = os.open(checkpoint, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
        try:
            offset = 0
            while offset < len(envelope):
                offset += os.write(fd, envelope[offset:])
            os.fsync(fd)
        finally:
            os.close(fd)
        PilotAttemptRunner._fsync_directory(directory)
    except FileExistsError as exc:
        raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_ALREADY_EXISTS") from exc
    except OSError as exc:
        raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_WRITE_FAILED") from exc
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)
    return checkpoint, digest


def read_completed_build_checkpoint(reservation_dir: str | Path, *, attempt_id: str,
                                    expected_checkpoint_sha256: str | None = None) -> Mapping[str, object]:
    """Reopen and digest-check the checkpoint under the reservation lock."""
    directory = Path(reservation_dir)
    if not _ATTEMPT_ID.fullmatch(attempt_id) or directory.is_symlink() or not directory.is_dir():
        raise PilotAttemptError("INVALID_COMPLETED_BUILD_CHECKPOINT")
    with _reservation_lock(directory):
        return _read_completed_build_checkpoint_unlocked(
            directory, attempt_id=attempt_id, expected_checkpoint_sha256=expected_checkpoint_sha256,
        )


def _read_completed_build_checkpoint_unlocked(reservation_dir: str | Path, *, attempt_id: str,
                                              expected_checkpoint_sha256: str | None = None) -> Mapping[str, object]:
    """Validate the checkpoint and its supervisor-owned attempt records."""
    directory = Path(reservation_dir)
    if not _ATTEMPT_ID.fullmatch(attempt_id) or directory.is_symlink() or not directory.is_dir():
        raise PilotAttemptError("INVALID_COMPLETED_BUILD_CHECKPOINT")
    checkpoint = _read_checkpoint_json(directory / f"build-checkpoint-{attempt_id}.json")
    checkpoint_raw = (directory / f"build-checkpoint-{attempt_id}.json").read_bytes()
    payload = checkpoint.get("payload")
    digest = checkpoint.get("checkpoint_sha256")
    if (checkpoint_raw != _canonical(checkpoint) + b"\n"
            or set(checkpoint) != {"payload", "checkpoint_sha256"} or not isinstance(payload, Mapping)
            or set(payload) != _BUILD_CHECKPOINT_FIELDS
            or payload.get("schema_id") != "vip07.pilot-completed-build-checkpoint.v1"
            or payload.get("attempt_id") != attempt_id or payload.get("phase_state") != "BUILD_COMPLETED"
            or not _valid_digest(digest)
            or hashlib.sha256(_BUILD_CHECKPOINT_DOMAIN + _canonical(payload)).hexdigest() != digest
            or (expected_checkpoint_sha256 is not None and expected_checkpoint_sha256 != digest)):
        raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_DIGEST_MISMATCH")
    _validate_stage_c_telemetry(payload["stage_c_telemetry"])
    _validate_completed_build_budget(payload["budget_snapshot"])
    _validate_build_resource_ceilings(payload["resource_ceilings"], payload["stage_c_telemetry"])
    record = _read_checkpoint_json(directory / f"{attempt_id}.json")
    operational = record.get("operational_reservation")
    reservation_id = payload.get("reservation_id")
    consumed_path = directory / (
        "operational-" + hashlib.sha256(str(reservation_id).encode("utf-8")).hexdigest() + ".consumed.json"
    )
    consumed = _read_checkpoint_json(consumed_path)
    terminal = record.get("status") in {"SUCCEEDED", "FAILED", "TIMED_OUT", "INTERRUPTED"}
    expected_state = (record.get("completed_build_checkpoint_sha256") == digest) if terminal else record.get("status") == "RUNNING"
    if (not expected_state or record.get("attempt_id") != attempt_id
            or not isinstance(operational, Mapping)
            or any(operational.get(key) != payload.get(key) for key in (
                "reservation_id", "release_sha256", "workload_sha256", "build_authority_sha256",
                "execution_identity_sha256", "runtime_representation_identity_sha256",
            ))
            or consumed.get("attempt_id") != attempt_id
            or consumed.get("reservation_id") != reservation_id
            or consumed.get("release_sha256") != payload.get("release_sha256")
            or consumed.get("workload_sha256") != payload.get("workload_sha256")):
        raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_RECORD_MISMATCH")
    if terminal:
        telemetry_digest = record.get("terminal_stage_c_telemetry_sha256")
        telemetry_record = record.get("terminal_stage_c_telemetry")
        telemetry_path = directory / f"stage-c-telemetry-{attempt_id}.json"
        if telemetry_digest == "NOT_OBSERVED":
            if telemetry_record != "NOT_OBSERVED":
                raise PilotAttemptError("TERMINAL_EXECUTION_EVIDENCE_MISMATCH")
        elif (not _valid_digest(telemetry_digest) or not telemetry_path.is_file()
                or hashlib.sha256(telemetry_path.read_bytes()).hexdigest() != telemetry_digest
                or _read_checkpoint_json(telemetry_path) != telemetry_record):
            raise PilotAttemptError("TERMINAL_EXECUTION_EVIDENCE_MISMATCH")
        phase_digest = record.get("terminal_phase_evidence_sha256")
        phase_record = record.get("terminal_phase_evidence")
        phase_path = directory / f"terminal-phase-{attempt_id}.json"
        if phase_digest == "NOT_OBSERVED":
            if phase_record != "NOT_OBSERVED" or record.get("status") == "SUCCEEDED":
                raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_MISSING")
        else:
            persisted = _read_checkpoint_json(phase_path)
            phase_payload = persisted.get("payload")
            if (not _valid_digest(phase_digest) or not isinstance(phase_record, Mapping)
                    or persisted.get("terminal_evidence_sha256") != phase_digest
                    or phase_payload != phase_record or not isinstance(phase_payload, Mapping)
                    or phase_payload.get("build_checkpoint_sha256") != digest
                    or hashlib.sha256(_TERMINAL_PHASE_DOMAIN + _canonical(phase_payload)).hexdigest()
                        != phase_digest):
                raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_MISMATCH")
            final_budget = phase_payload.get("budget_snapshot")
            initial_budget = payload["budget_snapshot"]
            if (not isinstance(final_budget, Mapping)
                    or not _terminal_budget_extends(initial_budget, final_budget)
                    or (record.get("status") == "SUCCEEDED"
                        and phase_payload.get("outcome") != "RETRIEVAL_COMPLETED")
                    or (record.get("status") != "SUCCEEDED"
                        and phase_payload.get("outcome") == "RETRIEVAL_COMPLETED")):
                raise PilotAttemptError("TERMINAL_BUDGET_OR_OUTCOME_MISMATCH")
    return payload


def read_completed_build_checkpoint_identity(
    reservation_dir: str | Path, *, attempt_id: str,
) -> tuple[Mapping[str, object], str]:
    """Return the independently revalidated immutable BUILD payload and digest."""
    directory = Path(reservation_dir)
    if not _ATTEMPT_ID.fullmatch(attempt_id) or directory.is_symlink() or not directory.is_dir():
        raise PilotAttemptError("INVALID_COMPLETED_BUILD_CHECKPOINT")
    with _reservation_lock(directory):
        checkpoint = _read_checkpoint_json(directory / f"build-checkpoint-{attempt_id}.json")
        digest = checkpoint.get("checkpoint_sha256")
        if not _valid_digest(digest):
            raise PilotAttemptError("COMPLETED_BUILD_CHECKPOINT_DIGEST_MISMATCH")
        payload = _read_completed_build_checkpoint_unlocked(
            directory, attempt_id=attempt_id, expected_checkpoint_sha256=digest,
        )
        return payload, digest


def _read_checkpoint_json(path: Path) -> dict[str, object]:
    if path.is_symlink() or not path.is_file():
        raise PilotAttemptError("COMPLETED_BUILD_EVIDENCE_MISSING")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PilotAttemptError("COMPLETED_BUILD_EVIDENCE_INVALID")
        with os.fdopen(fd, "r", encoding="utf-8") as stream:
            def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
                result: dict[str, object] = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("duplicate evidence field")
                    result[key] = value
                return result
            value = json.load(stream, object_pairs_hook=unique_object,
                              parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("invalid number")))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PilotAttemptError("COMPLETED_BUILD_EVIDENCE_INVALID") from exc
    if type(value) is not dict:
        raise PilotAttemptError("COMPLETED_BUILD_EVIDENCE_INVALID")
    return value


def _validate_stage_c_telemetry(value: Mapping[str, object]) -> dict[str, object]:
    required = {"model_loads", "image_inputs", "video_inputs", "text_inputs", "is_test_double",
                "terminal_stopped", "stop_reason", "operations", "resource_snapshots",
                "peak_rss_bytes", "peak_mps_driver_bytes"}
    if (set(value) != required or value.get("is_test_double") is not False
            or value.get("terminal_stopped") is not False or value.get("stop_reason") is not None
            or value.get("model_loads") != 1
            or any(type(value.get(key)) is not int or value[key] < 0
                   for key in ("image_inputs", "video_inputs", "text_inputs"))
            or type(value.get("peak_rss_bytes")) is not int or value["peak_rss_bytes"] < 0
            or (value.get("peak_mps_driver_bytes") is not None
                and (type(value["peak_mps_driver_bytes"]) is not int or value["peak_mps_driver_bytes"] < 0))
            or type(value.get("operations")) is not list or not value["operations"]
            or type(value.get("resource_snapshots")) is not list or not value["resource_snapshots"]):
        raise PilotAttemptError("STAGE_C_TELEMETRY_NOT_SUCCESSFUL_BUILD")
    for sample in value["resource_snapshots"]:
        if (type(sample) is not dict or set(sample) != {
            "elapsed_seconds", "peak_rss_bytes", "mps_allocated_bytes", "mps_driver_bytes", "temp_bytes",
        } or type(sample.get("peak_rss_bytes")) is not int or sample["peak_rss_bytes"] < 0
                or type(sample.get("mps_driver_bytes")) is not int or sample["mps_driver_bytes"] < 0
                or type(sample.get("temp_bytes")) is not int or sample["temp_bytes"] < 0
                or (sample.get("mps_allocated_bytes") is not None
                    and (type(sample["mps_allocated_bytes"]) is not int or sample["mps_allocated_bytes"] < 0))
                or type(sample.get("elapsed_seconds")) not in (int, float)
                or not math.isfinite(sample["elapsed_seconds"]) or sample["elapsed_seconds"] < 0):
            raise PilotAttemptError("STAGE_C_RESOURCE_OBSERVATION_INVALID")
    for operation in value["operations"]:
        if (type(operation) is not dict or set(operation) != {"operation", "unit_count"}
                or type(operation["operation"]) is not str
                or type(operation["unit_count"]) is not int or operation["unit_count"] <= 0):
            raise PilotAttemptError("STAGE_C_OPERATION_LEDGER_INVALID")
    completed_counts = {
        name: sum(item["unit_count"] for item in value["operations"] if item["operation"] == name)
        for name in ("text", "image", "video")
    }
    if any(completed_counts[name] != value[f"{name}_inputs"] for name in completed_counts):
        raise PilotAttemptError("STAGE_C_OPERATION_LEDGER_MISMATCH")
    return json.loads(_canonical(value))


def read_stage_c_telemetry(path: str | Path) -> Mapping[str, object]:
    """Read existing loader telemetry and validate its closed sampled evidence shape."""
    telemetry = _read_checkpoint_json(Path(path))
    return MappingProxyType(_validate_stage_c_telemetry(telemetry))


_TERMINAL_PHASE_DOMAIN = b"VIP07:PILOT-TERMINAL-PHASE-EVIDENCE:v1\x00"


def write_terminal_phase_evidence(
    reservation_dir: str | Path, *, attempt_id: str, build_checkpoint_sha256: str,
    outcome: str, reason_code: str | None, budget_snapshot: Mapping[str, object],
    retrieval_summary: Mapping[str, object] | None,
) -> tuple[Path, str]:
    """Publish child-attributable final phase evidence for supervisor Record C."""
    if outcome not in {"RETRIEVAL_COMPLETED", "RETRIEVAL_FAILED"}:
        raise PilotAttemptError("INVALID_TERMINAL_PHASE_EVIDENCE")
    if (outcome == "RETRIEVAL_COMPLETED"
            and (reason_code is not None or not isinstance(retrieval_summary, Mapping))):
        raise PilotAttemptError("INVALID_TERMINAL_PHASE_EVIDENCE")
    if (outcome == "RETRIEVAL_FAILED"
            and (type(reason_code) is not str or not reason_code
                 or any(not (char.isupper() or char.isdigit() or char in "_:-") for char in reason_code)
                 or retrieval_summary is not None)):
        raise PilotAttemptError("INVALID_TERMINAL_PHASE_EVIDENCE")
    if not _valid_digest(build_checkpoint_sha256):
        raise PilotAttemptError("INVALID_TERMINAL_PHASE_EVIDENCE")
    budget = _validate_completed_build_budget(budget_snapshot)
    directory = Path(reservation_dir)
    build_payload = read_completed_build_checkpoint(
        directory, attempt_id=attempt_id, expected_checkpoint_sha256=build_checkpoint_sha256,
    )
    if not _terminal_budget_extends(build_payload["budget_snapshot"], budget):
        raise PilotAttemptError("TERMINAL_BUDGET_REGRESSION")
    summary = None
    if retrieval_summary is not None:
        required = {"retrieval_authority_sha256", "query_sha256", "generation_id", "revision_id",
                    "hit_count", "ranked_windows_sha256"}
        if (set(retrieval_summary) != required
                or not all(_valid_digest(retrieval_summary.get(key)) for key in (
                    "retrieval_authority_sha256", "query_sha256", "ranked_windows_sha256",
                ))
                or type(retrieval_summary.get("hit_count")) is not int
                or retrieval_summary["hit_count"] < 0):
            raise PilotAttemptError("INVALID_TERMINAL_RETRIEVAL_SUMMARY")
        summary = json.loads(_canonical(retrieval_summary))
    payload = {
        "schema_id": "vip07.pilot-terminal-phase-evidence.v1",
        "attempt_id": attempt_id,
        "build_checkpoint_sha256": build_checkpoint_sha256,
        "outcome": outcome,
        "reason_code": reason_code,
        "budget_snapshot": budget,
        "retrieval_summary": summary,
    }
    digest = hashlib.sha256(_TERMINAL_PHASE_DOMAIN + _canonical(payload)).hexdigest()
    envelope = _canonical({"payload": payload, "terminal_evidence_sha256": digest}) + b"\n"
    path = directory / f"terminal-phase-{attempt_id}.json"
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError as exc:
        raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_ALREADY_EXISTS") from exc
    except OSError as exc:
        raise PilotAttemptError("TERMINAL_PHASE_EVIDENCE_WRITE_FAILED") from exc
    try:
        offset = 0
        while offset < len(envelope):
            offset += os.write(fd, envelope[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    PilotAttemptRunner._fsync_directory(directory)
    return path, digest


def _validate_completed_build_budget(value: Mapping[str, object]) -> dict[str, object]:
    required = {"authority_id", "authority_sha256", "limits", "query_invocations", "asset_count",
                "window_count", "elapsed_seconds", "refusal_count", "refusal_reasons", "terminal", "stop_reason"}
    if (set(value) != required or type(value.get("authority_id")) is not str or not value["authority_id"]
            or not _valid_digest(value.get("authority_sha256"))
            or type(value.get("limits")) is not dict or not value["limits"]
            or any(type(limit) is not int or limit <= 0 for limit in value["limits"].values())
            or type(value.get("query_invocations")) is not int or value.get("query_invocations") < 0
            or type(value.get("asset_count")) is not int or value["asset_count"] < 0
            or type(value.get("window_count")) is not int or value.get("window_count") <= 0
            or type(value.get("refusal_count")) is not int or value["refusal_count"] < 0
            or type(value.get("refusal_reasons")) not in (list, tuple)
            or any(type(reason) is not str for reason in value["refusal_reasons"])
            or type(value.get("terminal")) is not bool
            or (value.get("stop_reason") is not None and type(value["stop_reason"]) is not str)
            or type(value.get("elapsed_seconds")) not in (int, float)
            or not math.isfinite(value["elapsed_seconds"]) or value["elapsed_seconds"] < 0):
        raise PilotAttemptError("PILOT_BUILD_BUDGET_SNAPSHOT_INVALID")
    return json.loads(_canonical(value))


def _terminal_budget_extends(initial: Mapping[str, object], final: Mapping[str, object]) -> bool:
    try:
        start = _validate_completed_build_budget(initial)
        end = _validate_completed_build_budget(final)
    except PilotAttemptError:
        return False
    return (
        end["authority_id"] == start["authority_id"]
        and end["authority_sha256"] == start["authority_sha256"]
        and end["limits"] == start["limits"]
        and end["asset_count"] == start["asset_count"]
        and end["window_count"] == start["window_count"]
        and end["query_invocations"] >= start["query_invocations"]
        and end["refusal_count"] >= start["refusal_count"]
        and end["elapsed_seconds"] >= start["elapsed_seconds"]
        and (not start["terminal"] or end["terminal"])
    )


def _validate_build_resource_ceilings(value: Mapping[str, object], telemetry: Mapping[str, object]) -> dict[str, int]:
    fields = {"max_model_loads", "max_encoded_inputs", "max_wall_clock_seconds", "max_rss_bytes",
              "max_mps_driver_bytes", "max_temp_bytes"}
    if set(value) != fields or any(type(value.get(key)) is not int or value[key] <= 0 for key in fields):
        raise PilotAttemptError("PILOT_BUILD_RESOURCE_CEILINGS_INVALID")
    samples = telemetry["resource_snapshots"]
    totals = int(telemetry["image_inputs"]) + int(telemetry["video_inputs"]) + int(telemetry["text_inputs"])
    measured = {
        "max_model_loads": telemetry["model_loads"],
        "max_encoded_inputs": totals,
        "max_wall_clock_seconds": max(sample["elapsed_seconds"] for sample in samples),
        "max_rss_bytes": max(sample["peak_rss_bytes"] for sample in samples),
        "max_mps_driver_bytes": max(sample["mps_driver_bytes"] for sample in samples),
        "max_temp_bytes": max(sample["temp_bytes"] for sample in samples),
    }
    if any(measured[key] > value[key] for key in fields):
        raise PilotAttemptError("PILOT_BUILD_RESOURCE_CEILING_EXCEEDED")
    return {key: value[key] for key in sorted(fields)}
