"""TDD Task 2: SQLite commit authority, fixed-width vectors, crash-tail recovery.

Wave B (ROOT L) adds three further TDD sections to this file:

* L2-R4 -- one index root must publish at most ONE generation, even when two
  different-generation writers race (real OS processes).
* L2-R5 -- a late refusal must not rewrite the identity of the generation it
  refuses (read-only preflight of the authoritative SQLite identity).
* L2-R6 -- defense in depth at the storage join site: the joined generation root
  must be exactly one component below ``index_root/generations``.
"""
from __future__ import annotations

import multiprocessing
import hashlib
import os
import queue as queue_module
import sqlite3
import stat
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index.model_space import (
    SemanticSpace,
    build_generation_spec,
    load_manifest,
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


class _ShortWriteHandle:
    """A REAL file handle whose ``write`` silently persists fewer bytes.

    ``append_source_segment`` never inspects ``write``'s return value, so this
    reproduces the confirmed silent-short-append defect with no exception.  With
    ``raise_after=True`` it additionally raises *after* the partial payload has
    reached the stream, which is the "partial write then exception" variant.
    With ``reported_bytes`` set it persists the payload and returns a deliberately
    FALSE byte count, which discriminates a ``stat``-measured check from one that
    trusts ``write``'s return value.
    """

    def __init__(
        self,
        handle,
        limit_bytes: int,
        *,
        raise_after: bool = False,
        reported_bytes: int | None = None,
    ):
        self._handle = handle
        self._limit = limit_bytes
        self._raise_after = raise_after
        self._reported_bytes = reported_bytes

    def write(self, data: bytes) -> int:
        written = self._handle.write(bytes(data)[: self._limit])
        if self._raise_after:
            raise OSError("simulated device write failure")
        if self._reported_bytes is not None:
            return self._reported_bytes
        return written

    def flush(self) -> None:
        self._handle.flush()

    def fileno(self) -> int:
        return self._handle.fileno()

    def __enter__(self) -> "_ShortWriteHandle":
        self._handle.__enter__()
        return self

    def __exit__(self, *exc_info) -> None:
        self._handle.__exit__(*exc_info)

    def __getattr__(self, name: str):
        return getattr(self._handle, name)


def _install_short_write(
    monkeypatch: pytest.MonkeyPatch,
    target: Path,
    limit_bytes: int,
    *,
    raise_after: bool = False,
    reported_bytes: int | None = None,
) -> None:
    """Route only ``target``'s append-mode opens through a short-writing handle."""
    real_open = Path.open

    def patched_open(self, *args, **kwargs):
        handle = real_open(self, *args, **kwargs)
        if Path(self) == target and args and "a" in str(args[0]):
            return _ShortWriteHandle(
                handle,
                limit_bytes,
                raise_after=raise_after,
                reported_bytes=reported_bytes,
            )
        return handle

    monkeypatch.setattr(Path, "open", patched_open)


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


# --- L2-R2: short append must not advance authority ------------------------
#
# Invariant: DB_COMMITTED_VECTOR_BYTES may advance IFF the ACHIEVED physical
# vector file size equals prior_committed_bytes + exact_payload_bytes.  The
# achieved size is measured with ``stat`` AFTER write+flush+fsync and BEFORE the
# authoritative DB/provenance commit; ``write``'s return value is never treated
# as measured authority.


def test_short_append_must_not_advance_commit_authority(
    paths: GenerationPaths, monkeypatch: pytest.MonkeyPatch
):
    """A silent short append must fail closed instead of advancing authority.

    RED before the fix: ``append_source_segment`` derived the future committed
    byte count from the INTENDED payload length, so this call returned normally,
    SQLite authority advanced to ``prior + payload``, the source was recorded
    COMPLETE, and the physical file held only half the payload -- after which the
    reader and the writer-resume path both refuse permanently.
    """
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="q" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors(1, seed=200),
    )
    prior_counts = read_committed_counts(conn)
    prior_physical = paths.vectors.stat().st_size
    assert prior_counts == (1, ROW_WIDTH)
    assert prior_physical == ROW_WIDTH

    # Two intended rows; only one row's worth of bytes reaches the disk.
    _install_short_write(monkeypatch, paths.vectors, ROW_WIDTH)

    with pytest.raises(ValueError, match="VECTOR_APPEND_SHORT_WRITE"):
        append_source_segment(
            paths, conn, source_sha256="r" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=_vectors(2, seed=210),
        )

    # Authority must not advance: neither the byte count nor the row count.
    assert read_committed_counts(conn) == prior_counts
    # The file is restored to the prior committed-byte boundary (no zero-extension).
    assert paths.vectors.stat().st_size == prior_physical
    # The refused source committed no provenance row and no samples.
    assert conn.execute(
        "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?", ("r" * 64,)
    ).fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 1
    assert conn.execute(
        "SELECT COUNT(*) FROM samples WHERE source_sha256=?", ("q" * 64,)
    ).fetchone()[0] == 1
    conn.close()


def test_generation_reopens_and_reconciles_after_refused_short_append(
    paths: GenerationPaths, monkeypatch: pytest.MonkeyPatch
):
    """The next writer must reconcile the PRIOR committed generation cleanly.

    After the refusal the physical file is back at the prior committed boundary,
    so ``reconcile_vector_tail`` is a no-op rather than a truncation, the
    committed prefix still decodes to the original vectors, and a subsequent
    correct append still lands contiguously -- the generation is not wedged.
    """
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="s" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=220),
    )
    committed_rows, committed_bytes = read_committed_counts(conn)
    before = paths.vectors.read_bytes()

    _install_short_write(monkeypatch, paths.vectors, ROW_WIDTH // 2)
    with pytest.raises(ValueError, match="VECTOR_APPEND_SHORT_WRITE"):
        append_source_segment(
            paths, conn, source_sha256="t" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=_vectors(2, seed=230),
        )

    # Reopen/reconcile the prior committed generation: exact no-op, bytes intact.
    assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (committed_rows, committed_bytes)
    assert paths.vectors.read_bytes() == before

    # And the generation still accepts a correct append afterwards.
    monkeypatch.undo()
    start, end = append_source_segment(
        paths, conn, source_sha256="u" * 64, source_metadata=_meta(),
        samples=_samples(3), normalized_vectors=_vectors(3, seed=235),
    )
    assert (start, end) == (committed_rows, committed_rows + 3)
    assert read_committed_counts(conn) == (5, 5 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 5 * ROW_WIDTH
    conn.close()


def test_partial_write_then_exception_does_not_advance_authority(
    paths: GenerationPaths, monkeypatch: pytest.MonkeyPatch
):
    """A partial write followed by an exception must not commit or persist bytes."""
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="v" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=240),
    )
    prior_counts = read_committed_counts(conn)
    prior_physical = paths.vectors.stat().st_size

    _install_short_write(monkeypatch, paths.vectors, ROW_WIDTH, raise_after=True)
    with pytest.raises(OSError, match="simulated device write failure"):
        append_source_segment(
            paths, conn, source_sha256="w" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=_vectors(2, seed=250),
        )

    assert read_committed_counts(conn) == prior_counts
    assert paths.vectors.stat().st_size == prior_physical
    assert conn.execute(
        "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?", ("w" * 64,)
    ).fetchone()[0] == 0

    # The generation remains usable by the next writer.
    monkeypatch.undo()
    start, end = append_source_segment(
        paths, conn, source_sha256="x" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=260),
    )
    assert (start, end) == (prior_counts[0], prior_counts[0] + 2)
    assert read_committed_counts(conn) == (4, 4 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 4 * ROW_WIDTH
    conn.close()


def test_failed_db_commit_after_verified_write_leaves_recoverable_excess_tail(
    paths: GenerationPaths,
):
    """Requirement 7: a physical EXCESS from a failed pre-commit attempt survives.

    The payload is written and fsync'd in full, then the surrounding transaction
    fails (a missing ``codec`` raises ``KeyError`` inside ``with conn:``).  SQLite
    rolls back, the file keeps an uncommitted tail, and the EXISTING
    ``reconcile_vector_tail`` truncation semantics recover it.  The measured-size
    guard must not delete or commit that excess.
    """
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="z" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=280),
    )
    prior_counts = read_committed_counts(conn)

    bad_meta = _meta()
    del bad_meta["codec"]
    with pytest.raises(KeyError, match="codec"):
        append_source_segment(
            paths, conn, source_sha256="1" * 64, source_metadata=bad_meta,
            samples=_samples(3), normalized_vectors=_vectors(3, seed=290),
        )

    assert read_committed_counts(conn) == prior_counts
    assert paths.vectors.stat().st_size == prior_counts[1] + 3 * ROW_WIDTH
    assert conn.execute(
        "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?", ("1" * 64,)
    ).fetchone()[0] == 0

    assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == prior_counts
    assert paths.vectors.stat().st_size == prior_counts[1]
    conn.close()


def test_full_length_write_through_instrumented_handle_still_commits(
    paths: GenerationPaths, monkeypatch: pytest.MonkeyPatch
):
    """POSITIVE CONTROL: a correct full write must still commit and advance authority.

    The instrumented handle writes the whole payload, so the measured-size guard
    must pass and authority must advance exactly to ``rows * ROW_WIDTH``.
    """
    conn = connect_db(paths)
    vectors = _vectors(2, seed=270)
    _install_short_write(monkeypatch, paths.vectors, len(vectors.tobytes(order="C")))

    start, end = append_source_segment(
        paths, conn, source_sha256="y" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=vectors,
    )

    assert (start, end) == (0, 2)
    assert read_committed_counts(conn) == (2, 2 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 2 * ROW_WIDTH
    assert conn.execute(
        "SELECT state, row_start, row_end FROM source_objects WHERE source_sha256=?",
        ("y" * 64,),
    ).fetchone()[0] == "COMPLETE"
    conn.close()


def test_append_authority_follows_stat_not_write_return_value(
    paths: GenerationPaths, monkeypatch: pytest.MonkeyPatch
):
    """Authority must be measured from the file, never from ``write``'s return value.

    The handle persists the FULL payload but lies and reports ``0`` bytes
    written.  Since the achieved physical size is exactly
    ``prior_committed_bytes + exact_payload_bytes``, the commit is legal and must
    succeed.  An implementation that trusted the returned byte count would
    wrongly refuse this write, so this node discriminates the two.
    """
    conn = connect_db(paths)
    vectors = _vectors(2, seed=320)
    payload_len = len(vectors.tobytes(order="C"))
    _install_short_write(
        monkeypatch, paths.vectors, payload_len, reported_bytes=0
    )

    start, end = append_source_segment(
        paths, conn, source_sha256="4" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=vectors,
    )

    assert (start, end) == (0, 2)
    assert read_committed_counts(conn) == (2, 2 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 2 * ROW_WIDTH
    # And the bytes on disk are the real payload, not a fabricated prefix.
    decoded = np.frombuffer(paths.vectors.read_bytes(), dtype="<f4").reshape(2, 768)
    np.testing.assert_allclose(decoded, vectors, rtol=0, atol=0)
    conn.close()


def test_normal_writer_resume_path_is_unaffected(paths: GenerationPaths):
    """POSITIVE CONTROL: reconcile + subsequent append behave exactly as before."""
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="2" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=300),
    )
    assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (2, 2 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 2 * ROW_WIDTH

    start, end = append_source_segment(
        paths, conn, source_sha256="3" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors(1, seed=310),
    )
    assert (start, end) == (2, 3)
    assert read_committed_counts(conn) == (3, 3 * ROW_WIDTH)
    assert paths.vectors.stat().st_size == 3 * ROW_WIDTH
    conn.close()


# ==========================================================================
# L2-R4 -- one index root publishes at most ONE generation
# ==========================================================================
#
# Two writers that target ONE index root with DIFFERENT generation identities
# take DIFFERENT per-generation ``WriterLock``s (indexer.index_inputs locks
# ``generations/<id>/writer.lock``), so that lock cannot serialize them.  The
# reproduction and the invariant below use FRESH REAL OS PROCESSES released from
# a spawn Barrier at the same instant -- no sequential mock can observe this
# race.  RED on the pre-fix tree: both children published a generation under one
# root, i.e. two ``generations/<id>/manifest.json`` files and no typed loser.
#
# The repair is an exclusive ``flock`` on the ``index_root/generations`` DIRECTORY
# INODE, so it creates NO lock artifact anywhere: a published index root contains
# exactly ``generations/`` and ``generations/`` contains only generation
# directories.  The nodes below pin the mechanism, the location-freedom and the
# untouched DEF-4 property.

#: A losing writer must refuse with a TYPED token from this set.
L2R4_TYPED_REFUSALS = (
    "CONCURRENT_WRITER",
    "SEMANTIC_SPACE_MISMATCH:",
    "GENERATION_MISMATCH:",
)

L2R4_CHILD_TIMEOUT_SECONDS = 30.0

_MP = multiprocessing.get_context("spawn")


def _l2r4_race_child(index_root, space, gate, forced_window_seconds, results) -> None:
    """One real-process racer: indexer lock order, then ``open_or_create_generation``.

    The barrier is the release gate that puts every child into the publication
    window at the same instant.  ``forced_window_seconds`` amplifies the window by
    pausing inside the sibling scan (the last step before ``mkdir``), which is the
    deterministic amplifier the RED capture uses.
    """
    import persistent_local_index.storage as storage

    outcome = {
        "generation_id": None,
        "status": "SETUP_ERROR",
        "token": None,
        "seconds": None,
    }
    try:
        spec = build_generation_spec(space)
        outcome["generation_id"] = spec.generation_id
        if forced_window_seconds:
            original = storage._reject_sibling_generation_with_other_space

            def delayed(generations_dir, live_spec):
                time.sleep(forced_window_seconds)
                return original(generations_dir, live_spec)

            storage._reject_sibling_generation_with_other_space = delayed
        root = Path(index_root)
        lock_path = generation_paths(root / "generations" / spec.generation_id).lock
    except BaseException as exc:  # pragma: no cover - setup failure is a test bug
        outcome["token"] = f"{type(exc).__name__}:{exc}"
        results.put(outcome)
        return

    try:
        gate.wait(timeout=20)
    except BaseException as exc:
        outcome["status"] = "GATE_ERROR"
        outcome["token"] = f"{type(exc).__name__}:{exc}"
        results.put(outcome)
        return

    started = time.monotonic()
    try:
        with WriterLock(lock_path):
            storage.open_or_create_generation(root, spec)
        outcome["status"] = "OK"
    except BaseException as exc:
        outcome["status"] = "REFUSED"
        outcome["token"] = f"{type(exc).__name__}:{exc}"
    outcome["seconds"] = time.monotonic() - started
    results.put(outcome)


def _l2r4_race(index_root: Path, spaces, *, forced_window_seconds: float = 0.0):
    """Release ``len(spaces)`` real processes at once; return their outcomes."""
    gate = _MP.Barrier(len(spaces))
    results_queue = _MP.Queue()
    processes = [
        _MP.Process(
            target=_l2r4_race_child,
            args=(str(index_root), space, gate, forced_window_seconds, results_queue),
        )
        for space in spaces
    ]
    for process in processes:
        process.start()

    collected: list[dict] = []
    deadline = time.monotonic() + L2R4_CHILD_TIMEOUT_SECONDS
    while len(collected) < len(processes) and time.monotonic() < deadline:
        try:
            collected.append(results_queue.get(timeout=0.25))
        except queue_module.Empty:
            continue

    for process in processes:
        process.join(timeout=5)
    hung = [process.pid for process in processes if process.is_alive()]
    for process in processes:
        if process.is_alive():
            process.terminate()
            process.join(timeout=5)
        if process.is_alive():
            process.kill()
            process.join(timeout=5)

    # Drain whatever the (possibly killed) children managed to put.
    while len(collected) < len(processes):
        try:
            collected.append(results_queue.get_nowait())
        except queue_module.Empty:
            break
    results_queue.close()
    return collected, hung, [process.exitcode for process in processes]


def _assert_single_publication(
    index_root: Path, spaces, label: str, collected, hung, exitcodes
) -> None:
    """The R4 invariant, asserted identically for every iteration."""
    assert hung == [], f"{label}: writer process(es) still alive at the deadline (deadlock)"
    assert len(collected) == len(spaces), (
        f"{label}: expected one outcome per writer, got {collected!r} exitcodes={exitcodes}"
    )
    for outcome in collected:
        assert outcome["status"] in ("OK", "REFUSED"), f"{label}: {outcome!r}"

    winners = [outcome for outcome in collected if outcome["status"] == "OK"]
    losers = [outcome for outcome in collected if outcome["status"] == "REFUSED"]
    assert len(winners) == 1, f"{label}: expected exactly one winner, got {collected!r}"
    assert len(losers) == len(spaces) - 1, f"{label}: {collected!r}"
    for loser in losers:
        assert any(token in (loser["token"] or "") for token in L2R4_TYPED_REFUSALS), (
            f"{label}: losing writer refused with a non-typed token {loser['token']!r}"
        )

    generations_dir = index_root / "generations"
    entries = sorted(entry.name for entry in generations_dir.iterdir())
    winner_id = winners[0]["generation_id"]
    assert winner_id in entries, f"{label}: winner {winner_id} has no generation directory"
    # A losing writer may leave ONLY the generation ``writer.lock`` that the
    # generation-specific WriterLock created before ``open_or_create_generation``
    # was ever entered (the accepted legacy DEF-4 baseline).  Nothing usable.
    for entry in entries:
        if entry == winner_id:
            continue
        leftover = _tree_snapshot(generations_dir / entry)
        assert leftover <= {"writer.lock"}, (
            f"{label}: non-winning generation {entry} left usable state {leftover!r}"
        )
    manifests = sorted(generations_dir.glob("*/manifest.json"))
    assert [path.parent.name for path in manifests] == [winner_id], (
        f"{label}: expected exactly one published manifest, found {manifests}"
    )

    # The losing identity leaves NO usable second generation: no manifest.json,
    # index.sqlite (+ WAL/SHM), vectors.f32, thumbs/, staging/ and no
    # generation_state row for it.
    for loser in losers:
        for artifact in ("manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging"):
            assert not (generations_dir / loser["generation_id"] / artifact).exists(), (
                f"{label}: losing writer left {artifact} for {loser['generation_id']}"
            )
        assert not (generations_dir / loser["generation_id"] / "index.sqlite-wal").exists()
        assert not (generations_dir / loser["generation_id"] / "index.sqlite-shm").exists()

    winner_root = generations_dir / winner_id
    for artifact in ("manifest.json", "index.sqlite", "vectors.f32", "thumbs", "staging"):
        assert (winner_root / artifact).exists(), f"{label}: winner lacks {artifact}"

    connection = sqlite3.connect(str(winner_root / "index.sqlite"))
    try:
        rows = connection.execute("SELECT generation_id FROM generation_state").fetchall()
    finally:
        connection.close()
    assert rows == [(winner_id,)], f"{label}: winner persisted {rows!r}"


def test_l2r4_natural_race_publishes_exactly_one_generation_per_root(tmp_path: Path):
    """12 x 2-writer and 4 x 4-writer natural races against ONE index root each."""
    for iteration in range(12):
        index_root = tmp_path / f"natural-two-{iteration}" / "idx"
        spaces = [replace(_space(), processor_digest=f"proc-{n}") for n in range(2)]
        collected, hung, exitcodes = _l2r4_race(index_root, spaces)
        _assert_single_publication(
            index_root, spaces, f"natural 2-writer #{iteration}", collected, hung, exitcodes
        )

    for iteration in range(4):
        index_root = tmp_path / f"natural-four-{iteration}" / "idx"
        spaces = [replace(_space(), processor_digest=f"proc-{n}") for n in range(4)]
        collected, hung, exitcodes = _l2r4_race(index_root, spaces)
        _assert_single_publication(
            index_root, spaces, f"natural 4-writer #{iteration}", collected, hung, exitcodes
        )


def test_l2r4_forced_sibling_scan_window_publishes_exactly_one_generation(tmp_path: Path):
    """4 forced-window races: each child pauses ~0.75 s inside the sibling scan.

    This is the amplifier that reproduced the defect deterministically (RED: both
    writers passed the sibling scan, so both published and generations/ held two
    manifests).  Post-fix the last writer that wins the root publication lock
    publishes and the other is refused by the sibling scan it now observes.
    """
    for iteration in range(4):
        index_root = tmp_path / f"forced-{iteration}" / "idx"
        spaces = [replace(_space(), processor_digest=f"proc-{n}") for n in range(2)]
        collected, hung, exitcodes = _l2r4_race(
            index_root, spaces, forced_window_seconds=0.75
        )
        _assert_single_publication(
            index_root, spaces, f"forced-window #{iteration}", collected, hung, exitcodes
        )


def test_l2r4_publication_lock_creates_no_artifact_anywhere(tmp_path: Path):
    """The publication lock must leave NO artifact: no lock file, anywhere.

    The lock is the ``index_root/generations`` directory inode itself, so a
    published index root contains exactly ``generations/`` and ``generations/``
    contains only generation directories.  This is what keeps every existing
    enumeration (operator tooling and the falsification suite) valid without
    change.
    """
    index_root = tmp_path / "idx"
    paths = open_or_create_generation(index_root, _spec())

    assert sorted(entry.name for entry in index_root.iterdir()) == ["generations"]
    assert sorted(entry.name for entry in (index_root / "generations").iterdir()) == [
        paths.root.name
    ]
    # The ONLY lock-like file in the whole index root is the pre-existing
    # per-generation writer.lock; no publication-lock artifact exists.
    lock_like = sorted(
        str(path.relative_to(index_root)) for path in index_root.rglob("*lock*")
    )
    assert lock_like == [f"generations/{paths.root.name}/writer.lock"], lock_like
    assert [path for path in index_root.rglob(".root.lock")] == []


def test_l2r4_bounded_root_lock_wait_fails_closed_with_typed_token(tmp_path: Path):
    """A pathologically held root lock refuses with ROOT_LOCK_TIMEOUT, never hangs."""
    import fcntl

    import persistent_local_index.storage as storage

    index_root = tmp_path / "idx"
    generations_dir = index_root / "generations"
    generations_dir.mkdir(parents=True)
    held = os.open(str(generations_dir), os.O_RDONLY)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="ROOT_LOCK_TIMEOUT"):
            with storage._RootPublicationLock(generations_dir, timeout_seconds=0.2):
                pass  # pragma: no cover - must not be reachable
    finally:
        fcntl.flock(held, fcntl.LOCK_UN)
        os.close(held)

    # POSITIVE CONTROL: once released the same bounded acquisition succeeds.
    with storage._RootPublicationLock(generations_dir, timeout_seconds=0.2):
        pass


def test_l2r4_publication_is_serialized_by_the_generations_directory_inode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """END-TO-END proof of the mechanism: the lock IS the directory inode.

    An external holder flocks ``index_root/generations`` with a plain
    ``os.open`` + ``flock`` (no storage helper), and ``open_or_create_generation``
    must then fail closed.  A file-based lock would NOT conflict with this holder,
    so the node discriminates the directory-inode mechanism from the previous
    ``.root.lock`` design.
    """
    import fcntl
    import functools

    import persistent_local_index.storage as storage

    index_root = tmp_path / "idx"
    generations_dir = index_root / "generations"
    generations_dir.mkdir(parents=True)
    monkeypatch.setattr(
        storage,
        "_RootPublicationLock",
        functools.partial(storage._RootPublicationLock, timeout_seconds=0.2),
    )

    held = os.open(str(generations_dir), os.O_RDONLY)
    try:
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(RuntimeError, match="ROOT_LOCK_TIMEOUT"):
            open_or_create_generation(index_root, _spec())
    finally:
        fcntl.flock(held, fcntl.LOCK_UN)
        os.close(held)

    assert not (index_root / "generations" / _spec().generation_id / "manifest.json").exists()

    # POSITIVE CONTROL: the same open publishes once the external holder releases.
    paths = open_or_create_generation(index_root, _spec())
    assert paths.manifest.is_file()


def test_l2r4_def4_generation_lock_refusal_creates_nothing_and_no_generations_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """DEF-4 PRESERVED and RE-PINNED for the directory-inode lock.

    ``indexer.index_inputs`` takes the generation-specific ``WriterLock`` BEFORE
    calling ``open_or_create_generation``, so a writer refused there never enters
    the root publication window -- and that window (its ``mkdir`` included) is the
    only place this code path could newly create ``index_root/generations``.  The
    tree diff across the refusal is EXACTLY empty and the root lock is provably
    never entered, which is exactly the claim "no generations/ and no artifact
    created by the refused writer".
    """
    import persistent_local_index.storage as storage

    index_root = tmp_path / "idx"
    spec = _spec()
    lock_path = generation_paths(index_root / "generations" / spec.generation_id).lock

    entered: list[bool] = []
    real_enter = storage._RootPublicationLock.__enter__

    def spy(self):
        entered.append(True)
        return real_enter(self)

    monkeypatch.setattr(storage._RootPublicationLock, "__enter__", spy)

    with WriterLock(lock_path):
        before = _tree_snapshot(tmp_path)
        with pytest.raises(RuntimeError, match="CONCURRENT_WRITER"):
            # Exactly the indexer order: generation WriterLock, then open.
            with WriterLock(lock_path):
                open_or_create_generation(index_root, spec)
        after = _tree_snapshot(tmp_path)

    assert entered == [], (
        "a generation-lock refusal reached the root publication window, which is "
        "where index_root/generations would be created"
    )
    assert after == before, f"refused writer mutated the tree: {after - before}"
    assert not (index_root / "generations" / spec.generation_id / "manifest.json").exists()

    # POSITIVE CONTROL: the spy does observe a real publication.
    paths = open_or_create_generation(index_root, spec)
    assert paths.manifest.is_file()
    assert entered == [True], "the spy must observe the root lock on a real publication"


# ==========================================================================
# L2-R5 -- a late refusal preserves the last recoverable committed generation
# ==========================================================================
#
# ``generation_state`` in SQLite is authoritative for generation identity;
# ``manifest.json`` is only its replaceable mirror.  When the manifest is missing
# while the database still pins an identity, the pre-fix code wrote
# identity-bearing manifest content FIRST and only then let
# ``_ensure_generation_state`` refuse -- so the refusal rewrote (or silently
# desynchronized) the identity of the generation it rejected, bricking it.


def _l2r5_seed_generation(tmp_path: Path, *, rows: int = 3):
    """A valid committed generation with real data, then its manifest removed."""
    index_root = tmp_path / "idx"
    spec = _spec()
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="5" * 64, source_metadata=_meta(),
        samples=_samples(rows), normalized_vectors=_vectors(rows, seed=400),
    )
    counts = read_committed_counts(conn)
    conn.close()
    # MISSING manifest, authoritative SQLite identity intact.
    paths.manifest.unlink()
    assert not paths.manifest.exists()
    return index_root, spec, paths, counts


def _db_logical_digest(paths: GenerationPaths) -> str:
    """Digest of the database's logical schema+data (authority, not file bytes)."""
    conn = connect_db(paths)
    try:
        payload = "\n".join(conn.iterdump())
    finally:
        conn.close()
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def test_l2r5_incompatible_space_identity_is_refused_before_any_manifest_rewrite(
    tmp_path: Path,
):
    """RED: the refusal rewrote manifest identity, then bricked the generation.

    The requested spec keeps the SAME ``generation_id`` (hence the same
    directory) but pins a different semantic space -- a shape that is still legal
    after the L2-R6 ``GenerationSpec`` path-component validation.
    """
    index_root, spec, paths, counts = _l2r5_seed_generation(tmp_path)
    incompatible = replace(
        spec,
        space_id="0" * 64,
        space=replace(_space(), processor_digest="proc-incompatible"),
    )
    assert incompatible.generation_id == spec.generation_id
    assert incompatible.space_id != spec.space_id

    authority_before = _db_logical_digest(paths)
    files_before = _tree_snapshot(paths.root)
    vectors_before = paths.vectors.read_bytes()

    with pytest.raises(ValueError, match="GENERATION_MISMATCH:space_id"):
        open_or_create_generation(index_root, incompatible)

    # Documented narrow side effect: reading a WAL-mode database lets SQLite
    # create its -wal/-shm sidecars.  Nothing identity- or data-bearing appears.
    added = _tree_snapshot(paths.root) - files_before
    assert added <= {"index.sqlite-wal", "index.sqlite-shm"}, (
        f"refused incompatible request added {added!r}"
    )
    assert not paths.manifest.exists(), (
        "the refused incompatible request rewrote identity-bearing manifest content"
    )
    assert paths.vectors.read_bytes() == vectors_before
    assert _db_logical_digest(paths) == authority_before, (
        "the refused incompatible request rewrote SQLite identity/data authority"
    )

    conn = connect_db(paths)
    try:
        row = conn.execute(
            "SELECT generation_id, space_id FROM generation_state WHERE singleton=1"
        ).fetchone()
        assert tuple(row) == (spec.generation_id, spec.space_id)
        assert read_committed_counts(conn) == counts
    finally:
        conn.close()

    # The original valid identity must still reopen and republish its own mirror.
    reopened = open_or_create_generation(index_root, spec)
    assert reopened.manifest.is_file()
    manifest = load_manifest(reopened.manifest)
    assert manifest["generation_id"] == spec.generation_id
    assert manifest["space_id"] == spec.space_id
    # The republished mirror may lag SQLite (it is informational and repaired on
    # writer resume) but must never be AHEAD of the authoritative commit.
    assert manifest["committed_rows"] <= counts[0]
    conn = connect_db(reopened)
    try:
        assert read_committed_counts(conn) == counts
        assert reconcile_vector_tail(reopened, conn, ROW_WIDTH) == counts
    finally:
        conn.close()
    assert load_manifest(reopened.manifest)["committed_rows"] == counts[0]


def test_l2r5_incompatible_sampling_identity_is_refused_not_silently_split(
    tmp_path: Path,
):
    """RED: a sampling-policy change was accepted, splitting manifest from SQLite.

    ``_ensure_generation_state`` only compares ``generation_id``/``space_id``, so
    the pre-fix code published a manifest pinning ``sampling_interval_seconds=9.0``
    while the authoritative row still said 4.5 -- no refusal at all, just a
    permanently inconsistent identity.
    """
    index_root, spec, paths, _counts = _l2r5_seed_generation(tmp_path, rows=1)
    incompatible = replace(spec, sampling_interval_seconds=9.0)
    assert incompatible.generation_id == spec.generation_id

    files_before = _tree_snapshot(paths.root)

    with pytest.raises(ValueError, match="GENERATION_MISMATCH:sampling_interval_seconds"):
        open_or_create_generation(index_root, incompatible)

    assert _tree_snapshot(paths.root) - files_before <= {
        "index.sqlite-wal",
        "index.sqlite-shm",
    }
    assert not paths.manifest.exists(), "identity was rewritten before the refusal"
    conn = connect_db(paths)
    try:
        row = conn.execute(
            "SELECT sampling_interval_seconds FROM generation_state WHERE singleton=1"
        ).fetchone()
        assert row[0] == spec.sampling_interval_seconds
    finally:
        conn.close()

    # POSITIVE CONTROL: the original valid identity still opens and indexes.
    paths_again = open_or_create_generation(index_root, spec)
    assert load_manifest(paths_again.manifest)["sampling_interval_seconds"] == 4.5


def test_l2r5_crashed_root_lock_holder_does_not_block_the_next_open(tmp_path: Path):
    """flock is released by process death: no stale-holder can wedge the root."""
    index_root = tmp_path / "idx"
    ready = _MP.Queue()
    holder = _MP.Process(
        target=_l2r5_hold_root_lock, args=(str(index_root), ready)
    )
    holder.start()
    try:
        assert ready.get(timeout=20) == "HELD"
        # The holder locks the generations DIRECTORY; holding it creates the
        # directory (which any real open creates anyway) and no lock artifact.
        assert (index_root / "generations").is_dir()
        assert [path for path in index_root.rglob("*lock*")] == []
    finally:
        holder.kill()
        holder.join(timeout=10)
    assert holder.is_alive() is False

    started = time.monotonic()
    paths = open_or_create_generation(index_root, _spec())
    elapsed = time.monotonic() - started
    assert paths.manifest.is_file()
    assert elapsed < 5.0, f"crashed holder delayed the next open by {elapsed:.3f}s"


def _l2r5_hold_root_lock(index_root, ready) -> None:
    import persistent_local_index.storage as storage

    generations_dir = Path(index_root) / "generations"
    with storage._RootPublicationLock(generations_dir):
        ready.put("HELD")
        time.sleep(60)


# ==========================================================================
# L2-R6 -- defense in depth at the storage join site
# ==========================================================================


def _tree_snapshot(root: Path) -> set[str]:
    root = Path(root)
    if not root.exists():
        return set()
    return {str(path.relative_to(root)) for path in root.rglob("*")}


def _l2r6_duck_typed_spec(generation_id: str):
    """A spec object that never ran ``GenerationSpec.__post_init__``.

    Deliberately duck-typed so the node proves the JOIN-SITE guard refuses an
    escaping join on its own, without help from model_space validation.
    """
    base = _spec()
    return SimpleNamespace(
        schema_version=base.schema_version,
        generation_id=generation_id,
        space=base.space,
        space_id=base.space_id,
        sampling_policy_id=base.sampling_policy_id,
        sampling_policy_version=base.sampling_policy_version,
        sampling_interval_seconds=base.sampling_interval_seconds,
        selected_stream_policy=base.selected_stream_policy,
    )


@pytest.mark.parametrize(
    "escape_id",
    ["..", ".", "", "../escapee", "sub/child", "a/../b", "/absolute/escapee"],
)
def test_l2r6_escaping_join_is_refused_at_the_join_site(tmp_path: Path, escape_id: str):
    index_root = tmp_path / "index"
    before = _tree_snapshot(tmp_path)

    # The refusal token is the shared validator's (``GENERATION_ID_*``) for a form
    # that validator already rejects -- the join site now DELEGATES to it instead
    # of re-deriving its own verdict (FL2-D2), so "one verdict per form" is the
    # point.  ``GENERATION_ROOT_ESCAPES_GENERATIONS_DIR`` remains for the
    # path-level escape the string rules alone would miss.
    with pytest.raises(
        ValueError, match="GENERATION_ID_|GENERATION_ROOT_ESCAPES_GENERATIONS_DIR"
    ):
        open_or_create_generation(index_root, _l2r6_duck_typed_spec(escape_id))

    assert _tree_snapshot(tmp_path) == before, "an escaping join created artifacts"
    assert not index_root.exists(), "the join-site guard must run before any mkdir"


# FL2-D2 (portability): the join site used to check ONLY ``.``/``..`` plus parent
# equality with a platform-flavoured ``PurePath`` and ``resolve()``.  On POSIX the
# forms below are literal filenames (so no escape is observable on this host), but
# on Windows they are separators, drives or absolute roots -- so the
# defense-in-depth layer would NOT have confined while
# ``model_space.validate_generation_id`` DOES refuse them.  The guard now delegates
# to that same shared validator, and these nodes pin the agreement.
_FL2D2_PORTABLE_ESCAPE_IDS = [
    "a\\b",              # backslash: separator on Windows, literal name on POSIX
    "\\\\server\\share",  # UNC share
    "\\\\?\\C:\\escape",  # extended-length absolute root
    "C:\\escape",        # drive-absolute backslash
    "C:x",               # drive-RELATIVE (not absolute, but still not a component)
    "a\\",               # trailing separator
    "\\",                # lone backslash
    "a/",                # trailing forward slash (canonicalised by Path, refused here)
    "/",                 # lone forward slash
]


@pytest.mark.parametrize("escape_id", _FL2D2_PORTABLE_ESCAPE_IDS)
def test_fl2d2_join_site_rejects_the_portable_separator_set(tmp_path: Path, escape_id: str):
    """Every portable escape form is refused by the join site with NO artifact.

    None of these may create anything, and the refusal must be a typed
    ``ValueError`` -- not an incidental OSError from a filesystem call that
    happened to fail after a directory was already made.
    """
    index_root = tmp_path / "index"
    before = _tree_snapshot(tmp_path)

    with pytest.raises(ValueError, match="GENERATION_ID_|GENERATION_ROOT_ESCAPES"):
        open_or_create_generation(index_root, _l2r6_duck_typed_spec(escape_id))

    assert _tree_snapshot(tmp_path) == before, (
        f"portable escape form {escape_id!r} created artifacts"
    )
    assert not index_root.exists(), "the guard must run before any mkdir"


@pytest.mark.parametrize("escape_id", _FL2D2_PORTABLE_ESCAPE_IDS)
def test_fl2d2_join_site_agrees_with_the_shared_validator(tmp_path: Path, escape_id: str):
    """NON-DRIFT PIN: join-site verdict == shared-validator verdict, per form.

    This is the assertion that stops the two layers diverging: whatever the
    shared pure validator decides, the storage join site must decide the same.
    """
    from persistent_local_index.model_space import validate_joined_generation_root

    generations_dir = tmp_path / "idx" / "generations"
    try:
        validate_joined_generation_root(generations_dir, escape_id)
        validator_verdict = "ACCEPTED"
    except ValueError as exc:
        validator_verdict = f"REFUSED:{exc}"

    try:
        open_or_create_generation(tmp_path / "idx", _l2r6_duck_typed_spec(escape_id))
        join_site_verdict = "ACCEPTED"
    except ValueError as exc:
        join_site_verdict = f"REFUSED:{exc}"

    assert validator_verdict == join_site_verdict, (
        f"layer divergence for {escape_id!r}: validator={validator_verdict!r} "
        f"join_site={join_site_verdict!r}"
    )
    assert join_site_verdict.startswith("REFUSED")


def test_fl2d2_join_site_still_accepts_a_literal_backslash_free_component(tmp_path: Path):
    """POSITIVE CONTROL: the portable rule still admits real single components.

    One index root per id, because a second generation in one root is refused by
    design (L2-R4).
    """
    from persistent_local_index.model_space import validate_joined_generation_root

    for legitimate in ("duck-typed-1", "a.b", "...", "~", "C", "%2e%2e%2f"):
        index_root = tmp_path / f"idx-{legitimate.replace('.', '_')}"
        generations_dir = index_root / "generations"
        assert validate_joined_generation_root(generations_dir, legitimate) == (
            generations_dir / legitimate
        )
        paths = open_or_create_generation(index_root, _l2r6_duck_typed_spec(legitimate))
        assert paths.root == generations_dir / legitimate
        assert paths.manifest.is_file()


def test_l2r6_confined_single_component_duck_typed_id_is_still_accepted(tmp_path: Path):
    """POSITIVE CONTROL: the guard rejects escapes, not duck-typed specs."""
    index_root = tmp_path / "index"
    paths = open_or_create_generation(index_root, _l2r6_duck_typed_spec("duck-typed-1"))
    assert paths.root == index_root / "generations" / "duck-typed-1"
    assert paths.manifest.is_file()
    assert load_manifest(paths.manifest)["generation_id"] == "duck-typed-1"


# ==========================================================================
# L2-R6b -- FILESYSTEM INDIRECTION confinement at the storage join site
# ==========================================================================
#
# The lexical rules above cannot see an ALREADY-EXISTING symlink.  Before the
# fix ``open_or_create_generation`` joined the id lexically and then created the
# generation tree THROUGH the symlink: ``mkdir(exist_ok=True)`` accepts a
# directory symlink and ``os.open(..., O_CREAT)`` follows it, so
# ``writer.lock``/``manifest.json``/``index.sqlite``/``vectors.f32``/``thumbs``/
# ``staging`` landed in the EXTERNAL target.
#
# Both join sites now share ONE filesystem-aware decision primitive; these nodes
# prove ``open_or_create_generation`` re-asserts it INDEPENDENTLY (never via the
# indexer) before any identity-bearing write.


def _l2r6b_snapshot(root: Path) -> dict[str, str]:
    """Type-and-content fingerprint of a subtree (byte/tree equality proof)."""
    root = Path(root)
    if not os.path.lexists(str(root)):
        return {"<absent>": "absent"}
    snapshot: dict[str, str] = {}
    if os.path.islink(str(root)):
        snapshot["."] = f"symlink->{os.readlink(str(root))}"
    for directory, subdirectories, filenames in os.walk(root, followlinks=False):
        directory_path = Path(directory)
        subdirectories.sort()
        for name in sorted(subdirectories):
            child = directory_path / name
            relative = str(child.relative_to(root))
            if os.path.islink(str(child)):
                snapshot[relative] = f"symlink->{os.readlink(str(child))}"
            else:
                snapshot[relative] = "dir"
        for name in sorted(filenames):
            child = directory_path / name
            relative = str(child.relative_to(root))
            if os.path.islink(str(child)):
                snapshot[relative] = f"symlink->{os.readlink(str(child))}"
            else:
                snapshot[relative] = f"file:{hashlib.sha256(child.read_bytes()).hexdigest()}"
    return snapshot


def test_l2r6b_open_child_symlink_escape_is_refused_independently(tmp_path: Path):
    """CASE B: ``open_or_create_generation`` refuses a child symlink to outside.

    RED before the fix: ``index.sqlite``, ``manifest.json``, ``staging``,
    ``thumbs``, ``vectors.f32`` and ``writer.lock`` were created in the EXTERNAL
    directory.  The refusal must be raised by storage's OWN guard, before any
    ``mkdir``, on a spec that already passed ``GenerationSpec.__post_init__``.
    """
    index_root = tmp_path / "index"
    (index_root / "generations").mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()

    spec = _spec()
    child = index_root / "generations" / spec.generation_id
    os.symlink(str(external), str(child))

    before_external = _l2r6b_snapshot(external)
    before_managed = _l2r6b_snapshot(index_root)

    with pytest.raises(
        ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"
    ) as refusal:
        open_or_create_generation(index_root, spec)

    after_external = _l2r6b_snapshot(external)
    escaped = sorted(set(after_external) - set(before_external))
    assert not escaped, (
        "open_or_create_generation wrote externally: "
        f"{escaped} (refusal was {refusal.value!r})"
    )
    assert after_external == before_external, "the external target was mutated"
    for forbidden in ("writer.lock", "manifest.json", "index.sqlite", "vectors.f32",
                      "thumbs", "staging"):
        assert not os.path.lexists(str(external / forbidden)), forbidden
    assert _l2r6b_snapshot(index_root) == before_managed
    assert child.is_symlink(), "the pre-existing symlink must not be unlinked"


def test_l2r6b_open_dangling_child_symlink_is_refused(tmp_path: Path):
    """A DANGLING child symlink (``lexists`` true, target absent) is refused."""
    index_root = tmp_path / "index"
    (index_root / "generations").mkdir(parents=True)
    spec = _spec()
    absent_target = tmp_path / "never-created"
    child = index_root / "generations" / spec.generation_id
    os.symlink(str(absent_target), str(child))
    assert os.path.lexists(str(child)) and not child.exists()

    before_managed = _l2r6b_snapshot(index_root)
    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        open_or_create_generation(index_root, spec)

    assert not os.path.lexists(str(absent_target)), "the dangling target was created"
    assert _l2r6b_snapshot(index_root) == before_managed
    assert child.is_symlink(), "the dangling symlink must not be unlinked"


def test_l2r6b_open_generations_dir_symlink_escape_is_refused(tmp_path: Path):
    """CASE C: a managed ``generations`` DIRECTORY symlink is refused.

    RED before the fix: ``external/<id>/`` plus its manifest, database, vectors,
    thumbs, staging and ``writer.lock`` were all created through the symlinked
    managed directory.
    """
    index_root = tmp_path / "index"
    index_root.mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()

    spec = _spec()
    os.symlink(str(external), str(index_root / "generations"))
    link_target = os.readlink(str(index_root / "generations"))

    before_external = _l2r6b_snapshot(external)
    before_managed = _l2r6b_snapshot(index_root)

    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        open_or_create_generation(index_root, spec)

    after_external = _l2r6b_snapshot(external)
    escaped = sorted(set(after_external) - set(before_external))
    assert not escaped, f"a whole generation tree was created externally: {escaped}"
    assert after_external == before_external
    # Combined fingerprint of BOTH trees: ``os.walk(followlinks=False)`` cannot see
    # into the symlinked managed directory, so this is what makes a generation tree
    # created THROUGH ``generations`` an observable refusal failure.
    assert _l2r6b_snapshot(index_root) | after_external == before_managed | before_external
    assert (index_root / "generations").is_symlink()
    assert os.readlink(str(index_root / "generations")) == link_target


def test_l2r6b_open_sibling_alias_is_refused_not_adopted(tmp_path: Path):
    """CASE D: a child symlink to a real sibling is refused, not adopted."""
    index_root = tmp_path / "index"
    (index_root / "generations").mkdir(parents=True)

    sibling_spec = build_generation_spec(
        replace(_space(), model_identity="sibling-model")
    )
    selected_spec = _spec()
    assert sibling_spec.generation_id != selected_spec.generation_id

    sibling_paths = open_or_create_generation(index_root, sibling_spec)
    assert sibling_paths.root.is_dir() and not sibling_paths.root.is_symlink()

    selected_child = index_root / "generations" / selected_spec.generation_id
    os.symlink(str(sibling_paths.root), str(selected_child))

    before_sibling = _l2r6b_snapshot(sibling_paths.root)
    conn = connect_db(sibling_paths)
    try:
        identity_before = tuple(
            conn.execute("SELECT * FROM generation_state WHERE singleton=1").fetchone()
        )
    finally:
        conn.close()

    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        open_or_create_generation(index_root, selected_spec)

    assert _l2r6b_snapshot(sibling_paths.root) == before_sibling, (
        "the refused alias mutated the sibling generation"
    )
    conn = connect_db(sibling_paths)
    try:
        identity_after = tuple(
            conn.execute("SELECT * FROM generation_state WHERE singleton=1").fetchone()
        )
    finally:
        conn.close()
    assert identity_after == identity_before, "the sibling identity was adopted/rewritten"
    assert identity_after[1] == sibling_spec.generation_id
    assert selected_child.is_symlink(), "the alias symlink must not be unlinked"
    assert not stat.S_ISDIR(
        os.lstat(str(selected_child)).st_mode
    ), "the alias is not a real (non-symlink) generation directory"


def test_l2r6b_open_honest_real_directory_initializes_and_resumes(tmp_path: Path):
    """CASE E: absent child with an honest derived id, then honest real resume."""
    index_root = tmp_path / "index"
    generations_dir = index_root / "generations"
    assert not os.path.lexists(str(generations_dir))

    spec = _spec()
    first = open_or_create_generation(index_root, spec)
    assert first.root == generations_dir / spec.generation_id
    assert first.root.is_dir() and not first.root.is_symlink()
    assert first.manifest.is_file() and first.database.is_file()

    second = open_or_create_generation(index_root, spec)
    assert second.root == first.root
    assert second.manifest.is_file()
    assert load_manifest(second.manifest)["generation_id"] == spec.generation_id



# ---------------------------------------------------------------------------
# FL2R6B-D1 (ROOT L): rule 3 -- fixed managed DESCENDANTS of a REAL child dir.
#
# Both L2-R6b storage nodes above prove the join SITE refuses a redirected
# ``generations`` directory or a redirected ``generations/<id>`` child.  They do
# not prove anything about a REAL child directory that CONTAINS a pre-existing
# symlink at one of the fixed managed descendant names; that residual redirected
# ``writer.lock``, ``vectors.f32``, ``index.sqlite`` and the thumbnail tree
# outside ``index_root`` (chronological RED: ``external/escaped.lock``,
# ``external/escaped.f32`` and a 40960-byte ``external/escaped.sqlite``).
# ---------------------------------------------------------------------------

#: Test-side mirror of the production descendant-name tuple; the pin node
#: immediately below prevents silent coverage loss in THIS layer.
_FL2R6BD1_DESCENDANT_NAMES = (
    "manifest.json",
    "index.sqlite",
    "vectors.f32",
    "writer.lock",
    "thumbs",
    "staging",
    # SQLite's own sidecars for the generation database, created by an ordinary
    # open under `PRAGMA journal_mode=WAL`; guarded by the same rule.
    "index.sqlite-wal",
    "index.sqlite-shm",
    "index.sqlite-journal",
)


def test_fl2r6bd1_descendant_names_mirror_the_generation_layout():
    """COVERAGE GUARD: the names exercised here are the real managed names."""
    import dataclasses

    from persistent_local_index.model_space import (
        GENERATION_DESCENDANT_ENTRY_NAMES,
    )

    layout = generation_paths(Path("/fl2r6bd1-layout-probe"))
    actual = {
        getattr(layout, field.name).name
        for field in dataclasses.fields(layout)
        if field.name != "root"
    }
    # COVERAGE, not equality: a plain `== actual` was self-referential and could
    # not fail when the real created set grew beyond the layout, which is how the
    # SQLite sidecars went unguarded.  The rule must COVER the layout AND carry the
    # sidecars explicitly.
    assert not (actual - set(GENERATION_DESCENDANT_ENTRY_NAMES)), (
        "the rule's descendant names do not cover the real generation layout: "
        f"uncovered={sorted(actual - set(GENERATION_DESCENDANT_ENTRY_NAMES))}"
    )
    assert {
        "index.sqlite-wal",
        "index.sqlite-shm",
        "index.sqlite-journal",
    } <= set(GENERATION_DESCENDANT_ENTRY_NAMES), (
        "the rule must also guard SQLite's own sidecars for the generation database"
    )
    assert tuple(sorted(_FL2R6BD1_DESCENDANT_NAMES)) == tuple(
        sorted(GENERATION_DESCENDANT_ENTRY_NAMES)
    ), "this file exercises a stale descendant-name set"


@pytest.mark.parametrize("name", _FL2R6BD1_DESCENDANT_NAMES)
def test_fl2r6bd1_open_refuses_symlinked_descendant_of_a_real_child(
    tmp_path: Path, name: str
):
    """RED pre-fix: a symlinked managed descendant redirected the whole open.

    The child is a REAL directory, so both L2-R6b rules pass.  The symlink is
    DANGLING for the file-shaped names (``manifest.json``/``index.sqlite``/
    ``vectors.f32``/``writer.lock``), which is exactly the shape that made the
    pre-fix open CREATE an external artifact, and LIVE (a real external
    directory) for ``thumbs``/``staging``.
    """
    index_root = tmp_path / "index"
    (index_root / "generations").mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()

    spec = _spec()
    child = index_root / "generations" / spec.generation_id
    child.mkdir()
    target = external / f"escaped-{name}"
    if name in ("thumbs", "staging"):
        target.mkdir()
    os.symlink(str(target), str(child / name))

    before_external = _l2r6b_snapshot(external)
    before_managed = _l2r6b_snapshot(index_root)

    with pytest.raises(
        ValueError,
        match=(
            "GENERATION_ROOT_SYMLINK_INDIRECTION:"
            "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
        ),
    ) as refusal:
        open_or_create_generation(index_root, spec)

    after_external = _l2r6b_snapshot(external)
    escaped = sorted(set(after_external) - set(before_external))
    assert not escaped, (
        f"open_or_create_generation escaped through the {name!r} symlink: "
        f"{escaped} (refusal was {refusal.value!r})"
    )
    assert after_external == before_external, "the external target was mutated"
    assert _l2r6b_snapshot(index_root) == before_managed, (
        "the refused generation tree was mutated"
    )
    assert os.path.islink(str(child / name)), (
        f"the pre-existing {name!r} symlink was unlinked or replaced"
    )
    assert os.readlink(str(child / name)) == str(target)
    assert str(child / name) in str(refusal.value)


def test_fl2r6bd1_open_live_external_symlink_target_is_byte_unchanged(tmp_path: Path):
    """A LIVE external target of a managed descendant symlink is never touched."""
    index_root = tmp_path / "index"
    (index_root / "generations").mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()

    spec = _spec()
    child = index_root / "generations" / spec.generation_id
    child.mkdir()
    sentinel = external / "escaped.sqlite"
    sentinel.write_bytes(b"EXTERNAL-SENTINEL-BYTES")
    os.symlink(str(sentinel), str(child / "index.sqlite"))

    before_external = _l2r6b_snapshot(external)
    with pytest.raises(
        ValueError,
        match=(
            "GENERATION_ROOT_SYMLINK_INDIRECTION:"
            "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
        ),
    ):
        open_or_create_generation(index_root, spec)

    assert sentinel.read_bytes() == b"EXTERNAL-SENTINEL-BYTES"
    assert _l2r6b_snapshot(external) == before_external
    assert os.path.islink(str(child / "index.sqlite"))


def test_fl2r6bd1_open_dangling_descendant_symlink_is_refused(tmp_path: Path):
    """A DANGLING managed descendant symlink is refused and NOT materialized."""
    index_root = tmp_path / "index"
    (index_root / "generations").mkdir(parents=True)
    spec = _spec()
    child = index_root / "generations" / spec.generation_id
    child.mkdir()
    absent_target = tmp_path / "never-created.lock"
    os.symlink(str(absent_target), str(child / "writer.lock"))
    assert os.path.lexists(str(child / "writer.lock"))
    assert not os.path.lexists(str(absent_target))

    before_managed = _l2r6b_snapshot(index_root)
    with pytest.raises(
        ValueError,
        match=(
            "GENERATION_ROOT_SYMLINK_INDIRECTION:"
            "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
        ),
    ):
        open_or_create_generation(index_root, spec)

    assert not os.path.lexists(str(absent_target)), (
        "the dangling descendant target was created"
    )
    assert _l2r6b_snapshot(index_root) == before_managed
    assert os.path.islink(str(child / "writer.lock"))


def test_fl2r6bd1_positive_control_real_child_with_real_entries_resumes(
    tmp_path: Path,
):
    """POSITIVE CONTROL: a real child whose managed names are REAL still opens.

    A real generation directory containing REAL (non-symlink) files and
    directories -- including a real ``thumbs`` tree -- must resume normally and
    its existing bytes must survive the resume untouched.
    """
    index_root = tmp_path / "index"
    spec = _spec()
    first = open_or_create_generation(index_root, spec)
    assert first.manifest.is_file() and first.database.is_file()

    # The honest writer's own entries are REAL, never symlinks.
    for path in (
        first.manifest,
        first.database,
        first.vectors,
        first.lock,
        first.thumbs,
        first.staging,
    ):
        assert not os.path.islink(str(path)), path
    (first.thumbs / "0.jpg").write_bytes(b"real-thumb")
    (first.staging / "0.jpg").write_bytes(b"real-staged")

    before = _l2r6b_snapshot(first.root)
    second = open_or_create_generation(index_root, spec)

    assert second.root == first.root
    assert second.root.is_dir() and not second.root.is_symlink()
    assert (second.thumbs / "0.jpg").read_bytes() == b"real-thumb"
    assert (second.staging / "0.jpg").read_bytes() == b"real-staged"
    assert _l2r6b_snapshot(second.root) == before, "the honest resume mutated bytes"
    assert load_manifest(second.manifest)["generation_id"] == spec.generation_id
