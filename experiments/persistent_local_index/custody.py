"""Shared link-custody and inode-pinned read primitives for local generations.

Centralizes ``O_NOFOLLOW``, ``st_nlink == 1``, and ``(st_dev, st_ino)`` checks
for directory trees, lock preflight, read-only binary/JSON opens, and guarded
read-only SQLite connections across ``search.py``, ``indexer.py``, and
``generation_provenance.py``.
"""
from __future__ import annotations

import errno
import json
import os
from pathlib import Path
import sqlite3
import stat
from typing import BinaryIO

from persistent_local_index.model_space import GenerationSpec
from persistent_local_index.storage import GenerationPaths, generation_paths

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_LINK_ERRNOS = frozenset({errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)})


def _lstat_checked(
    path: Path, code: str, *, kind: str, required: bool
) -> os.stat_result | None:
    if "\x00" in os.fspath(path):
        raise ValueError(f"INDEX_PATH_NUL_REFUSED:{code}")
    try:
        return path.lstat()
    except FileNotFoundError as exc:
        if required:
            raise ValueError(f"INDEX_{kind}_MISSING:{code}:{path}") from exc
        return None
    except OSError as exc:
        raise ValueError(f"INDEX_{kind}_UNREADABLE:{code}:{path}") from exc


def _verify_dir_mode(info: os.stat_result, path: Path, code: str) -> os.stat_result:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"INDEX_NOT_DIRECTORY:{code}:{path}")
    return info


def _verify_regular_single_link_mode(
    info: os.stat_result, path: Path, code: str
) -> os.stat_result:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"INDEX_NOT_REGULAR:{code}:{path}")
    if info.st_nlink != 1:
        raise ValueError(f"INDEX_HARDLINK_REFUSED:{code}:{path}")
    return info


def assert_no_symlink_dir(path: Path, code: str) -> os.stat_result:
    """Require ``path`` to be an existing non-symlink directory."""
    info = _lstat_checked(path, code, kind="DIR", required=True)
    assert info is not None
    return _verify_dir_mode(info, path, code)


def assert_optional_no_symlink_dir(path: Path, code: str) -> os.stat_result | None:
    """Validate ``path`` as a non-symlink directory when present."""
    info = _lstat_checked(path, code, kind="DIR", required=False)
    return None if info is None else _verify_dir_mode(info, path, code)


def assert_regular_single_link(path: Path, code: str) -> os.stat_result:
    """Require ``path`` to be an existing regular file with ``st_nlink == 1``."""
    info = _lstat_checked(path, code, kind="FILE", required=True)
    assert info is not None
    return _verify_regular_single_link_mode(info, path, code)


def assert_optional_regular_single_link(path: Path, code: str) -> os.stat_result | None:
    """Validate ``path`` as a regular single-link file when present."""
    info = _lstat_checked(path, code, kind="FILE", required=False)
    return None if info is None else _verify_regular_single_link_mode(info, path, code)


def _open_fd_nofollow(path: Path, code: str) -> int:
    try:
        resolved_parent = path.parent.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"INDEX_PARENT_UNREADABLE:{code}:{path}") from exc
    parent_fd = os.open(
        os.fspath(resolved_parent),
        os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
    )
    try:
        return os.open(
            path.name,
            os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno in _LINK_ERRNOS:
            raise ValueError(f"INDEX_SYMLINK_REFUSED:{code}:{path}") from exc
        raise ValueError(f"INDEX_FILE_UNREADABLE:{code}:{path}") from exc
    finally:
        os.close(parent_fd)


def _verify_opened_fd(
    fd: int, expected_lstat: os.stat_result, path: Path, code: str
) -> None:
    finfo = os.fstat(fd)
    _verify_regular_single_link_mode(finfo, path, code)
    if (finfo.st_dev, finfo.st_ino) != (expected_lstat.st_dev, expected_lstat.st_ino):
        raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:{code}:{path}")


def open_readonly_binary_nofollow(path: Path, code: str) -> BinaryIO:
    """Open ``path`` read-only with ``O_NOFOLLOW``, ``st_nlink == 1``, and inode pinning."""
    expected_lstat = assert_regular_single_link(path, code)
    assert_no_symlink_dir(path.parent, f"{code}_PARENT")
    fd = _open_fd_nofollow(path, code)
    try:
        _verify_opened_fd(fd, expected_lstat, path, code)
        return os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise


def read_readonly_bytes_nofollow(path: Path, code: str) -> bytes:
    """Read all bytes from ``path`` via :func:`open_readonly_binary_nofollow`."""
    with open_readonly_binary_nofollow(path, code) as handle:
        return handle.read()


def read_readonly_json_nofollow(path: Path, code: str) -> tuple[bytes, object]:
    """Read raw UTF-8 bytes and decoded JSON via :func:`open_readonly_binary_nofollow`."""
    raw = read_readonly_bytes_nofollow(path, code)
    return raw, json.loads(raw.decode("utf-8"))


def validate_provenance_dirs(generation_root: Path) -> None:
    """Validate optional ``provenance/``, ``receipts/``, and ``attestations/`` dirs."""
    provenance_dir = generation_root / "provenance"
    if assert_optional_no_symlink_dir(provenance_dir, "PROVENANCE_DIR") is None:
        return
    assert_optional_no_symlink_dir(provenance_dir / "receipts", "PROVENANCE_RECEIPTS_DIR")
    assert_optional_no_symlink_dir(
        provenance_dir / "attestations", "PROVENANCE_ATTESTATIONS_DIR"
    )


def preflight_generation_locks(
    paths: GenerationPaths, *, include_creation_lock: bool = True
) -> None:
    """Validate generation lock files before entering ``WriterLock``."""
    assert_optional_no_symlink_dir(paths.root.parent, "GENERATIONS_DIR")
    if include_creation_lock:
        assert_optional_regular_single_link(
            paths.root.parent / ".creation.lock", "CREATION_LOCK"
        )
    if assert_optional_no_symlink_dir(paths.root, "GENERATION_ROOT") is not None:
        assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")


def validate_generation_paths_links(paths: GenerationPaths) -> None:
    """Validate directory, lock, artifact, and provenance links for an existing generation."""
    assert_no_symlink_dir(paths.root.parent, "GENERATIONS_DIR")
    assert_optional_regular_single_link(
        paths.root.parent / ".creation.lock", "CREATION_LOCK"
    )
    if assert_optional_no_symlink_dir(paths.root, "GENERATION_ROOT") is None:
        return
    assert_optional_regular_single_link(paths.lock, "WRITER_LOCK")
    assert_optional_regular_single_link(paths.manifest, "MANIFEST")
    assert_optional_regular_single_link(paths.database, "DATABASE")
    assert_optional_regular_single_link(Path(f"{paths.database}-wal"), "DATABASE_WAL")
    assert_optional_regular_single_link(Path(f"{paths.database}-shm"), "DATABASE_SHM")
    assert_optional_regular_single_link(paths.vectors, "VECTORS")
    assert_optional_no_symlink_dir(paths.thumbs, "THUMBS_DIR")
    validate_provenance_dirs(paths.root)


def validate_generation_tree_links(
    index_root: Path, live_spec: GenerationSpec
) -> GenerationPaths:
    """Validate ``index_root``, ``generations/``, locks, artifacts, and provenance dirs."""
    root = Path(index_root)
    assert_no_symlink_dir(root, "INDEX_ROOT")
    generations_dir = root / "generations"
    generation = generation_paths(generations_dir / live_spec.generation_id)
    if assert_optional_no_symlink_dir(generations_dir, "GENERATIONS_DIR") is None:
        return generation
    validate_generation_paths_links(generation)
    return generation


def connect_db_ro_guarded(
    generation: GenerationPaths, *, immutable: bool = False
) -> sqlite3.Connection:
    """Open generation SQLite read-only after enforcing directory and link custody."""
    assert_no_symlink_dir(generation.root, "GENERATION_ROOT")
    expected_db = assert_regular_single_link(generation.database, "DATABASE")
    assert_optional_regular_single_link(Path(f"{generation.database}-wal"), "DATABASE_WAL")
    assert_optional_regular_single_link(Path(f"{generation.database}-shm"), "DATABASE_SHM")
    resolved_db = generation.database.resolve(strict=True)
    after_db = assert_regular_single_link(resolved_db, "DATABASE")
    if (after_db.st_dev, after_db.st_ino) != (expected_db.st_dev, expected_db.st_ino):
        raise ValueError(f"INDEX_FILE_IDENTITY_CHANGED:DATABASE:{generation.database}")
    uri = f"{resolved_db.as_uri()}?mode=ro" + ("&immutable=1" if immutable else "")
    conn = sqlite3.connect(uri, uri=True, isolation_level=None)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA query_only=ON")
        return conn
    except BaseException:
        conn.close()
        raise
