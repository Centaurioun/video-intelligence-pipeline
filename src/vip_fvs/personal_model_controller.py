"""Local Controller admission and bounded fair scheduling for CP04 clients."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
import errno
import hashlib
import hmac
import os
from pathlib import Path
import socket
import stat
import tempfile
import threading
import time
from typing import Callable
import uuid

from .personal_model_guardian import GuardianError, WorkerGuardian
from .personal_model_ipc import (
    LifecycleState, Operation, ReleaseIdentity, Request, Response, ResponseStatus,
    read_frame, encode_frame,
)


@dataclass
class _Pending:
    request: Request
    reply: Callable[[Response], None]
    connection_id: str | None = None
    cancellation_capability_digest: bytes = field(default=b"", repr=False)
    done: threading.Event = field(default_factory=threading.Event)
    canceled: bool = False
    dispatched: bool = False


class FairRequestScheduler:
    """One serialized Guardian dispatch lane with bounded per-client FIFO queues."""
    def __init__(self, guardian: WorkerGuardian, release: ReleaseIdentity, *, queue_limit_per_client: int = 8) -> None:
        if type(queue_limit_per_client) is not int or queue_limit_per_client < 1:
            raise ValueError("queue_limit_per_client must be positive")
        self._guardian, self._release, self._limit = guardian, release, queue_limit_per_client
        self._condition = threading.Condition()
        self._queues: dict[str, deque[_Pending]] = {}
        self._order: deque[str] = deque()
        self._requests: dict[tuple[str, str], _Pending] = {}
        self._active: _Pending | None = None
        self._stopping = False
        self._thread = threading.Thread(target=self._run, name="vip-model-controller-dispatch", daemon=True)
        self._thread.start()

    def submit(self, request: Request, reply: Callable[[Response], None], *,
               connection_id: str | None = None) -> bool:
        if request.release != self._release:
            reply(self._response(request, ResponseStatus.REFUSED, "RELEASE_MISMATCH"))
            return False
        if request.operation is Operation.CANCEL:
            canceled = self.cancel(request.client_id, request.target_request_id or "",
                                   request.cancellation_capability or "", request.release)
            code = None if canceled else "CANCEL_TARGET_NOT_FOUND"
            reply(self._response(request, ResponseStatus.OK if canceled else ResponseStatus.REFUSED,
                                 code, {"target_request_id": request.target_request_id}))
            return canceled
        if request.operation is Operation.HEALTH:
            with self._condition:
                if self._stopping:
                    reply(self._response(request, ResponseStatus.REFUSED, "CONTROLLER_DRAINING"))
                    return False
                active_client = self._active.request.client_id if self._active is not None else None
                queued_clients = list(self._order)
            if not self._guardian.guardian_alive:
                reply(self._response(request, ResponseStatus.ERROR, "GUARDIAN_UNAVAILABLE"))
                return False
            if self._guardian.lifecycle != "READY":
                reply(self._response(request, ResponseStatus.ERROR, "WORKER_UNAVAILABLE"))
                return False
            reply(self._response(request, ResponseStatus.OK, result={
                "lifecycle": "READY",
                "active_client_id": active_client,
                "queued_client_ids": queued_clients,
            }))
            return True
        if request.operation not in {Operation.EMBED_TEXTS, Operation.EMBED_VIDEOS}:
            reply(self._response(request, ResponseStatus.REFUSED, "OPERATION_UNSUPPORTED"))
            return False
        key = (request.client_id, request.request_id)
        with self._condition:
            if self._stopping:
                reply(self._response(request, ResponseStatus.REFUSED, "CONTROLLER_DRAINING"))
                return False
            queue = self._queues.setdefault(request.client_id, deque())
            if key in self._requests:
                reply(self._response(request, ResponseStatus.REFUSED, "DUPLICATE_REQUEST_ID"))
                return False
            # Four outstanding production requests bound payloads across all clients.
            if len(queue) >= self._limit or (request.release.production_images and len(self._requests) >= 4):
                if not queue:
                    self._queues.pop(request.client_id, None)
                reply(self._response(request, ResponseStatus.REFUSED, "QUEUE_FULL"))
                return False
            # Keep only the digest in queued state. The capability remains ephemeral
            # in the client request and is never copied into scheduler diagnostics.
            scheduler_request = Request(
                request_id=request.request_id, client_id=request.client_id, release=request.release,
                operation=request.operation, deadline_monotonic_ns=request.deadline_monotonic_ns,
                texts=request.texts, target_request_id=request.target_request_id,
                cancellation_capability="0" * 64, video_payloads=request.video_payloads,
            )
            capability_digest = hashlib.sha256(request.cancellation_capability.encode("ascii")).digest()
            self._requests[key] = _Pending(scheduler_request, reply, connection_id, capability_digest)
            queue.append(self._requests[key])
            if request.client_id not in self._order:
                self._order.append(request.client_id)
            self._condition.notify()
            return True

    def cancel(self, client_id: str, request_id: str, capability: str, release: ReleaseIdentity) -> bool:
        pending = None
        with self._condition:
            pending = self._requests.get((client_id, request_id))
            if (pending is None or pending.canceled or pending.request.release != release
                    or not hmac.compare_digest(
                        pending.cancellation_capability_digest,
                        hashlib.sha256(capability.encode("ascii", "strict")).digest(),
                    )):
                return False
            pending.canceled = True
            if not pending.dispatched:
                queue = self._queues.get(client_id)
                if queue is not None:
                    try: queue.remove(pending)
                    except ValueError: pass
                    if not queue:
                        self._queues.pop(client_id, None)
                        self._order = deque(item for item in self._order if item != client_id)
                pending.done.set()
                self._requests.pop((client_id, request_id), None)
        # Acknowledge cancellation promptly. Active work may already have executed;
        # its eventual result is suppressed and is never replayed.
        self._notify_terminal(pending, ResponseStatus.REFUSED, "CANCELED")
        return True

    def disconnect(self, client_id: str, *, connection_id: str | None = None) -> None:
        with self._condition:
            queue = self._queues.get(client_id, deque())
            retained: deque[_Pending] = deque()
            for pending in queue:
                if connection_id is not None and pending.connection_id != connection_id:
                    retained.append(pending)
                    continue
                pending.canceled = True
                self._requests.pop((client_id, pending.request.request_id), None)
                pending.done.set()
            if retained:
                self._queues[client_id] = retained
            else:
                self._queues.pop(client_id, None)
                self._order = deque(item for item in self._order if item != client_id)
            if (self._active and self._active.request.client_id == client_id
                    and (connection_id is None or self._active.connection_id == connection_id)):
                self._active.canceled = True
            self._condition.notify_all()

    def close(self, timeout: float = 5.0) -> None:
        terminal = []
        with self._condition:
            self._stopping = True
            for client_id, queue in self._queues.items():
                for pending in queue:
                    pending.canceled = True
                    pending.done.set()
                    self._requests.pop((client_id, pending.request.request_id), None)
                    terminal.append(pending)
            self._queues.clear(); self._order.clear(); self._condition.notify_all()
        for pending in terminal:
            self._notify_terminal(pending, ResponseStatus.REFUSED, "CONTROLLER_DRAINING")
        self._thread.join(timeout)
        if self._thread.is_alive():
            raise TimeoutError("CONTROLLER_DISPATCHER_UNCONFIRMED")

    def _notify_terminal(self, pending: _Pending, status: ResponseStatus, code: str) -> None:
        try:
            pending.reply(self._response(pending.request, status, code))
        except OSError:
            self.disconnect(pending.request.client_id, connection_id=pending.connection_id)

    @staticmethod
    def _response(request: Request, status: ResponseStatus, error: str | None = None,
                  result: dict | None = None) -> Response:
        lifecycle = LifecycleState.FAILED if error in {
            "GUARDIAN_UNAVAILABLE", "WORKER_UNAVAILABLE", "WORKER_REAP_UNCONFIRMED",
            "WORKER_EXITED", "WORKER_REQUEST_TIMEOUT", "GUARDIAN_RESPONSE_TIMEOUT",
        } else LifecycleState.READY
        return Response(request.request_id, request.release, status, lifecycle,
                        result=result, error_code=error)

    def _run(self) -> None:
        while True:
            with self._condition:
                while not self._order and not self._stopping:
                    self._condition.wait()
                if self._stopping: return
                client_id = self._order.popleft()
                queue = self._queues.get(client_id)
                if not queue:
                    self._queues.pop(client_id, None); continue
                pending = queue.popleft()
                if queue: self._order.append(client_id)
                else: self._queues.pop(client_id, None)
                if pending.canceled: continue
                expired = time.monotonic_ns() >= pending.request.deadline_monotonic_ns
                if expired:
                    self._requests.pop((client_id, pending.request.request_id), None)
                    pending.done.set()
                else:
                    pending.dispatched = True
                    self._active = pending
            if expired:
                self._notify_terminal(pending, ResponseStatus.ERROR, "DEADLINE_EXCEEDED")
                continue
            timeout = max(0.001, (pending.request.deadline_monotonic_ns-time.monotonic_ns())/1e9)
            try:
                if pending.request.operation is Operation.HEALTH:
                    if not self._guardian.guardian_alive:
                        raise GuardianError("GUARDIAN_UNAVAILABLE")
                    if self._guardian.lifecycle != "READY":
                        raise GuardianError("WORKER_UNAVAILABLE")
                    raw = {"kind":"result", "lifecycle":"READY"}
                else:
                    worker_request = {"protocol_version":1,"request_id":pending.request.request_id,
                        "client_id":client_id,"operation":pending.request.operation.value,
                        "texts":list(pending.request.texts)}
                    if pending.request.video_payloads:
                        worker_request["video_payloads"] = [list(video) for video in pending.request.video_payloads]
                    raw = self._guardian.request(worker_request, timeout=timeout)
                response = self._response(pending.request, ResponseStatus.OK, result=raw.get("result", raw))
            except GuardianError as exc:
                response = self._response(pending.request, ResponseStatus.ERROR, str(exc))
                if self._guardian.lifecycle == "FAILED_WORKER_UNAVAILABLE":
                    try:
                        self._guardian.restart(timeout=30.0)
                    except (GuardianError, Exception):
                        pass
            except Exception:
                response = self._response(pending.request, ResponseStatus.ERROR, "WORKER_RESPONSE_INVALID")
            with self._condition:
                self._active = None; self._requests.pop((client_id,pending.request.request_id),None)
                deliver = not pending.canceled; pending.done.set()
            if deliver:
                try: pending.reply(response)
                except (BrokenPipeError, ConnectionError, OSError):
                    self.disconnect(client_id, connection_id=pending.connection_id)


class PersonalModelController:
    """Threaded local AF_UNIX endpoint over one Guardian and fair scheduler."""
    def __init__(self, socket_path: str | Path, guardian: WorkerGuardian,
                 release: ReleaseIdentity, *, queue_limit_per_client: int = 8) -> None:
        self._production = release.production_images
        self.path = Path(socket_path)
        if not self.path.is_absolute(): raise ValueError("SOCKET_PATH_MUST_BE_ABSOLUTE")
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.exists() or self.path.is_symlink(): raise FileExistsError("SOCKET_PATH_ALREADY_EXISTS")
        self._scheduler = FairRequestScheduler(guardian, release, queue_limit_per_client=queue_limit_per_client)
        self._server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        short_tmp_dir: tempfile.TemporaryDirectory[str] | None = None
        tmp_bound = False
        published = False
        try:
            tmp_sock = self.path.parent / f".o{uuid.uuid4().hex[:4]}"
            if len(str(tmp_sock).encode("utf-8")) > 103:
                short_base = Path("/private/tmp") if Path("/private/tmp").is_dir() else Path(tempfile.gettempdir())
                short_tmp_dir = tempfile.TemporaryDirectory(dir=str(short_base), prefix="vs-")
                os.chmod(short_tmp_dir.name, 0o700)
                dir_stat = os.lstat(short_tmp_dir.name)
                if (not stat.S_ISDIR(dir_stat.st_mode) or stat.S_ISLNK(dir_stat.st_mode)
                        or dir_stat.st_uid != os.getuid() or stat.S_IMODE(dir_stat.st_mode) != 0o700):
                    raise PermissionError("SOCKET_TMP_DIR_UNSAFE")
                tmp_sock = Path(short_tmp_dir.name) / "o"
                if len(str(tmp_sock).encode("utf-8")) > 103:
                    raise ValueError("SOCKET_TMP_PATH_TOO_LONG")
            self._server.bind(str(tmp_sock))
            tmp_bound = True
            os.chmod(tmp_sock, 0o600)
            self._server.listen(16)
            self._server.settimeout(.1)
            try:
                os.link(tmp_sock, self.path)
            except FileExistsError:
                raise FileExistsError("SOCKET_PATH_ALREADY_EXISTS")
            except OSError as exc:
                if exc.errno == errno.EXDEV:
                    raise ValueError("SOCKET_TMP_PATH_TOO_LONG") from exc
                raise
            published = True
            self._endpoint = self.path.lstat()
            tmp_sock.unlink()
            tmp_bound = False
        except BaseException:
            self._server.close()
            if tmp_bound and not published:
                try:
                    tmp_sock.unlink()
                except FileNotFoundError:
                    pass
            if published:
                self._remove_endpoint()
            self._scheduler.close()
            raise
        finally:
            if short_tmp_dir is not None:
                short_tmp_dir.cleanup()
        self._closed=threading.Event(); self._clients:set[threading.Thread]=set()
        self._connections:set[socket.socket]=set(); self._connection_lock=threading.Lock()
        self._accept_thread=threading.Thread(target=self._accept,name="vip-model-controller-accept",daemon=True); self._accept_thread.start()

    def _remove_endpoint(self) -> None:
        try:
            if os.path.samestat(self._endpoint, self.path.lstat()):
                self.path.unlink()
        except FileNotFoundError:
            pass

    def _accept(self) -> None:
        while not self._closed.is_set():
            try: conn,_=self._server.accept()
            except socket.timeout: continue
            except OSError: return
            thread = threading.Thread(target=self._client, args=(conn,), daemon=True)
            with self._connection_lock:
                if self._production and len(self._connections) >= 4:
                    conn.close()
                    continue
                self._connections.add(conn)
                self._clients.add(thread)
            thread.start()

    def _client(self, conn: socket.socket) -> None:
        client_id=None; connection_id=uuid.uuid4().hex; send_lock=threading.Lock()
        def reply(response:Response)->None:
            frame=encode_frame(response.to_wire())
            with send_lock: conn.sendall(frame)
        try:
            while not self._closed.is_set():
                value=read_frame(conn, timeout=150 if self._production else 3600, production=self._production)
                if value.get("kind")=="request":
                    request=Request.from_wire(value)
                    if client_id is None: client_id=request.client_id
                    if request.client_id != client_id:
                        reply(FairRequestScheduler._response(request,ResponseStatus.REFUSED,"CLIENT_ID_MISMATCH")); continue
                    self._scheduler.submit(request,reply,connection_id=connection_id)
                else: raise ValueError("CLIENT_MESSAGE_INVALID")
        except (OSError,ValueError,TimeoutError): pass
        finally:
            if client_id: self._scheduler.disconnect(client_id,connection_id=connection_id)
            try: conn.close()
            except OSError: pass
            with self._connection_lock:
                self._connections.discard(conn)
                self._clients.discard(threading.current_thread())

    def close(self, timeout:float=5.0)->None:
        if self._closed.is_set(): return
        self._closed.set(); self._server.close(); self._accept_thread.join(timeout)
        try:
            self._scheduler.close(timeout)
        finally:
            with self._connection_lock: connections=list(self._connections)
            for conn in connections:
                try: conn.shutdown(socket.SHUT_RDWR)
                except OSError: pass
                try: conn.close()
                except OSError: pass
            self._remove_endpoint()
