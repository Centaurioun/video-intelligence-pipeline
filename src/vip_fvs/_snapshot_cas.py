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


def count_subdirectory_bytes(parent: Path, error_factory: Callable[[str], Exception]) -> int:
    """Sum logical ``st_size`` across a two-level store directory, rejecting symlinks."""
    if not parent.exists():
        return 0
    total = 0
    for child in parent.iterdir():
        if child.is_symlink() or not child.is_dir():
            raise error_factory("SNAPSHOT_STORE_ENTRY_INVALID")
        total += _sum_regular_files(child, error_factory)
    return total


def _sum_regular_files(directory: Path, error_factory: Callable[[str], Exception]) -> int:
    subtotal = 0
    for item in directory.iterdir():
        if item.is_symlink() or not item.is_file():
            raise error_factory("SNAPSHOT_STORE_ENTRY_INVALID")
        subtotal += item.lstat().st_size
    return subtotal


def read_prior_index_bytes(index_path: Path, open_nofollow: Callable[[Path], int]) -> bytes | None:
    """Return existing receipt-index bytes if present as a regular non-symlink file."""
    if not index_path.is_file() or index_path.is_symlink():
        return None
    return read_private_file_capped(index_path, 1024 * 1024, open_nofollow)


def restore_or_discard_index(
    index_path: Path,
    prior_bytes: bytes | None,
    discard_file: Callable[[Path], None],
    fsync_dir: Callable[[Path], None],
) -> None:
    """Restore previous receipt-index contents or delete newly written index on rollback."""
    if prior_bytes is not None:
        try:
            index_path.chmod(0o600)
            index_path.write_bytes(prior_bytes)
            index_path.chmod(0o400)
        except OSError:
            pass
    else:
        discard_file(index_path)
    if index_path.parent.exists():
        fsync_dir(index_path.parent)


def check_private_dirs_mode(dirs: list[Path], error_factory: Callable[[str], Exception]) -> None:
    """Verify every directory in ``dirs`` is a non-symlink directory without group/other bits."""
    for directory in dirs:
        try:
            info = directory.lstat()
        except OSError as exc:
            raise error_factory("SNAPSHOT_EVIDENCE_UNREADABLE") from exc
        if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) & 0o077:
            raise error_factory("SNAPSHOT_DIRECTORY_PERMISSIONS_UNSAFE")


def lookup_index_snapshot_id(idx_path: Path, open_nofollow: Callable[[Path], int]) -> str | None:
    """Read a receipt index pointer and return its ``snapshot_id`` or ``None``."""
    if not idx_path.is_file() or idx_path.is_symlink():
        return None
    try:
        raw = read_private_file_capped(idx_path, 64 * 1024, open_nofollow)
        entry = json.loads(raw)
    except (OSError, UnicodeError, json.JSONDecodeError, Exception):
        return None
    if isinstance(entry, dict) and isinstance(entry.get("snapshot_id"), str):
        return entry["snapshot_id"]
    return None


def manifest_matches_identity(
    manifest_path: Path,
    expected_identity: tuple[str, str, str, str | None],
    open_nofollow: Callable[[Path], int],
) -> bool:
    """Inspect only small manifest metadata to pre-filter legacy v1 candidates."""
    try:
        raw = read_private_file_capped(manifest_path, 1024 * 1024, open_nofollow)
        manifest = json.loads(raw)
    except Exception:
        return False
    if not isinstance(manifest, dict):
        return False
    return (
        manifest.get("source_locator"),
        manifest.get("snapshot_sha256"),
        manifest.get("authorization_id"),
        manifest.get("source_revision_id"),
    ) == expected_identity
