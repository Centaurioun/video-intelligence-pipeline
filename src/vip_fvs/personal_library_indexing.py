"""Generated-capable library window execution through the CP04 shared owner.

This adapter performs no decoding itself and does not publish library generations.
The caller supplies prepared windows; production decoding/model quality remain
separate qualification activities. Durable video windows use the existing
personal-local persistence contract and generated tests use temporary roots.
"""
from __future__ import annotations

import hashlib
import queue
import threading
import uuid
from contextlib import contextmanager
from pathlib import Path

from .personal_model_ipc import MAX_VIDEO_PAYLOAD_BYTES, ReleaseIdentity
from dataclasses import dataclass
from collections.abc import Callable, Mapping, Sequence

import numpy as np

from persistent_local_index.video_persistence import (
    VideoStore, VideoIdentity, VideoRevisionPaths,
    append_video_window,
    begin_video_finalization,
    recover_video_revision, video_revision_paths,
)
from vip_fvs.eg2_runtime import OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint

from .personal_library_inventory import (
    InventoryEntry,
    InventoryRoot,
    InventorySnapshot,
    verify_source_revision,
    verify_source_stat,
)
from .personal_library_jobs import ExecutionObservation, ExecutionOwner, JobHeader, JobRecord, JobStore
from .personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError

MAX_INDEX_WINDOWS_PER_BATCH = 4
DEFAULT_MAX_IN_FLIGHT_GROUPS = 2
DEFAULT_MAX_IN_FLIGHT_WINDOWS = 16
_PRODUCER_FAILURE_CODES = frozenset({
    "STAGING_EXHAUSTED",
    "SAMPLE_LIMIT_EXCEEDED",
    "UNSUPPORTED_STREAM_TIMING",
    "SOURCE_REVISION_CHANGED",
    "DECODE_FAILED",
    "DECODE_TIMEOUT",
    "UNVERIFIED_NATIVE_TIMING",
    "INVALID_STAGING_FILE",
    "STAGING_DIGEST_MISMATCH",
})


class IndexingError(RuntimeError):
    """A generated indexing unit cannot safely be admitted or persisted."""


class IndexingCancelled(IndexingError):
    """Cancellation was observed at a safe boundary between bounded batches."""


@dataclass(frozen=True, slots=True)
class VideoWindowUnit:
    entry: InventoryEntry
    window: OrderedVideoWindow
    occurrence_bindings: tuple[Mapping[str, object], ...]

    @property
    def fingerprint(self) -> str:
        return ordered_video_window_fingerprint(self.window)


@dataclass
class _IndexContext:
    inventory_root: InventoryRoot
    inventory: InventorySnapshot
    job_store: JobStore
    job_id: str
    execution_owner: ExecutionOwner
    video_store: VideoStore
    client: PersonalModelExecutionClient
    stat_by_path: dict
    references: dict[str, str]
    committed: set[str]
    reusable: dict
    cancellation_requested: Callable[[], bool]
    diagnostics: dict[str, int] | None
    max_decoded_batch_bytes: int
    effective_batch_size: int


@dataclass
class _PipelineState:
    frame_cache: object
    decode_fn: Callable
    group_queue: queue.Queue
    window_budget: threading.Semaphore
    stop_event: threading.Event
    max_in_flight_windows: int
    sampling_policy_id: str
    frame_profile: str


def _confirmed_job(job_store: JobStore, job_id: str, owner: ExecutionOwner) -> JobHeader:
    job = job_store.get_header(job_id)
    if job.state != "RUNNING" or not job.execution_id:
        raise IndexingError("JOB_NOT_RUNNING")
    try:
        observed = owner.inspect(job.job_id, job.execution_id)
    except Exception:
        observed = None
    if (type(observed) is not ExecutionObservation or observed.authority_confirmed is not True
            or observed.running is not True
            or observed.job_id != job.job_id or observed.execution_id != job.execution_id):
        job_store.transition(job_id, "INTERRUPTED_UNCERTAIN")
        raise IndexingError("JOB_EXECUTION_OWNERSHIP_UNCONFIRMED")
    return job


def frame_bytes(frame) -> bytes:
    payload = frame.payload
    if type(payload) is not bytes:
        from .personal_production import StagedFrame
        if type(payload) is not StagedFrame:
            raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")
        try:
            payload = payload.read()
        except (OSError, ValueError) as error:
            raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH") from error
    if hashlib.sha256(payload).hexdigest() != frame.decoded_input_sha256:
        raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")
    return payload


def _unit_receipt(unit: VideoWindowUnit) -> ProcessorReceipt:
    return ProcessorReceipt(
        window_fingerprint=unit.fingerprint,
        frame_ids=tuple(frame.frame_id for frame in unit.window.frames),
        decoded_input_sha256s=tuple(frame.decoded_input_sha256 for frame in unit.window.frames),
        retained_frame_count=len(unit.window.frames),
        output_frame_ids=None,
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )


def _group_contiguous_by_source(units: Sequence[VideoWindowUnit]) -> list[tuple[str, list[VideoWindowUnit]]]:
    groups: list[tuple[str, list[VideoWindowUnit]]] = []
    for unit in units:
        sha = unit.entry.sha256
        if groups and groups[-1][0] == sha:
            groups[-1][1].append(unit)
        else:
            groups.append((sha, [unit]))
    return groups


def _pack_next_batch(
    items: Sequence[tuple[VideoWindowUnit, tuple[bytes, ...] | None]],
    start: int,
    max_windows: int,
    max_decoded_bytes: int,
) -> tuple[list[tuple[VideoWindowUnit, tuple[bytes, ...] | None]], int]:
    """Pack up to max_windows consecutive items without exceeding max_decoded_bytes."""
    batch: list[tuple[VideoWindowUnit, tuple[bytes, ...] | None]] = []
    total_bytes = 0
    idx = start
    while idx < len(items) and len(batch) < max_windows:
        unit, payloads = items[idx]
        item_bytes = sum(len(p) for p in payloads) if payloads is not None else 0
        if batch and total_bytes + item_bytes > max_decoded_bytes:
            break
        batch.append((unit, payloads))
        total_bytes += item_bytes
        idx += 1
    return batch, idx


def _validate_job_preconditions(
    inventory_root: InventoryRoot,
    inventory: InventorySnapshot,
    batch_size: int,
    units: Sequence[VideoWindowUnit],
) -> None:
    if type(inventory_root) is not InventoryRoot or type(inventory) is not InventorySnapshot:
        raise IndexingError("INVENTORY_ROOT_OR_SNAPSHOT_INVALID")
    if inventory_root.library_id != inventory.library_id:
        raise IndexingError("INVENTORY_ROOT_OR_SNAPSHOT_INVALID")
    if type(batch_size) is not int or not 1 <= batch_size <= MAX_INDEX_WINDOWS_PER_BATCH:
        raise IndexingError("INDEX_BATCH_SIZE_INVALID")
    if not units or any(type(unit) is not VideoWindowUnit for unit in units):
        raise IndexingError("INDEX_WINDOW_UNITS_REQUIRED")


def _validate_owner_binding(
    video_store: VideoStore,
    execution_owner: ExecutionOwner,
    client: PersonalModelExecutionClient,
    library_id: str,
) -> bool:
    is_production = video_store.identity.generation["qualification_mode"] != "SYNTHETIC"
    if is_production:
        from .personal_production import production_release, validate_identity
        validate_identity(video_store.identity)
        if type(execution_owner) is not LiveIndexExecution or type(client) is not PersonalModelExecutionClient:
            raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")
        if client._release != production_release():
            raise IndexingError("INDEX_PRODUCTION_OWNER_REQUIRED")
    elif getattr(getattr(client, "_release", None), "production_images", False):
        raise IndexingError("INDEX_PROFILE_MISMATCH")
    if isinstance(execution_owner, LiveIndexExecution):
        if execution_owner.client is not client or execution_owner.library_id != library_id:
            raise IndexingError("JOB_CLIENT_BINDING_MISMATCH")
    return is_production


def _validate_unit_frames(unit: VideoWindowUnit) -> None:
    from .personal_production import StagedFrame

    for frame in unit.window.frames:
        if type(frame.payload) is bytes:
            frame_bytes(frame)
            continue
        if type(frame.payload) is not StagedFrame or frame.payload.digest != frame.decoded_input_sha256:
            raise IndexingError("INDEX_FRAME_DIGEST_MISMATCH")


def _verify_member_binding(
    binding: Mapping[str, object],
    entry: InventoryEntry,
    inventory_root: InventoryRoot,
    state: tuple[dict, dict, set[str]],
) -> None:
    inventory_by_occurrence, stat_by_path, verified_members = state
    member = inventory_by_occurrence.get(binding["occurrence_id"])
    if member is None or member.sha256 != entry.sha256:
        raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
    if member.source_revision_id != binding["source_revision_id"]:
        raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
    if member.occurrence_id not in verified_members:
        verify_source_revision(inventory_root, member)
        verified_members.add(member.occurrence_id)
    else:
        verify_source_stat(inventory_root, member, expected_stat=stat_by_path.get(member.relative_path))


def _validate_single_unit(
    unit: VideoWindowUnit,
    inventory_root: InventoryRoot,
    expected_by_fp: dict,
    state: tuple[dict, dict, set[str]],
) -> str:
    inventory_by_occurrence = state[0]
    _validate_unit_frames(unit)
    fingerprint = unit.fingerprint
    if fingerprint not in expected_by_fp:
        raise IndexingError("INDEX_WINDOW_IDENTITY_INVALID")
    entry = inventory_by_occurrence.get(unit.entry.occurrence_id)
    expected = expected_by_fp[fingerprint]
    if entry != unit.entry or unit.window.source_sha256 != entry.sha256:
        raise IndexingError("INDEX_WINDOW_SOURCE_BINDING_MISMATCH")
    actual_bindings = tuple(dict(b) for b in unit.occurrence_bindings)
    expected_bindings = tuple(dict(b) for b in expected["occurrence_bindings"])
    if actual_bindings != expected_bindings:
        raise IndexingError("INDEX_WINDOW_SOURCE_BINDING_MISMATCH")
    has_primary = any(
        b["occurrence_id"] == entry.occurrence_id and b["source_revision_id"] == entry.source_revision_id
        for b in unit.occurrence_bindings
    )
    if not has_primary:
        raise IndexingError("INDEX_WINDOW_REVISION_BINDING_MISMATCH")
    for binding in unit.occurrence_bindings:
        _verify_member_binding(binding, entry, inventory_root, state)
    return fingerprint


def _validate_and_index_units(
    units: Sequence[VideoWindowUnit],
    inventory_root: InventoryRoot,
    inventory: InventorySnapshot,
    video_store: VideoStore,
) -> tuple[dict[str, VideoWindowUnit], tuple[str, ...]]:
    inventory_by_occurrence = {entry.occurrence_id: entry for entry in inventory.entries}
    stat_by_path = getattr(inventory, "_stat_by_path", {})
    state = (inventory_by_occurrence, stat_by_path, set())
    expected_by_fp = {item["window_fingerprint"]: item for item in video_store.identity.expected_coverage}
    units_by_fp: dict[str, VideoWindowUnit] = {}
    for unit in units:
        fingerprint = _validate_single_unit(unit, inventory_root, expected_by_fp, state)
        if fingerprint in units_by_fp:
            raise IndexingError("INDEX_WINDOW_IDENTITY_INVALID")
        units_by_fp[fingerprint] = unit
    ordered_fps = tuple(item["window_fingerprint"] for item in video_store.identity.expected_coverage)
    if set(units_by_fp) != set(ordered_fps):
        raise IndexingError("INDEX_WINDOW_COVERAGE_MISMATCH")
    return units_by_fp, ordered_fps


def _reconcile_one_unit(
    ctx: _IndexContext,
    unit: VideoWindowUnit,
    fingerprint: str,
    completed_set: set[str],
) -> bool:
    verify_source_stat(
        ctx.inventory_root,
        unit.entry,
        expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
    )
    if fingerprint in ctx.committed and fingerprint not in completed_set:
        ctx.job_store.checkpoint_unit(ctx.job_id, fingerprint, artifact_ref=ctx.references[fingerprint])
        return False
    return fingerprint not in ctx.committed


def _reconcile_remaining_units(
    ctx: _IndexContext,
    units_by_fp: dict[str, VideoWindowUnit],
    ordered_fps: tuple[str, ...],
    completed_unit_ids: Sequence[str],
) -> list[VideoWindowUnit]:
    completed_set = set(completed_unit_ids)
    return [
        units_by_fp[fp]
        for fp in ordered_fps
        if _reconcile_one_unit(ctx, units_by_fp[fp], fp, completed_set)
    ]


def _prepare_batch_payloads(
    batch_items: Sequence[tuple[VideoWindowUnit, tuple[bytes, ...] | None]],
    reusable: dict,
) -> tuple[tuple[tuple[bytes, ...], ...], bool]:
    from .personal_production import StagedFrame

    fresh_payloads: list[tuple[bytes, ...]] = []
    all_staged = True
    for unit, pre_bytes in batch_items:
        if unit.fingerprint in reusable:
            continue
        if pre_bytes is not None:
            fresh_payloads.append(pre_bytes)
            continue
        if not all(type(f.payload) is StagedFrame for f in unit.window.frames):
            all_staged = False
        fresh_payloads.append(tuple(frame_bytes(frame) for frame in unit.window.frames))
    return tuple(fresh_payloads), all_staged


def _submit_embed_batch(
    ctx: _IndexContext,
    video_payloads: tuple[tuple[bytes, ...], ...],
    *,
    all_staged: bool,
) -> list[list[float]]:
    if ctx.diagnostics is not None:
        ctx.diagnostics["batches_submitted"] = ctx.diagnostics.get("batches_submitted", 0) + 1
    if isinstance(ctx.client, PersonalModelExecutionClient):
        return ctx.client.embed_videos(video_payloads, timeout=120.0, prevalidated=all_staged)
    return ctx.client.embed_videos(video_payloads, timeout=120.0)


def _handle_embed_error(
    ctx: _IndexContext,
    exc: PersonalModelExecutionError,
    payload_count: int,
) -> bool:
    if exc.code == "MPS_BUDGET_EXCEEDED" and (payload_count > 1 or ctx.effective_batch_size > 1):
        ctx.effective_batch_size = 1
        if ctx.diagnostics is not None:
            ctx.diagnostics["mps_budget_retries"] = ctx.diagnostics.get("mps_budget_retries", 0) + 1
        return True
    if ctx.job_store.get_header(ctx.job_id).state == "RUNNING":
        if exc.code in {"QUEUE_FULL", "RELEASE_MISMATCH", "MPS_BUDGET_EXCEEDED"}:
            ctx.job_store.transition(ctx.job_id, "FAILED", error_code=exc.code)
        else:
            ctx.job_store.transition(ctx.job_id, "INTERRUPTED_UNCERTAIN")
    return False


def _commit_batch_vectors(
    ctx: _IndexContext,
    batch_units: Sequence[VideoWindowUnit],
    vectors: Sequence,
) -> None:
    if len(vectors) != len(batch_units):
        raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
    for unit, vector in zip(batch_units, vectors, strict=True):
        if ctx.cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_BEFORE_WINDOW_COMMIT")
        verify_source_stat(
            ctx.inventory_root,
            unit.entry,
            expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
        )
        _confirmed_job(ctx.job_store, ctx.job_id, ctx.execution_owner)
        append_video_window(
            ctx.video_store,
            unit.window,
            _unit_receipt(unit),
            unit.occurrence_bindings,
            np.asarray(vector, dtype=np.float32),
        )
        ctx.job_store.checkpoint_unit(ctx.job_id, unit.fingerprint, artifact_ref=ctx.references[unit.fingerprint])
        ctx.committed.add(unit.fingerprint)


def _embed_single_batch(
    ctx: _IndexContext,
    batch_items: Sequence[tuple[VideoWindowUnit, tuple[bytes, ...] | None]],
) -> list | None:
    batch_units = [u for u, _ in batch_items]
    for unit in batch_units:
        verify_source_stat(
            ctx.inventory_root,
            unit.entry,
            expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
        )
    video_payloads, all_staged = _prepare_batch_payloads(batch_items, ctx.reusable)
    _confirmed_job(ctx.job_store, ctx.job_id, ctx.execution_owner)
    try:
        fresh = _submit_embed_batch(ctx, video_payloads, all_staged=all_staged) if video_payloads else []
    except PersonalModelExecutionError as exc:
        if _handle_embed_error(ctx, exc, len(video_payloads)):
            return None
        raise
    if len(fresh) != len(video_payloads):
        raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
    pending_vecs = iter(fresh)
    return [ctx.reusable[u.fingerprint] if u.fingerprint in ctx.reusable else next(pending_vecs) for u in batch_units]


def _embed_and_commit_items(
    ctx: _IndexContext,
    items: Sequence[tuple[VideoWindowUnit, tuple[bytes, ...] | None]],
) -> None:
    pos = 0
    while pos < len(items):
        if ctx.cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
        batch_items, next_pos = _pack_next_batch(
            items, pos, ctx.effective_batch_size, ctx.max_decoded_batch_bytes,
        )
        vectors = _embed_single_batch(ctx, batch_items)
        if vectors is None:
            continue
        if ctx.cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AFTER_OWNER_RESPONSE")
        _commit_batch_vectors(ctx, [u for u, _ in batch_items], vectors)
        pos = next_pos


def _producer_cancelled(ctx: _IndexContext, state: _PipelineState) -> bool:
    return state.stop_event.is_set() or ctx.cancellation_requested()


def _try_put_once(ctx: _IndexContext, state: _PipelineState, item: object) -> bool | None:
    try:
        state.group_queue.put(item, timeout=0.05)
        return True
    except queue.Full:
        if ctx.cancellation_requested():
            state.stop_event.set()
            return False
        return None


def _put_pipeline_item(ctx: _IndexContext, state: _PipelineState, item: object) -> bool:
    while not state.stop_event.is_set():
        result = _try_put_once(ctx, state, item)
        if result is not None:
            return result
    return False


def _acquire_window_slots(ctx: _IndexContext, state: _PipelineState, count: int) -> int:
    acquired = 0
    while acquired < count:
        if _producer_cancelled(ctx, state):
            return acquired
        if state.window_budget.acquire(timeout=0.05):
            acquired += 1
    return acquired


def _release_window_slots(state: _PipelineState, count: int) -> None:
    for _ in range(count):
        state.window_budget.release()


def _unpin_group_resources(state: _PipelineState, source_sha: str, pinned: bool, acquired: int) -> None:
    if pinned:
        state.frame_cache.unpin_bundle(source_sha, state.sampling_policy_id, state.frame_profile, committed=False)
    _release_window_slots(state, acquired)


def _load_or_decode_group(
    ctx: _IndexContext,
    state: _PipelineState,
    source_sha: str,
    first_entry: InventoryEntry,
):
    cancel_fn = lambda: _producer_cancelled(ctx, state)
    cached = None
    try:
        cached = state.frame_cache.load_bundle(
            source_sha, state.sampling_policy_id, state.frame_profile, pin=True, verify_frames=True,
        )
    except ValueError as exc:
        if str(exc) != "STAGING_DIGEST_MISMATCH":
            raise
        state.frame_cache.invalidate_corrupt_bundle(source_sha, state.sampling_policy_id, state.frame_profile)
    if cached is not None:
        return cached
    decoded = state.decode_fn(
        ctx.inventory_root, first_entry, state.frame_cache.root, cancel_fn, frame_cache=state.frame_cache,
    )
    state.frame_cache.store_bundle(
        source_sha, state.sampling_policy_id, state.frame_profile, decoded, pin=True, cancelled=cancel_fn,
    )
    return decoded


def _prepare_group_items(
    ctx: _IndexContext,
    state: _PipelineState,
    group_units: Sequence[VideoWindowUnit],
    cached_windows,
) -> tuple[tuple[VideoWindowUnit, tuple[bytes, ...] | None], ...]:
    by_fp = {ordered_video_window_fingerprint(w): w for w in cached_windows}
    prepared: list[tuple[VideoWindowUnit, tuple[bytes, ...] | None]] = []
    for unit in group_units:
        if _producer_cancelled(ctx, state):
            raise InterruptedError
        if unit.fingerprint in ctx.reusable:
            prepared.append((unit, None))
            continue
        resolved_win = by_fp.get(unit.fingerprint)
        if resolved_win is None:
            raise ValueError("SOURCE_REVISION_CHANGED")
        prepared.append((unit, tuple(frame_bytes(f) for f in resolved_win.frames)))
    return tuple(prepared)


def _produce_one_group(
    ctx: _IndexContext,
    state: _PipelineState,
    source_sha: str,
    group_units: Sequence[VideoWindowUnit],
) -> bool:
    if all(u.fingerprint in ctx.reusable for u in group_units):
        return _put_pipeline_item(ctx, state, ("group", source_sha, False, 0, tuple((u, None) for u in group_units)))
    slots_needed = min(len(group_units), state.max_in_flight_windows)
    acquired = _acquire_window_slots(ctx, state, slots_needed)
    if acquired < slots_needed:
        _release_window_slots(state, acquired)
        return False
    pinned = False
    try:
        cached_windows = _load_or_decode_group(ctx, state, source_sha, group_units[0].entry)
        pinned = True
        prepared = _prepare_group_items(ctx, state, group_units, cached_windows)
        if not _put_pipeline_item(ctx, state, ("group", source_sha, pinned, acquired, prepared)):
            _unpin_group_resources(state, source_sha, pinned, acquired)
            return False
        return True
    except Exception:
        _unpin_group_resources(state, source_sha, pinned, acquired)
        raise


def _run_producer_groups(
    ctx: _IndexContext,
    state: _PipelineState,
    groups: Sequence[tuple[str, list[VideoWindowUnit]]],
) -> None:
    for source_sha, group_units in groups:
        if _producer_cancelled(ctx, state):
            return
        if not _produce_one_group(ctx, state, source_sha, group_units):
            return


def _run_producer(
    ctx: _IndexContext,
    state: _PipelineState,
    groups: Sequence[tuple[str, list[VideoWindowUnit]]],
) -> None:
    try:
        _run_producer_groups(ctx, state, groups)
    except InterruptedError:
        return
    except Exception as exc:
        _put_pipeline_item(ctx, state, ("error", exc))
    finally:
        if not state.stop_event.is_set():
            _put_pipeline_item(ctx, state, ("done",))


def _handle_producer_error(ctx: _IndexContext, exc: Exception) -> None:
    code = str(exc)
    if isinstance(exc, TimeoutError) and not code:
        code = "DECODE_TIMEOUT"
    if code in _PRODUCER_FAILURE_CODES and ctx.job_store.get_header(ctx.job_id).state == "RUNNING":
        ctx.job_store.transition(ctx.job_id, "FAILED", error_code=code)
    raise exc


def _consume_group_msg(ctx: _IndexContext, state: _PipelineState, msg: tuple) -> None:
    _, source_sha, pinned, acquired, items = msg
    group_committed = False
    try:
        _embed_and_commit_items(ctx, items)
        group_committed = True
    finally:
        if pinned:
            state.frame_cache.unpin_bundle(
                source_sha, state.sampling_policy_id, state.frame_profile, committed=group_committed,
            )
        _release_window_slots(state, acquired)


def _drain_pipeline_queue(state: _PipelineState) -> None:
    while True:
        try:
            leftover = state.group_queue.get_nowait()
        except queue.Empty:
            return
        if leftover and leftover[0] == "group":
            _, l_sha, l_pinned, l_acquired, _ = leftover
            _unpin_group_resources(state, l_sha, l_pinned, l_acquired)


def _poll_pipeline_msg(state: _PipelineState, producer_thread: threading.Thread) -> tuple | None:
    try:
        return state.group_queue.get(timeout=0.05)
    except queue.Empty:
        return ("done",) if not producer_thread.is_alive() else None


def _consume_pipeline_loop(ctx: _IndexContext, state: _PipelineState, producer_thread: threading.Thread) -> None:
    while True:
        if ctx.cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
        msg = _poll_pipeline_msg(state, producer_thread)
        if msg is None:
            continue
        if msg[0] == "done":
            return
        if msg[0] == "error":
            _handle_producer_error(ctx, msg[1])
        _consume_group_msg(ctx, state, msg)


def _run_pipelined_execution(
    ctx: _IndexContext,
    remaining: Sequence[VideoWindowUnit],
    state: _PipelineState,
) -> None:
    groups = _group_contiguous_by_source(remaining)
    producer_thread = threading.Thread(
        target=_run_producer,
        args=(ctx, state, groups),
        name=f"vip-decode-producer-{ctx.job_id[:8]}",
        daemon=True,
    )
    producer_thread.start()
    try:
        _consume_pipeline_loop(ctx, state, producer_thread)
    finally:
        state.stop_event.set()
        if hasattr(state.frame_cache, "notify_cancelled"):
            state.frame_cache.notify_cancelled()
        _drain_pipeline_queue(state)
        producer_thread.join(timeout=30.0)


def _build_pipeline_state(
    frame_cache: object,
    decode_fn: Callable | None,
    max_in_flight_groups: int,
    max_in_flight_windows: int,
) -> _PipelineState:
    from .personal_production import FRAME_PROFILE, SAMPLING, decode_windows as _default_decode

    bounded_windows = max(1, max_in_flight_windows)
    return _PipelineState(
        frame_cache=frame_cache,
        decode_fn=decode_fn if decode_fn is not None else _default_decode,
        group_queue=queue.Queue(maxsize=max(1, max_in_flight_groups)),
        window_budget=threading.Semaphore(bounded_windows),
        stop_event=threading.Event(),
        max_in_flight_windows=bounded_windows,
        sampling_policy_id=SAMPLING,
        frame_profile=FRAME_PROFILE,
    )


def _verify_preseal_sources(ctx: _IndexContext, units: Sequence[VideoWindowUnit]) -> None:
    preseal_verified: set[str] = set()
    for unit in units:
        if unit.entry.occurrence_id not in preseal_verified:
            verify_source_revision(ctx.inventory_root, unit.entry)
            preseal_verified.add(unit.entry.occurrence_id)
        else:
            verify_source_stat(
                ctx.inventory_root,
                unit.entry,
                expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
            )


def _load_reusable_windows(
    video_store: VideoStore,
    job: JobRecord,
    job_store: JobStore,
    prior_generation: str | None,
) -> dict:
    if prior_generation is None:
        return {}
    from .personal_library_publication import reusable_windows

    return reusable_windows(
        video_store.paths.root.parents[2], job.library_id, job_store, video_store.identity, prior_generation,
    )


def _recover_job_state(
    video_store: VideoStore,
    job_store: JobStore,
    job_id: str,
    units_by_fp: dict[str, VideoWindowUnit],
) -> tuple[JobRecord, set[str], dict[str, str]]:
    if set(job_store.declared_unit_ids(job_id)) != set(units_by_fp):
        raise IndexingError("JOB_DECLARED_UNITS_MISMATCH")
    recover_video_revision(video_store)
    connection = video_store.require_writer()
    committed = {row[0] for row in connection.execute("SELECT window_fingerprint FROM video_windows")}
    job = job_store.get(job_id)
    if not set(job.completed_unit_ids).issubset(committed) or not set(job.completed_unit_ids).issubset(units_by_fp):
        raise IndexingError("JOB_CHECKPOINT_WITHOUT_COMMITTED_WINDOW")
    references = _references(video_store.identity)
    if any(references.get(key) != value for key, value in job_store.checkpoint_refs(job_id).items()):
        raise IndexingError("JOB_CHECKPOINT_REVISION_MISMATCH")
    return job, committed, references


def execute_video_index_job(
    *,
    inventory_root: InventoryRoot,
    inventory: InventorySnapshot,
    job_store: JobStore,
    job_id: str,
    execution_owner: ExecutionOwner,
    video_store: VideoStore,
    units: Sequence[VideoWindowUnit],
    client: PersonalModelExecutionClient,
    batch_size: int = MAX_INDEX_WINDOWS_PER_BATCH,
    prior_generation: str | None = None,
    cancellation_requested: Callable[[], bool] = lambda: False,
    frame_cache: object | None = None,
    decode_fn: Callable | None = None,
    max_in_flight_groups: int = DEFAULT_MAX_IN_FLIGHT_GROUPS,
    max_in_flight_windows: int = DEFAULT_MAX_IN_FLIGHT_WINDOWS,
    diagnostics: dict[str, int] | None = None,
) -> JobRecord:
    """Embed and persist declared source windows with revalidation and checkpoints.

    Each shared-owner request contains at most four windows and at most sixteen
    encoded frames per window (enforced by the IPC contract). A batch returns
    before another begins, allowing the Controller's round-robin scheduler to
    admit interactive search between indexing batches.
    """
    _validate_job_preconditions(inventory_root, inventory, batch_size, units)
    job_header = _confirmed_job(job_store, job_id, execution_owner)
    if job_header.library_id != inventory.library_id or job_header.total_units != len(units):
        raise IndexingError("JOB_INVENTORY_BINDING_MISMATCH")
    is_production = _validate_owner_binding(video_store, execution_owner, client, job_header.library_id)
    units_by_fp, ordered_fps = _validate_and_index_units(units, inventory_root, inventory, video_store)
    job, committed, references = _recover_job_state(video_store, job_store, job_id, units_by_fp)
    if diagnostics is not None:
        diagnostics.setdefault("mps_budget_retries", 0)
        diagnostics.setdefault("batches_submitted", 0)
    ctx = _IndexContext(
        inventory_root=inventory_root,
        inventory=inventory,
        job_store=job_store,
        job_id=job_id,
        execution_owner=execution_owner,
        video_store=video_store,
        client=client,
        stat_by_path=getattr(inventory, "_stat_by_path", {}),
        references=references,
        committed=committed,
        reusable=_load_reusable_windows(video_store, job, job_store, prior_generation),
        cancellation_requested=cancellation_requested,
        diagnostics=diagnostics,
        max_decoded_batch_bytes=(4 << 20) if is_production else MAX_VIDEO_PAYLOAD_BYTES,
        effective_batch_size=batch_size,
    )
    remaining = _reconcile_remaining_units(ctx, units_by_fp, ordered_fps, job.completed_unit_ids)
    if frame_cache is not None and remaining:
        state = _build_pipeline_state(frame_cache, decode_fn, max_in_flight_groups, max_in_flight_windows)
        _run_pipelined_execution(ctx, remaining, state)
    else:
        _embed_and_commit_items(ctx, [(u, None) for u in remaining])
    job = job_store.get(job_id)
    if job.completed_units != job.total_units:
        raise IndexingError("INDEX_JOB_CHECKPOINTS_INCOMPLETE")
    _verify_preseal_sources(ctx, units)
    _confirmed_job(job_store, job_id, execution_owner)
    if cancellation_requested():
        raise IndexingCancelled("INDEX_JOB_CANCELLED_BEFORE_FINALIZATION")
    begin_video_finalization(video_store)
    return job


def _references(identity: VideoIdentity) -> dict[str, str]:
    return {item["window_fingerprint"]: f"{identity.immutable_manifest_sha256}:{ordinal}:{item['window_fingerprint']}"
            for ordinal, item in enumerate(identity.expected_coverage)}


def finish_video_index_job(paths: VideoRevisionPaths, identity: VideoIdentity,
                           root: InventoryRoot, inventory: InventorySnapshot,
                           jobs: JobStore, job_id: str, owner: ExecutionOwner) -> JobRecord:
    """Resume sealing after the writer has released the revision lock."""
    from persistent_local_index.video_persistence import resume_video_finalization

    job = _confirmed_job(jobs, job_id, owner)
    if identity.generation["qualification_mode"] != "SYNTHETIC":
        from .personal_production import validate_identity
        validate_identity(identity)
    if (job.library_id != inventory.library_id or root.library_id != job.library_id
            or jobs.checkpoint_refs(job_id) != _references(identity)):
        raise IndexingError("JOB_SEAL_BINDING_MISMATCH")
    if paths != video_revision_paths(paths.root.parent.parent.parent, identity.video_generation_id,
                                     identity.video_revision_id):
        raise IndexingError("JOB_SEAL_PATH_MISMATCH")
    entries = {entry.occurrence_id: entry for entry in inventory.entries}

    def verify_members():
        for member in identity.declared_inventory:
            entry = entries.get(member["occurrence_id"])
            if (entry is None or entry.sha256 != member["source_sha256"]
                    or entry.source_revision_id != member["source_revision_id"]):
                raise IndexingError("JOB_SEAL_SOURCE_MISMATCH")
            verify_source_revision(root, entry)

    verify_members()
    seal = resume_video_finalization(paths, identity)
    if seal["coverage_state"] != "COMPLETE":
        raise IndexingError("JOB_SEAL_INCOMPLETE")
    verify_members()
    _confirmed_job(jobs, job_id, owner)
    return jobs.transition(job_id, "COMPLETE")


@dataclass
class LiveIndexExecution:
    library_id: str
    job_id: str
    execution_id: str
    client: PersonalModelExecutionClient
    active: bool = True

    def inspect(self, job_id: str, execution_id: str) -> ExecutionObservation:
        matches = self.active and (job_id, execution_id) == (self.job_id, self.execution_id)
        return ExecutionObservation(matches, job_id, execution_id, running=matches)

    def cancel_request(self, request_id: str) -> bool:
        return (self.active and request_id == self.client.active_request_id
                and self.client.cancel(request_id, timeout=2))


@contextmanager
def live_index_execution(jobs: JobStore, job_id: str, socket_path: Path, release: ReleaseIdentity):
    """Claim only a queued job. Dropping a client cannot prove worker exit."""
    execution_id = uuid.uuid4().hex
    job = jobs.transition(job_id, "RUNNING", execution_id=execution_id)
    live = None
    try:
        client = PersonalModelExecutionClient(socket_path, release, client_id="index-" + execution_id)
        live = LiveIndexExecution(job.library_id, job_id, execution_id, client)
        yield live
    finally:
        if live is not None:
            live.active = False
            live.client.close()
        current = jobs.get_header(job_id)
        if current.execution_id == execution_id and current.state in {"RUNNING", "CANCELLING"}:
            jobs.transition(job_id, "INTERRUPTED_UNCERTAIN")
