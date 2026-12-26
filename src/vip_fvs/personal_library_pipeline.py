"""Bounded producer-consumer decode pipeline and multi-window batching for library indexing."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import queue
import threading

import numpy as np

from persistent_local_index.video_persistence import VideoStore, append_video_window
from vip_fvs.eg2_runtime import OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint

from .personal_frame_cache import BundleStoreOptions, FrameBundleSpec
from .personal_library_inventory import InventoryEntry, InventoryRoot, InventorySnapshot, verify_source_stat
from .personal_library_jobs import ExecutionOwner, JobStore
from .personal_model_client import PersonalModelExecutionClient, PersonalModelExecutionError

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


def _unit_receipt(unit) -> ProcessorReceipt:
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


def _group_contiguous_by_source(units: Sequence) -> list[tuple[str, list]]:
    groups: list[tuple[str, list]] = []
    for unit in units:
        sha = unit.entry.sha256
        if groups and groups[-1][0] == sha:
            groups[-1][1].append(unit)
        else:
            groups.append((sha, [unit]))
    return groups


def _item_payload_bytes(payloads: tuple[bytes, ...] | None) -> int:
    if payloads is None:
        return 0
    return sum(len(p) for p in payloads)


def _pack_next_batch(
    items: Sequence[tuple],
    start: int,
    max_windows: int,
    max_decoded_bytes: int,
) -> tuple[list[tuple], int]:
    """Pack up to max_windows consecutive items without exceeding max_decoded_bytes."""
    batch: list[tuple] = []
    total_bytes = 0
    idx = start
    while idx < len(items) and len(batch) < max_windows:
        unit, payloads = items[idx]
        item_bytes = _item_payload_bytes(payloads)
        if batch and total_bytes + item_bytes > max_decoded_bytes:
            break
        batch.append((unit, payloads))
        total_bytes += item_bytes
        idx += 1
    return batch, idx


def _load_unit_payloads(unit, pre_bytes: tuple[bytes, ...] | None) -> tuple[tuple[bytes, ...], bool]:
    from .personal_library_indexing import frame_bytes
    from .personal_production import StagedFrame

    if pre_bytes is not None:
        return pre_bytes, True
    all_staged = all(type(f.payload) is StagedFrame for f in unit.window.frames)
    return tuple(frame_bytes(frame) for frame in unit.window.frames), all_staged


def _prepare_batch_payloads(
    batch_items: Sequence[tuple],
    reusable: dict,
) -> tuple[tuple[tuple[bytes, ...], ...], bool]:
    fresh_payloads: list[tuple[bytes, ...]] = []
    all_staged = True
    for unit, pre_bytes in batch_items:
        if unit.fingerprint in reusable:
            continue
        payloads, unit_staged = _load_unit_payloads(unit, pre_bytes)
        all_staged = all_staged and unit_staged
        fresh_payloads.append(payloads)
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


def _should_retry_mps_budget(ctx: _IndexContext, exc: PersonalModelExecutionError, payload_count: int) -> bool:
    if exc.code != "MPS_BUDGET_EXCEEDED":
        return False
    return payload_count > 1 or ctx.effective_batch_size > 1


def _record_mps_budget_retry(ctx: _IndexContext) -> None:
    ctx.effective_batch_size = 1
    if ctx.diagnostics is not None:
        ctx.diagnostics["mps_budget_retries"] = ctx.diagnostics.get("mps_budget_retries", 0) + 1


def _transition_failed_embed_job(ctx: _IndexContext, exc: PersonalModelExecutionError) -> None:
    if ctx.job_store.get_header(ctx.job_id).state != "RUNNING":
        return
    if exc.code in {"QUEUE_FULL", "RELEASE_MISMATCH", "MPS_BUDGET_EXCEEDED"}:
        ctx.job_store.transition(ctx.job_id, "FAILED", error_code=exc.code)
    else:
        ctx.job_store.transition(ctx.job_id, "INTERRUPTED_UNCERTAIN")


def _handle_embed_error(
    ctx: _IndexContext,
    exc: PersonalModelExecutionError,
    payload_count: int,
) -> bool:
    if _should_retry_mps_budget(ctx, exc, payload_count):
        _record_mps_budget_retry(ctx)
        return True
    _transition_failed_embed_job(ctx, exc)
    return False


def _commit_single_unit(ctx: _IndexContext, unit, vector) -> None:
    from .personal_library_indexing import IndexingCancelled, _confirmed_job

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


def _commit_batch_vectors(ctx: _IndexContext, batch_units: Sequence, vectors: Sequence) -> None:
    from .personal_library_indexing import IndexingError

    if len(vectors) != len(batch_units):
        raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
    for unit, vector in zip(batch_units, vectors, strict=True):
        _commit_single_unit(ctx, unit, vector)


def _verify_batch_stats(ctx: _IndexContext, batch_units: Sequence) -> None:
    for unit in batch_units:
        verify_source_stat(
            ctx.inventory_root,
            unit.entry,
            expected_stat=ctx.stat_by_path.get(unit.entry.relative_path),
        )


def _merge_batch_vectors(batch_units: Sequence, reusable: dict, fresh: Sequence) -> list:
    pending_vecs = iter(fresh)
    result = []
    for unit in batch_units:
        if unit.fingerprint in reusable:
            result.append(reusable[unit.fingerprint])
        else:
            result.append(next(pending_vecs))
    return result


def _invoke_embed_batch(
    ctx: _IndexContext,
    video_payloads: tuple[tuple[bytes, ...], ...],
    all_staged: bool,
) -> list | None:
    if not video_payloads:
        return []
    try:
        return _submit_embed_batch(ctx, video_payloads, all_staged=all_staged)
    except PersonalModelExecutionError as exc:
        if _handle_embed_error(ctx, exc, len(video_payloads)):
            return None
        raise


def _embed_single_batch(ctx: _IndexContext, batch_items: Sequence[tuple]) -> list | None:
    from .personal_library_indexing import IndexingError, _confirmed_job

    batch_units = [u for u, _ in batch_items]
    _verify_batch_stats(ctx, batch_units)
    video_payloads, all_staged = _prepare_batch_payloads(batch_items, ctx.reusable)
    _confirmed_job(ctx.job_store, ctx.job_id, ctx.execution_owner)
    fresh = _invoke_embed_batch(ctx, video_payloads, all_staged)
    if fresh is None:
        return None
    if len(fresh) != len(video_payloads):
        raise IndexingError("SHARED_OWNER_VIDEO_RESULT_COUNT_INVALID")
    return _merge_batch_vectors(batch_units, ctx.reusable, fresh)


def _step_embed_batch(ctx: _IndexContext, items: Sequence[tuple], pos: int) -> int:
    from .personal_library_indexing import IndexingCancelled

    batch_items, next_pos = _pack_next_batch(
        items, pos, ctx.effective_batch_size, ctx.max_decoded_batch_bytes,
    )
    vectors = _embed_single_batch(ctx, batch_items)
    if vectors is None:
        return pos
    if ctx.cancellation_requested():
        raise IndexingCancelled("INDEX_JOB_CANCELLED_AFTER_OWNER_RESPONSE")
    _commit_batch_vectors(ctx, [u for u, _ in batch_items], vectors)
    return next_pos


def _embed_and_commit_items(ctx: _IndexContext, items: Sequence[tuple]) -> None:
    from .personal_library_indexing import IndexingCancelled

    pos = 0
    while pos < len(items):
        if ctx.cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
        pos = _step_embed_batch(ctx, items, pos)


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


def _try_load_pinned_bundle(state: _PipelineState, spec: FrameBundleSpec):
    try:
        return state.frame_cache.load_bundle(spec, pin=True, verify_frames=True)
    except ValueError as exc:
        if str(exc) != "STAGING_DIGEST_MISMATCH":
            raise
        state.frame_cache.invalidate_corrupt_bundle(spec.source_sha256, spec.sampling_policy_id, spec.frame_profile)
        return None


def _load_or_decode_group(
    ctx: _IndexContext,
    state: _PipelineState,
    source_sha: str,
    first_entry: InventoryEntry,
):
    cancel_fn = lambda: _producer_cancelled(ctx, state)
    spec = FrameBundleSpec(source_sha, state.sampling_policy_id, state.frame_profile)
    cached = _try_load_pinned_bundle(state, spec)
    if cached is not None:
        return cached
    decoded = state.decode_fn(
        ctx.inventory_root, first_entry, state.frame_cache.root, cancel_fn, frame_cache=state.frame_cache,
    )
    state.frame_cache.store_bundle(spec, decoded, BundleStoreOptions(pin=True, cancelled=cancel_fn))
    return decoded


def _resolve_group_unit(ctx: _IndexContext, unit, by_fp: dict[str, OrderedVideoWindow]) -> tuple:
    from .personal_library_indexing import frame_bytes

    if unit.fingerprint in ctx.reusable:
        return unit, None
    resolved_win = by_fp.get(unit.fingerprint)
    if resolved_win is None:
        raise ValueError("SOURCE_REVISION_CHANGED")
    return unit, tuple(frame_bytes(f) for f in resolved_win.frames)


def _prepare_group_items(
    ctx: _IndexContext,
    state: _PipelineState,
    group_units: Sequence,
    cached_windows,
) -> tuple[tuple, ...]:
    by_fp = {ordered_video_window_fingerprint(w): w for w in cached_windows}
    prepared: list[tuple] = []
    for unit in group_units:
        if _producer_cancelled(ctx, state):
            raise InterruptedError
        prepared.append(_resolve_group_unit(ctx, unit, by_fp))
    return tuple(prepared)


def _produce_one_group(
    ctx: _IndexContext,
    state: _PipelineState,
    source_sha: str,
    group_units: Sequence,
) -> bool:
    if all(u.fingerprint in ctx.reusable for u in group_units):
        return _put_pipeline_item(ctx, state, ("group", source_sha, False, 0, tuple((u, None) for u in group_units)))
    slots_needed = min(len(group_units), state.max_in_flight_windows)
    acquired = _acquire_window_slots(ctx, state, slots_needed)
    if acquired < slots_needed:
        _release_window_slots(state, acquired)
        return False
    return _decode_and_enqueue_group(ctx, state, (source_sha, group_units), acquired)


def _decode_and_enqueue_group(
    ctx: _IndexContext,
    state: _PipelineState,
    group: tuple[str, Sequence],
    acquired: int,
) -> bool:
    source_sha, group_units = group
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


def _run_producer_groups(ctx: _IndexContext, state: _PipelineState, groups: Sequence[tuple[str, list]]) -> None:
    for source_sha, group_units in groups:
        if _producer_cancelled(ctx, state):
            return
        if not _produce_one_group(ctx, state, source_sha, group_units):
            return


def _run_producer(ctx: _IndexContext, state: _PipelineState, groups: Sequence[tuple[str, list]]) -> None:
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


def _dispatch_pipeline_msg(ctx: _IndexContext, state: _PipelineState, msg: tuple) -> bool:
    if msg[0] == "done":
        return True
    if msg[0] == "error":
        _handle_producer_error(ctx, msg[1])
    _consume_group_msg(ctx, state, msg)
    return False


def _consume_pipeline_loop(ctx: _IndexContext, state: _PipelineState, producer_thread: threading.Thread) -> None:
    from .personal_library_indexing import IndexingCancelled

    while True:
        if ctx.cancellation_requested():
            raise IndexingCancelled("INDEX_JOB_CANCELLED_AT_BATCH_BOUNDARY")
        msg = _poll_pipeline_msg(state, producer_thread)
        if msg is not None and _dispatch_pipeline_msg(ctx, state, msg):
            return


def _run_pipelined_execution(ctx: _IndexContext, remaining: Sequence, state: _PipelineState) -> None:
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
