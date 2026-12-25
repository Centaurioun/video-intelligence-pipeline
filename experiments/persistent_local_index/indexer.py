"""Discovery, digest reuse/change logic, staging, per-source commit and resume.

Authority: approved design sections 7, 8, 13.1 and plan Task 5.

v1 uses exactly **one writer** for the whole indexing invocation.  Within that
lock, a stale vector tail / stale manifest mirror is repaired before any source
is processed, and every expensive step (decode, thumbnail, embedding) is serial.

Per-source ordering (design section 8) is preserved exactly:

1. copy the locator into a private source snapshot and compute its SHA-256;
2. probe stream metadata without full-frame enumeration from that snapshot;
3. one-pass measured-PTS sampling into source staging from that snapshot;
4. thumbnails in source staging;
5. local image embeddings, L2-normalized;
6. append staged vector bytes to ``vectors.f32`` and fsync;
7. in ONE SQLite transaction: insert samples, record ``[row_start,row_end)``,
   advance committed counts, move the location association, promote COMPLETE,
   and recompute old-digest activity;
8. atomically refresh the manifest committed-row mirror;
9. publish thumbnails via ``os.replace``;
10. remove staging.

A thumbnail publication failure after commit leaves the source COMPLETE, because
a missing thumbnail is a regenerable cache defect, not evidence rollback.
"""
from __future__ import annotations

import gc
import os
import resource
import shutil
import sys
import threading
import time
import traceback
import uuid
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from persistent_local_index.checkpoints import (
    CheckpointPolicy,
    DEFAULT_CHECKPOINT_TTL_SECONDS,
    DEFAULT_CHUNK_DURATION_SECONDS,
    DEFAULT_MAX_STAGING_BYTES,
    LoadedChunkCheckpoint,
    cleanup_staging_checkpoints,
    load_and_verify_chunk_checkpoint,
    purge_source_checkpoints,
    write_chunk_checkpoint,
)
from persistent_local_index.embedding import embed_images as _embedding_embed_images
from persistent_local_index.media import (
    RawSampledFrame,
    StreamInfo,
    TimeWindow,
    make_thumbnail,
    make_thumbnail_from_image,
    partition_time_windows,
    probe_stream,
    sample_one_pass as _media_sample_one_pass,
    sha256_file,
    stream_sampled_frames,
)
sample_one_pass = _media_sample_one_pass
from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
    reconcile_vector_tail,
)
from persistent_local_index.siglip2_native import (
    authentic_session_matches_space, is_loader_issued_authentic_session,
)
from persistent_local_index.siglip2_native import AuthenticSiglip2Session

#: Only these container extensions are discovered.  Never widen implicitly.
ALLOWED_EXTENSIONS = (".mp4", ".mov", ".m4v", ".mkv")

MAX_DECODE_WORKERS = 16


def _current_process_rss_bytes() -> int:
    """Best-effort current process RSS in bytes (Linux /proc/self/statm, fallback ru_maxrss)."""
    statm = Path("/proc/self/statm")
    if statm.is_file():
        try:
            parts = statm.read_text(encoding="utf-8").split()
            if len(parts) >= 2:
                return int(parts[1]) * os.sysconf("SC_PAGE_SIZE")
        except (OSError, ValueError):
            pass
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS reports ru_maxrss in bytes; Linux reports KiB.
    return int(usage if sys.platform == "darwin" else usage * 1024)


@dataclass(frozen=True)
class ArchiveConcurrencyProfile:
    """Bounded archive concurrency and checkpointing profile.

    ``embed_workers`` is strictly pinned to ``1`` so an ``AuthenticSiglip2Session``
    (or PyTorch MPS backend) is never shared across concurrent threads.
    """

    decode_workers: int = 1
    embed_workers: int = 1
    frame_queue_maxsize: int = 16
    batch_size: int = 8
    chunk_duration_seconds: float | None = DEFAULT_CHUNK_DURATION_SECONDS
    rss_high_watermark_bytes: int | None = None
    rss_low_watermark_bytes: int | None = None
    max_staging_bytes: int = DEFAULT_MAX_STAGING_BYTES
    checkpoint_ttl_seconds: float = DEFAULT_CHECKPOINT_TTL_SECONDS
    rss_provider: Callable[[], int] | None = None

    def __post_init__(self) -> None:
        if (
            isinstance(self.decode_workers, bool)
            or not isinstance(self.decode_workers, int)
            or not (1 <= self.decode_workers <= MAX_DECODE_WORKERS)
        ):
            raise ValueError(
                f"INVALID_DECODE_WORKERS:{self.decode_workers!r}:must_be_in_1..{MAX_DECODE_WORKERS}"
            )
        if isinstance(self.embed_workers, bool) or self.embed_workers != 1:
            raise ValueError("EMBED_WORKERS_MUST_BE_ONE")
        if (
            isinstance(self.frame_queue_maxsize, bool)
            or not isinstance(self.frame_queue_maxsize, int)
            or self.frame_queue_maxsize < 1
        ):
            raise ValueError(f"INVALID_FRAME_QUEUE_MAXSIZE:{self.frame_queue_maxsize!r}")
        if (
            isinstance(self.batch_size, bool)
            or not isinstance(self.batch_size, int)
            or self.batch_size < 1
        ):
            raise ValueError(f"INVALID_BATCH_SIZE:{self.batch_size!r}")
        if self.rss_high_watermark_bytes is not None:
            if (
                isinstance(self.rss_high_watermark_bytes, bool)
                or not isinstance(self.rss_high_watermark_bytes, int)
                or self.rss_high_watermark_bytes <= 0
            ):
                raise ValueError(
                    f"INVALID_RSS_HIGH_WATERMARK:{self.rss_high_watermark_bytes!r}"
                )
        if self.rss_low_watermark_bytes is not None:
            if (
                isinstance(self.rss_low_watermark_bytes, bool)
                or not isinstance(self.rss_low_watermark_bytes, int)
                or self.rss_low_watermark_bytes <= 0
            ):
                raise ValueError(
                    f"INVALID_RSS_LOW_WATERMARK:{self.rss_low_watermark_bytes!r}"
                )
            if (
                self.rss_high_watermark_bytes is not None
                and self.rss_low_watermark_bytes > self.rss_high_watermark_bytes
            ):
                raise ValueError("RSS_LOW_WATERMARK_EXCEEDS_HIGH_WATERMARK")
        # Validate checkpoint policy bounds immediately.
        self.checkpoint_policy()

    def checkpoint_policy(self) -> CheckpointPolicy:
        return CheckpointPolicy(
            chunk_duration_seconds=self.chunk_duration_seconds,
            max_staging_bytes=self.max_staging_bytes,
            checkpoint_ttl_seconds=self.checkpoint_ttl_seconds,
        )

    @property
    def effective_rss_low_watermark_bytes(self) -> int | None:
        if self.rss_high_watermark_bytes is None:
            return None
        if self.rss_low_watermark_bytes is not None:
            return self.rss_low_watermark_bytes
        return max(1, int(self.rss_high_watermark_bytes * 0.8))


class MemoryWatermarkGate:
    """Admission gate that pauses decode workers when RSS exceeds the high watermark."""

    def __init__(
        self,
        high_watermark_bytes: int | None,
        low_watermark_bytes: int | None = None,
        *,
        rss_provider: Callable[[], int] | None = None,
        poll_interval_seconds: float = 0.01,
        max_wait_seconds: float = 1.0,
    ) -> None:
        self.high_watermark_bytes = high_watermark_bytes
        self.low_watermark_bytes = (
            low_watermark_bytes
            if low_watermark_bytes is not None
            else (max(1, int(high_watermark_bytes * 0.8)) if high_watermark_bytes else None)
        )
        self._rss_provider = rss_provider or _current_process_rss_bytes
        self._poll_interval = poll_interval_seconds
        self._max_wait = max_wait_seconds
        self._cond = threading.Condition()
        self.pause_events = 0

    def notify_released(self) -> None:
        with self._cond:
            self._cond.notify_all()

    def wait_for_admission(
        self, *, has_other_inflight: Callable[[], bool] | None = None
    ) -> None:
        if self.high_watermark_bytes is None:
            return
        low = self.low_watermark_bytes or self.high_watermark_bytes
        if self._rss_provider() < self.high_watermark_bytes:
            return
        with self._cond:
            self.pause_events += 1
        gc.collect()
        deadline = time.monotonic() + self._max_wait
        while self._rss_provider() > low:
            if has_other_inflight is not None and not has_other_inflight():
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            with self._cond:
                self._cond.wait(timeout=min(self._poll_interval, remaining))


def _row_width_bytes(spec: GenerationSpec) -> int:
    if spec.space.dtype != "float32":
        raise ValueError(f"VECTOR_DTYPE_UNSUPPORTED:{spec.space.dtype}")
    if type(spec.space.embedding_dim) is not int or spec.space.embedding_dim <= 0:
        raise ValueError(f"VECTOR_DIM_INVALID:{spec.space.embedding_dim}")
    return spec.space.embedding_dim * np.dtype(np.float32).itemsize


@dataclass(frozen=True)
class SourceIndexResult:
    path: str
    source_sha256: str
    disposition: str  # INDEXED / SKIPPED_UNCHANGED / REUSED_DUPLICATE / FAILED
    row_start: int | None
    row_end: int | None
    error: str | None


@dataclass(frozen=True)
class IndexSummary:
    generation_id: str
    indexed: int
    skipped: int
    reused: int
    failed: int
    results: tuple[SourceIndexResult, ...]


@dataclass(frozen=True)
class LocationRemovalResult:
    source_path: Path
    removed: bool
    source_sha256: str | None
    object_superseded: bool


@dataclass(frozen=True)
class _LocatorObservation:
    """Captured last-observed locator occurrence, separate from snapshot bytes."""

    source_path: Path
    source_sha256: str
    last_observed_size: int
    last_observed_mtime_ns: int
    last_observed_at: str


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def discover_inputs(input_path: Path) -> tuple[Path, ...]:
    """Deterministic authorized discovery.

    A file input indexes only that exact file.  A directory input recursively
    enumerates regular files with an allowlisted extension, sorted by UTF-8 path
    bytes.  Symlinked directories are never followed and the search never leaves
    the supplied root.
    """
    input_path = Path(input_path)
    if input_path.is_file():
        return (input_path,)
    if not input_path.is_dir():
        raise ValueError(f"INPUT_NOT_FOUND:{input_path}")
    root = input_path.resolve()
    found: list[Path] = []
    for directory, subdirectories, filenames in os.walk(root, followlinks=False):
        directory_path = Path(directory)
        # Prune symlinked directories explicitly: never traverse outside root.
        subdirectories[:] = sorted(
            name
            for name in subdirectories
            if not (directory_path / name).is_symlink()
        )
        for name in filenames:
            candidate = directory_path / name
            if candidate.is_symlink() or not candidate.is_file():
                continue
            if candidate.suffix.lower() in ALLOWED_EXTENSIONS:
                found.append(candidate)
    found.sort(key=lambda p: str(p).encode("utf-8"))
    return tuple(found)


# --------------------------------------------------------------------------
# per-source lifecycle
# --------------------------------------------------------------------------


def _source_metadata(video: Path, stream) -> dict[str, object]:
    return {
        "size_bytes": video.stat().st_size,
        "stream_index": stream.stream_index,
        "codec": stream.codec,
        "width": stream.width,
        "height": stream.height,
        "timebase_num": stream.timebase_num,
        "timebase_den": stream.timebase_den,
        "duration_seconds": stream.duration_seconds,
        "source_revision": None,
    }


def _source_stat_fingerprint(video: Path) -> tuple[int, int, int, int, int]:
    """Return metadata used to detect replacement and transient in-place writes.

    ctime is filesystem supplied; filesystems with coarse ctime resolution can
    miss multiple writes within one timestamp tick, so the digest check remains
    necessary and metadata is a supplementary mutation guard.
    """
    stat = video.stat()
    return (
        stat.st_dev,
        stat.st_ino,
        stat.st_size,
        stat.st_mtime_ns,
        stat.st_ctime_ns,
    )


def _copy_source_snapshot(
    locator: Path, snapshot: Path
) -> tuple[_LocatorObservation, tuple[int, int, int, int, int]]:
    """Capture bytes privately and record metadata observed around that copy."""
    locator = Path(locator)
    snapshot = Path(snapshot)
    before = _source_stat_fingerprint(locator)
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    with locator.open("rb") as source, snapshot.open("wb") as destination:
        shutil.copyfileobj(source, destination, length=1024 * 1024)
        destination.flush()
        os.fsync(destination.fileno())
    after = _source_stat_fingerprint(locator)
    if after != before:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")

    source_sha256 = sha256_file(snapshot)
    observation = _LocatorObservation(
        source_path=locator,
        source_sha256=source_sha256,
        last_observed_size=after[2],
        last_observed_mtime_ns=after[3],
        last_observed_at=_utc_now(),
    )
    return observation, before


def _check_locator_for_change_detection(
    observation: _LocatorObservation,
    initial_fingerprint: tuple[int, int, int, int, int],
) -> None:
    """Best-effort change detection only; it does not make SQLite atomic."""
    locator = observation.source_path
    if (
        _source_stat_fingerprint(locator) != initial_fingerprint
        or sha256_file(locator) != observation.source_sha256
    ):
        raise ValueError("SOURCE_CHANGED_DURING_INDEXING")


def _embedder_accepts_pil_images(image_embedder: object) -> bool:
    return (
        getattr(image_embedder, "__func__", None) is AuthenticSiglip2Session.embed_images
        or image_embedder is _embedding_embed_images
        or bool(getattr(image_embedder, "_accepts_pil_images", False))
    )


def _embed_chunk_frames(
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    frames: Sequence[RawSampledFrame],
    *,
    expected_dim: int,
    batch_size: int,
    fallback_stage_dir: Path,
) -> np.ndarray:
    if not frames:
        return np.zeros((0, expected_dim), dtype=np.float32)
    if _embedder_accepts_pil_images(image_embedder):
        images = [frame.image for frame in frames]
        try:
            return np.asarray(image_embedder(images, batch_size=batch_size))
        except TypeError:
            return np.asarray(image_embedder(images))
    # Backward-compatible path for path-only test doubles / CLI fake embedders.
    fallback_stage_dir.mkdir(parents=True, exist_ok=True)
    png_paths: list[Path] = []
    try:
        for idx, frame in enumerate(frames):
            png_path = fallback_stage_dir / f"s_{idx:06d}.png"
            frame.image.save(png_path, format="PNG")
            png_paths.append(png_path)
        return np.asarray(image_embedder(png_paths))
    finally:
        shutil.rmtree(fallback_stage_dir, ignore_errors=True)


@dataclass
class _DecodedChunk:
    window: TimeWindow
    frames: tuple[RawSampledFrame, ...]
    samples: tuple[PersistedSample, ...]
    reused_checkpoint: LoadedChunkCheckpoint | None = None


@dataclass
class _PreparedSource:
    video: Path
    staging: Path
    observation: _LocatorObservation | None = None
    initial_fingerprint: tuple[int, int, int, int, int] | None = None
    stream: StreamInfo | None = None
    windows: tuple[TimeWindow, ...] = ()
    decoded_chunks: tuple[_DecodedChunk, ...] = ()
    error: Exception | None = None


def _iter_chunk_frames(
    snapshot: Path,
    interval_seconds: float,
    *,
    stream: StreamInfo,
    window: TimeWindow,
    prev_last_pts: int | None,
    max_queue_size: int,
    admission_wait: Callable[[], None] | None,
    staging: Path,
):
    """Stream raw RGB frames by default; honor monkeypatched ``sample_one_pass`` in tests."""
    if sample_one_pass is not _media_sample_one_pass and window.chunk_index == 0 and window.is_final:
        from PIL import Image

        legacy_frames = sample_one_pass(
            snapshot, interval_seconds, staging / "frames"
        )
        for frame in legacy_frames:
            with Image.open(frame.image_path) as handle:
                rgb = handle.convert("RGB")
            yield RawSampledFrame(
                pts=frame.pts,
                pts_time=frame.pts_time,
                timebase_num=frame.timebase_num,
                timebase_den=frame.timebase_den,
                timestamp_human=frame.timestamp_human,
                image=rgb,
            )
        return
    yield from stream_sampled_frames(
        snapshot,
        interval_seconds,
        stream_info=stream,
        window=window,
        prev_selected_pts=prev_last_pts,
        max_queue_size=max_queue_size,
        admission_wait=admission_wait,
    )


def _decode_source_chunks(
    snapshot: Path,
    staging: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    source_sha256: str,
    stream: StreamInfo,
    windows: tuple[TimeWindow, ...],
    profile: ArchiveConcurrencyProfile,
    memory_gate: MemoryWatermarkGate | None = None,
    has_other_inflight: Callable[[], bool] | None = None,
) -> tuple[_DecodedChunk, ...]:
    """Decode only incomplete chunks while verifying existing checkpoints."""
    decoded: list[_DecodedChunk] = []
    prev_last_pts: int | None = None
    admission_wait = (
        (lambda: memory_gate.wait_for_admission(has_other_inflight=has_other_inflight))
        if memory_gate is not None
        else None
    )
    for window in windows:
        existing_ckpt = load_and_verify_chunk_checkpoint(
            generation,
            source_sha256=source_sha256,
            space_id=spec.space_id,
            generation_id=spec.generation_id,
            sampling_interval_seconds=spec.sampling_interval_seconds,
            chunk_duration_seconds=profile.chunk_duration_seconds,
            window=window,
            stream=stream,
            expected_dim=spec.space.embedding_dim,
            prev_last_pts=prev_last_pts,
        )
        if existing_ckpt is not None:
            if existing_ckpt.samples:
                prev_last_pts = existing_ckpt.samples[-1].pts
            decoded.append(
                _DecodedChunk(
                    window=window,
                    frames=(),
                    samples=existing_ckpt.samples,
                    reused_checkpoint=existing_ckpt,
                )
            )
            continue

        if admission_wait is not None:
            admission_wait()
        chunk_frames: list[RawSampledFrame] = []
        chunk_samples: list[PersistedSample] = []
        thumb_dir = staging / f"chunk_{window.chunk_index:06d}_thumbs"
        for idx, frame in enumerate(
            _iter_chunk_frames(
                snapshot,
                spec.sampling_interval_seconds,
                stream=stream,
                window=window,
                prev_last_pts=prev_last_pts,
                max_queue_size=profile.frame_queue_maxsize,
                admission_wait=admission_wait,
                staging=staging,
            )
        ):
            thumb_path = thumb_dir / f"{idx:06d}.jpg"
            make_thumbnail_from_image(frame.image, thumb_path)
            chunk_frames.append(frame)
            chunk_samples.append(
                PersistedSample(
                    pts=frame.pts,
                    timebase_num=frame.timebase_num,
                    timebase_den=frame.timebase_den,
                    pts_time=frame.pts_time,
                    timestamp_human=frame.timestamp_human,
                    thumbnail_stage_path=thumb_path,
                )
            )
            prev_last_pts = frame.pts

        decoded.append(
            _DecodedChunk(
                window=window,
                frames=tuple(chunk_frames),
                samples=tuple(chunk_samples),
                reused_checkpoint=None,
            )
        )
    return tuple(decoded)


def _embed_and_commit_prepared_source(
    prepared: _PreparedSource,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    profile: ArchiveConcurrencyProfile,
    *,
    on_chunk_complete: Callable[[int, LoadedChunkCheckpoint], None] | None = None,
) -> SourceIndexResult:
    """Serialize embedding, checkpointing, and atomic commit on the main writer thread."""
    video = prepared.video
    display_path = str(video)
    source_sha256 = prepared.observation.source_sha256 if prepared.observation else ""
    try:
        if prepared.error is not None:
            raise prepared.error
        assert prepared.observation is not None
        assert prepared.initial_fingerprint is not None
        observation = prepared.observation
        initial_fingerprint = prepared.initial_fingerprint
        snapshot = prepared.staging / "source.snapshot"
        row_width_bytes = _row_width_bytes(spec)
        policy = profile.checkpoint_policy()

        conn = connect_db(
            generation,
            _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
        )
        try:
            reconcile_vector_tail(
                generation, conn, row_width_bytes,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            existing = conn.execute(
                "SELECT state, row_start, row_end, active FROM source_objects WHERE source_sha256=?",
                (source_sha256,),
            ).fetchone()
            if existing is not None and existing["state"] == "COMPLETE":
                disposition = (
                    "REUSED_DUPLICATE"
                    if _is_new_location(conn, video, source_sha256)
                    else "SKIPPED_UNCHANGED"
                )
                _check_locator_for_change_detection(observation, initial_fingerprint)
                with conn:
                    _upsert_location(conn, observation)
                return SourceIndexResult(
                    display_path, source_sha256, disposition,
                    int(existing["row_start"]), int(existing["row_end"]), None,
                )
        finally:
            conn.close()

        assert prepared.stream is not None
        stream = prepared.stream

        completed_chunks: list[LoadedChunkCheckpoint] = []
        for decoded in prepared.decoded_chunks:
            if decoded.reused_checkpoint is not None:
                ckpt = decoded.reused_checkpoint
            else:
                chunk_vectors = _embed_chunk_frames(
                    image_embedder,
                    decoded.frames,
                    expected_dim=spec.space.embedding_dim,
                    batch_size=profile.batch_size,
                    fallback_stage_dir=prepared.staging / f"chunk_{decoded.window.chunk_index:06d}_frames",
                )
                ckpt = write_chunk_checkpoint(
                    generation,
                    source_sha256=source_sha256,
                    space_id=spec.space_id,
                    generation_id=spec.generation_id,
                    sampling_interval_seconds=spec.sampling_interval_seconds,
                    chunk_duration_seconds=profile.chunk_duration_seconds,
                    window=decoded.window,
                    stream=stream,
                    expected_dim=spec.space.embedding_dim,
                    samples=decoded.samples,
                    vectors=chunk_vectors,
                    policy=policy,
                )
            completed_chunks.append(ckpt)
            if on_chunk_complete is not None:
                on_chunk_complete(decoded.window.chunk_index, ckpt)

        all_samples: list[PersistedSample] = []
        vector_parts: list[np.ndarray] = []
        last_pts: int | None = None
        for ckpt in completed_chunks:
            for sample in ckpt.samples:
                if last_pts is not None:
                    if sample.pts == last_pts:
                        raise ValueError(f"DUPLICATE_PTS:{sample.pts}")
                    if sample.pts < last_pts:
                        raise ValueError(f"NON_MONOTONIC_PTS:{sample.pts}<{last_pts}")
                last_pts = sample.pts
                all_samples.append(sample)
            if ckpt.vectors.shape[0] > 0:
                vector_parts.append(ckpt.vectors)

        if not all_samples:
            raise ValueError("NO_SAMPLES")

        vectors = (
            np.concatenate(vector_parts, axis=0)
            if len(vector_parts) > 1
            else vector_parts[0]
        )
        thumbnail_paths = [sample.thumbnail_stage_path for sample in all_samples]

        conn = connect_db(
            generation,
            _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
        )
        try:
            _check_locator_for_change_detection(observation, initial_fingerprint)
            _mark_in_progress(conn, snapshot, source_sha256, stream)
            reconcile_vector_tail(
                generation, conn, row_width_bytes,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            row_start, row_end = append_source_segment(
                generation,
                conn,
                source_sha256=source_sha256,
                source_metadata=_source_metadata(snapshot, stream),
                samples=all_samples,
                normalized_vectors=vectors,
                expected_dim=spec.space.embedding_dim,
                stream_index=stream.stream_index,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            with conn:
                _upsert_location(conn, observation)
                _supersede_unreferenced_objects(conn, source_sha256)
        finally:
            conn.close()

        _publish_thumbnails(generation, row_start, thumbnail_paths)
        purge_source_checkpoints(generation, source_sha256, spec.space_id)
        return SourceIndexResult(display_path, source_sha256, "INDEXED", row_start, row_end, None)
    except Exception as exc:  # noqa: BLE001 - a per-source failure must not abort the run
        try:
            _record_failure(generation, video, source_sha256, exc)
        except Exception:  # failure recording must not replace the source failure
            pass
        error = f"{type(exc).__name__}:{exc}"
        if len(error) > 500:
            error = error[:497] + "..."
        return SourceIndexResult(
            display_path, source_sha256, "FAILED", None, None, error
        )
    finally:
        shutil.rmtree(prepared.staging, ignore_errors=True)


def index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    _v2_write_permit: object | None = None,
    concurrency_profile: ArchiveConcurrencyProfile | None = None,
    on_chunk_complete: Callable[[int, LoadedChunkCheckpoint], None] | None = None,
) -> SourceIndexResult:
    """Index one source with chunked checkpoints, or explain why it was skipped/reused/failed."""
    if spec.schema_version == 2:
        session = getattr(image_embedder, "__self__", None)
        if (_v2_write_permit is not _V2_WRITE_PERMIT
                or not is_loader_issued_authentic_session(session)
                or getattr(image_embedder, "__func__", None) is not AuthenticSiglip2Session.embed_images):
            raise ValueError("V2_SOURCE_WRITE_REQUIRES_CHECKED_SESSION_AND_GATE")
        if not authentic_session_matches_space(session, spec.space):
            raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
    profile = concurrency_profile or ArchiveConcurrencyProfile()
    video = Path(video)
    display_path = str(video)
    source_sha256 = ""
    staging = generation.staging / f"source-{uuid.uuid4().hex[:12]}"
    memory_gate = MemoryWatermarkGate(
        profile.rss_high_watermark_bytes,
        profile.effective_rss_low_watermark_bytes,
        rss_provider=profile.rss_provider,
    )
    try:
        row_width_bytes = _row_width_bytes(spec)
        staging.mkdir(parents=True, exist_ok=True)
        cleanup_staging_checkpoints(
            generation,
            ttl_seconds=profile.checkpoint_ttl_seconds,
        )
        observation, initial_fingerprint = _copy_source_snapshot(
            video, staging / "source.snapshot"
        )
        source_sha256 = observation.source_sha256
        snapshot = staging / "source.snapshot"

        conn = connect_db(
            generation,
            _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
        )
        try:
            reconcile_vector_tail(
                generation, conn, row_width_bytes,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            existing = conn.execute(
                "SELECT state, row_start, row_end, active FROM source_objects WHERE source_sha256=?",
                (source_sha256,),
            ).fetchone()
            if existing is not None and existing["state"] == "COMPLETE":
                disposition = (
                    "REUSED_DUPLICATE"
                    if _is_new_location(conn, video, source_sha256)
                    else "SKIPPED_UNCHANGED"
                )
                # This bounded recheck detects changes observed before association.
                # A change after it and before SQLite commit remains possible.
                _check_locator_for_change_detection(observation, initial_fingerprint)
                with conn:
                    _upsert_location(conn, observation)
                return SourceIndexResult(
                    display_path, source_sha256, disposition,
                    int(existing["row_start"]), int(existing["row_end"]), None,
                )
        finally:
            conn.close()

        stream = probe_stream(snapshot)
        windows = partition_time_windows(
            stream.duration_seconds, profile.chunk_duration_seconds
        )
        policy = profile.checkpoint_policy()
        completed_chunks: list[LoadedChunkCheckpoint] = []
        prev_last_pts: int | None = None
        admission_wait = (
            (lambda: memory_gate.wait_for_admission())
            if profile.rss_high_watermark_bytes is not None
            else None
        )

        for window in windows:
            existing_ckpt = load_and_verify_chunk_checkpoint(
                generation,
                source_sha256=source_sha256,
                space_id=spec.space_id,
                generation_id=spec.generation_id,
                sampling_interval_seconds=spec.sampling_interval_seconds,
                chunk_duration_seconds=profile.chunk_duration_seconds,
                window=window,
                stream=stream,
                expected_dim=spec.space.embedding_dim,
                prev_last_pts=prev_last_pts,
            )
            if existing_ckpt is not None:
                ckpt = existing_ckpt
                if ckpt.samples:
                    prev_last_pts = ckpt.samples[-1].pts
            else:
                if admission_wait is not None:
                    admission_wait()
                chunk_frames: list[RawSampledFrame] = []
                chunk_samples: list[PersistedSample] = []
                thumb_dir = staging / f"chunk_{window.chunk_index:06d}_thumbs"
                for idx, frame in enumerate(
                    _iter_chunk_frames(
                        snapshot,
                        spec.sampling_interval_seconds,
                        stream=stream,
                        window=window,
                        prev_last_pts=prev_last_pts,
                        max_queue_size=profile.frame_queue_maxsize,
                        admission_wait=admission_wait,
                        staging=staging,
                    )
                ):
                    thumb_path = thumb_dir / f"{idx:06d}.jpg"
                    make_thumbnail_from_image(frame.image, thumb_path)
                    chunk_frames.append(frame)
                    chunk_samples.append(
                        PersistedSample(
                            pts=frame.pts,
                            timebase_num=frame.timebase_num,
                            timebase_den=frame.timebase_den,
                            pts_time=frame.pts_time,
                            timestamp_human=frame.timestamp_human,
                            thumbnail_stage_path=thumb_path,
                        )
                    )
                    prev_last_pts = frame.pts

                chunk_vectors = _embed_chunk_frames(
                    image_embedder,
                    chunk_frames,
                    expected_dim=spec.space.embedding_dim,
                    batch_size=profile.batch_size,
                    fallback_stage_dir=staging / f"chunk_{window.chunk_index:06d}_frames",
                )
                ckpt = write_chunk_checkpoint(
                    generation,
                    source_sha256=source_sha256,
                    space_id=spec.space_id,
                    generation_id=spec.generation_id,
                    sampling_interval_seconds=spec.sampling_interval_seconds,
                    chunk_duration_seconds=profile.chunk_duration_seconds,
                    window=window,
                    stream=stream,
                    expected_dim=spec.space.embedding_dim,
                    samples=chunk_samples,
                    vectors=chunk_vectors,
                    policy=policy,
                )
                memory_gate.notify_released()

            completed_chunks.append(ckpt)
            if on_chunk_complete is not None:
                on_chunk_complete(window.chunk_index, ckpt)

        all_samples: list[PersistedSample] = []
        vector_parts: list[np.ndarray] = []
        last_pts: int | None = None
        for ckpt in completed_chunks:
            for sample in ckpt.samples:
                if last_pts is not None:
                    if sample.pts == last_pts:
                        raise ValueError(f"DUPLICATE_PTS:{sample.pts}")
                    if sample.pts < last_pts:
                        raise ValueError(f"NON_MONOTONIC_PTS:{sample.pts}<{last_pts}")
                last_pts = sample.pts
                all_samples.append(sample)
            if ckpt.vectors.shape[0] > 0:
                vector_parts.append(ckpt.vectors)

        if not all_samples:
            raise ValueError("NO_SAMPLES")

        vectors = (
            np.concatenate(vector_parts, axis=0)
            if len(vector_parts) > 1
            else vector_parts[0]
        )
        thumbnail_paths = [sample.thumbnail_stage_path for sample in all_samples]

        conn = connect_db(
            generation,
            _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
        )
        try:
            # The external recheck is change detection only, not an atomic
            # binding between the locator and the SQLite commit.
            _check_locator_for_change_detection(observation, initial_fingerprint)
            _mark_in_progress(conn, snapshot, source_sha256, stream)
            reconcile_vector_tail(
                generation, conn, row_width_bytes,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            row_start, row_end = append_source_segment(
                generation,
                conn,
                source_sha256=source_sha256,
                source_metadata=_source_metadata(snapshot, stream),
                samples=all_samples,
                normalized_vectors=vectors,
                expected_dim=spec.space.embedding_dim,
                stream_index=stream.stream_index,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            with conn:
                _upsert_location(conn, observation)
                _supersede_unreferenced_objects(conn, source_sha256)
        finally:
            conn.close()

        _publish_thumbnails(generation, row_start, thumbnail_paths)
        purge_source_checkpoints(generation, source_sha256, spec.space_id)
        return SourceIndexResult(display_path, source_sha256, "INDEXED", row_start, row_end, None)
    except Exception as exc:  # noqa: BLE001 - a per-source failure must not abort the run
        try:
            _record_failure(generation, video, source_sha256, exc)
        except Exception:  # failure recording must not replace the source failure
            pass
        error = f"{type(exc).__name__}:{exc}"
        if len(error) > 500:
            error = error[:497] + "..."
        return SourceIndexResult(
            display_path, source_sha256, "FAILED", None, None, error
        )
    finally:
        # Remove only the transient per-invocation staging dir; durable chunk
        # checkpoints under generation.staging / "checkpoints" are preserved on
        # failure for crash-resumable indexing and purged on source completion.
        shutil.rmtree(staging, ignore_errors=True)


def _is_new_location(conn, video: Path, source_sha256: str) -> bool:
    row = conn.execute(
        "SELECT source_sha256 FROM source_locations WHERE path=?", (str(video),)
    ).fetchone()
    return row is None or row[0] != source_sha256


def _upsert_location(conn, observation: _LocatorObservation) -> None:
    conn.execute(
        "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
        " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)"
        " ON CONFLICT(path) DO UPDATE SET source_sha256=excluded.source_sha256,"
        " last_observed_size=excluded.last_observed_size,"
        " last_observed_mtime_ns=excluded.last_observed_mtime_ns,"
        " last_observed_at=excluded.last_observed_at",
        (
            str(observation.source_path),
            observation.source_sha256,
            observation.last_observed_size,
            observation.last_observed_mtime_ns,
            observation.last_observed_at,
        ),
    )


def remove_source_location(
    index_root: Path, spec: GenerationSpec, source_path: Path
) -> LocationRemovalResult:
    """Remove the exact stored path association without touching vector data.

    The path key intentionally matches ``_upsert_location``'s ``str(Path)``
    convention. Location and last-reference lifecycle changes commit together
    under the generation's existing single-writer lock.
    """
    if spec.schema_version == 2:
        raise ValueError("V2_SOURCE_REMOVAL_REQUIRES_ATTESTED_APPEND")
    source_path = Path(source_path)
    generation = open_or_create_generation(index_root, spec)
    with WriterLock(generation.lock):
        conn = connect_db(generation)
        try:
            with conn:
                location = conn.execute(
                    "SELECT source_sha256 FROM source_locations WHERE path=?",
                    (str(source_path),),
                ).fetchone()
                if location is None:
                    return LocationRemovalResult(source_path, False, None, False)

                source_sha256 = str(location["source_sha256"])
                conn.execute(
                    "DELETE FROM source_locations WHERE path=?", (str(source_path),)
                )
                remaining = conn.execute(
                    "SELECT 1 FROM source_locations WHERE source_sha256=? LIMIT 1",
                    (source_sha256,),
                ).fetchone()
                obj = conn.execute(
                    "SELECT state FROM source_objects WHERE source_sha256=?",
                    (source_sha256,),
                ).fetchone()
                superseded = (
                    remaining is None
                    and obj is not None
                    and obj["state"] == "COMPLETE"
                )
                if superseded:
                    conn.execute(
                        "UPDATE source_objects SET state='SUPERSEDED', active=0 "
                        "WHERE source_sha256=? AND state='COMPLETE'",
                        (source_sha256,),
                    )
                    conn.execute(
                        "UPDATE samples SET active=0 WHERE source_sha256=?",
                        (source_sha256,),
                    )
            return LocationRemovalResult(source_path, True, source_sha256, superseded)
        finally:
            conn.close()


def _mark_in_progress(conn, video: Path, source_sha256: str, stream) -> None:
    """Record/refresh IN_PROGRESS WITHOUT moving an existing path association."""
    metadata = _source_metadata(video, stream)
    with conn:
        conn.execute(
            "INSERT INTO source_objects (source_sha256, source_revision, size_bytes,"
            " stream_index, codec, width, height, timebase_num, timebase_den,"
            " duration_seconds, state, active) VALUES (?,?,?,?,?,?,?,?,?,?, 'IN_PROGRESS', 0)"
            " ON CONFLICT(source_sha256) DO UPDATE SET"
            " size_bytes=excluded.size_bytes, stream_index=excluded.stream_index,"
            " codec=excluded.codec, width=excluded.width, height=excluded.height,"
            " timebase_num=excluded.timebase_num, timebase_den=excluded.timebase_den,"
            " duration_seconds=excluded.duration_seconds,"
            " state=CASE WHEN source_objects.state='COMPLETE' THEN 'COMPLETE' ELSE 'IN_PROGRESS' END",
            (
                source_sha256,
                metadata["source_revision"],
                metadata["size_bytes"],
                metadata["stream_index"],
                metadata["codec"],
                metadata["width"],
                metadata["height"],
                metadata["timebase_num"],
                metadata["timebase_den"],
                metadata["duration_seconds"],
            ),
        )


def _supersede_unreferenced_objects(conn, current_sha256: str) -> None:
    """Deactivate any COMPLETE object with no remaining location reference.

    An old digest stays active (and its rows stay searchable) as long as some
    currently active source location still refers to it.
    """
    conn.execute(
        "UPDATE source_objects SET state='SUPERSEDED', active=0"
        " WHERE state='COMPLETE' AND active=1"
        "   AND source_sha256 NOT IN (SELECT source_sha256 FROM source_locations)"
        "   AND source_sha256 != ?",
        (current_sha256,),
    )
    conn.execute(
        "UPDATE samples SET active=0 WHERE source_sha256 IN"
        " (SELECT source_sha256 FROM source_objects WHERE active=0)"
    )


def _publish_thumbnails(
    generation: GenerationPaths, row_start: int, staged: Sequence[Path]
) -> None:
    for offset, staged_path in enumerate(staged):
        destination = generation.thumbs / f"{row_start + offset}.jpg"
        destination.parent.mkdir(parents=True, exist_ok=True)
        os.replace(staged_path, destination)


def _record_failure(generation: GenerationPaths, video: Path, source_sha256: str, exc: Exception) -> None:
    """Record FAILED without disturbing any previously COMPLETE source."""
    if not source_sha256:
        return
    try:
        conn = connect_db(generation)
    except Exception:  # pragma: no cover - defensive
        return
    try:
        with conn:
            conn.execute(
                "INSERT INTO source_objects (source_sha256, size_bytes, stream_index,"
                " codec, width, height, timebase_num, timebase_den, state, active)"
                " VALUES (?,?,?,?,?,?,?,?, 'FAILED', 0)"
                " ON CONFLICT(source_sha256) DO UPDATE SET"
                " state=CASE WHEN source_objects.state='COMPLETE' THEN 'COMPLETE' ELSE 'FAILED' END",
                (
                    source_sha256,
                    video.stat().st_size if video.exists() else 0,
                    0, "UNKNOWN", 0, 0, 1, 1,
                ),
            )
    except Exception:  # pragma: no cover - defensive
        traceback.print_exc()
    finally:
        conn.close()


# --------------------------------------------------------------------------
# invocation-level
# --------------------------------------------------------------------------


def _index_inputs_concurrent(
    discovered: tuple[Path, ...],
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    profile: ArchiveConcurrencyProfile,
    *,
    on_chunk_complete: Callable[[int, LoadedChunkCheckpoint], None] | None = None,
) -> tuple[SourceIndexResult, ...]:
    """Decode up to ``decode_workers`` sources in parallel; embed and commit serially in order."""
    cleanup_staging_checkpoints(
        generation, ttl_seconds=profile.checkpoint_ttl_seconds
    )
    memory_gate = MemoryWatermarkGate(
        profile.rss_high_watermark_bytes,
        profile.effective_rss_low_watermark_bytes,
        rss_provider=profile.rss_provider,
    )
    inflight_lock = threading.Lock()
    inflight_count = 0

    def _has_other_inflight() -> bool:
        with inflight_lock:
            return inflight_count > 1

    def _prepare_worker(video: Path) -> _PreparedSource:
        nonlocal inflight_count
        staging = generation.staging / f"source-{uuid.uuid4().hex[:12]}"
        prepared = _PreparedSource(video=Path(video), staging=staging)
        with inflight_lock:
            inflight_count += 1
        try:
            memory_gate.wait_for_admission(has_other_inflight=_has_other_inflight)
            staging.mkdir(parents=True, exist_ok=True)
            observation, initial_fingerprint = _copy_source_snapshot(
                prepared.video, staging / "source.snapshot"
            )
            prepared.observation = observation
            prepared.initial_fingerprint = initial_fingerprint
            snapshot = staging / "source.snapshot"

            # Read-only fast-path check for already-COMPLETE sources avoids redundant decode.
            conn = connect_db(generation, readonly=True)
            try:
                existing = conn.execute(
                    "SELECT state FROM source_objects WHERE source_sha256=?",
                    (observation.source_sha256,),
                ).fetchone()
                if existing is not None and existing["state"] == "COMPLETE":
                    return prepared
            finally:
                conn.close()

            stream = probe_stream(snapshot)
            windows = partition_time_windows(
                stream.duration_seconds, profile.chunk_duration_seconds
            )
            prepared.stream = stream
            prepared.windows = windows
            prepared.decoded_chunks = _decode_source_chunks(
                snapshot,
                staging,
                generation,
                spec,
                observation.source_sha256,
                stream,
                windows,
                profile,
                memory_gate=memory_gate,
                has_other_inflight=_has_other_inflight,
            )
            return prepared
        except Exception as exc:  # noqa: BLE001
            prepared.error = exc
            return prepared
        finally:
            with inflight_lock:
                inflight_count -= 1

    results: list[SourceIndexResult] = []
    max_ahead = profile.decode_workers
    with ThreadPoolExecutor(max_workers=profile.decode_workers) as executor:
        futures: dict[int, Future[_PreparedSource]] = {}
        next_submit = 0
        total = len(discovered)

        while next_submit < total and len(futures) < max_ahead:
            futures[next_submit] = executor.submit(_prepare_worker, discovered[next_submit])
            next_submit += 1

        for commit_index in range(total):
            prepared = futures.pop(commit_index).result()
            if next_submit < total:
                futures[next_submit] = executor.submit(_prepare_worker, discovered[next_submit])
                next_submit += 1
            result = _embed_and_commit_prepared_source(
                prepared,
                generation,
                spec,
                image_embedder,
                profile,
                on_chunk_complete=on_chunk_complete,
            )
            results.append(result)
            memory_gate.notify_released()

    return tuple(results)


def index_inputs(
    input_path: Path,
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
    concurrency_profile: ArchiveConcurrencyProfile | None = None,
    on_chunk_complete: Callable[[int, LoadedChunkCheckpoint], None] | None = None,
) -> IndexSummary:
    """Index every authorized input under ONE writer lock for the invocation."""
    profile = concurrency_profile or ArchiveConcurrencyProfile()
    authentic_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    session = image_embedder
    if authentic_v2 and not is_loader_issued_authentic_session(session):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if authentic_v2 and not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
    if authentic_v2 and not execution_authorization_ref:
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")
    if authentic_v2:
        image_embedder = session.embed_images
    with _index_generation_lock(
        Path(index_root), spec, session=session if authentic_v2 else None,
        base_attestation_sha256=base_attestation_sha256,
    ) as (generation, prior_attestation):
        conn = connect_db(
            generation,
            _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
        )
        try:
            reconcile_vector_tail(
                generation, conn, _row_width_bytes(spec),
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
        finally:
            conn.close()

        discovered = discover_inputs(input_path)
        if profile.decode_workers > 1 and len(discovered) > 1:
            results = _index_inputs_concurrent(
                discovered,
                generation,
                spec,
                image_embedder,
                profile,
                on_chunk_complete=on_chunk_complete,
            )
        else:
            results = tuple(
                index_one_source(
                    video, generation, spec, image_embedder,
                    _v2_write_permit=_V2_WRITE_PERMIT if authentic_v2 else None,
                    concurrency_profile=profile,
                    on_chunk_complete=on_chunk_complete,
                )
                for video in discovered
            )
        if authentic_v2 and not any(result.disposition == "FAILED" for result in results):
            conn = connect_db(
                generation,
                _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
            )
            try:
                busy, frames, checkpointed = conn.execute(
                    "PRAGMA wal_checkpoint(TRUNCATE)"
                ).fetchone()
                if busy or (frames >= 0 and checkpointed != frames):
                    raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
            finally:
                conn.close()
            from persistent_local_index.generation_provenance import finalize_generation_receipt
            from persistent_local_index.generation_provenance import artifact_set
            unchanged = bool(prior_attestation) and (
                prior_attestation.receipt.get("artifacts") == artifact_set(generation, spec)[0]
            )
            if not unchanged:
                finalize_generation_receipt(
                    generation, spec, session=session,
                    revision=(int(prior_attestation.receipt.get("artifact_revision", 0)) + 1
                              if prior_attestation else 1),
                    base_receipt_sha256=(prior_attestation.receipt_sha256 if prior_attestation else None),
                    base_attestation_sha256=base_attestation_sha256,
                    execution_authorization_ref=execution_authorization_ref,
                )

    return IndexSummary(
        generation_id=spec.generation_id,
        indexed=sum(1 for r in results if r.disposition == "INDEXED"),
        skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
        reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
        failed=sum(1 for r in results if r.disposition == "FAILED"),
        results=results,
    )


@contextmanager
def _index_generation_lock(
    index_root: Path, spec: GenerationSpec, *, session: object | None,
    base_attestation_sha256: str | None,
):
    """Acquire v2 trust and writer locks before write-open; v1 keeps its old path."""
    trusted_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    if not trusted_v2:
        target = index_root / "generations" / spec.generation_id
        if target.exists():
            generation = _open_generation_after_checks(index_root, spec)
            with WriterLock(generation.lock):
                yield generation, None
            return

    target = index_root / "generations" / spec.generation_id
    if target.exists():
        if not (target / "manifest.json").is_file():
            raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
        if not base_attestation_sha256:
            raise ValueError("BASE_ATTESTATION_REQUIRED")
        generations = target.parent
        root_lock = WriterLock.existing_exclusive(generations / ".creation.lock")
        root_lock.__enter__()
        generation = generation_paths(target)
        lock = WriterLock.existing_exclusive(generation.lock)
        lock_acquired = False
        try:
            from persistent_local_index.storage import _reject_sibling_generation_with_other_space
            _reject_sibling_generation_with_other_space(generations, spec)
            lock.__enter__()
            lock_acquired = True
            from persistent_local_index.generation_provenance import verify_generation_attestation
            verified = verify_generation_attestation(generation, base_attestation_sha256)
            opened = _open_generation_after_checks(index_root, spec)
            yield opened, verified
        finally:
            if lock_acquired:
                lock.__exit__(None, None, None)
            root_lock.__exit__(None, None, None)
        return

    from persistent_local_index.storage import _reject_sibling_generation_with_other_space
    generations = index_root / "generations"
    _reject_sibling_generation_with_other_space(generations, spec)
    generations.mkdir(parents=True, exist_ok=True)
    root_lock = WriterLock.blocking_exclusive(generations / ".creation.lock")
    root_lock.__enter__()
    target_lock = None
    try:
        if target.exists():
            if trusted_v2 and not (target / "manifest.json").is_file():
                raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
            if trusted_v2 and not base_attestation_sha256:
                raise ValueError("BASE_ATTESTATION_REQUIRED")
            generation = generation_paths(target)
            target_lock = (
                WriterLock.existing_exclusive(generation.lock)
                if trusted_v2 else WriterLock.blocking_exclusive(generation.lock)
            )
            target_lock.__enter__()
        else:
            generation = _open_generation_after_checks(index_root, spec)
            target_lock = WriterLock.blocking_exclusive(generation.lock)
            target_lock.__enter__()
    finally:
        root_lock.__exit__(None, None, None)
    verified = None
    try:
        if trusted_v2 and target.exists() and base_attestation_sha256:
            from persistent_local_index.generation_provenance import verify_generation_attestation
            verified = verify_generation_attestation(generation, base_attestation_sha256)
            generation = _open_generation_after_checks(index_root, spec)
        yield generation, verified
    finally:
        if target_lock is not None:
            target_lock.__exit__(None, None, None)


def _open_generation_after_checks(index_root: Path, spec: GenerationSpec) -> GenerationPaths:
    if spec.schema_version == 2:
        if spec.provenance_contract_version != 1:
            raise ValueError("SCHEMA_V2_REQUIRES_PROVENANCE_CONTRACT_V1")
        return open_or_create_generation(
            index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
        )
    return open_or_create_generation(index_root, spec)
