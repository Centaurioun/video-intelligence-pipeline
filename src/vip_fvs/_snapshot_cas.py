"""Private CAS v2 and receipt-index helpers for ``vip_fvs.source_snapshot``.

Kept in a dedicated module to keep ``source_snapshot.py`` complexity bounded
while preserving all public APIs, security invariants, and monkeypatch hooks.
"""
from __future__ import annotations

from collections.abc import Callable
import json
import os
from pathlib import Path
import stat
from typing import Any


def _is_private_regular_file(path: Path) -> bool:
    return path.is_file() and not path.is_symlink()


def _is_private_dir(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def write_private_readonly_file(path: Path, data: bytes, write_all: Callable[[int, bytes], None]) -> None:
    """Create a private ``0o400`` file atomically via ``O_CREAT | O_EXCL | O_NOFOLLOW``."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    try:
        write_all(fd, data)
        os.fchmod(fd, 0o400)
        os.fsync(fd)
    finally:
        os.close(fd)


def read_private_file_capped(path: Path, limit: int, open_nofollow: Callable[[Path], int]) -> bytes:
    """Read up to ``limit`` bytes from a regular non-symlink file."""
    fd = open_nofollow(path)
    try:
        return os.read(fd, limit)
    finally:
        os.close(fd)


def _checked_file_size(item: Path, error_factory: Callable[[str], Exception]) -> int:
    if not _is_private_regular_file(item):
        raise error_factory("SNAPSHOT_STORE_ENTRY_INVALID")
    return item.lstat().st_size


def _sum_regular_files(directory: Path, error_factory: Callable[[str], Exception]) -> int:
    return sum(_checked_file_size(item, error_factory) for item in directory.iterdir())


def _child_dir_bytes(child: Path, error_factory: Callable[[str], Exception]) -> int:
    if not _is_private_dir(child):
        raise error_factory("SNAPSHOT_STORE_ENTRY_INVALID")
    return _sum_regular_files(child, error_factory)


def count_subdirectory_bytes(parent: Path, error_factory: Callable[[str], Exception]) -> int:
    """Sum logical ``st_size`` across a two-level store directory, rejecting symlinks."""
    if not parent.exists():
        return 0
    return sum(_child_dir_bytes(child, error_factory) for child in parent.iterdir())


def read_prior_index_bytes(index_path: Path, open_nofollow: Callable[[Path], int]) -> bytes | None:
    """Return existing receipt-index bytes if present as a regular non-symlink file."""
    if not _is_private_regular_file(index_path):
        return None
    return read_private_file_capped(index_path, 1024 * 1024, open_nofollow)


def _overwrite_readonly_file(path: Path, data: bytes) -> None:
    try:
        path.chmod(0o600)
        path.write_bytes(data)
        path.chmod(0o400)
    except OSError:
        pass


def restore_or_discard_index(
    index_path: Path,
    prior_bytes: bytes | None,
    discard_file: Callable[[Path], None],
    fsync_dir: Callable[[Path], None],
) -> None:
    """Restore previous receipt-index contents or delete newly written index on rollback."""
    if prior_bytes is not None:
        _overwrite_readonly_file(index_path, prior_bytes)
    else:
        discard_file(index_path)
    if index_path.parent.exists():
        fsync_dir(index_path.parent)


def _assert_dir_mode(info: os.stat_result, error_factory: Callable[[str], Exception]) -> None:
    if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) & 0o077:
        raise error_factory("SNAPSHOT_DIRECTORY_PERMISSIONS_UNSAFE")


def _check_one_private_dir(directory: Path, error_factory: Callable[[str], Exception]) -> None:
    try:
        info = directory.lstat()
    except OSError as exc:
        raise error_factory("SNAPSHOT_EVIDENCE_UNREADABLE") from exc
    _assert_dir_mode(info, error_factory)


def check_private_dirs_mode(dirs: list[Path], error_factory: Callable[[str], Exception]) -> None:
    """Verify every directory in ``dirs`` is a non-symlink directory without group/other bits."""
    for directory in dirs:
        _check_one_private_dir(directory, error_factory)


def _read_json_dict(path: Path, limit: int, open_nofollow: Callable[[Path], int]) -> dict[str, Any] | None:
    try:
        raw = read_private_file_capped(path, limit, open_nofollow)
        parsed = json.loads(raw)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


def _extract_snapshot_id(entry: dict[str, Any] | None) -> str | None:
    if entry is None:
        return None
    snapshot_id = entry.get("snapshot_id")
    return snapshot_id if isinstance(snapshot_id, str) else None


def lookup_index_snapshot_id(idx_path: Path, open_nofollow: Callable[[Path], int]) -> str | None:
    """Read a receipt index pointer and return its ``snapshot_id`` or ``None``."""
    if not _is_private_regular_file(idx_path):
        return None
    entry = _read_json_dict(idx_path, 64 * 1024, open_nofollow)
    return _extract_snapshot_id(entry)


def manifest_matches_identity(
    manifest_path: Path,
    expected_identity: tuple[str, str, str, str | None],
    open_nofollow: Callable[[Path], int],
) -> bool:
    """Inspect only small manifest metadata to pre-filter legacy v1 candidates."""
    manifest = _read_json_dict(manifest_path, 1024 * 1024, open_nofollow)
    if manifest is None:
        return False
    return (
        manifest.get("source_locator"),
        manifest.get("snapshot_sha256"),
        manifest.get("authorization_id"),
        manifest.get("source_revision_id"),
    ) == expected_identity
