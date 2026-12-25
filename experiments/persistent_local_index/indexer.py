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

import os
import shutil
import traceback
import uuid
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from persistent_local_index.media import (
    make_thumbnail,
    probe_stream,
    sample_one_pass,
    sha256_file,
)
from persistent_local_index.model_space import GenerationSpec, load_manifest, validate_manifest_compatibility
from persistent_local_index.embedding import is_deferred_encoder
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    _validate_vectors,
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


def index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | Callable[[], Callable[[Sequence[Path]], np.ndarray]],
    *,
    _v2_write_permit: object | None = None,
) -> SourceIndexResult:
    """Index one source, or explain why it was skipped/reused/failed."""
    lazy_factory = _is_zero_arg_factory(image_embedder)
    if spec.schema_version == 2:
        if lazy_factory:
            if _v2_write_permit is not _V2_WRITE_PERMIT:
                raise ValueError("V2_SOURCE_WRITE_REQUIRES_CHECKED_SESSION_AND_GATE")
        else:
            _validate_v2_source_embedder(spec, image_embedder, _v2_write_permit)
    if lazy_factory:
        # Direct callers also validate before staging or recording source failures.
        image_embedder = image_embedder()
        if spec.schema_version == 2:
            _validate_v2_source_embedder(spec, image_embedder, _v2_write_permit)
        elif not callable(image_embedder):
            raise ValueError("ENCODER_FACTORY_INVALID_RESULT")
        lazy_factory = False
    video = Path(video)
    display_path = str(video)
    source_sha256 = ""
    staging = generation.staging / f"source-{uuid.uuid4().hex[:12]}"
    try:
        row_width_bytes = _row_width_bytes(spec)
        staging.mkdir(parents=True, exist_ok=True)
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
                # A v2 attestation binds the SQLite bytes. An identical location
                # needs no write merely to advance its observation timestamp.
                location = conn.execute(
                    "SELECT source_sha256, last_observed_size, last_observed_mtime_ns"
                    " FROM source_locations WHERE path=?", (str(video),)
                ).fetchone()
                unchanged_location = location is not None and tuple(location) == (
                    source_sha256, observation.last_observed_size, observation.last_observed_mtime_ns
                )
                if spec.schema_version == 2 and lazy_factory and not unchanged_location:
                    # Validate before any location mutation. A failed factory
                    # must leave the previously attested generation intact.
                    _validate_v2_source_embedder(spec, image_embedder(), _v2_write_permit)
                # This bounded recheck detects changes observed before association.
                # A change after it and before SQLite commit remains possible.
                _check_locator_for_change_detection(observation, initial_fingerprint)
                if spec.schema_version != 2 or not unchanged_location:
                    with conn:
                        _upsert_location(conn, observation)
                return SourceIndexResult(
                    display_path, source_sha256, disposition,
                    int(existing["row_start"]), int(existing["row_end"]), None,
                )
        finally:
            conn.close()

        stream = probe_stream(snapshot)
        frames = sample_one_pass(snapshot, spec.sampling_interval_seconds, staging / "frames")
        if not frames:
            raise ValueError("NO_SAMPLES")

        thumbnail_paths: list[Path] = []
        samples: list[PersistedSample] = []
        for index, frame in enumerate(frames):
            thumbnail = staging / "thumbs" / f"{index:06d}.jpg"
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

        resolved_embedder = image_embedder() if lazy_factory else image_embedder
        if lazy_factory and spec.schema_version == 2:
            _validate_v2_source_embedder(spec, resolved_embedder, _v2_write_permit)
        vectors = np.asarray(resolved_embedder([f.image_path for f in frames]))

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
                samples=samples,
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


def _record_failure(
    generation: GenerationPaths,
    video: Path,
    source_sha256: str,
    exc: Exception,
    *,
    _v2_write_permit: object | None = None,
) -> None:
    """Record FAILED without disturbing any previously COMPLETE source."""
    if not source_sha256:
        return
    try:
        conn = connect_db(generation, _v2_write_permit=_v2_write_permit)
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
# invocation-level & v2 staged batch commit
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class _StagedSource:
    video: Path
    display_path: str
    source_sha256: str
    observation: _LocatorObservation | None = None
    initial_fingerprint: tuple[int, int, int, int, int] | None = None
    snapshot: Path | None = None
    stream: object | None = None
    samples: list[PersistedSample] | None = None
    thumbnail_paths: list[Path] | None = None
    vectors: np.ndarray | None = None
    reused_from_preflight: bool = False
    error: str | None = None


def _unchanged_source_batch(
    input_paths: Sequence[Path],
    index_root: Path,
    spec: GenerationSpec,
    base_attestation_sha256: str | None,
) -> tuple[SourceIndexResult, ...] | None:
    """Return a read-only no-op result while holding the existing generation locks."""
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    if not paths.manifest.is_file() or not paths.lock.is_file():
        return None
    if spec.schema_version == 2 and not base_attestation_sha256:
        return None
    root_lock = (
        WriterLock.existing_shared(paths.root.parent / ".creation.lock")
        if spec.schema_version == 2
        else nullcontext()
    )
    with root_lock, WriterLock.existing_shared(paths.lock):
        validate_manifest_compatibility(load_manifest(paths.manifest), spec)
        if spec.schema_version == 2:
            from persistent_local_index.generation_provenance import verify_generation_attestation

            verify_generation_attestation(
                paths, base_attestation_sha256, verification_mode="sealed_header"
            )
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
            results = []
            for video in input_paths:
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
                results.append(
                    SourceIndexResult(
                        str(video), digest, "SKIPPED_UNCHANGED", int(row[0]), int(row[1]), None
                    )
                )
            return tuple(results)
        finally:
            conn.close()


def _unchanged_inputs(
    input_path: Path, index_root: Path, spec: GenerationSpec, base_attestation_sha256: str | None,
) -> tuple[SourceIndexResult, ...] | None:
    """Return a read-only no-op result while holding the existing generation locks."""
    paths = generation_paths(index_root / "generations" / spec.generation_id)
    if not paths.manifest.is_file() or not paths.lock.is_file():
        return None
    if spec.schema_version == 2 and not base_attestation_sha256:
        return None
    return _unchanged_source_batch(
        discover_inputs(input_path), index_root, spec, base_attestation_sha256
    )


def _resolve_batch_embedder(
    spec: GenerationSpec,
    image_embedder: Any,
    authentic_v2: bool,
) -> tuple[object | None, Callable[[Sequence[Path]], np.ndarray]]:
    """Materialize (if deferred) and validate the embedder/session for a batch."""
    if _is_zero_arg_factory(image_embedder):
        produced = image_embedder()
        if authentic_v2:
            if not is_loader_issued_authentic_session(produced):
                raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
            if not authentic_session_matches_space(produced, spec.space):
                raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
            return produced, produced.embed_images
        if not callable(produced):
            raise ValueError("ENCODER_FACTORY_INVALID_RESULT")
        return produced, produced

    if authentic_v2:
        if not is_loader_issued_authentic_session(image_embedder):
            raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
        if not authentic_session_matches_space(image_embedder, spec.space):
            raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
        return image_embedder, image_embedder.embed_images
    return image_embedder, image_embedder


def _preflight_v2_batch_staging(
    index_root: Path,
    spec: GenerationSpec,
    *,
    base_attestation_sha256: str | None,
) -> tuple[Path, set[str]]:
    """Preflight v2 trust under shared locks (without blocking readers) and select a staging dir."""
    from persistent_local_index.generation_provenance import verify_generation_attestation
    from persistent_local_index.storage import _reject_sibling_generation_with_other_space

    generations = index_root / "generations"
    target = generations / spec.generation_id
    batch_id = f"batch-{uuid.uuid4().hex[:12]}"
    if target.exists():
        if not (target / "manifest.json").is_file():
            raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
        if not base_attestation_sha256:
            raise ValueError("BASE_ATTESTATION_REQUIRED")
        generation = generation_paths(target)
        with WriterLock.existing_shared(generations / ".creation.lock"):
            _reject_sibling_generation_with_other_space(generations, spec)
            with WriterLock.existing_shared(generation.lock):
                verify_generation_attestation(
                    generation,
                    base_attestation_sha256,
                    verification_mode="sealed_header",
                )
                conn = connect_db(generation, readonly=True, immutable=True)
                try:
                    known_complete = {
                        str(row[0])
                        for row in conn.execute(
                            "SELECT source_sha256 FROM source_objects WHERE state='COMPLETE'"
                        )
                    }
                finally:
                    conn.close()
        return generation.staging / batch_id, known_complete

    _reject_sibling_generation_with_other_space(generations, spec)
    return index_root / ".staging" / batch_id, set()


def _stage_one_source(
    video: Path,
    batch_staging: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    known_complete_shas: set[str],
) -> _StagedSource:
    """Decode, sample, thumbnail, and embed one source in staging outside writer locks."""
    video = Path(video)
    display_path = str(video)
    source_sha256 = ""
    staging = batch_staging / f"source-{uuid.uuid4().hex[:12]}"
    try:
        _row_width_bytes(spec)
        staging.mkdir(parents=True, exist_ok=True)
        observation, initial_fingerprint = _copy_source_snapshot(
            video, staging / "source.snapshot"
        )
        source_sha256 = observation.source_sha256
        snapshot = staging / "source.snapshot"
        if source_sha256 in known_complete_shas:
            return _StagedSource(
                video=video,
                display_path=display_path,
                source_sha256=source_sha256,
                observation=observation,
                initial_fingerprint=initial_fingerprint,
                snapshot=snapshot,
                reused_from_preflight=True,
            )

        stream = probe_stream(snapshot)
        frames = sample_one_pass(snapshot, spec.sampling_interval_seconds, staging / "frames")
        if not frames:
            raise ValueError("NO_SAMPLES")

        thumbnail_paths: list[Path] = []
        samples: list[PersistedSample] = []
        for index, frame in enumerate(frames):
            thumbnail = staging / "thumbs" / f"{index:06d}.jpg"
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

        vectors = _validate_vectors(
            np.asarray(image_embedder([f.image_path for f in frames])),
            len(samples),
            expected_dim=spec.space.embedding_dim,
        )
        known_complete_shas.add(source_sha256)
        return _StagedSource(
            video=video,
            display_path=display_path,
            source_sha256=source_sha256,
            observation=observation,
            initial_fingerprint=initial_fingerprint,
            snapshot=snapshot,
            stream=stream,
            samples=samples,
            thumbnail_paths=thumbnail_paths,
            vectors=vectors,
        )
    except Exception as exc:  # noqa: BLE001 - isolate per-source failure
        error = f"{type(exc).__name__}:{exc}"
        if len(error) > 500:
            error = error[:497] + "..."
        return _StagedSource(
            video=video,
            display_path=display_path,
            source_sha256=source_sha256,
            error=error,
        )


def _commit_staged_source(
    staged: _StagedSource,
    generation: GenerationPaths,
    spec: GenerationSpec,
    *,
    row_width_bytes: int,
    _v2_write_permit: object | None = None,
) -> SourceIndexResult:
    """Commit one pre-staged source under the exclusive generation commit lock."""
    if staged.error is not None:
        try:
            _record_failure(
                generation,
                staged.video,
                staged.source_sha256,
                RuntimeError(staged.error),
                _v2_write_permit=_v2_write_permit,
            )
        except Exception:
            pass
        return SourceIndexResult(
            staged.display_path, staged.source_sha256, "FAILED", None, None, staged.error
        )

    assert staged.observation is not None and staged.initial_fingerprint is not None
    try:
        conn = connect_db(generation, _v2_write_permit=_v2_write_permit)
        try:
            reconcile_vector_tail(
                generation, conn, row_width_bytes, _v2_write_permit=_v2_write_permit
            )
            existing = conn.execute(
                "SELECT state, row_start, row_end, active FROM source_objects WHERE source_sha256=?",
                (staged.source_sha256,),
            ).fetchone()
            if existing is not None and existing["state"] == "COMPLETE":
                disposition = (
                    "REUSED_DUPLICATE"
                    if _is_new_location(conn, staged.video, staged.source_sha256)
                    else "SKIPPED_UNCHANGED"
                )
                # A v2 attestation binds the SQLite bytes. An identical location
                # needs no write merely to advance its observation timestamp.
                location = conn.execute(
                    "SELECT source_sha256, last_observed_size, last_observed_mtime_ns"
                    " FROM source_locations WHERE path=?",
                    (str(staged.video),),
                ).fetchone()
                unchanged_location = location is not None and tuple(location) == (
                    staged.source_sha256,
                    staged.observation.last_observed_size,
                    staged.observation.last_observed_mtime_ns,
                )
                _check_locator_for_change_detection(
                    staged.observation, staged.initial_fingerprint
                )
                if spec.schema_version != 2 or not unchanged_location:
                    with conn:
                        _upsert_location(conn, staged.observation)
                return SourceIndexResult(
                    staged.display_path,
                    staged.source_sha256,
                    disposition,
                    int(existing["row_start"]),
                    int(existing["row_end"]),
                    None,
                )

            if (
                staged.reused_from_preflight
                or staged.snapshot is None
                or staged.stream is None
                or staged.samples is None
                or staged.thumbnail_paths is None
                or staged.vectors is None
            ):
                raise ValueError("STAGED_SOURCE_MISSING_EMBEDDINGS")

            _check_locator_for_change_detection(
                staged.observation, staged.initial_fingerprint
            )
            _mark_in_progress(conn, staged.snapshot, staged.source_sha256, staged.stream)
            reconcile_vector_tail(
                generation, conn, row_width_bytes, _v2_write_permit=_v2_write_permit
            )
            row_start, row_end = append_source_segment(
                generation,
                conn,
                source_sha256=staged.source_sha256,
                source_metadata=_source_metadata(staged.snapshot, staged.stream),
                samples=staged.samples,
                normalized_vectors=staged.vectors,
                expected_dim=spec.space.embedding_dim,
                stream_index=staged.stream.stream_index,
                _v2_write_permit=_v2_write_permit,
            )
            with conn:
                _upsert_location(conn, staged.observation)
                _supersede_unreferenced_objects(conn, staged.source_sha256)
        finally:
            conn.close()

        _publish_thumbnails(generation, row_start, staged.thumbnail_paths)
        return SourceIndexResult(
            staged.display_path, staged.source_sha256, "INDEXED", row_start, row_end, None
        )
    except Exception as exc:  # noqa: BLE001 - isolate per-source failure
        try:
            _record_failure(
                generation,
                staged.video,
                staged.source_sha256,
                exc,
                _v2_write_permit=_v2_write_permit,
            )
        except Exception:
            pass
        error = f"{type(exc).__name__}:{exc}"
        if len(error) > 500:
            error = error[:497] + "..."
        return SourceIndexResult(
            staged.display_path, staged.source_sha256, "FAILED", None, None, error
        )


def index_source_batch(
    input_paths: Sequence[Path],
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | Callable[[], object] | object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
) -> IndexSummary:
    """Index an explicit ordered sequence of authorized inputs in one generation commit."""
    authentic_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    if authentic_v2 and not execution_authorization_ref:
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")

    resolved_root = Path(index_root)
    paths_tuple = tuple(Path(path) for path in input_paths)
    if _is_zero_arg_factory(image_embedder):
        unchanged = _unchanged_source_batch(
            paths_tuple, resolved_root, spec, base_attestation_sha256
        )
        if unchanged is not None:
            return IndexSummary(spec.generation_id, 0, len(unchanged), 0, 0, unchanged)

    # Refusal must precede generation creation, staging, schema writes and failure records.
    session, resolved_embedder = _resolve_batch_embedder(spec, image_embedder, authentic_v2)

    if not authentic_v2:
        with _index_generation_lock(
            resolved_root, spec, session=None, base_attestation_sha256=base_attestation_sha256,
        ) as (generation, _prior_attestation):
            conn = connect_db(generation)
            try:
                reconcile_vector_tail(generation, conn, _row_width_bytes(spec))
            finally:
                conn.close()
            results = tuple(
                index_one_source(video, generation, spec, resolved_embedder)
                for video in paths_tuple
            )
        return IndexSummary(
            generation_id=spec.generation_id,
            indexed=sum(1 for r in results if r.disposition == "INDEXED"),
            skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
            reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
            failed=sum(1 for r in results if r.disposition == "FAILED"),
            results=results,
        )

    # Schema v2 path: stage decode/sample/embed OUTSIDE exclusive locks so
    # concurrent v2 readers do not block during ingest, then acquire exclusive
    # locks only for commit, WAL truncation checkpoint, and single receipt seal.
    batch_staging, known_complete_shas = _preflight_v2_batch_staging(
        resolved_root, spec, base_attestation_sha256=base_attestation_sha256
    )
    row_width_bytes = _row_width_bytes(spec)
    try:
        staged_items = tuple(
            _stage_one_source(
                video,
                batch_staging,
                spec,
                resolved_embedder,
                known_complete_shas=known_complete_shas,
            )
            for video in paths_tuple
        )
        with _index_generation_lock(
            resolved_root,
            spec,
            session=session,
            base_attestation_sha256=base_attestation_sha256,
        ) as (generation, prior_attestation):
            conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
            try:
                reconcile_vector_tail(
                    generation, conn, row_width_bytes, _v2_write_permit=_V2_WRITE_PERMIT
                )
            finally:
                conn.close()

            results = tuple(
                _commit_staged_source(
                    staged,
                    generation,
                    spec,
                    row_width_bytes=row_width_bytes,
                    _v2_write_permit=_V2_WRITE_PERMIT,
                )
                for staged in staged_items
            )
            if not any(result.disposition == "FAILED" for result in results):
                conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
                try:
                    busy, frames, checkpointed = conn.execute(
                        "PRAGMA wal_checkpoint(TRUNCATE)"
                    ).fetchone()
                    if busy or (frames >= 0 and checkpointed != frames):
                        raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
                finally:
                    conn.close()
                from persistent_local_index.generation_provenance import (
                    artifact_set,
                    finalize_generation_receipt,
                    seal_generation_artifacts,
                )

                computed_artifact_set = artifact_set(generation, spec)
                unchanged = bool(prior_attestation) and (
                    prior_attestation.receipt.get("artifacts") == computed_artifact_set[0]
                )
                if unchanged:
                    seal_generation_artifacts(generation)
                else:
                    finalize_generation_receipt(
                        generation,
                        spec,
                        session=session,
                        revision=(
                            int(prior_attestation.receipt.get("artifact_revision", 0)) + 1
                            if prior_attestation
                            else 1
                        ),
                        base_receipt_sha256=(
                            prior_attestation.receipt_sha256 if prior_attestation else None
                        ),
                        base_attestation_sha256=base_attestation_sha256,
                        execution_authorization_ref=execution_authorization_ref,
                        precomputed_artifact_set=computed_artifact_set,
                    )
    finally:
        shutil.rmtree(batch_staging, ignore_errors=True)
        # Clean up temporary .staging parent if empty (used only before first v2 creation).
        staging_parent = batch_staging.parent
        if staging_parent.name == ".staging":
            try:
                staging_parent.rmdir()
            except OSError:
                pass

    return IndexSummary(
        generation_id=spec.generation_id,
        indexed=sum(1 for r in results if r.disposition == "INDEXED"),
        skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
        reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
        failed=sum(1 for r in results if r.disposition == "FAILED"),
        results=results,
    )


def index_inputs(
    input_path: Path,
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | Callable[[], object] | object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
) -> IndexSummary:
    """Index every authorized input under ONE writer lock for the invocation."""
    return index_source_batch(
        discover_inputs(input_path),
        index_root,
        spec,
        image_embedder,
        base_attestation_sha256=base_attestation_sha256,
        execution_authorization_ref=execution_authorization_ref,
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
            from persistent_local_index.generation_provenance import (
                unseal_generation_artifacts_for_write,
                verify_generation_attestation,
            )
            verified = verify_generation_attestation(
                generation, base_attestation_sha256, verification_mode="sealed_header"
            )
            unseal_generation_artifacts_for_write(generation)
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
            from persistent_local_index.generation_provenance import (
                unseal_generation_artifacts_for_write,
                verify_generation_attestation,
            )
            verified = verify_generation_attestation(
                generation, base_attestation_sha256, verification_mode="sealed_header"
            )
            unseal_generation_artifacts_for_write(generation)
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
