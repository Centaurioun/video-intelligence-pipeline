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
a missing thumbnail is a regenerable cache defect, not evidence rollback.  The
same rule covers the informational manifest committed-row mirror, which is
refreshed at the very end of the same append step: once the rows, vectors and
SQLite authority are durably committed, a mirror-refresh failure is reported as an
``INDEXED`` source carrying a deterministic non-fatal
``MANIFEST_MIRROR_REFRESH_FAILED:<Type>:<msg>`` detail.  That reporting is gated
on proof read back from the authoritative store, so an unproven commit still
fails closed and a mirror defect can never mask a later integrity failure.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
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
from persistent_local_index.model_space import (
    GenerationSpec,
    load_manifest,
    read_manifest_committed_rows,
    validate_confined_generation_root,
    validate_joined_generation_root,
)
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
    read_committed_counts,
    reconcile_vector_tail,
)

#: Non-fatal detail prefix for a post-commit manifest-mirror refresh defect.
#: Mirrors the accepted ``THUMBNAIL_PUBLICATION_FAILED:<Type>:<msg>`` precedent.
MIRROR_REFRESH_FAILED_PREFIX = "MANIFEST_MIRROR_REFRESH_FAILED"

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


def index_one_source(
    video: Path,
    generation: GenerationPaths,
    spec: GenerationSpec,
    image_embedder: Callable[[Sequence[Path]], np.ndarray],
    *,
    source_revision_id: str | None = None,
) -> SourceIndexResult:
    """Index one source, or explain why it was skipped/reused/failed."""
    video = Path(video)
    display_path = str(video)
    try:
        source_sha256 = sha256_file(video)
    except (ValueError, OSError) as exc:
        return SourceIndexResult(display_path, "", "FAILED", None, None, f"SOURCE_UNREADABLE:{exc}")

    conn = connect_db(generation)
    try:
        reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
        existing = conn.execute(
            "SELECT state, row_start, row_end, active FROM source_objects WHERE source_sha256=?",
            (source_sha256,),
        ).fetchone()
        if existing is not None and existing["state"] == "COMPLETE":
            disposition = "REUSED_DUPLICATE" if _is_new_location(conn, video, source_sha256) else "SKIPPED_UNCHANGED"
            with conn:
                _upsert_location(conn, video, source_sha256, source_revision_id)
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
            _mark_in_progress(conn, video, source_sha256, stream)
            reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
            try:
                row_start, row_end = append_source_segment(
                    generation,
                    conn,
                    source_sha256=source_sha256,
                    source_metadata=_source_metadata(video, stream),
                    samples=samples,
                    normalized_vectors=vectors,
                    stream_index=stream.stream_index,
                    source_location_path=str(video),
                )
                mirror_defect = None
            except sqlite3.Error:
                # A database error means the authoritative commit did not land;
                # it is a real per-source failure and must propagate.
                raise
            except Exception as exc:  # noqa: BLE001 - may be post-commit only
                # ``append_source_segment`` advances the SQLite authority in one
                # transaction and only then refreshes the informational manifest
                # mirror, so this exception may be raised after the rows are
                # already durably committed and searchable.  Recover the true
                # state from the authoritative store instead of guessing from the
                # exception: a FAILED entry for live, searchable evidence drives
                # wrong retry/cleanup decisions.
                row_range = _committed_row_range(conn, source_sha256, len(samples))
                if row_range is None:
                    raise
                row_start, row_end = row_range
                mirror_defect = _mirror_refresh_detail(exc)
            with conn:
                _upsert_location(conn, video, source_sha256, source_revision_id)
                _supersede_unreferenced_objects(conn, source_sha256)
        finally:
            conn.close()

        # Rows and vectors are already committed at this point, so the source's
        # true disposition is INDEXED.  Thumbnails and the manifest mirror are
        # regenerable/informational: a publication failure must be reported as a
        # defect on an INDEXED source, never as FAILED, because a FAILED entry
        # whose evidence is live and searchable drives wrong retry/cleanup
        # decisions and makes the durable receipt lie about commit state.
        try:
            _publish_thumbnails(generation, row_start, thumbnail_paths)
        except Exception as exc:  # noqa: BLE001 - cache defect, rows are durable
            return SourceIndexResult(
                display_path, source_sha256, "INDEXED", row_start, row_end,
                _join_details(
                    mirror_defect,
                    f"THUMBNAIL_PUBLICATION_FAILED:{type(exc).__name__}:{exc}",
                ),
            )
        return SourceIndexResult(
            display_path, source_sha256, "INDEXED", row_start, row_end, mirror_defect
        )
    except Exception as exc:  # noqa: BLE001 - a per-source failure must not abort the run
        _record_failure(generation, video, source_sha256, exc)
        return SourceIndexResult(
            display_path, source_sha256, "FAILED", None, None, f"{type(exc).__name__}:{exc}"
        )
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _mirror_refresh_detail(exc: Exception) -> str:
    """Deterministic non-fatal detail for a post-commit mirror refresh defect."""
    return f"{MIRROR_REFRESH_FAILED_PREFIX}:{type(exc).__name__}:{exc}"


def _join_details(*details: str | None) -> str | None:
    """Join independent non-fatal defect details with ``; ``; None when clean."""
    present = [detail for detail in details if detail]
    return "; ".join(present) if present else None


def _committed_row_range(
    conn, source_sha256: str, expected_rows: int
) -> tuple[int, int] | None:
    """Return the committed ``[row_start, row_end)`` this source provably owns.

    ``None`` means the authoritative store does not prove that this source's rows
    are durably committed, so the caller must fail closed rather than downgrade a
    real failure into a non-fatal detail.  All three checks are read from SQLite,
    the authority for mutable commit state:

    1. the source object is COMPLETE and owns a non-empty row range;
    2. that range is contiguous and exactly as wide as the staged samples;
    3. the generation's committed count covers the end of that range.
    """
    try:
        row = conn.execute(
            "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
            (source_sha256,),
        ).fetchone()
        if row is None or row["state"] != "COMPLETE":
            return None
        if row["row_start"] is None or row["row_end"] is None:
            return None
        row_start, row_end = int(row["row_start"]), int(row["row_end"])
        if row_end - row_start != expected_rows:
            return None
        committed_rows, _ = read_committed_counts(conn)
        if committed_rows < row_end:
            return None
    except Exception:  # noqa: BLE001 - unproven commit must fail closed
        return None
    return row_start, row_end


def _is_new_location(conn, video: Path, source_sha256: str) -> bool:
    row = conn.execute(
        "SELECT source_sha256 FROM source_locations WHERE path=?", (str(video),)
    ).fetchone()
    return row is None or row[0] != source_sha256


def _upsert_location(
    conn, video: Path, source_sha256: str, source_revision_id: str | None = None
) -> None:
    stat = video.stat()
    conn.execute(
        "INSERT INTO source_locations (path, source_sha256, source_revision_id, last_observed_size,"
        " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?,?)"
        " ON CONFLICT(path) DO UPDATE SET source_sha256=excluded.source_sha256,"
        " source_revision_id=excluded.source_revision_id,"
        " last_observed_size=excluded.last_observed_size,"
        " last_observed_mtime_ns=excluded.last_observed_mtime_ns,"
        " last_observed_at=excluded.last_observed_at",
        (str(video), source_sha256, source_revision_id, stat.st_size, stat.st_mtime_ns, _utc_now()),
    )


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
    *,
    source_revision_id: str | None = None,
) -> IndexSummary:
    """Index every authorized input under ONE writer lock for the invocation."""
    input_path = Path(input_path)
    if source_revision_id is not None and input_path.is_dir():
        raise ValueError("SOURCE_REVISION_REQUIRES_FILE_INPUT")

    # L2-R6: confine ``generation_id`` at THIS pre-lock join, before deriving the
    # lock path and before any ``WriterLock`` acquisition.  ``WriterLock`` does
    # ``lock_path.parent.mkdir(parents=True, exist_ok=True)`` plus
    # ``os.open(..., O_CREAT)``, so an escaping id on a duck-typed spec (which
    # never runs ``GenerationSpec.__post_init__``) would otherwise create REAL
    # directories and a ``writer.lock`` file outside ``index_root`` -- reachable
    # entirely through the public API.  Validating through the shared pure
    # validator here means no path is ever derived from an unconfined id, so a
    # refusal leaves nothing behind.  ``open_or_create_generation`` re-asserts the
    # SAME validator at its own join site as defense in depth.
    #
    # L2-R6b: the pure validator cannot see an ALREADY-EXISTING symlink, and
    # ``mkdir(exist_ok=True)`` happily accepts an existing directory symlink while
    # ``os.open(..., O_CREAT)`` FOLLOWS the symlinked parent -- so a pre-existing
    # ``generations`` symlink, or a ``generations/<id>`` child symlink, redirected
    # the whole generation tree into the external target.  Full confinement is
    # LEXICAL_SINGLE_COMPONENT AND FILESYSTEM_INDIRECTION_CONFINED, and the ONE
    # shared ``validate_confined_generation_root`` primitive carries both; it runs
    # HERE, before any lock path exists, and storage re-asserts the same primitive
    # independently before any identity-bearing write.
    index_root = Path(index_root)
    generation_root = validate_confined_generation_root(
        index_root / "generations", spec.generation_id
    )

    # Acquire the writer lock BEFORE opening the generation.  The lock path is a
    # pure function of generation identity and WriterLock creates its own parent
    # directory, so no generation state is needed first.  Holding the lock across
    # open_or_create_generation is what makes a refused writer non-mutating:
    # otherwise the manifest write, index.sqlite creation, schema DDL and
    # generation_state insert all happen before the lock is ever attempted.
    lock_path = generation_paths(generation_root).lock
    with WriterLock(lock_path):
        generation = open_or_create_generation(index_root, spec)
        if generation.lock != lock_path:
            # The lock must protect exactly the generation that was opened.
            raise RuntimeError("WRITER_LOCK_PATH_MISMATCH")
        conn = connect_db(generation)
        try:
            reconcile_vector_tail(generation, conn, ROW_WIDTH_BYTES)
        finally:
            conn.close()

        results = tuple(
            index_one_source(
                video, generation, spec, image_embedder,
                source_revision_id=source_revision_id,
            )
            for video in discover_inputs(input_path)
        )

    return IndexSummary(
        generation_id=spec.generation_id,
        indexed=sum(1 for r in results if r.disposition == "INDEXED"),
        skipped=sum(1 for r in results if r.disposition == "SKIPPED_UNCHANGED"),
        reused=sum(1 for r in results if r.disposition == "REUSED_DUPLICATE"),
        failed=sum(1 for r in results if r.disposition == "FAILED"),
        results=results,
    )
