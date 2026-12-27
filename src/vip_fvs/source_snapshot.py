"""Private, digest-verified custody for authorized local source bytes.

Successful snapshots are durable evidence inputs and are never automatically
expired or evicted. POSIX permissions and digest checks protect against
accidental changes and other users, not a malicious process under this user.
"""
from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
import ctypes
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import uuid
from typing import Any

from vip_fvs._snapshot_cas import (
    check_private_dirs_mode,
    count_subdirectory_bytes,
    lookup_index_snapshot_id,
    manifest_matches_identity,
    read_prior_index_bytes,
    restore_or_discard_index,
    write_private_readonly_file,
)


class SourceSnapshotError(ValueError):
    """Raised when source bytes cannot be safely captured or consumed."""


@dataclass(frozen=True)
class VerifiedSourceSnapshot:
    source_locator: str
    snapshot_path: Path
    manifest_path: Path
    sha256: str
    byte_count: int
    authorization_id: str
    source_revision_id: str | None
    manifest_sha256: str
    max_source_bytes: int
    max_store_bytes: int

    def as_evidence(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.manifest_path.parent.name,
            "snapshot_path": str(self.snapshot_path),
            "manifest_path": str(self.manifest_path),
            "snapshot_sha256": self.sha256,
            "source_byte_count": self.byte_count,
            "source_locator": self.source_locator,
            "authorization_id": self.authorization_id,
            "source_revision_id": self.source_revision_id,
            "snapshot_manifest_sha256": self.manifest_sha256,
            "max_source_bytes": self.max_source_bytes,
            "max_store_bytes": self.max_store_bytes,
        }


@dataclass(frozen=True)
class VerifiedSourceTemporalBinding:
    """Measured temporal identity tied to one verified source snapshot."""

    snapshot_id: str
    snapshot_manifest_sha256: str
    source_revision_id: str
    source_sha256: str
    source_byte_count: int
    selected_stream_index: int
    stream_count: int
    timebase_num: int
    timebase_den: int
    pts_ticks: tuple[int, ...]
    dts_ticks: tuple[int, ...]
    declared_vfr: bool
    declared_reordering: bool
    evidence_sha256: str

    def as_evidence(self) -> dict[str, Any]:
        body = {
            "schema_version": 1,
            "snapshot_id": self.snapshot_id,
            "snapshot_manifest_sha256": self.snapshot_manifest_sha256,
            "source_revision_id": self.source_revision_id,
            "source_sha256": self.source_sha256,
            "source_byte_count": self.source_byte_count,
            "selected_stream_index": self.selected_stream_index,
            "stream_count": self.stream_count,
            "timebase": {"num": self.timebase_num, "den": self.timebase_den},
            "pts_ticks": list(self.pts_ticks),
            "dts_ticks": list(self.dts_ticks),
            "declared_vfr": self.declared_vfr,
            "declared_reordering": self.declared_reordering,
        }
        body["evidence_sha256"] = self.evidence_sha256
        return body


@dataclass(frozen=True)
class VerifiedSourceTemporalBindingV2:
    """Schema-v2 measured temporal identity for one verified source snapshot.

    Owner-approved bounded A'-7 decision D-1/D-2: this is an additive receipt.  It
    keeps the whole historical v1 body and seals exactly seven additional measured
    container facts measured from the retained snapshot bytes, including signed
    per-sample composition offsets aligned one-to-one with the decode-order
    enumeration.  Declarations are never measurements: VFR is classified from the
    measured presentation deltas only.
    """

    snapshot_id: str
    snapshot_manifest_sha256: str
    source_revision_id: str
    source_sha256: str
    source_byte_count: int
    selected_stream_index: int
    stream_count: int
    timebase_num: int
    timebase_den: int
    pts_ticks: tuple[int, ...]
    dts_ticks: tuple[int, ...]
    declared_vfr: bool
    declared_reordering: bool
    duration_ts: int
    duration_consistency: str
    tail_duration_ticks: int
    presentation_origin_ticks: int
    stream_handler: str
    stream_identity_derivation: str
    composition_offsets: tuple[int, ...]
    evidence_sha256: str

    def as_evidence(self) -> dict[str, Any]:
        body = {
            "schema_version": 2,
            "snapshot_id": self.snapshot_id,
            "snapshot_manifest_sha256": self.snapshot_manifest_sha256,
            "source_revision_id": self.source_revision_id,
            "source_sha256": self.source_sha256,
            "source_byte_count": self.source_byte_count,
            "selected_stream_index": self.selected_stream_index,
            "stream_count": self.stream_count,
            "timebase": {"num": self.timebase_num, "den": self.timebase_den},
            "pts_ticks": list(self.pts_ticks),
            "dts_ticks": list(self.dts_ticks),
            "declared_vfr": self.declared_vfr,
            "declared_reordering": self.declared_reordering,
            "duration_ts": self.duration_ts,
            "duration_consistency": self.duration_consistency,
            "tail_duration_ticks": self.tail_duration_ticks,
            "presentation_origin_ticks": self.presentation_origin_ticks,
            "stream_handler": self.stream_handler,
            "stream_identity_derivation": self.stream_identity_derivation,
            "composition_offsets": list(self.composition_offsets),
        }
        body["evidence_sha256"] = self.evidence_sha256
        return body


def _error(code: str) -> SourceSnapshotError:
    return SourceSnapshotError(code)


_V1_EVIDENCE_FIELDS = frozenset({
    "schema_version", "snapshot_id", "snapshot_manifest_sha256", "source_revision_id",
    "source_sha256", "source_byte_count", "selected_stream_index", "stream_count",
    "timebase", "pts_ticks", "dts_ticks", "declared_vfr", "declared_reordering",
    "evidence_sha256",
})

# Owner-approved bounded A'-7 decision D-2: exactly seven additional measured
# container facts, and nothing else, extend the v1 body.  The frame-count fact the
# parser also reports stays excluded because it is derivable from the enumeration.
_V2_ADDITIONAL_EVIDENCE_FIELDS = frozenset({
    "duration_ts",
    "duration_consistency",
    "tail_duration_ticks",
    "presentation_origin_ticks",
    "stream_handler",
    "stream_identity_derivation",
    "composition_offsets",
})

_V2_EVIDENCE_FIELDS = _V1_EVIDENCE_FIELDS | _V2_ADDITIONAL_EVIDENCE_FIELDS

_DURATION_CONSISTENCY_STATES = ("MATCH", "MISMATCH")

# D-2: the only stream handler admissible for a timing-bearing video trak.
_VIDEO_STREAM_HANDLER = "vide"

# macOS APFS clonefile(2) flag from <sys/clonefile.h>.
_CLONE_NOFOLLOW = 0x0001
_CLONEFILE_FALLBACK_ERRNOS = frozenset(
    err for err in (
        errno.EXDEV,
        getattr(errno, "ENOTSUP", errno.EXDEV),
        getattr(errno, "EOPNOTSUPP", errno.EXDEV),
        errno.ENOSYS,
    ) if isinstance(err, int)
)
_CAPTURE_METHODS = frozenset({"cas_reuse", "apfs_clonefile", "streaming_copy"})
_RETENTION_POLICY = "retain_while_evidence_replayable"
_THREAT_MODEL = (
    "protects_against_other_users_and_accidental_changes_not_malicious_same_user_processes"
)
_V1_MANIFEST_FIELDS = frozenset({
    "schema_version", "snapshot_id", "source_locator", "source_revision_id",
    "authorization_id", "snapshot_sha256", "source_byte_count",
    "max_source_bytes", "max_store_bytes", "retention", "threat_model",
    "manifest_sha256",
})
_V2_MANIFEST_FIELDS = _V1_MANIFEST_FIELDS | frozenset({"blob_relpath", "capture_method"})


def _blob_relpath(sha256: str) -> str:
    return f"blobs/{sha256[:2]}/{sha256}"


def _receipt_index_key(
    expected_sha256: str,
    source_locator: str,
    authorization_id: str,
    source_revision_id: str | None,
) -> str:
    payload = [expected_sha256, source_locator, authorization_id, source_revision_id]
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


def _same_device(source_stat: os.stat_result, stage_fd: int) -> bool:
    return source_stat.st_dev == os.fstat(stage_fd).st_dev


def _clonefile_nofollow(source: Path, destination: Path) -> None:
    """Create a private copy-on-write clone on macOS APFS with CLONE_NOFOLLOW."""
    if sys.platform != "darwin":
        raise OSError(errno.ENOSYS, "clonefile is only available on macOS")
    try:
        libc = ctypes.CDLL("libSystem.B.dylib", use_errno=True)
    except OSError:
        libc = ctypes.CDLL(None, use_errno=True)
    clonefile_fn = getattr(libc, "clonefile", None)
    if clonefile_fn is None:
        raise OSError(errno.ENOSYS, "clonefile symbol unavailable")
    clonefile_fn.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
    clonefile_fn.restype = ctypes.c_int
    ctypes.set_errno(0)
    rc = clonefile_fn(os.fsencode(source), os.fsencode(destination), _CLONE_NOFOLLOW)
    if rc != 0:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(source), None, str(destination))


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _positive_limit(value: int, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise _error(f"{name}_MUST_BE_POSITIVE_FINITE_INTEGER")
    return value


def _digest(value: str) -> bool:
    return (isinstance(value, str) and len(value) == 64
            and all(ch in "0123456789abcdef" for ch in value))


def _is_snapshot_candidate(path: Path) -> bool:
    return (
        path.is_dir()
        and not path.is_symlink()
        and re.fullmatch(r"[0-9a-f]{32}", path.name) is not None
    )


def _snapshot_matches(
    snapshot: VerifiedSourceSnapshot,
    expected_identity: tuple[str, str, str, str | None],
) -> bool:
    return (
        snapshot.source_locator,
        snapshot.sha256,
        snapshot.authorization_id,
        snapshot.source_revision_id,
    ) == expected_identity


def _validate_iso_bmff_timing_bounds(raw: bytes | bytearray | memoryview) -> None:
    """Reject timing fields that extend past their own ISO-BMFF boxes.

    ``raw`` is the already-materialized snapshot byte view supplied by the caller,
    so validation and timing measurement share one read of the digest-verified
    snapshot instead of materializing it twice.
    """
    containers = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"edts"}

    def walk(start: int, end: int) -> None:
        pos = start
        while pos < end:
            if end - pos < 8:
                raise _error("SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID")
            size, kind = struct.unpack_from(">I4s", raw, pos)
            header = 8
            if size == 1:
                if end - pos < 16:
                    raise _error("SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID")
                size = struct.unpack_from(">Q", raw, pos + 8)[0]
                header = 16
            elif size == 0:
                size = end - pos
            if size < header or size > end - pos:
                raise _error("SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID")
            box_end = pos + size
            payload = pos + header
            if kind == b"mdhd":
                version = raw[payload] if payload < box_end else -1
                required_size = 32 if version == 0 else 44 if version == 1 else 1 << 63
                if size < required_size:
                    raise struct.error("mdhd timing fields exceed the declared box")
            elif kind in {b"stts", b"elst"}:
                if box_end - payload < 8:
                    raise struct.error(f"{kind.decode('ascii')} header exceeds the declared box")
                version = raw[payload]
                count = struct.unpack_from(">I", raw, payload + 4)[0]
                if kind == b"stts":
                    required_payload = 8 + 8 * count
                elif version == 0:
                    required_payload = 8 + 12 * count
                elif version == 1:
                    required_payload = 8 + 20 * count
                else:
                    raise struct.error("elst version is outside its supported timing layouts")
                if box_end - payload < required_payload:
                    raise struct.error(f"{kind.decode('ascii')} entries exceed the declared box")
            if kind in containers:
                walk(payload, box_end)
            pos = box_end

    walk(0, len(raw))


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        if written <= 0:
            raise _error("SNAPSHOT_WRITE_FAILED")
        view = view[written:]


def _check_copy_quotas(count: int, max_source_bytes: int, remaining_store_bytes: int) -> None:
    if count > max_source_bytes:
        raise _error("SOURCE_QUOTA_EXCEEDED")
    if count > remaining_store_bytes:
        raise _error("STORE_QUOTA_EXCEEDED")


def _copy_source_bytes(
    source_fd: int, out_fd: int, max_source_bytes: int, remaining_store_bytes: int,
) -> tuple[int, str]:
    digest = hashlib.sha256()
    count = 0
    while True:
        block = os.read(source_fd, 1024 * 1024)
        if not block:
            break
        count += len(block)
        _check_copy_quotas(count, max_source_bytes, remaining_store_bytes)
        digest.update(block)
        _write_all(out_fd, block)
    return count, digest.hexdigest()


def _verify_copied_source_identity(source_fd: int, opened: os.stat_result, count: int) -> None:
    final_source = os.fstat(source_fd)
    if (final_source.st_dev, final_source.st_ino, final_source.st_size) != (opened.st_dev, opened.st_ino, count):
        raise _error("SOURCE_CHANGED_DURING_CAPTURE")


def _verify_copied_source_digest(snapshot_sha256: str, expected_sha256: str) -> None:
    if snapshot_sha256 != expected_sha256:
        raise _error("SOURCE_DIGEST_MISMATCH")


def _fsync_dir(path: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _discard_published_snapshot(directory: Path) -> None:
    """Best-effort removal of a snapshot directory created by this process.

    Only regular files inside a non-symlink directory are unlinked, mirroring the
    staging cleanup path; any unexpected entry is left in place rather than
    followed.
    """
    try:
        info = directory.lstat()
    except OSError:
        return
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
        return
    for child in directory.iterdir():
        if child.is_file() and not child.is_symlink():
            try:
                child.chmod(0o600)
                child.unlink()
            except OSError:
                pass
    try:
        directory.rmdir()
    except OSError:
        pass


def _open_regular_nofollow(path: Path, *, writable: bool = False) -> int:
    flags = (os.O_RDWR if writable else os.O_RDONLY) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise _error("SNAPSHOT_PATH_OPEN_FAILED") from exc
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        os.close(fd)
        raise _error("SNAPSHOT_PATH_NOT_REGULAR_NOFOLLOW")
    return fd


def _digest_fd(fd: int, *, limit: int | None = None) -> tuple[int, str]:
    digest = hashlib.sha256()
    total = 0
    os.lseek(fd, 0, os.SEEK_SET)
    while True:
        block = os.read(fd, 1024 * 1024)
        if not block:
            break
        total += len(block)
        if limit is not None and total > limit:
            raise _error("SOURCE_QUOTA_EXCEEDED")
        digest.update(block)
    return total, digest.hexdigest()


_DEFAULT_MAX_MOOV_BYTES = 64 * 1024 * 1024
_STREAM_INSPECTION_ERRORS = {
    "SOURCE_QUOTA_EXCEEDED": "SOURCE_QUOTA_EXCEEDED",
    "SNAPSHOT_READ_INCOMPLETE": "SNAPSHOT_READ_INCOMPLETE",
    "MOOV_METADATA_LIMIT_EXCEEDED": "SNAPSHOT_TEMPORAL_METADATA_TOO_LARGE",
    "invalid box": "SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID",
    "invalid large-size box": "SNAPSHOT_TEMPORAL_BOX_BOUNDS_INVALID",
}


def _read_snapshot_bytes(
    path: Path, *, limit: int, max_moov_bytes: int = _DEFAULT_MAX_MOOV_BYTES,
) -> Any:
    """Stream-inspect a snapshot once through an O_NOFOLLOW descriptor.

    Reads every byte in 1 MiB chunks to compute ``source_bytes_sha256`` and
    validate top-level ISO-BMFF box bounds, while buffering only ``moov``
    metadata boxes under ``max_moov_bytes`` instead of allocating a full-file
    ``bytearray(size)``.
    """
    from vip_fvs.iso_bmff_stream import IsoBmffStreamOptions, stream_iso_bmff_inspection_fd

    fd = _open_regular_nofollow(path)
    try:
        size = os.fstat(fd).st_size
        if size > limit:
            raise _error("SOURCE_QUOTA_EXCEEDED")
        opts = IsoBmffStreamOptions(
            expected_size=size,
            limit=limit,
            max_moov_bytes=max_moov_bytes,
            strict_top_level_bounds=True,
        )
        try:
            return stream_iso_bmff_inspection_fd(fd, opts)
        except ValueError as exc:
            mapped = _STREAM_INSPECTION_ERRORS.get(str(exc))
            if mapped is not None:
                raise _error(mapped) from exc
            raise
    finally:
        os.close(fd)


def _measure_snapshot_timing(
    snapshot: VerifiedSourceSnapshot, selected_stream_index: int,
) -> dict[str, Any]:
    """Read, validate, and parse ISO-BMFF timing via frozen ``gate3.container``."""
    from gate3.container import parse_iso_bmff_timing_bytes
    from vip_fvs.iso_bmff_stream import StreamedIsoBmffInspection

    raw = _read_snapshot_bytes(
        snapshot.snapshot_path, limit=snapshot.max_source_bytes,
    )
    if isinstance(raw, StreamedIsoBmffInspection):
        if not raw.moov_boxes:
            raise ValueError("moov missing")
        for extra_moov in raw.moov_boxes[1:]:
            _validate_iso_bmff_timing_bounds(extra_moov)
        timing_buf = raw.moov_boxes[0]
        _validate_iso_bmff_timing_bounds(timing_buf)
        measured = parse_iso_bmff_timing_bytes(
            timing_buf, selected_stream_index=selected_stream_index,
        )
        if measured.get("source_bytes_sha256") == hashlib.sha256(timing_buf).hexdigest():
            measured["source_bytes_sha256"] = raw.source_bytes_sha256
        return measured
    _validate_iso_bmff_timing_bounds(raw)
    return parse_iso_bmff_timing_bytes(
        raw, selected_stream_index=selected_stream_index,
    )


def _owned_private_dir(path: Path, *, create: bool) -> None:
    try:
        path.mkdir(mode=0o700, parents=False, exist_ok=True) if create else None
        info = path.lstat()
    except OSError as exc:
        raise _error("SNAPSHOT_STORE_UNAVAILABLE") from exc
    if not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode):
        raise _error("SNAPSHOT_STORE_NOT_PRIVATE_DIRECTORY")
    if info.st_uid != os.getuid():
        raise _error("SNAPSHOT_STORE_OWNER_MISMATCH")
    if stat.S_IMODE(info.st_mode) & 0o077:
        raise _error("SNAPSHOT_STORE_PERMISSIONS_UNSAFE")


@dataclass(frozen=True)
class _CaptureContext:
    source: Path
    source_fd: int
    opened: os.stat_result
    expected_sha256: str
    retained_before: int


class SourceSnapshotStore:
    """Serialized finite-quota CAS snapshot store with durable successful objects."""

    def __init__(
        self,
        root: Path,
        *,
        max_source_bytes: int,
        max_store_bytes: int,
        enable_clonefile: bool = False,
    ) -> None:
        self.root = Path(root)
        if not self.root.is_absolute():
            raise _error("SNAPSHOT_ROOT_MUST_BE_ABSOLUTE")
        if self.root.resolve(strict=False) != self.root:
            raise _error("SNAPSHOT_ROOT_PATH_SUBSTITUTED")
        self.max_source_bytes = _positive_limit(max_source_bytes, "MAX_SOURCE_BYTES")
        self.max_store_bytes = _positive_limit(max_store_bytes, "MAX_STORE_BYTES")
        self.enable_clonefile = bool(enable_clonefile)
        # The configured parent must already exist. This avoids silently
        # creating an unbounded chain outside the service-owned boundary.
        if not self.root.parent.is_dir() or self.root.parent.is_symlink():
            raise _error("SNAPSHOT_ROOT_PARENT_UNAVAILABLE")
        _owned_private_dir(self.root, create=True)
        self.snapshots = self.root / "snapshots"
        self.blobs = self.root / "blobs"
        self.index = self.root / "index"
        self.staging = self.root / "staging"
        _owned_private_dir(self.snapshots, create=True)
        _owned_private_dir(self.blobs, create=True)
        _owned_private_dir(self.index, create=True)
        _owned_private_dir(self.staging, create=True)
        self.lock_path = self.root / ".snapshot-store.lock"
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(self.lock_path, flags, 0o600)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise _error("SNAPSHOT_LOCK_NOT_REGULAR")
            os.fchmod(fd, 0o600)
            os.close(fd)
        except OSError as exc:
            raise _error("SNAPSHOT_STORE_LOCK_UNAVAILABLE") from exc
        _fsync_dir(self.root)

    def _lock(self) -> int:
        fd = os.open(self.lock_path, os.O_RDWR | getattr(os, "O_NOFOLLOW", 0))
        fcntl.flock(fd, fcntl.LOCK_EX)
        return fd

    def _blob_path(self, sha256: str) -> Path:
        return self.blobs / sha256[:2] / sha256

    def _index_path(
        self,
        expected_sha256: str,
        source_locator: str,
        authorization_id: str,
        source_revision_id: str | None,
    ) -> Path:
        key = _receipt_index_key(
            expected_sha256, source_locator, authorization_id, source_revision_id,
        )
        return self.index / key[:2] / f"{key}.json"

    @staticmethod
    def _manifest_bytes(payload: dict[str, Any]) -> bytes:
        body = dict(payload)
        body["manifest_sha256"] = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        return (json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")

    def _retained_bytes(self) -> int:
        """Deterministic logical byte accounting across CAS blobs, receipts, index, and staging."""
        return sum(
            count_subdirectory_bytes(parent, _error)
            for parent in (self.snapshots, self.blobs, self.index, self.staging)
        )

    def _verify_existing_cas_blob(self, blob_path: Path, expected_sha256: str, expected_count: int) -> None:
        """Verify an existing CAS blob before reusing it for a new capture receipt."""
        _owned_private_dir(self.blobs, create=False)
        _owned_private_dir(blob_path.parent, create=False)
        blob_fd = _open_regular_nofollow(blob_path)
        try:
            blob_stat = os.fstat(blob_fd)
            if stat.S_IMODE(blob_stat.st_mode) != 0o400:
                raise _error("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
            blob_count, blob_digest = _digest_fd(blob_fd, limit=self.max_source_bytes)
        finally:
            os.close(blob_fd)
        if blob_count != expected_count or blob_digest != expected_sha256:
            raise _error("SNAPSHOT_DIGEST_MISMATCH")

    @staticmethod
    def _discard_private_file(path: Path) -> None:
        try:
            info = path.lstat()
        except OSError:
            return
        if not stat.S_ISREG(info.st_mode):
            return
        with suppress(OSError):
            path.chmod(0o600)
            path.unlink()
        with suppress(OSError):
            path.parent.rmdir()

    @staticmethod
    def _lstat_regular_nofollow(source: Path) -> os.stat_result:
        try:
            source_stat = source.lstat()
        except OSError as exc:
            raise _error("SOURCE_PATH_NOT_REGULAR_NOFOLLOW") from exc
        if not stat.S_ISREG(source_stat.st_mode):
            raise _error("SOURCE_PATH_NOT_REGULAR_NOFOLLOW")
        return source_stat

    @classmethod
    def _stat_regular_source(cls, source: Path) -> os.stat_result:
        if not source.is_absolute():
            raise _error("SOURCE_PATH_SUBSTITUTED")
        source_stat = cls._lstat_regular_nofollow(source)
        if source.resolve(strict=True) != source:
            raise _error("SOURCE_PATH_SUBSTITUTED")
        return source_stat

    @staticmethod
    def _validate_capture_params(expected_sha256: str, authorization_id: str) -> None:
        if not _digest(expected_sha256):
            raise _error("AUTHORIZED_SOURCE_DIGEST_INVALID")
        if not isinstance(authorization_id, str) or not authorization_id.strip():
            raise _error("AUTHORIZATION_ID_REQUIRED")

    def _validate_capture_request(
        self,
        source_path: Path,
        expected_sha256: str,
        authorization_id: str,
    ) -> tuple[Path, os.stat_result]:
        source = Path(source_path)
        source_stat = self._stat_regular_source(source)
        self._validate_capture_params(expected_sha256, authorization_id)
        if source_stat.st_size > self.max_source_bytes:
            raise _error("SOURCE_QUOTA_EXCEEDED")
        return source, source_stat

    def _can_use_clonefile(self, opened: os.stat_result, stage_fd: int) -> bool:
        if not self.enable_clonefile or sys.platform != "darwin":
            return False
        return _same_device(opened, stage_fd)

    def _try_stage_clonefile(
        self,
        ctx: _CaptureContext,
        stage_fd: int,
        staged_blob: Path,
    ) -> bool:
        if not self._can_use_clonefile(ctx.opened, stage_fd):
            return False
        try:
            _clonefile_nofollow(ctx.source, staged_blob)
            return True
        except OSError as exc:
            if exc.errno in _CLONEFILE_FALLBACK_ERRNOS:
                self._discard_private_file(staged_blob)
                return False
            raise _error("SOURCE_SNAPSHOT_CAPTURE_FAILED") from exc

    def _verify_staged_clone(
        self,
        staged_blob: Path,
        ctx: _CaptureContext,
    ) -> tuple[int, str]:
        cloned_fd = _open_regular_nofollow(staged_blob)
        try:
            os.fchmod(cloned_fd, 0o400)
            count, snapshot_sha256 = _digest_fd(cloned_fd, limit=self.max_source_bytes)
            _check_copy_quotas(count, self.max_source_bytes, self.max_store_bytes - ctx.retained_before)
            _verify_copied_source_identity(ctx.source_fd, ctx.opened, count)
            _verify_copied_source_digest(snapshot_sha256, ctx.expected_sha256)
            os.fsync(cloned_fd)
            return count, snapshot_sha256
        finally:
            os.close(cloned_fd)

    def _stage_copy_blob(
        self,
        staged_blob: Path,
        ctx: _CaptureContext,
    ) -> tuple[int, str]:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        out_fd = os.open(staged_blob, flags, 0o600)
        try:
            count, snapshot_sha256 = _copy_source_bytes(
                ctx.source_fd, out_fd, self.max_source_bytes,
                self.max_store_bytes - ctx.retained_before,
            )
            _verify_copied_source_identity(ctx.source_fd, ctx.opened, count)
            _verify_copied_source_digest(snapshot_sha256, ctx.expected_sha256)
            os.fchmod(out_fd, 0o400)
            os.fsync(out_fd)
            return count, snapshot_sha256
        finally:
            os.close(out_fd)

    def _acquire_blob_for_capture(
        self,
        ctx: _CaptureContext,
        blob_path: Path,
        stage_dir: Path,
    ) -> tuple[int, str, str, bool]:
        if blob_path.exists() or blob_path.is_symlink():
            count, snapshot_sha256 = _digest_fd(ctx.source_fd, limit=self.max_source_bytes)
            _verify_copied_source_identity(ctx.source_fd, ctx.opened, count)
            _verify_copied_source_digest(snapshot_sha256, ctx.expected_sha256)
            self._verify_existing_cas_blob(blob_path, ctx.expected_sha256, count)
            stage_dir.mkdir(mode=0o700)
            return count, snapshot_sha256, "cas_reuse", True

        if ctx.retained_before + ctx.opened.st_size + 4096 > self.max_store_bytes:
            raise _error("STORE_QUOTA_EXCEEDED")
        stage_dir.mkdir(mode=0o700)
        dir_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
        stage_fd = os.open(stage_dir, dir_flags)
        try:
            staged_blob = stage_dir / "blob"
            if self._try_stage_clonefile(ctx, stage_fd, staged_blob):
                count, snapshot_sha256 = self._verify_staged_clone(staged_blob, ctx)
                return count, snapshot_sha256, "apfs_clonefile", False
            count, snapshot_sha256 = self._stage_copy_blob(staged_blob, ctx)
            return count, snapshot_sha256, "streaming_copy", False
        finally:
            os.close(stage_fd)

    @staticmethod
    def _unlink_stage_file(child: Path) -> None:
        if not child.is_file() or child.is_symlink():
            return
        try:
            child.chmod(0o600)
            child.unlink()
        except OSError:
            pass

    @staticmethod
    def _cleanup_stage_dir(stage_dir: Path) -> None:
        if not stage_dir.exists() or stage_dir.is_symlink():
            return
        for child in stage_dir.iterdir():
            SourceSnapshotStore._unlink_stage_file(child)
        try:
            stage_dir.rmdir()
        except OSError:
            pass

    def _rollback_published(
        self,
        snapshot_dir: Path,
        index_state: tuple[Path, bytes | None],
        blob_state: tuple[Path, bool],
    ) -> None:
        index_path, prior_index_bytes = index_state
        blob_path, created_blob = blob_state
        _discard_published_snapshot(snapshot_dir)
        _fsync_dir(self.snapshots)
        restore_or_discard_index(
            index_path, prior_index_bytes, self._discard_private_file, _fsync_dir,
        )
        if created_blob:
            self._discard_private_file(blob_path)
            _fsync_dir(self.blobs)

    def capture(
        self,
        source_path: Path,
        *,
        expected_sha256: str,
        authorization_id: str,
        source_revision_id: str | None = None,
    ) -> VerifiedSourceSnapshot:
        """Capture only after caller has completed preliminary authorization."""
        source, source_stat = self._validate_capture_request(
            source_path, expected_sha256, authorization_id,
        )
        lock_fd = self._lock()
        stage_dir = self.staging / uuid.uuid4().hex
        source_fd = -1
        published = False
        created_blob = False
        blob_path = self._blob_path(expected_sha256)
        index_path = self._index_path(
            expected_sha256, str(source), authorization_id, source_revision_id,
        )
        try:
            retained_before = self._retained_bytes()
            try:
                source_fd = _open_regular_nofollow(source)
                opened = os.fstat(source_fd)
                if not stat.S_ISREG(opened.st_mode) or (opened.st_dev, opened.st_ino) != (source_stat.st_dev, source_stat.st_ino):
                    raise _error("SOURCE_PATH_IDENTITY_CHANGED")

                ctx = _CaptureContext(source, source_fd, opened, expected_sha256, retained_before)
                count, snapshot_sha256, capture_method, blob_exists = self._acquire_blob_for_capture(
                    ctx, blob_path, stage_dir,
                )
                manifest_bytes = self._manifest_bytes({
                    "schema_version": 2,
                    "snapshot_id": stage_dir.name,
                    "blob_relpath": _blob_relpath(snapshot_sha256),
                    "capture_method": capture_method,
                    "source_locator": str(source),
                    "source_revision_id": source_revision_id,
                    "authorization_id": authorization_id,
                    "snapshot_sha256": snapshot_sha256,
                    "source_byte_count": count,
                    "max_source_bytes": self.max_source_bytes,
                    "max_store_bytes": self.max_store_bytes,
                    "retention": _RETENTION_POLICY,
                    "threat_model": _THREAT_MODEL,
                })
                index_bytes = (_canonical_json({
                    "schema_version": 2,
                    "snapshot_id": stage_dir.name,
                    "snapshot_sha256": snapshot_sha256,
                    "source_locator": str(source),
                    "authorization_id": authorization_id,
                    "source_revision_id": source_revision_id,
                }) + "\n").encode("utf-8")

                prior_index_bytes = read_prior_index_bytes(index_path, _open_regular_nofollow)
                index_delta = len(index_bytes) - (len(prior_index_bytes) if prior_index_bytes is not None else 0)
                new_blob_bytes = 0 if blob_exists else count
                if retained_before + new_blob_bytes + len(manifest_bytes) + max(0, index_delta) > self.max_store_bytes:
                    raise _error("STORE_QUOTA_EXCEEDED")

                if not blob_exists:
                    _owned_private_dir(blob_path.parent, create=True)
                    if blob_path.exists() or blob_path.is_symlink():
                        raise _error("SNAPSHOT_ID_COLLISION")
                    os.rename(stage_dir / "blob", blob_path)
                    created_blob = True
                    _fsync_dir(blob_path.parent)

                write_private_readonly_file(stage_dir / "manifest.json", manifest_bytes, _write_all)
                _fsync_dir(stage_dir)
                snapshot_dir = self.snapshots / stage_dir.name
                if snapshot_dir.exists() or snapshot_dir.is_symlink():
                    raise _error("SNAPSHOT_ID_COLLISION")
                os.rename(stage_dir, snapshot_dir)
                published = True
                _fsync_dir(self.snapshots)

                _owned_private_dir(index_path.parent, create=True)
                staged_index = index_path.parent / f".tmp-{stage_dir.name}"
                write_private_readonly_file(staged_index, index_bytes, _write_all)
                os.replace(staged_index, index_path)
                _fsync_dir(index_path.parent)

                result = VerifiedSourceSnapshot(
                    source_locator=str(source),
                    snapshot_path=blob_path,
                    manifest_path=snapshot_dir / "manifest.json",
                    sha256=snapshot_sha256,
                    byte_count=count,
                    authorization_id=authorization_id,
                    source_revision_id=source_revision_id,
                    manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
                    max_source_bytes=self.max_source_bytes,
                    max_store_bytes=self.max_store_bytes,
                )
                try:
                    self.verify(result)
                    return result
                except BaseException:
                    self._rollback_published(
                        snapshot_dir, (index_path, prior_index_bytes), (blob_path, created_blob),
                    )
                    raise
            except SourceSnapshotError:
                if created_blob and not published:
                    self._discard_private_file(blob_path)
                raise
            except OSError as exc:
                if created_blob and not published:
                    self._discard_private_file(blob_path)
                raise _error("SOURCE_SNAPSHOT_CAPTURE_FAILED") from exc
        finally:
            if source_fd >= 0:
                try:
                    os.close(source_fd)
                except OSError:
                    pass
            if not published:
                self._cleanup_stage_dir(stage_dir)
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
            os.close(lock_fd)

    @staticmethod
    def _verify_v1_manifest_layout(
        manifest: dict[str, Any],
        snapshot: VerifiedSourceSnapshot,
        expected_dir: Path,
    ) -> None:
        if set(manifest) != _V1_MANIFEST_FIELDS:
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        if snapshot.snapshot_path.parent != expected_dir:
            raise _error("SNAPSHOT_PATH_OUTSIDE_STORE")

    def _verify_v2_manifest_layout(
        self,
        manifest: dict[str, Any],
        snapshot: VerifiedSourceSnapshot,
    ) -> None:
        expected_relpath = _blob_relpath(snapshot.sha256)
        if set(manifest) != _V2_MANIFEST_FIELDS or manifest.get("blob_relpath") != expected_relpath:
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        if manifest.get("capture_method") not in _CAPTURE_METHODS:
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        expected_blob = self.root / expected_relpath
        if snapshot.snapshot_path != expected_blob:
            raise _error("SNAPSHOT_PATH_OUTSIDE_STORE")
        check_private_dirs_mode([self.blobs, expected_blob.parent], _error)

    def _verify_manifest_layout(
        self,
        manifest: Any,
        snapshot: VerifiedSourceSnapshot,
        expected_dir: Path,
    ) -> None:
        if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int:
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        schema_version = manifest["schema_version"]
        if schema_version == 1:
            self._verify_v1_manifest_layout(manifest, snapshot, expected_dir)
            return
        if schema_version == 2:
            self._verify_v2_manifest_layout(manifest, snapshot)
            return
        raise _error("SNAPSHOT_MANIFEST_MISMATCH")

    def verify(self, snapshot: VerifiedSourceSnapshot) -> None:
        """Revalidate snapshot bytes and manifest immediately before consumption."""
        snapshot_id = snapshot.manifest_path.parent.name
        expected_dir = self.snapshots / snapshot_id
        if snapshot.manifest_path != expected_dir / "manifest.json":
            raise _error("SNAPSHOT_PATH_OUTSIDE_STORE")
        check_private_dirs_mode([expected_dir], _error)
        try:
            manifest_fd = _open_regular_nofollow(snapshot.manifest_path)
            try:
                manifest_stat = os.fstat(manifest_fd)
                if stat.S_IMODE(manifest_stat.st_mode) != 0o400:
                    raise _error("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
                manifest_count, manifest_file_digest = _digest_fd(manifest_fd, limit=1024 * 1024)
                if manifest_count > 1024 * 1024:
                    raise _error("SNAPSHOT_MANIFEST_TOO_LARGE")
                os.lseek(manifest_fd, 0, os.SEEK_SET)
                manifest_data = os.read(manifest_fd, manifest_count + 1)
            finally:
                os.close(manifest_fd)
            manifest = json.loads(manifest_data)
        except SourceSnapshotError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise _error("SNAPSHOT_EVIDENCE_UNREADABLE") from exc

        if manifest_file_digest != snapshot.manifest_sha256:
            raise _error("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")
        self._verify_manifest_layout(manifest, snapshot, expected_dir)

        try:
            source_fd = _open_regular_nofollow(snapshot.snapshot_path)
            try:
                if stat.S_IMODE(os.fstat(source_fd).st_mode) != 0o400:
                    raise _error("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
                source_count, digest = _digest_fd(source_fd, limit=self.max_source_bytes)
            finally:
                os.close(source_fd)
        except SourceSnapshotError:
            raise
        except OSError as exc:
            raise _error("SNAPSHOT_EVIDENCE_UNREADABLE") from exc

        if digest != snapshot.sha256 or source_count != snapshot.byte_count:
            raise _error("SNAPSHOT_DIGEST_MISMATCH")
        if (manifest.get("snapshot_sha256") != digest
                or manifest.get("retention") != _RETENTION_POLICY
                or manifest.get("threat_model") != _THREAT_MODEL
                or any(type(manifest.get(key)) is not int for key in (
                    "source_byte_count", "max_source_bytes", "max_store_bytes"))
                or manifest.get("source_byte_count") != source_count
                or manifest.get("source_locator") != snapshot.source_locator
                or manifest.get("authorization_id") != snapshot.authorization_id
                or manifest.get("source_revision_id") != snapshot.source_revision_id
                or manifest.get("max_source_bytes") != snapshot.max_source_bytes
                or manifest.get("max_store_bytes") != snapshot.max_store_bytes
                or manifest.get("snapshot_id") != expected_dir.name):
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        supplied_manifest_digest = manifest.pop("manifest_sha256", None)
        calculated = hashlib.sha256(
            json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        if supplied_manifest_digest != calculated:
            raise _error("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")

    def _try_load_matching_snapshot(
        self,
        candidate_id: str,
        expected_identity: tuple[str, str, str, str | None],
    ) -> VerifiedSourceSnapshot | None:
        try:
            snapshot = self.load_verified_snapshot(candidate_id)
        except SourceSnapshotError:
            return None
        return snapshot if _snapshot_matches(snapshot, expected_identity) else None

    def _lookup_indexed_snapshot(
        self,
        expected_identity: tuple[str, str, str, str | None],
    ) -> VerifiedSourceSnapshot | None:
        locator_str, expected_sha256, auth_str, revision_id = expected_identity
        if not _digest(expected_sha256):
            return None
        idx_path = self._index_path(expected_sha256, locator_str, auth_str, revision_id)
        candidate_id = lookup_index_snapshot_id(idx_path, _open_regular_nofollow)
        if candidate_id is None:
            return None
        return self._try_load_matching_snapshot(candidate_id, expected_identity)

    def _try_legacy_candidate(
        self,
        candidate: Path,
        expected_identity: tuple[str, str, str, str | None],
    ) -> VerifiedSourceSnapshot | None:
        if not _is_snapshot_candidate(candidate):
            return None
        if not manifest_matches_identity(candidate / "manifest.json", expected_identity, _open_regular_nofollow):
            return None
        return self._try_load_matching_snapshot(candidate.name, expected_identity)

    def _scan_legacy_snapshots(
        self,
        expected_identity: tuple[str, str, str, str | None],
    ) -> VerifiedSourceSnapshot | None:
        if not self.snapshots.is_dir():
            return None
        for candidate in sorted(self.snapshots.iterdir()):
            found = self._try_legacy_candidate(candidate, expected_identity)
            if found is not None:
                return found
        return None

    def find_verified_snapshot(
        self,
        source_locator: str | Path,
        *,
        expected_sha256: str,
        authorization_id: str,
        source_revision_id: str | None = None,
    ) -> VerifiedSourceSnapshot | None:
        """Resolve a matching verified snapshot in O(1) via the CAS receipt index."""
        locator_str = str(Path(source_locator).expanduser().absolute())
        expected_identity = (
            locator_str, expected_sha256, str(authorization_id), source_revision_id,
        )
        found = self._lookup_indexed_snapshot(expected_identity)
        if found is not None:
            return found
        return self._scan_legacy_snapshots(expected_identity)

    @staticmethod
    def _assert_regular_snapshot_entry(candidate: Path) -> Path:
        if candidate.is_symlink() or not candidate.is_file():
            raise _error("SNAPSHOT_ENTRY_INVALID")
        return candidate

    @classmethod
    def _resolve_v1_snapshot_path(cls, source_files: list[Path]) -> Path:
        if len(source_files) != 1 or not source_files[0].name.startswith("source"):
            raise _error("SNAPSHOT_ENTRY_INVALID")
        return cls._assert_regular_snapshot_entry(source_files[0])

    def _resolve_v2_snapshot_path(
        self,
        manifest: dict[str, Any],
        source_files: list[Path],
    ) -> Path:
        if source_files:
            raise _error("SNAPSHOT_ENTRY_INVALID")
        expected_rel = _blob_relpath(manifest["snapshot_sha256"])
        if manifest.get("blob_relpath") != expected_rel or manifest.get("capture_method") not in _CAPTURE_METHODS:
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        return self._assert_regular_snapshot_entry(self.root / expected_rel)

    def _resolve_loaded_snapshot_path(
        self,
        manifest: dict[str, Any],
        entries: list[Path],
    ) -> Path:
        source_files = [item for item in entries if item.name != "manifest.json"]
        if manifest["schema_version"] == 1:
            return self._resolve_v1_snapshot_path(source_files)
        return self._resolve_v2_snapshot_path(manifest, source_files)

    def load_verified_snapshot(self, snapshot_id: str) -> VerifiedSourceSnapshot:
        """Load and revalidate one existing snapshot without capturing another copy."""
        if not isinstance(snapshot_id, str) or re.fullmatch(r"[0-9a-f]{32}", snapshot_id) is None:
            raise _error("SNAPSHOT_ID_INVALID")
        snapshot_dir = self.snapshots / snapshot_id
        _owned_private_dir(snapshot_dir, create=False)
        manifest_path = snapshot_dir / "manifest.json"
        try:
            manifest_fd = _open_regular_nofollow(manifest_path)
            try:
                manifest_count, manifest_sha256 = _digest_fd(manifest_fd, limit=1024 * 1024)
                if manifest_count > 1024 * 1024:
                    raise _error("SNAPSHOT_MANIFEST_TOO_LARGE")
                os.lseek(manifest_fd, 0, os.SEEK_SET)
                manifest_bytes = os.read(manifest_fd, manifest_count + 1)
            finally:
                os.close(manifest_fd)
            manifest = json.loads(manifest_bytes)
            entries = list(snapshot_dir.iterdir())
        except SourceSnapshotError:
            raise
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise _error("SNAPSHOT_EVIDENCE_UNREADABLE") from exc

        if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int:
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        schema_version = manifest["schema_version"]
        expected_fields = (
            _V1_MANIFEST_FIELDS if schema_version == 1
            else _V2_MANIFEST_FIELDS if schema_version == 2
            else None
        )
        if (expected_fields is None
                or set(manifest) != expected_fields
                or manifest.get("snapshot_id") != snapshot_id
                or manifest.get("retention") != _RETENTION_POLICY
                or manifest.get("threat_model") != _THREAT_MODEL
                or not isinstance(manifest.get("source_locator"), str)
                or not Path(manifest["source_locator"]).is_absolute()
                or not isinstance(manifest.get("authorization_id"), str)
                or not manifest["authorization_id"].strip()
                or (manifest.get("source_revision_id") is not None
                    and (not isinstance(manifest.get("source_revision_id"), str)
                         or not manifest["source_revision_id"].strip()))
                or not _digest(manifest.get("snapshot_sha256"))
                or type(manifest.get("source_byte_count")) is not int
                or manifest["source_byte_count"] < 0
                or type(manifest.get("max_source_bytes")) is not int
                or manifest["max_source_bytes"] <= 0
                or type(manifest.get("max_store_bytes")) is not int
                or manifest["max_store_bytes"] <= 0
                or not _digest(manifest.get("manifest_sha256"))):
            raise _error("SNAPSHOT_MANIFEST_MISMATCH")
        if (manifest["source_byte_count"] > self.max_source_bytes
                or manifest["max_source_bytes"] > self.max_source_bytes
                or manifest["max_store_bytes"] > self.max_store_bytes
                or self._retained_bytes() > self.max_store_bytes):
            raise _error("SOURCE_QUOTA_EXCEEDED" if manifest["source_byte_count"] > self.max_source_bytes
                         or manifest["max_source_bytes"] > self.max_source_bytes
                         else "STORE_QUOTA_EXCEEDED")
        resolved_snapshot_path = self._resolve_loaded_snapshot_path(manifest, entries)
        snapshot = VerifiedSourceSnapshot(
            source_locator=manifest["source_locator"],
            snapshot_path=resolved_snapshot_path, manifest_path=manifest_path,
            sha256=manifest["snapshot_sha256"], byte_count=manifest["source_byte_count"],
            authorization_id=manifest["authorization_id"],
            source_revision_id=manifest["source_revision_id"],
            manifest_sha256=manifest_sha256,
            max_source_bytes=manifest["max_source_bytes"],
            max_store_bytes=manifest["max_store_bytes"],
        )
        self.verify(snapshot)
        return snapshot

    def bind_temporal_authority(
        self,
        snapshot: VerifiedSourceSnapshot,
        *,
        selected_stream_index: int,
        declared_vfr: bool,
        declared_reordering: bool,
    ) -> VerifiedSourceTemporalBinding:
        """Measure exact temporal identity from the snapshot bytes and bind declarations.

        Timing facts are recomputed from the retained snapshot. Caller-supplied PTS or
        stream metadata is never accepted as the measurement basis.

        A-9 strict V1: a nonzero ``elst`` media time (presentation origin) is
        refused as ``EDIT_LIST_ORIGIN_NOT_APPLIED``; it is never normalized.
        """
        self.verify(snapshot)
        if (type(selected_stream_index) is not int or selected_stream_index < 0
                or type(declared_vfr) is not bool
                or type(declared_reordering) is not bool
                or type(snapshot.source_revision_id) is not str
                or not snapshot.source_revision_id.strip()):
            raise _error("SNAPSHOT_TEMPORAL_DECLARATION_INVALID")
        try:
            measured = _measure_snapshot_timing(snapshot, selected_stream_index)
        except (OSError, ValueError, struct.error) as exc:
            raise _error("SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED") from exc
        if measured.get("source_bytes_sha256") != snapshot.sha256:
            raise _error("SNAPSHOT_TEMPORAL_DIGEST_MISMATCH")
        if measured.get("stream_index") != selected_stream_index:
            raise _error("SNAPSHOT_TEMPORAL_STREAM_MISMATCH")
        pts = measured.get("pts_ticks")
        dts = measured.get("dts_ticks")
        timescale = measured.get("media_timescale")
        stream_count = measured.get("stream_count")
        tail = measured.get("tail_duration_ticks")
        origin = measured.get("presentation_origin_ticks")
        if (not isinstance(pts, tuple) or not pts
                or any(type(tick) is not int for tick in pts)
                or not isinstance(dts, tuple) or len(dts) != len(pts)
                or any(type(tick) is not int for tick in dts)
                or type(timescale) is not int or timescale <= 0
                or type(stream_count) is not int or stream_count <= 0
                or selected_stream_index >= stream_count
                or type(tail) is not int or tail <= 0
                or type(origin) is not int):
            raise _error("SNAPSHOT_TEMPORAL_FACTS_INVALID")
        if origin != 0:
            raise _error("EDIT_LIST_ORIGIN_NOT_APPLIED")
        if any(later <= earlier for earlier, later in zip(dts, dts[1:])):
            raise _error("SNAPSHOT_DECODE_TIMESTAMPS_INVALID")
        durations = tuple(b - a for a, b in zip(dts, dts[1:])) + (tail,)
        observed_vfr = len(set(durations)) > 1
        observed_reordering = pts != dts
        if declared_vfr != observed_vfr:
            raise _error("SNAPSHOT_VFR_DECLARATION_MISMATCH")
        if declared_reordering != observed_reordering:
            raise _error("SNAPSHOT_REORDERING_DECLARATION_MISMATCH")
        self.verify(snapshot)
        body = {
            "schema_version": 1,
            "snapshot_id": snapshot.manifest_path.parent.name,
            "snapshot_manifest_sha256": snapshot.manifest_sha256,
            "source_revision_id": snapshot.source_revision_id,
            "source_sha256": snapshot.sha256,
            "source_byte_count": snapshot.byte_count,
            "selected_stream_index": selected_stream_index,
            "stream_count": stream_count,
            "timebase": {"num": 1, "den": timescale},
            "pts_ticks": list(pts),
            "dts_ticks": list(dts),
            "declared_vfr": declared_vfr,
            "declared_reordering": declared_reordering,
        }
        evidence_sha256 = hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        return VerifiedSourceTemporalBinding(
            snapshot_id=body["snapshot_id"],
            snapshot_manifest_sha256=snapshot.manifest_sha256,
            source_revision_id=snapshot.source_revision_id,
            source_sha256=snapshot.sha256,
            source_byte_count=snapshot.byte_count,
            selected_stream_index=selected_stream_index,
            stream_count=body["stream_count"],
            timebase_num=1,
            timebase_den=timescale,
            pts_ticks=pts,
            dts_ticks=dts,
            declared_vfr=declared_vfr,
            declared_reordering=declared_reordering,
            evidence_sha256=evidence_sha256,
        )

    def bind_temporal_authority_v2(
        self,
        snapshot: VerifiedSourceSnapshot,
        *,
        selected_stream_index: int,
        declared_vfr: bool,
        declared_reordering: bool,
    ) -> VerifiedSourceTemporalBindingV2:
        """Measure and bind schema-v2 temporal authority from the retained snapshot.

        Owner-approved bounded A'-7: this additive entry point keeps the exact v1
        call contract and measures every temporal fact itself.  No caller-supplied
        position, duration, composition, or stream metadata is accepted, and the
        retained bytes are digest-verified before and after measurement.

        A-9 strict V1 still holds: a nonzero edit-list presentation origin is
        refused as ``EDIT_LIST_ORIGIN_NOT_APPLIED`` and is never normalized.

        VFR is classified from the measured presentation deltas only.  The
        duration/presentation disagreement is sealed as a measured fact; deciding
        it is the separately authorized A-12 policy and is not implemented here.
        """
        self.verify(snapshot)
        if (type(selected_stream_index) is not int or selected_stream_index < 0
                or type(declared_vfr) is not bool
                or type(declared_reordering) is not bool
                or type(snapshot.source_revision_id) is not str
                or not snapshot.source_revision_id.strip()):
            raise _error("SNAPSHOT_TEMPORAL_DECLARATION_INVALID")
        try:
            measured = _measure_snapshot_timing(snapshot, selected_stream_index)
        except (OSError, ValueError, struct.error) as exc:
            raise _error("SNAPSHOT_TEMPORAL_MEASUREMENT_REFUSED") from exc
        if measured.get("source_bytes_sha256") != snapshot.sha256:
            raise _error("SNAPSHOT_TEMPORAL_DIGEST_MISMATCH")
        if measured.get("stream_index") != selected_stream_index:
            raise _error("SNAPSHOT_TEMPORAL_STREAM_MISMATCH")
        pts = measured.get("pts_ticks")
        dts = measured.get("dts_ticks")
        timescale = measured.get("media_timescale")
        stream_count = measured.get("stream_count")
        tail = measured.get("tail_duration_ticks")
        origin = measured.get("presentation_origin_ticks")
        duration = measured.get("duration_ts")
        consistency = measured.get("duration_consistency")
        handler = measured.get("stream_handler")
        identity = measured.get("stream_identity_derivation")
        offsets = measured.get("composition_offsets")
        if (not isinstance(pts, tuple) or not pts
                or any(type(tick) is not int for tick in pts)
                or not isinstance(dts, tuple) or len(dts) != len(pts)
                or any(type(tick) is not int for tick in dts)
                or type(timescale) is not int or timescale <= 0
                or type(stream_count) is not int or stream_count <= 0
                or selected_stream_index >= stream_count
                or type(tail) is not int or tail <= 0
                or type(origin) is not int
                or type(duration) is not int or duration < 0
                or type(consistency) is not str
                or consistency not in _DURATION_CONSISTENCY_STATES
                or handler != _VIDEO_STREAM_HANDLER
                or not isinstance(identity, str) or not identity.strip()
                or not isinstance(offsets, tuple) or len(offsets) != len(dts)
                or any(type(offset) is not int for offset in offsets)):
            raise _error("SNAPSHOT_TEMPORAL_FACTS_INVALID")
        # The consistency label is a derived comparison, never an independent
        # observation: it must agree with the measured duration and presentation span.
        expected_consistency = "MATCH" if duration == pts[-1] + tail else "MISMATCH"
        if consistency != expected_consistency:
            raise _error("SNAPSHOT_TEMPORAL_FACTS_INVALID")
        # Signed composition is exact in decode order and preserves duplicate
        # presentation ticks; no set, dedupe, or nominal-rate reconstruction.
        composed = tuple(sorted(tick + offset for tick, offset in zip(dts, offsets)))
        if composed != pts:
            raise _error("SNAPSHOT_TEMPORAL_FACTS_INVALID")
        if origin != 0:
            raise _error("EDIT_LIST_ORIGIN_NOT_APPLIED")
        if any(later <= earlier for earlier, later in zip(dts, dts[1:])):
            raise _error("SNAPSHOT_DECODE_TIMESTAMPS_INVALID")
        presentation_deltas = tuple(later - earlier for earlier, later in zip(pts, pts[1:]))
        observed_vfr = len(set(presentation_deltas)) > 1
        observed_reordering = pts != dts
        if declared_vfr != observed_vfr:
            raise _error("SNAPSHOT_VFR_DECLARATION_MISMATCH")
        if declared_reordering != observed_reordering:
            raise _error("SNAPSHOT_REORDERING_DECLARATION_MISMATCH")
        self.verify(snapshot)
        body = {
            "schema_version": 2,
            "snapshot_id": snapshot.manifest_path.parent.name,
            "snapshot_manifest_sha256": snapshot.manifest_sha256,
            "source_revision_id": snapshot.source_revision_id,
            "source_sha256": snapshot.sha256,
            "source_byte_count": snapshot.byte_count,
            "selected_stream_index": selected_stream_index,
            "stream_count": stream_count,
            "timebase": {"num": 1, "den": timescale},
            "pts_ticks": list(pts),
            "dts_ticks": list(dts),
            "declared_vfr": declared_vfr,
            "declared_reordering": declared_reordering,
            "duration_ts": duration,
            "duration_consistency": consistency,
            "tail_duration_ticks": tail,
            "presentation_origin_ticks": origin,
            "stream_handler": handler,
            "stream_identity_derivation": identity,
            "composition_offsets": list(offsets),
        }
        evidence_sha256 = hashlib.sha256(_canonical_json(body).encode("utf-8")).hexdigest()
        return VerifiedSourceTemporalBindingV2(
            snapshot_id=body["snapshot_id"],
            snapshot_manifest_sha256=snapshot.manifest_sha256,
            source_revision_id=snapshot.source_revision_id,
            source_sha256=snapshot.sha256,
            source_byte_count=snapshot.byte_count,
            selected_stream_index=selected_stream_index,
            stream_count=stream_count,
            timebase_num=1,
            timebase_den=timescale,
            pts_ticks=pts,
            dts_ticks=dts,
            declared_vfr=declared_vfr,
            declared_reordering=declared_reordering,
            duration_ts=duration,
            duration_consistency=consistency,
            tail_duration_ticks=tail,
            presentation_origin_ticks=origin,
            stream_handler=handler,
            stream_identity_derivation=identity,
            composition_offsets=offsets,
            evidence_sha256=evidence_sha256,
        )

    def verify_temporal_authority(
        self, snapshot: VerifiedSourceSnapshot, evidence: Any,
    ) -> VerifiedSourceTemporalBinding | VerifiedSourceTemporalBindingV2:
        """Recompute and compare a temporal binding before a consumer uses it.

        Owner-approved bounded A'-7 D-3: the receipt's version pins the measurement
        and the closed field set.  Versions are dispatched *before* any
        version-specific field gate, so a v1 receipt relabelled as v2 can never be
        silently upgraded, and a v2 receipt can never be downgraded to v1.
        """
        if not isinstance(evidence, dict) or "schema_version" not in evidence:
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID")
        version = evidence["schema_version"]
        if type(version) is not int:
            # Historical type-layer refusal is preserved for a malformed version label.
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID")
        if version == 1:
            binding = self._verify_temporal_evidence_v1(snapshot, evidence)
        elif version == 2:
            if set(evidence) == _V1_EVIDENCE_FIELDS:
                # A v1 receipt with only its version label changed is not v2 evidence.
                raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH")
            binding = self._verify_temporal_evidence_v2(snapshot, evidence)
        else:
            if set(evidence) == _V1_EVIDENCE_FIELDS:
                raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH")
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID")
        if _canonical_json(binding.as_evidence()) != _canonical_json(evidence):
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_BINDING_MISMATCH")
        return binding

    def _verify_temporal_evidence_v1(
        self, snapshot: VerifiedSourceSnapshot, evidence: dict[str, Any],
    ) -> VerifiedSourceTemporalBinding:
        """Schema-v1 field/type/declaration gates plus a v1 re-measurement."""
        if set(evidence) != _V1_EVIDENCE_FIELDS:
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID")
        if (type(evidence.get("schema_version")) is not int
                or type(evidence.get("selected_stream_index")) is not int
                or type(evidence.get("stream_count")) is not int
                or type(evidence.get("source_byte_count")) is not int
                or not isinstance(evidence.get("timebase"), dict)
                or set(evidence["timebase"]) != {"num", "den"}
                or any(type(value) is not int for value in evidence["timebase"].values())
                or not isinstance(evidence.get("pts_ticks"), list)
                or not isinstance(evidence.get("dts_ticks"), list)
                or any(type(value) is not int for value in evidence["pts_ticks"] + evidence["dts_ticks"])
                or not _digest(evidence.get("evidence_sha256"))):
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID")
        if type(evidence.get("declared_vfr")) is not bool or type(evidence.get("declared_reordering")) is not bool:
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_DECLARATION_INVALID")
        return self.bind_temporal_authority(
            snapshot,
            selected_stream_index=evidence.get("selected_stream_index"),
            declared_vfr=evidence["declared_vfr"],
            declared_reordering=evidence["declared_reordering"],
        )

    def _verify_temporal_evidence_v2(
        self, snapshot: VerifiedSourceSnapshot, evidence: dict[str, Any],
    ) -> VerifiedSourceTemporalBindingV2:
        """Schema-v2 closed field/type/declaration gates plus a v2 re-measurement."""
        if set(evidence) != _V2_EVIDENCE_FIELDS:
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_FIELDS_INVALID")
        pts = evidence.get("pts_ticks")
        dts = evidence.get("dts_ticks")
        offsets = evidence.get("composition_offsets")
        timebase = evidence.get("timebase")
        if (type(evidence.get("selected_stream_index")) is not int
                or type(evidence.get("stream_count")) is not int
                or type(evidence.get("source_byte_count")) is not int
                or not isinstance(timebase, dict)
                or set(timebase) != {"num", "den"}
                or any(type(value) is not int for value in timebase.values())
                or not isinstance(pts, list)
                or not isinstance(dts, list)
                or not isinstance(offsets, list)
                or any(type(value) is not int for value in (*pts, *dts, *offsets))
                or type(evidence.get("duration_ts")) is not int
                or type(evidence.get("duration_consistency")) is not str
                or type(evidence.get("tail_duration_ticks")) is not int
                or type(evidence.get("presentation_origin_ticks")) is not int
                or not isinstance(evidence.get("stream_handler"), str)
                or not isinstance(evidence.get("stream_identity_derivation"), str)
                or not _digest(evidence.get("evidence_sha256"))):
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_TYPES_INVALID")
        if type(evidence.get("declared_vfr")) is not bool or type(evidence.get("declared_reordering")) is not bool:
            raise _error("SNAPSHOT_TEMPORAL_EVIDENCE_DECLARATION_INVALID")
        return self.bind_temporal_authority_v2(
            snapshot,
            selected_stream_index=evidence.get("selected_stream_index"),
            declared_vfr=evidence["declared_vfr"],
            declared_reordering=evidence["declared_reordering"],
        )


def _assert_strict_private_dir(directory: Path) -> None:
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700:
        raise SourceSnapshotError("SNAPSHOT_DIRECTORY_PERMISSIONS_UNSAFE")
    if info.st_uid != os.getuid():
        raise SourceSnapshotError("SNAPSHOT_DIRECTORY_PERMISSIONS_UNSAFE")


def _check_evidence_dirs_strict(checked_dirs: list[Path], store_root: Path) -> None:
    for directory in checked_dirs:
        _assert_strict_private_dir(directory)
    if store_root.is_symlink() or store_root.parent.is_symlink():
        raise SourceSnapshotError("SNAPSHOT_STORE_PATH_SUBSTITUTED")


def _assert_evidence_manifest_path(snapshot_path: Path, manifest_path: Path, snapshot_id: Any) -> Path:
    receipt_dir = manifest_path.parent
    if (snapshot_path.is_absolute(), manifest_path.is_absolute()) != (True, True):
        raise SourceSnapshotError("SNAPSHOT_PATH_BINDING_INVALID")
    if (receipt_dir.name, receipt_dir.parent.name, manifest_path) != (
        snapshot_id,
        "snapshots",
        receipt_dir / "manifest.json",
    ):
        raise SourceSnapshotError("SNAPSHOT_PATH_BINDING_INVALID")
    return receipt_dir


def _is_v2_blob_path(snapshot_path: Path, store_root: Path) -> bool:
    if snapshot_path.parent.parent != store_root / "blobs":
        return False
    return _digest(snapshot_path.name) and snapshot_path.parent.name == snapshot_path.name[:2]


def _validate_evidence_paths(
    evidence: dict[str, Any],
) -> tuple[Path, Path, Path, bool]:
    snapshot_path = Path(evidence["snapshot_path"])
    manifest_path = Path(evidence["manifest_path"])
    receipt_dir = _assert_evidence_manifest_path(snapshot_path, manifest_path, evidence["snapshot_id"])
    store_root = receipt_dir.parent.parent
    is_v1_layout = snapshot_path.parent == receipt_dir
    is_v2_layout = _is_v2_blob_path(snapshot_path, store_root)
    if not is_v1_layout and not is_v2_layout:
        raise SourceSnapshotError("SNAPSHOT_PATH_BINDING_INVALID")
    checked_dirs = [store_root, receipt_dir.parent, receipt_dir]
    if is_v2_layout:
        checked_dirs.extend((store_root / "blobs", snapshot_path.parent))
    _check_evidence_dirs_strict(checked_dirs, store_root)
    return snapshot_path, manifest_path, store_root, is_v1_layout


def _verify_v2_evidence_manifest(
    manifest: dict[str, Any],
    layout: tuple[bool, Path, Path],
    source_digest: str,
) -> None:
    is_v1_layout, snapshot_path, store_root = layout
    expected_rel = _blob_relpath(source_digest)
    actual = (is_v1_layout, snapshot_path, set(manifest), manifest.get("blob_relpath"))
    expected = (False, store_root / expected_rel, _V2_MANIFEST_FIELDS, expected_rel)
    if actual != expected:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")
    if manifest.get("capture_method") not in _CAPTURE_METHODS:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")


def _verify_v1_evidence_manifest(manifest: dict[str, Any], is_v1_layout: bool) -> None:
    if not is_v1_layout or set(manifest) != _V1_MANIFEST_FIELDS:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")


def _verify_evidence_manifest_schema(
    manifest: Any,
    layout: tuple[bool, Path, Path],
    source_digest: str,
) -> None:
    if not isinstance(manifest, dict) or type(manifest.get("schema_version")) is not int:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")
    schema_version = manifest["schema_version"]
    if schema_version == 1:
        _verify_v1_evidence_manifest(manifest, layout[0])
        return
    if schema_version == 2:
        _verify_v2_evidence_manifest(manifest, layout, source_digest)
        return
    raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")


def verify_snapshot_evidence(evidence: Any) -> None:
    """Verify a persisted snapshot evidence projection without changing state."""
    if not isinstance(evidence, dict):
        raise SourceSnapshotError("SNAPSHOT_EVIDENCE_INVALID")
    required = {
        "snapshot_id", "snapshot_path", "manifest_path", "snapshot_sha256",
        "source_byte_count", "source_locator", "authorization_id", "source_revision_id",
        "snapshot_manifest_sha256", "max_source_bytes", "max_store_bytes",
    }
    if set(evidence) != required:
        raise SourceSnapshotError("SNAPSHOT_EVIDENCE_FIELDS_INVALID")
    if (not _digest(evidence["snapshot_sha256"])
            or not _digest(evidence["snapshot_manifest_sha256"])
            or type(evidence["source_byte_count"]) is not int
            or type(evidence["max_source_bytes"]) is not int
            or type(evidence["max_store_bytes"]) is not int
            or evidence["source_byte_count"] < 0
            or evidence["max_source_bytes"] <= 0
            or evidence["max_store_bytes"] <= 0
            or evidence["source_byte_count"] > evidence["max_source_bytes"]
            or evidence["source_byte_count"] > evidence["max_store_bytes"]):
        raise SourceSnapshotError("SNAPSHOT_EVIDENCE_LIMIT_OR_DIGEST_INVALID")
    snapshot_path, manifest_path, store_root, is_v1_layout = _validate_evidence_paths(evidence)
    source_fd = _open_regular_nofollow(snapshot_path)
    manifest_fd = _open_regular_nofollow(manifest_path)
    try:
        source_count, source_digest = _digest_fd(source_fd, limit=evidence["max_source_bytes"])
        manifest_count, manifest_digest = _digest_fd(manifest_fd, limit=1024 * 1024)
        os.lseek(manifest_fd, 0, os.SEEK_SET)
        manifest_raw = os.read(manifest_fd, manifest_count + 1)
        if stat.S_IMODE(os.fstat(source_fd).st_mode) != 0o400 or stat.S_IMODE(os.fstat(manifest_fd).st_mode) != 0o400:
            raise SourceSnapshotError("SNAPSHOT_FILE_PERMISSIONS_UNSAFE")
    finally:
        os.close(source_fd)
        os.close(manifest_fd)
    if source_count != evidence["source_byte_count"] or source_digest != evidence["snapshot_sha256"]:
        raise SourceSnapshotError("SNAPSHOT_DIGEST_MISMATCH")
    if manifest_digest != evidence["snapshot_manifest_sha256"]:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_DIGEST_MISMATCH")
    try:
        manifest = json.loads(manifest_raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_UNREADABLE") from exc
    _verify_evidence_manifest_schema(manifest, (is_v1_layout, snapshot_path, store_root), source_digest)
    if (manifest.get("retention") != _RETENTION_POLICY
            or manifest.get("threat_model") != _THREAT_MODEL
            or any(type(manifest.get(key)) is not int for key in (
                "source_byte_count", "max_source_bytes", "max_store_bytes"))
            or manifest.get("snapshot_sha256") != source_digest
            or manifest.get("source_byte_count") != source_count
            or manifest.get("source_locator") != evidence["source_locator"]
            or manifest.get("source_revision_id") != evidence["source_revision_id"]
            or manifest.get("authorization_id") != evidence["authorization_id"]
            or manifest.get("max_source_bytes") != evidence["max_source_bytes"]
            or manifest.get("max_store_bytes") != evidence["max_store_bytes"]
            or manifest.get("snapshot_id") != evidence["snapshot_id"]):
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_BINDING_MISMATCH")
    supplied = manifest.pop("manifest_sha256", None)
    expected = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
    if supplied != expected:
        raise SourceSnapshotError("SNAPSHOT_MANIFEST_CONTENT_DIGEST_MISMATCH")
