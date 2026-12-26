"""Descriptor-pinned sealed custody for verified source snapshots.

Same-account custody boundary:
- Protects against cooperating or competing same-account filesystem actors
  performing in-place mutation or pathname replacement on the staged snapshot
  between handoff validation, probe, sampling, embedding, reuse, and commit.
- On Linux, streams verified bytes once into an anonymous kernel-sealed memfd
  (``F_SEAL_WRITE | F_SEAL_SHRINK | F_SEAL_GROW | F_SEAL_SEAL``) addressed via
  ``/proc/self/fd/<fd>`` so no filesystem pathname exists and kernel seals
  reject writes/resizes with ``EPERM``.
- On non-memfd POSIX platforms (e.g. macOS), streams verified bytes once into
  an unlinked regular file (``st_nlink == 0``, mode ``0o400``) addressed via
  ``/dev/fd/<fd>`` and verifies ``fstat`` and full-FD SHA-256 before commit.
- Does not claim protection against arbitrary process-memory modification,
  privileged (root) attackers, or a fully compromised execution environment.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import errno
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
from typing import Iterator

from persistent_local_index._snapshot_handoff import (
    VerifiedSourceSnapshot,
    validate_verified_snapshot,
)

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_MFD_CLOEXEC = getattr(os, "MFD_CLOEXEC", 0)
_MFD_ALLOW_SEALING = getattr(os, "MFD_ALLOW_SEALING", 0)
_F_ADD_SEALS = getattr(fcntl, "F_ADD_SEALS", None)
_F_GET_SEALS = getattr(fcntl, "F_GET_SEALS", None)
_ALL_IMMUTABLE_SEALS = (
    getattr(fcntl, "F_SEAL_SEAL", 0)
    | getattr(fcntl, "F_SEAL_SHRINK", 0)
    | getattr(fcntl, "F_SEAL_GROW", 0)
    | getattr(fcntl, "F_SEAL_WRITE", 0)
)
_STREAM_CHUNK_BYTES = 1024 * 1024
_SYMLINK_ERRNOS = {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}
_FD_PATH_RE = re.compile(r"\A/(?:proc/self|dev)/fd/([0-9]+)\Z")


def _supports_sealed_memfd() -> bool:
    return all((
        hasattr(os, "memfd_create"),
        _MFD_ALLOW_SEALING != 0,
        _F_ADD_SEALS is not None,
        _F_GET_SEALS is not None,
        _ALL_IMMUTABLE_SEALS != 0,
    ))


def _stat_fingerprint(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    written = 0
    while written < len(view):
        written += os.write(fd, view[written:])


def _check_regular_single_link(info: os.stat_result) -> None:
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_SYMLINK_REFUSED")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_NOT_REGULAR_FILE")
    if info.st_nlink != 1:
        raise ValueError("VERIFIED_SNAPSHOT_HARDLINK_REFUSED")


def _lstat_regular_snapshot(snapshot_path: Path) -> os.stat_result:
    try:
        info = snapshot_path.lstat()
    except OSError as exc:
        raise ValueError("VERIFIED_SNAPSHOT_UNREADABLE") from exc
    _check_regular_single_link(info)
    return info


def _open_parent_dir_nofollow(parent: Path) -> int:
    try:
        return os.open(
            os.fspath(parent),
            os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
        )
    except OSError as exc:
        raise ValueError("VERIFIED_SNAPSHOT_PARENT_INVALID") from exc


def _open_leaf_nofollow(parent_fd: int, leaf_name: str) -> int:
    try:
        return os.open(
            leaf_name,
            os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC,
            dir_fd=parent_fd,
        )
    except OSError as exc:
        if exc.errno in _SYMLINK_ERRNOS:
            raise ValueError("VERIFIED_SNAPSHOT_SYMLINK_REFUSED") from exc
        raise ValueError("VERIFIED_SNAPSHOT_UNREADABLE") from exc


def _fstat_regular_snapshot(fd: int, linfo: os.stat_result) -> os.stat_result:
    before = os.fstat(fd)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("VERIFIED_SNAPSHOT_NOT_REGULAR_FILE")
    if before.st_nlink != 1:
        raise ValueError("VERIFIED_SNAPSHOT_HARDLINK_REFUSED")
    if (before.st_dev, before.st_ino) != (linfo.st_dev, linfo.st_ino):
        raise ValueError("VERIFIED_SNAPSHOT_IDENTITY_CHANGED")
    return before


def _open_snapshot_source_fd(snapshot_path: Path) -> tuple[int, os.stat_result]:
    linfo = _lstat_regular_snapshot(snapshot_path)
    parent_fd = _open_parent_dir_nofollow(snapshot_path.parent)
    try:
        fd = _open_leaf_nofollow(parent_fd, snapshot_path.name)
    finally:
        os.close(parent_fd)
    try:
        return fd, _fstat_regular_snapshot(fd, linfo)
    except BaseException:
        os.close(fd)
        raise


def _allocate_unlinked_fd() -> int:
    stage_dir = Path(tempfile.mkdtemp(prefix="vip-custody-"))
    os.chmod(stage_dir, 0o700)
    try:
        dir_fd = _open_parent_dir_nofollow(stage_dir)
        try:
            dst_fd = os.open(
                "custody.bin",
                os.O_RDWR | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC,
                0o600,
                dir_fd=dir_fd,
            )
            os.unlink("custody.bin", dir_fd=dir_fd)
            return dst_fd
        finally:
            os.close(dir_fd)
    finally:
        try:
            os.rmdir(stage_dir)
        except OSError:
            pass


def _allocate_custody_fd() -> tuple[int, bool]:
    if _supports_sealed_memfd():
        fd = os.memfd_create("vip-verified-snapshot", _MFD_ALLOW_SEALING | _MFD_CLOEXEC)
        return fd, True
    if sys.platform.startswith("linux"):
        raise ValueError("VERIFIED_SNAPSHOT_SEAL_UNAVAILABLE")
    return _allocate_unlinked_fd(), False


def _verify_stream_result(
    before: os.stat_result,
    after: os.stat_result,
    copied: int,
    digest_and_snapshot: tuple[str, VerifiedSourceSnapshot],
) -> None:
    digest, snapshot = digest_and_snapshot
    if _stat_fingerprint(after) != _stat_fingerprint(before):
        raise ValueError("VERIFIED_SNAPSHOT_MUTATED")
    if copied != snapshot.last_observed_size:
        raise ValueError("VERIFIED_SNAPSHOT_SIZE_MISMATCH")
    if digest != snapshot.source_sha256:
        raise ValueError("VERIFIED_SNAPSHOT_DIGEST_MISMATCH")


def _stream_and_verify_to_fd(
    src_fd: int,
    dst_fd: int,
    snapshot: VerifiedSourceSnapshot,
    before: os.stat_result,
) -> int:
    hasher = hashlib.sha256()
    copied = 0
    while chunk := os.read(src_fd, _STREAM_CHUNK_BYTES):
        hasher.update(chunk)
        _write_all(dst_fd, chunk)
        copied += len(chunk)
    _verify_stream_result(before, os.fstat(src_fd), copied, (hasher.hexdigest(), snapshot))
    return copied


def _require_immutable_seals(fd: int) -> None:
    seals = fcntl.fcntl(fd, _F_GET_SEALS)
    if (seals & _ALL_IMMUTABLE_SEALS) != _ALL_IMMUTABLE_SEALS:
        raise ValueError("VERIFIED_SNAPSHOT_SEAL_BROKEN")


def _lock_custody_fd(dst_fd: int, use_memfd: bool) -> tuple[int, ...]:
    os.lseek(dst_fd, 0, os.SEEK_SET)
    if use_memfd:
        try:
            fcntl.fcntl(dst_fd, _F_ADD_SEALS, _ALL_IMMUTABLE_SEALS)
            _require_immutable_seals(dst_fd)
        except OSError as exc:
            raise ValueError("VERIFIED_SNAPSHOT_SEAL_FAILED") from exc
        return ()
    os.fchmod(dst_fd, 0o400)
    return _stat_fingerprint(os.fstat(dst_fd))


def _custody_fd_path(fd: int) -> Path:
    if Path("/proc/self/fd").is_dir():
        return Path(f"/proc/self/fd/{fd}")
    return Path(f"/dev/fd/{fd}")


def _hash_fd_from_start(fd: int) -> str:
    os.lseek(fd, 0, os.SEEK_SET)
    hasher = hashlib.sha256()
    while chunk := os.read(fd, _STREAM_CHUNK_BYTES):
        hasher.update(chunk)
    os.lseek(fd, 0, os.SEEK_SET)
    return hasher.hexdigest()


@dataclass
class VerifiedSnapshotCustody:
    """Active descriptor-pinned custody handle for a verified snapshot."""

    path: Path
    fd: int
    size_bytes: int
    source_sha256: str
    sealed: bool
    baseline_stat: tuple[int, ...]
    _closed: bool = False

    def rewind(self) -> None:
        os.lseek(self.fd, 0, os.SEEK_SET)

    def _verify_sealed_memfd(self) -> None:
        _require_immutable_seals(self.fd)
        if os.fstat(self.fd).st_size != self.size_bytes:
            raise ValueError("VERIFIED_SNAPSHOT_SIZE_MISMATCH")

    def _verify_unlinked_fd(self) -> None:
        info = os.fstat(self.fd)
        if info.st_nlink != 0 or stat.S_IMODE(info.st_mode) != 0o400:
            raise ValueError("VERIFIED_SNAPSHOT_CUSTODY_VIOLATED")
        if _stat_fingerprint(info) != self.baseline_stat:
            raise ValueError("VERIFIED_SNAPSHOT_MUTATED")
        if _hash_fd_from_start(self.fd) != self.source_sha256:
            raise ValueError("VERIFIED_SNAPSHOT_DIGEST_MISMATCH")

    def verify_before_commit(self) -> None:
        if self.sealed:
            self._verify_sealed_memfd()
            return
        self._verify_unlinked_fd()

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            os.close(self.fd)


def _build_custody(snapshot: VerifiedSourceSnapshot) -> VerifiedSnapshotCustody:
    src_fd, before = _open_snapshot_source_fd(snapshot.snapshot_path)
    dst_fd, use_memfd = _allocate_custody_fd()
    try:
        try:
            copied = _stream_and_verify_to_fd(src_fd, dst_fd, snapshot, before)
        finally:
            os.close(src_fd)
        baseline = _lock_custody_fd(dst_fd, use_memfd)
        return VerifiedSnapshotCustody(
            path=_custody_fd_path(dst_fd),
            fd=dst_fd,
            size_bytes=copied,
            source_sha256=snapshot.source_sha256,
            sealed=use_memfd,
            baseline_stat=baseline,
        )
    except BaseException:
        os.close(dst_fd)
        raise


@contextmanager
def open_verified_snapshot_custody(
    verified_snapshot: VerifiedSourceSnapshot | None,
) -> Iterator[VerifiedSnapshotCustody | None]:
    """Pin and verify ``verified_snapshot`` bytes into an immutable descriptor."""
    if verified_snapshot is None:
        yield None
        return
    custody = _build_custody(verified_snapshot)
    try:
        yield custody
    finally:
        custody.close()


def rewind_custody(custody: VerifiedSnapshotCustody | None) -> None:
    if custody is not None:
        custody.rewind()


def verify_custody_before_commit(custody: VerifiedSnapshotCustody | None) -> None:
    if custody is not None:
        custody.verify_before_commit()


def fd_subprocess_kwargs(video: Path) -> dict[str, tuple[int, ...]]:
    """Return ``pass_fds`` kwargs and rewind when ``video`` is a custody fd path."""
    match = _FD_PATH_RE.fullmatch(str(video))
    if match is None:
        return {}
    fd = int(match.group(1))
    os.lseek(fd, 0, os.SEEK_SET)
    return {"pass_fds": (fd,)}


def read_verified_snapshot_bytes(
    verified_snapshot: VerifiedSourceSnapshot,
    expected_source_path: Path,
) -> bytes:
    """Single-read nofollow verification of ``verified_snapshot`` into memory."""
    snapshot = validate_verified_snapshot(verified_snapshot, expected_source_path)
    src_fd, before = _open_snapshot_source_fd(snapshot.snapshot_path)
    try:
        chunks: list[bytes] = []
        hasher = hashlib.sha256()
        while chunk := os.read(src_fd, _STREAM_CHUNK_BYTES):
            hasher.update(chunk)
            chunks.append(chunk)
        after = os.fstat(src_fd)
    finally:
        os.close(src_fd)
    payload = b"".join(chunks)
    _verify_stream_result(before, after, len(payload), (hasher.hexdigest(), snapshot))
    return payload


__all__ = [
    "VerifiedSnapshotCustody",
    "fd_subprocess_kwargs",
    "open_verified_snapshot_custody",
    "read_verified_snapshot_bytes",
    "rewind_custody",
    "verify_custody_before_commit",
]
