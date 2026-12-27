"""Streaming fd-pinned SHA-256 capture and verification-input helpers for admitted video revisions."""
from __future__ import annotations

from dataclasses import dataclass
import errno
import hashlib
import os
from pathlib import Path
import stat
from typing import Any, Mapping

STREAM_CHUNK_BYTES = 1024 * 1024
MAX_ADMITTED_VIDEO_CONTROL_BYTES = 16 * 1024 * 1024

_CONTROL_KEYS = frozenset({"manifest", "seal", "admission"})

FileSignature = tuple[int, int, int, int, int]


def file_signature(path: Path) -> FileSignature:
    """Return regular-file identity signature without following symlinks."""
    try:
        info = path.lstat()
    except OSError as exc:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED") from exc
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _fstat_signature(fd: int) -> tuple[FileSignature, int]:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    sig = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return sig, info.st_size


def _open_regular_readonly(path: Path) -> int:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(path, os.O_RDONLY | nofollow)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR") from exc
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED") from exc


def _stream_hash_only(fd: int) -> tuple[str, int, None]:
    hasher = hashlib.sha256()
    total = 0
    while chunk := os.read(fd, STREAM_CHUNK_BYTES):
        hasher.update(chunk)
        total += len(chunk)
    return hasher.hexdigest(), total, None


def _stream_hash_buffered(fd: int, buffer_limit: int) -> tuple[str, int, bytes]:
    hasher = hashlib.sha256()
    total = 0
    chunks: list[bytes] = []
    while chunk := os.read(fd, STREAM_CHUNK_BYTES):
        hasher.update(chunk)
        total += len(chunk)
        if total > buffer_limit:
            raise ValueError("VIDEO_ADMITTED_CONTROL_FILE_TOO_LARGE")
        chunks.append(chunk)
    return hasher.hexdigest(), total, b"".join(chunks)


def _stream_hash_fd(fd: int, *, buffer_limit: int | None) -> tuple[str, int, bytes | None]:
    if buffer_limit is None:
        return _stream_hash_only(fd)
    return _stream_hash_buffered(fd, buffer_limit)


def _assert_fd_unchanged(path: Path, fd: int, before_sig: FileSignature) -> None:
    after_sig, _ = _fstat_signature(fd)
    if after_sig != before_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    if file_signature(path) != before_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _check_buffer_limit(size: int, buffer_limit: int | None) -> None:
    if buffer_limit is None:
        return
    if size > buffer_limit:
        raise ValueError("VIDEO_ADMITTED_CONTROL_FILE_TOO_LARGE")


def _verify_captured_fd(
    path: Path, fd: int, expected_sig: FileSignature, *, buffer_limit: int | None,
) -> tuple[str, int, bytes | None]:
    before_sig, before_size = _fstat_signature(fd)
    if before_sig != expected_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    _check_buffer_limit(before_size, buffer_limit)
    digest, total, raw = _stream_hash_fd(fd, buffer_limit=buffer_limit)
    if total != before_size:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    _assert_fd_unchanged(path, fd, before_sig)
    return digest, total, raw


@dataclass
class CapturedAdmittedArtifacts:
    """Streaming-verified control payloads, SHA-256 digests, and pinned fds."""

    control_payloads: dict[str, bytes]
    sha256s: dict[str, str]
    sizes: dict[str, int]
    signatures: dict[str, FileSignature]
    database_fd: int | None
    vectors_fd: int | None

    def close(self) -> None:
        """Deterministically close any retained file descriptors."""
        db_fd, vec_fd = self.database_fd, self.vectors_fd
        self.database_fd = None
        self.vectors_fd = None
        _close_fds(db_fd, vec_fd)


def _safe_close_fd(fd: int | None) -> OSError | None:
    if fd is None:
        return None
    try:
        os.close(fd)
    except OSError as exc:
        return exc
    return None


def _close_fds(*fds: int | None) -> None:
    errors = [err for fd in fds if (err := _safe_close_fd(fd)) is not None]
    if errors:
        raise errors[0]


def _safe_close_resource(resource: Any) -> None:
    if resource is not None:
        resource.close()


def _named_artifact_paths(paths: Any) -> dict[str, Path]:
    return {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }


def _is_missing_path(path: Path) -> bool:
    if path.exists():
        return False
    return not path.is_symlink()


def _require_paths_present(
    named_paths: Mapping[str, Path], keys: tuple[str, ...], error_code: str,
) -> None:
    for key in keys:
        if _is_missing_path(named_paths[key]):
            raise ValueError(error_code)


def _check_artifact_presence(named_paths: Mapping[str, Path]) -> None:
    _require_paths_present(named_paths, ("manifest", "database", "vectors"), "VIDEO_REVISION_INCOMPLETE")
    _require_paths_present(named_paths, ("seal", "admission"), "VIDEO_ADMISSION_RECEIPT_MISSING")


def _capture_single_artifact(
    key: str, path: Path, expected_sig: FileSignature,
) -> tuple[str, int, bytes | None, int | None]:
    fd = _open_regular_readonly(path)
    keep_fd = key in ("database", "vectors")
    buf_limit = MAX_ADMITTED_VIDEO_CONTROL_BYTES if key in _CONTROL_KEYS else None
    try:
        digest, total, raw = _verify_captured_fd(path, fd, expected_sig, buffer_limit=buf_limit)
    except BaseException:
        os.close(fd)
        raise
    if not keep_fd:
        os.close(fd)
        return digest, total, raw, None
    return digest, total, raw, fd


def _record_captured_artifact(
    key: str,
    result: tuple[str, int, bytes | None, int | None],
    buckets: tuple[dict[str, bytes], dict[str, str], dict[str, int], dict[str, int]],
) -> None:
    digest, total, raw, kept_fd = result
    control_payloads, sha256s, sizes, retained = buckets
    sha256s[key] = digest
    sizes[key] = total
    if raw is not None:
        control_payloads[key] = raw
    if kept_fd is not None:
        retained[key] = kept_fd


def _capture_all_artifacts(
    named_paths: Mapping[str, Path],
    initial: Mapping[str, FileSignature],
    retained: dict[str, int],
) -> tuple[dict[str, bytes], dict[str, str], dict[str, int]]:
    control_payloads: dict[str, bytes] = {}
    sha256s: dict[str, str] = {}
    sizes: dict[str, int] = {}
    buckets = (control_payloads, sha256s, sizes, retained)
    for key, path in named_paths.items():
        result = _capture_single_artifact(key, path, initial[key])
        _record_captured_artifact(key, result, buckets)
    return control_payloads, sha256s, sizes


def capture_admitted_video_artifacts(paths: Any) -> CapturedAdmittedArtifacts:
    """Pin and stream-hash all five sealed artifacts without buffering large files."""
    named_paths = _named_artifact_paths(paths)
    _check_artifact_presence(named_paths)
    initial = {key: file_signature(path) for key, path in named_paths.items()}
    retained: dict[str, int] = {}
    try:
        control_payloads, sha256s, sizes = _capture_all_artifacts(named_paths, initial, retained)
    except BaseException:
        _close_fds(*retained.values())
        raise
    return CapturedAdmittedArtifacts(
        control_payloads=control_payloads,
        sha256s=sha256s,
        sizes=sizes,
        signatures=initial,
        database_fd=retained["database"],
        vectors_fd=retained["vectors"],
    )


def ensure_admitted_artifacts_unchanged(
    paths: Any, signatures: Mapping[str, FileSignature],
) -> None:
    """Confirm none of the five sealed artifact paths changed during open."""
    named_paths = _named_artifact_paths(paths)
    for key, sig in signatures.items():
        if file_signature(named_paths[key]) != sig:
            raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _read_or_use_bytes(path: Path, payload: bytes | None) -> bytes:
    if payload is not None:
        return payload
    return path.read_bytes()


def resolve_seal_artifact_metrics(
    paths: Any,
    captured: CapturedAdmittedArtifacts | None,
    database_payload: bytes | None,
    vector_payload: bytes | None,
) -> tuple[str, str, int, int | None]:
    """Return (db_sha256, vec_sha256, vectors_size, vectors_fd) for seal validation."""
    if captured is not None:
        return (
            captured.sha256s["database"],
            captured.sha256s["vectors"],
            captured.sizes["vectors"],
            captured.vectors_fd,
        )
    persisted_db = _read_or_use_bytes(paths.database, database_payload)
    persisted_vec = _read_or_use_bytes(paths.vectors, vector_payload)
    vectors_size = len(persisted_vec) if vector_payload is not None else paths.vectors.stat().st_size
    return (
        hashlib.sha256(persisted_db).hexdigest(),
        hashlib.sha256(persisted_vec).hexdigest(),
        vectors_size,
        None,
    )


@dataclass(frozen=True)
class SnapshotVerificationInputs:
    """Normalized artifact bytes, SHA-256 digests, sizes, and fds for snapshot verification."""

    manifest_bytes: bytes
    seal_bytes: bytes
    admission_bytes: bytes
    database_bytes: bytes | None
    vector_bytes: bytes | None
    db_sha256: str
    vec_sha256: str
    manifest_sha256: str
    seal_sha256: str
    vectors_size: int
    database_fd: int | None
    vectors_fd: int | None


def _load_artifact_bytes_from_disk(paths: Any) -> tuple[dict[str, bytes], int]:
    loaded = {
        "manifest": paths.manifest.read_bytes(),
        "database": paths.database.read_bytes(),
        "vectors": paths.vectors.read_bytes(),
        "seal": paths.seal_receipt.read_bytes(),
        "admission": paths.admission_receipt.read_bytes(),
    }
    return loaded, paths.vectors.stat().st_size


def _build_verification_inputs(
    controls: Mapping[str, bytes],
    sha256s: Mapping[str, str],
    body_bytes: tuple[bytes | None, bytes | None],
    fds_and_size: tuple[int | None, int | None, int],
) -> SnapshotVerificationInputs:
    database_bytes, vector_bytes = body_bytes
    database_fd, vectors_fd, vectors_size = fds_and_size
    return SnapshotVerificationInputs(
        manifest_bytes=controls["manifest"],
        seal_bytes=controls["seal"],
        admission_bytes=controls["admission"],
        database_bytes=database_bytes,
        vector_bytes=vector_bytes,
        db_sha256=sha256s["database"],
        vec_sha256=sha256s["vectors"],
        manifest_sha256=sha256s["manifest"],
        seal_sha256=sha256s["seal"],
        vectors_size=vectors_size,
        database_fd=database_fd,
        vectors_fd=vectors_fd,
    )


def resolve_snapshot_verification_inputs(
    paths: Any,
    captured: CapturedAdmittedArtifacts | None,
    payloads: Mapping[str, bytes] | None,
    database_fd: int | None,
) -> SnapshotVerificationInputs:
    """Resolve verification inputs from streaming capture, in-memory payloads, or disk paths."""
    if captured is not None:
        return _build_verification_inputs(
            captured.control_payloads,
            captured.sha256s,
            (None, None),
            (captured.database_fd, captured.vectors_fd, captured.sizes["vectors"]),
        )
    if payloads is not None:
        raw_map, vectors_size = payloads, len(payloads["vectors"])
    else:
        raw_map, vectors_size = _load_artifact_bytes_from_disk(paths)
    sha256s = {key: hashlib.sha256(raw_map[key]).hexdigest() for key in ("manifest", "database", "vectors", "seal")}
    return _build_verification_inputs(
        raw_map,
        sha256s,
        (raw_map["database"], raw_map["vectors"]),
        (database_fd, None, vectors_size),
    )
