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
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from persistent_local_index.media import (
    make_thumbnail,
    probe_stream,
    sample_one_pass,
    sha256_file,
)
from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    append_source_segment,
    cleanup_orphan_staging,
    commit_staged_segment_batch,
    connect_db,
    generation_paths,
    open_or_create_generation,
    reconcile_vector_tail,
)
from persistent_local_index.segments import DEFAULT_MAX_SEGMENT_BYTES, stage_vector_segments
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


def index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    _v2_write_permit: object | None = None,
) -> SourceIndexResult:
    """Index one source, or explain why it was skipped/reused/failed."""
    if spec.schema_version == 2:
        session = getattr(image_embedder, "__self__", None)
        if (_v2_write_permit is not _V2_WRITE_PERMIT
                or not is_loader_issued_authentic_session(session)
                or getattr(image_embedder, "__func__", None) is not AuthenticSiglip2Session.embed_images):
            raise ValueError("V2_SOURCE_WRITE_REQUIRES_CHECKED_SESSION_AND_GATE")
        if not authentic_session_matches_space(session, spec.space):
            raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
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

        vectors = np.asarray(image_embedder([f.image_path for f in frames]))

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
    if spec.schema_version in (2, 3):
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


def _stage_one_source_v3(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> dict[str, object]:
    """Decode, thumbnail, embed, and stream-hash staged segments outside exclusive locks."""
    video = Path(video)
    display_path = str(video)
    source_sha256 = ""
    staging = generation.staging / f"source-{uuid.uuid4().hex[:12]}"
    try:
        _row_width_bytes(spec)
        staging.mkdir(parents=True, exist_ok=True)
        observation, initial_fingerprint = _copy_source_snapshot(
            video, staging / "source.snapshot"
        )
        source_sha256 = observation.source_sha256
        snapshot = staging / "source.snapshot"

        # Fast read-only check to avoid decoding/embedding an already COMPLETE source.
        # Use immutable=True when no WAL sidecar is present so read-only staging never
        # creates -wal/-shm files that would trip PROVENANCE_SQLITE_WAL_AMBIGUOUS.
        if (
            generation.database.is_file()
            and not Path(str(generation.database) + "-wal").exists()
            and not Path(str(generation.database) + "-shm").exists()
        ):
            ro_conn = connect_db(generation, readonly=True, immutable=True)
            try:
                existing = ro_conn.execute(
                    "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
                    (source_sha256,),
                ).fetchone()
            finally:
                ro_conn.close()
            if existing is not None and existing["state"] == "COMPLETE":
                return {
                    "status": "ALREADY_COMPLETE",
                    "display_path": display_path,
                    "video": video,
                    "source_sha256": source_sha256,
                    "observation": observation,
                    "initial_fingerprint": initial_fingerprint,
                    "staging_dir": staging,
                }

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

        vectors = np.asarray(image_embedder([f.image_path for f in frames]))
        staged_segments = stage_vector_segments(
            vectors,
            staging / "segments",
            expected_dim=spec.space.embedding_dim,
            max_segment_bytes=max_segment_bytes,
        )
        return {
            "status": "STAGED",
            "display_path": display_path,
            "video": video,
            "source_sha256": source_sha256,
            "source_metadata": _source_metadata(snapshot, stream),
            "stream_index": stream.stream_index,
            "samples": samples,
            "thumbnail_paths": thumbnail_paths,
            "staged_segments": staged_segments,
            "observation": observation,
            "initial_fingerprint": initial_fingerprint,
            "staging_dir": staging,
        }
    except Exception as exc:  # noqa: BLE001 - isolate per-source failure
        shutil.rmtree(staging, ignore_errors=True)
        error = f"{type(exc).__name__}:{exc}"
        if len(error) > 500:
            error = error[:497] + "..."
        return {
            "status": "FAILED",
            "display_path": display_path,
            "video": video,
            "source_sha256": source_sha256,
            "error": error,
            "staging_dir": None,
        }


def _ensure_v3_generation_dir_for_staging(
    index_root: Path,
    spec: GenerationSpec,
    *,
    base_attestation_sha256: str | None,
) -> tuple[GenerationPaths, bool]:
    """Ensure a schema v3 generation directory exists before out-of-lock staging.

    Holds ``generations/.creation.lock`` only for the brief directory initialization
    when creating a brand-new generation, then releases it immediately so decode,
    embedding, and segment staging run completely outside the exclusive lock.
    """
    from persistent_local_index.storage import _reject_sibling_generation_with_other_space

    index_root = Path(index_root)
    generations = index_root / "generations"
    target = generations / spec.generation_id
    if target.exists():
        if not (target / "manifest.json").is_file():
            raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
        if not base_attestation_sha256:
            raise ValueError("BASE_ATTESTATION_REQUIRED")
        _reject_sibling_generation_with_other_space(generations, spec)
        paths = generation_paths(target)
        paths.staging.mkdir(parents=True, exist_ok=True)
        return paths, True

    _reject_sibling_generation_with_other_space(generations, spec)
    generations.mkdir(parents=True, exist_ok=True)
    with WriterLock.blocking_exclusive(generations / ".creation.lock"):
        if target.exists():
            if not (target / "manifest.json").is_file():
                raise ValueError("UNVERIFIED_GENERATION_FOR_RESUME")
            if not base_attestation_sha256:
                raise ValueError("BASE_ATTESTATION_REQUIRED")
            paths = generation_paths(target)
            paths.staging.mkdir(parents=True, exist_ok=True)
            return paths, True
        paths = open_or_create_generation(
            index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT
        )
        return paths, False


def _index_sources_batch_v3(
    input_paths: Sequence[Path],
    index_root: Path,
    spec: GenerationSpec,
    session: object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> IndexSummary:
    """Stage segments outside exclusive locks and commit in one atomic Merkle transaction."""
    if not is_loader_issued_authentic_session(session):
        raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
    if not authentic_session_matches_space(session, spec.space):
        raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
    if not execution_authorization_ref or not execution_authorization_ref.strip():
        raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")

    image_embedder = session.embed_images
    generation, existed_before = _ensure_v3_generation_dir_for_staging(
        Path(index_root), spec, base_attestation_sha256=base_attestation_sha256
    )

    # Phase 1: Decode, thumbnail, embed, and stream-hash segments OUTSIDE exclusive locks.
    staged_items = [
        _stage_one_source_v3(
            video, generation, spec, image_embedder, max_segment_bytes=max_segment_bytes
        )
        for video in input_paths
    ]
    active_staging_dirs = {
        item["staging_dir"] for item in staged_items if item.get("staging_dir") is not None
    }

    # Phase 2: Brief exclusive commit & atomic Merkle pointer swap.
    results: list[SourceIndexResult] = []
    thumbnails_to_publish: list[tuple[int, Sequence[Path]]] = []
    generations_dir = generation.root.parent
    try:
        with WriterLock.blocking_exclusive(generations_dir / ".creation.lock"):
            with WriterLock.existing_exclusive(generation.lock):
                from persistent_local_index.generation_provenance import (
                    artifact_set,
                    finalize_generation_receipt,
                    verify_generation_attestation,
                )

                prior_attestation = None
                if existed_before or base_attestation_sha256 is not None:
                    if not base_attestation_sha256:
                        raise ValueError("BASE_ATTESTATION_REQUIRED")
                    # O(delta): verify attestation, receipt, metadata, Merkle root, and
                    # sealed segment file presence/size/0o444 without re-reading prior segments.
                    prior_attestation = verify_generation_attestation(
                        generation, base_attestation_sha256, verify_segment_bytes=False
                    )

                conn = connect_db(generation, _v2_write_permit=_V2_WRITE_PERMIT)
                try:
                    cleanup_orphan_staging(generation, keep_dirs=active_staging_dirs)
                    to_commit: list[dict[str, object]] = []
                    to_commit_indices: list[int] = []
                    seen_new_shas: dict[str, int] = {}
                    result_slots: list[SourceIndexResult | None] = [None] * len(staged_items)

                    for idx, item in enumerate(staged_items):
                        status = item["status"]
                        display_path = str(item["display_path"])
                        source_sha = str(item["source_sha256"])
                        if status == "FAILED":
                            result_slots[idx] = SourceIndexResult(
                                display_path, source_sha, "FAILED", None, None, str(item["error"])
                            )
                            continue
                        observation = item["observation"]
                        initial_fp = item["initial_fingerprint"]
                        try:
                            _check_locator_for_change_detection(observation, initial_fp)
                        except Exception as exc:  # noqa: BLE001
                            result_slots[idx] = SourceIndexResult(
                                display_path, source_sha, "FAILED", None, None,
                                f"{type(exc).__name__}:{exc}"[:500],
                            )
                            continue

                        existing = conn.execute(
                            "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
                            (source_sha,),
                        ).fetchone()
                        if existing is not None and existing["state"] == "COMPLETE":
                            disposition = (
                                "REUSED_DUPLICATE"
                                if _is_new_location(conn, item["video"], source_sha)
                                else "SKIPPED_UNCHANGED"
                            )
                            with conn:
                                _upsert_location(conn, observation)
                            result_slots[idx] = SourceIndexResult(
                                display_path, source_sha, disposition,
                                int(existing["row_start"]), int(existing["row_end"]), None,
                            )
                            continue

                        if source_sha in seen_new_shas:
                            # Duplicate within the same batch: associate location after first commits.
                            to_commit[seen_new_shas[source_sha]].setdefault("extra_observations", []).append(
                                (idx, display_path, observation)
                            )
                            continue

                        if status == "ALREADY_COMPLETE":
                            # Rare race: was COMPLETE during pre-check, no longer COMPLETE.
                            result_slots[idx] = SourceIndexResult(
                                display_path, source_sha, "FAILED", None, None,
                                "ValueError:SOURCE_STATE_CHANGED_DURING_STAGING",
                            )
                            continue

                        seen_new_shas[source_sha] = len(to_commit)
                        to_commit.append(
                            {
                                "source_sha256": source_sha,
                                "source_metadata": item["source_metadata"],
                                "samples": item["samples"],
                                "staged_segments": item["staged_segments"],
                                "stream_index": item["stream_index"],
                                "location_observation": observation,
                                "thumbnail_paths": item["thumbnail_paths"],
                                "display_path": display_path,
                                "extra_observations": [],
                            }
                        )
                        to_commit_indices.append(idx)

                    if to_commit:
                        row_ranges, _seg_manifest = commit_staged_segment_batch(
                            generation,
                            conn,
                            spec,
                            to_commit,
                            base_receipt_sha256=(
                                prior_attestation.receipt_sha256 if prior_attestation else None
                            ),
                            _v2_write_permit=_V2_WRITE_PERMIT,
                        )
                        extra_obs_rows = []
                        for commit_item, result_idx, (r_start, r_end) in zip(
                            to_commit, to_commit_indices, row_ranges
                        ):
                            result_slots[result_idx] = SourceIndexResult(
                                str(commit_item["display_path"]),
                                str(commit_item["source_sha256"]),
                                "INDEXED",
                                r_start,
                                r_end,
                                None,
                            )
                            thumbnails_to_publish.append((r_start, commit_item["thumbnail_paths"]))
                            for dup_idx, dup_display, dup_obs in commit_item["extra_observations"]:
                                extra_obs_rows.append(dup_obs)
                                result_slots[dup_idx] = SourceIndexResult(
                                    dup_display,
                                    str(commit_item["source_sha256"]),
                                    "REUSED_DUPLICATE",
                                    r_start,
                                    r_end,
                                    None,
                                )
                        if extra_obs_rows:
                            with conn:
                                for dup_obs in extra_obs_rows:
                                    _upsert_location(conn, dup_obs)

                    results = [slot for slot in result_slots if slot is not None]
                    busy, frames, checkpointed = conn.execute(
                        "PRAGMA wal_checkpoint(TRUNCATE)"
                    ).fetchone()
                    if busy or (frames >= 0 and checkpointed != frames):
                        raise ValueError("PROVENANCE_SQLITE_CHECKPOINT_INCOMPLETE")
                finally:
                    conn.close()

                if not any(r.disposition == "FAILED" for r in results):
                    current_artifacts, _, _ = artifact_set(
                        generation, spec, verify_segment_bytes=False
                    )
                    unchanged = bool(prior_attestation) and (
                        prior_attestation.receipt.get("artifacts") == current_artifacts
                    )
                    if not unchanged:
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
                        )

        for row_start, thumb_paths in thumbnails_to_publish:
            _publish_thumbnails(generation, row_start, thumb_paths)
    finally:
        for staging_dir in active_staging_dirs:
            shutil.rmtree(staging_dir, ignore_errors=True)

    return IndexSummary(
        generation_id=spec.generation_id,
        indexed=sum(1 for r in results if r.disposition == "INDEXED"),
        skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
        reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
        failed=sum(1 for r in results if r.disposition == "FAILED"),
        results=tuple(results),
    )


def index_sources_batch(
    input_paths: Sequence[Path],
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> IndexSummary:
    """Index an explicit sequence of sources in a single generation commit."""
    if spec.schema_version == 3 and spec.provenance_contract_version == 2:
        return _index_sources_batch_v3(
            input_paths,
            Path(index_root),
            spec,
            image_embedder,
            base_attestation_sha256=base_attestation_sha256,
            execution_authorization_ref=execution_authorization_ref,
            max_segment_bytes=max_segment_bytes,
        )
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

        results = tuple(
            index_one_source(
                video, generation, spec, image_embedder,
                _v2_write_permit=_V2_WRITE_PERMIT if authentic_v2 else None,
            )
            for video in input_paths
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
            from persistent_local_index.generation_provenance import (
                artifact_set,
                finalize_generation_receipt,
            )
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


def index_inputs(
    input_path: Path,
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray] | object,
    *,
    base_attestation_sha256: str | None = None,
    execution_authorization_ref: str | None = None,
    max_segment_bytes: int = DEFAULT_MAX_SEGMENT_BYTES,
) -> IndexSummary:
    """Index every authorized input under ONE writer lock for the invocation."""
    if spec.schema_version == 3 and spec.provenance_contract_version == 2:
        if not is_loader_issued_authentic_session(image_embedder):
            raise ValueError("AUTHENTIC_SESSION_NOT_LOADER_ISSUED")
        if not authentic_session_matches_space(image_embedder, spec.space):
            raise ValueError("AUTHENTIC_SESSION_PROFILE_SPACE_MISMATCH")
        if not execution_authorization_ref or not execution_authorization_ref.strip():
            raise ValueError("EXECUTION_AUTHORIZATION_REFERENCE_REQUIRED")
        return _index_sources_batch_v3(
            discover_inputs(input_path),
            Path(index_root),
            spec,
            image_embedder,
            base_attestation_sha256=base_attestation_sha256,
            execution_authorization_ref=execution_authorization_ref,
            max_segment_bytes=max_segment_bytes,
        )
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

        results = tuple(
            index_one_source(
                video, generation, spec, image_embedder,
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
