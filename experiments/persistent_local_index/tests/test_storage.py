"""TDD Task 2: SQLite commit authority, fixed-width vectors, crash-tail recovery."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    read_committed_counts,
    reconcile_vector_tail,
)

ROW_WIDTH = 768 * 4


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )


def _spec():
    return build_generation_spec(_space())


def _unit(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(768).astype(np.float32)
    return vec / np.linalg.norm(vec)


def _vectors(n: int, seed: int = 0) -> np.ndarray:
    return np.stack([_unit(seed + i) for i in range(n)]).astype(np.float32)


def _samples(n: int, *, start_pts: int = 0, step: int = 225000) -> list[PersistedSample]:
    out = []
    for i in range(n):
        pts = start_pts + i * step
        pts_time = pts * 1 / 90000
        out.append(
            PersistedSample(
                pts=pts,
                timebase_num=1,
                timebase_den=90000,
                pts_time=pts_time,
                timestamp_human=f"00:00:{pts_time:06.3f}",
                thumbnail_stage_path=Path(f"stage_{i}.jpg"),
            )
        )
    return out


def _meta(size: int = 1024) -> dict:
    return {
        "size_bytes": size,
        "stream_index": 0,
        "codec": "h264",
        "width": 64,
        "height": 64,
        "timebase_num": 1,
        "timebase_den": 90000,
        "duration_seconds": 9.0,
        "source_revision": None,
    }


@pytest.fixture()
def paths(tmp_path: Path) -> GenerationPaths:
    return open_or_create_generation(tmp_path / "idx", _spec())


# --- layout ----------------------------------------------------------------


def test_open_or_create_generation_layout(paths: GenerationPaths):
    assert paths.manifest.is_file()
    assert paths.database.is_file()
    assert paths.vectors.is_file()
    assert paths.thumbs.is_dir()
    assert paths.staging.is_dir()


def test_open_or_create_generation_is_idempotent(tmp_path: Path):
    a = open_or_create_generation(tmp_path / "idx", _spec())
    b = open_or_create_generation(tmp_path / "idx", _spec())
    assert a.root == b.root
    conn = connect_db(b)
    assert read_committed_counts(conn) == (0, 0)
    conn.close()


def test_open_generation_rejects_incompatible_manifest(tmp_path: Path):
    """A space change must not be silently adopted under the same index root."""
    open_or_create_generation(tmp_path / "idx", _spec())
    other = build_generation_spec(replace(_space(), embedding_dim=512))
    with pytest.raises(ValueError, match="embedding_dim"):
        open_or_create_generation(tmp_path / "idx", other)


def test_first_time_open_creates_full_generation_state(tmp_path: Path):
    """Positive control: an uncontended first open still creates everything."""
    paths = open_or_create_generation(tmp_path / "fresh-idx", _spec())
    assert paths.manifest.is_file()
    assert paths.database.is_file()
    assert paths.vectors.is_file()
    assert paths.thumbs.is_dir()
    assert paths.staging.is_dir()
    conn = connect_db(paths)
    row = conn.execute(
        "SELECT generation_id, committed_row_count, committed_vector_bytes"
        " FROM generation_state WHERE singleton=1"
    ).fetchone()
    conn.close()
    assert tuple(row) == (_spec().generation_id, 0, 0)


def test_sibling_space_refusal_leaves_no_orphan_generation_directory(tmp_path: Path):
    """DEF-5/DEF-4 (sibling case): validation must precede any ``mkdir``.

    A generation refused for pinning an incompatible space under a sibling id
    must not leave an orphan directory tree behind for its own id.
    """
    index_root = tmp_path / "idx"
    first = _spec()
    open_or_create_generation(index_root, first)
    other = build_generation_spec(replace(_space(), processor_digest="proc-other"))
    assert other.generation_id != first.generation_id

    generations_dir = index_root / "generations"
    before = sorted(entry.name for entry in generations_dir.iterdir())

    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH|GENERATION_MISMATCH"):
        open_or_create_generation(index_root, other)

    after = sorted(entry.name for entry in generations_dir.iterdir())
    assert after == before, f"sibling refusal left new entries: {sorted(set(after) - set(before))}"
    assert not (generations_dir / other.generation_id).exists()
    assert sorted(entry.name for entry in generations_dir.iterdir()) == [first.generation_id]


def test_schema_has_required_tables(paths: GenerationPaths):
    conn = connect_db(paths)
    names = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.close()
    assert {"generation_state", "source_objects", "source_locations", "samples"} <= names


def test_open_additively_migrates_location_revision_column(paths: GenerationPaths):
    conn = connect_db(paths)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(source_locations)")}
    if "source_revision_id" in columns:
        conn.execute("ALTER TABLE source_locations DROP COLUMN source_revision_id")
    conn.commit()
    conn.close()

    conn = connect_db(paths)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(source_locations)")}
    conn.close()
    assert "source_revision_id" in columns


def test_foreign_keys_enabled(paths: GenerationPaths):
    conn = connect_db(paths)
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    conn.close()


# --- writer lock -----------------------------------------------------------


def test_second_writer_lock_fails_closed(paths: GenerationPaths):
    with WriterLock(paths.lock):
        with pytest.raises(RuntimeError, match="CONCURRENT_WRITER"):
            with WriterLock(paths.lock):
                pass


def test_writer_lock_released_after_exit(paths: GenerationPaths):
    with WriterLock(paths.lock):
        pass
    with WriterLock(paths.lock):
        pass


# --- append + commit authority --------------------------------------------


def test_append_advances_sqlite_commit_authority(paths: GenerationPaths):
    conn = connect_db(paths)
    vectors = _vectors(3, seed=10)
    start, end = append_source_segment(
        paths,
        conn,
        source_sha256="a" * 64,
        source_metadata=_meta(),
        samples=_samples(3),
        normalized_vectors=vectors,
    )
    assert (start, end) == (0, 3)
    assert read_committed_counts(conn) == (3, 3 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 3 * ROW_WIDTH
    row = conn.execute(
        "SELECT state, row_start, row_end, active FROM source_objects WHERE source_sha256=?",
        ("a" * 64,),
    ).fetchone()
    assert tuple(row) == ("COMPLETE", 0, 3, 1)
    assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 3
    conn.close()


def test_append_records_exact_sqlite_pts_provenance(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths,
        conn,
        source_sha256="b" * 64,
        source_metadata=_meta(),
        samples=_samples(2, start_pts=90000, step=450000),
        normalized_vectors=_vectors(2, seed=20),
    )
    rows = conn.execute(
        "SELECT row_id, pts, timebase_num, timebase_den, pts_time, timestamp_human, "
        "thumbnail_relpath, active FROM samples ORDER BY row_id"
    ).fetchall()
    assert rows[0][0] == 0 and rows[0][1] == 90000
    assert rows[0][2] == 1 and rows[0][3] == 90000
    assert rows[0][4] == pytest.approx(1.0)
    assert rows[1][1] == 540000
    assert all(r[7] == 1 for r in rows)
    conn.close()


def test_append_vector_bytes_are_exact_row_major_float32(paths: GenerationPaths):
    conn = connect_db(paths)
    vectors = _vectors(4, seed=30)
    append_source_segment(
        paths,
        conn,
        source_sha256="c" * 64,
        source_metadata=_meta(),
        samples=_samples(4),
        normalized_vectors=vectors,
    )
    raw = paths.vectors.read_bytes()
    assert len(raw) == 4 * ROW_WIDTH
    decoded = np.frombuffer(raw, dtype="<f4").reshape(4, 768)
    np.testing.assert_allclose(decoded, vectors, rtol=0, atol=0)
    conn.close()


def test_second_source_appends_contiguously(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="d" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=40),
    )
    start, end = append_source_segment(
        paths, conn, source_sha256="e" * 64, source_metadata=_meta(),
        samples=_samples(3), normalized_vectors=_vectors(3, seed=50),
    )
    assert (start, end) == (2, 5)
    assert read_committed_counts(conn) == (5, 5 * ROW_WIDTH)
    conn.close()


# --- validation ------------------------------------------------------------


def test_append_rejects_non_normalized_vectors(paths: GenerationPaths):
    conn = connect_db(paths)
    bad = np.full((2, 768), 0.5, dtype=np.float32)
    with pytest.raises(ValueError, match="NOT_UNIT_NORM"):
        append_source_segment(
            paths, conn, source_sha256="f" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=bad,
        )
    assert read_committed_counts(conn) == (0, 0)
    conn.close()


def test_append_rejects_wrong_shape_and_dtype(paths: GenerationPaths):
    conn = connect_db(paths)
    with pytest.raises(ValueError, match="VECTOR_SHAPE"):
        append_source_segment(
            paths, conn, source_sha256="g" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=np.zeros((2, 10), dtype=np.float32),
        )
    with pytest.raises(ValueError, match="VECTOR_DTYPE"):
        append_source_segment(
            paths, conn, source_sha256="g" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=np.zeros((2, 768), dtype=np.float64),
        )
    with pytest.raises(ValueError, match="VECTOR_SHAPE"):
        append_source_segment(
            paths, conn, source_sha256="g" * 64, source_metadata=_meta(),
            samples=_samples(3), normalized_vectors=_vectors(2, seed=60),
        )
    conn.close()


def test_append_rejects_non_finite_vectors(paths: GenerationPaths):
    conn = connect_db(paths)
    bad = _vectors(2, seed=70)
    bad[0, 0] = np.nan
    with pytest.raises(ValueError, match="NON_FINITE"):
        append_source_segment(
            paths, conn, source_sha256="h" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=bad,
        )
    conn.close()


def test_append_rejects_empty_source(paths: GenerationPaths):
    conn = connect_db(paths)
    with pytest.raises(ValueError, match="NO_SAMPLES"):
        append_source_segment(
            paths, conn, source_sha256="i" * 64, source_metadata=_meta(),
            samples=[], normalized_vectors=np.zeros((0, 768), dtype=np.float32),
        )
    conn.close()


# --- crash tail recovery ---------------------------------------------------


def test_vector_tail_beyond_sqlite_commit_is_truncated_on_writer_resume(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="j" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=80),
    )
    # simulate a crash between vector fsync and the SQLite commit
    with paths.vectors.open("ab") as fh:
        fh.write(b"\x00" * (2 * ROW_WIDTH))
        fh.flush()
    assert paths.vectors.stat().st_size == 4 * ROW_WIDTH
    reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert paths.vectors.stat().st_size == 2 * ROW_WIDTH
    assert read_committed_counts(conn) == (2, 2 * ROW_WIDTH)
    conn.close()


def test_reconcile_is_a_noop_when_lengths_agree(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="k" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=90),
    )
    before = paths.vectors.stat().st_size
    reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert paths.vectors.stat().st_size == before
    conn.close()


def test_vector_file_shorter_than_committed_length_fails_closed(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="l" * 64, source_metadata=_meta(),
        samples=_samples(3), normalized_vectors=_vectors(3, seed=100),
    )
    with paths.vectors.open("r+b") as fh:
        fh.truncate(2 * ROW_WIDTH)
    with pytest.raises(ValueError, match="VECTOR_FILE_SHORTER_THAN_COMMITTED"):
        reconcile_vector_tail(paths, conn, ROW_WIDTH)
    conn.close()


def test_committed_bytes_not_divisible_by_row_width_fails_closed(paths: GenerationPaths):
    conn = connect_db(paths)
    with conn:
        conn.execute(
            "UPDATE generation_state SET committed_vector_bytes=?, committed_row_count=0",
            (ROW_WIDTH - 1,),
        )
    with pytest.raises(ValueError, match="COMMITTED_BYTES_NOT_ROW_ALIGNED"):
        reconcile_vector_tail(paths, conn, ROW_WIDTH)
    conn.close()


def test_reader_memmaps_only_sqlite_committed_prefix(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="m" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=110),
    )
    with paths.vectors.open("ab") as fh:
        fh.write(b"\x00" * ROW_WIDTH)
    import persistent_local_index.storage as storage

    array, close = storage.memmap_committed_prefix(paths, conn, ROW_WIDTH)
    assert array.shape == (2, 768)
    assert paths.vectors.stat().st_size == 3 * ROW_WIDTH, "reader must not mutate the file"
    close()


# --- commit authority / manifest mirror -----------------------------------


def test_sqlite_is_authority_and_manifest_mirror_is_refreshed(paths: GenerationPaths):
    from persistent_local_index.model_space import load_manifest

    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="n" * 64, source_metadata=_meta(),
        samples=_samples(3), normalized_vectors=_vectors(3, seed=120),
    )
    assert load_manifest(paths.manifest)["committed_rows"] == 3
    conn.close()


def test_stale_lower_manifest_mirror_is_repairable_by_next_writer(paths: GenerationPaths):
    from persistent_local_index.model_space import load_manifest

    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="o" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=130),
    )
    # simulate a crash after DB commit but before manifest refresh
    import json

    raw = json.loads(paths.manifest.read_text(encoding="utf-8"))
    raw["committed_rows"] = 0
    paths.vectors  # noqa: B018
    paths.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    assert load_manifest(paths.manifest)["committed_rows"] == 0
    reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert load_manifest(paths.manifest)["committed_rows"] == 2
    conn.close()


def test_manifest_mirror_larger_than_sqlite_fails_closed(paths: GenerationPaths):
    import json

    conn = connect_db(paths)
    raw = json.loads(paths.manifest.read_text(encoding="utf-8"))
    raw["committed_rows"] = 5
    paths.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE"):
        reconcile_vector_tail(paths, conn, ROW_WIDTH)
    conn.close()


def test_db_commit_failure_leaves_uncommitted_tail(paths: GenerationPaths):
    """A failed transaction must not advance authority; the tail is truncated later."""
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="p" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors(1, seed=140),
    )
    before = paths.vectors.stat().st_size
    with paths.vectors.open("ab") as fh:
        fh.write(b"\x00" * ROW_WIDTH)
    assert paths.vectors.stat().st_size == before + ROW_WIDTH
    assert read_committed_counts(conn) == (1, ROW_WIDTH)
    reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert paths.vectors.stat().st_size == before
    conn.close()
