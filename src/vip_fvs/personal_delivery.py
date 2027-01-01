"""Private Personal Local Desktop library operations."""
from __future__ import annotations

import contextlib
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import tempfile
import threading
import uuid

from persistent_local_index.storage import WriterLock
from persistent_local_index.video_persistence import build_video_identity, open_video_revision, video_revision_paths
from .personal_frame_evidence import FrameDisclosurePolicy
from .personal_library_inventory import InventoryRoot, scan_inventory
from .personal_library_jobs import JobStore
from .personal_library_management import LibraryManagement
from .personal_library_indexing import (
    IndexingCancelled, execute_video_index_job, finish_video_index_job, live_index_execution,
)
from .personal_library_publication import publish
from .personal_model_client import PersonalModelExecutionError
from .personal_production import prepare_library, production_release
from ._personal_delivery_collections import (
    build_catalog_context,
    build_candidate_from_hit_dict,
    enrich_playback_window,
    index_snapshot_entries,
    is_synthetic_identity as _is_synthetic_identity,
    load_playback_moment_context,
    resolve_collection_seek_request,
    resolve_personal_library_id as _resolve_personal_library_id,
    verify_window_reference,
)
from ._personal_delivery_jobs import (
    ReconcileExecutionOwner,
    TerminalExecutionObserver,
    bind_preview_generation,
    bounded_job_error_code as _bounded_job_error_code,
    close_personal_desktop_resources,
    connect_or_respawn_owner,
    is_cancellation_model_error,
    is_retryable_failed_complete_job,
    is_valid_binding_record,
    job_error_path,
    load_production_config_and_settings,
    open_owner_log,
    prepare_private_state_dir,
    probe_video_stream,
    read_job_error_file,
    read_private_config_text,
    record_process_failure,
    resolve_relative_media_path,
    stage_playback_target,
    validate_desktop_library_path,
    validate_playback_stream,
    validate_release_environment,
    write_job_error_file,
)
from ._personal_delivery_mcp import (
    McpDispatchContext,
    PERSONAL_MCP_ERROR_CODES as _PERSONAL_MCP_ERROR_CODES,
    attach_personal_mcp_search_extensions,
    check_personal_mcp_preconditions,
    dispatch_personal_mcp_view,
    effective_personal_mcp_policy,
    personal_mcp_error_response,
    personal_mcp_operations,
)
from ._personal_mcp_session import PersonalMcpSessionPolicy


class DeliveryService(LibraryManagement):
    operations = LibraryManagement.operations | {"library_playback"}

    def __init__(
        self, state, registry, jobs, client, *, allowed, desktop=True, session_policy=None,
        owner_startup: Future[None] | None = None,
    ):
        self.state = state
        self.allowed = allowed
        self._desktop = desktop
        self._owner_startup = owner_startup
        self.threads = []
        self._active_lock = threading.Lock()
        self._active_live: dict[str, object] = {}
        self._job_errors: dict[str, str] = {}
        self.preview_service = None
        super().__init__(
            registry, jobs, state / "index", (), client=client,
            enqueue=self.start if desktop else None,
            reconcile=self.reconcile_interrupted_execution,
        )
        for item in registry.libraries():
            if session_policy is None or session_policy.allows_library(item.library_id):
                self.restore(item)

    def _job_error_path(self, job_id: str) -> Path:
        return job_error_path(self.state, job_id)

    def _record_job_error(self, job_id: str, code: str) -> None:
        with self._active_lock:
            self._job_errors[job_id] = code
        write_job_error_file(self.state, job_id, code)

    def _read_job_error(self, job_id: str) -> str | None:
        with self._active_lock:
            cached = self._job_errors.get(job_id)
        if cached is not None:
            return cached
        code = read_job_error_file(self.state, job_id)
        if code is not None:
            with self._active_lock:
                self._job_errors[job_id] = code
        return code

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

    def _is_path_in_scope(self, path: Path) -> bool:
        if not path.is_absolute():
            return False
        if self.allowed is not None and path != self.allowed:
            return False
        return not (path.is_relative_to(self.state) or self.state.is_relative_to(path))

    def _read_authorization_binding(self, item) -> list[object] | None:
        """Return validated persisted [root_path, st_dev, st_ino] binding if authorized."""
        path = Path(item.root_path)
        # Scope is checked before reading the persisted binding or touching the root.
        if not self._is_path_in_scope(path):
            return None
        try:
            from .source_adapter import _read_regular_file_bytes
            expected = json.loads(_read_regular_file_bytes(
                self.state / item.library_id, allowed_root=self.state, max_bytes=4096,
                code_prefix="LIBRARY_BINDING",
            ))
        except (OSError, ValueError):
            return None
        return expected if is_valid_binding_record(expected, str(path)) else None

    def is_authorized(self, item) -> bool:
        """Return True iff item is in scope and has a valid persisted binding."""
        return self._read_authorization_binding(item) is not None

    def restore(self, item):
        path = Path(item.root_path)
        expected = self._read_authorization_binding(item)
        if expected is not None:
            try:
                current = path.lstat()
                if (
                    expected == [str(path), current.st_dev, current.st_ino]
                    and path.is_dir()
                    and path.resolve() == path
                ):
                    self._roots[path] = current
                    return True
            except OSError:
                pass
        self._roots.pop(path, None)
        return False

    def resolve_moment(self, arguments, *, explicit=True):
        root, window, binding, snapshot = load_playback_moment_context(self, arguments)
        enriched = enrich_playback_window(
            window, binding, index_snapshot_entries(snapshot), explicit=explicit,
        )
        stage_dir = self.state / "stage"
        stage_dir.mkdir(exist_ok=True, mode=0o700)
        result = resolve_playback(
            root,
            binding["occurrence_id"],
            binding["source_revision_id"],
            enriched,
            stage=stage_dir,
            include_identity=explicit,
        )
        if explicit:
            result["end_pts_exclusive"] = window["end_pts_exclusive"]
        return result

    def _enforce_allowed_library_scope(self, arguments) -> None:
        if "library_id" not in arguments or self.allowed is None:
            return
        try:
            target = self.registry.get(arguments["library_id"])
        except KeyError:
            raise ValueError("LIBRARY_SCOPE_DENIED") from None
        if Path(target.root_path) != self.allowed:
            raise ValueError("LIBRARY_SCOPE_DENIED")

    def _desktop_list_allowed(self) -> dict:
        return dict(status="OK", libraries=[
            dict(library_id=item.library_id, name=item.name)
            for item in self.registry.libraries()
            if Path(item.root_path) == self.allowed
        ])

    def _desktop_create_or_relink(self, operation: str, arguments: dict) -> dict:
        path = validate_desktop_library_path(self, arguments["path"])
        selected = path.lstat()
        self._roots[path] = selected
        result = super().desktop(operation, arguments)
        if operation == "library_search" and result.get("hits"):
            return self._desktop_search_paths(arguments["library_id"], result)
        record = self.state / result["library_id"]
        tmp = self.state / uuid.uuid4().hex
        tmp.write_text(json.dumps([str(path), selected.st_dev, selected.st_ino]))
        os.replace(tmp, record)
        return result

    def _ensure_library_online(self, operation: str, arguments: dict):
        if "library_id" not in arguments:
            return None
        item = self.registry.get(arguments["library_id"])
        if not self.restore(item):
            self._roots.pop(Path(item.root_path), None)
            if operation not in ("library_status", "library_cancel", "library_reconcile"):
                raise ValueError("LIBRARY_OFFLINE")
        return item

    def _desktop_retry_failed_complete(self, item, arguments: dict) -> dict | None:
        self.validate_arguments("library_retry", arguments, values=True)
        if not is_retryable_failed_complete_job(self, arguments):
            return None
        if not self._available(Path(item.root_path)) or self.enqueue is None:
            raise ValueError("LIBRARY_INDEX_UNAVAILABLE")
        self.jobs.require_resolved(item.library_id)
        new_job = self.enqueue(item)
        if new_job.library_id != item.library_id:
            raise ValueError("LIBRARY_JOB_MISMATCH")
        return dict(status="OK", job_id=new_job.job_id, state=new_job.state)

    def _cancel_active_live_request(self, arguments: dict) -> None:
        if "job_id" not in arguments:
            return
        with self._active_lock:
            live = self._active_live.get(arguments["job_id"])
        if live is None or getattr(live, "library_id", None) != arguments.get("library_id"):
            return
        active_req = getattr(getattr(live, "client", None), "active_request_id", None)
        if active_req is None:
            return
        try:
            live.cancel_request(active_req)
        except PersonalModelExecutionError as exc:
            if exc.code != "CLIENT_CLOSED":
                raise

    def _owner_startup_error(self) -> str | None:
        if self._owner_startup is None:
            return None
        try:
            error = self._owner_startup.exception(timeout=0.25)
        except TimeoutError:
            return "MODEL_WARMING"
        if error is None:
            return None
        if isinstance(error, PermissionError) or (
            isinstance(error.__cause__, PermissionError)
            and (str(error) == "OWNER_UNAVAILABLE" or getattr(error, "code", None) == "SHARED_OWNER_UNAVAILABLE")
        ):
            return "OWNER_ACCESS_DENIED"
        return "OWNER_UNAVAILABLE" if str(error) == "OWNER_UNAVAILABLE" else "OWNER_START_FAILED"

    def _desktop_search_paths(self, library_id: str, result: dict) -> dict:
        """Resolve desktop labels from the sealed inventory, never the live directory."""
        from .personal_library_publication import completed_generation_with_inventory

        manifest, _, snapshot = completed_generation_with_inventory(self.index, library_id, self.jobs)
        if manifest.sha256 != result["generation"]:
            raise ValueError("STALE_GENERATION")
        entries = index_snapshot_entries(snapshot)
        hits = []
        for hit in result["hits"]:
            entry = entries.get((hit["occurrence_id"], hit["source_revision_id"]))
            if (entry is None or hit.get("source_sha256") not in (None, "", entry.sha256)
                    or hit.get("relative_path") not in (None, "", entry.relative_path)):
                raise ValueError("SOURCE_REVISION_CHANGED")
            hits.append(dict(hit, relative_path=entry.relative_path))
        return dict(result, hits=hits)

    def _desktop_dispatch_online(self, operation: str, arguments: dict) -> dict:
        item = self._ensure_library_online(operation, arguments)
        if operation == "library_playback":
            return self.resolve_moment(arguments, explicit=False)
        if operation == "library_search":
            self.validate_arguments(operation, arguments, values=True)
            if error := self._owner_startup_error():
                return dict(status="UNAVAILABLE", error_code=error)
        if operation == "library_retry":
            retried = self._desktop_retry_failed_complete(item, arguments)
            if retried is not None:
                return retried
        result = super().desktop(operation, arguments)
        if operation == "library_search" and result.get("hits"):
            return self._desktop_search_paths(arguments["library_id"], result)
        if operation == "library_cancel":
            self._cancel_active_live_request(arguments)
        return result

    def desktop(self, operation, arguments):
        if not self._desktop:
            raise ValueError("DESKTOP_REQUIRED")
        if self.allowed is not None:
            self.validate_arguments(operation, arguments, values=True)
        # Check the target library before create/relink can modify registry
        # metadata or the persisted root binding.
        self._enforce_allowed_library_scope(arguments)
        if operation == "library_list" and self.allowed is not None:
            return self._desktop_list_allowed()
        if operation in ("library_create", "library_relink"):
            return self._desktop_create_or_relink(operation, arguments)
        return self._desktop_dispatch_online(operation, arguments)

    def _dispatch(self, op, args, scope):
        result = super()._dispatch(op, args, scope)
        if op == "library_status" and result.get("job_id") and not result.get("error_code"):
            recorded_error = self._read_job_error(result["job_id"])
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

    def _make_preview_sink(self, library_id: str, staging_generation_id: str):
        if self.preview_service is None:
            return None, False
        sink = self.preview_service.make_sink(library_id, generation_id=staging_generation_id)
        return sink, True

    def _handle_live_execution_exception(self, jobs, key: str, live, exc: Exception) -> bool:
        if is_cancellation_model_error(exc, jobs, key):
            jobs.complete_cancellation(key, TerminalExecutionObserver(key, live.execution_id))
            return False
        current_job = jobs.get(key)
        if current_job.state in {"RUNNING", "CANCELLING"}:
            jobs.transition(
                key, "FAILED", error_code=_bounded_job_error_code(exc, "INDEXING_FAILED"),
            )
        raise exc

    def _run_live_index_execution(self, jobs, key: str, plan: tuple) -> bool:
        source, inventory, paths, identity, units, prior_generation = plan
        endpoint = self.client.owner_socket if self.client is not None else self.state / "owner.sock"
        with live_index_execution(jobs, key, endpoint, production_release()) as live:
            with self._active_lock:
                self._active_live[key] = live
            try:
                with open_video_revision(paths, identity, create=True) as store:
                    execute_video_index_job(
                        inventory_root=source, inventory=inventory, job_store=jobs,
                        job_id=key, execution_owner=live, video_store=store, units=units,
                        client=live.client, batch_size=1, prior_generation=prior_generation,
                        cancellation_requested=lambda: jobs.get(key).state == "CANCELLING",
                    )
                finish_video_index_job(paths, identity, source, inventory, jobs, key, live)
                return True
            except IndexingCancelled:
                if live.client.active_request_id is not None:
                    raise
                jobs.complete_cancellation(key, TerminalExecutionObserver(key, live.execution_id))
                return False
            except Exception as exc:
                return self._handle_live_execution_exception(jobs, key, live, exc)
            finally:
                with self._active_lock:
                    self._active_live.pop(key, None)

    def _publish_index_generation(self, source, inventory, jobs, key: str, identity, expected_current):
        try:
            return publish(
                self.index, source, inventory, jobs, key, identity,
                expected_current=expected_current,
            )
        except Exception as exc:
            code = _bounded_job_error_code(exc, "PUBLICATION_FAILED")
            current_job = jobs.get(key)
            if current_job.state == "COMPLETE":
                self._record_job_error(key, code)
            elif current_job.state in {"PREPARING", "RUNNING", "CANCELLING"}:
                jobs.transition(key, "FAILED", error_code=code)
            raise

    def _prepare_index_units(self, source, inventory, jobs, job, staging: tuple):
        tmp_dir, preview_sink = staging
        key = job.job_id
        spec, units = prepare_library(
            source, inventory, tmp_dir,
            lambda: jobs.get(key).state != "PREPARING",
            preview_sink=preview_sink,
        )
        if scan_inventory(source, previous=inventory) != inventory:
            raise ValueError("SOURCE_REVISION_CHANGED")
        identity = build_video_identity(spec)
        paths = video_revision_paths(
            self.index, identity.video_generation_id, identity.video_revision_id,
        )
        queued = jobs.finish_preparation(key, job.execution_id, tuple(u.fingerprint for u in units))
        if queued.state != "QUEUED":
            return None
        return paths, identity, units

    def _discard_unbound_preview(self, library_id: str, staging_generation_id: str, preview_state: dict) -> None:
        if self.preview_service is None:
            return
        if preview_state["staged"] and not preview_state["bound"]:
            with contextlib.suppress(OSError):
                self.preview_service.discard_generation(library_id, staging_generation_id)

    def _await_index_owner(self, jobs, key: str) -> bool:
        # PREPARING can fail or be cancelled without claiming a live model execution.
        while True:
            error = self._owner_startup_error()
            if jobs.get(key).state != "PREPARING":
                return False
            if error is None:
                return True
            if error != "MODEL_WARMING":
                jobs.transition(key, "FAILED", error_code=error)
                return False

    def _run_locked_process(self, source, jobs, job, staging_generation_id: str, preview_state: dict) -> None:
        key = job.job_id
        with WriterLock(self.state / "preparation.lock"), tempfile.TemporaryDirectory(dir=self.state) as tmp:
            inventory = scan_inventory(source)
            from .personal_library_publication import plan_index_refresh
            refresh = plan_index_refresh(self.index, source, inventory, jobs, job)
            if refresh.reused or not self._await_index_owner(jobs, key):
                return
            preview_sink, preview_state["staged"] = self._make_preview_sink(job.library_id, staging_generation_id)
            prepared = self._prepare_index_units(source, inventory, jobs, job, (Path(tmp), preview_sink))
            if prepared is None:
                return
            paths, identity, units = prepared
            plan = (source, inventory, paths, identity, units, refresh.prior_generation)
            if not self._run_live_index_execution(jobs, key, plan):
                return
            manifest = self._publish_index_generation(
                source, inventory, jobs, key, identity, refresh.expected_current,
            )
            if self.preview_service is not None and preview_state["staged"]:
                preview_state["bound"] = bind_preview_generation(
                    self.preview_service, job.library_id, staging_generation_id, manifest.sha256,
                )

    def process(self, source, job):
        jobs = JobStore(self.state / "jobs")
        key = job.job_id
        staging_generation_id = f"pending:{key}"
        preview_state = {"staged": False, "bound": False}
        try:
            self._run_locked_process(source, jobs, job, staging_generation_id, preview_state)
        except Exception as exc:
            record_process_failure(self, jobs, key, exc)
        finally:
            self._discard_unbound_preview(job.library_id, staging_generation_id, preview_state)
            jobs.close()


def resolve_playback(root, occurrence, revision, window, *, stage: Path | None = None, include_identity=False):
    from .personal_production import _assert_source_stable, _open_pinned_source, stream_timing

    path = resolve_relative_media_path(root.path, window)
    fd, before = _open_pinned_source(path)
    copy_dir = None
    try:
        copy_dir, probe_target = stage_playback_target(fd, path, window, stage)
        stream = probe_video_stream(probe_target)
        tb, start = validate_playback_stream(stream, window, stream_timing)
        _assert_source_stable(fd, before)
        return dict(
            status="OK",
            source_path=str(path),
            **({"file_identity": list(before)} if include_identity else {}),
            source_pts=window["start_pts"],
            stream_start_pts=start,
            relative_pts=window["start_pts"] - start,
            timebase_num=tb.numerator,
            timebase_den=tb.denominator,
        )
    finally:
        if copy_dir is not None:
            copy_dir.cleanup()
        os.close(fd)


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
            connect_or_respawn_owner(sock_path, spawn, mps_lock_path)
        else:
            spawn()
        if not healthy():
            raise RuntimeError("OWNER_UNAVAILABLE")


def run_owner(state, config):
    import time
    from .actual_pilot_search_transport import resolve_trusted_global_mps_lock_path
    from .personal_model_controller import PersonalModelController
    from .personal_model_guardian import WorkerGuardian
    from .personal_production import production_worker

    guardian = WorkerGuardian(
        resolve_trusted_global_mps_lock_path(), production_worker, (config,),
        startup_timeout=120, max_rss_bytes=6 * 1024**3,
    )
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


class DeliveryWindowReferenceVerifier:
    """Verify window references against current sealed generations (UIR-R02)."""

    def __init__(self, service: DeliveryService) -> None:
        self._service = service

    def verify(self, candidate) -> object:
        return verify_window_reference(self._service, candidate)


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
        return build_catalog_context(self._service)

    @staticmethod
    def _catalog_metadata(_context, entry):
        if entry.selected_stream_index is None:
            return None
        return dict(
            match_state="MATCHED",
            occurrence_id=entry.occurrence_id,
            revision_id=entry.revision_id,
            source_sha256=entry.source_sha256,
            stream_index=entry.selected_stream_index,
            index_state="INDEXED" if entry.indexed else "UNINDEXED",
        )

    def media_catalog(self, *, filter, limit, offset):
        from .media_catalog_projection import project_media_catalog, validate_catalog_arguments
        validate_catalog_arguments(filter, limit, offset)
        return project_media_catalog(
            self._catalog_context(),
            metadata_lookup=self._catalog_metadata,
            preview_summary=lambda _context: {},
            filter=filter, limit=limit, offset=offset,
        )

    def media_catalog_summary(self):
        from .media_catalog_projection import summarize_media_catalog
        return summarize_media_catalog(
            self._catalog_context(),
            metadata_lookup=self._catalog_metadata,
            preview_summary=lambda _context: {},
        )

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
        from .collections import WindowReferenceCandidate

        if isinstance(hit, WindowReferenceCandidate):
            candidate = hit
        elif isinstance(hit, dict):
            candidate = build_candidate_from_hit_dict(self._service, hit)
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
        return resolve_collection_seek_request(
            self,
            collection_id,
            selection_id,
            playback_resolver=resolve_playback,
        )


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
            owner = ReconcileExecutionOwner(job_id, execution_id, running, lifetime)
            return store.reconcile_interrupted(
                job_id,
                owner,
                library_id=library_id,
                execution_id=execution_id,
                controller_lifetime=lifetime,
                lock_free_confirmed=not running,
                preparation_lock_free=True,
            )
        finally:
            if jobs is None:
                store.close()


def _run_personal_desktop_surface(state, service) -> None:
    from ._query_vector_lru import wrap_session_query_client

    # Cache vectors only. Every search still checks authority and the current publication.
    original = service.client
    session = wrap_session_query_client(original, "desktop-" + uuid.uuid4().hex)
    service.client = session
    try:
        _serve_personal_desktop(state, service)
    finally:
        service.client = original
        if session is not None:
            session.clear_cache()


def _serve_personal_desktop(state, service) -> None:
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
        close_personal_desktop_resources(server, collection_store, service)


def _launch_personal_owner(state) -> None:
    import subprocess
    import sys
    import time

    with open_owner_log(state / "owner.log") as log:
        process = subprocess.Popen(
            [sys.executable, "-P", "-B", "-m", "vip_fvs.personal_delivery", "owner"],
            cwd=state,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
    until = time.monotonic() + 130
    while True:
        if _probe_unix_socket(state / "owner.sock", timeout=1.0):
            return
        if process.poll() is not None or time.monotonic() >= until:
            raise RuntimeError("OWNER_START_FAILED")
        time.sleep(.05)


def _connect_surface_owner(state, client) -> None:
    from .personal_model_ipc import Operation

    ensure_owner(
        state,
        lambda: _launch_personal_owner(state),
        lambda: client._exchange(Operation.HEALTH, (), timeout=5),
    )


def run_surface(
    mode,
    state,
    config,
    allowed,
    *,
    session_policy=None,
    frame_policy: FrameDisclosurePolicy | None = None,
    moment_opener=None,
):
    from .personal_model_client import PersonalModelExecutionClient
    from .personal_library_registry import PersonalLibraryRegistry

    with attached(state):
        with WriterLock.blocking_exclusive(state / "init.lock"):
            registry = PersonalLibraryRegistry(state / "registry")
            jobs = JobStore(state / "jobs")
            (state / "index").mkdir(exist_ok=True, mode=0o700)
        client = PersonalModelExecutionClient(
            state / "owner.sock", production_release(),
            client_id=mode + "-" + uuid.uuid4().hex,
        )
        try:
            if mode == "desktop":
                # A launched owner may still be binding its socket at EOF. Finish
                # the serialized handoff before closing the client or detaching.
                with ThreadPoolExecutor(max_workers=1, thread_name_prefix="vip-owner") as startup:
                    service = DeliveryService(
                        state, registry, jobs, client, allowed=allowed,
                        owner_startup=startup.submit(_connect_surface_owner, state, client),
                    )
                    _run_personal_desktop_surface(state, service)
            elif mode == "mcp":
                _connect_surface_owner(state, client)
                service = DeliveryService(
                    state, registry, jobs, client, allowed=allowed, desktop=False,
                    session_policy=session_policy,
                )
                _run_personal_mcp_surface(
                    service, session_policy=session_policy, frame_policy=frame_policy,
                    moment_opener=moment_opener,
                )
        finally:
            client.close()
            jobs.close()
            registry.close()


def _invoke_personal_mcp_operation(
    state, client, allowed, operation, args, *, session_policy=None, frame_policy=None, moment_opener=None,
):
    from .personal_library_registry import PersonalLibraryRegistry
    from ._query_vector_lru import resolve_session_query_client

    effective_policy = frame_policy if frame_policy is not None else FrameDisclosurePolicy()
    ctx = McpDispatchContext(operation, args, session_policy, effective_policy, moment_opener)
    early = check_personal_mcp_preconditions(ctx)
    if early is not None:
        return early

    effective_client = resolve_session_query_client(client, session_policy)
    db = PersonalLibraryRegistry(state / "registry")
    store = JobStore(state / "jobs")
    try:
        view = DeliveryService(
            state, db, store, effective_client, allowed=allowed, desktop=False,
            session_policy=session_policy,
        )
        ids = [
            item.library_id for item in db.libraries()
            if session_policy.allows_library(item.library_id) and view.is_authorized(item)
        ]
        return dispatch_personal_mcp_view(view, ids, ctx)
    except (ValueError, KeyError) as exc:
        return personal_mcp_error_response(operation, exc)
    finally:
        store.close()
        db.close()


def _build_personal_mcp_server(
    service,
    *,
    session_policy=None,
    frame_policy: FrameDisclosurePolicy | None = None,
    moment_opener=None,
):
    from .mcp_server import _make_server
    from ._query_vector_lru import wrap_session_query_client

    policy = effective_personal_mcp_policy(service, session_policy)
    session_client = wrap_session_query_client(getattr(service, "client", None), policy.session_id)

    def dynamic(operation):
        def invoke(**args):
            return _invoke_personal_mcp_operation(
                service.state,
                session_client,
                service.allowed,
                operation,
                args,
                session_policy=policy, frame_policy=frame_policy, moment_opener=moment_opener,
            )
        return invoke

    ops = personal_mcp_operations(service, policy, frame_policy, moment_opener)
    handlers = {op: dynamic(op) for op in ops}
    attach_personal_mcp_search_extensions(handlers, service, policy, session_client)
    return _make_server(handlers, session_policy=policy), session_client


def _run_personal_mcp_surface(
    service,
    *,
    session_policy=None,
    frame_policy: FrameDisclosurePolicy | None = None,
    moment_opener=None,
) -> None:
    import asyncio
    from .mcp_server import _serve

    server, session_client = _build_personal_mcp_server(
        service,
        session_policy=session_policy,
        frame_policy=frame_policy,
        moment_opener=moment_opener,
    )
    try:
        asyncio.run(_serve(server))
    finally:
        if session_client is not None:
            session_client.clear_cache()


def _release_moment_opener(workspace, release):
    helper = release / "application" / "bin" / "VIPMomentPlayer"
    config_dir = workspace / "config"
    if not helper.is_file() or helper.resolve() != helper:
        return None
    if not os.access(helper, os.X_OK):
        return None
    try:
        read_private_config_text(config_dir, "playback.json")
    except ValueError:
        return None
    from .personal_moment import MomentOpener
    opener = MomentOpener(config_dir / "playback.json", helper)
    return opener if opener.permitted() else None


def main():
    import sys

    os.umask(0o077)
    mode, = sys.argv[1:]
    if mode not in {"desktop", "mcp", "owner"} or "VIP_CP05_FIXTURE" in os.environ:
        raise ValueError("INVALID_PRODUCTION_SURFACE")
    workspace = Path(os.environ["VIP_WORKSPACE"])
    release = Path(os.environ["VIP_RUNTIME_RELEASE_PATH"])
    validate_release_environment(workspace, release, Path(__file__))
    settings, config, allowed = load_production_config_and_settings(workspace)
    state = prepare_private_state_dir(workspace)
    if mode == "owner":
        run_owner(state, config)
        return
    from .portable_catalog import grants
    reader_ids = grants(workspace) if mode == "mcp" and allowed is None else frozenset()
    allow_frames = settings.get("allow_mcp_frame_disclosure") is True
    run_surface(
        mode,
        state,
        config,
        allowed,
        moment_opener=_release_moment_opener(workspace, release) if mode == "mcp" else None,
        session_policy=PersonalMcpSessionPolicy(
            session_id=f"mcp-{uuid.uuid4().hex}",
            allow_all_registered=allowed is not None,
            allowed_library_ids=reader_ids,
            allow_frame_bytes=allow_frames,
        ),
        frame_policy=FrameDisclosurePolicy(allow_frame_disclosure=allow_frames),
    )


if __name__ == "__main__":
    main()
