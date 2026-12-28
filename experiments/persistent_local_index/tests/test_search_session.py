"""Unit and lifecycle tests for zero-copy scoring, batch helper, and ReadOnlySearchSession."""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
import tracemalloc
from pathlib import Path

import numpy as np
import pytest

import persistent_local_index.search as search
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.search import (
    SampleMeta,
    exact_top_k,
    exact_top_k_indexed,
    query_generation,
)
from persistent_local_index.storage import (
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)

from conftest import (  # noqa: E402
    deterministic_vector,
    make_spec,
    make_text_embedder,
)

ROW_WIDTH = 768 * 4


def _meta(
    row_id: int,
    *,
    active: bool = True,
    sha: str = "a" * 64,
    pts: int = 0,
    num: int = 1,
    den: int = 1000,
    stream_index: int | None = None,
) -> SampleMeta:
    return SampleMeta(
        row_id=row_id,
        source_sha256=sha,
        source_path=f"/media/{sha[:4]}.mp4",
        pts=pts,
        timebase_num=num,
        timebase_den=den,
        timestamp_human=f"00:00:{pts * num / den:06.3f}",
        thumbnail_path=f"thumbs/{row_id}.jpg",
        active=active,
        stream_index=stream_index,
    )


def test_scores_for_zero_copy_on_memmap_and_bounded_heap(tmp_path: Path):
    rows, dim = 40_000, 768
    rng = np.random.default_rng(7)
    data = rng.standard_normal((rows, dim)).astype("<f4")
    norms = np.linalg.norm(data, axis=1, keepdims=True)
    data /= np.where(norms == 0, 1.0, norms)
    vec_path = tmp_path / "vectors.f32"
    data.tofile(vec_path)
    del data

    query = rng.standard_normal(dim).astype(np.float32)
    query /= np.linalg.norm(query)

    with vec_path.open("rb") as fh:
        mm = np.memmap(fh, dtype="<f4", mode="r", shape=(rows, dim))
        try:
            view = np.asarray(mm, dtype=np.float32)
            assert np.shares_memory(mm, view), "expected zero-copy float32 view over '<f4' memmap"

            tracemalloc.start()
            try:
                scores = search._scores_for(mm, query)
                _, peak_bytes = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()

            assert peak_bytes < mm.nbytes // 10, (
                f"scoring allocated {peak_bytes} bytes for {mm.nbytes}-byte memmap"
            )
            expected = (view @ query).astype(np.float64)
            assert np.array_equal(scores, expected)
        finally:
            if getattr(mm, "_mmap", None) is not None:
                mm._mmap.close()


@pytest.mark.parametrize("dtype", [np.dtype(">f4"), np.dtype(np.float64)])
def test_scores_for_tiled_fallback_preserves_exact_equivalence_and_readonly(
    monkeypatch, dtype: np.dtype
):
    monkeypatch.setattr(search, "_SCORE_TILE_ROWS", 64)
    rng = np.random.default_rng(19)
    base = rng.standard_normal((200, 768)).astype(np.float32)
    base /= np.linalg.norm(base, axis=1, keepdims=True)
    matrix = base.astype(dtype)
    matrix.flags.writeable = False
    before_bytes = matrix.tobytes()

    query = rng.standard_normal(768).astype(np.float32)
    query /= np.linalg.norm(query)

    scores = search._scores_for(matrix, query)
    expected = (matrix.astype(np.float32) @ query.astype(np.float32)).astype(np.float64)
    assert np.array_equal(scores, expected)
    assert matrix.tobytes() == before_bytes

    metadata = {i: _meta(i, active=(i % 3 != 0), pts=i) for i in range(matrix.shape[0])}
    active_mask = np.asarray([metadata[i].active for i in range(matrix.shape[0])], dtype=bool)
    ref_hits = exact_top_k(matrix, query, metadata, 10)
    idx_hits = exact_top_k_indexed(
        matrix,
        query,
        active_mask,
        lambda row_ids: {r: metadata[r] for r in row_ids},
        10,
    )
    assert idx_hits == ref_hits


def test_scores_for_batch_default_parity_and_opt_in_sgemm(monkeypatch):
    monkeypatch.setattr(search, "_SCORE_TILE_ROWS", 64)
    rng = np.random.default_rng(23)
    matrix = rng.standard_normal((150, 768)).astype(np.float32)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    queries = rng.standard_normal((5, 768)).astype(np.float32)
    queries /= np.linalg.norm(queries, axis=1, keepdims=True)

    default_batch = search._scores_for_batch(matrix, queries)
    assert len(default_batch) == 5
    for idx in range(5):
        assert np.array_equal(default_batch[idx], search._scores_for(matrix, queries[idx]))

    sgemm_batch = search._scores_for_batch(matrix, queries, allow_sgemm=True)
    assert len(sgemm_batch) == 5
    for idx in range(5):
        assert sgemm_batch[idx].dtype == np.float64
        np.testing.assert_allclose(sgemm_batch[idx], default_batch[idx], rtol=1e-5, atol=1e-6)

    matrix_f64 = matrix.astype(np.float64)
    tiled_sgemm = search._scores_for_batch(matrix_f64, queries, allow_sgemm=True)
    assert len(tiled_sgemm) == 5
    for idx in range(5):
        np.testing.assert_allclose(tiled_sgemm[idx], default_batch[idx], rtol=1e-5, atol=1e-6)

    empty_scores = search._scores_for_batch(np.zeros((0, 768), dtype=np.float32), queries)
    assert len(empty_scores) == 5
    assert all(s.size == 0 for s in empty_scores)
    assert search._scores_for_batch(matrix, np.zeros((0, 768), dtype=np.float32)) == []


def _write_synthetic_segment(
    generation,
    tmp_path: Path,
    *,
    rows: int,
    vectors: np.ndarray,
    inactive_rows: tuple[int, ...],
    extra_locations: tuple[str, ...],
) -> None:
    sha = "a" * 64
    samples = [
        PersistedSample(
            pts=row_id * 100,
            timebase_num=1,
            timebase_den=1000,
            pts_time=row_id * 0.1,
            timestamp_human=f"00:00:{row_id * 0.1:06.3f}",
            thumbnail_stage_path=tmp_path / f"stage-{row_id}.jpg",
        )
        for row_id in range(rows)
    ]
    conn = connect_db(generation)
    try:
        append_source_segment(
            generation,
            conn,
            source_sha256=sha,
            source_metadata={
                "source_revision": None,
                "size_bytes": 1234,
                "stream_index": 0,
                "codec": "synthetic",
                "width": 64,
                "height": 48,
                "timebase_num": 1,
                "timebase_den": 1000,
                "duration_seconds": rows * 0.1,
            },
            samples=samples,
            normalized_vectors=vectors,
            expected_dim=768,
            stream_index=0,
        )
        _register_locations_and_inactive(conn, sha, extra_locations, inactive_rows)
    finally:
        conn.close()


def _register_locations_and_inactive(
    conn, sha: str, extra_locations: tuple[str, ...], inactive_rows: tuple[int, ...]
) -> None:
    sql = (
        "INSERT OR REPLACE INTO source_locations (path, source_sha256,"
        " last_observed_size, last_observed_mtime_ns, last_observed_at)"
        " VALUES (?,?,?,?,?)"
    )
    with conn:
        for path in ("/synthetic/media-a.mp4", *extra_locations):
            conn.execute(sql, (path, sha, 1234, 0, "2026-12-24T00:00:00+00:00"))
        for row_id in inactive_rows:
            conn.execute("UPDATE samples SET active=0 WHERE row_id=?", (row_id,))


def _build_synthetic_generation_for_session(
    tmp_path: Path,
    *,
    rows: int = 12,
    inactive_rows: tuple[int, ...] = (0, 5),
    tied_rows: tuple[int, ...] = (1, 2, 3),
    extra_locations: tuple[str, ...] = (),
    append_uncommitted_tail: bool = False,
):
    index_root = tmp_path / "idx"
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    vecs = [deterministic_vector(f"session-row-{row_id}") for row_id in range(rows)]
    tie_vec = deterministic_vector("session-tie-vector")
    for r in tied_rows:
        vecs[r] = tie_vec
    vectors = np.stack(vecs).astype(np.float32)

    _write_synthetic_segment(
        generation,
        tmp_path,
        rows=rows,
        vectors=vectors,
        inactive_rows=inactive_rows,
        extra_locations=extra_locations,
    )
    if append_uncommitted_tail:
        with generation.vectors.open("ab") as fh:
            fh.write(tie_vec.astype("<f4", copy=False).tobytes())
    return index_root, spec, generation, tie_vec


def test_read_only_search_session_standard_and_located_match_stateless_and_exact_top_k(
    tmp_path: Path,
):
    index_root, spec, _generation, tie_vec = _build_synthetic_generation_for_session(
        tmp_path, append_uncommitted_tail=True
    )
    q2 = deterministic_vector("session-row-7")

    def embedder(texts):
        mapping = {"tie": tie_vec, "q2": q2}
        return np.stack([mapping[t] for t in texts]).astype(np.float32)

    expected_std = query_generation(index_root, spec, ["tie", "q2"], embedder, top_k=5)
    expected_loc = search.query_generation_with_locations(
        index_root, spec, ["tie", "q2"], embedder, top_k=5
    )

    with search.ReadOnlySearchSession(index_root, spec, located=False) as session:
        assert session.generation_id == spec.generation_id
        assert session.space_id == spec.space_id
        assert session.committed_rows == 12
        assert session.committed_bytes == 12 * ROW_WIDTH
        assert not session.closed
        assert session._conn is not None
        assert session._conn.execute("PRAGMA query_only").fetchone()[0] == 1

        first = session.query(["tie", "q2"], embedder, top_k=5)
        second = session.query(["tie"], embedder, top_k=5)
        assert first == expected_std
        assert second["tie"] == expected_std["tie"]
        assert all(hit.row_id not in {0, 5, 12} for hit in first["tie"])

    assert session.closed
    assert session._matrix is None
    assert session._vector_handle is None
    assert session._conn is None
    with pytest.raises(ValueError, match="SEARCH_SESSION_CLOSED"):
        session.query(["tie"], embedder, top_k=5)

    with search.ReadOnlySearchSession(index_root, spec, located=True) as loc_session:
        assert loc_session._conn is not None
        assert loc_session._conn.execute("PRAGMA query_only").fetchone()[0] == 1
        actual_loc = loc_session.query(["tie", "q2"], embedder, top_k=5)
        assert actual_loc == expected_loc
    assert loc_session.closed


def test_read_only_search_session_empty_generation_skips_vector_open(tmp_path: Path):
    index_root = tmp_path / "empty_idx"
    spec = make_spec()
    open_or_create_generation(index_root, spec)

    for located in (False, True):
        with search.ReadOnlySearchSession(index_root, spec, located=located) as session:
            assert session.committed_rows == 0
            assert session._vector_handle is None
            res = session.query(["q1", "q2"], make_text_embedder(), top_k=3)
            assert res == {"q1": (), "q2": ()}


def _deactivate_row(generation, row_id: int) -> None:
    conn = connect_db(generation)
    try:
        with conn:
            conn.execute("UPDATE samples SET active=0 WHERE row_id=?", (row_id,))
    finally:
        conn.close()


def test_read_only_search_session_sqlite_stale_and_reload(tmp_path: Path):
    index_root, spec, generation, tie_vec = _build_synthetic_generation_for_session(tmp_path)
    embedder = lambda texts: np.stack([tie_vec for _ in texts]).astype(np.float32)

    with search.ReadOnlySearchSession(index_root, spec) as session:
        before = session.query(["q"], embedder, top_k=3)["q"]
        assert before[0].row_id == 1
        _deactivate_row(generation, 1)
        with pytest.raises(ValueError, match="SEARCH_SESSION_STALE"):
            session.query(["q"], embedder, top_k=3)

    with search.ReadOnlySearchSession(index_root, spec, reload_on_change=True) as session:
        hits_before = session.query(["q"], embedder, top_k=3)["q"]
        assert hits_before[0].row_id == 2
        _deactivate_row(generation, 2)
        hits_after = session.query(["q"], embedder, top_k=3)["q"]
        assert all(hit.row_id != 2 for hit in hits_after)
        assert hits_after[0].row_id == 3


def test_read_only_search_session_vectors_and_manifest_stale(tmp_path: Path):
    index_root, spec, generation, tie_vec = _build_synthetic_generation_for_session(tmp_path)
    embedder = lambda texts: np.stack([tie_vec for _ in texts]).astype(np.float32)

    with search.ReadOnlySearchSession(index_root, spec) as session:
        with generation.vectors.open("ab") as fh:
            fh.write(b"\x00" * 16)
        with pytest.raises(ValueError, match="SEARCH_SESSION_STALE:VECTORS_CHANGED"):
            session.query(["q"], embedder, top_k=3)

    with search.ReadOnlySearchSession(index_root, spec) as session:
        raw = json.loads(generation.manifest.read_text(encoding="utf-8"))
        raw["committed_rows"] = 0
        generation.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match="SEARCH_SESSION_STALE:MANIFEST_CHANGED"):
            session.query(["q"], embedder, top_k=3)


def test_read_only_search_session_v2_attestation_and_shared_lock(tmp_path: Path):
    base = make_spec()
    spec = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    index_root = tmp_path / "v2_idx"
    generation = open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()

    with pytest.raises(ValueError, match="GENERATION_ATTESTATION_REQUIRED"):
        search.ReadOnlySearchSession(index_root, spec)

    def reject(_paths, _digest):
        raise ValueError("ATTESTATION_REJECTED")

    with pytest.raises(ValueError, match="ATTESTATION_REJECTED"):
        search.ReadOnlySearchSession(
            index_root,
            spec,
            expected_attestation_sha256="a" * 64,
            attestation_verifier=reject,
        )

    writer_entered = threading.Event()

    def writer():
        with WriterLock.existing_exclusive(generation.lock):
            writer_entered.set()

    with search.ReadOnlySearchSession(
        index_root,
        spec,
        expected_attestation_sha256="b" * 64,
        attestation_verifier=lambda _p, _d: object(),
    ) as session:
        writer_thread = threading.Thread(target=writer)
        writer_thread.start()
        time.sleep(0.05)
        assert not writer_entered.is_set()
        assert session.query(["q"], make_text_embedder(), top_k=1) == {"q": ()}

    writer_thread.join(timeout=2)
    assert writer_entered.is_set()


def test_read_only_search_session_located_refuses_symlinks_and_hardlinks(tmp_path: Path):
    index_root, spec, generation, _ = _build_synthetic_generation_for_session(tmp_path)

    hardlink = tmp_path / "db_hardlink.sqlite"
    os.link(generation.database, hardlink)
    try:
        with pytest.raises(ValueError, match="INDEX_HARDLINK_REFUSED"):
            search.ReadOnlySearchSession(index_root, spec, located=True)
    finally:
        hardlink.unlink()

    real_vec = tmp_path / "real_vectors.f32"
    shutil.move(str(generation.vectors), str(real_vec))
    generation.vectors.symlink_to(real_vec)
    with pytest.raises(ValueError, match="INDEX_SYMLINK_REFUSED"):
        search.ReadOnlySearchSession(index_root, spec, located=True)
