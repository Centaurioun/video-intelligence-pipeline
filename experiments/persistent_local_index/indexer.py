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

import hashlib
import inspect
import os
import shutil
import stat
import threading
import traceback
import uuid
from collections import deque
from contextlib import ExitStack, closing, contextmanager, nullcontext
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import partial
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from persistent_local_index.media import (
    RawRGBFrame,
    StreamInfo,
    make_thumbnail,
    make_thumbnail_from_image,
    probe_stream,
    sample_one_pass,
    sha256_file,
    stream_one_pass_rgb,
)
from persistent_local_index.model_space import GenerationSpec, load_manifest, validate_manifest_compatibility
from persistent_local_index.embedding import is_deferred_encoder
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
    read_committed_counts,
    read_manifest_committed_rows,
    reconcile_vector_tail,
    require_committed_geometry,
)
from persistent_local_index.siglip2_native import (
    authentic_session_matches_space, is_loader_issued_authentic_session,
)
from persistent_local_index.siglip2_native import AuthenticSiglip2Session

#: Only these container extensions are discovered.  Never widen implicitly.
ALLOWED_EXTENSIONS = (".mp4", ".mov", ".m4v", ".mkv")

DEFAULT_BATCH_SIZE = 8
DEFAULT_QUEUE_MAX_FRAMES = 16
DEFAULT_QUEUE_MAX_BYTES = 256 * 1024 * 1024  # 256 MiB unified-memory cap

_DEFAULT_SAMPLE_ONE_PASS = sample_one_pass
_QUEUE_EOF = object()
_QUEUE_ABORTED = object()


class _ByteBoundedQueue:
    """Thread-safe FIFO queue bounded by both frame count and total payload bytes."""

    def __init__(self, *, max_frames: int, max_bytes: int) -> None:
        if isinstance(max_frames, bool) or not isinstance(max_frames, int) or max_frames < 1:
            raise ValueError(f"INVALID_QUEUE_MAX_FRAMES:{max_frames}")
        if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 1:
            raise ValueError(f"INVALID_QUEUE_MAX_BYTES:{max_bytes}")
        self.max_frames = max_frames
        self.max_bytes = max_bytes
        self._items: deque[tuple[Any, int]] = deque()
        self._current_bytes = 0
        self._closed = False
        self._aborted = False
        self._cond = threading.Condition()

    @property
    def current_bytes(self) -> int:
        with self._cond:
            return self._current_bytes

    def put(self, item: Any, nbytes: int) -> bool:
        with self._cond:
            while not self._aborted and (
                len(self._items) >= self.max_frames
                or (len(self._items) > 0 and self._current_bytes + nbytes > self.max_bytes)
            ):
                self._cond.wait()
            if self._aborted:
                return False
            self._items.append((item, nbytes))
            self._current_bytes += nbytes
            self._cond.notify_all()
            return True

    def get(self) -> Any:
        with self._cond:
            while not self._aborted and not self._closed and not self._items:
                self._cond.wait()
            if self._aborted:
                return _QUEUE_ABORTED
            if not self._items and self._closed:
                return _QUEUE_EOF
            item, nbytes = self._items.popleft()
            self._current_bytes -= nbytes
            self._cond.notify_all()
            return item

    def close(self) -> None:
        with self._cond:
            self._closed = True
            self._cond.notify_all()

    def abort(self) -> None:
        with self._cond:
            self._aborted = True
            self._items.clear()
            self._current_bytes = 0
            self._cond.notify_all()


def _validate_pipeline_params(
    batch_size: int, queue_max_frames: int, queue_max_bytes: int
) -> None:
    if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
        raise ValueError(f"INVALID_BATCH_SIZE:{batch_size}")
    if (
        isinstance(queue_max_frames, bool)
        or not isinstance(queue_max_frames, int)
        or queue_max_frames < 1
    ):
        raise ValueError(f"INVALID_QUEUE_MAX_FRAMES:{queue_max_frames}")
    if (
        isinstance(queue_max_bytes, bool)
        or not isinstance(queue_max_bytes, int)
        or queue_max_bytes < 1
    ):
        raise ValueError(f"INVALID_QUEUE_MAX_BYTES:{queue_max_bytes}")


def _embedder_accepts_pil_images(image_embedder: Any) -> bool:
    if getattr(image_embedder, "__func__", None) is AuthenticSiglip2Session.embed_images:
        return True
    return bool(getattr(image_embedder, "accepts_pil_images", False))


def _embedder_supported_kwargs(image_embedder: Any) -> tuple[bool, bool]:
    try:
        params = inspect.signature(image_embedder).parameters
    except (TypeError, ValueError):
        return False, False
    has_var_kw = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
    return (
        has_var_kw or "batch_size" in params,
        has_var_kw or "synchronize" in params,
    )


def _invoke_image_embedder(
    image_embedder: Any,
    items: Sequence[Any],
    *,
    batch_size: int,
    synchronize: bool,
    supports_batch_size: bool,
    supports_synchronize: bool,
) -> np.ndarray:
    kwargs: dict[str, Any] = {}
    if supports_batch_size:
        kwargs["batch_size"] = batch_size
    if supports_synchronize:
        kwargs["synchronize"] = synchronize
    return np.asarray(image_embedder(items, **kwargs))


def _synchronize_embedder(image_embedder: Any) -> None:
    owner = getattr(image_embedder, "__self__", None)
    sync_fn = getattr(owner, "synchronize", None)
    if callable(sync_fn):
        sync_fn()
        return
    direct_sync = getattr(image_embedder, "synchronize", None)
    if callable(direct_sync):
        direct_sync()


def _call_sample_one_pass(
    snapshot: Path,
    interval_seconds: float,
    frames_dir: Path,
    stream: StreamInfo,
    *,
    expected_stream_index: int | None = None,
):
    try:
        params = inspect.signature(sample_one_pass).parameters
    except (TypeError, ValueError):
        params = {}
    has_var_kw = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
    accepts_stream_info = "stream_info" in params or has_var_kw
    accepts_stream_index = "stream_index" in params or has_var_kw
    if expected_stream_index is not None:
        if accepts_stream_index and accepts_stream_info:
            return sample_one_pass(
                snapshot,
                interval_seconds,
                frames_dir,
                stream_index=stream.stream_index,
                stream_info=stream,
            )
        if accepts_stream_index:
            return sample_one_pass(
                snapshot, interval_seconds, frames_dir, stream_index=stream.stream_index
            )
        if stream.stream_index != 0:
            raise ValueError("STREAM_AWARE_SAMPLER_UNAVAILABLE")
    if accepts_stream_info:
        return sample_one_pass(
            snapshot, interval_seconds, frames_dir, stream_info=stream
        )
    return sample_one_pass(snapshot, interval_seconds, frames_dir)


def _index_frames_streaming(
    snapshot: Path,
    interval_seconds: float,
    stream: StreamInfo,
    staging: Path,
    image_embedder: Any,
    *,
    batch_size: int,
    profile_sync: bool,
    queue_max_frames: int,
    queue_max_bytes: int,
    expected_stream_index: int | None = None,
) -> tuple[list[PersistedSample], list[Path], np.ndarray]:
    """Overlap raw RGB24 decode with concurrent thumbnail encoding and batched embedding."""
    supports_batch_size, supports_synchronize = _embedder_supported_kwargs(image_embedder)
    thumb_queue = _ByteBoundedQueue(
        max_frames=queue_max_frames, max_bytes=queue_max_bytes
    )
    embed_queue = _ByteBoundedQueue(
        max_frames=max(queue_max_frames, batch_size), max_bytes=queue_max_bytes
    )

    error_lock = threading.Lock()
    errors: list[BaseException] = []
    abort_event = threading.Event()

    def _fail(exc: BaseException) -> None:
        with error_lock:
            errors.append(exc)
        abort_event.set()
        thumb_queue.abort()
        embed_queue.abort()

    thumbnails_by_index: dict[int, Path] = {}
    samples_by_index: dict[int, PersistedSample] = {}
    vectors_by_index: dict[int, np.ndarray] = {}

    def _thumbnail_worker() -> None:
        try:
            while True:
                item = thumb_queue.get()
                if item is _QUEUE_EOF or item is _QUEUE_ABORTED:
                    return
                frame: RawRGBFrame = item
                thumbnail = staging / "thumbs" / f"{frame.index:06d}.jpg"
                make_thumbnail_from_image(frame.to_pil_image(), thumbnail)
                thumbnails_by_index[frame.index] = thumbnail
                samples_by_index[frame.index] = PersistedSample(
                    pts=frame.pts,
                    timebase_num=frame.timebase_num,
                    timebase_den=frame.timebase_den,
                    pts_time=frame.pts_time,
                    timestamp_human=frame.timestamp_human,
                    thumbnail_stage_path=thumbnail,
                )
        except BaseException as exc:  # noqa: BLE001
            _fail(exc)

    def _embed_worker() -> None:
        batch_indices: list[int] = []
        batch_images: list[Any] = []

        def _flush_batch() -> None:
            if not batch_images:
                return
            rows = _invoke_image_embedder(
                image_embedder,
                batch_images,
                batch_size=batch_size,
                synchronize=profile_sync,
                supports_batch_size=supports_batch_size,
                supports_synchronize=supports_synchronize,
            )
            if rows.ndim != 2 or rows.shape[0] != len(batch_indices):
                raise ValueError(
                    f"IMAGE_EMBED_ROW_MISMATCH:{getattr(rows, 'shape', None)}!={len(batch_indices)}"
                )
            for idx, row in zip(batch_indices, rows):
                vectors_by_index[idx] = np.asarray(row, dtype=np.float32)
            batch_indices.clear()
            batch_images.clear()

        try:
            while True:
                item = embed_queue.get()
                if item is _QUEUE_ABORTED:
                    return
                if item is _QUEUE_EOF:
                    _flush_batch()
                    return
                frame: RawRGBFrame = item
                batch_indices.append(frame.index)
                batch_images.append(frame.to_pil_image())
                if len(batch_images) >= batch_size:
                    _flush_batch()
        except BaseException as exc:  # noqa: BLE001
            _fail(exc)

    thumb_thread = threading.Thread(
        target=_thumbnail_worker, name="vip-thumbnail-worker", daemon=True
    )
    embed_thread = threading.Thread(
        target=_embed_worker, name="vip-embed-worker", daemon=True
    )
    thumb_thread.start()
    embed_thread.start()

    total_frames = 0
    try:
        for frame in stream_one_pass_rgb(
            snapshot,
            interval_seconds,
            stream_index=expected_stream_index,
            stream_info=stream,
        ):
            if abort_event.is_set():
                break
            nbytes = len(frame.rgb_bytes)
            if not thumb_queue.put(frame, nbytes):
                break
            if not embed_queue.put(frame, nbytes):
                break
            total_frames += 1
        thumb_queue.close()
        embed_queue.close()
    except BaseException as exc:  # noqa: BLE001
        _fail(exc)
    finally:
        if abort_event.is_set():
            thumb_queue.abort()
            embed_queue.abort()
        thumb_thread.join()
        embed_thread.join()

    if errors:
        raise errors[0]
    if total_frames == 0:
        raise ValueError("NO_SAMPLES")

    # Synchronize device once at source completion boundary.
    _synchronize_embedder(image_embedder)

    if (
        len(samples_by_index) != total_frames
        or len(thumbnails_by_index) != total_frames
        or len(vectors_by_index) != total_frames
    ):
        raise ValueError(
            f"PIPELINE_FRAME_COUNT_MISMATCH:decoded={total_frames}:"
            f"samples={len(samples_by_index)}:vectors={len(vectors_by_index)}"
        )

    samples = [samples_by_index[i] for i in range(total_frames)]
    thumbnail_paths = [thumbnails_by_index[i] for i in range(total_frames)]
    vectors = np.stack(
        [vectors_by_index[i] for i in range(total_frames)], axis=0
    ).astype(np.float32, copy=False)
    return samples, thumbnail_paths, vectors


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


def _stat_result_fingerprint(stat_result: os.stat_result) -> tuple[int, int, int, int, int]:
    return (
        stat_result.st_dev,
        stat_result.st_ino,
        stat_result.st_size,
        stat_result.st_mtime_ns,
        stat_result.st_ctime_ns,
    )


def _probe_expected_stream(snapshot: Path, stream_index: int):
    """Probe a selected stream while retaining the legacy one-argument seam."""
    try:
        parameters = inspect.signature(probe_stream).parameters.values()
        supports_selection = any(
            parameter.name == "stream_index"
            or parameter.kind is inspect.Parameter.VAR_KEYWORD
            for parameter in parameters
        )
    except (TypeError, ValueError):
        supports_selection = True
    if supports_selection:
        return probe_stream(snapshot, stream_index=stream_index)
    return probe_stream(snapshot)


def _sample_expected_stream(snapshot: Path, interval, staging: Path, stream_index: int):
    """Use stream-aware sampling, or allow only the legacy default-stream seam."""
    try:
        parameters = inspect.signature(sample_one_pass).parameters.values()
        supports_selection = any(
            parameter.name == "stream_index"
            or parameter.kind is inspect.Parameter.VAR_KEYWORD
            for parameter in parameters
        )
    except (TypeError, ValueError):
        supports_selection = True
    if supports_selection:
        return sample_one_pass(
            snapshot, interval, staging, stream_index=stream_index
        )
    if stream_index != 0:
        raise ValueError("STREAM_AWARE_SAMPLER_UNAVAILABLE")
    return sample_one_pass(snapshot, interval, staging)


def _source_stat_fingerprint(video: Path) -> tuple[int, int, int, int, int]:
    """Return metadata used to detect replacement and transient in-place writes.

    Uses ``lstat`` and requires a regular file so symlink swaps cannot spoof
    target metadata.  ctime is filesystem supplied; filesystems with coarse
    ctime resolution can miss multiple writes within one timestamp tick, so
    the digest check remains necessary and metadata is a supplementary
    mutation guard.
    """
    st = os.lstat(video)
    if not stat.S_ISREG(st.st_mode):
        raise ValueError("SOURCE_NOT_REGULAR_FILE")
    return _stat_result_fingerprint(st)


@contextmanager
def _open_regular_nofollow(locator: Path, error_code: str):
    """Open ``locator`` without following symlinks and verify it is a regular file."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(locator, flags)
    except OSError as exc:
        raise ValueError(error_code) from exc
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(error_code)
        handle = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with handle:
        yield handle


def _check_fd_fingerprint(
    fd: int,
    expected: tuple[int, int, int, int, int],
    error_code: str = "SOURCE_CHANGED_DURING_SNAPSHOT",
) -> None:
    if _stat_result_fingerprint(os.fstat(fd)) != expected:
        raise ValueError(error_code)


def _stream_hash_regular_nofollow(
    locator: Path,
    before: tuple[int, int, int, int, int],
    *,
    destination: Any = None,
    error_code: str = "SOURCE_CHANGED_DURING_SNAPSHOT",
) -> str:
    """Hash (and optionally copy) a regular no-follow source bound to ``before``."""
    hasher = hashlib.sha256()
    bytes_read = 0
    with _open_regular_nofollow(locator, error_code) as source:
        _check_fd_fingerprint(source.fileno(), before, error_code)
        for chunk in iter(lambda: source.read(1 << 20), b""):
            bytes_read += len(chunk)
            hasher.update(chunk)
            if destination is not None:
                destination.write(chunk)
        _check_fd_fingerprint(source.fileno(), before, error_code)
    if bytes_read != before[2]:
        raise ValueError(error_code)
    return hasher.hexdigest()


def _observe_source_locator(
    locator: Path,
) -> tuple[_LocatorObservation, tuple[int, int, int, int, int]]:
    """Compute a single-pass streaming SHA-256 of ``locator`` with stat guard."""
    locator = Path(locator)
    before = _source_stat_fingerprint(locator)
    source_sha256 = _stream_hash_regular_nofollow(locator, before)
    after = _source_stat_fingerprint(locator)
    if after != before:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")
    observation = _LocatorObservation(
        source_path=locator,
        source_sha256=source_sha256,
        last_observed_size=after[2],
        last_observed_mtime_ns=after[3],
        last_observed_at=_utc_now(),
    )
    return observation, before


def _verify_snapshot_identity(
    locator: Path,
    before: tuple[int, int, int, int, int],
    source_sha256: str,
    expected_sha256: str | None,
) -> None:
    if _source_stat_fingerprint(locator) != before:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")
    if expected_sha256 is not None and source_sha256 != expected_sha256:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")


def _copy_source_snapshot(
    locator: Path,
    snapshot: Path,
    *,
    expected_sha256: str | None = None,
    expected_fingerprint: tuple[int, int, int, int, int] | None = None,
) -> tuple[_LocatorObservation, tuple[int, int, int, int, int]]:
    """Capture bytes privately while computing SHA-256 in the same 1 MiB loop."""
    locator = Path(locator)
    snapshot = Path(snapshot)
    before = _source_stat_fingerprint(locator)
    if expected_fingerprint is not None and before != expected_fingerprint:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    with snapshot.open("wb") as destination:
        source_sha256 = _stream_hash_regular_nofollow(locator, before, destination=destination)
        destination.flush()
        os.fsync(destination.fileno())
    _verify_snapshot_identity(locator, before, source_sha256, expected_sha256)
    observation = _LocatorObservation(
        source_path=locator,
        source_sha256=source_sha256,
        last_observed_size=before[2],
        last_observed_mtime_ns=before[3],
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


def _revalidate_complete_reuse_locator(
    observation: _LocatorObservation,
    initial_fingerprint: tuple[int, int, int, int, int],
) -> None:
    """Re-verify regular no-follow locator bytes and digest before COMPLETE reuse."""
    locator = observation.source_path
    if _source_stat_fingerprint(locator) != initial_fingerprint:
        raise ValueError("SOURCE_CHANGED_DURING_INDEXING")
    revalidated_sha256 = _stream_hash_regular_nofollow(
        locator,
        initial_fingerprint,
        error_code="SOURCE_CHANGED_DURING_INDEXING",
    )
    if _source_stat_fingerprint(locator) != initial_fingerprint:
        raise ValueError("SOURCE_CHANGED_DURING_INDEXING")
    if revalidated_sha256 != observation.source_sha256:
        raise ValueError("SOURCE_CHANGED_DURING_INDEXING")


def _is_zero_arg_factory(obj: object) -> bool:
    return is_deferred_encoder(obj)


def _validate_v2_source_embedder(
    spec: GenerationSpec,
    image_embedder: object,
    _v2_write_permit: object | None,
) -> None:
    session = getattr(image_embedder, "__self__", None)
    if (
        _v2_write_permit is not _V2_WRITE_PERMIT
        or not is_loader_issued_authentic_session(session)
        or getattr(image_embedder, "__func__", None) is not AuthenticSiglip2Session.embed_images
    ):
        raise ValueError("V2_SOURCE_WRITE_REQUIRES_CHECKED_SESSION_AND_GATE")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")


def _commit_location_and_supersede(
    conn, observation: _LocatorObservation, source_sha256: str
) -> None:
    _upsert_location(conn, observation)
    _supersede_unreferenced_objects(conn, source_sha256)


def _stage_frame_thumbnails(
    frames: Sequence[Any], thumbs_dir: Path
) -> tuple[list[Path], list[PersistedSample]]:
    thumbnail_paths: list[Path] = []
    samples: list[PersistedSample] = []
    for index, frame in enumerate(frames):
        thumbnail = thumbs_dir / f"{index:06d}.jpg"
        make_thumbnail(frame.image_path, thumbnail)
        thumbnail_paths.append(thumbnail)
        samples.append(
            PersistedSample(
                pts=frame.pts,
                timebase_num=frame.timebase_num,
                timebase_den=frame.timebase_den,
                pts_time=frame.pts_time,
                timestamp_human=frame.timestamp_human,
                thumbnail_stage_path=thumbnail,
            )
        )
    return thumbnail_paths, samples


@dataclass(frozen=True)
class _SourceIndexContext:
    video: Path
    generation: GenerationPaths
    spec: GenerationSpec
    row_width_bytes: int
    v2_permit: object | None
    batch_size: int = DEFAULT_BATCH_SIZE
    profile_sync: bool = False
    queue_max_frames: int = DEFAULT_QUEUE_MAX_FRAMES
    queue_max_bytes: int = DEFAULT_QUEUE_MAX_BYTES


@dataclass(frozen=True)
class _StagedSnapshot:
    snapshot: Path
    observation: _LocatorObservation
    initial_fingerprint: tuple[int, int, int, int, int]


def _validate_resolved_embedder(
    spec: GenerationSpec, embedder: object, v2_write_permit: object | None
) -> Callable[[Sequence[Path]], np.ndarray]:
    if spec.schema_version == 2:
        _validate_v2_source_embedder(spec, embedder, v2_write_permit)
    elif not callable(embedder):
        raise ValueError("ENCODER_FACTORY_INVALID_RESULT")
    return embedder  # type: ignore[return-value]


def _prepare_source_embedder(
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | Callable[[], Callable[[Sequence[Path]], np.ndarray]],
    v2_write_permit: object | None,
) -> Callable[[Sequence[Path]], np.ndarray]:
    if not _is_zero_arg_factory(image_embedder):
        if spec.schema_version == 2:
            _validate_v2_source_embedder(spec, image_embedder, v2_write_permit)
        return image_embedder
    if spec.schema_version == 2 and v2_write_permit is not _V2_WRITE_PERMIT:
        raise ValueError("V2_SOURCE_WRITE_REQUIRES_CHECKED_SESSION_AND_GATE")
    return _validate_resolved_embedder(spec, image_embedder(), v2_write_permit)


def _try_reuse_complete_source(
    ctx: _SourceIndexContext,
    obs: _LocatorObservation,
    initial_fingerprint: tuple[int, int, int, int, int],
    *,
    expected_stream_index: int | None = None,
) -> SourceIndexResult | None:
    """Reuse an already COMPLETE source_object without staging or copying bytes."""
    sha256 = obs.source_sha256
    with closing(connect_db(ctx.generation, _v2_write_permit=ctx.v2_permit)) as conn:
        reconcile_vector_tail(ctx.generation, conn, ctx.row_width_bytes, _v2_write_permit=ctx.v2_permit)
        existing = conn.execute(
            "SELECT row_start, row_end, stream_index FROM source_objects WHERE source_sha256=? AND state='COMPLETE'",
            (sha256,),
        ).fetchone()
        if existing is None:
            return None
        if expected_stream_index is not None:
            indexed_stream = existing["stream_index"]
            if type(indexed_stream) is not int or indexed_stream < 0:
                raise ValueError("SOURCE_INDEX_STREAM_UNKNOWN")
            if indexed_stream != expected_stream_index:
                raise ValueError("SOURCE_INDEX_STREAM_MISMATCH")
        disposition = "REUSED_DUPLICATE" if _is_new_location(conn, ctx.video, sha256) else "SKIPPED_UNCHANGED"
        # A v2 attestation binds SQLite bytes; identical locations need no write.
        unchanged = conn.execute(
            "SELECT 1 FROM source_locations WHERE path=? AND source_sha256=?"
            " AND last_observed_size=? AND last_observed_mtime_ns=?",
            (str(ctx.video), sha256, obs.last_observed_size, obs.last_observed_mtime_ns),
        ).fetchone() is not None
        _revalidate_complete_reuse_locator(obs, initial_fingerprint)
        if ctx.spec.schema_version != 2 or not unchanged:
            with conn:
                _commit_location_and_supersede(conn, obs, sha256)
        return SourceIndexResult(
            str(ctx.video), sha256, disposition, int(existing["row_start"]), int(existing["row_end"]), None
        )


def _index_frames_batch(
    snapshot: Path,
    sampling_interval_seconds: float,
    stream: StreamInfo,
    staging: Path,
    resolved_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    batch_size: int,
    profile_sync: bool,
    expected_stream_index: int | None = None,
) -> tuple[list[PersistedSample], list[Path], np.ndarray]:
    frames = _call_sample_one_pass(
        snapshot,
        sampling_interval_seconds,
        staging / "frames",
        stream,
        expected_stream_index=expected_stream_index,
    )
    if not frames:
        raise ValueError("NO_SAMPLES")

    thumbnail_paths, samples = _stage_frame_thumbnails(frames, staging / "thumbs")

    supports_batch_size, supports_synchronize = _embedder_supported_kwargs(
        resolved_embedder
    )
    vectors = _invoke_image_embedder(
        resolved_embedder,
        [f.image_path for f in frames],
        batch_size=batch_size,
        synchronize=profile_sync,
        supports_batch_size=supports_batch_size,
        supports_synchronize=supports_synchronize,
    )
    _synchronize_embedder(resolved_embedder)
    return samples, thumbnail_paths, vectors


def _index_new_source(
    ctx: _SourceIndexContext,
    staged: _StagedSnapshot,
    staging: Path,
    resolved_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    expected_stream_index: int | None = None,
) -> SourceIndexResult:
    stream = (
        _probe_expected_stream(staged.snapshot, expected_stream_index)
        if expected_stream_index is not None
        else probe_stream(staged.snapshot)
    )
    if expected_stream_index is not None and stream.stream_index != expected_stream_index:
        raise ValueError("SOURCE_SNAPSHOT_STREAM_MISMATCH")
    use_streaming = (
        sample_one_pass is _DEFAULT_SAMPLE_ONE_PASS
        and _embedder_accepts_pil_images(resolved_embedder)
    )
    if use_streaming:
        samples, thumbnail_paths, vectors = _index_frames_streaming(
            staged.snapshot,
            ctx.spec.sampling_interval_seconds,
            stream,
            staging,
            resolved_embedder,
            batch_size=ctx.batch_size,
            profile_sync=ctx.profile_sync,
            queue_max_frames=ctx.queue_max_frames,
            queue_max_bytes=ctx.queue_max_bytes,
            expected_stream_index=expected_stream_index,
        )
    else:
        samples, thumbnail_paths, vectors = _index_frames_batch(
            staged.snapshot,
            ctx.spec.sampling_interval_seconds,
            stream,
            staging,
            resolved_embedder,
            batch_size=ctx.batch_size,
            profile_sync=ctx.profile_sync,
            expected_stream_index=expected_stream_index,
        )
    sha256 = staged.observation.source_sha256
    conn = connect_db(ctx.generation, _v2_write_permit=ctx.v2_permit)
    try:
        _check_locator_for_change_detection(staged.observation, staged.initial_fingerprint)
        _mark_in_progress(conn, staged.snapshot, sha256, stream)
        reconcile_vector_tail(ctx.generation, conn, ctx.row_width_bytes, _v2_write_permit=ctx.v2_permit)
        row_start, row_end = append_source_segment(
            ctx.generation,
            conn,
            source_sha256=sha256,
            source_metadata=_source_metadata(staged.snapshot, stream),
            samples=samples,
            normalized_vectors=vectors,
            expected_dim=ctx.spec.space.embedding_dim,
            stream_index=stream.stream_index,
            on_commit=partial(
                _commit_location_and_supersede,
                observation=staged.observation,
                source_sha256=sha256,
            ),
            _v2_write_permit=ctx.v2_permit,
        )
    finally:
        conn.close()
    _publish_thumbnails(ctx.generation, row_start, thumbnail_paths)
    return SourceIndexResult(str(ctx.video), sha256, "INDEXED", row_start, row_end, None)


def _handle_source_failure(
    generation: GenerationPaths, video: Path, source_sha256: str, exc: Exception
) -> SourceIndexResult:
    try:
        _record_failure(generation, video, source_sha256, exc)
    except Exception:  # failure recording must not replace the source failure
        pass
    error = f"{type(exc).__name__}:{exc}"
    if len(error) > 500:
        error = error[:497] + "..."
    return SourceIndexResult(str(video), source_sha256, "FAILED", None, None, error)


def index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | Callable[[], Callable[[Sequence[Path]], np.ndarray]],
    *,
    batch_size: int = DEFAULT_BATCH_SIZE,
    profile_sync: bool = False,
    queue_max_frames: int = DEFAULT_QUEUE_MAX_FRAMES,
    queue_max_bytes: int = DEFAULT_QUEUE_MAX_BYTES,
    expected_source_sha256: str | None = None,
    expected_stream_index: int | None = None,
    _v2_write_permit: object | None = None,
) -> SourceIndexResult:
    """Index one source, or explain why it was skipped/reused/failed."""
    _validate_pipeline_params(batch_size, queue_max_frames, queue_max_bytes)
    resolved_embedder = _prepare_source_embedder(spec, image_embedder, _v2_write_permit)
    video, source_sha256 = Path(video), ""
    staging = generation.staging / f"source-{uuid.uuid4().hex[:12]}"
    try:
        v2_permit = _V2_WRITE_PERMIT if spec.schema_version == 2 else None
        ctx = _SourceIndexContext(
            video,
            generation,
            spec,
            _row_width_bytes(spec),
            v2_permit,
            batch_size=batch_size,
            profile_sync=profile_sync,
            queue_max_frames=queue_max_frames,
            queue_max_bytes=queue_max_bytes,
        )
        observation, initial_fingerprint = _observe_source_locator(video)
        source_sha256 = observation.source_sha256
        if expected_source_sha256 is not None and source_sha256 != expected_source_sha256:
            raise ValueError("SOURCE_SNAPSHOT_DIGEST_MISMATCH")
        reused = _try_reuse_complete_source(
            ctx, observation, initial_fingerprint, expected_stream_index=expected_stream_index
        )
        if reused is not None:
            return reused
        staging.mkdir(parents=True, exist_ok=True)
        snapshot = staging / "source.snapshot"
        observation, initial_fingerprint = _copy_source_snapshot(
            video,
            snapshot,
            expected_sha256=source_sha256,
            expected_fingerprint=initial_fingerprint,
        )
        source_sha256 = observation.source_sha256
        staged = _StagedSnapshot(snapshot, observation, initial_fingerprint)
        return _index_new_source(
            ctx, staged, staging, resolved_embedder, expected_stream_index=expected_stream_index
        )
    except Exception as exc:  # noqa: BLE001 - a per-source failure must not abort the run
        return _handle_source_failure(generation, video, source_sha256, exc)
    finally:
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
                        "UPDATE samples SET active=0 WHERE source_sha256=? AND active=1",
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
    newly_superseded = [
        str(row[0])
        for row in conn.execute(
            "SELECT source_sha256 FROM source_objects"
            " WHERE state='COMPLETE' AND active=1"
            "   AND source_sha256 NOT IN (SELECT source_sha256 FROM source_locations)"
            "   AND source_sha256 != ?",
            (current_sha256,),
        ).fetchall()
    ]
    if not newly_superseded:
        return
    chunk_size = 500
    for offset in range(0, len(newly_superseded), chunk_size):
        batch = tuple(newly_superseded[offset : offset + chunk_size])
        placeholders = ",".join("?" * len(batch))
        conn.execute(
            f"UPDATE source_objects SET state='SUPERSEDED', active=0"
            f" WHERE state='COMPLETE' AND active=1 AND source_sha256 IN ({placeholders})",
            batch,
        )
        conn.execute(
            f"UPDATE samples SET active=0"
            f" WHERE active=1 AND source_sha256 IN ({placeholders})",
            batch,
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


def _match_unchanged_sources(conn, input_path: Path) -> tuple[SourceIndexResult, ...] | None:
    results = []
    for video in discover_inputs(input_path):
        try:
            before = _source_stat_fingerprint(video)
            digest = sha256_file(video)
            after = _source_stat_fingerprint(video)
        except OSError:
            return None
        if before != after:
            return None
        row = conn.execute(
            "SELECT o.row_start, o.row_end, l.last_observed_size, l.last_observed_mtime_ns"
            " FROM source_locations l JOIN source_objects o ON o.source_sha256=l.source_sha256"
            " WHERE l.path=? AND l.source_sha256=? AND o.state='COMPLETE'",
            (str(video), digest),
        ).fetchone()
        if row is None or (row[2], row[3]) != (after[2], after[3]):
            return None
        results.append(SourceIndexResult(str(video), digest, "SKIPPED_UNCHANGED",
                                         int(row[0]), int(row[1]), None))
    return tuple(results)


def _unchanged_inputs(
    input_path: Path, index_root: Path, spec: GenerationSpec, base_attestation_sha256: str | None,
) -> tuple[SourceIndexResult, ...] | None:
    """Return a read-only no-op result while holding the existing generation locks."""
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    if not paths.manifest.is_file() or not paths.lock.is_file():
        return None
    if spec.schema_version == 2 and not base_attestation_sha256:
        return None
    root_lock = (WriterLock.existing_shared(paths.root.parent / ".creation.lock")
                 if spec.schema_version == 2 else nullcontext())
    with root_lock, WriterLock.existing_shared(paths.lock):
        validate_manifest_compatibility(load_manifest(paths.manifest), spec)
        if spec.schema_version == 2:
            from persistent_local_index.generation_provenance import verify_generation_attestation
            verify_generation_attestation(paths, base_attestation_sha256)
        # Immutable SQLite ignores WAL. If sidecars exist, leave recovery to
        # the existing writer path instead of treating the main file as current.
        if any(Path(str(paths.database) + suffix).exists() for suffix in ("-wal", "-shm")):
            return None
        conn = connect_db(paths, readonly=True, immutable=True)
        try:
            rows, committed_bytes = read_committed_counts(conn)
            require_committed_geometry(rows, committed_bytes, _row_width_bytes(spec))
            mirror = read_manifest_committed_rows(load_manifest(paths.manifest))
            if mirror > rows:
                raise ValueError(f"MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE:{mirror}>{rows}")
            physical = paths.vectors.stat().st_size if paths.vectors.exists() else 0
            if physical < committed_bytes:
                raise ValueError(f"VECTOR_FILE_SHORTER_THAN_COMMITTED:{physical}<{committed_bytes}")
            # A stale mirror or excess tail needs the existing repair path.
            if mirror != rows or physical != committed_bytes or not paths.vectors.is_file():
                return None
            return _match_unchanged_sources(conn, input_path)
        finally:
            conn.close()


def _checkpoint_for_receipt(generation: GenerationPaths, spec: GenerationSpec) -> None:
    conn = connect_db(
        generation,
        _v2_write_permit=_V2_WRITE_PERMIT if spec.schema_version == 2 else None,
    )
    try:
        busy, frames, checkpointed = conn.execute(
            "PRAGMA wal_checkpoint(TRUNCATE)"
        ).fetchone()
        incomplete = frames >= 0 and checkpointed != frames
        if busy or incomplete:
            raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
    finally:
        conn.close()


def _discover_bound_inputs(input_path: Path, expected_source_sha256: str | None, expected_stream_index: int | None):
    inputs = discover_inputs(input_path)
    if expected_source_sha256 is None and expected_stream_index is None:
        return inputs
    if len(inputs) != 1 or Path(inputs[0]) != Path(input_path):
        raise ValueError("EXPECTED_SOURCE_IDENTITY_REQUIRES_SINGLE_FILE_INPUT")
    return inputs


class _IndexEncoder:
    """Keep the session and its encoder together for the entire writer invocation."""

    def __init__(self, embedder, spec: GenerationSpec, authentic: bool):
        self.lazy = _is_zero_arg_factory(embedder)
        self._embedder = embedder
        self._spec = spec
        self._authentic = authentic
        self.session = None
        if not self.lazy:
            self._bind(embedder)

    def _bind(self, session) -> None:
        if self._authentic:
            self._embedder = self._authenticated_encoder(session)
        elif self.lazy and not callable(session):
            raise ValueError("ENCODER_FACTORY_INVALID_RESULT")
        else:
            self._embedder = session
        self.session = session

    def _authenticated_encoder(self, session):
        if not is_loader_issued_authentic_session(session):
            raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
        if not authentic_session_matches_space(session, self._spec.space):
            raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
        return session.embed_images

    def resolve(self):
        if self.lazy and self.session is None:
            self._bind(self._embedder())
        return self._embedder


def _reconcile_index_tail(generation, spec):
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


def index_inputs(
    input_path: Path,
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | Callable[[], object] | object,
    *,
    batch_size: int = DEFAULT_BATCH_SIZE,
    profile_sync: bool = False,
    queue_max_frames: int = DEFAULT_QUEUE_MAX_FRAMES,
    queue_max_bytes: int = DEFAULT_QUEUE_MAX_BYTES,
    expected_source_sha256: str | None = None,
    expected_stream_index: int | None = None,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
) -> IndexSummary:
    """Index every authorized input under ONE writer lock for the invocation."""
    _validate_pipeline_params(batch_size, queue_max_frames, queue_max_bytes)
    authentic_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    encoder = _IndexEncoder(image_embedder, spec, authentic_v2)
    if authentic_v2 and not execution_authorization_ref:
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")

    unchanged = None
    if encoder.lazy and expected_source_sha256 is None and expected_stream_index is None:
        unchanged = _unchanged_inputs(Path(input_path), Path(index_root), spec, base_attestation_sha256)
    if unchanged is not None:
        return IndexSummary(spec.generation_id, 0, len(unchanged), 0, 0, unchanged)
    # Materialize before generation creation, schema writes and failure records.
    source_embedder = encoder.resolve()

    with _index_generation_lock(
        Path(index_root), spec, session=encoder.session if authentic_v2 else None,
        base_attestation_sha256=base_attestation_sha256,
    ) as (generation, prior_attestation):
        _reconcile_index_tail(generation, spec)
        inputs = _discover_bound_inputs(input_path, expected_source_sha256, expected_stream_index)
        results = tuple(
            index_one_source(
                video, generation, spec, source_embedder,
                batch_size=batch_size,
                profile_sync=profile_sync,
                queue_max_frames=queue_max_frames,
                queue_max_bytes=queue_max_bytes,
                expected_source_sha256=expected_source_sha256,
                expected_stream_index=expected_stream_index,
                _v2_write_permit=_V2_WRITE_PERMIT if authentic_v2 else None,
            )
            for video in inputs
        )
        if authentic_v2 and not any(result.disposition == "FAILED" for result in results):
            _checkpoint_for_receipt(generation, spec)
            from persistent_local_index.generation_provenance import finalize_generation_receipt
            from persistent_local_index.generation_provenance import artifact_set
            unchanged = bool(prior_attestation) and (
                prior_attestation.receipt.get("artifacts") == artifact_set(generation, spec)[0]
            )
            if not unchanged:
                finalize_generation_receipt(
                    generation, spec, session=encoder.session,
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


def _require_resume_evidence(target, base_attestation_sha256):
    if not (target / "manifest.json").is_file():
        raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
    if not base_attestation_sha256:
        raise ValueError("BASE_ATTESTATION_REQUIRED")


@contextmanager
def _resume_verified_generation(index_root, spec, target, base_attestation_sha256):
    from persistent_local_index.storage import _reject_sibling_generation_with_other_space

    _require_resume_evidence(target, base_attestation_sha256)
    generations = target.parent
    with WriterLock.existing_exclusive(generations / ".creation.lock"):
        generation = generation_paths(target)
        _reject_sibling_generation_with_other_space(generations, spec)
        with WriterLock.existing_exclusive(generation.lock):
            from persistent_local_index.generation_provenance import verify_generation_attestation
            verified = verify_generation_attestation(generation, base_attestation_sha256)
            yield _open_generation_after_checks(index_root, spec), verified


@contextmanager
def _index_generation_lock(
    index_root: Path, spec: GenerationSpec, *, session: object | None,
    base_attestation_sha256: str | None,
):
    """Acquire v2 trust and writer locks before write-open; v1 keeps its old path."""
    trusted_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    target = index_root / "generations" / spec.generation_id
    if target.exists():
        if trusted_v2:
            with _resume_verified_generation(index_root, spec, target, base_attestation_sha256) as opened:
                yield opened
        else:
            generation = _open_generation_after_checks(index_root, spec)
            with WriterLock(generation.lock):
                yield generation, None
        return

    from persistent_local_index.storage import _reject_sibling_generation_with_other_space
    generations = index_root / "generations"
    _reject_sibling_generation_with_other_space(generations, spec)
    generations.mkdir(parents=True, exist_ok=True)
    with ExitStack() as locks:
        with WriterLock.blocking_exclusive(generations / ".creation.lock"):
            generation, writer = _creation_writer(index_root, spec, target, base_attestation_sha256)
            locks.enter_context(writer)
        # Keep the generation locked after releasing the creation lock.
        verified = None
        if trusted_v2 and target.exists() and base_attestation_sha256:
            from persistent_local_index.generation_provenance import verify_generation_attestation
            verified = verify_generation_attestation(generation, base_attestation_sha256)
            generation = _open_generation_after_checks(index_root, spec)
        yield generation, verified


def _creation_writer(index_root, spec, target, base_attestation_sha256):
    """A concurrent creator may have published the target while we waited."""
    if not target.exists():
        generation = _open_generation_after_checks(index_root, spec)
        return generation, WriterLock.blocking_exclusive(generation.lock)
    if spec.schema_version == 2 and spec.provenance_contract_version == 1:
        _require_resume_evidence(target, base_attestation_sha256)
        generation = generation_paths(target)
        return generation, WriterLock.existing_exclusive(generation.lock)
    generation = generation_paths(target)
    return generation, WriterLock.blocking_exclusive(generation.lock)


def _open_generation_after_checks(index_root: Path, spec: GenerationSpec) -> GenerationPaths:
    if spec.schema_version == 2:
        if spec.provenance_contract_version != 1:
            raise ValueError("SCHEMA_V2_REQUIRES_PROVENANCE_CONTRACT_V1")
        return open_or_create_generation(
            index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
        )
    return open_or_create_generation(index_root, spec)
