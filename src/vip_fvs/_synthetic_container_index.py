"""Cohesive helpers for _SyntheticContainerSemanticIndexEngine.index_source."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from gate3.container import parse_iso_bmff_timing_bytes
import numpy as np
from persistent_local_index import model_space, storage
from vip_fvs._attestation_dispatch import verify_expected_source_sha256


@dataclass(frozen=True)
class SyntheticIndexRequest:
    """Inputs for indexing one synthetic MP4 container into a local generation."""

    input_path: Path
    index_root: Path
    spec: model_space.GenerationSpec
    image_embedder: Any
    ordinals: tuple[int, ...]
    policy_timestamp: str
    expected_source_sha256: str | None = None


@dataclass(frozen=True)
class _PreparedSource:
    locator: str
    source_sha256: str
    stat_info: os.stat_result
    tb_den: int
    duration_ts: int
    pts_ticks: tuple[int, ...]


@dataclass(frozen=True)
class _WritePlan:
    row_start: int
    row_end: int
    selected_pts: list[int]
    new_vector_bytes: int
    generation_id: str
    policy_timestamp: str


def _prepare_source(request: SyntheticIndexRequest) -> _PreparedSource:
    raw_bytes = request.input_path.read_bytes()
    source_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    verify_expected_source_sha256(source_sha256, request.expected_source_sha256)
    measured = parse_iso_bmff_timing_bytes(raw_bytes, selected_stream_index=0)
    return _PreparedSource(
        locator=str(request.input_path),
        source_sha256=source_sha256,
        stat_info=request.input_path.stat(),
        tb_den=int(measured["media_timescale"]),
        duration_ts=int(measured["duration_ts"]),
        pts_ticks=tuple(int(x) for x in measured["pts_ticks"]),
    )


def _try_reuse_complete_source(
    conn: Any, source: _PreparedSource, policy_timestamp: str
) -> Any | None:
    from persistent_local_index.indexer import SourceIndexResult

    existing = conn.execute(
        "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
        (source.source_sha256,),
    ).fetchone()
    if existing is None or existing["state"] != "COMPLETE":
        return None
    loc_row = conn.execute(
        "SELECT 1 FROM source_locations WHERE path=? AND source_sha256=?",
        (source.locator, source.source_sha256),
    ).fetchone()
    disposition = "SKIPPED_UNCHANGED" if loc_row is not None else "REUSED_DUPLICATE"
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO source_locations "
            "(path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                source.locator,
                source.source_sha256,
                source.stat_info.st_size,
                source.stat_info.st_mtime_ns,
                policy_timestamp,
            ),
        )
    return SourceIndexResult(
        source.locator,
        source.source_sha256,
        disposition,
        int(existing["row_start"]),
        int(existing["row_end"]),
        None,
    )


def _select_pts_ticks(
    pts_ticks: tuple[int, ...], ordinals: tuple[int, ...]
) -> list[int]:
    selected = [pts_ticks[idx] for idx in ordinals if 0 <= idx < len(pts_ticks)]
    return selected if selected else [pts_ticks[0]]


def _embed_and_append_vectors(
    paths: storage.GenerationPaths,
    source_sha256: str,
    selected_pts: list[int],
    request: SyntheticIndexRequest,
) -> None:
    dim = int(request.spec.space.embedding_dim)
    fake_frame_paths = [
        Path(f"{source_sha256[:16]}_pts_{pts}.png") for pts in selected_pts
    ]
    vectors = np.asarray(request.image_embedder(fake_frame_paths), dtype="<f4")
    if vectors.shape != (len(selected_pts), dim):
        raise ValueError("SYNTHETIC_EMBEDDER_SHAPE_MISMATCH")
    with paths.vectors.open("ab") as vec_stream:
        vec_stream.write(vectors.tobytes())
        vec_stream.flush()
        os.fsync(vec_stream.fileno())


def _commit_indexed_rows(
    conn: Any, source: _PreparedSource, plan: _WritePlan
) -> None:
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO source_objects "
            "(source_sha256, size_bytes, stream_index, codec, width, height, "
            "timebase_num, timebase_den, duration_seconds, source_revision, state, row_start, row_end, active) "
            "VALUES (?, ?, 0, 'synt', 64, 48, 1, ?, ?, NULL, 'COMPLETE', ?, ?, 1)",
            (
                source.source_sha256,
                source.stat_info.st_size,
                source.tb_den,
                float(source.duration_ts) / float(source.tb_den),
                plan.row_start,
                plan.row_end,
            ),
        )
        conn.execute(
            "INSERT OR REPLACE INTO source_locations "
            "(path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                source.locator,
                source.source_sha256,
                source.stat_info.st_size,
                source.stat_info.st_mtime_ns,
                plan.policy_timestamp,
            ),
        )
        for offset, pts in enumerate(plan.selected_pts):
            row_id = plan.row_start + offset
            pts_time = float(pts) / float(source.tb_den)
            ts_human = f"00:00:{pts_time:06.3f}"
            conn.execute(
                "INSERT INTO samples "
                "(row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, "
                "pts_time, timestamp_human, thumbnail_relpath, active) "
                "VALUES (?, ?, 0, ?, 1, ?, ?, ?, '', 1)",
                (row_id, source.source_sha256, pts, source.tb_den, pts_time, ts_human),
            )
        conn.execute(
            "UPDATE generation_state SET committed_row_count=?, committed_vector_bytes=? WHERE generation_id=?",
            (plan.row_end, plan.new_vector_bytes, plan.generation_id),
        )


def _update_manifest_committed_rows(manifest_path: Path, row_end: int) -> None:
    manifest_doc = model_space.load_manifest(manifest_path)
    manifest_doc["committed_rows"] = row_end
    manifest_path.write_bytes(
        json.dumps(manifest_doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
    )


def index_synthetic_container_source(request: SyntheticIndexRequest) -> Any:
    """Index one synthetic MP4 container into a local generation."""
    from persistent_local_index.indexer import SourceIndexResult

    source = _prepare_source(request)
    paths = storage.open_or_create_generation(Path(request.index_root), request.spec)
    row_width = int(request.spec.space.embedding_dim) * 4

    with storage.WriterLock(paths.lock):
        conn = storage.connect_db(paths)
        try:
            reused = _try_reuse_complete_source(conn, source, request.policy_timestamp)
            if reused is not None:
                return reused
            cur_count, cur_bytes = storage.read_committed_counts(conn)
            selected_pts = _select_pts_ticks(source.pts_ticks, request.ordinals)
            row_start = int(cur_count)
            row_end = row_start + len(selected_pts)
            _embed_and_append_vectors(paths, source.source_sha256, selected_pts, request)
            plan = _WritePlan(
                row_start=row_start,
                row_end=row_end,
                selected_pts=selected_pts,
                new_vector_bytes=cur_bytes + len(selected_pts) * row_width,
                generation_id=request.spec.generation_id,
                policy_timestamp=request.policy_timestamp,
            )
            _commit_indexed_rows(conn, source, plan)
            _update_manifest_committed_rows(paths.manifest, row_end)
            return SourceIndexResult(
                source.locator, source.source_sha256, "INDEXED", row_start, row_end, None
            )
        finally:
            conn.close()
