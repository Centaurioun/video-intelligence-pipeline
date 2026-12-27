"""Hardened preview authorization loader and atomic sealed evidence writer."""

from __future__ import annotations

import errno
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any

_DARWIN_SYSTEM_SYMLINK_ROOTS = frozenset({"etc", "tmp", "var"})
_DIGEST_HEX_PATTERN = re.compile(r"[0-9a-f]{64}")


def _canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _is_darwin_system_root_alias(parts: tuple[str, ...]) -> bool:
    """Allow macOS top-level /tmp, /var, /etc -> /private/... aliases only."""
    if sys.platform != "darwin":
        return False
    if len(parts) < 2 or parts[0] != os.sep:
        return False
    if parts[1] not in _DARWIN_SYSTEM_SYMLINK_ROOTS:
        return False
    return os.path.islink(os.path.join(os.sep, parts[1]))


def _assert_component_not_symlink(component_path: Path, *, label: str) -> None:
    """Fail closed if a single parent directory component is unreadable or a symlink."""
    try:
        info = os.lstat(component_path)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError(f"{label} parent directory is unreadable: {component_path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"{label} must not traverse symlink directory: {component_path}")


def check_parent_components_no_symlink(path: Path, *, label: str) -> None:
    """Reject any symlink component along the parent directory chain."""
    parts = path.parent.parts
    if len(parts) <= 1:
        return
    start_idx = 2 if _is_darwin_system_root_alias(parts) else 1
    cur = Path(*parts[:start_idx])
    for comp in parts[start_idx:]:
        cur = cur / comp
        _assert_component_not_symlink(cur, label=label)


def _open_nofollow_readonly(candidate: Path, *, path: Path, label: str) -> int:
    """Open a file descriptor read-only with O_NOFOLLOW, rejecting symlinks."""
    flags = (
        os.O_RDONLY
        | os.O_NOFOLLOW
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    symlink_errnos = (errno.ELOOP, getattr(errno, "EMLINK", -1))
    try:
        return os.open(candidate, flags)
    except OSError as exc:
        if exc.errno in symlink_errnos:
            raise ValueError(f"{label} must not be a symlink: {path}") from exc
        raise


def read_regular_file_nofollow(path: Path, *, label: str) -> bytes:
    """Open and read a regular non-symlink file using O_RDONLY | O_NOFOLLOW."""
    candidate = path if path.is_absolute() else (Path.cwd() / path)
    check_parent_components_no_symlink(candidate, label=label)
    fd = _open_nofollow_readonly(candidate, path=path, label=label)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"{label} must be a regular file: {path}")
    except BaseException:
        os.close(fd)
        raise
    with os.fdopen(fd, "rb") as stream:
        return stream.read()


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


def _extract_authorization_record(raw: Any) -> dict[str, Any]:
    """Unwrap an explicit {"authorization": {...}} envelope or return a copied record."""
    if not isinstance(raw, dict):
        raise ValueError("preview authorization must be an object")
    record = raw.get("authorization", raw)
    if not isinstance(record, dict):
        raise ValueError("preview authorization record is missing")
    return dict(record)


def _require_valid_digest(record: dict[str, Any]) -> str:
    """Require record_digest to be a 64-character lowercase hex string."""
    supplied = record.get("record_digest")
    if not isinstance(supplied, str) or not _DIGEST_HEX_PATTERN.fullmatch(supplied):
        raise ValueError(
            "preview authorization record_digest must be a 64-character lowercase hex string"
        )
    return supplied


def _require_matching_output_root(record: dict[str, Any], *, output_root: Path) -> Path:
    """Require explicit non-empty string output_root matching the CLI --output-root."""
    raw_output_root = record.get("output_root")
    if not isinstance(raw_output_root, str) or not raw_output_root.strip():
        raise ValueError("preview authorization output_root must be a non-empty string")
    record_output_root = Path(raw_output_root)
    if record_output_root != output_root:
        raise ValueError("preview authorization output root mismatch")
    return record_output_root


def load_preview_authorization(path: Path, *, output_root: Path):
    """Load the exact, digest-bound preview authorization envelope."""
    from .local_preview import PreviewAuthorization

    raw_bytes = read_regular_file_nofollow(Path(path), label="preview authorization path")
    record = _extract_authorization_record(json.loads(raw_bytes.decode("utf-8")))
    supplied_digest = _require_valid_digest(record)
    record["output_root"] = _require_matching_output_root(record, output_root=output_root)
    loaded = PreviewAuthorization(**record)
    if loaded.record_digest != supplied_digest:
        raise ValueError("preview authorization digest mismatch")
    if loaded.output_root != output_root:
        raise ValueError("preview authorization output root mismatch")
    return loaded
