"""Low-level publication directory, pointer, and atomic file storage helpers."""
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

from ._personal_library_streaming import DEFAULT_MAX_RECORD_BYTES, read_regular_file
from ._personal_publication_records import validate_digest
from .personal_library_registry import LibraryId


def _require(condition: bool, code: str) -> None:
    if not condition:
        raise ValueError(code)


def _require_not_symlink(path: Path) -> None:
    _require(not path.is_symlink(), "PUBLICATION_LINK")


def _existing_non_symlink(path: Path) -> bool:
    _require_not_symlink(path)
    return os.path.lexists(path)


def fstat_tuple(path: Path) -> tuple[int, int, int, int, int]:
    """Validate a regular, non-symlinked, single-link file and return its stat tuple."""
    _require_not_symlink(path)
    _require(path.resolve(strict=True) == path.absolute(), "PUBLICATION_LINK")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        meta = os.fstat(fd)
    finally:
        os.close(fd)
    _require(stat.S_ISREG(meta.st_mode), "PUBLICATION_METADATA")
    _require(meta.st_nlink == 1, "PUBLICATION_METADATA")
    return (meta.st_dev, meta.st_ino, meta.st_size, meta.st_mtime_ns, meta.st_ctime_ns)


def directory_for_library(index: Path, library_id: str) -> Path:
    """Resolve and symlink-check the publication directory for a library."""
    LibraryId(library_id)
    _require_not_symlink(index)
    directory = index.resolve(strict=True) / library_id
    _require_not_symlink(directory)
    return directory


def sync_directory(directory: Path) -> None:
    """Fsync a non-symlinked directory."""
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _replace_or_check_immutable(path: Path, temp: Path, raw: bytes, immutable: bool) -> None:
    if immutable and os.path.lexists(path):
        existing = read_regular_file(path, max(DEFAULT_MAX_RECORD_BYTES, len(raw)))
        _require(existing == raw, "GENERATION_COLLISION")
        return
    _require_not_symlink(path)
    os.replace(temp, path)


def store_atomic(path: Path, raw: bytes, *, immutable: bool = False) -> None:
    """Atomically write raw bytes to path with fsync and optional immutability check."""
    _require_not_symlink(path)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
            _replace_or_check_immutable(path, temp, raw, immutable)
        finally:
            temp.unlink(missing_ok=True)
    sync_directory(path.parent)


def switch_current_pointer(directory: Path, digest: str) -> None:
    """Atomically update the library current pointer file."""
    store_atomic(directory / "current", digest.encode("ascii"))


def read_current_digest(directory: Path) -> str:
    """Read and validate the 64-hex digest from the current pointer file."""
    raw = read_regular_file(directory / "current", 4096)
    _require(len(raw) == 64, "GENERATION_DIGEST_INVALID")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as exc:
        raise ValueError("GENERATION_DIGEST_INVALID") from exc
    return validate_digest(text)


def read_current_record_token(index: Path, library_id: str) -> str | None:
    """Return the validated 64-hex current record_sha256 token, or None if absent."""
    LibraryId(library_id)
    if not _existing_non_symlink(index):
        return None
    directory = directory_for_library(index, library_id)
    if not _existing_non_symlink(directory):
        return None
    if not _existing_non_symlink(directory / "current"):
        return None
    return read_current_digest(directory)


def read_current_for_publish(directory: Path) -> str | None:
    """Read the current pointer for CAS comparison during publish."""
    current_path = directory / "current"
    _require_not_symlink(current_path)
    try:
        return read_current_digest(directory)
    except FileNotFoundError:
        _require_not_symlink(current_path)
        return None


def resolve_load_target(
    directory: Path,
    digest: str | None,
) -> tuple[str, tuple[int, int, int, int, int] | None]:
    """Resolve the target record token and optional current-pointer stat tuple."""
    if digest is None:
        current_stat = fstat_tuple(directory / "current")
        return read_current_digest(directory), current_stat
    return validate_digest(digest), None
