"""Regressions for scoped supersession, source_objects(active) index, and chunked metadata SQL."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.indexer as indexer
import persistent_local_index.search as search
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)

from conftest import (  # noqa: E402
    make_image_embedder,
    make_spec,
    requires_ffmpeg,
    synth_video,
)


def _source_metadata() -> dict:
    return {
        "source_revision": None,
        "size_bytes": 4096,
        "stream_index": 0,
        "codec": "h264",
        "width": 64,
        "height": 48,
        "timebase_num": 1,
        "timebase_den": 90000,
        "duration_seconds": 10.0,
    }


def _make_samples(count: int) -> list[PersistedSample]:
    return [
        PersistedSample(
            pts=i * 225000,
            timebase_num=1,
            timebase_den=90000,
            pts_time=i * 2.5,
            timestamp_human=f"00:00:{i * 2.5:06.3f}",
            thumbnail_stage_path=Path(f"stage_{i:04d}.jpg"),
        )
        for i in range(count)
    ]


def _make_vectors(count: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((count, 768)).astype(np.float32)
    norms = np.linalg.norm(raw, axis=1, keepdims=True)
    return (raw / norms).astype(np.float32)


def _source_object_indexes(
    paths: GenerationPaths, *, readonly: bool = False, immutable: bool = False
) -> set[str]:
    conn = connect_db(paths, readonly=readonly, immutable=immutable)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='source_objects'"
        ).fetchall()
        return {row[0] for row in rows}
    finally:
        conn.close()


def _seed_bulk_unreferenced(conn, count: int) -> None:
    next_row = conn.execute("SELECT COALESCE(MAX(row_id), -1) + 1 FROM samples").fetchone()[0]
    for i in range(count):
        sha = f"{i:064x}"
        conn.execute(
            "INSERT INTO source_objects (source_sha256, source_revision, size_bytes,"
            " stream_index, codec, width, height, timebase_num, timebase_den,"
            " duration_seconds, state, row_start, row_end, indexed_at, active)"
            " VALUES (?, NULL, 1024, 0, 'h264', 64, 64, 1, 90000, 1.0,"
            " 'COMPLETE', ?, ?, '2026-12-25T00:00:00+00:00', 1)",
            (sha, next_row + i, next_row + i + 1),
        )
        conn.execute(
            "INSERT INTO samples (row_id, source_sha256, stream_index, pts,"
            " timebase_num, timebase_den, pts_time, timestamp_human,"
            " thumbnail_relpath, active) VALUES (?,?,0,0,1,90000,0.0,"
            " '00:00:00.000', ?, 1)",
            (next_row + i, sha, f"thumbs/{next_row + i}.jpg"),
        )


def _insert_active_location(conn, source_sha256: str) -> None:
    conn.execute(
        "INSERT INTO source_locations (path, source_sha256, last_observed_size,"
        " last_observed_mtime_ns, last_observed_at) VALUES (?,?,?,?,?)",
        ("/media/active.mp4", source_sha256, 1024, 0, "2026-12-25T00:00:00+00:00"),
    )


def _run_supersede_changes(conn, current_sha256: str) -> int:
    with conn:
        before = conn.total_changes
        indexer._supersede_unreferenced_objects(conn, current_sha256)
        return conn.total_changes - before


class _RecordingConn:
    def __init__(self, inner, executed_sql: list[tuple[str, int]]):
        self._inner = inner
        self._executed_sql = executed_sql

    def execute(self, sql: str, params=()):
        self._executed_sql.append((sql.strip(), len(params)))
        return self._inner.execute(sql, params)

    def close(self) -> None:
        self._inner.close()


@pytest.fixture()
def generation_paths(tmp_path: Path) -> GenerationPaths:
    return open_or_create_generation(tmp_path / "index", make_spec())


def test_schema_creates_source_objects_active_index_and_query_plan_uses_it(
    generation_paths: GenerationPaths,
):
    assert "source_objects_active_idx" in _source_object_indexes(generation_paths)
    conn = connect_db(generation_paths, readonly=True)
    try:
        plan_rows = conn.execute(
            "EXPLAIN QUERY PLAN "
            "SELECT source_sha256 FROM source_objects "
            "WHERE state='COMPLETE' AND active=1 "
            "  AND source_sha256 NOT IN (SELECT source_sha256 FROM source_locations) "
            "  AND source_sha256 != ?",
            ("f" * 64,),
        ).fetchall()
    finally:
        conn.close()
    plan_text = " ".join(str(row[-1]) for row in plan_rows)
    assert "source_objects_active_idx" in plan_text


def test_readonly_immutable_open_never_recreates_dropped_active_index(
    generation_paths: GenerationPaths,
):
    conn = connect_db(generation_paths)
    try:
        conn.execute("DROP INDEX source_objects_active_idx")
        conn.commit()
    finally:
        conn.close()

    ro_indexes = _source_object_indexes(generation_paths, readonly=True, immutable=True)
    assert "source_objects_active_idx" not in ro_indexes
    assert "source_objects_active_idx" in _source_object_indexes(generation_paths)


def test_supersede_unreferenced_objects_skips_historical_inactive_rows(
    generation_paths: GenerationPaths,
):
    active_sha, historical_sha, unreferenced_sha = "a" * 64, "b" * 64, "c" * 64
    conn = connect_db(generation_paths)
    try:
        for sha, count, seed in ((active_sha, 3, 1), (historical_sha, 20, 10), (unreferenced_sha, 5, 40)):
            append_source_segment(
                generation_paths, conn, source_sha256=sha, source_metadata=_source_metadata(),
                samples=_make_samples(count), normalized_vectors=_make_vectors(count, seed), expected_dim=768,
            )
        with conn:
            _insert_active_location(conn, active_sha)
            conn.execute("UPDATE source_objects SET state='SUPERSEDED', active=0 WHERE source_sha256=?", (historical_sha,))
            conn.execute("UPDATE samples SET active=0 WHERE source_sha256=?", (historical_sha,))

        assert _run_supersede_changes(conn, active_sha) == 6
        assert _run_supersede_changes(conn, active_sha) == 0
    finally:
        conn.close()


def test_supersede_unreferenced_objects_chunks_over_500_sources(
    generation_paths: GenerationPaths,
):
    active_sha = "a" * 64
    conn = connect_db(generation_paths)
    try:
        append_source_segment(
            generation_paths, conn, source_sha256=active_sha, source_metadata=_source_metadata(),
            samples=_make_samples(2), normalized_vectors=_make_vectors(2, seed=1), expected_dim=768,
        )
        with conn:
            _insert_active_location(conn, active_sha)
            _seed_bulk_unreferenced(conn, count=600)

        assert _run_supersede_changes(conn, active_sha) == 1200
        remaining_active = conn.execute("SELECT COUNT(*) FROM source_objects WHERE active=1").fetchone()[0]
        assert remaining_active == 1
    finally:
        conn.close()


def test_fetch_sample_metadata_chunks_1200_row_ids_with_consistent_read_tx(
    generation_paths: GenerationPaths, monkeypatch: pytest.MonkeyPatch
):
    total_rows = 1200
    conn = connect_db(generation_paths)
    try:
        append_source_segment(
            generation_paths, conn, source_sha256="a" * 64, source_metadata=_source_metadata(),
            samples=_make_samples(total_rows), normalized_vectors=_make_vectors(total_rows, seed=7), expected_dim=768,
        )
        with conn:
            _insert_active_location(conn, "a" * 64)
    finally:
        conn.close()

    executed_sql: list[tuple[str, int]] = []
    real_connect = search.connect_db
    monkeypatch.setattr(
        search, "connect_db",
        lambda *args, **kwargs: _RecordingConn(real_connect(*args, **kwargs), executed_sql),
    )

    requested = list(range(total_rows))
    result = search.fetch_sample_metadata(generation_paths, total_rows, requested, immutable=False)
    assert len(result) == total_rows and set(result.keys()) == set(requested)
    assert executed_sql[0] == ("BEGIN", 0) and executed_sql[-1] == ("ROLLBACK", 0)
    assert [count for _, count in executed_sql[1:-1]] == [501, 501, 201]

    executed_sql.clear()
    immutable_result = search.fetch_sample_metadata(generation_paths, total_rows, requested, immutable=True)
    assert len(immutable_result) == total_rows and set(immutable_result.keys()) == set(requested)
    assert all(sql not in {"BEGIN", "ROLLBACK"} for sql, _ in executed_sql)
    assert [count for _, count in executed_sql] == [501, 501, 201]


@requires_ffmpeg
def test_subsequent_commits_rewrite_zero_inactive_samples(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    media = tmp_path / "media"
    first_path = synth_video(media / "a.mp4", colour="red", seconds=10.0)
    second_path = synth_video(media / "b.mp4", colour="blue", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(tmp_path / "index", spec)
    embedder = make_image_embedder()

    indexer.index_one_source(first_path, generation, spec, embedder)
    synth_video(first_path, colour="green", seconds=10.0)
    indexer.index_one_source(first_path, generation, spec, embedder)

    deltas: list[int] = []
    real_supersede = indexer._supersede_unreferenced_objects
    monkeypatch.setattr(
        indexer, "_supersede_unreferenced_objects",
        lambda conn, sha: deltas.append(_run_supersede_changes_no_tx(real_supersede, conn, sha)),
    )
    result = indexer.index_one_source(second_path, generation, spec, embedder)
    assert result.disposition == "INDEXED"
    assert deltas == [0]
    assert "source_objects_active_idx" in _source_object_indexes(generation, readonly=True)


def _run_supersede_changes_no_tx(real_supersede, conn, current_sha256: str) -> int:
    before = conn.total_changes
    real_supersede(conn, current_sha256)
    return conn.total_changes - before
