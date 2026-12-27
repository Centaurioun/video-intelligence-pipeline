"""Private Personal Local Desktop library operations."""
from __future__ import annotations

import errno
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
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
from .personal_library_publication import current_record_token, reopen, publish
from .personal_model_client import PersonalModelExecutionError
from .personal_production import prepare_library, production_release


def _is_synthetic_identity(identity: object) -> bool:
    generation = getattr(identity, "generation", None)
    return isinstance(generation, dict) and generation.get("qualification_mode") == "SYNTHETIC"


def _bounded_job_error_code(exc: Exception, default: str) -> str:
    raw = getattr(exc, "code", None)
    if not isinstance(raw, str) or not raw:
        raw = str(exc)
    code = raw.partition(":")[0].strip()
    if re.fullmatch(r"[A-Z][A-Z0-9_]{1,63}", code) is not None:
        return code
    return default


class DeliveryService(LibraryManagement):
    operations = LibraryManagement.operations | {"library_playback"}

    def __init__(self, state, registry, jobs, client, *, allowed, desktop=True):
        self.state = state
        self.allowed = allowed
        self._desktop = desktop
        self.threads = []
        self._active_lock = threading.Lock()
        self._active_live: dict[str, object] = {}
        self._job_errors: dict[str, str] = {}
        self.preview_service = None
        super().__init__(registry, jobs, state / "index", (), client=client,
                         enqueue=self.start if desktop else None,
                         reconcile=self.reconcile_interrupted_execution)
        for item in registry.libraries():
            self.restore(item)

    def _job_error_path(self, job_id: str) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", job_id)
        return self.state / f"job-error-{safe}.json"

    def _record_job_error(self, job_id: str, code: str) -> None:
        with self._active_lock:
            self._job_errors[job_id] = code
        if self.state.is_dir():
            target = self._job_error_path(job_id)
            fd, tmp_name = tempfile.mkstemp(dir=self.state, prefix=".tmp-job-err-")
            try:
                os.fchmod(fd, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump({"job_id": job_id, "error_code": code}, handle)
                os.replace(tmp_name, target)
            except OSError:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass

    def _read_job_error(self, job_id: str) -> str | None:
        with self._active_lock:
            cached = self._job_errors.get(job_id)
        if cached is not None:
            return cached
        path = self._job_error_path(job_id)
        if not os.path.lexists(path) or path.is_symlink():
            return None
        try:
            from .source_adapter import _read_regular_file_bytes
            data = json.loads(_read_regular_file_bytes(
                path, allowed_root=self.state, max_bytes=1024, code_prefix="JOB_ERROR_RECORD",
            ))
            if (isinstance(data, dict) and data.get("job_id") == job_id
                    and isinstance(data.get("error_code"), str)
                    and re.fullmatch(r"[A-Z][A-Z0-9_]{1,63}", data["error_code"])):
                with self._active_lock:
                    self._job_errors[job_id] = data["error_code"]
                return data["error_code"]
        except (OSError, ValueError):
            return None
        return None

    def reconcile_interrupted_execution(self, library_id: str, job_id: str, execution_id: str) -> object:
        def _owner_healthy() -> bool:
            with self._active_lock:
                live = self._active_live.get(job_id)
            return bool(
                live is not None
                and getattr(live, "active", False)
                and getattr(live, "execution_id", None) == execution_id
                and getattr(live, "library_id", None) == library_id
            )

        return reconcile_interrupted_execution(
            self.state,
            library_id,
            job_id,
            execution_id,
            owner_healthy_fn=_owner_healthy,
            jobs=self.jobs,
        )

    def restore(self, item):
        path = Path(item.root_path)
        # Scope is checked before reading the persisted binding or touching
        # the root. Startup restoration also visits registry entries.
        if self.allowed is not None and path != self.allowed:
            return False
        try:
            from .source_adapter import _read_regular_file_bytes
            expected = json.loads(_read_regular_file_bytes(
                self.state / item.library_id, allowed_root=self.state, max_bytes=4096,
                code_prefix="LIBRARY_BINDING",
            ))
            if (type(expected) is not list or len(expected) != 3
                    or type(expected[0]) is not str or type(expected[1]) is not int
                    or type(expected[2]) is not int):
                raise ValueError("LIBRARY_BINDING_INVALID")
            current = path.lstat()
            if (expected == [str(path), current.st_dev, current.st_ino] and path.is_dir()
                    and path.resolve() == path):
                self._roots[path] = current
                return True
        except (OSError, ValueError):
            pass
        self._roots.pop(path, None)
        return False

    def desktop(self, operation, arguments):
        if not self._desktop:
            raise ValueError("DESKTOP_REQUIRED")
        if self.allowed is not None:
            self.validate_arguments(operation, arguments, values=True)
        # Check the target library before create/relink can modify registry
        # metadata or the persisted root binding. The supplied new path alone
        # does not authorize changing an existing library.
        if "library_id" in arguments and self.allowed is not None:
            try:
                target = self.registry.get(arguments["library_id"])
            except KeyError:
                raise ValueError("LIBRARY_SCOPE_DENIED") from None
            if Path(target.root_path) != self.allowed:
                raise ValueError("LIBRARY_SCOPE_DENIED")
        if operation == "library_list" and self.allowed is not None:
            return dict(status="OK", libraries=[
                dict(library_id=item.library_id, name=item.name)
                for item in self.registry.libraries() if Path(item.root_path) == self.allowed
            ])
        if operation in ("library_create", "library_relink"):
            if self.allowed is not None and arguments["path"] != str(self.allowed):
                raise ValueError("LIBRARY_SCOPE_DENIED")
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
                if operation not in ("library_status", "library_cancel", "library_reconcile"):
                    raise ValueError("LIBRARY_OFFLINE")
        if operation == "library_playback":
            from .personal_library_publication import completed_generation_with_inventory
            from .personal_production import validate_identity
            if set(arguments) != {"library_id", "occurrence_id", "window_fingerprint", "generation"}:
                raise ValueError("INVALID_PLAYBACK_ARGUMENTS")
            manifest, identity, snapshot = completed_generation_with_inventory(
                self.index, item.library_id, self.jobs
            )
            if not _is_synthetic_identity(identity):
                validate_identity(identity)
            if manifest.sha256 != arguments["generation"]:
                raise ValueError("STALE_PLAYBACK_GENERATION")
            root = InventoryRoot.create(Path(item.root_path), item.library_id)
            if not os.path.samestat(root._selected, self._roots[root.path]):
                raise ValueError("LIBRARY_OFFLINE")
            entries_by_key = {
                (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
            }
            stage_dir = self.state / "stage"
            stage_dir.mkdir(exist_ok=True, mode=0o700)
            for window in identity.expected_coverage:
                if window["window_fingerprint"] == arguments["window_fingerprint"]:
                    for binding in window["occurrence_bindings"]:
                        if binding["occurrence_id"] == arguments["occurrence_id"]:
                            enriched = dict(window)
                            entry = entries_by_key.get(
                                (binding["occurrence_id"], binding["source_revision_id"])
                            )
                            if not enriched.get("relative_path"):
                                if entry is None:
                                    raise ValueError("STALE_PLAYBACK_SOURCE")
                                enriched["relative_path"] = entry.relative_path
                            if not enriched.get("source_sha256"):
                                if entry is None:
                                    raise ValueError("STALE_PLAYBACK_SOURCE")
                                enriched["source_sha256"] = entry.sha256
                            return resolve_playback(
                                root,
                                binding["occurrence_id"],
                                binding["source_revision_id"],
                                enriched,
                                stage=stage_dir,
                            )
            raise ValueError("PLAYBACK_NOT_FOUND")
        if operation == "library_retry":
            self.validate_arguments(operation, arguments, values=True)
            job = self.jobs.latest(arguments["library_id"])
            if (job and job.job_id == arguments["job_id"] and job.state == "COMPLETE"
                    and self._read_job_error(job.job_id) is not None):
                if not self._available(Path(item.root_path)) or self.enqueue is None:
                    raise ValueError("LIBRARY_INDEX_UNAVAILABLE")
                self.jobs.require_resolved(item.library_id)
                new_job = self.enqueue(item)
                if new_job.library_id != item.library_id:
                    raise ValueError("LIBRARY_JOB_MISMATCH")
                return dict(status="OK", job_id=new_job.job_id, state=new_job.state)
        result = super().desktop(operation, arguments)
        if operation == "library_cancel" and "job_id" in arguments:
            with self._active_lock:
                live = self._active_live.get(arguments["job_id"])
            if live is not None and getattr(live, "library_id", None) == arguments.get("library_id"):
                active_req = getattr(getattr(live, "client", None), "active_request_id", None)
                if active_req is not None:
                    try:
                        live.cancel_request(active_req)
                    except PersonalModelExecutionError as exc:
                        if exc.code != "CLIENT_CLOSED":
                            raise
        if operation == "library_status":
            job = self.jobs.latest(arguments["library_id"])
            if job:
                if job.error_code:
                    result["error_code"] = job.error_code
                else:
                    recorded_error = self._read_job_error(job.job_id)
                    if recorded_error is not None:
                        result["state"] = "FAILED"
                        result["error_code"] = recorded_error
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
                expected_current = current_record_token(self.index, job.library_id)
                prior = (
                    reopen(self.index, job.library_id, expected_current).sha256
                    if expected_current is not None
                    else None
                )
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
                        finish_video_index_job(paths, identity, source, inventory, jobs, key, live)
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
                                and getattr(exc, "code", str(exc)) in {"CANCELED", "WORKER_REQUEST_CANCELED"}
                                and jobs.get(key).state == "CANCELLING"):
                            class Terminal:
                                def inspect(self, job_id, execution_id):
                                    return ExecutionObservation((job_id, execution_id) == (key, live.execution_id),
                                                                job_id, execution_id, running=False)
                            jobs.complete_cancellation(key, Terminal())
                            return
                        current_job = jobs.get(key)
                        if current_job.state in {"RUNNING", "CANCELLING"}:
                            jobs.transition(
                                key,
                                "FAILED",
                                error_code=_bounded_job_error_code(exc, "INDEXING_FAILED"),
                            )
                        raise
                    finally:
                        with self._active_lock:
                            self._active_live.pop(key, None)
                try:
                    publish(self.index, source, inventory, jobs, key, identity, expected_current=expected_current)
                except Exception as exc:
                    code = _bounded_job_error_code(exc, "PUBLICATION_FAILED")
                    current_job = jobs.get(key)
                    if current_job.state == "COMPLETE":
                        self._record_job_error(key, code)
                    elif current_job.state in {"PREPARING", "RUNNING", "CANCELLING"}:
                        jobs.transition(key, "FAILED", error_code=code)
                    raise
        except Exception as exc:
            current_job = jobs.get(key)
            if current_job.state == "PREPARING":
                code = str(exc)
                if code not in {"STAGING_EXHAUSTED", "SAMPLE_LIMIT_EXCEEDED", "UNSUPPORTED_STREAM_TIMING",
                                "SOURCE_REVISION_CHANGED", "CONCURRENT_WRITER", "DECODE_FAILED",
                                "DECODE_TIMEOUT", "INVALID_SOURCE_INVENTORY", "UNVERIFIED_NATIVE_TIMING"}:
                    code = "PREPARATION_FAILED"
                jobs.transition(key, "FAILED", error_code=code)
            elif current_job.state in {"RUNNING", "CANCELLING"}:
                jobs.transition(
                    key,
                    "FAILED",
                    error_code=_bounded_job_error_code(exc, "INDEXING_FAILED"),
                )
            elif current_job.state == "COMPLETE" and self._read_job_error(key) is None:
                self._record_job_error(
                    key,
                    _bounded_job_error_code(exc, "PUBLICATION_FAILED"),
                )
            else:
                import logging
                logging.error("Library operation ended in %s (%s)", current_job.state, type(exc).__name__)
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
        ffprobe = os.environ.get("VIP_FFPROBE") or shutil.which("ffprobe")
        if not ffprobe:
            raise ValueError("FFPROBE_UNAVAILABLE")
        raw = subprocess.check_output([ffprobe, "-v", "error",
            "-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts",
            "-select_streams", "V:0", "-show_entries", "stream=index,time_base,start_pts,duration_ts",
            "-of", "json", str(probe_target)], timeout=15)
        stream, = json.loads(raw)["streams"]
        tb, start, end = stream_timing(stream)
        if (stream["index"] != window["stream_index"] or not start <= window["start_pts"] < end
                or (tb.numerator, tb.denominator) != (window["timebase_num"], window["timebase_den"])):
            raise ValueError("PLAYBACK_TIMING_MISMATCH")
        _assert_source_stable(fd, before)
        return dict(status="OK", source_path=str(path),
                    source_pts=window["start_pts"], stream_start_pts=start,
                    relative_pts=window["start_pts"] - start,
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


def _resolve_personal_library_id(service: DeliveryService, hit_key: object) -> str | None:
    """Resolve library_id from a canonical HitKey or legacy dict hit_key."""
    from .media_presentation_contracts import HitKey

    if isinstance(hit_key, dict):
        library_id = hit_key.get("library_id")
        return library_id if isinstance(library_id, str) and library_id else None
    if isinstance(hit_key, HitKey):
        if hit_key.query_id.startswith("personal:"):
            lid = hit_key.query_id[len("personal:"):]
            if lid:
                return lid
        list_fn = getattr(service.registry, "libraries", None) or getattr(service.registry, "list", None)
        if callable(list_fn):
            from .personal_library_publication import completed_generation
            for item in list_fn():
                try:
                    manifest, _identity = completed_generation(service.index, item.library_id, service.jobs)
                except Exception:
                    continue
                if manifest.sha256 == hit_key.generation_id or manifest.sha256 == hit_key.snapshot_sha256:
                    return item.library_id
    return None


class DeliveryWindowReferenceVerifier:
    """Verify window references against current sealed generations (UIR-R02)."""

    def __init__(self, service: DeliveryService) -> None:
        self._service = service

    def verify(self, candidate) -> object:
        from .collections import VerifiedWindowReference
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import completed_generation
        from .personal_production import validate_identity

        hit_key = candidate.hit_key
        library_id = _resolve_personal_library_id(self._service, hit_key)
        if not isinstance(library_id, str) or not library_id:
            raise ValueError("INVALID_LIBRARY_ID")
        try:
            item = self._service.registry.get(library_id)
        except KeyError as exc:
            raise ValueError("LIBRARY_NOT_FOUND") from exc
        if not self._service.restore(item):
            raise ValueError("LIBRARY_OFFLINE")
        manifest, identity = completed_generation(self._service.index, library_id, self._service.jobs)
        if not _is_synthetic_identity(identity):
            validate_identity(identity)
        if isinstance(hit_key, HitKey):
            target_fp = hit_key.window_fingerprint
            target_occ = hit_key.occurrence_id
            target_rev = hit_key.source_revision_id
        elif isinstance(hit_key, dict):
            target_fp = hit_key.get("window_fingerprint")
            target_occ = hit_key.get("occurrence_id")
            target_rev = hit_key.get("source_revision_id")
        else:
            raise ValueError("INVALID_HIT_KEY")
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

    def __init__(
        self,
        store,
        service: DeliveryService,
        verifier: DeliveryWindowReferenceVerifier,
        *,
        owns_store: bool = True,
    ) -> None:
        self.store = store
        self.collections = store
        self._service = service
        self._verifier = verifier
        self._owns_store = bool(owns_store)
        self._closed = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._owns_store:
            self.store.close()

    def _catalog_context(self):
        """Project only sealed generations of libraries admitted to this desktop."""
        from types import SimpleNamespace
        from .personal_library_publication import completed_generation_with_inventory

        entries = []
        generations = []
        for library in self._service.registry.libraries():
            # Never open another library's publication through a scoped surface.
            if self._service.allowed is not None and Path(library.root_path) != self._service.allowed:
                continue
            if not self._service.restore(library):
                raise ValueError("LIBRARY_OFFLINE")
            try:
                manifest, identity, inventory = completed_generation_with_inventory(
                    self._service.index, library.library_id, self._service.jobs
                )
            except FileNotFoundError:
                if os.path.lexists(self._service.index / library.library_id / "current"):
                    raise ValueError("LIBRARY_GENERATION_INVALID")
                continue
            generations.append((library.library_id, manifest.sha256))
            streams = {}
            for window in identity.expected_coverage:
                for binding in window["occurrence_bindings"]:
                    streams.setdefault((binding["occurrence_id"], binding["source_revision_id"]), set()).add(
                        window["stream_index"]
                    )
            included = set(manifest.included_occurrence_ids)
            for entry in inventory.entries:
                candidates = streams.get((entry.occurrence_id, entry.source_revision_id), set())
                stream = next(iter(candidates)) if len(candidates) == 1 else None
                entries.append(SimpleNamespace(
                    occurrence_id=entry.occurrence_id, revision_id=entry.source_revision_id,
                    source_sha256=entry.sha256, selected_stream_index=stream,
                    occurrence_identity_state="VERIFIED" if stream is not None else "UNKNOWN",
                    display_name=Path(entry.relative_path).name,
                    indexed=entry.occurrence_id in included,
                ))
        digest = hashlib.sha256(json.dumps(
            sorted(generations), separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        return SimpleNamespace(manifest=SimpleNamespace(entries=tuple(entries), manifest_digest=digest))

    @staticmethod
    def _catalog_metadata(_context, entry):
        if entry.selected_stream_index is None:
            return None
        return dict(match_state="MATCHED", occurrence_id=entry.occurrence_id,
                    revision_id=entry.revision_id, source_sha256=entry.source_sha256,
                    stream_index=entry.selected_stream_index,
                    index_state="INDEXED" if entry.indexed else "UNINDEXED")

    def media_catalog(self, *, filter, limit, offset):
        from .media_catalog_projection import project_media_catalog, validate_catalog_arguments
        validate_catalog_arguments(filter, limit, offset)
        return project_media_catalog(self._catalog_context(), metadata_lookup=self._catalog_metadata,
                                     preview_summary=lambda _context: {},
                                     filter=filter, limit=limit, offset=offset)

    def media_catalog_summary(self):
        from .media_catalog_projection import summarize_media_catalog
        return summarize_media_catalog(self._catalog_context(), metadata_lookup=self._catalog_metadata,
                                       preview_summary=lambda _context: {})

    @staticmethod
    def _window_reference_record(reference: object) -> dict:
        return {
            "selection_id": reference.selection_id,
            "collection_id": reference.collection_id,
            "hit_key": reference.hit_key.to_dict(),
            "original_query": reference.original_query,
            "original_rank": reference.original_rank,
            "score": reference.score,
            "evidence_class": reference.evidence_class,
            "created_at": reference.created_at,
        }

    def collections_page(self, *, limit: int = 50, offset: int = 0) -> dict:
        return {
            "status": "OK",
            "collections": [
                c.__dict__ for c in self.store.list_collections(limit=limit, offset=offset)
            ],
        }

    def collection_detail(self, collection_id: str) -> dict:
        col = self.store.get(collection_id)
        return {"status": "OK", "collection": col.__dict__, "selections": []}

    def add_window_reference(self, collection_id: str, hit: object) -> dict:
        from .collections import _EVIDENCE_CLASSES, MAX_WINDOW_QUERY_CHARS, WindowReferenceCandidate
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        if isinstance(hit, WindowReferenceCandidate):
            candidate = hit
        elif isinstance(hit, dict):
            required = {
                "library_id", "generation", "occurrence_id", "window_fingerprint",
                "score", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
            }
            if not required.issubset(hit):
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            library_id = hit["library_id"]
            generation = hit["generation"]
            occurrence_id = hit["occurrence_id"]
            window_fingerprint = hit["window_fingerprint"]
            if (type(library_id) is not str or not library_id
                    or type(generation) is not str or not generation
                    or type(occurrence_id) is not str or not occurrence_id
                    or type(window_fingerprint) is not str or not window_fingerprint):
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            for k in ("start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"):
                if type(hit[k]) is not int:
                    raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            if (hit["timebase_num"] <= 0
                    or hit["timebase_den"] <= 0
                    or math.gcd(hit["timebase_num"], hit["timebase_den"]) != 1
                    or hit["end_pts_exclusive"] <= hit["start_pts"]):
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            score_raw = hit["score"]
            if type(score_raw) not in (int, float) or not math.isfinite(score_raw):
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            try:
                item = self._service.registry.get(library_id)
            except KeyError as exc:
                raise ValueError("LIBRARY_NOT_FOUND") from exc
            if not self._service.restore(item):
                raise ValueError("LIBRARY_OFFLINE")
            manifest, identity, snapshot = completed_generation_with_inventory(
                self._service.index, library_id, self._service.jobs
            )
            if not _is_synthetic_identity(identity):
                validate_identity(identity)
            if manifest.sha256 != generation:
                raise ValueError("STALE_GENERATION")
            entries_by_key = {
                (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
            }
            matched = None
            for row_idx, window in enumerate(identity.expected_coverage):
                if window["window_fingerprint"] != window_fingerprint:
                    continue
                for binding in window["occurrence_bindings"]:
                    if binding["occurrence_id"] == occurrence_id:
                        matched = (row_idx, window, binding)
                        break
                if matched is not None:
                    break
            if matched is None:
                raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
            row_idx, window, binding = matched
            if (int(hit["start_pts"]) != int(window["start_pts"])
                    or int(hit["end_pts_exclusive"]) != int(window["end_pts_exclusive"])
                    or int(hit["timebase_num"]) != int(window["timebase_num"])
                    or int(hit["timebase_den"]) != int(window["timebase_den"])):
                raise ValueError("WINDOW_TIMING_MISMATCH")
            entry = entries_by_key.get(
                (binding["occurrence_id"], binding["source_revision_id"])
            )
            if entry is None:
                raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
            raw_query = hit.get("query")
            if type(raw_query) is not str or not raw_query.strip() or "\x00" in raw_query:
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            original_query = raw_query.strip()
            if len(original_query) > MAX_WINDOW_QUERY_CHARS:
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            rank_raw = hit.get("rank")
            if type(rank_raw) is not int or not 1 <= rank_raw <= (1 << 63) - 1:
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            evidence_class = hit.get("evidence_class")
            if type(evidence_class) is not str or evidence_class not in _EVIDENCE_CLASSES:
                raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
            query_sha256 = hashlib.sha256(original_query.encode("utf-8")).hexdigest()
            hit_key = HitKey(
                query_id=f"personal:{library_id}",
                query_sha256=query_sha256,
                snapshot_sha256=manifest.sha256,
                compatibility_sha256=identity.video_generation_id,
                generation_id=manifest.sha256,
                revision_id=identity.video_revision_id,
                row_id=int(row_idx),
                expected_ordinal=int(window.get("expected_ordinal", row_idx)),
                window_fingerprint=window["window_fingerprint"],
                occurrence_id=binding["occurrence_id"],
                source_revision_id=binding["source_revision_id"],
                source_sha256=entry.sha256,
                stream_index=int(window["stream_index"]),
                start_pts=int(window["start_pts"]),
                end_pts_exclusive=int(window["end_pts_exclusive"]),
                timebase_num=int(window["timebase_num"]),
                timebase_den=int(window["timebase_den"]),
            )
            candidate = WindowReferenceCandidate(
                hit_key=hit_key,
                original_query=original_query,
                original_rank=rank_raw,
                score=float(hit["score"]),
                evidence_class=evidence_class,
            )
        else:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        saved = self.store.add_window_reference(collection_id, candidate)
        col = self.store.get(collection_id)
        return {
            "status": "OK",
            "collection": col.__dict__,
            "reference": self._window_reference_record(saved),
        }

    def list_window_references(self, collection_id: str, *, limit: int = 50, offset: int = 0) -> dict:
        refs = self.store.list_window_references(collection_id, limit=limit, offset=offset)
        return {
            "status": "OK",
            "references": [self._window_reference_record(r) for r in refs],
        }

    def remove_window_reference(self, collection_id: str, selection_id: str) -> dict:
        self.store.remove_window_reference(collection_id, selection_id)
        return {"status": "OK"}

    def collection_seek_request(self, collection_id: str, selection_id: str) -> dict:
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        denied = {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        try:
            self.store.get(collection_id)
            matches = []
            offset = 0
            while True:
                page = self.store.list_window_references(collection_id, limit=100, offset=offset)
                matches.extend(ref for ref in page if ref.selection_id == selection_id)
                if len(page) < 100 or len(matches) > 1:
                    break
                offset += len(page)
            if len(matches) != 1:
                return denied
            hit = matches[0].hit_key
            if not isinstance(hit, HitKey):
                return denied
            if (type(hit.start_pts) is not int or type(hit.end_pts_exclusive) is not int
                    or hit.end_pts_exclusive <= hit.start_pts
                    or type(hit.timebase_num) is not int or hit.timebase_num <= 0
                    or type(hit.timebase_den) is not int or hit.timebase_den <= 0
                    or math.gcd(hit.timebase_num, hit.timebase_den) != 1):
                return denied
            library_id = _resolve_personal_library_id(self._service, hit)
            if not isinstance(library_id, str) or not library_id:
                return denied
            item = self._service.registry.get(library_id)
            if not self._service.restore(item):
                return denied
            manifest, identity, snapshot = completed_generation_with_inventory(
                self._service.index, library_id, self._service.jobs
            )
            if not _is_synthetic_identity(identity):
                validate_identity(identity)
            entries_by_key = {
                (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
            }
            stage_dir = self._service.state / "stage"
            stage_dir.mkdir(exist_ok=True, mode=0o700)
            for window in identity.expected_coverage:
                if window["window_fingerprint"] != hit.window_fingerprint:
                    continue
                for binding in window["occurrence_bindings"]:
                    if binding["occurrence_id"] != hit.occurrence_id:
                        continue
                    if binding["source_revision_id"] != hit.source_revision_id:
                        return denied
                    entry = entries_by_key.get(
                        (binding["occurrence_id"], binding["source_revision_id"])
                    )
                    if entry is None or entry.sha256 != hit.source_sha256:
                        return denied
                    root = InventoryRoot.create(Path(item.root_path), item.library_id)
                    if not os.path.samestat(root._selected, self._service._roots[root.path]):
                        return denied
                    enriched = dict(window)
                    if not enriched.get("relative_path"):
                        enriched["relative_path"] = entry.relative_path
                    if not enriched.get("source_sha256"):
                        enriched["source_sha256"] = entry.sha256
                    # Re-verify live pinned source & timing; discard raw path from seek payload.
                    resolve_playback(
                        root,
                        binding["occurrence_id"],
                        binding["source_revision_id"],
                        enriched,
                        stage=stage_dir,
                    )
                    return {
                        "status": "OK",
                        "resolution_state": "AUTHORIZED_AT_RESOLUTION_TIME",
                        "seek_request": {
                            "selection_kind": "WINDOW",
                            "occurrence_id": hit.occurrence_id,
                            "source_revision_id": hit.source_revision_id,
                            "source_sha256": hit.source_sha256,
                            "stream_index": hit.stream_index,
                            "target_pts": hit.start_pts,
                            "end_pts_exclusive": hit.end_pts_exclusive,
                            "timebase_num": hit.timebase_num,
                            "timebase_den": hit.timebase_den,
                        },
                    }
            return denied
        except (OSError, RuntimeError, TypeError, ValueError, KeyError):
            return denied


def reconcile_interrupted_execution(
    state: Path,
    library_id: str,
    job_id: str,
    execution_id: str,
    *,
    owner_healthy_fn=None,
    jobs: JobStore | None = None,
    controller_lifetime: str | None = None,
) -> object:
    """Reconcile an interrupted job while holding preparation.lock continuously."""
    with WriterLock(state / "preparation.lock"):
        store = jobs if jobs is not None else JobStore(state / "jobs")
        try:
            job = store.get(job_id)
            if job.library_id != library_id or job.execution_id != execution_id:
                raise ValueError("EXECUTION_IDENTITY_MISMATCH")
            running = bool(owner_healthy_fn()) if owner_healthy_fn is not None else False
            lifetime = controller_lifetime or f"reconcile:{execution_id}"

            class _ExecutionOwner:
                def inspect(self, jid: str, eid: str) -> ExecutionObservation:
                    matched = (jid == job_id and eid == execution_id)
                    return ExecutionObservation(
                        authority_confirmed=matched,
                        job_id=jid,
                        execution_id=eid,
                        running=running,
                        controller_lifetime=lifetime if matched else None,
                    )

            return store.reconcile_interrupted(
                job_id,
                _ExecutionOwner(),
                library_id=library_id,
                execution_id=execution_id,
                controller_lifetime=lifetime,
                lock_free_confirmed=not running,
                preparation_lock_free=True,
            )
        finally:
            if jobs is None:
                store.close()


def run_surface(
    mode,
    state,
    config,
    allowed,
    *,
    allow_frame_disclosure: bool = False,
    max_frame_response_bytes: int | None = None,
):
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
                preview_service = PersonalPreviewService(state, service=service)
                service.preview_service = preview_service
                verifier = DeliveryWindowReferenceVerifier(service)
                collection_store = None
                server = None
                try:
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
                    run_stdio(server)
                finally:
                    first_error = None
                    if server is not None:
                        try:
                            server.close()
                        except Exception as exc:
                            first_error = exc
                    if collection_store is not None:
                        try:
                            collection_store.close()
                        except Exception as exc:
                            if first_error is None:
                                first_error = exc
                    for thread in list(service.threads):
                        try:
                            thread.join()
                        except Exception as exc:
                            if first_error is None:
                                first_error = exc
                    if first_error is not None:
                        raise first_error
            elif mode == "mcp":
                effective_budget = (
                    max_frame_response_bytes
                    if max_frame_response_bytes is not None
                    else _DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES
                )
                _run_personal_mcp_surface(
                    state, client, allowed, service,
                    allow_frame_disclosure=allow_frame_disclosure,
                    max_frame_response_bytes=effective_budget,
                )
        finally:
            client.close()
            jobs.close()
            registry.close()


_PERSONAL_FRAME_MAX_FRAMES = 4
_DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES = 256 * 1024
_PERSONAL_FRAME_ALLOWED_ARGS = frozenset({
    "library_id",
    "source_ref",
    "source_sha256",
    "window_fingerprint",
    "timestamp_ms",
    "max_frames",
    "profile",
})


def _validate_personal_frame_args(args: object) -> dict[str, object]:
    if type(args) is not dict or set(args) - _PERSONAL_FRAME_ALLOWED_ARGS:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    library_id = args.get("library_id")
    if type(library_id) is not str or not library_id.strip():
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    source_ref = args.get("source_ref")
    source_sha256 = args.get("source_sha256")
    window_fingerprint = args.get("window_fingerprint")
    if source_ref is None and source_sha256 is None:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    for val in (source_ref, source_sha256, window_fingerprint):
        if val is not None and (type(val) is not str or not val.strip() or len(val.encode("utf-8")) > 256):
            raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    timestamp_ms = args.get("timestamp_ms")
    if timestamp_ms is not None and (type(timestamp_ms) is not int or timestamp_ms < 0):
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    max_frames = args.get("max_frames", 1)
    if type(max_frames) is not int or not 1 <= max_frames <= _PERSONAL_FRAME_MAX_FRAMES:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    profile = args.get("profile", "CARD")
    if type(profile) is not str or profile not in {"CARD", "SELECTED"}:
        raise ValueError("BRIDGE_ARGUMENTS_INVALID")
    return {
        "library_id": library_id,
        "source_ref": source_ref,
        "source_sha256": source_sha256,
        "window_fingerprint": window_fingerprint,
        "timestamp_ms": timestamp_ms,
        "max_frames": max_frames,
        "profile": profile,
    }


def _serialized_frame_envelope_bytes(bundle: dict[str, object], images: list[dict[str, str]]) -> int:
    bundle_text = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    envelope: list[dict[str, str]] = [{"type": "text", "text": bundle_text}]
    for img in images:
        envelope.append({
            "type": "image",
            "data": img["data_base64"],
            "mimeType": img["mime_type"],
        })
    return len(
        json.dumps(envelope, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    )


def inspect_personal_frame_evidence(
    view: DeliveryService,
    authorized_ids: frozenset[str] | list[str] | tuple[str, ...],
    args: dict[str, object],
    *,
    allow_frame_disclosure: bool = False,
    max_serialized_response_bytes: int = _DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES,
) -> dict[str, object]:
    """Return bounded JPEG frame evidence for an authorized personal library.

    Fails closed unless ``allow_frame_disclosure is True``. Never discloses
    raw filesystem paths, library names, or existence for unauthorized/revoked
    libraries, and never writes preview derivatives into ``index/``.
    """
    from fractions import Fraction
    from .media_presentation_contracts import MediaScope
    from .personal_library_publication import completed_generation_with_inventory
    from .personal_library_registry import LibraryId
    from .personal_preview_adapter import PREVIEW_MAX_BYTES, PersonalPreviewService
    from .personal_production import validate_identity

    # Fail closed before touching registry or filesystem state.
    if allow_frame_disclosure is not True:
        return {"status": "ERROR", "error_code": "VISUAL_DISCLOSURE_UNAUTHORIZED"}

    validated = _validate_personal_frame_args(args)
    if type(max_serialized_response_bytes) is not int or max_serialized_response_bytes <= 0:
        return {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}

    library_id = str(validated["library_id"])
    try:
        LibraryId(library_id)
    except ValueError:
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}

    scope = frozenset(authorized_ids)
    if library_id not in scope:
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}

    try:
        item = view.registry.get(library_id)
    except KeyError:
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}

    if view.allowed is not None and Path(item.root_path) != view.allowed:
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}
    if not view.restore(item):
        return {"status": "ERROR", "error_code": "LIBRARY_UNAUTHORIZED"}

    try:
        manifest, identity, snapshot = completed_generation_with_inventory(
            view.index, library_id, view.jobs,
        )
    except FileNotFoundError:
        pointer = view.index / library_id / "current"
        code = "LIBRARY_GENERATION_INVALID" if os.path.lexists(pointer) else "LIBRARY_NOT_INDEXED"
        return {"status": "ERROR", "error_code": code}
    except (ValueError, OSError, TypeError, KeyError):
        return {"status": "ERROR", "error_code": "LIBRARY_GENERATION_INVALID"}

    if not _is_synthetic_identity(identity):
        validate_identity(identity)

    entries_by_key = {
        (e.occurrence_id, e.source_revision_id): e for e in snapshot.entries
    }
    source_ref = validated["source_ref"]
    source_sha256 = validated["source_sha256"]
    window_fingerprint = validated["window_fingerprint"]
    timestamp_ms = validated["timestamp_ms"]
    max_frames = int(validated["max_frames"])
    profile = str(validated["profile"])

    candidates: list[tuple[Fraction, Fraction, dict, dict, object]] = []
    for window in identity.expected_coverage:
        if window_fingerprint is not None and window["window_fingerprint"] != window_fingerprint:
            continue
        for binding in window["occurrence_bindings"]:
            entry = entries_by_key.get((binding["occurrence_id"], binding["source_revision_id"]))
            if entry is None:
                continue
            if source_ref is not None and binding["occurrence_id"] != source_ref:
                continue
            if source_sha256 is not None and entry.sha256 != source_sha256:
                continue
            start_ms = Fraction(int(window["start_pts"]) * int(window["timebase_num"]) * 1000, int(window["timebase_den"]))
            end_ms = Fraction(int(window["end_pts_exclusive"]) * int(window["timebase_num"]) * 1000, int(window["timebase_den"]))
            candidates.append((start_ms, end_ms, window, binding, entry))

    if not candidates:
        return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_NOT_FOUND"}

    if timestamp_ms is not None:
        target = Fraction(int(timestamp_ms), 1)
        candidates.sort(key=lambda c: (
            0 if c[0] <= target < c[1] else 1,
            abs(target - c[0]),
            c[0],
            str(c[2]["window_fingerprint"]),
            str(c[3]["occurrence_id"]),
        ))
    else:
        candidates.sort(key=lambda c: (
            c[0],
            c[1],
            str(c[2]["window_fingerprint"]),
            str(c[3]["occurrence_id"]),
        ))

    selected = candidates[:max_frames]
    preview_service = view.preview_service
    if preview_service is None:
        preview_service = PersonalPreviewService(view.state, service=view)

    frames: list[dict[str, object]] = []
    images: list[dict[str, str]] = []
    for _start_ms, _end_ms, window, binding, entry in selected:
        scope_obj = MediaScope.from_dict({
            "kind": "RETAINED_WINDOW",
            "selection_id": (
                f"personal:{library_id}:{manifest.sha256}:"
                f"{binding['occurrence_id']}:{window['window_fingerprint']}"
            ),
        })
        try:
            manifest_res = preview_service.personal_manifest(scope_obj, limit=8, offset=0)
        except ValueError:
            continue
        ready = [
            s for s in manifest_res["samples"]
            if s.get("profile") == profile and s.get("media_state") == "READY"
        ]
        if not ready:
            continue
        sample = ready[0]
        try:
            img_res = preview_service.personal_image(scope_obj, sample["derivative_id"])
        except ValueError:
            continue
        byte_len = int(img_res["image_byte_length"])
        if byte_len <= 0 or byte_len > PREVIEW_MAX_BYTES or sample.get("mime") != "image/jpeg":
            continue
        frames.append({
            "library_id": library_id,
            "generation": manifest.sha256,
            "source_ref": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "source_sha256": entry.sha256,
            "window_fingerprint": window["window_fingerprint"],
            "derivative_id": sample["derivative_id"],
            "artifact_sha256": sample["artifact_sha256"],
            "profile": sample["profile"],
            "mime_type": "image/jpeg",
            "byte_length": byte_len,
            "width": int(sample["width"]),
            "height": int(sample["height"]),
            "stream_index": int(window["stream_index"]),
            "pts": int(sample["pts"]),
            "timebase_num": int(sample["timebase_num"]),
            "timebase_den": int(sample["timebase_den"]),
            "timing_basis": "SOURCE_NATIVE_PTS",
            "evidence_class": "VISUALLY_OBSERVED",
        })
        images.append({
            "data_base64": str(img_res["image_bytes_base64"]),
            "mime_type": "image/jpeg",
        })

    if not frames:
        return {"status": "ERROR", "error_code": "FRAME_EVIDENCE_UNAVAILABLE"}

    bundle: dict[str, object] = {
        "status": "OK",
        "library_id": library_id,
        "generation": manifest.sha256,
        "frame_count": len(frames),
        "frames": frames,
        "budget": {
            "max_frames": _PERSONAL_FRAME_MAX_FRAMES,
            "max_frame_bytes": PREVIEW_MAX_BYTES,
            "max_serialized_response_bytes": max_serialized_response_bytes,
        },
    }
    if _serialized_frame_envelope_bytes(bundle, images) > max_serialized_response_bytes:
        return {"status": "ERROR", "error_code": "RESPONSE_BUDGET_EXCEEDED"}

    return {
        "status": "OK",
        "bundle": bundle,
        "images": images,
    }


def _invoke_personal_mcp_operation(
    state,
    client,
    allowed,
    operation,
    args,
    *,
    allow_frame_disclosure: bool = False,
    max_frame_response_bytes: int = _DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES,
):
    from .personal_library_registry import PersonalLibraryRegistry

    if operation == "library_inspect_frame" and allow_frame_disclosure is not True:
        return {"status": "ERROR", "error_code": "VISUAL_DISCLOSURE_UNAUTHORIZED"}

    db = PersonalLibraryRegistry(state / "registry")
    store = JobStore(state / "jobs")
    try:
        view = DeliveryService(state, db, store, client, allowed=allowed, desktop=False)
        ids = [item.library_id for item in db.libraries() if view.restore(item)]
        if operation == "library_inspect_frame":
            return inspect_personal_frame_evidence(
                view,
                ids,
                args,
                allow_frame_disclosure=allow_frame_disclosure,
                max_serialized_response_bytes=max_frame_response_bytes,
            )
        return view.mcp_handlers(ids)[operation](**args)
    except (ValueError, KeyError) as exc:
        return _personal_mcp_error_response(operation, exc)
    finally:
        store.close()
        db.close()


def _run_personal_mcp_surface(
    state,
    client,
    allowed,
    service,
    *,
    allow_frame_disclosure: bool = False,
    max_frame_response_bytes: int = _DEFAULT_PERSONAL_FRAME_RESPONSE_BUDGET_BYTES,
) -> None:
    import asyncio
    from .mcp_server import _make_server, _serve

    def dynamic(operation):
        def invoke(**args):
            return _invoke_personal_mcp_operation(
                state,
                client,
                allowed,
                operation,
                args,
                allow_frame_disclosure=allow_frame_disclosure,
                max_frame_response_bytes=max_frame_response_bytes,
            )
        return invoke

    ops = tuple(service.mcp_handlers([])) + ("library_inspect_frame",)
    handlers = {op: dynamic(op) for op in ops}
    asyncio.run(_serve(_make_server(handlers)))


_PERSONAL_MCP_ERROR_CODES = frozenset({
    "LIBRARY_SCOPE_DENIED",
    "LIBRARY_NOT_FOUND",
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_QUERY_TOO_LONG",
    "LIBRARY_CLIENT_PROFILE_MISMATCH",
    "LIBRARY_INDEX_PROFILE_MISMATCH",
    "BRIDGE_ARGUMENTS_INVALID",
    "VISUAL_DISCLOSURE_UNAUTHORIZED",
    "LIBRARY_UNAUTHORIZED",
    "RESPONSE_BUDGET_EXCEEDED",
    "FRAME_EVIDENCE_NOT_FOUND",
    "FRAME_EVIDENCE_UNAVAILABLE",
})


def _extract_personal_mcp_error_text(exc: Exception) -> str:
    if not isinstance(exc, KeyError):
        return str(exc)
    if not exc.args:
        return str(exc)
    first = exc.args[0]
    return first if isinstance(first, str) else str(exc)


def _personal_mcp_error_response(operation: str, exc: Exception) -> dict[str, object]:
    code = _extract_personal_mcp_error_text(exc).partition(":")[0].strip()
    if code not in _PERSONAL_MCP_ERROR_CODES:
        code = "DISCOVERY_FAILED"
    payload: dict[str, object] = {"status": "ERROR", "error_code": code}
    if operation == "library_search":
        payload["hits"] = []
    return payload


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
        run_surface(
            mode,
            state,
            config,
            allowed,
            allow_frame_disclosure=settings.get("allow_mcp_frame_disclosure") is True,
        )


if __name__ == "__main__":
    main()
