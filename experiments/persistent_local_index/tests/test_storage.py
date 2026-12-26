"""TDD Task 2: SQLite commit authority, fixed-width vectors, crash-tail recovery."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import os
import signal
import subprocess
import sys
import tempfile

import numpy as np
import pytest

from persistent_local_index.model_space import SemanticSpace, build_generation_spec, write_manifest
from persistent_local_index.storage import (
    GenerationPaths,
    PersistedSample,
    WriterLock,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    generation_paths,
    open_or_create_generation,
    read_committed_counts,
    reconcile_vector_tail,
    _open_vectors_writable,
    _reject_acl_fd,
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


def _spec(dim: int = 768):
    return build_generation_spec(replace(_space(), embedding_dim=dim))


def _unit(seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(768).astype(np.float32)
    return vec / np.linalg.norm(vec)


def _unit_dim(seed: int, dim: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(dim).astype(np.float32)
    return vec / np.linalg.norm(vec)


def _vectors(n: int, seed: int = 0) -> np.ndarray:
    return np.stack([_unit(seed + i) for i in range(n)]).astype(np.float32)


def _vectors_dim(n: int, dim: int, seed: int = 0) -> np.ndarray:
    return np.stack([_unit_dim(seed + i, dim) for i in range(n)]).astype(np.float32)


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


def _darwin_acl(path: Path, entry: str) -> None:
    """Apply an ACL only to a fixture created by the current test."""
    result = subprocess.run(
        ["/bin/chmod", "+a", entry, str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_refusal_ignores_restrictive_directory_mode(tmp_path: Path):
    path = tmp_path / "acl-dir"
    path.mkdir(mode=0o700)
    os.chmod(path, 0o700)
    _darwin_acl(path, "everyone allow add_file,delete_child,search")
    assert path.stat().st_mode & 0o777 == 0o700
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
            _reject_acl_fd(fd, "fixture-dir", directory=True)
    finally:
        os.close(fd)


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_refusal_detects_inherited_directory_entry(tmp_path: Path):
    parent = tmp_path / "acl-parent"
    parent.mkdir(mode=0o700)
    os.chmod(parent, 0o700)
    _darwin_acl(
        parent,
        "everyone allow add_file,delete_child,search,directory_inherit,file_inherit",
    )
    child = parent / "child"
    child.mkdir(mode=0o700)
    fd = os.open(child, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
            _reject_acl_fd(fd, "inherited-child", directory=True)
    finally:
        os.close(fd)


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_refusal_detects_file_acl_with_restrictive_mode(tmp_path: Path):
    path = tmp_path / "acl-file"
    path.write_bytes(b"synthetic sentinel")
    os.chmod(path, 0o600)
    _darwin_acl(path, "everyone allow write")
    assert path.stat().st_mode & 0o777 == 0o600
    fd = os.open(path, os.O_RDONLY)
    try:
        with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
            _reject_acl_fd(fd, "fixture-file", directory=False)
    finally:
        os.close(fd)


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_bearing_index_root_refuses_before_generation_creation(tmp_path: Path):
    root = tmp_path / "idx"
    root.mkdir(mode=0o700)
    os.chmod(root, 0o700)
    _darwin_acl(root, "everyone allow add_file,delete_child,search")
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        open_or_create_generation(root, _spec())
    assert not (root / "generations").exists()


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_bearing_intermediate_ancestor_refuses_before_creation(tmp_path: Path):
    ancestor = tmp_path / "outer"
    ancestor.mkdir(mode=0o700)
    os.chmod(ancestor, 0o700)
    _darwin_acl(ancestor, "everyone allow add_file,delete_child,search")
    root = ancestor / "idx"
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        open_or_create_generation(root, _spec())
    assert not root.exists()


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_bearing_sticky_ancestor_is_still_refused(tmp_path: Path):
    ancestor = tmp_path / "sticky"
    ancestor.mkdir(mode=0o700)
    os.chmod(ancestor, 0o1777)
    _darwin_acl(ancestor, "everyone allow add_file,delete_child,search")
    fd = os.open(ancestor, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
            _reject_acl_fd(fd, "sticky-ancestor", directory=True)
    finally:
        os.close(fd)


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_refusal_preserves_vector_bytes(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx", _spec())
    sentinel = b"synthetic vector sentinel"
    paths.vectors.write_bytes(sentinel)
    os.chmod(paths.vectors, 0o600)
    _darwin_acl(paths.vectors, "everyone allow write")
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        _open_vectors_writable(paths, append=True)
    assert paths.vectors.read_bytes() == sentinel


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_acl_bearing_database_and_lock_are_refused(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx", _spec())
    _darwin_acl(paths.database, "everyone allow write")
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        connect_db(paths)

    clean_paths = open_or_create_generation(tmp_path / "other", _spec())
    _darwin_acl(clean_paths.lock, "everyone allow write")
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        with WriterLock(clean_paths.lock):
            pass


@pytest.mark.skipif(sys.platform != "darwin", reason="native Darwin ACL fixture")
def test_darwin_manifest_acl_refuses_append_before_vector_mutation(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx", _spec())
    conn = connect_db(paths)
    before = paths.vectors.read_bytes()
    _darwin_acl(paths.manifest, "everyone allow write")
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        append_source_segment(
            paths,
            conn,
            source_sha256="m" * 64,
            source_metadata=_meta(),
            samples=_samples(1),
            normalized_vectors=_vectors(1, seed=170),
            expected_dim=768,
        )
    assert paths.vectors.read_bytes() == before
    assert read_committed_counts(conn) == (0, 0)
    conn.close()


def test_acl_absence_and_inspection_errors_are_platform_specific(monkeypatch, tmp_path: Path):
    import persistent_local_index.storage as storage

    if sys.platform == "darwin":
        fixture = tmp_path / "acl-free-file"
        fixture.write_bytes(b"synthetic")
        fd = os.open(fixture, os.O_RDONLY)
        try:
            _reject_acl_fd(fd, "devnull", directory=False)
        finally:
            os.close(fd)
    elif sys.platform.startswith("linux"):
        monkeypatch.setattr(storage.sys, "platform", "linux")

        def absent(_fd, _name):
            raise OSError(getattr(storage.errno, "ENODATA", 61), "absent")

        monkeypatch.setattr(storage.os, "getxattr", absent, raising=False)
        _reject_acl_fd(10, "linux-absent", directory=True)

        def unavailable(_fd, _name):
            raise OSError(storage.errno.EOPNOTSUPP, "unsupported")

        monkeypatch.setattr(storage.os, "getxattr", unavailable, raising=False)
        with pytest.raises(ValueError, match="INSPECTION_UNAVAILABLE"):
            _reject_acl_fd(10, "linux-unsupported", directory=True)
    else:
        pytest.skip("ACL behavior is qualified only for Darwin and Linux POSIX ACLs")


def test_darwin_acl_native_error_and_resource_cleanup(monkeypatch):
    import ctypes
    import persistent_local_index.storage as storage

    class NativeCall:
        def __init__(self, callback):
            self.callback = callback

        def __call__(self, *args):
            return self.callback(*args)

    freed = []
    get_acl = NativeCall(lambda _fd, _kind: 0x1234)
    free_acl = NativeCall(lambda acl: freed.append(acl) or 0)
    fake_libc = type("Libc", (), {"acl_get_fd_np": get_acl, "acl_free": free_acl})()
    monkeypatch.setattr(storage.sys, "platform", "darwin")
    monkeypatch.setattr(storage.ctypes, "CDLL", lambda *_args, **_kwargs: fake_libc)
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        _reject_acl_fd(10, "native-present", directory=False)
    assert freed == [0x1234]

    def permission_error(_fd, _kind):
        ctypes.set_errno(storage.errno.EACCES)
        return None

    fake_libc.acl_get_fd_np = NativeCall(permission_error)
    with pytest.raises(ValueError, match="INSPECTION_UNAVAILABLE"):
        _reject_acl_fd(10, "native-error", directory=True)


def test_darwin_missing_native_acl_interface_fails_closed(monkeypatch):
    import persistent_local_index.storage as storage

    monkeypatch.setattr(storage.sys, "platform", "darwin")
    monkeypatch.setattr(storage.ctypes, "CDLL", lambda *_args, **_kwargs: object())
    with pytest.raises(ValueError, match="INSPECTION_UNAVAILABLE"):
        _reject_acl_fd(10, "native-missing", directory=False)


def test_linux_present_posix_acl_refuses(monkeypatch):
    import persistent_local_index.storage as storage

    monkeypatch.setattr(storage.sys, "platform", "linux")
    monkeypatch.setattr(
        storage.os, "getxattr", lambda _fd, _name: b"synthetic acl", raising=False
    )
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        _reject_acl_fd(10, "linux-present", directory=False)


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


def test_schema_has_required_tables(paths: GenerationPaths):
    conn = connect_db(paths)
    names = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.close()
    assert {"generation_state", "source_objects", "source_locations", "samples"} <= names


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


def test_writer_lock_excludes_a_separate_process(paths: GenerationPaths):
    """The lock must coordinate independent processes, not only instances."""
    code = (
        "from persistent_local_index.storage import WriterLock\n"
        "import sys\n"
        "try:\n"
        "    with WriterLock(sys.argv[1]): pass\n"
        "except RuntimeError as exc:\n"
        "    print(str(exc))\n"
        "    raise SystemExit(0)\n"
        "raise SystemExit(3)\n"
    )
    with WriterLock(paths.lock):
        result = subprocess.run(
            [sys.executable, "-c", code, str(paths.lock)],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    assert result.returncode == 0, result.stderr
    assert "CONCURRENT_WRITER" in result.stdout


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
        expected_dim=768,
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


def test_sqlite_committed_rows_and_bytes_match_persisted_vector_file(paths: GenerationPaths):
    """Check the persisted commit ledger against independent file-size evidence."""
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="z" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=150),
        expected_dim=768,
    )
    append_source_segment(
        paths, conn, source_sha256="y" * 64, source_metadata=_meta(),
        samples=_samples(3, start_pts=900000), normalized_vectors=_vectors(3, seed=160),
        expected_dim=768,
    )
    row_count, byte_count = conn.execute(
        "SELECT committed_row_count, committed_vector_bytes FROM generation_state WHERE singleton=1"
    ).fetchone()
    assert row_count == conn.execute("SELECT COUNT(*) FROM samples WHERE active=1").fetchone()[0]
    assert byte_count == row_count * ROW_WIDTH
    assert paths.vectors.stat().st_size == byte_count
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
        expected_dim=768,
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
        expected_dim=768,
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
        expected_dim=768,
    )
    start, end = append_source_segment(
        paths, conn, source_sha256="e" * 64, source_metadata=_meta(),
        samples=_samples(3), normalized_vectors=_vectors(3, seed=50),
        expected_dim=768,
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
            expected_dim=768,
        )
    assert read_committed_counts(conn) == (0, 0)
    conn.close()


def test_append_rejects_wrong_shape_and_dtype(paths: GenerationPaths):
    conn = connect_db(paths)
    with pytest.raises(ValueError, match="VECTOR_SHAPE"):
        append_source_segment(
            paths, conn, source_sha256="g" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=np.zeros((2, 10), dtype=np.float32),
            expected_dim=768,
        )
    with pytest.raises(ValueError, match="VECTOR_DTYPE"):
        append_source_segment(
            paths, conn, source_sha256="g" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=np.zeros((2, 768), dtype=np.float64),
            expected_dim=768,
        )
    with pytest.raises(ValueError, match="VECTOR_SHAPE"):
        append_source_segment(
            paths, conn, source_sha256="g" * 64, source_metadata=_meta(),
            samples=_samples(3), normalized_vectors=_vectors(2, seed=60),
            expected_dim=768,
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
            expected_dim=768,
        )
    conn.close()


def test_append_rejects_empty_source(paths: GenerationPaths):
    conn = connect_db(paths)
    with pytest.raises(ValueError, match="NO_SAMPLES"):
        append_source_segment(
            paths, conn, source_sha256="i" * 64, source_metadata=_meta(),
            samples=[], normalized_vectors=np.zeros((0, 768), dtype=np.float32),
            expected_dim=768,
        )
    conn.close()


# --- crash tail recovery ---------------------------------------------------


def test_vector_tail_beyond_sqlite_commit_is_truncated_on_writer_resume(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="j" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=80),
        expected_dim=768,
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
        expected_dim=768,
    )
    before = paths.vectors.stat().st_size
    reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert paths.vectors.stat().st_size == before
    conn.close()


def test_reconcile_refuses_vectors_symlink_without_mutating_target(paths: GenerationPaths, tmp_path: Path):
    """A redirected vector path must not let recovery truncate an outside file."""
    conn = connect_db(paths)
    sentinel = tmp_path / "outside-sentinel.bin"
    original = b"synthetic sentinel that must remain unchanged"
    sentinel.write_bytes(original)
    paths.vectors.unlink()
    paths.vectors.symlink_to(sentinel)

    refusal = None
    try:
        reconcile_vector_tail(paths, conn, ROW_WIDTH)
    except ValueError as exc:
        refusal = exc
    assert sentinel.read_bytes() == original
    assert refusal is not None and "VECTOR_ARTIFACT_UNSAFE" in str(refusal)
    conn.close()


def test_reconcile_refuses_vectors_hardlink_without_mutating_target(paths: GenerationPaths, tmp_path: Path):
    conn = connect_db(paths)
    sentinel = tmp_path / "outside-hardlink-sentinel.bin"
    original = b"synthetic hardlink sentinel that must remain unchanged"
    sentinel.write_bytes(original)
    paths.vectors.unlink()
    paths.vectors.hardlink_to(sentinel)

    with pytest.raises(ValueError, match="VECTOR_ARTIFACT_UNSAFE"):
        reconcile_vector_tail(paths, conn, ROW_WIDTH)

    assert sentinel.read_bytes() == original
    conn.close()


def test_append_refuses_vectors_symlink_without_mutating_target(paths: GenerationPaths, tmp_path: Path):
    conn = connect_db(paths)
    sentinel = tmp_path / "outside-append-sentinel.bin"
    original = b"synthetic append sentinel that must remain unchanged"
    sentinel.write_bytes(original)
    paths.vectors.unlink()
    paths.vectors.symlink_to(sentinel)

    with pytest.raises(ValueError, match="VECTOR_ARTIFACT_UNSAFE"):
        append_source_segment(
            paths, conn, source_sha256="s" * 64, source_metadata=_meta(),
            samples=_samples(1), normalized_vectors=_vectors(1, seed=951),
            expected_dim=768,
        )

    assert sentinel.read_bytes() == original
    assert read_committed_counts(conn) == (0, 0)
    conn.close()


def test_open_generation_refuses_vectors_hardlink_without_mutating_target(tmp_path: Path):
    index_root = tmp_path / "idx"
    spec = _spec()
    paths = open_or_create_generation(index_root, spec)
    sentinel = tmp_path / "outside-open-sentinel.bin"
    original = b"synthetic open sentinel that must remain unchanged"
    sentinel.write_bytes(original)
    paths.vectors.unlink()
    paths.vectors.hardlink_to(sentinel)

    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:vectors.f32"):
        open_or_create_generation(index_root, spec)
    assert sentinel.read_bytes() == original


@pytest.mark.parametrize("generation_id", [
    "..",
    "../" + "a" * 61,
    "/" + "a" * 63,
    "a" * 63 + "/",
    "A" * 64,
    "a" * 63,
])
def test_invalid_generation_id_is_refused_before_filesystem_access(
    tmp_path: Path, generation_id: str,
):
    index_root = tmp_path / "idx"
    spec = replace(_spec(), generation_id=generation_id)

    with pytest.raises(ValueError, match="GENERATION_ID_INVALID"):
        open_or_create_generation(index_root, spec)

    assert not index_root.exists()


def test_existing_generation_with_missing_vectors_is_not_reinitialized(tmp_path: Path):
    index_root = tmp_path / "idx"
    spec = _spec()
    paths = open_or_create_generation(index_root, spec)
    paths.vectors.unlink()

    with pytest.raises(ValueError, match="UNVERIFIED_GENERATION_ARTIFACT_MISSING:vectors.f32"):
        open_or_create_generation(index_root, spec)
    assert not paths.vectors.exists()


def test_symlinked_generations_ancestor_is_refused_before_creation(tmp_path: Path):
    index_root = tmp_path / "idx"
    index_root.mkdir()
    outside = tmp_path / "outside-generations"
    outside.mkdir()
    sentinel = outside / "sentinel.bin"
    sentinel.write_bytes(b"outside directory must remain unchanged")
    (index_root / "generations").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="INDEX_DIRECTORY_UNSAFE:generations"):
        open_or_create_generation(index_root, _spec())

    assert sentinel.read_bytes() == b"outside directory must remain unchanged"
    assert list(outside.iterdir()) == [sentinel]


def test_owner_controlled_readable_index_root_remains_usable(tmp_path: Path):
    index_root = tmp_path / "idx"
    open_or_create_generation(index_root, _spec())
    index_root.chmod(0o750)

    assert open_or_create_generation(index_root, _spec()).root.is_dir()


@pytest.mark.parametrize("mode", [0o770, 0o777])
def test_group_or_world_writable_index_root_is_refused(tmp_path: Path, mode: int):
    index_root = tmp_path / "idx"
    open_or_create_generation(index_root, _spec())
    index_root.chmod(mode)

    with pytest.raises(ValueError, match="INDEX_DIRECTORY_UNSAFE"):
        open_or_create_generation(index_root, _spec())


def test_untrusted_writable_ancestor_above_private_index_root_is_refused(tmp_path: Path):
    unsafe_parent = tmp_path / "unsafe-parent"
    index_root = unsafe_parent / "private-index"
    index_root.mkdir(parents=True)
    unsafe_parent.chmod(0o777)

    with pytest.raises(ValueError, match="INDEX_DIRECTORY_UNSAFE:.*ANCESTOR_CUSTODY"):
        open_or_create_generation(index_root, _spec())
    assert list(index_root.iterdir()) == []


def test_darwin_tmp_alias_is_accepted_when_root_is_canonicalized():
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="vip-c-alias-") as temp_root:
        index_root = Path(temp_root) / "idx"
        paths = open_or_create_generation(index_root, _spec())

        assert paths.root.is_dir()
        canonical_tmp = Path("/tmp").resolve()
        assert paths.root.is_relative_to(canonical_tmp)


def test_generation_replacement_during_initialization_is_refused(tmp_path: Path, monkeypatch):
    from persistent_local_index import storage as storage_module

    index_root = tmp_path / "idx"
    spec = _spec()
    real_read_json_at = storage_module._read_json_at
    replaced = False

    def replace_generation_before_manifest_read(directory_fd: int, name: str):
        nonlocal replaced
        if name == "manifest.json" and not replaced:
            replaced = True
            generation = index_root / "generations" / spec.generation_id
            moved = generation.with_name(generation.name + "-validated")
            generation.rename(moved)
            generation.mkdir(mode=0o700)
        return real_read_json_at(directory_fd, name)

    monkeypatch.setattr(storage_module, "_read_json_at", replace_generation_before_manifest_read)
    with pytest.raises(ValueError, match="GENERATION_CHANGED_DURING_INITIALIZATION"):
        open_or_create_generation(index_root, spec)

    replacement = index_root / "generations" / spec.generation_id
    assert replacement.is_dir()
    assert list(replacement.iterdir()) == []


def test_manifest_fifo_is_rejected_without_blocking(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx", _spec())
    paths.manifest.unlink()
    os.mkfifo(paths.manifest)

    def timed_out(_signum, _frame):
        raise AssertionError("MANIFEST_FIFO_OPEN_BLOCKED")

    previous = signal.signal(signal.SIGALRM, timed_out)
    signal.setitimer(signal.ITIMER_REAL, 2.0)
    try:
        with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:manifest.json"):
            open_or_create_generation(tmp_path / "idx", _spec())
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def test_vector_fifo_is_rejected_without_blocking(paths: GenerationPaths):
    conn = connect_db(paths)
    paths.vectors.unlink()
    os.mkfifo(paths.vectors)

    def timed_out(_signum, _frame):
        raise AssertionError("VECTOR_FIFO_OPEN_BLOCKED")

    previous = signal.signal(signal.SIGALRM, timed_out)
    signal.setitimer(signal.ITIMER_REAL, 2.0)
    try:
        with pytest.raises(ValueError, match="VECTOR_ARTIFACT_UNSAFE"):
            reconcile_vector_tail(paths, conn, ROW_WIDTH)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        conn.close()


def test_vector_fstat_failure_closes_acquired_descriptor(paths: GenerationPaths, monkeypatch):
    from persistent_local_index import storage as storage_module

    real_open = os.open
    real_fstat = os.fstat
    real_close = os.close
    vector_fd = None
    closed = False

    def tracked_open(name, flags, *args, **kwargs):
        nonlocal vector_fd
        fd = real_open(name, flags, *args, **kwargs)
        if name == "vectors.f32":
            vector_fd = fd
        return fd

    def failing_fstat(fd):
        if fd == vector_fd:
            raise OSError("synthetic fstat failure")
        return real_fstat(fd)

    def tracked_close(fd):
        nonlocal closed
        if fd == vector_fd:
            closed = True
        return real_close(fd)

    monkeypatch.setattr(storage_module.os, "open", tracked_open)
    monkeypatch.setattr(storage_module.os, "fstat", failing_fstat)
    monkeypatch.setattr(storage_module.os, "close", tracked_close)

    with pytest.raises(OSError, match="synthetic fstat failure"):
        storage_module._open_vectors_writable(paths)
    assert vector_fd is not None and closed
    with pytest.raises(OSError):
        real_fstat(vector_fd)


def test_group_or_world_writable_vector_artifact_is_refused(paths: GenerationPaths):
    paths.vectors.chmod(0o666)
    conn = connect_db(paths)
    try:
        with pytest.raises(ValueError, match="VECTOR_ARTIFACT_UNSAFE"):
            reconcile_vector_tail(paths, conn, ROW_WIDTH)
    finally:
        conn.close()


def test_group_or_world_writable_manifest_is_refused(tmp_path: Path):
    index_root = tmp_path / "idx"
    paths = open_or_create_generation(index_root, _spec())
    paths.manifest.chmod(0o666)

    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:manifest.json"):
        open_or_create_generation(index_root, _spec())


def test_incompatible_manifest_with_missing_vector_refuses_before_vector_creation(tmp_path: Path):
    index_root = tmp_path / "idx"
    spec = _spec()
    paths = open_or_create_generation(index_root, spec)
    paths.vectors.unlink()
    incompatible = build_generation_spec(replace(_space(), embedding_dim=512))
    write_manifest(paths.manifest, incompatible, committed_rows=0)

    with pytest.raises(ValueError, match="MANIFEST_MISMATCH"):
        open_or_create_generation(index_root, spec)

    assert not paths.vectors.exists()


def test_write_all_handles_short_writes_and_rejects_zero_write(tmp_path: Path, monkeypatch):
    from persistent_local_index import storage as storage_module

    path = tmp_path / "short-write.bin"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    real_write = os.write
    lengths = []

    def short_write(target_fd, data):
        lengths.append(len(data))
        return real_write(target_fd, data[: min(3, len(data))])

    monkeypatch.setattr(storage_module.os, "write", short_write)
    storage_module._write_all(fd, b"abcdefgh")
    os.close(fd)
    assert path.read_bytes() == b"abcdefgh"
    assert lengths == [8, 5, 2]

    fd = os.open(path, os.O_WRONLY | os.O_APPEND)
    monkeypatch.setattr(storage_module.os, "write", lambda _fd, _data: 0)
    with pytest.raises(OSError, match="VECTOR_APPEND_ZERO_WRITE"):
        storage_module._write_all(fd, b"x")
    os.close(fd)


def test_partial_append_failure_leaves_recoverable_tail(paths: GenerationPaths, monkeypatch):
    from persistent_local_index import storage as storage_module

    conn = connect_db(paths)
    real_write = os.write
    first = True

    def partial_then_fail(fd, payload):
        nonlocal first
        if first:
            first = False
            return real_write(fd, payload[:32])
        raise OSError("synthetic append interruption")

    monkeypatch.setattr(storage_module.os, "write", partial_then_fail)
    with pytest.raises(OSError, match="synthetic append interruption"):
        append_source_segment(
            paths, conn, source_sha256="t" * 64, source_metadata=_meta(),
            samples=_samples(1), normalized_vectors=_vectors(1, seed=952),
            expected_dim=768,
        )
    assert paths.vectors.stat().st_size == 32
    assert read_committed_counts(conn) == (0, 0)
    monkeypatch.setattr(storage_module.os, "write", real_write)
    assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (0, 0)
    assert paths.vectors.stat().st_size == 0


def test_generation_and_vector_operations_close_owned_descriptors(
    tmp_path: Path, monkeypatch
):
    from persistent_local_index import storage as storage_module

    index_root = tmp_path / "idx"
    spec = _spec()
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
    real_open = os.open
    real_close = os.close
    owned: set[int] = set()

    def tracked_open(*args, **kwargs):
        fd = real_open(*args, **kwargs)
        owned.add(fd)
        return fd

    def tracked_close(fd):
        if fd in owned:
            owned.remove(fd)
        return real_close(fd)

    monkeypatch.setattr(storage_module.os, "open", tracked_open)
    monkeypatch.setattr(storage_module.os, "close", tracked_close)

    for _ in range(8):
        assert open_or_create_generation(index_root, spec) == paths
        assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (0, 0)
        assert not owned

    sentinel = tmp_path / "descriptor-sentinel.bin"
    sentinel.write_bytes(b"descriptor cleanup sentinel")
    paths.vectors.unlink()
    paths.vectors.symlink_to(sentinel)
    with pytest.raises(ValueError, match="VECTOR_ARTIFACT_UNSAFE"):
        reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert sentinel.read_bytes() == b"descriptor cleanup sentinel"
    assert not owned

    paths.vectors.unlink()
    paths.vectors.write_bytes(b"")
    real_write = os.write

    def fail_write(_fd, _payload):
        raise OSError("synthetic descriptor cleanup failure")

    monkeypatch.setattr(storage_module.os, "write", fail_write)
    with pytest.raises(OSError, match="synthetic descriptor cleanup failure"):
        append_source_segment(
            paths, conn, source_sha256="d" * 64, source_metadata=_meta(),
            samples=_samples(1), normalized_vectors=_vectors(1, seed=953),
            expected_dim=768,
        )
    assert not owned
    monkeypatch.setattr(storage_module.os, "write", real_write)
    conn.close()


def test_reconcile_stays_bound_after_generation_path_replacement(
    paths: GenerationPaths, tmp_path: Path, monkeypatch
):
    from persistent_local_index import storage as storage_module

    conn = connect_db(paths)
    paths.vectors.write_bytes(b"x" * ROW_WIDTH)
    sentinel = tmp_path / "replacement-generation-sentinel.bin"
    original = b"replacement generation must not be truncated"
    sentinel.write_bytes(original)
    moved_generation = paths.root.with_name(paths.root.name + "-opened")
    real_open_generation = storage_module._open_generation_directory
    open_count = 0

    def open_then_replace_generation(open_paths: GenerationPaths):
        nonlocal open_count
        generation_fd = real_open_generation(open_paths)
        open_count += 1
        if open_count == 3:
            paths.root.rename(moved_generation)
            paths.root.mkdir(mode=0o700)
            paths.vectors.symlink_to(sentinel)
        return generation_fd

    monkeypatch.setattr(
        storage_module, "_open_generation_directory", open_then_replace_generation
    )
    assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (0, 0)
    assert sentinel.read_bytes() == original
    assert (moved_generation / "vectors.f32").read_bytes() == b""
    conn.close()


def test_vector_file_shorter_than_committed_length_fails_closed(paths: GenerationPaths):
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="l" * 64, source_metadata=_meta(),
        samples=_samples(3), normalized_vectors=_vectors(3, seed=100),
        expected_dim=768,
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
        expected_dim=768,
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
        expected_dim=768,
    )
    assert load_manifest(paths.manifest)["committed_rows"] == 3
    conn.close()


def test_stale_lower_manifest_mirror_is_repairable_by_next_writer(paths: GenerationPaths):
    from persistent_local_index.model_space import load_manifest

    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="o" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors(2, seed=130),
        expected_dim=768,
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


def test_direct_append_fails_closed_before_mutation_when_manifest_ahead(paths: GenerationPaths):
    import json

    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="a" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors(1, seed=145),
        expected_dim=768,
    )
    # Simulate a manifest that claims more committed data than SQLite, plus a
    # crash tail which append must leave untouched on this inconsistent state.
    raw = json.loads(paths.manifest.read_text(encoding="utf-8"))
    raw["committed_rows"] = 2
    paths.manifest.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
    with paths.vectors.open("ab") as handle:
        handle.write(b"tail")
    before_vectors = paths.vectors.read_bytes()
    before_manifest = paths.manifest.read_bytes()
    before_counts = read_committed_counts(conn)
    with pytest.raises(ValueError, match="MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE"):
        append_source_segment(
            paths, conn, source_sha256="b" * 64, source_metadata=_meta(),
            samples=_samples(1, start_pts=900000), normalized_vectors=_vectors(1, seed=146),
            expected_dim=768,
        )
    assert paths.vectors.read_bytes() == before_vectors
    assert read_committed_counts(conn) == before_counts
    assert paths.manifest.read_bytes() == before_manifest
    conn.close()


def test_db_commit_failure_leaves_uncommitted_tail(paths: GenerationPaths):
    """A failed transaction must not advance authority; the tail is truncated later."""
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="p" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors(1, seed=140),
        expected_dim=768,
    )
    before = paths.vectors.stat().st_size
    with paths.vectors.open("ab") as fh:
        fh.write(b"\x00" * ROW_WIDTH)
    assert paths.vectors.stat().st_size == before + ROW_WIDTH
    assert read_committed_counts(conn) == (1, ROW_WIDTH)
    reconcile_vector_tail(paths, conn, ROW_WIDTH)
    assert paths.vectors.stat().st_size == before
    conn.close()


def test_1152_append_commits_4608_bytes_per_row(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx-1152", _spec(1152))
    conn = connect_db(paths)
    vectors = _vectors_dim(2, 1152, seed=900)
    append_source_segment(
        paths, conn, source_sha256="q" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=vectors, expected_dim=1152,
    )
    assert read_committed_counts(conn) == (2, 2 * 4608)
    assert paths.vectors.stat().st_size == 2 * 4608
    conn.close()
    reopened = connect_db(open_or_create_generation(tmp_path / "idx-1152", _spec(1152)))
    assert read_committed_counts(reopened) == (2, 2 * 4608)
    assert paths.vectors.stat().st_size == 2 * 4608
    reopened.close()


def test_1152_tail_reconciles_only_uncommitted_bytes(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx-1152", _spec(1152))
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="r" * 64, source_metadata=_meta(),
        samples=_samples(2), normalized_vectors=_vectors_dim(2, 1152, seed=910),
        expected_dim=1152,
    )
    committed_prefix = paths.vectors.read_bytes()
    with paths.vectors.open("ab") as handle:
        handle.write(b"tail" * 17)
    reconcile_vector_tail(paths, conn, 1152 * 4)
    assert paths.vectors.read_bytes() == committed_prefix
    assert read_committed_counts(conn) == (2, 2 * 4608)
    conn.close()


def test_1152_wrong_width_rejected_before_write(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx-1152", _spec(1152))
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="u" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors_dim(1, 1152, seed=919),
        expected_dim=1152,
    )
    committed_prefix = paths.vectors.read_bytes()
    with pytest.raises(ValueError, match="VECTOR_SHAPE"):
        append_source_segment(
            paths, conn, source_sha256="s" * 64, source_metadata=_meta(),
            samples=_samples(2), normalized_vectors=_vectors(2, seed=920),
            expected_dim=1152,
        )
    assert read_committed_counts(conn) == (1, 4608)
    assert paths.vectors.read_bytes() == committed_prefix
    conn.close()


def test_768_legacy_append_and_restart_preserved(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx-768", _spec(768))
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="t" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors(1, seed=930),
        expected_dim=768,
    )
    conn.close()
    reopened = connect_db(open_or_create_generation(tmp_path / "idx-768", _spec(768)))
    assert read_committed_counts(reopened) == (1, ROW_WIDTH)
    assert paths.vectors.stat().st_size == ROW_WIDTH
    reopened.close()


def test_append_expected_dim_must_match_persisted_generation(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx-1152", _spec(1152))
    conn = connect_db(paths)
    with pytest.raises(ValueError, match="GENERATION_DIMENSION_MISMATCH"):
        append_source_segment(
            paths, conn, source_sha256="v" * 64, source_metadata=_meta(),
            samples=_samples(1), normalized_vectors=_vectors(1, seed=940),
            expected_dim=768,
        )
    assert read_committed_counts(conn) == (0, 0)
    assert paths.vectors.stat().st_size == 0
    conn.close()


def test_append_rejects_committed_row_byte_mismatch_before_truncating(tmp_path: Path):
    paths = open_or_create_generation(tmp_path / "idx-1152", _spec(1152))
    conn = connect_db(paths)
    append_source_segment(
        paths, conn, source_sha256="w" * 64, source_metadata=_meta(),
        samples=_samples(1), normalized_vectors=_vectors_dim(1, 1152, seed=950),
        expected_dim=1152,
    )
    with conn:
        conn.execute(
            "UPDATE generation_state SET committed_vector_bytes=? WHERE singleton=1",
            (2 * 1152 * 4,),
        )
    with paths.vectors.open("ab") as handle:
        handle.write(b"uncommitted-tail" * 512)
    file_before = paths.vectors.read_bytes()
    with pytest.raises(ValueError, match="COMMITTED_ROWS_BYTES_DISAGREE"):
        append_source_segment(
            paths, conn, source_sha256="x" * 64, source_metadata=_meta(),
            samples=_samples(1), normalized_vectors=_vectors_dim(1, 1152, seed=960),
            expected_dim=1152,
        )
    assert read_committed_counts(conn) == (1, 2 * 1152 * 4)
    assert paths.vectors.read_bytes() == file_before
    conn.close()


def test_only_same_space_same_sampling_v1_v2_siblings_coexist(tmp_path: Path):
    root = tmp_path / "idx"
    v1 = _spec()
    v2 = build_generation_spec(
        _space(), schema_version=2, provenance_contract_version=1
    )
    open_or_create_generation(root, v1)
    open_or_create_generation(root, v2, _v2_write_permit=_V2_WRITE_PERMIT)
    assert (root / "generations" / v1.generation_id / "manifest.json").is_file()
    assert (root / "generations" / v2.generation_id / "manifest.json").is_file()

    other_sampling = build_generation_spec(
        _space(), sampling_interval_seconds=9.0,
        schema_version=2, provenance_contract_version=1,
    )
    with pytest.raises(ValueError, match="GENERATION_MISMATCH"):
        open_or_create_generation(root, other_sampling, _v2_write_permit=_V2_WRITE_PERMIT)


def test_provenance_artifact_set_rejects_wal_and_uncommitted_vector_tail(tmp_path: Path):
    from persistent_local_index.generation_provenance import artifact_set

    paths = open_or_create_generation(tmp_path / "idx", _spec())
    conn = connect_db(paths)
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.close()
    artifacts, rows, vector_bytes = artifact_set(paths, _spec())
    assert set(artifacts) == {"manifest", "database", "vectors"}
    assert rows == 0 and vector_bytes == 0
    assert not Path(str(paths.database) + "-wal").exists()
    assert not Path(str(paths.database) + "-shm").exists()
    paths.vectors.write_bytes(b"uncommitted-tail")
    with pytest.raises(ValueError, match="PROVENANCE_VECTOR_PREFIX_MISMATCH"):
        artifact_set(paths, _spec())
    paths.vectors.write_bytes(b"")
    Path(str(paths.database) + "-wal").write_bytes(b"stale")
    with pytest.raises(ValueError, match="PROVENANCE_SQLITE_WAL_AMBIGUOUS"):
        artifact_set(paths, _spec())


def test_shared_generation_reader_holds_off_blocking_writer(tmp_path: Path):
    import threading
    import time

    lock_path = tmp_path / "writer.lock"
    lock_path.touch()
    reader_ready = threading.Event()
    release_reader = threading.Event()
    writer_entered = threading.Event()

    def reader():
        with WriterLock.existing_shared(lock_path):
            reader_ready.set()
            release_reader.wait(timeout=2)

    def writer():
        with WriterLock.existing_exclusive(lock_path):
            writer_entered.set()

    reader_thread = threading.Thread(target=reader)
    reader_thread.start()
    assert reader_ready.wait(timeout=2)
    writer_thread = threading.Thread(target=writer)
    writer_thread.start()
    time.sleep(0.05)
    assert not writer_entered.is_set()
    release_reader.set()
    writer_thread.join(timeout=2)
    reader_thread.join(timeout=2)
    assert writer_entered.is_set()


def test_v2_direct_storage_open_refuses_before_creating_root(tmp_path: Path):
    base = _spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    root = tmp_path / "blocked-v2"
    with pytest.raises(ValueError, match="V2_GENERATION_WRITE_GATE_REQUIRED"):
        open_or_create_generation(root, v2)
    assert not root.exists()


def test_v2_partial_generation_is_preserved_and_not_resumed(tmp_path: Path):
    base = _spec()
    spec = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    generation_root = tmp_path / "idx" / "generations" / spec.generation_id
    generation_root.mkdir(parents=True)
    marker = generation_root / "partial-vector-tail"
    marker.write_bytes(b"partial")
    before = marker.read_bytes()
    with pytest.raises(ValueError, match="UNVERIFIED_GENERATION_FOR_RESUME"):
        open_or_create_generation(
            tmp_path / "idx", spec, _v2_write_permit=_V2_WRITE_PERMIT
        )
    assert marker.read_bytes() == before
    assert not (generation_root / "manifest.json").exists()


def test_low_level_v2_mutators_require_internal_write_permit(tmp_path: Path):
    import sqlite3

    base = _spec()
    v2 = build_generation_spec(base.space, schema_version=2, provenance_contract_version=1)
    paths = open_or_create_generation(
        tmp_path / "idx", v2, _v2_write_permit=_V2_WRITE_PERMIT
    )
    snapshot = {p.name: p.read_bytes() for p in (paths.manifest, paths.database, paths.vectors)}
    with pytest.raises(ValueError, match="V2_DATABASE_WRITE_GATE_REQUIRED"):
        connect_db(paths)
    with pytest.raises(ValueError, match="V2_MANIFEST_WRITE_GATE_REQUIRED"):
        write_manifest(paths.manifest, v2, committed_rows=0)
    conn = sqlite3.connect(":memory:")
    with pytest.raises(ValueError, match="V2_VECTOR_RECONCILIATION_GATE_REQUIRED"):
        reconcile_vector_tail(paths, conn, ROW_WIDTH)
    with pytest.raises(ValueError, match="V2_VECTOR_APPEND_GATE_REQUIRED"):
        append_source_segment(
            paths, conn, source_sha256="a" * 64, source_metadata={}, samples=(),
            normalized_vectors=np.zeros((0, 768), dtype=np.float32), expected_dim=768,
        )
    conn.close()
    assert snapshot == {p.name: p.read_bytes() for p in (paths.manifest, paths.database, paths.vectors)}


def test_writable_database_open_refuses_unverified_generation_directory(tmp_path: Path):
    paths = generation_paths(tmp_path / "idx" / "generations" / ("a" * 64))
    with pytest.raises(ValueError, match="UNVERIFIED_GENERATION_DATABASE_WRITE_REFUSED"):
        connect_db(paths)
    assert not paths.root.exists()
