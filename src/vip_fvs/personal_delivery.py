"""Private Personal Local Desktop library operations."""
from __future__ import annotations

import errno
import fcntl
import json
import os
from pathlib import Path
import socket
import stat
import tempfile
import threading
import uuid

from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import build_video_identity, open_video_revision, video_revision_paths
from .personal_library_inventory import InventoryRoot, scan_inventory
from .personal_library_jobs import JobStore, ExecutionObservation
from .personal_library_management import LibraryManagement
from .personal_library_indexing import (
    IndexingCancelled, execute_video_index_job, finish_video_index_job, live_index_execution,
)
from .personal_library_publication import reopen, publish
from .personal_production import prepare_library, production_release


class DeliveryService(LibraryManagement):
    operations = LibraryManagement.operations | {"library_playback"}

    def __init__(self, state, registry, jobs, client, *, allowed, desktop=True):
        self.state = state
        self.allowed = allowed
        self._desktop = desktop
        self.threads = []
        self._active_lock = threading.Lock()
        self._active_live: dict[str, object] = {}
        self.preview_service = None
        super().__init__(registry, jobs, state / "index", (), client=client,
                         enqueue=self.start if desktop else None)
        for item in registry.libraries():
            self.restore(item)

    def restore(self, item):
        path = Path(item.root_path)
        try:
            expected = json.loads((self.state / item.library_id).read_text())
            current = path.lstat()
            if (expected == [str(path), current.st_dev, current.st_ino] and path.is_dir()
                    and path.resolve() == path and (self.allowed is None or self.allowed == path)):
                self._roots[path] = current
                return True
        except (OSError, ValueError):
            pass
        return False

    def desktop(self, operation, arguments):
        if not self._desktop:
            raise ValueError("DESKTOP_REQUIRED")
        if operation in ("library_create", "library_relink"):
            path = Path(arguments["path"])
            if (not path.is_absolute() or path.resolve() != path or not path.is_dir()
                    or path.is_relative_to(self.state) or self.state.is_relative_to(path)
                    or (self.allowed is not None and path != self.allowed)):
                raise ValueError("LIBRARY_SCOPE_DENIED")
            selected = path.lstat()
            self._roots[path] = selected
            result = super().desktop(operation, arguments)
            record = self.state / result["library_id"]
            tmp = self.state / uuid.uuid4().hex
            tmp.write_text(json.dumps([str(path), selected.st_dev, selected.st_ino]))
            os.replace(tmp, record)
            return result
        if "library_id" in arguments:
            item = self.registry.get(arguments["library_id"])
            if not self.restore(item):
                self._roots.pop(Path(item.root_path), None)
                if operation not in ("library_status", "library_cancel"):
                    raise ValueError("LIBRARY_OFFLINE")
        if operation == "library_playback":
            from .personal_library_publication import completed_generation
            from .personal_production import validate_identity
            if set(arguments) != {"library_id", "occurrence_id", "window_fingerprint", "generation"}:
                raise ValueError("INVALID_PLAYBACK_ARGUMENTS")
            manifest, identity = completed_generation(self.index, item.library_id, self.jobs)
            validate_identity(identity)
            if manifest.sha256 != arguments["generation"]:
                raise ValueError("STALE_PLAYBACK_GENERATION")
            root = InventoryRoot.create(Path(item.root_path), item.library_id)
            if not os.path.samestat(root._selected, self._roots[root.path]):
                raise ValueError("LIBRARY_OFFLINE")
            for window in identity.expected_coverage:
                if window["window_fingerprint"] == arguments["window_fingerprint"]:
                    for binding in window["occurrence_bindings"]:
                        if binding["occurrence_id"] == arguments["occurrence_id"]:
                            return resolve_playback(root, binding["occurrence_id"],
                                                    binding["source_revision_id"], window,
                                                    stage=self.state / "stage")
            raise ValueError("PLAYBACK_NOT_FOUND")
        if operation == "library_cancel" and "job_id" in arguments:
            with self._active_lock:
                live = self._active_live.get(arguments["job_id"])
            if live is not None:
                active_req = getattr(getattr(live, "client", None), "active_request_id", None)
                if active_req is not None:
                    live.cancel_request(active_req)
        result = super().desktop(operation, arguments)
        if operation == "library_status":
            job = self.jobs.latest(arguments["library_id"])
            if job and job.error_code:
                result["error_code"] = job.error_code
        return result

    def start(self, item):
        source = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not self.restore(item) or not os.path.samestat(source._selected, self._roots[source.path]):
            raise ValueError("LIBRARY_OFFLINE")
        job = self.jobs.begin_preparation(item.library_id)
        self.threads = [t for t in self.threads if t.is_alive()]
        thread = threading.Thread(target=self.process, args=(source, job))
        self.threads.append(thread)
        thread.start()
        return job

    def process(self, source, job):
        jobs = JobStore(self.state / "jobs")
        key = job.job_id
        try:
            with WriterLock(self.state / "preparation.lock"), tempfile.TemporaryDirectory(dir=self.state) as tmp:
                def cancelled():
                    return jobs.get(key).state != "PREPARING"
                inventory = scan_inventory(source)
                from .personal_library_publication import reuse_current
                if reuse_current(self.index, source, inventory, jobs, job):
                    return
                spec, units = prepare_library(
                    source, inventory, Path(tmp), cancelled,
                    preview_sink=(self.preview_service.make_sink(job.library_id)
                                  if self.preview_service is not None else None),
                )
                if scan_inventory(source, previous=inventory) != inventory:
                    raise ValueError("SOURCE_REVISION_CHANGED")
                identity = build_video_identity(spec)
                paths = video_revision_paths(self.index, identity.video_generation_id, identity.video_revision_id)
                pointer = self.index / job.library_id / "current"
                prior = reopen(self.index, job.library_id).sha256 if pointer.exists() else None
                queued = jobs.finish_preparation(key, job.execution_id, tuple(u.fingerprint for u in units))
                if queued.state != "QUEUED":
                    return
                with live_index_execution(jobs, key, self.state / "owner.sock", production_release()) as live:
                    with self._active_lock:
                        self._active_live[key] = live
                    try:
                        with open_video_revision(paths, identity, create=True) as store:
                            execute_video_index_job(
                                inventory_root=source, inventory=inventory, job_store=jobs,
                                job_id=key, execution_owner=live, video_store=store, units=units,
                                client=live.client, batch_size=1, prior_generation=prior,
                                cancellation_requested=lambda: jobs.get(key).state == "CANCELLING")
                    except IndexingCancelled:
                        if live.client.active_request_id is not None:
                            raise

                        class Terminal:
                            def inspect(self, job_id, execution_id):
                                return ExecutionObservation((job_id, execution_id) == (key, live.execution_id),
                                                            job_id, execution_id, running=False)
                        jobs.complete_cancellation(key, Terminal())
                        return
                    except Exception as exc:
                        from .personal_model_client import PersonalModelExecutionError
                        if (isinstance(exc, PersonalModelExecutionError)
                                and str(exc) == "WORKER_REQUEST_CANCELED"
                                and jobs.get(key).state == "CANCELLING"):
                            class Terminal:
                                def inspect(self, job_id, execution_id):
                                    return ExecutionObservation((job_id, execution_id) == (key, live.execution_id),
                                                                job_id, execution_id, running=False)
                            jobs.complete_cancellation(key, Terminal())
                            return
                        raise
                    finally:
                        with self._active_lock:
                            self._active_live.pop(key, None)
                    finish_video_index_job(paths, identity, source, inventory, jobs, key, live)
                publish(self.index, source, inventory, jobs, key, identity, expected_current=prior)
        except Exception as exc:
            if jobs.get(key).state == "PREPARING":
                code = str(exc)
                if code not in {"STAGING_EXHAUSTED", "SAMPLE_LIMIT_EXCEEDED", "UNSUPPORTED_STREAM_TIMING",
                                "SOURCE_REVISION_CHANGED", "CONCURRENT_WRITER", "DECODE_FAILED",
                                "DECODE_TIMEOUT", "INVALID_SOURCE_INVENTORY", "UNVERIFIED_NATIVE_TIMING"}:
                    code = "PREPARATION_FAILED"
                jobs.transition(key, "FAILED", error_code=code)
            else:
                import logging
                logging.error("Library operation ended in %s (%s)", jobs.get(key).state, type(exc).__name__)
        finally:
            jobs.close()


def resolve_playback(root, occurrence, revision, window, *, stage: Path | None = None):
    import subprocess
    from .personal_production import (
        _assert_source_stable, _open_pinned_source, _stage_verified_copy, stream_timing,
    )
    rel = window.get("relative_path")
    if not isinstance(rel, str) or not rel:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    rel_path = Path(rel)
    if rel_path.is_absolute() or ".." in rel_path.parts:
        raise ValueError("STALE_PLAYBACK_SOURCE")
    path = root.path / rel_path
    fd, before = _open_pinned_source(path)
    copy_dir = None
    try:
        probe_target = path
        if stage is not None:
            expected_sha256 = window.get("source_sha256")
            if not isinstance(expected_sha256, str) or not expected_sha256:
                raise ValueError("STALE_PLAYBACK_SOURCE")
            copy_dir, copy_path = _stage_verified_copy(fd, stage, expected_sha256)
            staged_stat = os.lstat(copy_path)
            if not stat.S_ISREG(staged_stat.st_mode) or staged_stat.st_nlink != 1:
                raise ValueError("INVALID_STAGING_FILE")
            probe_target = copy_path
        raw = subprocess.check_output([os.environ["VIP_FFPROBE"], "-v", "error",
            "-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
            "-select_streams", "V:0", "-show_entries", "stream=index,time_base,start_pts,duration_ts",
            "-of", "json", str(probe_target)], timeout=15)
        stream, = json.loads(raw)["streams"]
        tb, start, end = stream_timing(stream)
        if (stream["index"] != window["stream_index"] or not start <= window["start_pts"] < end
                or (tb.numerator, tb.denominator) != (window["timebase_num"], window["timebase_den"])):
            raise ValueError("PLAYBACK_TIMING_MISMATCH")
        _assert_source_stable(fd, before)
        return dict(status="OK", source_path=str(path), relative_pts=window["start_pts"] - start,
                    timebase_num=tb.numerator, timebase_den=tb.denominator)
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


from contextlib import contextmanager


@contextmanager
def attached(state):
    with WriterLock.blocking_exclusive(state / "startup.lock"):
        lease = state / "attachments"
        lease.touch(mode=0o600, exist_ok=True)
        reader = WriterLock.existing_shared(lease)
        reader.__enter__()
    try:
        yield
    finally:
        reader.__exit__(None, None, None)


def close_if_idle(state, close):
    with WriterLock.blocking_exclusive(state / "startup.lock"):
        try:
            with WriterLock(state / "attachments"):
                return close() is not False
        except RuntimeError as error:
            if str(error) != "CONCURRENT_WRITER":
                raise
            return False


def _probe_unix_socket(sock_path: Path, timeout: float = 1.0) -> bool:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(str(sock_path))
        return True
    except (FileNotFoundError, ConnectionRefusedError):
        return False
    finally:
        sock.close()


def ensure_owner(state, spawn, healthy, *, mps_lock_path: Path | None = None):
    with WriterLock.blocking_exclusive(state / "startup.lock"):
        sock_path = state / "owner.sock"
        if os.path.lexists(sock_path):
            info = os.lstat(sock_path)
            if (stat.S_ISLNK(info.st_mode) or not stat.S_ISSOCK(info.st_mode)
                    or info.st_uid != os.getuid()):
                raise RuntimeError("OWNER_SOCKET_INVALID")
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.settimeout(1.0)
            try:
                sock.connect(str(sock_path))
            except ConnectionRefusedError:
                from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
                lock_path = Path(mps_lock_path) if mps_lock_path is not None else resolve_trusted_global_mps_lock_path()
                flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                try:
                    lock_fd = os.open(lock_path, flags)
                except FileNotFoundError:
                    lock_fd = None
                except OSError as exc:
                    if exc.errno == errno.ELOOP:
                        raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID") from exc
                    raise
                if lock_fd is not None:
                    try:
                        lock_info = os.fstat(lock_fd)
                        if not stat.S_ISREG(lock_info.st_mode) or lock_info.st_uid != os.getuid():
                            raise RuntimeError("OWNER_ORPHAN_LOCK_INVALID")
                        try:
                            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        except BlockingIOError as exc:
                            raise RuntimeError("OWNER_ORPHAN_LOCK_BUSY") from exc
                        fcntl.flock(lock_fd, fcntl.LOCK_UN)
                    finally:
                        os.close(lock_fd)
                os.unlink(sock_path)
                spawn()
            except OSError as exc:
                raise RuntimeError("OWNER_UNAVAILABLE") from exc
            finally:
                sock.close()
        else:
            spawn()
        if not healthy():
            raise RuntimeError("OWNER_UNAVAILABLE")


def run_owner(state, config):
    import time
    from .personal_model_controller import PersonalModelController
    from .personal_model_guardian import WorkerGuardian
    from .personal_production import production_worker

    from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
    guardian = WorkerGuardian(resolve_trusted_global_mps_lock_path(), production_worker, (config,),
                              startup_timeout=120, max_rss_bytes=6 * 1024**3)
    try:
        controller = PersonalModelController(state / "owner.sock", guardian, production_release())
        def shutdown():
            with controller._connection_lock:
                if controller._connections:
                    return False
            scheduler = controller._scheduler
            with scheduler._condition:
                if scheduler._active or scheduler._requests:
                    return False
            controller.close()
            guardian.close()
            return True
        try:
            while True:
                time.sleep(3)
                if close_if_idle(state, shutdown):
                    return
        finally:
            controller.close()
    finally:
        guardian.close()


def _open_owner_log(path: Path):
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise RuntimeError("OWNER_LOG_INVALID")
    return os.fdopen(fd, "ab")


class DeliveryWindowReferenceVerifier:
    """Verify window references against current sealed generations (UIR-R02)."""

    def __init__(self, service: DeliveryService) -> None:
        self._service = service

    def verify(self, candidate) -> object:
        from .collections import VerifiedWindowReference
        from .personal_library_publication import completed_generation
        from .personal_production import validate_identity

        hit_key = candidate.hit_key
        library_id = hit_key.get("library_id")
        if not isinstance(library_id, str) or not library_id:
            raise ValueError("INVALID_LIBRARY_ID")
        item = self._service.registry.get(library_id)
        if not self._service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity = completed_generation(self._service.index, library_id, self._service.jobs)
        validate_identity(identity)
        target_fp = hit_key.get("window_fingerprint")
        target_occ = hit_key.get("occurrence_id")
        target_rev = hit_key.get("source_revision_id")
        for window in identity.expected_coverage:
            if window["window_fingerprint"] == target_fp:
                for binding in window["occurrence_bindings"]:
                    if binding["occurrence_id"] == target_occ:
                        if target_rev is not None and binding["source_revision_id"] != target_rev:
                            raise ValueError("SOURCE_REVISION_DRIFT")
                        return VerifiedWindowReference(
                            hit_key=candidate.hit_key,
                            original_query=candidate.original_query,
                            original_rank=candidate.original_rank,
                            score=candidate.score,
                            evidence_class=candidate.evidence_class,
                        )
        raise ValueError("WINDOW_REFERENCE_NOT_FOUND")


class PersonalCollectionWorkspace:
    """Collection workspace resolving seek requests across sealed generations (UIR-R02)."""

    def __init__(self, store, service: DeliveryService, verifier: DeliveryWindowReferenceVerifier) -> None:
        self.store = store
        self._service = service
        self._verifier = verifier

    def collection_seek_request(self, selection_id: str, collection_id: str | None = None) -> dict:
        from .personal_library_publication import completed_generation
        from .personal_production import validate_identity

        target = None
        collections = ([self.store.get(collection_id)] if collection_id is not None
                       else self.store.list_collections())
        for col in collections:
            for ref in self.store.list_window_references(col.collection_id):
                if ref.selection_id == selection_id:
                    target = ref
                    break
            if target is not None:
                break
        if target is None:
            raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
        hit_key = target.hit_key
        library_id = hit_key.get("library_id")
        if not isinstance(library_id, str) or not library_id:
            raise ValueError("STALE_PLAYBACK_SOURCE")
        item = self._service.registry.get(library_id)
        if not self._service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity = completed_generation(self._service.index, library_id, self._service.jobs)
        validate_identity(identity)
        target_fp = hit_key.get("window_fingerprint")
        target_occ = hit_key.get("occurrence_id")
        target_rev = hit_key.get("source_revision_id")
        for window in identity.expected_coverage:
            if window["window_fingerprint"] == target_fp:
                for binding in window["occurrence_bindings"]:
                    if binding["occurrence_id"] == target_occ:
                        if target_rev is not None and binding["source_revision_id"] != target_rev:
                            raise ValueError("SOURCE_REVISION_DRIFT")
                        root = InventoryRoot.create(Path(item.root_path), item.library_id)
                        if not os.path.samestat(root._selected, self._service._roots[root.path]):
                            raise ValueError("LIBRARY_OFFLINE")
                        playback = resolve_playback(
                            root, binding["occurrence_id"],
                            binding["source_revision_id"], window,
                            stage=self._service.state / "stage",
                        )
                        playback["generation"] = manifest.sha256
                        playback["original_hit_key"] = dict(hit_key)
                        return playback
        raise ValueError("STALE_PLAYBACK_SOURCE")


def reconcile_interrupted_execution(
    state: Path,
    library_id: str,
    job_id: str,
    execution_id: str,
    *,
    owner_healthy_fn=None,
) -> object:
    """Reconcile an interrupted job while holding preparation.lock continuously."""
    with WriterLock(state / "preparation.lock"):
        jobs = JobStore(state / "jobs")
        try:
            job = jobs.get(job_id)
            if job.library_id != library_id or job.execution_id != execution_id:
                raise ValueError("EXECUTION_IDENTITY_MISMATCH")
            if owner_healthy_fn is not None and owner_healthy_fn():
                observation = ExecutionObservation(
                    matched=True, job_id=job_id, execution_id=execution_id, running=True
                )
                return jobs.reconcile_interrupted(job_id, observation)
            observation = ExecutionObservation(
                matched=True, job_id=job_id, execution_id=execution_id, running=False
            )
            return jobs.reconcile_interrupted(job_id, observation)
        finally:
            jobs.close()


def run_surface(mode, state, config, allowed):
    import asyncio
    import subprocess
    import sys
    import time
    from .personal_model_client import PersonalModelExecutionClient
    from .personal_model_ipc import Operation
    from .personal_library_registry import PersonalLibraryRegistry

    def launch():
        with _open_owner_log(state / "owner.log") as log:
            process = subprocess.Popen([sys.executable, "-P", "-B", "-m", "vip_fvs.personal_delivery", "owner"],
                                       cwd=state, stdin=subprocess.DEVNULL, stdout=log,
                                       stderr=log, start_new_session=True)
        until = time.monotonic() + 130
        while True:
            if _probe_unix_socket(state / "owner.sock", timeout=1.0):
                return
            if process.poll() is not None or time.monotonic() >= until:
                raise RuntimeError("OWNER_START_FAILED")
            time.sleep(.05)

    with attached(state):
        with WriterLock.blocking_exclusive(state / "init.lock"):
            registry = PersonalLibraryRegistry(state / "registry")
            jobs = JobStore(state / "jobs")
            (state / "index").mkdir(exist_ok=True, mode=0o700)
        client = PersonalModelExecutionClient(state / "owner.sock", production_release(),
                                              client_id=mode + "-" + uuid.uuid4().hex)
        try:
            ensure_owner(state, launch, lambda: client._exchange(Operation.HEALTH, (), timeout=5))
            service = DeliveryService(state, registry, jobs, client, allowed=allowed, desktop=mode=="desktop")
            if mode == "desktop":
                from .bridge import BridgeServer, run_stdio
                from .collections import CollectionStore
                from .personal_preview_adapter import PersonalPreviewService
                preview_service = PersonalPreviewService(state)
                service.preview_service = preview_service
                verifier = DeliveryWindowReferenceVerifier(service)
                collection_store = CollectionStore(
                    state / "collections.sqlite3",
                    window_reference_verifier=verifier,
                )
                workspace = PersonalCollectionWorkspace(collection_store, service, verifier)
                server = BridgeServer(
                    object(),
                    library_management=service,
                    personal_workspace=workspace,
                    personal_preview_service=preview_service,
                )
                try:
                    run_stdio(server)
                finally:
                    server.close()
                    collection_store.close()
                    for thread in service.threads:
                        thread.join()
            elif mode == "mcp":
                from .mcp_server import _make_server, _serve
                def dynamic(operation):
                    def invoke(**args):
                        from .personal_library_registry import PersonalLibraryRegistry
                        db = PersonalLibraryRegistry(state / "registry")
                        store = JobStore(state / "jobs")
                        try:
                            view = DeliveryService(state, db, store, client, allowed=allowed, desktop=False)
                            ids = [item.library_id for item in db.libraries() if view.restore(item)]
                            return view.mcp_handlers(ids)[operation](**args)
                        finally:
                            store.close()
                            db.close()
                    return invoke
                handlers = {op: dynamic(op) for op in service.mcp_handlers([])}
                asyncio.run(_serve(_make_server(handlers)))
        finally:
            client.close()
            jobs.close()
            registry.close()


def main():
    import sys
    from .personal_production import ProductionConfig
    from .eg2_candidate_identity import _PINNED_MODEL
    os.umask(0o077)
    mode, = sys.argv[1:]
    if mode not in {"desktop", "mcp", "owner"} or "VIP_CP05_FIXTURE" in os.environ:
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    workspace = Path(os.environ["VIP_WORKSPACE"])
    release = Path(os.environ["VIP_RUNTIME_RELEASE_PATH"])
    if (not workspace.is_absolute() or workspace.resolve() != workspace
            or workspace.stat().st_uid != os.getuid() or workspace.stat().st_mode & 0o077
            or release.parent != workspace / "runtime/releases"
            or release != (workspace / "runtime/current").resolve()
            or not Path(__file__).resolve().is_relative_to(release / "application")
            or (workspace / ".generated-only").exists()):
        raise ValueError("PRIVATE_RELEASE_REQUIRED")
    settings = json.loads((workspace / "config/runtime.json").read_text())
    model, = settings["models"]
    if model["revision"] != _PINNED_MODEL["model_revision"]:
        raise ValueError("MODEL_REVISION_MISMATCH")
    config = ProductionConfig(settings["authority"], Path(model["path"]))
    allowed = Path(settings["allowed_root"]) if settings["allowed_root"] else None
    state = workspace / "personal"
    state.mkdir(mode=0o700, exist_ok=True)
    if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError("PRIVATE_STATE_REQUIRED")
    if mode == "owner":
        run_owner(state, config)
    else:
        run_surface(mode, state, config, allowed)


if __name__ == "__main__":
    main()
