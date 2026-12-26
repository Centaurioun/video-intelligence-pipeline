"""Bounded multi-worker CPU decode with serialized main-thread embedding and commit."""
from __future__ import annotations

import shutil
import threading
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from persistent_local_index.checkpoints import (
    cleanup_staging_checkpoints,
    purge_source_checkpoints,
)
from persistent_local_index.chunk_runner import (
    DecodedChunk,
    SourceDecodeRequest,
    decode_source_chunks,
    merge_chunk_outputs,
    persist_decoded_chunk,
)
from persistent_local_index.concurrency import (
    ArchiveConcurrencyProfile,
    MemoryWatermarkGate,
)
from persistent_local_index.media import (
    StreamInfo,
    TimeWindow,
    partition_time_windows,
    probe_stream,
)
from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import GenerationPaths, connect_db


@dataclass(frozen=True)
class ConcurrentIndexContext:
    generation: GenerationPaths
    spec: GenerationSpec
    image_embedder: Callable
    profile: ArchiveConcurrencyProfile


@dataclass
class PreparedSource:
    video: Path
    staging: Path
    observation: object | None = None
    initial_fingerprint: tuple[int, int, int, int, int] | None = None
    stream: StreamInfo | None = None
    windows: tuple[TimeWindow, ...] = ()
    decoded_chunks: tuple[DecodedChunk, ...] = ()
    error: Exception | None = None


def _is_already_complete(generation: GenerationPaths, source_sha256: str) -> bool:
    conn = connect_db(generation, readonly=True)
    try:
        existing = conn.execute(
            "SELECT state FROM source_objects WHERE source_sha256=?",
            (source_sha256,),
        ).fetchone()
        return existing is not None and existing["state"] == "COMPLETE"
    finally:
        conn.close()


class _ConcurrentDecodePool:
    def __init__(
        self,
        ctx: ConcurrentIndexContext,
        memory_gate: MemoryWatermarkGate,
    ) -> None:
        self._generation = ctx.generation
        self._spec = ctx.spec
        self._profile = ctx.profile
        self._memory_gate = memory_gate
        self._lock = threading.Lock()
        self._inflight = 0

    def _has_other_inflight(self) -> bool:
        with self._lock:
            return self._inflight > 1

    def _admission_wait(self) -> None:
        self._memory_gate.wait_for_admission(has_other_inflight=self._has_other_inflight)

    def _prepare_body(self, prepared: PreparedSource) -> None:
        import persistent_local_index.indexer as idx_mod

        self._admission_wait()
        prepared.staging.mkdir(parents=True, exist_ok=True)
        snapshot = prepared.staging / "source.snapshot"
        obs, fp = idx_mod._copy_source_snapshot(prepared.video, snapshot)
        prepared.observation = obs
        prepared.initial_fingerprint = fp
        if _is_already_complete(self._generation, obs.source_sha256):
            return
        stream = probe_stream(snapshot)
        windows = partition_time_windows(
            stream.duration_seconds, self._profile.chunk_duration_seconds
        )
        req = SourceDecodeRequest(
            snapshot=snapshot,
            staging=prepared.staging,
            generation=self._generation,
            spec=self._spec,
            source_sha256=obs.source_sha256,
            stream=stream,
            profile=self._profile,
        )
        prepared.stream = stream
        prepared.windows = windows
        prepared.decoded_chunks = decode_source_chunks(
            req, windows, admission_wait=self._admission_wait
        )

    def prepare(self, video: Path) -> PreparedSource:
        staging = self._generation.staging / f"source-{uuid.uuid4().hex[:12]}"
        prepared = PreparedSource(video=Path(video), staging=staging)
        with self._lock:
            self._inflight += 1
        try:
            self._prepare_body(prepared)
        except Exception as exc:  # noqa: BLE001
            prepared.error = exc
        finally:
            with self._lock:
                self._inflight -= 1
        return prepared


def _persist_prepared_chunks(
    req: SourceDecodeRequest,
    decoded_chunks: tuple[DecodedChunk, ...],
    image_embedder: Callable,
    profile: ArchiveConcurrencyProfile,
):
    completed = []
    for decoded in decoded_chunks:
        ckpt = persist_decoded_chunk(req, decoded, image_embedder)
        completed.append(ckpt)
        if profile.on_chunk_complete is not None:
            profile.on_chunk_complete(decoded.window.chunk_index, ckpt)
    return completed


def _commit_prepared_body(prepared: PreparedSource, ctx: ConcurrentIndexContext):
    import persistent_local_index.indexer as idx_mod

    obs = prepared.observation
    fp = prepared.initial_fingerprint
    if obs is not None and fp is not None:
        existing = idx_mod._reuse_if_complete(ctx.generation, ctx.spec, prepared.video, obs, fp)
        if existing is not None:
            return existing
    if prepared.error is not None:
        raise prepared.error
    req = SourceDecodeRequest(
        snapshot=prepared.staging / "source.snapshot",
        staging=prepared.staging,
        generation=ctx.generation,
        spec=ctx.spec,
        source_sha256=obs.source_sha256,
        stream=prepared.stream,
        profile=ctx.profile,
    )
    completed = _persist_prepared_chunks(req, prepared.decoded_chunks, ctx.image_embedder, ctx.profile)
    all_samples, vectors = merge_chunk_outputs(completed)
    result = idx_mod._commit_source_segment(req, obs, fp, all_samples, vectors)
    purge_source_checkpoints(ctx.generation, obs.source_sha256, ctx.spec.space_id)
    return result


def _commit_prepared_source(prepared: PreparedSource, ctx: ConcurrentIndexContext):
    import persistent_local_index.indexer as idx_mod

    source_sha = prepared.observation.source_sha256 if prepared.observation else ""
    try:
        return _commit_prepared_body(prepared, ctx)
    except Exception as exc:  # noqa: BLE001
        return idx_mod._handle_source_failure(ctx.generation, prepared.video, source_sha, exc)
    finally:
        shutil.rmtree(prepared.staging, ignore_errors=True)


class _DecodeQueue:
    def __init__(
        self,
        executor: ThreadPoolExecutor,
        pool: _ConcurrentDecodePool,
        discovered: tuple[Path, ...],
    ) -> None:
        self._executor = executor
        self._pool = pool
        self._discovered = discovered
        self._futures: dict[int, Future[PreparedSource]] = {}
        self._next_submit = 0

    def submit_next(self) -> None:
        if self._next_submit < len(self._discovered):
            idx = self._next_submit
            self._futures[idx] = self._executor.submit(self._pool.prepare, self._discovered[idx])
            self._next_submit += 1

    def pop_result(self, commit_index: int) -> PreparedSource:
        return self._futures.pop(commit_index).result()


def index_inputs_concurrent(
    discovered: tuple[Path, ...],
    ctx: ConcurrentIndexContext,
):
    """Decode up to ``decode_workers`` sources in parallel; embed and commit serially."""
    cleanup_staging_checkpoints(ctx.generation, ttl_seconds=ctx.profile.checkpoint_ttl_seconds)
    memory_gate = MemoryWatermarkGate(
        ctx.profile.rss_high_watermark_bytes,
        ctx.profile.effective_rss_low_watermark_bytes,
        rss_provider=ctx.profile.rss_provider,
    )
    pool = _ConcurrentDecodePool(ctx, memory_gate)
    results = []
    with ThreadPoolExecutor(max_workers=ctx.profile.decode_workers) as executor:
        queue = _DecodeQueue(executor, pool, discovered)
        for _ in range(min(len(discovered), ctx.profile.decode_workers)):
            queue.submit_next()
        for commit_index in range(len(discovered)):
            prepared = queue.pop_result(commit_index)
            results.append(_commit_prepared_source(prepared, ctx))
            memory_gate.notify_released()
            queue.submit_next()
    return tuple(results)
