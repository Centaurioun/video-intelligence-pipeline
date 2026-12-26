"""Frozen snapshot-handoff contract between orchestrators and the persistent indexer."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import stat

_SHA256_RE = re.compile(r"\A[0-9a-f]{64}\Z")


def _require_path(value: object, code: str) -> None:
    if not isinstance(value, Path):
        raise ValueError(code)


def _require_sha256(value: object) -> None:
    if not isinstance(value, str) or _SHA256_RE.fullmatch(value) is None:
        raise ValueError("VERIFIED_SNAPSHOT_SHA256_INVALID")


def _require_non_empty_str(value: object, code: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(code)


def _validate_non_bool_int(value: object, code: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(code)


def _validate_non_negative_int(value: object, code: str) -> None:
    _validate_non_bool_int(value, code)
    if value < 0:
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
        _require_path(self.snapshot_path, "VERIFIED_SNAPSHOT_PATH_INVALID")
        _require_path(self.source_path, "VERIFIED_SNAPSHOT_SOURCE_PATH_INVALID")
        _require_sha256(self.source_sha256)
        _validate_non_negative_int(self.last_observed_size, "VERIFIED_SNAPSHOT_SIZE_INVALID")
        _validate_non_bool_int(self.last_observed_mtime_ns, "VERIFIED_SNAPSHOT_MTIME_INVALID")
        _require_non_empty_str(self.last_observed_at, "VERIFIED_SNAPSHOT_OBSERVED_AT_INVALID")


def _lstat_snapshot_path(path: Path) -> os.stat_result:
    try:
        return path.lstat()
    except OSError as exc:
        raise ValueError("VERIFIED_SNAPSHOT_UNREADABLE") from exc


def _validate_snapshot_parent_nofollow(parent: Path) -> None:
    parent_info = _lstat_snapshot_path(parent)
    if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_PARENT_INVALID")


def _check_regular_single_link(info: os.stat_result) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_SYMLINK_REFUSED")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_NOT_REGULAR_FILE")
    if info.st_nlink != 1:
        raise ValueError("VERIFIED_SNAPSHOT_HARDLINK_REFUSED")


def _validate_snapshot_file_nofollow(snapshot_path: Path) -> None:
    _validate_snapshot_parent_nofollow(snapshot_path.parent)
    _check_regular_single_link(_lstat_snapshot_path(snapshot_path))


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


def prepare_verified_snapshot_entry(
    video: Path,
    verified_snapshot: VerifiedSourceSnapshot | None,
) -> Path:
    """Validate an optional snapshot handoff and return the path used for failure sizing."""
    if verified_snapshot is None:
        return video
    validate_verified_snapshot(verified_snapshot, video)
    return verified_snapshot.snapshot_path


def validate_verified_snapshot_for_inputs(
    input_path: Path,
    verified_snapshot: VerifiedSourceSnapshot | None,
) -> None:
    """Validate snapshot handoff and reject directory inputs when a snapshot is supplied."""
    if verified_snapshot is None:
        return
    validate_verified_snapshot(verified_snapshot, input_path)
    reject_directory_locator(input_path)


__all__ = [
    "VerifiedSourceSnapshot",
    "prepare_verified_snapshot_entry",
    "reject_directory_locator",
    "validate_verified_snapshot",
    "validate_verified_snapshot_for_inputs",
]
