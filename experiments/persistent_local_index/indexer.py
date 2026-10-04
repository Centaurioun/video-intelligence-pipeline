"""Discovery, digest reuse/change logic, staging, per-source commit and resume.

Authority: approved design sections 7, 8, 13.1 and plan Task 5.

v1 uses exactly **one writer** for the whole indexing invocation.  Within that
lock, a stale vector tail / stale manifest mirror is repaired before any source
is processed, and every expensive step (decode, thumbnail, embedding) is serial.

Per-source ordering (design section 8) is preserved exactly:

1. compute source SHA-256 read-only;
2. probe stream metadata without full-frame enumeration;
3. one-pass measured-PTS sampling into source staging;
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
import os
import shutil
import tempfile
import traceback
import uuid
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
    append_source_segment,
    connect_db,
    open_or_create_generation,
    reconcile_vector_tail,
)

#: Only these container extensions are discovered.  Never widen implicitly.
ALLOWED_EXTENSIONS = (".mp4", ".mov", ".m4v", ".mkv")

ROW_WIDTH_BYTES = 768 * 4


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


def _copy_source_snapshot(source: Path, destination: Path) -> str:
    """Copy a source and return the digest of exactly the copied bytes."""
    source = Path(source)
    destination = Path(destination)
    before = _source_stat_fingerprint(source)
    digest = hashlib.sha256()
    with source.open("rb") as reader, destination.open("xb") as writer:
        for chunk in iter(lambda: reader.read(1 << 20), b""):
            digest.update(chunk)
            writer.write(chunk)
        writer.flush()
        os.fsync(writer.fileno())
    if _source_stat_fingerprint(source) != before:
        raise ValueError("SOURCE_CHANGED_DURING_SNAPSHOT")
    return digest.hexdigest()


def _verify_manifest_source_location(location: Path, expected_sha256: str) -> None:
    """Fail before persistence if a manifest-bound locator no longer matches."""
    try:
        before = _source_stat_fingerprint(location)
        observed = sha256_file(location)
        after = _source_stat_fingerprint(location)
    except OSError as exc:
        raise ValueError("SOURCE_CHANGED_DURING_INDEXING") from exc
    if before != after or observed != expected_sha256:
        raise ValueError("SOURCE_CHANGED_DURING_INDEXING")


def index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    expected_source_sha256: str | None = None,
    source_location_path: Path | None = None,
) -> SourceIndexResult:
    """Index one source, or explain why it was skipped/reused/failed."""
    video = Path(video)
    location_path = Path(source_location_path) if source_location_path is not None else video
    display_path = str(location_path)
    try:
        initial_fingerprint = _source_stat_fingerprint(video)
        source_sha256 = sha256_file(video)
        if _source_stat_fingerprint(video) != initial_fingerprint:
            raise ValueError("SOURCE_CHANGED_DURING_HASH")
    except (ValueError, OSError) as exc:
        return SourceIndexResult(display_path, "", "FAILED", None, None, f"SOURCE_UNREADABLE:{exc}")
    if expected_source_sha256 is not None and source_sha256 != expected_source_sha256:
        return SourceIndexResult(
            display_path, source_sha256, "FAILED", None, None,
            "EXPECTED_SOURCE_DIGEST_MISMATCH",
        )

    conn = connect_db(generation)
    try:
        if expected_source_sha256 is None:
            reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
        existing = conn.execute(
            "SELECT state, row_start, row_end, active FROM source_objects WHERE source_sha256=?",
            (source_sha256,),
        ).fetchone()
        if existing is not None and existing["state"] == "COMPLETE":
            if expected_source_sha256 is not None:
                try:
                    _verify_manifest_source_location(location_path, expected_source_sha256)
                except ValueError:
                    return SourceIndexResult(
                        display_path, source_sha256, "FAILED", None, None,
                        "SOURCE_CHANGED_DURING_INDEXING",
                    )
            disposition = "REUSED_DUPLICATE" if _is_new_location(conn, location_path, source_sha256) else "SKIPPED_UNCHANGED"
            with conn:
                if expected_source_sha256 is not None:
                    reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
                _upsert_location(conn, location_path, source_sha256)
            return SourceIndexResult(
                display_path, source_sha256, disposition,
                int(existing["row_start"]), int(existing["row_end"]), None,
            )
    finally:
        conn.close()

    staging = generation.staging / f"{source_sha256[:16]}-{uuid.uuid4().hex[:8]}"
    staging.mkdir(parents=True, exist_ok=True)
    try:
        stream = probe_stream(video)
        frames = sample_one_pass(video, spec.sampling_interval_seconds, staging / "frames")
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

        conn = connect_db(generation)
        try:
            # Sampling and embedding can take long enough for the input to be
            # replaced or transiently rewritten. Compare filesystem identity
            # metadata as well as bytes: a change-and-restore can preserve the
            # digest and mtime while ctime changes.
            if (
                _source_stat_fingerprint(video) != initial_fingerprint
                or sha256_file(video) != source_sha256
            ):
                raise ValueError("SOURCE_CHANGED_DURING_INDEXING")
            if expected_source_sha256 is not None:
                _verify_manifest_source_location(location_path, expected_source_sha256)
            reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
            _mark_in_progress(conn, video, source_sha256, stream)
            row_start, row_end = append_source_segment(
                generation,
                conn,
                source_sha256=source_sha256,
                source_metadata=_source_metadata(video, stream),
                samples=samples,
                normalized_vectors=vectors,
                stream_index=stream.stream_index,
            )
            with conn:
                _upsert_location(conn, location_path, source_sha256)
                _supersede_unreferenced_objects(conn, source_sha256)
        finally:
            conn.close()

        _publish_thumbnails(generation, row_start, thumbnail_paths)
        return SourceIndexResult(display_path, source_sha256, "INDEXED", row_start, row_end, None)
    except Exception as exc:  # noqa: BLE001 - a per-source failure must not abort the run
        if str(exc) not in {
            "SOURCE_CHANGED_DURING_HASH",
            "SOURCE_CHANGED_DURING_INDEXING",
        }:
            _record_failure(generation, video, source_sha256, exc)
        return SourceIndexResult(
            display_path, source_sha256, "FAILED", None, None, f"{type(exc).__name__}:{exc}"
        )
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _is_new_location(conn, video: Path, source_sha256: str) -> bool:
    row = conn.execute(
        "SELECT source_sha256 FROM source_locations WHERE path=?", (str(video),)
    ).fetchone()
    return row is None or row[0] != source_sha256


def _upsert_location(conn, video: Path, source_sha256: str) -> None:
    stat = video.stat()
    conn.execute(
        "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
        " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)"
        " ON CONFLICT(path) DO UPDATE SET source_sha256=excluded.source_sha256,"
        " last_observed_size=excluded.last_observed_size,"
        " last_observed_mtime_ns=excluded.last_observed_mtime_ns,"
        " last_observed_at=excluded.last_observed_at",
        (str(video), source_sha256, stat.st_size, stat.st_mtime_ns, _utc_now()),
    )


def remove_source_location(
    index_root: Path, spec: GenerationSpec, source_path: Path
) -> LocationRemovalResult:
    """Remove the exact stored path association without touching vector data.

    The path key intentionally matches ``_upsert_location``'s ``str(Path)``
    convention. Location and last-reference lifecycle changes commit together
    under the generation's existing single-writer lock.
    """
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


def index_inputs(
    input_path: Path,
    index_root: Path,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
) -> IndexSummary:
    """Index every authorized input under ONE writer lock for the invocation."""
    expected_source_sha256 = getattr(input_path, "expected_source_sha256", None)
    videos = discover_inputs(input_path)
    source_location_path = None
    snapshot_context = None
    if expected_source_sha256 is not None:
        # Pin the manifest-authorized bytes before generation creation. All
        # probe/sample/embed reads below use this private snapshot, so a later
        # path replacement cannot change bytes eligible for index persistence.
        if len(videos) != 1:
            raise ValueError("EXPECTED_SOURCE_DIGEST_REQUIRES_SINGLE_FILE")
        source_location_path = videos[0]
        if source_location_path.is_symlink() or not source_location_path.is_file():
            observed = ""
            error = "SOURCE_NOT_REGULAR_FILE"
        else:
            snapshot_context = tempfile.TemporaryDirectory(prefix="persistent-index-source-")
            snapshot_path = Path(snapshot_context.name) / source_location_path.name
            try:
                observed = _copy_source_snapshot(source_location_path, snapshot_path)
            except (OSError, ValueError) as exc:
                observed = ""
                error = f"SOURCE_UNREADABLE:{exc}"
            else:
                error = "EXPECTED_SOURCE_DIGEST_MISMATCH"
        if observed != expected_source_sha256:
            if snapshot_context is not None:
                snapshot_context.cleanup()
            failed = SourceIndexResult(
                str(source_location_path), observed, "FAILED", None, None, error,
            )
            return IndexSummary(
                generation_id=spec.generation_id,
                indexed=0,
                skipped=0,
                reused=0,
                failed=1,
                results=(failed,),
            )
        videos = (snapshot_path,)

    try:
        generation = open_or_create_generation(index_root, spec)
        with WriterLock(generation.lock):
            # A manifest-bound source is checked against the private snapshot
            # in index_one_source before source-specific DB changes. The
            # ordinary bulk path keeps invocation-level repair behavior.
            if expected_source_sha256 is None:
                conn = connect_db(generation)
                try:
                    reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
                finally:
                    conn.close()

            results = tuple(
                index_one_source(
                    video,
                    generation,
                    spec,
                    image_embedder,
                    expected_source_sha256=expected_source_sha256,
                    source_location_path=source_location_path,
                )
                for video in videos
            )
    finally:
        if snapshot_context is not None:
            snapshot_context.cleanup()

    return IndexSummary(
        generation_id=spec.generation_id,
        indexed=sum(1 for r in results if r.disposition == "INDEXED"),
        skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
        reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
        failed=sum(1 for r in results if r.disposition == "FAILED"),
        results=results,
    )
