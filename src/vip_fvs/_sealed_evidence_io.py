"""Atomic, O_NOFOLLOW sealed evidence JSON writer."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from ._preview_posix_io import (
    check_parent_components_no_symlink,
    read_regular_file_nofollow,
)


def _canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _verify_existing_evidence_file(target: Path, expected: bytes) -> None:
    """Verify an existing evidence target is a regular non-symlink file with identical bytes."""
    try:
        existing = read_regular_file_nofollow(target, label="preview evidence target")
    except OSError as exc:
        raise ValueError(f"existing preview evidence target is unreadable: {target}") from exc
    if existing != expected:
        raise ValueError(f"existing sealed preview evidence differs: {target}")


def _path_exists_lstat(target: Path) -> bool:
    """Return True if target exists (including dangling symlinks)."""
    try:
        os.lstat(target)
    except FileNotFoundError:
        return False
    return True


def _publish_temp_file_exclusive(target: Path, data: bytes) -> None:
    """Write bytes to a sibling temp file, fsync, and link exclusively onto target."""
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, target)
        except FileExistsError:
            _verify_existing_evidence_file(target, data)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def write_sealed_evidence_json(path: Path, value: Any) -> Path:
    """Atomically publish canonical JSON evidence via mkstemp, fsync, and exclusive os.link."""
    target = Path(path)
    data = _canonical_json_bytes(value) + b"\n"
    candidate = target if target.is_absolute() else (Path.cwd() / target)
    check_parent_components_no_symlink(candidate, label="preview evidence target")
    if _path_exists_lstat(target):
        _verify_existing_evidence_file(target, data)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    _publish_temp_file_exclusive(target, data)
    return target
