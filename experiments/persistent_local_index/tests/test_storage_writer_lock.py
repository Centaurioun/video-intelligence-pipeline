"""WriterLock concurrency, filesystem boundary, and file-descriptor safety tests."""
from __future__ import annotations

import errno
import os
from pathlib import Path
import stat
import subprocess
import sys
import threading
import time
from types import SimpleNamespace

import pytest

from persistent_local_index.model_space import SemanticSpace, build_generation_spec
import persistent_local_index.storage as storage_module
from persistent_local_index.storage import (
    GenerationPaths,
    WriterLock,
    open_or_create_generation,
)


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


@pytest.fixture()
def paths(tmp_path: Path) -> GenerationPaths:
    return open_or_create_generation(tmp_path / "idx", build_generation_spec(_space()))


def _assert_factories_refuse(factories, target: Path, match: str) -> None:
    for factory in factories:
        with pytest.raises(ValueError, match=match):
            with factory(target):
                pass


def _assert_enter_error_closes_fds(
    lock_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    setup_fn,
    expected_error: tuple[type[Exception], str],
) -> None:
    real_open = os.open
    real_close = os.close
    opened_fds: list[int] = []
    closed_fds: list[int] = []

    def tracked_open(*args, **kwargs):
        fd = real_open(*args, **kwargs)
        opened_fds.append(fd)
        return fd

    def tracked_close(fd):
        closed_fds.append(fd)
        return real_close(fd)

    exc_type, match_regex = expected_error
    with monkeypatch.context() as m:
        m.setattr(storage_module.os, "open", tracked_open)
        m.setattr(storage_module.os, "close", tracked_close)
        setup_fn(m)
        lock = WriterLock(lock_path)
        with pytest.raises(exc_type, match=match_regex):
            lock.__enter__()
        assert lock._fd is None
    assert len(opened_fds) >= 1
    assert sorted(opened_fds) == sorted(closed_fds)


def _patch_non_dir_fstat(m: pytest.MonkeyPatch, handler, *, fail_flock_message: str) -> None:
    real_fstat = os.fstat
    m.setattr(
        storage_module.fcntl,
        "flock",
        lambda *a, **k: pytest.fail(fail_flock_message),
    )

    def wrapped_fstat(fd):
        info = real_fstat(fd)
        if not stat.S_ISDIR(info.st_mode):
            return handler(info)
        return info

    m.setattr(storage_module.os, "fstat", wrapped_fstat)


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


def test_writer_lock_rejects_existing_symlink_without_modifying_sentinel(tmp_path: Path):
    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_bytes(b"untouched-sentinel")
    before_bytes = sentinel.read_bytes()
    before_mtime_ns = sentinel.stat().st_mtime_ns

    lock_link = tmp_path / "writer.lock"
    lock_link.symlink_to(sentinel)

    _assert_factories_refuse(
        (
            WriterLock,
            WriterLock.blocking_exclusive,
            WriterLock.existing_shared,
            WriterLock.existing_exclusive,
        ),
        lock_link,
        "WRITER_LOCK_SYMLINK_REFUSED",
    )

    assert sentinel.read_bytes() == before_bytes
    assert sentinel.stat().st_mtime_ns == before_mtime_ns


def test_writer_lock_rejects_dangling_symlink_without_creating_target(tmp_path: Path):
    missing_target = tmp_path / "missing_target.txt"
    lock_link = tmp_path / "writer.lock"
    lock_link.symlink_to(missing_target)

    _assert_factories_refuse(
        (
            WriterLock,
            WriterLock.blocking_exclusive,
            WriterLock.existing_shared,
            WriterLock.existing_exclusive,
        ),
        lock_link,
        "WRITER_LOCK_SYMLINK_REFUSED",
    )

    assert not missing_target.exists()
    assert not missing_target.is_symlink()


def test_writer_lock_rejects_symlink_parent_directory(tmp_path: Path):
    real_dir = tmp_path / "real_dir"
    real_dir.mkdir()
    sentinel = real_dir / "writer.lock"
    sentinel.write_bytes(b"parent-sentinel")

    sym_dir = tmp_path / "sym_dir"
    sym_dir.symlink_to(real_dir, target_is_directory=True)
    _assert_factories_refuse(
        (WriterLock, WriterLock.existing_shared, WriterLock.existing_exclusive),
        sym_dir / "writer.lock",
        "WRITER_LOCK_SYMLINK_PARENT",
    )
    assert sentinel.read_bytes() == b"parent-sentinel"

    dangling_parent = tmp_path / "dangling_parent"
    missing_dir = tmp_path / "nonexistent_dir"
    dangling_parent.symlink_to(missing_dir)
    _assert_factories_refuse((WriterLock,), dangling_parent / "writer.lock", "WRITER_LOCK_SYMLINK_PARENT")
    assert not missing_dir.exists()

    file_parent = tmp_path / "not_a_dir"
    file_parent.write_bytes(b"file")
    _assert_factories_refuse(
        (WriterLock, WriterLock.existing_shared),
        file_parent / "writer.lock",
        "WRITER_LOCK_PARENT_NOT_DIRECTORY",
    )


def test_writer_lock_rejects_nonregular_targets_fifo_and_directory(tmp_path: Path):
    dir_target = tmp_path / "lock_dir"
    dir_target.mkdir()
    _assert_factories_refuse(
        (WriterLock, WriterLock.existing_shared, WriterLock.existing_exclusive),
        dir_target,
        "WRITER_LOCK_NOT_REGULAR",
    )

    fifo_target = tmp_path / "lock_fifo"
    os.mkfifo(fifo_target)
    _assert_factories_refuse(
        (WriterLock, WriterLock.existing_shared, WriterLock.existing_exclusive),
        fifo_target,
        "WRITER_LOCK_NOT_REGULAR",
    )

    for bad_path in (Path("/"), Path("."), Path("bad\x00lock")):
        _assert_factories_refuse((WriterLock,), bad_path, "WRITER_LOCK_NOT_REGULAR")


def test_writer_lock_rejects_hardlink_target(tmp_path: Path):
    original = tmp_path / "original.lock"
    original.write_bytes(b"orig")
    hardlink = tmp_path / "writer.lock"
    os.link(original, hardlink)

    _assert_factories_refuse(
        (WriterLock, WriterLock.existing_shared, WriterLock.existing_exclusive),
        hardlink,
        "WRITER_LOCK_HARDLINK_REFUSED",
    )


def test_writer_lock_fails_explicitly_when_o_nofollow_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    lock_path = tmp_path / "writer.lock"
    monkeypatch.delattr(storage_module.os, "O_NOFOLLOW", raising=False)
    with pytest.raises(RuntimeError, match="WRITER_LOCK_O_NOFOLLOW_UNAVAILABLE"):
        with WriterLock(lock_path):
            pass
    assert not lock_path.exists()

    monkeypatch.setattr(storage_module.os, "O_NOFOLLOW", 0, raising=False)
    with pytest.raises(RuntimeError, match="WRITER_LOCK_O_NOFOLLOW_UNAVAILABLE"):
        with WriterLock(lock_path):
            pass
    assert not lock_path.exists()


def test_writer_lock_releases_opened_fd_on_all_enter_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    lock_path = tmp_path / "writer.lock"
    lock_path.touch()
    real_flock = storage_module.fcntl.flock

    cases = (
        (
            lambda m: _patch_non_dir_fstat(
                m,
                lambda _info: (_ for _ in ()).throw(OSError(errno.EIO, "fstat boom")),
                fail_flock_message="flock must not run when fstat fails",
            ),
            (OSError, "fstat boom"),
        ),
        (
            lambda m: _patch_non_dir_fstat(
                m,
                lambda _info: SimpleNamespace(st_mode=stat.S_IFIFO | 0o644, st_nlink=1),
                fail_flock_message="flock must not run on non-regular fd",
            ),
            (ValueError, "WRITER_LOCK_NOT_REGULAR"),
        ),
        (
            lambda m: _patch_non_dir_fstat(
                m,
                lambda info: SimpleNamespace(st_mode=info.st_mode, st_nlink=2),
                fail_flock_message="flock must not run on hardlinked fd",
            ),
            (ValueError, "WRITER_LOCK_HARDLINK_REFUSED"),
        ),
        (
            lambda m: m.setattr(
                storage_module.fcntl,
                "flock",
                lambda _fd, _op: (_ for _ in ()).throw(
                    BlockingIOError(errno.EAGAIN, "Resource temporarily unavailable")
                ),
            ),
            (RuntimeError, "^CONCURRENT_WRITER$"),
        ),
        (
            lambda m: m.setattr(
                storage_module.fcntl,
                "flock",
                lambda _fd, _op: (_ for _ in ()).throw(
                    OSError(errno.EIO, "unexpected flock io error")
                ),
            ),
            (OSError, "unexpected flock io error"),
        ),
    )
    for setup_fn, expected_error in cases:
        _assert_enter_error_closes_fds(lock_path, monkeypatch, setup_fn, expected_error)

    assert real_flock is storage_module.fcntl.flock
    with WriterLock(lock_path):
        pass


def test_writer_lock_missing_create_false_blocking_mode_and_reentry(tmp_path: Path):
    missing_lock = tmp_path / "missing_dir" / "writer.lock"
    _assert_factories_refuse(
        (WriterLock.existing_shared, WriterLock.existing_exclusive),
        missing_lock,
        "GENERATION_LOCK_MISSING",
    )
    assert not missing_lock.parent.exists()

    existing_dir_missing_lock = tmp_path / "existing" / "writer.lock"
    existing_dir_missing_lock.parent.mkdir()
    _assert_factories_refuse(
        (WriterLock.existing_shared, WriterLock.existing_exclusive),
        existing_dir_missing_lock,
        "GENERATION_LOCK_MISSING",
    )
    assert not existing_dir_missing_lock.exists()

    blocking_path = tmp_path / "blocking.lock"
    entered = threading.Event()
    blocked_entered = threading.Event()
    release_first = threading.Event()

    def holder():
        with WriterLock(blocking_path):
            entered.set()
            release_first.wait(timeout=2)

    def waiter():
        assert entered.wait(timeout=2)
        with WriterLock.blocking_exclusive(blocking_path):
            blocked_entered.set()

    t1 = threading.Thread(target=holder)
    t2 = threading.Thread(target=waiter)
    t1.start()
    t2.start()
    assert entered.wait(timeout=2)
    time.sleep(0.05)
    assert not blocked_entered.is_set()
    release_first.set()
    t1.join(timeout=2)
    t2.join(timeout=2)
    assert blocked_entered.is_set()

    reusable = WriterLock(blocking_path)
    with reusable:
        pass
    with reusable:
        pass
    with WriterLock.existing_exclusive(blocking_path):
        pass
    with WriterLock.existing_shared(blocking_path):
        pass


def test_shared_generation_reader_holds_off_blocking_writer(tmp_path: Path):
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
