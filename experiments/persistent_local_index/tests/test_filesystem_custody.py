"""Focused regression coverage for persistent-index filesystem custody."""
from __future__ import annotations

from dataclasses import replace
import os
import signal
import sys
import tempfile
from pathlib import Path

import pytest

from persistent_local_index.model_space import build_generation_spec, write_manifest
from persistent_local_index.storage import (
    WriterLock,
    GenerationPaths,
    append_source_segment,
    connect_db,
    generation_paths,
    _open_generation_staging_child,
    open_or_create_generation,
    reconcile_vector_tail,
    read_committed_counts,
)
import persistent_local_index._filesystem_custody as custody
from persistent_local_index._filesystem_custody import (
    _open_vectors_writable,
    _reject_acl_fd,
)
from test_storage import (
    ROW_WIDTH, _darwin_acl, _meta, _samples, _space, _spec, _vectors,
)


@pytest.fixture()
def paths(tmp_path: Path) -> GenerationPaths:
    return open_or_create_generation(tmp_path / "index", _spec())


def test_acl_absence_and_inspection_errors_are_platform_specific(monkeypatch, tmp_path: Path):
    import persistent_local_index._filesystem_custody as storage

    if sys.platform == "darwin":
        fixture = tmp_path / "acl-free-file"
        fixture.write_bytes(b"synthetic")
        fd = os.open(fixture, os.O_RDONLY)
        try:
            _reject_acl_fd(fd, "devnull", directory=False)
        finally:
            os.close(fd)
    elif sys.platform.startswith("linux"):
        monkeypatch.setattr(custody.sys, "platform", "linux")

        def absent(_fd, _name):
            raise OSError(getattr(storage.errno, "ENODATA", 61), "absent")

        monkeypatch.setattr(storage.os, "getxattr", absent, raising=False)
        _reject_acl_fd(10, "linux-absent", directory=True)

        def unavailable(_fd, _name):
            raise OSError(custody.errno.EOPNOTSUPP, "unsupported")

        monkeypatch.setattr(storage.os, "getxattr", unavailable, raising=False)
        with pytest.raises(ValueError, match="INSPECTION_UNAVAILABLE"):
            _reject_acl_fd(10, "linux-unsupported", directory=True)
    else:
        pytest.skip("ACL behavior is qualified only for Darwin and Linux POSIX ACLs")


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
def test_source_snapshot_staging_refuses_inherited_acl_before_child_creation(
    tmp_path: Path,
):
    root = tmp_path / "idx"
    generation = open_or_create_generation(root, _spec())
    os.chmod(generation.staging, 0o700)
    _darwin_acl(
        generation.staging,
        "everyone allow add_file,delete_child,search,directory_inherit,file_inherit",
    )

    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT:staging"):
        _open_generation_staging_child(generation, "source-synthetic", create=True)

    assert not (generation.staging / "source-synthetic").exists()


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


def test_darwin_acl_native_error_and_resource_cleanup(monkeypatch):
    import ctypes
    import persistent_local_index._filesystem_custody as storage

    class NativeCall:
        def __init__(self, callback):
            self.callback = callback

        def __call__(self, *args):
            return self.callback(*args)

    freed = []
    get_acl = NativeCall(lambda _fd, _kind: 0x1234)
    free_acl = NativeCall(lambda acl: freed.append(acl) or 0)
    fake_libc = type("Libc", (), {"acl_get_fd_np": get_acl, "acl_free": free_acl})()
    monkeypatch.setattr(custody.sys, "platform", "darwin")
    monkeypatch.setattr(storage.ctypes, "CDLL", lambda *_args, **_kwargs: fake_libc)
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        _reject_acl_fd(10, "native-present", directory=False)
    assert freed == [0x1234]

    def permission_error(_fd, _kind):
        ctypes.set_errno(custody.errno.EACCES)
        return None

    fake_libc.acl_get_fd_np = NativeCall(permission_error)
    with pytest.raises(ValueError, match="INSPECTION_UNAVAILABLE"):
        _reject_acl_fd(10, "native-error", directory=True)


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


def test_darwin_missing_native_acl_interface_fails_closed(monkeypatch):
    import persistent_local_index._filesystem_custody as storage

    monkeypatch.setattr(custody.sys, "platform", "darwin")
    monkeypatch.setattr(storage.ctypes, "CDLL", lambda *_args, **_kwargs: object())
    with pytest.raises(ValueError, match="INSPECTION_UNAVAILABLE"):
        _reject_acl_fd(10, "native-missing", directory=False)


def test_darwin_tmp_alias_is_accepted_when_root_is_canonicalized():
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="vip-c-alias-") as temp_root:
        index_root = Path(temp_root) / "idx"
        paths = open_or_create_generation(index_root, _spec())

        assert paths.root.is_dir()
        canonical_tmp = Path("/tmp").resolve()
        assert paths.root.is_relative_to(canonical_tmp)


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


@pytest.mark.parametrize("mode", [0o770, 0o777])
def test_group_or_world_writable_index_root_is_refused(tmp_path: Path, mode: int):
    index_root = tmp_path / "idx"
    open_or_create_generation(index_root, _spec())
    index_root.chmod(mode)

    with pytest.raises(ValueError, match="INDEX_DIRECTORY_UNSAFE"):
        open_or_create_generation(index_root, _spec())


def test_group_or_world_writable_manifest_is_refused(tmp_path: Path):
    index_root = tmp_path / "idx"
    paths = open_or_create_generation(index_root, _spec())
    paths.manifest.chmod(0o666)

    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:manifest.json"):
        open_or_create_generation(index_root, _spec())


def test_group_or_world_writable_vector_artifact_is_refused(paths: GenerationPaths):
    paths.vectors.chmod(0o666)
    conn = connect_db(paths)
    try:
        with pytest.raises(ValueError, match="VECTOR_ARTIFACT_UNSAFE"):
            reconcile_vector_tail(paths, conn, ROW_WIDTH)
    finally:
        conn.close()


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


def test_linux_present_posix_acl_refuses(monkeypatch):
    import persistent_local_index._filesystem_custody as storage

    monkeypatch.setattr(custody.sys, "platform", "linux")
    monkeypatch.setattr(
        storage.os, "getxattr", lambda _fd, _name: b"synthetic acl", raising=False
    )
    with pytest.raises(ValueError, match="INDEX_ACL_PRESENT"):
        _reject_acl_fd(10, "linux-present", directory=False)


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


def test_owner_controlled_readable_index_root_remains_usable(tmp_path: Path):
    index_root = tmp_path / "idx"
    open_or_create_generation(index_root, _spec())
    index_root.chmod(0o750)

    assert open_or_create_generation(index_root, _spec()).root.is_dir()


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
    real_open_generation = custody._open_generation_directory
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
        custody, "_open_generation_directory", open_then_replace_generation
    )
    assert reconcile_vector_tail(paths, conn, ROW_WIDTH) == (0, 0)
    assert sentinel.read_bytes() == original
    assert (moved_generation / "vectors.f32").read_bytes() == b""
    conn.close()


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


def test_untrusted_writable_ancestor_above_private_index_root_is_refused(tmp_path: Path):
    unsafe_parent = tmp_path / "unsafe-parent"
    index_root = unsafe_parent / "private-index"
    index_root.mkdir(parents=True)
    unsafe_parent.chmod(0o777)

    with pytest.raises(ValueError, match="INDEX_DIRECTORY_UNSAFE:.*ANCESTOR_CUSTODY"):
        open_or_create_generation(index_root, _spec())
    assert list(index_root.iterdir()) == []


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


def test_writable_database_open_refuses_unverified_generation_directory(tmp_path: Path):
    paths = generation_paths(tmp_path / "idx" / "generations" / ("a" * 64))
    with pytest.raises(ValueError, match="UNVERIFIED_GENERATION_DATABASE_WRITE_REFUSED"):
        connect_db(paths)
    assert not paths.root.exists()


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


@pytest.mark.parametrize("mode", [0o660, 0o606], ids=["group-write", "world-write"])
def test_connect_db_refuses_writable_existing_database_before_sqlite(
    paths: GenerationPaths, monkeypatch, mode: int,
):
    import persistent_local_index.storage as storage_module

    original = paths.database.read_bytes()
    os.chmod(paths.database, mode)
    calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(storage_module.sqlite3, "connect", lambda *args, **kwargs: calls.append(args))

    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:index.sqlite"):
        connect_db(paths)

    assert calls == []
    assert paths.database.read_bytes() == original
    assert paths.database.stat().st_mode & 0o777 == mode


@pytest.mark.parametrize("mode", [0o660, 0o606], ids=["group-write", "world-write"])
def test_writer_lock_refuses_writable_existing_lock_before_flock(
    paths: GenerationPaths, monkeypatch, mode: int,
):
    import persistent_local_index.storage as storage_module

    original = paths.lock.read_bytes()
    os.chmod(paths.lock, mode)
    calls: list[int] = []
    monkeypatch.setattr(storage_module.fcntl, "flock", lambda fd, operation: calls.append(fd))

    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:writer.lock"):
        with WriterLock(paths.lock):
            pytest.fail("unsafe lock must be refused before acquisition")

    assert calls == []
    assert paths.lock.read_bytes() == original
    assert paths.lock.stat().st_mode & 0o777 == mode


def test_owner_writable_artifacts_and_traversable_generation_remain_supported(paths: GenerationPaths):
    os.chmod(paths.root, 0o755)
    os.chmod(paths.database, 0o644)
    os.chmod(paths.lock, 0o644)

    conn = connect_db(paths)
    conn.close()
    with WriterLock(paths.lock):
        pass


def test_database_permission_refusal_closes_opened_artifact_descriptor(
    paths: GenerationPaths, monkeypatch,
):
    import persistent_local_index._filesystem_custody as custody_module

    os.chmod(paths.database, 0o660)
    opened: list[int] = []
    original_open = custody_module.os.open

    def capture_open(name, flags, *args, **kwargs):
        fd = original_open(name, flags, *args, **kwargs)
        if name == "index.sqlite":
            opened.append(fd)
        return fd

    monkeypatch.setattr(custody_module.os, "open", capture_open)
    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:index.sqlite"):
        connect_db(paths)

    assert len(opened) == 1
    with pytest.raises(OSError):
        os.fstat(opened[0])


def test_lock_permission_refusal_closes_opened_artifact_descriptor(
    paths: GenerationPaths, monkeypatch,
):
    import persistent_local_index.storage as storage_module

    os.chmod(paths.lock, 0o660)
    opened: list[int] = []
    original_open = storage_module.os.open

    def capture_open(name, flags, *args, **kwargs):
        fd = original_open(name, flags, *args, **kwargs)
        if name == str(paths.lock):
            opened.append(fd)
        return fd

    monkeypatch.setattr(storage_module.os, "open", capture_open)
    with pytest.raises(ValueError, match="INDEX_ARTIFACT_UNSAFE:writer.lock"):
        with WriterLock(paths.lock):
            pytest.fail("unsafe lock must be refused before acquisition")

    assert len(opened) == 1
    with pytest.raises(OSError):
        os.fstat(opened[0])
