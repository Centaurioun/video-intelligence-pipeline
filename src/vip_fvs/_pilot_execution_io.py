"""Low-level locking, canonical JSON I/O, namespace checks, and handoff polling."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import time
from typing import Callable, Mapping, Sequence
from uuid import uuid4

from gate0.canonical_json import canonical_bytes

_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_ATTEMPT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_MAX_TIMEOUT_SECONDS = 24 * 60 * 60
_MAX_TERMINATION_GRACE_SECONDS = 30
_KILL_REAP_TIMEOUT_SECONDS = 1.0
_MAX_OPERATIONAL_HANDOFF_BYTES = 1024 * 1024
_OPERATIONAL_HANDOFF_KINDS = frozenset({"output-attestation", "retrieval-authority"})
_OPERATIONAL_DEADLINE_ENV = "VIP_PILOT_DEADLINE_MONOTONIC"
_LOCAL_EXPLORATORY_RESERVATION_ENV = "VIP_LOCAL_EXPLORATORY_RESERVATION_DIR"
_LOCAL_EXPLORATORY_SUPERVISOR_PID_ENV = "VIP_LOCAL_EXPLORATORY_SUPERVISOR_PID"
_HEX_LOWER_CHARS = frozenset("0123456789abcdef")
_DISALLOWED_NAMESPACE_PARTS = frozenset({".", "..", "/", "\\"})
_SIGNED_HANDOFF_ENVELOPE_KEYS = frozenset({"algorithm", "payload", "signature"})


class PilotAttemptError(RuntimeError):
    """Invalid or previously consumed attempt, or a terminal spawn failure."""


def _canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False,
    ).encode("ascii")


def _valid_digest(value: object) -> bool:
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _valid_attempt_id(value: object) -> bool:
    if type(value) is not str or value in {".", ".."}:
        return False
    return _ATTEMPT_ID.fullmatch(value) is not None


def _is_finite_number(value: object) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _valid_git_object_id(value: object) -> bool:
    if type(value) is not str or len(value) not in {40, 64}:
        return False
    return set(value) <= _HEX_LOWER_CHARS


def _mapping_matches(record: Mapping[str, object], expected: Mapping[str, object]) -> bool:
    return all(record.get(key) == value for key, value in expected.items())


def _digests_valid(mapping: Mapping[str, object], keys: Sequence[str]) -> bool:
    return all(_valid_digest(mapping.get(key)) for key in keys)


def _fsync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_all_and_fsync(fd: int, payload: bytes) -> None:
    offset = 0
    while offset < len(payload):
        offset += os.write(fd, payload[offset:])
    os.fsync(fd)


def _write_exclusive_bytes(
    path: Path, payload: bytes, *, exists_code: str, error_code: str,
) -> None:
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError as exc:
        raise PilotAttemptError(exists_code) from exc
    except OSError as exc:
        raise PilotAttemptError(error_code) from exc
    try:
        _write_all_and_fsync(fd, payload)
    finally:
        os.close(fd)
    _fsync_directory(path.parent)


def _try_write_exclusive_bytes(path: Path, payload: bytes, *, error_code: str) -> bool:
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        return False
    except OSError as exc:
        raise PilotAttemptError(error_code) from exc
    try:
        _write_all_and_fsync(fd, payload)
    finally:
        os.close(fd)
    _fsync_directory(path.parent)
    return True


def _unlink_quietly(path: Path) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass


def _write_atomic_replacement_bytes(
    path: Path, payload: bytes, *, fsync_dir_fn: Callable[[Path], None] = _fsync_directory,
) -> None:
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(temporary, flags, 0o600)
    try:
        try:
            _write_all_and_fsync(fd, payload)
        finally:
            os.close(fd)
        os.replace(temporary, path)
    except BaseException:
        _unlink_quietly(temporary)
        raise
    fsync_dir_fn(path.parent)


@contextmanager
def _reservation_lock(reservation_dir: Path):
    lock_path = reservation_dir / ".pilot-attempt-reservation.lock"
    flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(lock_path, flags, 0o600)
    except OSError as exc:
        raise PilotAttemptError("RESERVATION_LOCK_FAILED") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise PilotAttemptError("INVALID_RESERVATION_LOCK")
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _reject_json_constant(_value: str) -> object:
    raise ValueError("invalid constant")


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate field")
        result[key] = value
    return result


def _decode_strict_json_object_bytes(raw: bytes) -> dict[str, object]:
    value = json.loads(
        raw.decode("utf-8", "strict"),
        object_pairs_hook=_unique_json_object,
        parse_constant=_reject_json_constant,
    )
    if type(value) is not dict:
        raise ValueError("expected JSON object")
    return value


def _stat_signature(info: os.stat_result) -> tuple[int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def _read_fd_until_eof(fd: int) -> bytes:
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 65536)
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)


def _read_all_regular_single_link_fd(fd: int) -> bytes:
    before = os.fstat(fd)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("non-regular or hardlinked file")
    raw = _read_fd_until_eof(fd)
    after = os.fstat(fd)
    if len(raw) != before.st_size or _stat_signature(before) != _stat_signature(after):
        raise ValueError("file changed during read")
    return raw


def _read_strict_json_file_with_raw(
    path: Path, *, missing_code: str, invalid_code: str,
) -> tuple[dict[str, object], bytes]:
    if path.is_symlink() or not path.is_file():
        raise PilotAttemptError(missing_code)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise PilotAttemptError(invalid_code) from exc
    try:
        raw = _read_all_regular_single_link_fd(fd)
        return _decode_strict_json_object_bytes(raw), raw
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise PilotAttemptError(invalid_code) from exc
    finally:
        os.close(fd)


def _read_operational_reservation_json(path: Path) -> dict[str, object]:
    parsed, _ = _read_strict_json_file_with_raw(
        path,
        missing_code="OPERATIONAL_RESERVATION_NOT_FOUND",
        invalid_code="INVALID_OPERATIONAL_RESERVATION",
    )
    return parsed


def _read_checkpoint_json_with_raw(path: Path) -> tuple[dict[str, object], bytes]:
    return _read_strict_json_file_with_raw(
        path,
        missing_code="COMPLETED_BUILD_EVIDENCE_MISSING",
        invalid_code="COMPLETED_BUILD_EVIDENCE_INVALID",
    )


def _read_checkpoint_json(path: Path) -> dict[str, object]:
    parsed, _ = _read_checkpoint_json_with_raw(path)
    return parsed


def _evidence_namespace_matches(directory: Path, namespace: str) -> bool:
    parts = Path(namespace).parts
    if not parts or any(part in _DISALLOWED_NAMESPACE_PARTS for part in parts):
        return False
    return tuple(directory.parts[-len(parts):]) == parts


def _normalized_absolute_path(raw_text: object) -> Path | None:
    if type(raw_text) is not str or not raw_text:
        return None
    parsed = Path(raw_text)
    if not parsed.is_absolute() or str(parsed) != raw_text:
        return None
    return None if any(part in {".", ".."} for part in parsed.parts) else parsed


def _has_symlink_ancestor(path: Path) -> bool:
    cursor = path
    while True:
        if cursor.is_symlink():
            return True
        if cursor.parent == cursor:
            return False
        cursor = cursor.parent


def _operational_namespace_matches(directory: Path, namespace: str) -> bool:
    """Bind an operational reservation namespace to one absolute canonical path."""
    signed_path = _normalized_absolute_path(namespace)
    requested = _normalized_absolute_path(os.fspath(directory))
    if signed_path is None or requested != signed_path:
        return False
    if _has_symlink_ancestor(signed_path):
        return False
    try:
        return requested.resolve(strict=False) == signed_path
    except OSError:
        return False


def _is_valid_poll_interval(value: object) -> bool:
    return _is_finite_number(value) and 0 < float(value) <= 1  # type: ignore[arg-type]


def _validate_handoff_identity_and_kind(attempt_id: str, kind: str) -> None:
    if not _valid_attempt_id(attempt_id):
        raise PilotAttemptError("INVALID_ATTEMPT_ID")
    if kind not in _OPERATIONAL_HANDOFF_KINDS:
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_KIND")


def _validate_handoff_timing_and_digest(
    deadline_monotonic: float, poll_interval_seconds: float, expected_sha256: str | None,
) -> None:
    if not _is_finite_number(deadline_monotonic) or not _is_valid_poll_interval(poll_interval_seconds):
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_DEADLINE")
    if expected_sha256 is not None and not _valid_digest(expected_sha256):
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_DIGEST")


def _is_valid_handoff_directory(directory: Path, namespace: object) -> bool:
    if directory.is_symlink() or not directory.is_dir():
        return False
    if type(namespace) is not str or str(directory) != namespace:
        return False
    return _operational_namespace_matches(directory, namespace)


def _is_valid_handoff_stat(info: os.stat_result) -> bool:
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        return False
    return 0 < info.st_size <= _MAX_OPERATIONAL_HANDOFF_BYTES


def _read_bounded_fd(fd: int, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    remaining = max_bytes + 1
    while remaining:
        chunk = os.read(fd, min(65536, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _read_verified_handoff_fd(
    path: Path, deadline_monotonic: float, monotonic_fn: Callable[[], float],
) -> bytes:
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    except OSError as exc:
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF") from exc
    try:
        if not _is_valid_handoff_stat(os.fstat(fd)):
            raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF")
        raw = _read_bounded_fd(fd, _MAX_OPERATIONAL_HANDOFF_BYTES)
        if len(raw) > _MAX_OPERATIONAL_HANDOFF_BYTES or monotonic_fn() >= deadline_monotonic:
            raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_OR_SIZE_EXCEEDED")
        return raw
    finally:
        os.close(fd)


def _verify_handoff_digest(raw: bytes, expected_sha256: str | None) -> tuple[bytes, str]:
    digest = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise PilotAttemptError("OPERATIONAL_HANDOFF_DIGEST_MISMATCH")
    return raw, digest


def _poll_operational_handoff(
    target: tuple[str | Path, str, str, str],
    timing: tuple[float, str | None, float],
    *,
    monotonic_fn: Callable[[], float],
    sleep_fn: Callable[[float], None],
) -> tuple[bytes, str]:
    reservation_dir, evidence_namespace, attempt_id, kind = target
    deadline_monotonic, expected_sha256, poll_interval_seconds = timing
    _validate_handoff_identity_and_kind(attempt_id, kind)
    _validate_handoff_timing_and_digest(deadline_monotonic, poll_interval_seconds, expected_sha256)
    directory = Path(reservation_dir)
    if not _is_valid_handoff_directory(directory, evidence_namespace):
        raise PilotAttemptError("INVALID_RESERVATION_DIRECTORY")
    path = directory / f"{kind}-{attempt_id}.json"
    while True:
        if monotonic_fn() >= deadline_monotonic:
            raise PilotAttemptError("OPERATIONAL_HANDOFF_DEADLINE_EXPIRED")
        if os.path.lexists(path):
            raw = _read_verified_handoff_fd(path, deadline_monotonic, monotonic_fn)
            return _verify_handoff_digest(raw, expected_sha256)
        sleep_fn(min(float(poll_interval_seconds), max(0.0, deadline_monotonic - monotonic_fn())))


def _is_valid_signed_handoff_document(document: object, raw: bytes) -> bool:
    if type(document) is not dict or set(document) != _SIGNED_HANDOFF_ENVELOPE_KEYS:
        return False
    return canonical_bytes(document) == raw and type(document.get("payload")) is dict


def _signed_handoff_payload(raw: bytes) -> tuple[dict[str, object], str]:
    try:
        document = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_json_constant,
        )
        if not _is_valid_signed_handoff_document(document, raw):
            raise ValueError("signed handoff envelope invalid")
        payload = document["payload"]
        return payload, hashlib.sha256(canonical_bytes(payload)).hexdigest()
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise PilotAttemptError("INVALID_OPERATIONAL_HANDOFF_ENVELOPE") from exc
