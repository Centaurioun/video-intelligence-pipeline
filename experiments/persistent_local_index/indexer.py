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
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from persistent_local_index.embedding import is_deferred_encoder
from persistent_local_index.media import (
    make_thumbnail,
    probe_stream,
    sample_one_pass,
    sha256_file,
)
from persistent_local_index.model_space import (
    GenerationSpec,
    load_manifest,
    validate_manifest_compatibility,
)
from persistent_local_index.storage import (
    GENERATION_STATE_UNSEALED_WORKING,
    WORKING_GENERATIONS_DIRNAME,
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    _reject_sibling_generation_with_other_space,
    append_source_segment,
    connect_db,
    generation_paths,
    make_tree_writable,
    mark_generation_artifacts_readonly,
    open_or_create_generation,
    read_committed_counts,
    read_generation_state,
    read_manifest_committed_rows,
    read_working_state,
    reconcile_vector_tail,
    require_committed_geometry,
    working_state_path,
    write_working_state,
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
        finally:
            conn.close()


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
    authentic_v2 = spec.schema_version == 2 and spec.provenance_contract_version == 1
    lazy_factory = _is_zero_arg_factory(image_embedder)
    cached_session: object | None = None
    cached_embedder: Callable[[Sequence[Path]], np.ndarray] | None = None

    if lazy_factory:
        factory = image_embedder

        def _materialize_embedder() -> Callable[[Sequence[Path]], np.ndarray]:
            nonlocal cached_session, cached_embedder
            if cached_embedder is None:
                produced = factory()
                if authentic_v2:
                    if not is_loader_issued_authentic_session(produced):
                        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
                    if not authentic_session_matches_space(produced, spec.space):
                        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
                    cached_session = produced
                    cached_embedder = produced.embed_images
                else:
                    if not callable(produced):
                        raise ValueError("ENCODER_FACTORY_INVALID_RESULT")
                    cached_session = produced
                    cached_embedder = produced
            return cached_embedder

        source_embedder: Any = _materialize_embedder
    else:
        cached_session = image_embedder
        if authentic_v2 and not is_loader_issued_authentic_session(cached_session):
            raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
        if authentic_v2 and not authentic_session_matches_space(cached_session, spec.space):
            raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
        source_embedder = cached_session.embed_images if authentic_v2 else image_embedder

    if authentic_v2 and not execution_authorization_ref:
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")

    if lazy_factory:
        unchanged = _unchanged_inputs(Path(input_path), Path(index_root), spec, base_attestation_sha256)
        if unchanged is not None:
            return IndexSummary(spec.generation_id, 0, len(unchanged), 0, 0, unchanged)
        # Refusal must precede generation creation, schema writes and failure records.
        source_embedder = _materialize_embedder()

    with _index_generation_lock(
        Path(index_root), spec, session=cached_session if authentic_v2 else None,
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

        results = tuple(
            index_one_source(
                video, generation, spec, source_embedder,
                _v2_write_permit=_V2_WRITE_PERMIT if authentic_v2 else None,
            )
            for video in discover_inputs(input_path)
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
                if lazy_factory and cached_session is None:
                    _materialize_embedder()
                finalize_generation_receipt(
                    generation, spec, session=cached_session,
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


# --------------------------------------------------------------------------
# working-window v2 batch appends and explicit checkpoint sealing
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class WorkingGenerationWindow:
    """Isolated UNSEALED_WORKING staging workspace for schema v2 batch appends."""

    window_id: str
    index_root: Path
    workspace_root: Path
    paths: GenerationPaths
    spec: GenerationSpec
    lifecycle_state: str
    base_attestation_sha256: str | None
    base_receipt_sha256: str | None
    base_artifact_revision: int
    execution_authorization_ref: str


@dataclass(frozen=True)
class SealedWorkingGenerationResult:
    """Result returned after checkpoint sealing and atomic v2 publication."""

    generation_id: str
    space_id: str
    paths: GenerationPaths
    receipt: object
    receipt_sha256: str
    artifact_revision: int
    committed_rows: int
    committed_vector_bytes: int


def _validate_v2_working_session(spec: GenerationSpec, session: object) -> None:
    if spec.schema_version != 2 or spec.provenance_contract_version != 1:
        raise ValueError("WORKING_WINDOW_REQUIRES_SCHEMA_V2")
    if not is_loader_issued_authentic_session(session):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")


def _copy_sealed_generation_to_working(source: GenerationPaths, destination: GenerationPaths) -> None:
    """Copy a verified sealed v2 generation into an isolated writable working directory."""
    destination.root.mkdir(parents=True, exist_ok=True)
    destination.thumbs.mkdir(parents=True, exist_ok=True)
    destination.staging.mkdir(parents=True, exist_ok=True)
    for filename in ("manifest.json", "index.sqlite", "vectors.f32"):
        src_file = source.root / filename
        if not src_file.is_file():
            raise ValueError(f"PROVENANCE_ARTIFACT_MISSING:{filename}")
        dst_file = destination.root / filename
        shutil.copy2(src_file, dst_file)
        os.chmod(dst_file, 0o644)
    if source.thumbs.is_dir():
        for thumb in source.thumbs.iterdir():
            if thumb.is_file() and not thumb.is_symlink():
                dst_thumb = destination.thumbs / thumb.name
                shutil.copy2(thumb, dst_thumb)
                os.chmod(dst_thumb, 0o644)
    src_provenance = source.root / "provenance"
    if src_provenance.is_dir():
        shutil.copytree(src_provenance, destination.root / "provenance", symlinks=False)
    destination.lock.touch(exist_ok=True)
    os.chmod(destination.lock, 0o644)


def open_working_generation(
    index_root: Path,
    spec: GenerationSpec,
    session: object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str,
) -> WorkingGenerationWindow:
    """Open an isolated UNSEALED_WORKING v2 generation without holding .creation.lock across ingest.

    If a sealed v2 generation already exists under ``index_root/generations/<id>``,
    its attestation and ``space_id`` are verified under brief shared locks (so
    concurrent v2 readers are never blocked) and copied into a separate working
    directory before returning.
    """
    _validate_v2_working_session(spec, session)
    if not isinstance(execution_authorization_ref, str) or not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")

    root = Path(index_root)
    generations_dir = root / "generations"
    _reject_sibling_generation_with_other_space(generations_dir, spec)
    prior_target = generations_dir / spec.generation_id

    window_id = f"{spec.generation_id[:16]}-{uuid.uuid4().hex[:12]}"
    workspace_root = root / WORKING_GENERATIONS_DIRNAME / window_id
    working_paths = generation_paths(workspace_root / "generations" / spec.generation_id)

    base_receipt_sha256: str | None = None
    base_artifact_revision = 0

    try:
        if prior_target.exists():
            if not (prior_target / "manifest.json").is_file():
                raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
            if not base_attestation_sha256:
                raise ValueError("BASE_ATTESTATION_REQUIRED")
            prior_paths = generation_paths(prior_target)
            with WriterLock.existing_shared(generations_dir / ".creation.lock"):
                with WriterLock.existing_shared(prior_paths.lock):
                    from persistent_local_index.generation_provenance import verify_generation_attestation
                    verified = verify_generation_attestation(prior_paths, base_attestation_sha256)
                    if verified.receipt.get("space_id") != spec.space_id:
                        raise ValueError(
                            f"SEMANTIC_SPACE_MISMATCH:space_id:expected={spec.space_id!r}:"
                            f"existing={verified.receipt.get('space_id')!r}"
                        )
                    validate_manifest_compatibility(load_manifest(prior_paths.manifest), spec)
                    _copy_sealed_generation_to_working(prior_paths, working_paths)
                    base_receipt_sha256 = verified.receipt_sha256
                    base_artifact_revision = int(verified.receipt["artifact_revision"])
            (workspace_root / "generations" / ".creation.lock").touch(exist_ok=True)
        else:
            if base_attestation_sha256 is not None:
                raise ValueError("BASE_ATTESTATION_UNEXPECTED_FOR_NEW_GENERATION")
            working_paths = open_or_create_generation(
                workspace_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
            )
            (workspace_root / "generations" / ".creation.lock").touch(exist_ok=True)

        write_working_state(
            working_paths,
            spec,
            window_id=window_id,
            base_receipt_sha256=base_receipt_sha256,
            base_attestation_sha256=base_attestation_sha256,
            base_artifact_revision=base_artifact_revision,
        )
    except BaseException:
        if workspace_root.exists():
            make_tree_writable(workspace_root)
            shutil.rmtree(workspace_root, ignore_errors=True)
        raise

    return WorkingGenerationWindow(
        window_id=window_id,
        index_root=root,
        workspace_root=workspace_root,
        paths=working_paths,
        spec=spec,
        lifecycle_state=GENERATION_STATE_UNSEALED_WORKING,
        base_attestation_sha256=base_attestation_sha256,
        base_receipt_sha256=base_receipt_sha256,
        base_artifact_revision=base_artifact_revision,
        execution_authorization_ref=execution_authorization_ref,
    )


def _require_open_working_window(window: WorkingGenerationWindow) -> dict[str, object]:
    if not isinstance(window, WorkingGenerationWindow):
        raise TypeError("window must be WorkingGenerationWindow")
    if window.lifecycle_state != GENERATION_STATE_UNSEALED_WORKING:
        raise ValueError("WORKING_WINDOW_NOT_OPEN")
    state = read_working_state(window.paths)
    if state is None or state.get("lifecycle_state") != GENERATION_STATE_UNSEALED_WORKING:
        raise ValueError("WORKING_WINDOW_NOT_OPEN")
    if state.get("generation_id") != window.spec.generation_id or state.get("space_id") != window.spec.space_id:
        raise ValueError("WORKING_WINDOW_IDENTITY_MISMATCH")
    return state


def append_source_to_working_generation(
    window: WorkingGenerationWindow,
    video: Path,
    session: object,
) -> SourceIndexResult:
    """Append one source into an isolated UNSEALED_WORKING window without sealing or global locking."""
    _require_open_working_window(window)
    _validate_v2_working_session(window.spec, session)
    with WriterLock(window.paths.lock):
        return index_one_source(
            video,
            window.paths,
            window.spec,
            session.embed_images,
            _v2_write_permit=_V2_WRITE_PERMIT,
        )


def remove_source_location_from_working_generation(
    window: WorkingGenerationWindow,
    source_path: Path,
) -> LocationRemovalResult:
    """Remove an exact stored path association inside an UNSEALED_WORKING window."""
    _require_open_working_window(window)
    source_path = Path(source_path)
    with WriterLock(window.paths.lock):
        conn = connect_db(window.paths, _v2_write_permit=_V2_WRITE_PERMIT)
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


def abort_working_generation(window: WorkingGenerationWindow) -> None:
    """Discard an unsealed working window without modifying the active sealed generation."""
    if not isinstance(window, WorkingGenerationWindow):
        raise TypeError("window must be WorkingGenerationWindow")
    if window.workspace_root.exists():
        make_tree_writable(window.workspace_root)
        shutil.rmtree(window.workspace_root, ignore_errors=True)


def seal_working_generation(
    window: WorkingGenerationWindow,
    session: object,
    *,
    base_attestation_sha256: str | None = None,
) -> SealedWorkingGenerationResult:
    """Checkpoint SQLite, seal the v2 receipt once, mark artifacts read-only, and publish atomically."""
    _require_open_working_window(window)
    _validate_v2_working_session(window.spec, session)

    effective_base_attestation = (
        base_attestation_sha256
        if base_attestation_sha256 is not None
        else window.base_attestation_sha256
    )
    if (
        base_attestation_sha256 is not None
        and window.base_attestation_sha256 is not None
        and base_attestation_sha256 != window.base_attestation_sha256
    ):
        raise ValueError("BASE_ATTESTATION_MISMATCH")

    from persistent_local_index.generation_provenance import (
        _canonical_digest,
        finalize_generation_receipt,
        verify_generation_attestation,
    )

    spec = window.spec
    marker_path = working_state_path(window.paths)
    saved_marker_bytes = marker_path.read_bytes()
    old_backup: Path | None = None

    with WriterLock(window.paths.lock):
        validate_manifest_compatibility(load_manifest(window.paths.manifest), spec)
        conn = connect_db(window.paths, _v2_write_permit=_V2_WRITE_PERMIT)
        try:
            state = read_generation_state(conn)
            if state["generation_id"] != spec.generation_id or state["space_id"] != spec.space_id:
                raise ValueError("GENERATION_MANIFEST_STATE_MISMATCH")
            reconcile_vector_tail(
                window.paths, conn, _row_width_bytes(spec), _v2_write_permit=_V2_WRITE_PERMIT
            )
            busy, frames, checkpointed = conn.execute(
                "PRAGMA wal_checkpoint(TRUNCATE)"
            ).fetchone()
            if busy or (frames >= 0 and checkpointed != frames):
                raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
        finally:
            conn.close()

        # Remove working marker before sealing; restore it if anything fails before publication.
        marker_path.unlink()
        try:
            receipt = finalize_generation_receipt(
                window.paths,
                spec,
                session=session,
                revision=window.base_artifact_revision + 1,
                base_receipt_sha256=window.base_receipt_sha256,
                base_attestation_sha256=effective_base_attestation,
                execution_authorization_ref=window.execution_authorization_ref,
            )
            _, receipt_sha256 = _canonical_digest(asdict(receipt))
            mark_generation_artifacts_readonly(window.paths)

            generations_dir = window.index_root / "generations"
            generations_dir.mkdir(parents=True, exist_ok=True)
            target = generations_dir / spec.generation_id

            with WriterLock.blocking_exclusive(generations_dir / ".creation.lock"):
                _reject_sibling_generation_with_other_space(generations_dir, spec)
                if target.exists():
                    if not effective_base_attestation:
                        raise ValueError("BASE_ATTESTATION_REQUIRED")
                    prior_paths = generation_paths(target)
                    with WriterLock.existing_exclusive(prior_paths.lock):
                        live_prior = verify_generation_attestation(prior_paths, effective_base_attestation)
                        if live_prior.receipt.get("space_id") != spec.space_id:
                            raise ValueError(
                                f"SEMANTIC_SPACE_MISMATCH:space_id:expected={spec.space_id!r}:"
                                f"existing={live_prior.receipt.get('space_id')!r}"
                            )
                        if (
                            window.base_receipt_sha256 is not None
                            and live_prior.receipt_sha256 != window.base_receipt_sha256
                        ):
                            raise ValueError("BASE_ATTESTATION_MISMATCH")
                        old_backup = window.workspace_root / ".replaced_prior"
                        os.replace(target, old_backup)
                        try:
                            os.replace(window.paths.root, target)
                        except BaseException:
                            os.replace(old_backup, target)
                            old_backup = None
                            raise
                else:
                    if effective_base_attestation is not None:
                        raise ValueError("BASE_ATTESTATION_TARGET_MISSING")
                    os.replace(window.paths.root, target)
        except BaseException:
            if window.paths.root.exists():
                make_tree_writable(window.paths.root)
                marker_path.write_bytes(saved_marker_bytes)
            raise

    if old_backup is not None and old_backup.exists():
        make_tree_writable(old_backup)
        shutil.rmtree(old_backup, ignore_errors=True)
    if window.workspace_root.exists():
        make_tree_writable(window.workspace_root)
        shutil.rmtree(window.workspace_root, ignore_errors=True)

    published_paths = generation_paths(window.index_root / "generations" / spec.generation_id)
    return SealedWorkingGenerationResult(
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        paths=published_paths,
        receipt=receipt,
        receipt_sha256=receipt_sha256,
        artifact_revision=int(receipt.artifact_revision),
        committed_rows=int(receipt.committed_rows),
        committed_vector_bytes=int(receipt.committed_vector_bytes),
    )
