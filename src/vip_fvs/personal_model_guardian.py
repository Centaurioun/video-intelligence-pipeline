"""Single-worker Guardian with a worker-held, cross-process resource lease.

Only this process lifecycle is implemented here. Model loading remains in the
worker target supplied by the Controller and application adapters.
"""
from __future__ import annotations

from dataclasses import dataclass
import fcntl
import math
import multiprocessing
from multiprocessing.connection import Connection
import logging
import os
from pathlib import Path
import stat
import threading
import time
from typing import Any, Callable, Mapping, NoReturn

from .personal_model_resources import ProcessRSSMonitor, ResourceMonitorError

_STARTUP_PROGRESS_KINDS = frozenset({"starting", "lock_acquired", "constructing"})


def _is_positive_finite(value: Any) -> bool:
    if type(value) not in (int, float):
        return False
    return math.isfinite(value) and value > 0


def _close_quietly(connection: Connection | None) -> None:
    if connection is None:
        return
    try:
        connection.close()
    except OSError:
        pass


class GuardianError(RuntimeError):
    """The Guardian or its worker failed without safe replacement authority."""

    def __init__(self, message: str, *, cleanup: GuardianCleanupHandle | None = None) -> None:
        super().__init__(message)
        self.cleanup = cleanup


class GuardianCleanupHandle:
    """Retained direct-child join path when bounded startup cleanup is inconclusive."""

    def __init__(self, process: multiprocessing.Process, connection: Connection) -> None:
        self._process = process
        self._connection = connection

    @property
    def guardian_alive(self) -> bool:
        return self._process.is_alive()

    def wait(self, timeout: float) -> bool:
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout < 0:
            raise ValueError("cleanup timeout must be finite and nonnegative")
        self._process.join(float(timeout))
        if not self._process.is_alive():
            try:
                self._connection.close()
            except OSError:
                pass
            return True
        return False


class EmergencyStopToken:
    """Parent-owned signal usable before, during, or after Guardian startup."""

    def __init__(self, event: Any) -> None:
        self._event = event

    @classmethod
    def create(cls) -> EmergencyStopToken:
        return cls(multiprocessing.get_context("spawn").Event())

    def request_stop(self) -> None:
        self._event.set()


def _worker_entry(
    connection: Connection,
    lock_path: str,
    worker_target: Callable[..., Any],
    worker_args: tuple[Any, ...],
    stop_event: Any,
    deadline: float,
) -> None:
    """Acquire the global lock before any injected construction code runs."""
    lock_fd: int | None = None
    try:
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        lock_fd = os.open(lock_path, flags, 0o600)
        info = os.fstat(lock_fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
            raise GuardianError("WORKER_LOCK_FILE_INVALID")
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            connection.send({"kind": "error", "code": "WORKER_LOCK_BUSY"})
            return
        logging.getLogger(__name__).warning("Worker acquired lock pid=%d t=%d", os.getpid(), time.monotonic_ns())
        nonce = os.urandom(16).hex()
        connection.send({"kind": "lock_acquired", "nonce": nonce})
        if not connection.poll(max(0.0, deadline - time.monotonic())):
            return
        permission = connection.recv()
        if (permission != {"kind": "construct", "nonce": nonce}
                or stop_event.is_set() or time.monotonic() >= deadline):
            return
        worker_target(connection, *worker_args)
    except BaseException as exc:
        code = str(exc) if isinstance(exc, GuardianError) else "WORKER_START_FAILED"
        try:
            connection.send({"kind": "error", "code": code})
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        try:
            connection.close()
        except OSError:
            pass
        if lock_fd is not None:
            try:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)
                logging.getLogger(__name__).warning("Worker closed lock fd pid=%d t=%d", os.getpid(), time.monotonic_ns())


def _stop_owned_worker(
    process: multiprocessing.Process,
    worker_connection: Connection,
    *,
    termination_grace: float,
) -> bool:
    """Stop only the Guardian's registered direct child and confirm its exit."""
    try:
        if process.is_alive():
            try:
                worker_connection.send({"kind": "close"})
            except (BrokenPipeError, EOFError, OSError):
                pass
            process.join(termination_grace)
        if process.is_alive():
            process.terminate()
            process.join(termination_grace)
        if process.is_alive() and hasattr(process, "kill"):
            process.kill()
            process.join(termination_grace)
        return not process.is_alive()
    finally:
        try:
            worker_connection.close()
        except OSError:
            pass


def _start_worker(
    context: multiprocessing.context.BaseContext,
    lock_path: str,
    worker_target: Callable[..., Any],
    worker_args: tuple[Any, ...],
    stop_event: Any,
    deadline: float,
) -> tuple[multiprocessing.Process, Connection, dict[str, Any]]:
    guardian_end, worker_end = context.Pipe(duplex=True)
    process = context.Process(
        target=_worker_entry,
        args=(worker_end, lock_path, worker_target, worker_args, stop_event, deadline),
        daemon=False,
        name="vip-personal-model-worker",
    )
    try:
        process.start()
    except BaseException:
        guardian_end.close()
        worker_end.close()
        raise
    worker_end.close()
    return process, guardian_end, {"kind": "starting"}


@dataclass
class _PendingRequest:
    cmd_seq: int | None
    req_id: Any
    deadline: float
    aborted: bool = False


@dataclass
class _GuardianRuntime:
    context: multiprocessing.context.BaseContext
    controller_connection: Connection
    lock_path: str
    worker_target: Callable[..., Any]
    worker_args: tuple[Any, ...]
    startup_timeout: float
    termination_grace: float
    stop_event: Any
    max_rss_bytes: int | None
    rss_sample_interval: float
    abort_recv: Connection | None = None
    worker_process: multiprocessing.Process | None = None
    worker_connection: Connection | None = None
    worker_failure_code: str | None = None
    rss_monitor: ProcessRSSMonitor | None = None

    def has_live_worker(self) -> bool:
        if self.worker_process is None or self.worker_connection is None:
            return False
        return self.worker_process.is_alive()

    def stop_owned_worker(self) -> bool:
        if self.worker_process is None or self.worker_connection is None:
            return True
        process, connection = self.worker_process, self.worker_connection
        stopped = _stop_owned_worker(
            process, connection, termination_grace=self.termination_grace,
        )
        if not stopped:
            return False
        process.join()
        self.worker_process = None
        self.worker_connection = None
        return True

    def retain_owner_until_worker_exit(self) -> None:
        """After bounded termination attempts, keep ownership until wait confirms exit."""
        process = self.worker_process
        if process is None:
            return
        while process.is_alive():
            process.join(0.1)
        process.join()
        _close_quietly(self.worker_connection)
        self.worker_process = None
        self.worker_connection = None

    def stop_or_retain_worker(self) -> bool:
        if self.worker_process is None or self.worker_connection is None:
            return True
        if self.stop_owned_worker():
            return True
        self.retain_owner_until_worker_exit()
        return False

    def resource_failure(self, *, force: bool = False) -> str | None:
        if self.worker_process is None or not self.worker_process.is_alive():
            return None
        if self.rss_monitor is None or self.stop_event.is_set():
            return None
        try:
            threshold = self.rss_monitor.check(self.worker_process.pid, force=force)
        except ResourceMonitorError:
            logging.error(
                "Worker RSS unavailable pid=%d alive=%s exitcode=%s t=%d",
                self.worker_process.pid,
                self.worker_process.is_alive(),
                self.worker_process.exitcode,
                time.monotonic_ns(),
            )
            return "WORKER_RSS_MONITOR_UNAVAILABLE"
        if threshold is not None:
            return "WORKER_RSS_THRESHOLD_EXCEEDED"
        return None

    def send(self, value: Mapping[str, Any], *, seq: int | None = None) -> bool:
        payload = dict(value)
        payload["seq"] = seq
        try:
            self.controller_connection.send(payload)
            return True
        except (BrokenPipeError, EOFError, OSError):
            return False

    def close_channels(self) -> None:
        _close_quietly(self.abort_recv)
        _close_quietly(self.controller_connection)

    def _check_startup_abort(self) -> dict[str, Any] | None:
        if self.stop_event.is_set():
            stopped = self.stop_owned_worker()
            code = "EMERGENCY_STOPPED" if stopped else "WORKER_REAP_UNCONFIRMED"
            return {"kind": "error", "code": code}
        resource_error = self.resource_failure()
        if resource_error:
            stopped = self.stop_owned_worker()
            code = resource_error if stopped else "WORKER_REAP_UNCONFIRMED"
            self.worker_failure_code = code
            return {"kind": "error", "code": code}
        return None

    def _is_construction_blocked(self, deadline: float) -> bool:
        if self.stop_event.is_set() or time.monotonic() >= deadline:
            return True
        if self.worker_process is None or not self.worker_process.is_alive():
            return True
        latest = None if self.rss_monitor is None else self.rss_monitor.latest
        return latest is None or latest.process_id != self.worker_process.pid

    def _handle_lock_acquired(
        self, status: dict[str, Any], deadline: float,
    ) -> dict[str, Any] | None:
        nonce = status.get("nonce")
        if status.get("kind") != "lock_acquired":
            return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
        if not isinstance(nonce, str) or len(nonce) != 32:
            return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
        self.rss_monitor = ProcessRSSMonitor(
            self.max_rss_bytes or (2**63 - 1), interval=self.rss_sample_interval,
        )
        error = self.resource_failure()
        if error:
            return {"kind": "error", "code": error}
        if self._is_construction_blocked(deadline):
            return {"kind": "error", "code": "WORKER_CONSTRUCTION_BLOCKED"}
        try:
            assert self.worker_connection is not None
            self.worker_connection.send({"kind": "construct", "nonce": nonce})
        except (EOFError, OSError):
            return {"kind": "error", "code": "WORKER_START_FAILED"}
        return None

    def _handle_worker_ready(
        self, status: dict[str, Any], deadline: float,
    ) -> dict[str, Any]:
        # Fast construction may finish inside a periodic sample interval.
        error = self.resource_failure(force=True)
        if error:
            return {"kind": "error", "code": error}
        if self.stop_event.is_set() or time.monotonic() >= deadline:
            return {"kind": "error", "code": "WORKER_START_FAILED"}
        if self.worker_process is None or not self.worker_process.is_alive():
            return {"kind": "error", "code": "WORKER_START_FAILED"}
        self.worker_failure_code = None
        return status

    def _handle_startup_message(self, deadline: float) -> dict[str, Any] | None:
        assert self.worker_connection is not None
        assert self.worker_process is not None
        try:
            status = self.worker_connection.recv()
        except (EOFError, OSError):
            self.worker_process.join(self.termination_grace)
            return {"kind": "error", "code": "WORKER_START_FAILED"}
        if type(status) is not dict:
            return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
        if status.get("kind") == "error":
            self.worker_process.join(self.termination_grace)
            return status
        if self.rss_monitor is None:
            return self._handle_lock_acquired(status, deadline)
        kind = status.get("kind")
        if kind == "ready":
            return self._handle_worker_ready(status, deadline)
        if kind == "lock_acquired":
            return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
        if not self.send(status, seq=None):
            return {"kind": "error", "code": "CONTROLLER_DISCONNECTED"}
        return None

    def start_worker(self) -> dict[str, Any]:
        self.rss_monitor = None
        deadline = time.monotonic() + self.startup_timeout
        self.worker_process, self.worker_connection, _ = _start_worker(
            self.context, self.lock_path, self.worker_target,
            self.worker_args, self.stop_event, deadline,
        )
        while time.monotonic() < deadline:
            aborted = self._check_startup_abort()
            if aborted is not None:
                return aborted
            remaining = max(0.0, deadline - time.monotonic())
            if self.worker_connection.poll(min(0.05, remaining)):
                result = self._handle_startup_message(deadline)
                if result is not None:
                    return result
            elif not self.worker_process.is_alive():
                self.worker_process.join()
                return {"kind": "error", "code": "WORKER_EXITED_DURING_STARTUP"}
        return {"kind": "error", "code": "WORKER_START_TIMEOUT"}


def _drain_matching_abort(
    abort_recv: Connection | None, cmd_seq: int | None, req_id: Any,
) -> bool:
    if abort_recv is None:
        return False
    matched = False
    try:
        while abort_recv.poll(0):
            abort_msg = abort_recv.recv()
            if type(abort_msg) is not dict:
                continue
            if abort_msg.get("seq") == cmd_seq and abort_msg.get("request_id") == req_id:
                matched = True
    except (EOFError, OSError):
        pass
    return matched


def _is_valid_request_command(command: Mapping[str, Any]) -> bool:
    if command.get("kind") != "request" or type(command.get("message")) is not dict:
        return False
    return _is_positive_finite(command.get("timeout"))


def _abort_for_emergency_stop(runtime: _GuardianRuntime, cmd_seq: int | None) -> bool:
    stopped = runtime.stop_owned_worker()
    code = "EMERGENCY_STOPPED" if stopped else "WORKER_REAP_UNCONFIRMED"
    runtime.send({"kind": "error", "code": code}, seq=cmd_seq)
    if not stopped:
        runtime.retain_owner_until_worker_exit()
    return False


def _stop_worker_for_error(
    runtime: _GuardianRuntime, error_code: str, cmd_seq: int | None,
) -> bool:
    stopped = runtime.stop_owned_worker()
    runtime.worker_failure_code = error_code if stopped else "WORKER_REAP_UNCONFIRMED"
    if not runtime.send({"kind": "error", "code": runtime.worker_failure_code}, seq=cmd_seq):
        return False
    if not stopped:
        runtime.retain_owner_until_worker_exit()
        return False
    return True


def _cancel_active_request(runtime: _GuardianRuntime, cmd_seq: int | None) -> bool:
    # Wait up to 2.0s for clean worker exit before forceful stop.
    if runtime.worker_process is not None and runtime.worker_process.is_alive():
        runtime.worker_process.join(2.0)
    stopped = runtime.stop_owned_worker()
    if stopped:
        runtime.worker_failure_code = "WORKER_REQUEST_CANCELED"
        return runtime.send({"kind": "error", "code": "WORKER_REQUEST_CANCELED"}, seq=cmd_seq)
    runtime.worker_failure_code = "WORKER_REAP_UNCONFIRMED"
    if not runtime.send({"kind": "error", "code": "WORKER_REAP_UNCONFIRMED"}, seq=cmd_seq):
        return False
    runtime.retain_owner_until_worker_exit()
    return False


def _handle_request_transport_error(
    runtime: _GuardianRuntime, cmd_seq: int | None,
) -> bool:
    stopped = runtime.stop_owned_worker()
    runtime.worker_failure_code = "WORKER_UNAVAILABLE" if stopped else "WORKER_REAP_UNCONFIRMED"
    runtime.send({"kind": "error", "code": runtime.worker_failure_code}, seq=cmd_seq)
    if not stopped:
        runtime.retain_owner_until_worker_exit()
        return False
    # Explicit restart remains available after confirmed teardown;
    # the failed request is terminal and is never replayed.
    return True


def _await_worker_response(
    runtime: _GuardianRuntime, pending: _PendingRequest,
) -> bool:
    assert runtime.worker_connection is not None
    while time.monotonic() < pending.deadline:
        if runtime.stop_event.is_set():
            return _abort_for_emergency_stop(runtime, pending.cmd_seq)
        if _drain_matching_abort(runtime.abort_recv, pending.cmd_seq, pending.req_id):
            pending.aborted = True
        if pending.aborted:
            return _cancel_active_request(runtime, pending.cmd_seq)
        resource_error = runtime.resource_failure()
        if resource_error:
            return _stop_worker_for_error(runtime, resource_error, pending.cmd_seq)
        remaining = max(0.0, pending.deadline - time.monotonic())
        if runtime.worker_connection.poll(min(0.05, remaining)):
            response = runtime.worker_connection.recv()
            payload = response if type(response) is dict else {
                "kind": "error", "code": "WORKER_PROTOCOL_INVALID",
            }
            return runtime.send(payload, seq=pending.cmd_seq)
    return _stop_worker_for_error(runtime, "WORKER_REQUEST_TIMEOUT", pending.cmd_seq)


def _handle_close_command(runtime: _GuardianRuntime, cmd_seq: int | None) -> bool:
    stopped = runtime.stop_owned_worker()
    if not stopped:
        runtime.send({"kind": "error", "code": "WORKER_REAP_FAILED"}, seq=cmd_seq)
        runtime.retain_owner_until_worker_exit()
        return False
    runtime.send({"kind": "stopped"}, seq=cmd_seq)
    return False


def _handle_restart_command(runtime: _GuardianRuntime, cmd_seq: int | None) -> bool:
    if runtime.worker_process is not None or runtime.worker_connection is not None:
        return runtime.send(
            {"kind": "error", "code": "WORKER_OWNERSHIP_UNCONFIRMED"}, seq=cmd_seq,
        )
    status = runtime.start_worker()
    if not runtime.send(status, seq=cmd_seq):
        return False
    if status.get("kind") != "ready":
        if not runtime.stop_or_retain_worker():
            return False
        runtime.worker_failure_code = str(status.get("code", "WORKER_RESTART_FAILED"))
    return True


def _handle_request_command(
    runtime: _GuardianRuntime, command: Mapping[str, Any], cmd_seq: int | None,
) -> bool:
    if not _is_valid_request_command(command):
        return runtime.send({"kind": "error", "code": "GUARDIAN_COMMAND_INVALID"}, seq=cmd_seq)
    if not runtime.has_live_worker():
        code = runtime.worker_failure_code or "WORKER_UNAVAILABLE"
        return runtime.send({"kind": "error", "code": code}, seq=cmd_seq)
    # Drain stale abort frames from earlier requests before dispatching this request.
    req_id = command["message"].get("request_id")
    pending = _PendingRequest(
        cmd_seq=cmd_seq,
        req_id=req_id,
        deadline=time.monotonic() + float(command["timeout"]),
        aborted=_drain_matching_abort(runtime.abort_recv, cmd_seq, req_id),
    )
    try:
        assert runtime.worker_connection is not None
        runtime.worker_connection.send(command["message"])
        pending.deadline = time.monotonic() + float(command["timeout"])
        return _await_worker_response(runtime, pending)
    except (BrokenPipeError, EOFError, OSError):
        return _handle_request_transport_error(runtime, cmd_seq)


def _check_idle_health(runtime: _GuardianRuntime) -> bool:
    if runtime.stop_event.is_set():
        return _abort_for_emergency_stop(runtime, None)
    if runtime.worker_process is not None and not runtime.worker_process.is_alive():
        runtime.worker_process.join()  # Reap before exposing replacement eligibility.
        exitcode = runtime.worker_process.exitcode
        _close_quietly(runtime.worker_connection)
        runtime.worker_process = None
        runtime.worker_connection = None
        if not runtime.send({"kind": "worker_exited", "exitcode": exitcode}, seq=None):
            return False
    resource_error = runtime.resource_failure()
    if resource_error:
        stopped = runtime.stop_owned_worker()
        runtime.worker_failure_code = resource_error if stopped else "WORKER_REAP_UNCONFIRMED"
        if not stopped:
            if not runtime.send({"kind": "error", "code": runtime.worker_failure_code}):
                return False
            runtime.retain_owner_until_worker_exit()
            return False
    return True


def _dispatch_command(runtime: _GuardianRuntime, command: Any) -> bool:
    if type(command) is not dict:
        return runtime.send({"kind": "error", "code": "GUARDIAN_COMMAND_INVALID"})
    cmd_seq = command.get("seq")
    if type(cmd_seq) is not int:
        cmd_seq = None
    kind = command.get("kind")
    if kind == "close":
        return _handle_close_command(runtime, cmd_seq)
    if kind == "restart":
        return _handle_restart_command(runtime, cmd_seq)
    return _handle_request_command(runtime, command, cmd_seq)


def _guardian_main(
    controller_connection: Connection,
    lock_path: str,
    worker_target: Callable[..., Any],
    worker_args: tuple[Any, ...],
    startup_timeout: float,
    termination_grace: float,
    stop_event: Any,
    max_rss_bytes: int | None,
    rss_sample_interval: float,
    abort_recv: Connection | None = None,
) -> None:
    """Own one worker directly and reap it before any explicit replacement."""
    runtime = _GuardianRuntime(
        context=multiprocessing.get_context("spawn"),
        controller_connection=controller_connection,
        lock_path=lock_path,
        worker_target=worker_target,
        worker_args=worker_args,
        startup_timeout=startup_timeout,
        termination_grace=termination_grace,
        stop_event=stop_event,
        max_rss_bytes=max_rss_bytes,
        rss_sample_interval=rss_sample_interval,
        abort_recv=abort_recv,
    )
    try:
        initial = runtime.start_worker()
        if not runtime.send(initial, seq=None) or initial.get("kind") != "ready":
            # A disconnected Controller still leaves this Guardian responsible
            # for its registered child. Startup may have reached READY just
            # before the client disappeared.
            runtime.stop_or_retain_worker()
            return
        while _check_idle_health(runtime):
            if not controller_connection.poll(0.05):
                continue
            try:
                command = controller_connection.recv()
            except (EOFError, OSError):
                return
            if not _dispatch_command(runtime, command):
                return
    finally:
        runtime.stop_or_retain_worker()
        runtime.close_channels()


@dataclass(frozen=True)
class _GuardianInitArgs:
    lock_path: str | Path
    worker_args: tuple[Any, ...]
    startup_timeout: float
    termination_grace: float
    emergency_stop_token: EmergencyStopToken | None
    max_rss_bytes: int | None
    rss_sample_interval: float


def _validate_guardian_init_args(args: _GuardianInitArgs) -> Path:
    path = Path(args.lock_path)
    if not path.is_absolute() or type(args.worker_args) is not tuple:
        raise ValueError("GUARDIAN_STARTUP_ARGUMENTS_INVALID")
    for name, value in (
        ("startup_timeout", args.startup_timeout),
        ("termination_grace", args.termination_grace),
    ):
        if not _is_positive_finite(value):
            raise ValueError(f"{name} must be positive")
    if args.max_rss_bytes is not None:
        if type(args.max_rss_bytes) is not int or args.max_rss_bytes <= 0:
            raise ValueError("max_rss_bytes must be a positive integer")
    if not _is_positive_finite(args.rss_sample_interval):
        raise ValueError("rss_sample_interval must be positive")
    token = args.emergency_stop_token
    if token is not None and not isinstance(token, EmergencyStopToken):
        raise ValueError("emergency_stop_token must be an EmergencyStopToken")
    return path


class WorkerGuardian:
    """Controller-side handle for an independent Guardian and its one worker."""

    def __init__(
        self,
        lock_path: str | Path,
        worker_target: Callable[..., Any],
        worker_args: tuple[Any, ...] = (),
        *,
        startup_timeout: float = 10.0,
        termination_grace: float = 1.0,
        emergency_stop_token: EmergencyStopToken | None = None,
        max_rss_bytes: int | None = None,
        rss_sample_interval: float = 0.1,
    ) -> None:
        path = _validate_guardian_init_args(
            _GuardianInitArgs(
                lock_path=lock_path,
                worker_args=worker_args,
                startup_timeout=startup_timeout,
                termination_grace=termination_grace,
                emergency_stop_token=emergency_stop_token,
                max_rss_bytes=max_rss_bytes,
                rss_sample_interval=rss_sample_interval,
            ),
        )
        self._closed = False
        self._failed = False
        self._state = "STARTING"
        self._seq = 0
        self._operation_lock = threading.Lock()
        self._active_meta_lock = threading.Lock()
        self._active_seq: int | None = None
        self._active_request_id: str | None = None
        self._abort_send_lock = threading.Lock()
        self._termination_grace = float(termination_grace)
        context = multiprocessing.get_context("spawn")
        self._emergency_stop_token = emergency_stop_token or EmergencyStopToken.create()
        parent, child = context.Pipe(duplex=True)
        abort_recv, abort_send = context.Pipe(duplex=False)
        self._connection = parent
        self._abort_send = abort_send
        self._process = context.Process(
            target=_guardian_main,
            args=(child, str(path), worker_target, worker_args,
                  float(startup_timeout), float(termination_grace),
                  self._emergency_stop_token._event, max_rss_bytes, float(rss_sample_interval),
                  abort_recv),
            daemon=False,
            name="vip-personal-model-guardian",
        )
        try:
            self._process.start()
        except BaseException:
            parent.close()
            child.close()
            abort_recv.close()
            abort_send.close()
            self._closed = True
            raise
        child.close()
        abort_recv.close()
        self._await_guardian_ready(float(startup_timeout), float(termination_grace))

    def _fail_startup(
        self, code: str, reap_timeout: float, *, cause: BaseException | None = None,
    ) -> NoReturn:
        self._failed = True
        self._state = "FAILED_OWNER_UNAVAILABLE"
        cleanup = self._reap_startup_failure(reap_timeout)
        if cause is not None:
            raise GuardianError(code, cleanup=cleanup) from cause
        raise GuardianError(code, cleanup=cleanup)

    def _recv_startup_status(self, fail_grace: float) -> dict[str, Any]:
        try:
            status = self._connection.recv()
        except (EOFError, OSError) as exc:
            self._fail_startup("GUARDIAN_START_FAILED", fail_grace, cause=exc)
        if type(status) is not dict:
            self._fail_startup("GUARDIAN_PROTOCOL_INVALID", fail_grace)
        return status

    def _await_guardian_ready(
        self, startup_timeout: float, termination_grace: float,
    ) -> None:
        deadline = time.monotonic() + startup_timeout
        fail_grace = termination_grace + 0.5
        while time.monotonic() < deadline:
            remaining = max(0.0, deadline - time.monotonic())
            if not self._connection.poll(remaining):
                break
            status = self._recv_startup_status(fail_grace)
            kind = status.get("kind")
            if kind in _STARTUP_PROGRESS_KINDS:
                continue
            if kind == "ready":
                self._state = "READY"
                return
            if kind == "error":
                self._fail_startup(str(status.get("code", "GUARDIAN_START_FAILED")), fail_grace)
        self._fail_startup("GUARDIAN_START_TIMEOUT", startup_timeout + fail_grace)

    @property
    def lifecycle(self) -> str:
        return self._state

    @property
    def guardian_alive(self) -> bool:
        return self._process.is_alive()

    def emergency_stop(self, *, timeout: float = 5.0) -> None:
        """Signal only the Guardian; it terminates and reaps its registered worker."""
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be positive")
        self._emergency_stop_token.request_stop()
        self._process.join(float(timeout))
        if self._process.is_alive():
            self._state = "FAILED_OWNER_UNAVAILABLE"
            raise GuardianError("EMERGENCY_STOP_UNCONFIRMED")
        with self._operation_lock:
            self._closed = True
            self._state = "STOPPED"
            try:
                self._connection.close()
            except OSError:
                pass

    def _reap_startup_failure(self, timeout: float) -> GuardianCleanupHandle | None:
        try:
            self._connection.close()
        except OSError:
            pass
        self._process.join(timeout)
        if self._process.is_alive():
            return GuardianCleanupHandle(self._process, self._connection)
        try:
            self._connection.close()
        except OSError:
            pass
        return None

    def _receive(self, timeout: float, *, expected_seq: int) -> dict[str, Any]:
        deadline = time.monotonic() + max(0.0, float(timeout))
        while True:
            remaining = max(0.0, deadline - time.monotonic())
            if not self._connection.poll(remaining):
                raise GuardianError("GUARDIAN_RESPONSE_TIMEOUT")
            try:
                response = self._connection.recv()
            except (EOFError, OSError) as exc:
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                raise GuardianError("GUARDIAN_UNAVAILABLE") from exc
            if type(response) is not dict:
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                raise GuardianError("GUARDIAN_PROTOCOL_INVALID")
            kind = response.get("kind")
            msg_seq = response.get("seq")
            if kind == "worker_exited":
                self._state = "FAILED_WORKER_UNAVAILABLE"
                if msg_seq is None:
                    # Unsolicited exit event; keep draining for the correlated reply.
                    continue
                return response
            if msg_seq is None and kind in {"starting", "lock_acquired", "constructing"}:
                continue
            if msg_seq is not None and msg_seq != expected_seq:
                # Discard stale or duplicate reply from an earlier sequence number.
                continue
            return response

    def abort_active(self, request_id: str) -> bool:
        """Send an out-of-band abort signal for the currently active request without taking _operation_lock."""
        with self._active_meta_lock:
            seq = self._active_seq
            active_id = self._active_request_id
        if seq is None or active_id != request_id:
            return False
        with self._abort_send_lock:
            try:
                self._abort_send.send({"seq": seq, "request_id": request_id})
                return True
            except (BrokenPipeError, EOFError, OSError):
                return False

    def request(self, message: Mapping[str, Any], *, timeout: float = 30.0) -> dict[str, Any]:
        if (not isinstance(message, Mapping) or type(timeout) not in (int, float)
                or not math.isfinite(timeout) or timeout <= 0):
            raise ValueError("GUARDIAN_REQUEST_INVALID")
        with self._operation_lock:
            if self._closed or self._failed or self._state != "READY":
                raise GuardianError("GUARDIAN_UNAVAILABLE")
            self._seq += 1
            seq = self._seq
            req_id = message.get("request_id")
            with self._active_meta_lock:
                self._active_seq = seq
                self._active_request_id = req_id if isinstance(req_id, str) else None
            try:
                self._connection.send({"kind": "request", "seq": seq, "message": dict(message),
                                       "timeout": float(timeout)})
                # Allow the Guardian's bounded direct-child terminate/wait to finish.
                response = self._receive(float(timeout) + self._termination_grace + 0.5, expected_seq=seq)
            except GuardianError as exc:
                if str(exc) == "GUARDIAN_RESPONSE_TIMEOUT":
                    # Execution may be ambiguous. Do not admit or replay another request.
                    self._state = "FAILED_WORKER_UNAVAILABLE"
                raise
            except (BrokenPipeError, EOFError, OSError) as exc:
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                raise GuardianError("GUARDIAN_UNAVAILABLE") from exc
            finally:
                with self._active_meta_lock:
                    self._active_seq = None
                    self._active_request_id = None
            if response.get("kind") == "error":
                if response.get("code") in {
                    "WORKER_UNAVAILABLE", "WORKER_OWNERSHIP_UNCONFIRMED",
                    "WORKER_REQUEST_TIMEOUT", "WORKER_REAP_UNCONFIRMED",
                    "WORKER_RSS_THRESHOLD_EXCEEDED", "WORKER_RSS_MONITOR_UNAVAILABLE",
                    "WORKER_REQUEST_CANCELED",
                }:
                    self._state = "FAILED_WORKER_UNAVAILABLE"
                raise GuardianError(str(response.get("code", "WORKER_FAILED")))
            if response.get("kind") == "worker_exited":
                self._state = "FAILED_WORKER_UNAVAILABLE"
                raise GuardianError("WORKER_EXITED")
            response.pop("seq", None)
            return response

    def restart(self, *, timeout: float = 30.0) -> None:
        """Request a new worker only after Guardian has confirmed the old child exited."""
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be positive")
        with self._operation_lock:
            if self._closed or self._failed or self._state not in {"READY", "FAILED_WORKER_UNAVAILABLE"}:
                raise GuardianError("GUARDIAN_UNAVAILABLE")
            try:
                # Non-blocking drain of stale frames before sending restart.
                while self._connection.poll(0):
                    stale = self._connection.recv()
                    if type(stale) is dict and stale.get("kind") == "worker_exited":
                        self._state = "FAILED_WORKER_UNAVAILABLE"
                self._seq += 1
                seq = self._seq
                self._connection.send({"kind": "restart", "seq": seq})
                deadline = time.monotonic() + float(timeout)
                while time.monotonic() < deadline:
                    response = self._receive(max(0.0, deadline - time.monotonic()), expected_seq=seq)
                    if response.get("kind") == "worker_exited":
                        continue
                    if response.get("kind") == "ready":
                        self._state = "READY"
                        return
                    if response.get("kind") == "error":
                        raise GuardianError(str(response.get("code", "WORKER_RESTART_FAILED")))
                raise GuardianError("WORKER_RESTART_TIMEOUT")
            except (BrokenPipeError, EOFError, OSError) as exc:
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                raise GuardianError("GUARDIAN_UNAVAILABLE") from exc

    def close(self, *, timeout: float = 5.0) -> None:
        with self._operation_lock:
            if self._closed:
                return
            self._closed = True
            self._state = "DRAINING"
            if self._failed:
                self._state = "FAILED_OWNER_UNAVAILABLE"
                try:
                    self._connection.close()
                except OSError:
                    pass
                try:
                    self._abort_send.close()
                except OSError:
                    pass
                return
            try:
                self._seq += 1
                seq = self._seq
                self._connection.send({"kind": "close", "seq": seq})
                response = self._receive(timeout, expected_seq=seq)
                if response.get("kind") != "stopped":
                    self._state = "FAILED_OWNER_UNAVAILABLE"
                    raise GuardianError(str(response.get("code", "GUARDIAN_STOP_FAILED")))
                self._process.join(timeout)
                if self._process.is_alive():
                    # Do not kill the Guardian: its worker may still own the lock.
                    self._state = "FAILED_OWNER_UNAVAILABLE"
                    raise GuardianError("GUARDIAN_REAP_UNCONFIRMED")
                self._state = "STOPPED"
            except (BrokenPipeError, EOFError, OSError, GuardianError) as exc:
                self._state = "FAILED_OWNER_UNAVAILABLE"
                if isinstance(exc, GuardianError):
                    raise
                raise GuardianError("GUARDIAN_STOP_UNCONFIRMED") from exc
            finally:
                try:
                    self._connection.close()
                except OSError:
                    pass
                try:
                    self._abort_send.close()
                except OSError:
                    pass
