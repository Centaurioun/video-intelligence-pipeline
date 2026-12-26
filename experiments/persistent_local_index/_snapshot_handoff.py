"""Frozen snapshot-handoff contract between orchestrators and the persistent indexer."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import stat

_SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")


def _validate_non_bool_int(value: object, code: str, *, non_negative: bool = False) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(code)
    if non_negative and value < 0:
        raise ValueError(code)


@dataclass(frozen=True)
class VerifiedSourceSnapshot:
    """Verified private snapshot plus captured T_obs locator metadata."""

    snapshot_path: Path
    source_path: Path
    source_sha256: str
    last_observed_size: int
    last_observed_mtime_ns: int
    last_observed_at: str

    def __post_init__(self) -> None:
        if not isinstance(self.snapshot_path, Path):
            raise ValueError("VERIFIED_SNAPSHOT_PATH_INVALID")
        if not isinstance(self.source_path, Path):
            raise ValueError("VERIFIED_SNAPSHOT_SOURCE_PATH_INVALID")
        if not isinstance(self.source_sha256, str) or _SHA256_RE.fullmatch(self.source_sha256) is None:
            raise ValueError("VERIFIED_SNAPSHOT_SHA256_INVALID")
        _validate_non_bool_int(self.last_observed_size, "VERIFIED_SNAPSHOT_SIZE_INVALID", non_negative=True)
        _validate_non_bool_int(self.last_observed_mtime_ns, "VERIFIED_SNAPSHOT_MTIME_INVALID")
        if not isinstance(self.last_observed_at, str) or not self.last_observed_at:
            raise ValueError("VERIFIED_SNAPSHOT_OBSERVED_AT_INVALID")


def _validate_snapshot_parent_nofollow(parent: Path) -> None:
    try:
        parent_info = parent.lstat()
    except OSError as exc:
        raise ValueError("VERIFIED_SNAPSHOT_UNREADABLE") from exc
    if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_PARENT_INVALID")


def _validate_snapshot_file_nofollow(snapshot_path: Path) -> None:
    _validate_snapshot_parent_nofollow(snapshot_path.parent)
    try:
        info = snapshot_path.lstat()
    except OSError as exc:
        raise ValueError("VERIFIED_SNAPSHOT_UNREADABLE") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_SYMLINK_REFUSED")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_NOT_REGULAR_FILE")
    if info.st_nlink != 1:
        raise ValueError("VERIFIED_SNAPSHOT_HARDLINK_REFUSED")


def validate_verified_snapshot(
    snapshot: object,
    expected_source_path: Path,
) -> VerifiedSourceSnapshot:
    """Validate handoff type, locator binding, and non-symlink regular snapshot file."""
    if not isinstance(snapshot, VerifiedSourceSnapshot):
        raise ValueError("VERIFIED_SNAPSHOT_INVALID_TYPE")
    if snapshot.source_path != Path(expected_source_path):
        raise ValueError("VERIFIED_SNAPSHOT_SOURCE_PATH_MISMATCH")
    _validate_snapshot_file_nofollow(snapshot.snapshot_path)
    return snapshot


def reject_directory_locator(input_path: Path) -> None:
    """Reject directory inputs without following symlinks or failing on missing locators."""
    try:
        info = Path(input_path).lstat()
    except OSError:
        return
    if stat.S_ISDIR(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_DIRECTORY_INPUT_REFUSED")


__all__ = [
    "VerifiedSourceSnapshot",
    "reject_directory_locator",
    "validate_verified_snapshot",
]
