"""Single-worker Guardian with a worker-held, cross-process resource lease.

Only this process lifecycle is implemented here. Model loading remains in the
worker target supplied by the Controller and application adapters.
"""
from __future__ import annotations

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
from typing import Any, Callable, Mapping

from .personal_model_resources import ProcessRSSMonitor, ResourceMonitorError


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
    context = multiprocessing.get_context("spawn")
    worker_process: multiprocessing.Process | None = None
    worker_connection: Connection | None = None
    worker_failure_code: str | None = None
    rss_monitor = None

    def stop_owned_worker() -> bool:
        nonlocal worker_process, worker_connection
        if worker_process is None or worker_connection is None:
            return True
        process, connection = worker_process, worker_connection
        stopped = _stop_owned_worker(process, connection,
                                     termination_grace=termination_grace)
        if not stopped:
            return False
        process.join()
        worker_process = None
        worker_connection = None
        return True

    def retain_owner_until_worker_exit() -> None:
        """After bounded termination attempts, keep ownership until wait confirms exit."""
        nonlocal worker_process, worker_connection
        process = worker_process
        if process is None:
            return
        while process.is_alive():
            process.join(0.1)
        process.join()
        if worker_connection is not None:
            try:
                worker_connection.close()
            except OSError:
                pass
        worker_process = None
        worker_connection = None

    def resource_failure(*, force=False) -> str | None:
        if worker_process is None or not worker_process.is_alive() or rss_monitor is None:
            return None
        if stop_event.is_set():
            return None
        try:
            threshold = rss_monitor.check(worker_process.pid, force=force)
        except ResourceMonitorError:
            logging.error("Worker RSS unavailable pid=%d alive=%s exitcode=%s t=%d",
                          worker_process.pid, worker_process.is_alive(), worker_process.exitcode, time.monotonic_ns())
            return "WORKER_RSS_MONITOR_UNAVAILABLE"
        if threshold is not None:
            return "WORKER_RSS_THRESHOLD_EXCEEDED"
        return None

    def send(value: Mapping[str, Any], *, seq: int | None = None) -> bool:
        payload = dict(value)
        payload["seq"] = seq
        try:
            controller_connection.send(payload)
            return True
        except (BrokenPipeError, EOFError, OSError):
            return False

    def start_worker() -> dict[str, Any]:
        nonlocal worker_process, worker_connection, worker_failure_code, rss_monitor
        rss_monitor = None
        deadline = time.monotonic() + startup_timeout
        worker_process, worker_connection, _ = _start_worker(
            context, lock_path, worker_target, worker_args, stop_event, deadline,
        )
        while time.monotonic() < deadline:
            if stop_event.is_set():
                stopped = stop_owned_worker()
                return {"kind": "error", "code":
                        "EMERGENCY_STOPPED" if stopped else "WORKER_REAP_UNCONFIRMED"}
            resource_error = resource_failure()
            if resource_error:
                stopped = stop_owned_worker()
                code = resource_error if stopped else "WORKER_REAP_UNCONFIRMED"
                worker_failure_code = code
                return {"kind": "error", "code": code}
            remaining = max(0.0, deadline - time.monotonic())
            if worker_connection.poll(min(0.05, remaining)):
                try:
                    status = worker_connection.recv()
                except (EOFError, OSError):
                    worker_process.join(termination_grace)
                    return {"kind": "error", "code": "WORKER_START_FAILED"}
                if type(status) is not dict:
                    return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
                if status.get("kind") == "error":
                    worker_process.join(termination_grace)
                    return status
                if rss_monitor is None:
                    nonce = status.get("nonce")
                    if status.get("kind") != "lock_acquired" or not isinstance(nonce, str) or len(nonce) != 32:
                        return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
                    rss_monitor = ProcessRSSMonitor(max_rss_bytes or (2**63 - 1), interval=rss_sample_interval)
                    error = resource_failure()
                    if error:
                        return {"kind": "error", "code": error}
                    if (stop_event.is_set() or time.monotonic() >= deadline or not worker_process.is_alive()
                            or rss_monitor.latest is None or rss_monitor.latest.process_id != worker_process.pid):
                        return {"kind": "error", "code": "WORKER_CONSTRUCTION_BLOCKED"}
                    try:
                        worker_connection.send({"kind": "construct", "nonce": nonce})
                    except (EOFError, OSError):
                        return {"kind": "error", "code": "WORKER_START_FAILED"}
                    continue
                if status.get("kind") == "ready":
                    # Fast construction may finish inside a periodic sample interval.
                    error = resource_failure(force=True)
                    if error:
                        return {"kind": "error", "code": error}
                    if stop_event.is_set() or not worker_process.is_alive() or time.monotonic() >= deadline:
                        return {"kind": "error", "code": "WORKER_START_FAILED"}
                    worker_failure_code = None
                    return status
                if status.get("kind") == "lock_acquired":
                    return {"kind": "error", "code": "WORKER_PROTOCOL_INVALID"}
                if not send(status, seq=None):
                    return {"kind": "error", "code": "CONTROLLER_DISCONNECTED"}
            elif not worker_process.is_alive():
                worker_process.join()
                return {"kind": "error", "code": "WORKER_EXITED_DURING_STARTUP"}
        return {"kind": "error", "code": "WORKER_START_TIMEOUT"}

    try:
        initial = start_worker()
        if not send(initial, seq=None):
            # A disconnected Controller still leaves this Guardian responsible
            # for its registered child. Startup may have reached READY just
            # before the client disappeared.
            if worker_process is not None and worker_connection is not None:
                if not stop_owned_worker():
                    retain_owner_until_worker_exit()
            return
        if initial.get("kind") != "ready":
            if worker_process is not None and worker_connection is not None:
                if not stop_owned_worker():
                    retain_owner_until_worker_exit()
            return

        while True:
            if stop_event.is_set():
                stopped = stop_owned_worker()
                send({"kind": "error", "code":
                      "EMERGENCY_STOPPED" if stopped else "WORKER_REAP_UNCONFIRMED"})
                if not stopped:
                    retain_owner_until_worker_exit()
                return
            if worker_process is not None and not worker_process.is_alive():
                worker_process.join()  # Reap before exposing replacement eligibility.
                exitcode = worker_process.exitcode
                if worker_connection is not None:
                    try:
                        worker_connection.close()
                    except OSError:
                        pass
                worker_process = None
                worker_connection = None
                if not send({"kind": "worker_exited", "exitcode": exitcode}, seq=None):
                    return

            resource_error = resource_failure()
            if resource_error:
                stopped = stop_owned_worker()
                worker_failure_code = resource_error if stopped else "WORKER_REAP_UNCONFIRMED"
                if not stopped:
                    if not send({"kind": "error", "code": worker_failure_code}):
                        return
                    retain_owner_until_worker_exit()
                    return

            if not controller_connection.poll(0.05):
                continue
            try:
                command = controller_connection.recv()
            except (EOFError, OSError):
                return
            if type(command) is not dict:
                if not send({"kind": "error", "code": "GUARDIAN_COMMAND_INVALID"}):
                    return
                continue

            cmd_seq = command.get("seq")
            if type(cmd_seq) is not int:
                cmd_seq = None
            kind = command.get("kind")
            if kind == "close":
                stopped = stop_owned_worker()
                if not stopped:
                    send({"kind": "error", "code": "WORKER_REAP_FAILED"}, seq=cmd_seq)
                    retain_owner_until_worker_exit()
                    return
                send({"kind": "stopped"}, seq=cmd_seq)
                return

            if kind == "restart":
                if worker_process is not None or worker_connection is not None:
                    if not send({"kind": "error", "code": "WORKER_OWNERSHIP_UNCONFIRMED"}, seq=cmd_seq):
                        return
                    continue
                status = start_worker()
                if not send(status, seq=cmd_seq):
                    return
                if status.get("kind") != "ready":
                    if worker_process is not None and worker_connection is not None:
                        if not stop_owned_worker():
                            retain_owner_until_worker_exit()
                            return
                    worker_failure_code = str(status.get("code", "WORKER_RESTART_FAILED"))
                continue

            request_timeout = command.get("timeout")
            if (kind != "request" or type(command.get("message")) is not dict
                    or type(request_timeout) not in (int, float)
                    or not math.isfinite(request_timeout) or request_timeout <= 0):
                if not send({"kind": "error", "code": "GUARDIAN_COMMAND_INVALID"}, seq=cmd_seq):
                    return
                continue
            if worker_process is None or worker_connection is None or not worker_process.is_alive():
                if not send({"kind": "error", "code": worker_failure_code or "WORKER_UNAVAILABLE"}, seq=cmd_seq):
                    return
                continue
            # Drain stale abort frames from earlier requests before dispatching this request.
            req_id = command["message"].get("request_id")
            aborted = False
            if abort_recv is not None:
                try:
                    while abort_recv.poll(0):
                        abort_msg = abort_recv.recv()
                        if (type(abort_msg) is dict
                                and abort_msg.get("seq") == cmd_seq
                                and abort_msg.get("request_id") == req_id):
                            aborted = True
                except (EOFError, OSError):
                    pass
            try:
                worker_connection.send(command["message"])
                deadline = time.monotonic() + float(request_timeout)
                while time.monotonic() < deadline:
                    if stop_event.is_set():
                        stopped = stop_owned_worker()
                        send({"kind": "error", "code":
                              "EMERGENCY_STOPPED" if stopped else "WORKER_REAP_UNCONFIRMED"}, seq=cmd_seq)
                        if not stopped:
                            retain_owner_until_worker_exit()
                        return
                    if abort_recv is not None:
                        try:
                            while abort_recv.poll(0):
                                abort_msg = abort_recv.recv()
                                if (type(abort_msg) is dict
                                        and abort_msg.get("seq") == cmd_seq
                                        and abort_msg.get("request_id") == req_id):
                                    aborted = True
                        except (EOFError, OSError):
                            pass
                    if aborted:
                        # Wait up to 2.0s for clean worker exit before forceful stop.
                        if worker_process is not None and worker_process.is_alive():
                            worker_process.join(2.0)
                        stopped = stop_owned_worker()
                        if stopped:
                            worker_failure_code = "WORKER_REQUEST_CANCELED"
                            if not send({"kind": "error", "code": "WORKER_REQUEST_CANCELED"}, seq=cmd_seq):
                                return
                        else:
                            worker_failure_code = "WORKER_REAP_UNCONFIRMED"
                            if not send({"kind": "error", "code": "WORKER_REAP_UNCONFIRMED"}, seq=cmd_seq):
                                return
                            retain_owner_until_worker_exit()
                            return
                        break
                    resource_error = resource_failure()
                    if resource_error:
                        stopped = stop_owned_worker()
                        worker_failure_code = resource_error if stopped else "WORKER_REAP_UNCONFIRMED"
                        if not send({"kind": "error", "code": worker_failure_code}, seq=cmd_seq):
                            return
                        if not stopped:
                            retain_owner_until_worker_exit()
                            return
                        break
                    remaining = max(0.0, deadline - time.monotonic())
                    if worker_connection.poll(min(0.05, remaining)):
                        response = worker_connection.recv()
                        if not send(response if type(response) is dict else {
                            "kind": "error", "code": "WORKER_PROTOCOL_INVALID",
                        }, seq=cmd_seq):
                            return
                        break
                else:
                    stopped = stop_owned_worker()
                    worker_failure_code = "WORKER_REQUEST_TIMEOUT" if stopped else "WORKER_REAP_UNCONFIRMED"
                    if not send({"kind": "error", "code": worker_failure_code}, seq=cmd_seq):
                        return
                    if not stopped:
                        retain_owner_until_worker_exit()
                        return
            except (BrokenPipeError, EOFError, OSError):
                stopped = stop_owned_worker()
                worker_failure_code = "WORKER_UNAVAILABLE" if stopped else "WORKER_REAP_UNCONFIRMED"
                send({"kind": "error", "code": worker_failure_code}, seq=cmd_seq)
                if not stopped:
                    retain_owner_until_worker_exit()
                    return
                # Explicit restart remains available after confirmed teardown;
                # the failed request is terminal and is never replayed.
                continue
    finally:
        if worker_process is not None and worker_connection is not None:
            if not stop_owned_worker():
                retain_owner_until_worker_exit()
        if abort_recv is not None:
            try:
                abort_recv.close()
            except OSError:
                pass
        try:
            controller_connection.close()
        except OSError:
            pass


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
        path = Path(lock_path)
        if not path.is_absolute() or type(worker_args) is not tuple:
            raise ValueError("GUARDIAN_STARTUP_ARGUMENTS_INVALID")
        for name, value in (("startup_timeout", startup_timeout),
                            ("termination_grace", termination_grace)):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive")
        if max_rss_bytes is not None and (type(max_rss_bytes) is not int or max_rss_bytes <= 0):
            raise ValueError("max_rss_bytes must be a positive integer")
        if (type(rss_sample_interval) not in (int, float) or
                not math.isfinite(rss_sample_interval) or rss_sample_interval <= 0):
            raise ValueError("rss_sample_interval must be positive")
        if emergency_stop_token is not None and not isinstance(emergency_stop_token, EmergencyStopToken):
            raise ValueError("emergency_stop_token must be an EmergencyStopToken")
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
        deadline = time.monotonic() + float(startup_timeout)
        while time.monotonic() < deadline:
            remaining = max(0.0, deadline - time.monotonic())
            if not parent.poll(remaining):
                break
            try:
                status = parent.recv()
            except (EOFError, OSError) as exc:
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                cleanup = self._reap_startup_failure(float(termination_grace) + 0.5)
                raise GuardianError("GUARDIAN_START_FAILED", cleanup=cleanup) from exc
            if type(status) is not dict:
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                cleanup = self._reap_startup_failure(float(termination_grace) + 0.5)
                raise GuardianError("GUARDIAN_PROTOCOL_INVALID", cleanup=cleanup)
            kind = status.get("kind")
            if kind == "starting" or kind == "lock_acquired" or kind == "constructing":
                continue
            if kind == "ready":
                self._state = "READY"
                return
            if kind == "error":
                self._failed = True
                self._state = "FAILED_OWNER_UNAVAILABLE"
                cleanup = self._reap_startup_failure(float(termination_grace) + 0.5)
                raise GuardianError(str(status.get("code", "GUARDIAN_START_FAILED")),
                                    cleanup=cleanup)
        self._failed = True
        self._state = "FAILED_OWNER_UNAVAILABLE"
        cleanup = self._reap_startup_failure(
            float(startup_timeout) + float(termination_grace) + 0.5,
        )
        raise GuardianError("GUARDIAN_START_TIMEOUT", cleanup=cleanup)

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
