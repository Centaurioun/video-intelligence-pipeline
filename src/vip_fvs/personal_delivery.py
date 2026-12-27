"""Private Personal Local Desktop library operations."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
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
from .personal_model_client import PersonalModelExecutionError
from .personal_production import prepare_library, production_release
from .personal_search_receipts import (
    _LiveReceiptContext,
    _SearchHitReceiptStore,
    _StagedSearchAttribution,
    _find_window_binding,
    _match_sealed_window,
    _resolve_personal_library_id,
    _validate_hit_dict_fields,
    _verify_search_receipt,
)


class DeliveryService(LibraryManagement):
    operations = LibraryManagement.operations | {"library_playback"}
    _MAX_STAGED_SEARCH_HITS = 2048

    def __init__(self, state, registry, jobs, client, *, allowed, desktop=True, restore_on_init=True):
        self.state = state
        self.allowed = allowed
        self._desktop = desktop
        self.threads = []
        self._active_lock = threading.Lock()
        self._active_live: dict[str, object] = {}
        self._search_receipts = _SearchHitReceiptStore(max_entries=self._MAX_STAGED_SEARCH_HITS)
        self.preview_service = None
        super().__init__(registry, jobs, state / "index", (), client=client,
                         enqueue=self.start if desktop else None)
        if restore_on_init:
            for item in registry.libraries():
                self.restore(item)

    def _stage_search_result(self, query: str, result: dict) -> None:
        self._search_receipts.stage_search_result(query, result)

    def resolve_search_receipt(self, receipt_id: str) -> _StagedSearchAttribution | None:
        return self._search_receipts.resolve_receipt(receipt_id)

    def clear_staged_search_hits(self, library_id: str) -> None:
        self._search_receipts.clear_library(library_id)

    def restore(self, item):
        path = Path(item.root_path)
        # Scope is checked before reading the persisted binding or touching
        # the root. Startup restoration also visits registry entries.
        if self.allowed is not None and path != self.allowed:
            self.clear_staged_search_hits(item.library_id)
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
        self.clear_staged_search_hits(item.library_id)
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
                if operation not in ("library_status", "library_cancel"):
                    raise ValueError("LIBRARY_OFFLINE")
        if operation == "library_playback":
            from .personal_library_publication import completed_generation_with_inventory
            from .personal_production import validate_identity
            if set(arguments) != {"library_id", "occurrence_id", "window_fingerprint", "generation"}:
                raise ValueError("INVALID_PLAYBACK_ARGUMENTS")
            manifest, identity, snapshot = completed_generation_with_inventory(
                self.index, item.library_id, self.jobs
            )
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
        result = super().desktop(operation, arguments)
        return self._finalize_desktop_result(operation, arguments, result)

    def _finalize_desktop_result(self, operation, arguments, result):
        if operation == "library_search":
            self._maybe_stage_search_result(arguments, result)
        elif operation == "library_cancel":
            self._cancel_active_live_request(arguments)
        return result

    def _maybe_stage_search_result(self, arguments, result) -> None:
        if isinstance(result, dict) and result.get("status") == "OK":
            self._stage_search_result(arguments["query"], result)

    def _find_active_live_for_cancel(self, arguments):
        job_id = arguments.get("job_id")
        if job_id is None:
            return None
        with self._active_lock:
            live = self._active_live.get(job_id)
        if live is None or getattr(live, "library_id", None) != arguments.get("library_id"):
            return None
        return live

    def _cancel_active_live_request(self, arguments) -> None:
        live = self._find_active_live_for_cancel(arguments)
        active_req = getattr(getattr(live, "client", None), "active_request_id", None)
        if active_req is None:
            return
        try:
            live.cancel_request(active_req)
        except PersonalModelExecutionError as exc:
            if exc.code != "CLIENT_CLOSED":
                raise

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

    def _prepare_execution(self, source, jobs, job, tmp):
        from .personal_library_publication import reuse_current

        inventory = scan_inventory(source)
        if reuse_current(self.index, source, inventory, jobs, job):
            return None
        preview_sink = self.preview_service.make_sink(job.library_id) if self.preview_service is not None else None
        spec, units = prepare_library(
            source, inventory, Path(tmp), lambda: jobs.get(job.job_id).state != "PREPARING",
            preview_sink=preview_sink,
        )
        if scan_inventory(source, previous=inventory) != inventory:
            raise ValueError("SOURCE_REVISION_CHANGED")
        identity = build_video_identity(spec)
        paths = video_revision_paths(self.index, identity.video_generation_id, identity.video_revision_id)
        pointer = self.index / job.library_id / "current"
        prior = reopen(self.index, job.library_id).sha256 if pointer.exists() else None
        queued = jobs.finish_preparation(job.job_id, job.execution_id, tuple(u.fingerprint for u in units))
        if queued.state != "QUEUED":
            return None
        return _PreparedExecution(source, inventory, identity, paths, units, prior)

    def _run_live_execution(self, jobs, key, prepared) -> bool:
        with live_index_execution(jobs, key, self.state / "owner.sock", production_release()) as live:
            with self._active_lock:
                self._active_live[key] = live
            try:
                completed = self._execute_live_store(jobs, key, prepared, live)
            finally:
                with self._active_lock:
                    self._active_live.pop(key, None)
            if not completed:
                return False
            finish_video_index_job(prepared.paths, prepared.identity, prepared.source, prepared.inventory, jobs, key, live)
        return True

    def _execute_live_store(self, jobs, key, prepared, live) -> bool:
        try:
            with open_video_revision(prepared.paths, prepared.identity, create=True) as store:
                execute_video_index_job(
                    inventory_root=prepared.source, inventory=prepared.inventory, job_store=jobs,
                    job_id=key, execution_owner=live, video_store=store, units=prepared.units,
                    client=live.client, batch_size=1, prior_generation=prepared.prior,
                    cancellation_requested=lambda: jobs.get(key).state == "CANCELLING",
                )
            return True
        except IndexingCancelled:
            if live.client.active_request_id is not None:
                raise
            _complete_cancelled_job(jobs, key, live.execution_id)
            return False
        except Exception as exc:
            if _is_cancelled_model_error(exc, jobs, key):
                _complete_cancelled_job(jobs, key, live.execution_id)
                return False
            raise

    def process(self, source, job):
        jobs = JobStore(self.state / "jobs")
        key = job.job_id
        try:
            with WriterLock(self.state / "preparation.lock"), tempfile.TemporaryDirectory(dir=self.state) as tmp:
                prepared = self._prepare_execution(source, jobs, job, tmp)
                if prepared is None or not self._run_live_execution(jobs, key, prepared):
                    return
                publish(
                    self.index, prepared.source, prepared.inventory, jobs, key,
                    prepared.identity, expected_current=prepared.prior,
                )
                self.clear_staged_search_hits(job.library_id)
        except Exception as exc:
            _record_process_failure(jobs, key, exc)
        finally:
            jobs.close()


@dataclass(frozen=True)
class _PreparedExecution:
    source: object
    inventory: object
    identity: object
    paths: object
    units: object
    prior: str | None


_PREPARATION_ERROR_CODES = frozenset({
    "STAGING_EXHAUSTED", "SAMPLE_LIMIT_EXCEEDED", "UNSUPPORTED_STREAM_TIMING",
    "SOURCE_REVISION_CHANGED", "CONCURRENT_WRITER", "DECODE_FAILED",
    "DECODE_TIMEOUT", "INVALID_SOURCE_INVENTORY", "UNVERIFIED_NATIVE_TIMING",
})


def _complete_cancelled_job(jobs, key: str, execution_id: str) -> None:
    class Terminal:
        def inspect(self, job_id, inspected_execution_id):
            return ExecutionObservation(
                (job_id, inspected_execution_id) == (key, execution_id),
                job_id, inspected_execution_id, running=False,
            )

    jobs.complete_cancellation(key, Terminal())


def _is_cancelled_model_error(exc: Exception, jobs, key: str) -> bool:
    from .personal_model_client import PersonalModelExecutionError

    return (
        isinstance(exc, PersonalModelExecutionError)
        and getattr(exc, "code", str(exc)) in {"CANCELED", "WORKER_REQUEST_CANCELED"}
        and jobs.get(key).state == "CANCELLING"
    )


def _record_process_failure(jobs, key: str, exc: Exception) -> None:
    if jobs.get(key).state == "PREPARING":
        raw_code = str(exc)
        code = raw_code if raw_code in _PREPARATION_ERROR_CODES else "PREPARATION_FAILED"
        jobs.transition(key, "FAILED", error_code=code)
        return
    import logging

    logging.error("Library operation ended in %s (%s)", jobs.get(key).state, type(exc).__name__)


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


def _require_matched_evidence_class(evidence_class: object) -> str:
    if type(evidence_class) is not str or evidence_class != "MATCHED":
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    return evidence_class


def _restore_registered_library(service: DeliveryService, library_id: str) -> object:
    try:
        item = service.registry.get(library_id)
    except KeyError as exc:
        raise ValueError("LIBRARY_NOT_FOUND") from exc
    if not service.restore(item):
        raise ValueError("LIBRARY_OFFLINE")
    return item


def _verified_window_coordinates(window: dict) -> tuple[int, int, int, int, int]:
    coords = tuple(
        window.get(key)
        for key in ("stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")
    )
    if not all(type(value) is int for value in coords):
        raise ValueError("WINDOW_TIMING_MISMATCH")
    return coords  # type: ignore[return-value]


def _require_verified_hit_key_library(service: DeliveryService, hit_key) -> tuple[str, object]:
    from .media_presentation_contracts import HitKey

    if type(hit_key) is not HitKey:
        raise ValueError("INVALID_HIT_KEY")
    library_id = _resolve_personal_library_id(service, hit_key)
    if not isinstance(library_id, str) or not library_id:
        raise ValueError("INVALID_LIBRARY_ID")
    item = _restore_registered_library(service, library_id)
    return library_id, item


def _lookup_snapshot_entry(snapshot, binding: dict):
    target = (binding["occurrence_id"], binding["source_revision_id"])
    for entry in snapshot.entries:
        if (entry.occurrence_id, entry.source_revision_id) == target:
            return entry
    return None


def _expected_sealed_hit_fields(manifest, identity, entry, row_window: tuple[int, dict]) -> tuple:
    from .personal_library_publication import compatibility_digest

    row_idx, window = row_window
    expected_ordinal = window.get("expected_ordinal", row_idx)
    if type(expected_ordinal) is not int:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
    try:
        verified_coords = _verified_window_coordinates(window)
    except ValueError as exc:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED") from exc
    return (
        manifest.sha256,
        compatibility_digest(identity),
        identity.video_generation_id,
        identity.video_revision_id,
        int(row_idx),
        expected_ordinal,
        entry.sha256,
        *verified_coords,
    )


def _actual_sealed_hit_fields(hit_key) -> tuple:
    return (
        hit_key.snapshot_sha256,
        hit_key.compatibility_sha256,
        hit_key.generation_id,
        hit_key.revision_id,
        hit_key.row_id,
        hit_key.expected_ordinal,
        hit_key.source_sha256,
        hit_key.stream_index,
        hit_key.start_pts,
        hit_key.end_pts_exclusive,
        hit_key.timebase_num,
        hit_key.timebase_den,
    )


def _build_seek_response(binding: dict, entry, verified_coords: tuple[int, int, int, int, int]) -> dict:
    stream_index, start_pts, end_pts_exclusive, timebase_num, timebase_den = verified_coords
    return {
        "status": "OK",
        "resolution_state": "AUTHORIZED_AT_RESOLUTION_TIME",
        "seek_request": {
            "selection_kind": "WINDOW",
            "occurrence_id": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "source_sha256": entry.sha256,
            "stream_index": stream_index,
            "target_pts": start_pts,
            "end_pts_exclusive": end_pts_exclusive,
            "timebase_num": timebase_num,
            "timebase_den": timebase_den,
        },
    }


class DeliveryWindowReferenceVerifier:
    """Verify window references against current sealed generations (UIR-R02)."""

    def __init__(self, service: DeliveryService) -> None:
        self._service = service

    def verify(self, candidate) -> object:
        from .collections import VerifiedWindowReference
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        _require_matched_evidence_class(getattr(candidate, "evidence_class", None))
        hit_key = candidate.hit_key
        library_id, _item = _require_verified_hit_key_library(self._service, hit_key)
        manifest, identity, snapshot = completed_generation_with_inventory(
            self._service.index, library_id, self._service.jobs
        )
        validate_identity(identity)
        row_idx, window, binding = _find_window_binding(
            identity, hit_key.window_fingerprint, hit_key.occurrence_id
        )
        if binding["source_revision_id"] != hit_key.source_revision_id:
            raise ValueError("SOURCE_REVISION_DRIFT")
        entry = _lookup_snapshot_entry(snapshot, binding)
        if entry is None:
            raise ValueError("WINDOW_REFERENCE_NOT_FOUND")
        expected_sealed = _expected_sealed_hit_fields(manifest, identity, entry, (row_idx, window))
        if _actual_sealed_hit_fields(hit_key) != expected_sealed:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        return VerifiedWindowReference(
            hit_key=hit_key,
            original_query=candidate.original_query,
            original_rank=candidate.original_rank,
            score=candidate.score,
            evidence_class=candidate.evidence_class,
        )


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

    def _build_dict_window_candidate(self, hit: dict):
        from .collections import WindowReferenceCandidate
        from .media_presentation_contracts import HitKey
        from .personal_library_publication import compatibility_digest, completed_generation_with_inventory
        from .personal_production import validate_identity

        library_id, generation, _occurrence_id, _window_fingerprint = _validate_hit_dict_fields(hit)
        evidence_class = _require_matched_evidence_class(hit.get("evidence_class", "MATCHED"))
        _restore_registered_library(self._service, library_id)
        manifest, identity, snapshot = completed_generation_with_inventory(
            self._service.index, library_id, self._service.jobs
        )
        validate_identity(identity)
        if manifest.sha256 != generation:
            raise ValueError("STALE_GENERATION")
        row_idx, window, binding, entry = _match_sealed_window(identity, snapshot, hit)
        expected_compat = compatibility_digest(identity)
        receipt_ctx = _LiveReceiptContext(
            library_id=library_id,
            generation=manifest.sha256,
            generation_id=identity.video_generation_id,
            compatibility_sha256=expected_compat,
            window=window,
            binding=binding,
        )
        attribution = _verify_search_receipt(self._service, hit, receipt_ctx)
        hit_key = HitKey(
            query_id=attribution.query_id,
            query_sha256=attribution.query_sha256,
            snapshot_sha256=manifest.sha256,
            compatibility_sha256=expected_compat,
            generation_id=identity.video_generation_id,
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
        return WindowReferenceCandidate(
            hit_key=hit_key,
            original_query=attribution.original_query,
            original_rank=attribution.rank,
            score=attribution.score,
            evidence_class=evidence_class,
        )

    def add_window_reference(self, collection_id: str, hit: object) -> dict:
        from .collections import WindowReferenceCandidate

        if isinstance(hit, WindowReferenceCandidate):
            candidate = hit
        elif isinstance(hit, dict):
            candidate = self._build_dict_window_candidate(hit)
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

    def _find_unique_window_reference(self, collection_id: str, selection_id: str):
        self.store.get(collection_id)
        matches = []
        offset = 0
        while True:
            page = self.store.list_window_references(collection_id, limit=100, offset=offset)
            matches.extend(ref for ref in page if ref.selection_id == selection_id)
            if len(page) < 100 or len(matches) > 1:
                break
            offset += len(page)
        return matches[0] if len(matches) == 1 else None

    def _match_seek_target(self, identity, snapshot, hit):
        _row_idx, window, binding = _find_window_binding(
            identity, hit.window_fingerprint, hit.occurrence_id
        )
        if binding["source_revision_id"] != hit.source_revision_id:
            return None
        entry = _lookup_snapshot_entry(snapshot, binding)
        if entry is None or entry.sha256 != hit.source_sha256:
            return None
        verified_coords = _verified_window_coordinates(window)
        hit_coords = (
            hit.stream_index,
            hit.start_pts,
            hit.end_pts_exclusive,
            hit.timebase_num,
            hit.timebase_den,
        )
        if hit_coords != verified_coords:
            return None
        return window, binding, entry, verified_coords

    def _resolve_live_seek(self, item, target) -> dict | None:
        window, binding, entry, verified_coords = target
        root = InventoryRoot.create(Path(item.root_path), item.library_id)
        if not os.path.samestat(root._selected, self._service._roots[root.path]):
            return None
        stage_dir = self._service.state / "stage"
        stage_dir.mkdir(exist_ok=True, mode=0o700)
        enriched = dict(window)
        enriched["relative_path"] = enriched.get("relative_path") or entry.relative_path
        enriched["source_sha256"] = enriched.get("source_sha256") or entry.sha256
        # Re-verify live pinned source & timing; discard raw path from seek payload.
        resolve_playback(
            root,
            binding["occurrence_id"],
            binding["source_revision_id"],
            enriched,
            stage=stage_dir,
        )
        return _build_seek_response(binding, entry, verified_coords)

    def collection_seek_request(self, collection_id: str, selection_id: str) -> dict:
        from .personal_library_publication import completed_generation_with_inventory
        from .personal_production import validate_identity

        denied = {
            "status": "UNAVAILABLE",
            "error_code": "SOURCE_SEEK_UNAVAILABLE",
            "source_locator": None,
        }
        try:
            ref = self._find_unique_window_reference(collection_id, selection_id)
            if ref is None:
                return denied
            hit = ref.hit_key
            library_id, item = _require_verified_hit_key_library(self._service, hit)
            _manifest, identity, snapshot = completed_generation_with_inventory(
                self._service.index, library_id, self._service.jobs
            )
            validate_identity(identity)
            target = self._match_seek_target(identity, snapshot, hit)
            if target is None:
                return denied
            resolved = self._resolve_live_seek(item, target)
            return resolved if resolved is not None else denied
        except (OSError, RuntimeError, TypeError, ValueError, KeyError):
            return denied

    def source_identity_playback(
        self, occurrence_id: str, expected_source_revision_id: str | None = None
    ) -> dict:
        from ._personal_identity_playback import resolve_personal_source_identity_playback

        return resolve_personal_source_identity_playback(
            self._service,
            occurrence_id,
            expected_source_revision_id=expected_source_revision_id,
        )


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
                _run_personal_mcp_surface(state, client, allowed, service)
        finally:
            client.close()
            jobs.close()
            registry.close()


def _file_identity(path: Path) -> tuple[int, int] | None:
    try:
        info = os.lstat(path)
    except OSError:
        return None
    return (info.st_dev, info.st_ino)


def _needs_reopen(
    store: object | None,
    current_id: tuple[int, int] | None,
    cached_id: tuple[int, int] | None,
) -> bool:
    if store is None or current_id is None:
        return True
    return current_id != cached_id


class _PersonalMcpStoreCache:
    """Reuse startup-validated MCP SQLite stores until the backing file is replaced."""

    def __init__(self, state: Path, *, registry=None, jobs=None) -> None:
        self._state = Path(state)
        self.registry = registry
        self.jobs = jobs
        self._owns_registry = False
        self._owns_jobs = False
        self._registry_id = _file_identity(self._state / "registry") if registry is not None else None
        self._jobs_id = _file_identity(self._state / "jobs") if jobs is not None else None

    def _reopen_registry(self) -> None:
        from .personal_library_registry import PersonalLibraryRegistry

        old = self.registry
        self.registry = None
        self._registry_id = None
        if old is not None:
            old.close()
        path = self._state / "registry"
        self.registry = PersonalLibraryRegistry(path)
        self._owns_registry = True
        self._registry_id = _file_identity(path)

    def _reopen_jobs(self) -> None:
        old = self.jobs
        self.jobs = None
        self._jobs_id = None
        if old is not None:
            old.close()
        path = self._state / "jobs"
        self.jobs = JobStore(path)
        self._owns_jobs = True
        self._jobs_id = _file_identity(path)

    def ensure_fresh(self) -> tuple[object, object]:
        reg_id = _file_identity(self._state / "registry")
        if _needs_reopen(self.registry, reg_id, self._registry_id):
            self._reopen_registry()
        jobs_id = _file_identity(self._state / "jobs")
        if _needs_reopen(self.jobs, jobs_id, self._jobs_id):
            self._reopen_jobs()
        return self.registry, self.jobs

    def reopen_all(self) -> tuple[object, object]:
        self._reopen_registry()
        self._reopen_jobs()
        return self.registry, self.jobs

    def close(self) -> None:
        if self._owns_jobs and self.jobs is not None:
            self.jobs.close()
            self.jobs = None
        if self._owns_registry and self.registry is not None:
            self.registry.close()
            self.registry = None


def _authorized_personal_mcp_ids(db, allowed) -> list[str]:
    return [
        item.library_id
        for item in db.libraries()
        if allowed is None or Path(item.root_path) == allowed
    ]


def _is_unpublished_library(state: Path | None, operation: str, args: dict | None) -> bool:
    from .personal_library_registry import LibraryId

    if state is None or operation != "library_search":
        return False
    library_id = args.get("library_id") if isinstance(args, dict) else None
    if type(library_id) is not str:
        return False
    try:
        LibraryId(library_id)
    except ValueError:
        return False
    return not os.path.lexists(state / "index" / library_id / "current")


_PERSONAL_MCP_HANDLED_ERRORS = (
    ValueError,
    KeyError,
    FileNotFoundError,
    PersonalModelExecutionError,
)


def _execute_personal_mcp_view(state, db, store, client, allowed, operation, args):
    view = DeliveryService(
        state, db, store, client, allowed=allowed, desktop=False, restore_on_init=False,
    )
    for item in db.libraries():
        view.restore(item)
    ids = _authorized_personal_mcp_ids(db, allowed)
    return view.mcp_handlers(ids)[operation](**args)


def _invoke_personal_mcp_operation(state, client, allowed, operation, args, *, stores=None):
    if stores is not None:
        db, store = stores.ensure_fresh()
        try:
            return _execute_personal_mcp_view(state, db, store, client, allowed, operation, args)
        except sqlite3.DatabaseError:
            db, store = stores.reopen_all()
            try:
                return _execute_personal_mcp_view(
                    state, db, store, client, allowed, operation, args,
                )
            except _PERSONAL_MCP_HANDLED_ERRORS as exc:
                return _personal_mcp_error_response(operation, exc, state=state, args=args)
        except _PERSONAL_MCP_HANDLED_ERRORS as exc:
            return _personal_mcp_error_response(operation, exc, state=state, args=args)

    from .personal_library_registry import PersonalLibraryRegistry

    db = PersonalLibraryRegistry(state / "registry")
    store = JobStore(state / "jobs")
    try:
        return _execute_personal_mcp_view(state, db, store, client, allowed, operation, args)
    except _PERSONAL_MCP_HANDLED_ERRORS as exc:
        return _personal_mcp_error_response(operation, exc, state=state, args=args)
    finally:
        store.close()
        db.close()


def _run_personal_mcp_surface(state, client, allowed, service) -> None:
    import asyncio
    from .mcp_server import _make_server, _serve

    stores = _PersonalMcpStoreCache(state, registry=service.registry, jobs=service.jobs)

    def dynamic(operation):
        def invoke(**args):
            return _invoke_personal_mcp_operation(
                state, client, allowed, operation, args, stores=stores,
            )
        return invoke

    handlers = {op: dynamic(op) for op in service.mcp_handlers([])}
    try:
        asyncio.run(_serve(_make_server(handlers)))
    finally:
        stores.close()


_PERSONAL_MCP_ERROR_CODES = frozenset({
    "LIBRARY_SCOPE_DENIED",
    "LIBRARY_NOT_FOUND",
    "LIBRARY_QUERY_INVALID",
    "LIBRARY_QUERY_TOO_LONG",
    "LIBRARY_CLIENT_PROFILE_MISMATCH",
    "LIBRARY_INDEX_PROFILE_MISMATCH",
    "BRIDGE_ARGUMENTS_INVALID",
    "LIBRARY_UNPUBLISHED",
    "LIBRARY_MODEL_UNAVAILABLE",
})


def _extract_personal_mcp_error_text(exc: Exception) -> str:
    if not isinstance(exc, KeyError):
        return str(exc)
    if not exc.args:
        return str(exc)
    first = exc.args[0]
    return first if isinstance(first, str) else str(exc)


def _map_personal_mcp_error_code(
    operation: str,
    exc: Exception,
    *,
    state: Path | None = None,
    args: dict | None = None,
) -> str:
    if isinstance(exc, PersonalModelExecutionError):
        return "LIBRARY_MODEL_UNAVAILABLE"
    if isinstance(exc, FileNotFoundError):
        return "LIBRARY_UNPUBLISHED" if _is_unpublished_library(state, operation, args) else "DISCOVERY_FAILED"
    code = _extract_personal_mcp_error_text(exc).partition(":")[0].strip()
    return code if code in _PERSONAL_MCP_ERROR_CODES else "DISCOVERY_FAILED"


def _personal_mcp_error_response(
    operation: str,
    exc: Exception,
    *,
    state: Path | None = None,
    args: dict | None = None,
) -> dict[str, object]:
    code = _map_personal_mcp_error_code(operation, exc, state=state, args=args)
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
        run_surface(mode, state, config, allowed)


if __name__ == "__main__":
    main()
