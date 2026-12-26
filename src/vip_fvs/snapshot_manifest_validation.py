"""Schema-v1 manifest reading and field validation for ``SourceSnapshotStore``."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Any, Callable


_REQUIRED_MANIFEST_FIELDS = frozenset({
    "schema_version",
    "snapshot_id",
    "source_locator",
    "source_revision_id",
    "authorization_id",
    "snapshot_sha256",
    "source_byte_count",
    "max_source_bytes",
    "max_store_bytes",
    "retention",
    "threat_model",
    "manifest_sha256",
})
_MANIFEST_THREAT_MODEL = (
    "protects_against_other_users_and_accidental_changes_not_malicious_same_user_processes"
)
_MANIFEST_EXACT_VALUES = (
    ("schema_version", 1),
    ("retention", "retain_while_evidence_replayable"),
    ("threat_model", _MANIFEST_THREAT_MODEL),
)
_MAX_MANIFEST_BYTES = 1024 * 1024
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def _is_hex_sha256(value: Any) -> bool:
    return isinstance(value, str) and _SHA256_RE.fullmatch(value) is not None


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_int_min(value: Any, minimum: int) -> bool:
    return type(value) is int and value >= minimum


def _read_bounded_fd(
    fd: int, max_bytes: int, error_factory: Callable[[str], Exception],
) -> bytes:
    chunks: list[bytes] = []
    total = 0
    for block in iter(lambda: os.read(fd, 65536), b""):
        total += len(block)
        if total > max_bytes:
            raise error_factory("SNAPSHOT_MANIFEST_TOO_LARGE")
        chunks.append(block)
    return b"".join(chunks)


def read_manifest_bytes_nofollow(
    manifest_path: Path,
    open_nofollow: Callable[[Path], int],
    error_factory: Callable[[str], Exception],
) -> bytes:
    """Read a 0o400 manifest file (<= 1 MiB) through an O_NOFOLLOW descriptor."""
    manifest_fd = open_nofollow(manifest_path)
    try:
        manifest_stat = os.fstat(manifest_fd)
        if stat.S_IMODE(manifest_stat.st_mode) != 0o400:
            raise error_factory("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
        if manifest_stat.st_size > _MAX_MANIFEST_BYTES:
            raise error_factory("SNAPSHOT_MANIFEST_TOO_LARGE")
        return _read_bounded_fd(manifest_fd, _MAX_MANIFEST_BYTES, error_factory)
    finally:
        os.close(manifest_fd)


def _manifest_constants_valid(manifest: dict[str, Any], snapshot_id: str) -> bool:
    if manifest["snapshot_id"] != snapshot_id:
        return False
    for key, expected in _MANIFEST_EXACT_VALUES:
        value = manifest[key]
        if type(value) is not type(expected) or value != expected:
            return False
    return True


def _manifest_strings_valid(manifest: dict[str, Any]) -> bool:
    locator = manifest["source_locator"]
    if not isinstance(locator, str) or not Path(locator).is_absolute():
        return False
    if not _is_nonempty_str(manifest["authorization_id"]):
        return False
    rev_id = manifest["source_revision_id"]
    return rev_id is None or _is_nonempty_str(rev_id)


def _manifest_numbers_valid(manifest: dict[str, Any]) -> bool:
    checks = (
        _is_hex_sha256(manifest["snapshot_sha256"]),
        _is_hex_sha256(manifest["manifest_sha256"]),
        _is_int_min(manifest["source_byte_count"], 0),
        _is_int_min(manifest["max_source_bytes"], 1),
        _is_int_min(manifest["max_store_bytes"], 1),
    )
    return all(checks)


def _verify_manifest_digest(
    manifest: dict[str, Any], error_factory: Callable[[str], Exception],
) -> None:
    body = dict(manifest)
    supplied = body.pop("manifest_sha256", None)
    encoded = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")
    if supplied != hashlib.sha256(encoded).hexdigest():
        raise error_factory("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")


def validate_manifest_payload(
    manifest: Any, snapshot_id: str, error_factory: Callable[[str], Exception],
) -> None:
    """Validate schema-v1 manifest fields, invariants, and internal digest."""
    if not isinstance(manifest, dict) or set(manifest) != _REQUIRED_MANIFEST_FIELDS:
        raise error_factory("SNAPSHOT_MANIFEST_MISMATCH")
    checks = (
        _manifest_constants_valid(manifest, snapshot_id),
        _manifest_strings_valid(manifest),
        _manifest_numbers_valid(manifest),
    )
    if not all(checks):
        raise error_factory("SNAPSHOT_MANIFEST_MISMATCH")
    _verify_manifest_digest(manifest, error_factory)
