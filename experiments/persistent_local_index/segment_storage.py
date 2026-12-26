"""Schema v3 segment storage initialization, reconciliation, and atomic batch commits."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping, Sequence

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.segment_io import publish_staged_segments
from persistent_local_index.segment_layout import (  # noqa: F401
    cleanup_orphan_staging,
    ensure_v3_generation_layout,
    is_compatible_schema_sibling,
    reconcile_backing_tail,
    reconcile_v3_segment_tail,
)
from persistent_local_index.segment_manifest import (
    build_segment_manifest,
    load_segment_manifest,
    write_segment_manifest,
)
from persistent_local_index.segment_types import SegmentEntry


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _count_staged_rows(staged_segs) -> int:
    return sum(seg.row_count for seg in staged_segs)


def _validate_staged_source_item(item: Mapping[str, object]):
    samples = item["samples"]
    staged_segs = item["staged_segments"]
    if not samples or not staged_segs:
        raise ValueError("NO_SAMPLES")
    total_seg_rows = _count_staged_rows(staged_segs)
    if total_seg_rows != len(samples):
        raise ValueError(f"STAGED_SEGMENT_ROW_MISMATCH:{total_seg_rows}!={len(samples)}")
    return staged_segs


def _publish_one_source_segments(
    item: Mapping[str, object],
    segments_dir: Path,
    all_segments: list[SegmentEntry],
    cursor: tuple[int, int],
) -> tuple[tuple[int, int], tuple[int, int]]:
    staged_segs = _validate_staged_source_item(item)
    publish_staged_segments(staged_segs, segments_dir)
    cursor_rows, cursor_bytes = cursor
    source_row_start = cursor_rows
    for seg in staged_segs:
        seg_end = cursor_rows + seg.row_count
        all_segments.append(
            SegmentEntry(
                segment_index=len(all_segments),
                segment_sha256=seg.segment_sha256,
                row_start=cursor_rows,
                row_end=seg_end,
                row_count=seg.row_count,
                byte_length=seg.byte_length,
            )
        )
        cursor_rows = seg_end
        cursor_bytes += seg.byte_length
    return (source_row_start, cursor_rows), (cursor_rows, cursor_bytes)


def _insert_source_and_samples(
    conn: sqlite3.Connection,
    item: Mapping[str, object],
    row_range: tuple[int, int],
) -> None:
    row_start, row_end = row_range
    source_sha256 = str(item["source_sha256"])
    meta = item["source_metadata"]
    stream = int(item["stream_index"])
    conn.execute(
        "INSERT OR REPLACE INTO source_objects ("
        "source_sha256, source_revision, size_bytes, stream_index, codec, width, height,"
        " timebase_num, timebase_den, duration_seconds, state, row_start, row_end,"
        " indexed_at, active) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,1)",
        (
            source_sha256, meta.get("source_revision"), int(meta["size_bytes"]), stream,
            str(meta["codec"]), int(meta["width"]), int(meta["height"]),
            int(meta["timebase_num"]), int(meta["timebase_den"]),
            meta.get("duration_seconds"), "COMPLETE", row_start, row_end, _utc_now(),
        ),
    )
    conn.executemany(
        "INSERT OR REPLACE INTO samples ("
        "row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, pts_time,"
        " timestamp_human, thumbnail_relpath, active) VALUES (?,?,?,?,?,?,?,?,?,1)",
        [
            (
                row_start + idx, source_sha256, stream, int(s.pts), int(s.timebase_num),
                int(s.timebase_den), float(s.pts_time), s.timestamp_human,
                f"thumbs/{row_start + idx}.jpg",
            )
            for idx, s in enumerate(item["samples"])
        ],
    )


def _upsert_location_observation(conn: sqlite3.Connection, obs: object | None) -> None:
    if obs is None:
        return
    conn.execute(
        "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
        " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)"
        " ON CONFLICT(path) DO UPDATE SET source_sha256=excluded.source_sha256,"
        " last_observed_size=excluded.last_observed_size,"
        " last_observed_mtime_ns=excluded.last_observed_mtime_ns,"
        " last_observed_at=excluded.last_observed_at",
        (
            str(obs.source_path), obs.source_sha256, obs.last_observed_size,
            obs.last_observed_mtime_ns, obs.last_observed_at,
        ),
    )


def _deactivate_superseded_sources(conn: sqlite3.Connection) -> None:
    conn.execute(
        "UPDATE source_objects SET state='SUPERSEDED', active=0"
        " WHERE state='COMPLETE' AND active=1"
        "   AND source_sha256 NOT IN (SELECT source_sha256 FROM source_locations)"
    )
    conn.execute(
        "UPDATE samples SET active=0 WHERE source_sha256 IN"
        " (SELECT source_sha256 FROM source_objects WHERE active=0)"
    )


def _write_batch_rows(
    conn: sqlite3.Connection,
    staged_sources: Sequence[Mapping[str, object]],
    row_ranges: list[tuple[int, int]],
) -> None:
    for item, row_range in zip(staged_sources, row_ranges):
        _insert_source_and_samples(conn, item, row_range)
        _upsert_location_observation(conn, item.get("location_observation"))


def _commit_batch_sqlite(
    conn: sqlite3.Connection,
    staged_sources: Sequence[Mapping[str, object]],
    row_ranges: list[tuple[int, int]],
    cursor: tuple[int, int],
) -> None:
    with conn:
        _write_batch_rows(conn, staged_sources, row_ranges)
        if staged_sources:
            _deactivate_superseded_sources(conn)
        conn.execute(
            "UPDATE generation_state SET committed_row_count=?, committed_vector_bytes=? "
            "WHERE singleton=1",
            cursor,
        )


def _require_v3_commit_gate(spec: GenerationSpec, permit: object | None) -> None:
    from persistent_local_index import storage

    if spec.schema_version != 3 or spec.provenance_contract_version != 2:
        raise ValueError("SEGMENT_BATCH_COMMIT_REQUIRES_SCHEMA_V3_CONTRACT_V2")
    if permit is not storage._V2_WRITE_PERMIT:
        raise ValueError("V2_VECTOR_APPEND_GATE_REQUIRED")


def _verify_manifest_matches_counts(current_manifest, committed: tuple[int, int]) -> None:
    committed_rows, committed_bytes = committed
    if (
        current_manifest.committed_rows != committed_rows
        or current_manifest.committed_vector_bytes != committed_bytes
    ):
        raise ValueError("PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH")


def _validate_batch_preconditions(
    paths,
    conn: sqlite3.Connection,
    spec: GenerationSpec,
    permit: object | None,
) -> tuple[tuple[int, int], object]:
    from persistent_local_index import storage

    _require_v3_commit_gate(spec, permit)
    generation_dim = storage._validate_generation_dimension(paths, conn, spec.space.embedding_dim)
    committed = storage.read_committed_counts(conn)
    storage.require_committed_geometry(committed[0], committed[1], generation_dim * 4)
    current_manifest = load_segment_manifest(paths.segment_manifest, spec)
    _verify_manifest_matches_counts(current_manifest, committed)
    return committed, current_manifest


def commit_staged_segment_batch(
    target: tuple[object, sqlite3.Connection, GenerationSpec],
    staged_sources: Sequence[Mapping[str, object]],
    *,
    base_receipt_sha256: str | None = None,
    _v2_write_permit: object | None = None,
) -> tuple[list[tuple[int, int]], object]:
    """Atomically publish staged segments and commit a batch of sources for schema v3."""
    from persistent_local_index import storage

    paths, conn, spec = target
    cursor, current_manifest = _validate_batch_preconditions(
        paths, conn, spec, _v2_write_permit
    )
    all_segments = list(current_manifest.segments)
    row_ranges: list[tuple[int, int]] = []
    for item in staged_sources:
        row_range, cursor = _publish_one_source_segments(
            item, paths.segments, all_segments, cursor
        )
        row_ranges.append(row_range)

    updated_manifest = build_segment_manifest(
        spec, all_segments, base_receipt_sha256=base_receipt_sha256
    )
    _commit_batch_sqlite(conn, staged_sources, row_ranges, cursor)
    write_segment_manifest(paths.segment_manifest, updated_manifest)
    storage._write_manifest_mirror_from_paths(
        paths, conn, cursor[0], _v2_write_permit=_v2_write_permit
    )
    return row_ranges, updated_manifest
