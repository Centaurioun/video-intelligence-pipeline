"""Attempt-scoped, digest-bound media snapshots for local tools.

The private snapshot is byte authority for the lifetime of its lease. File mode
bits reduce accidental mutation; this module does not defend against a hostile
same-UID process, privileged actor, or compromised host.
"""

from __future__ import annotations

import hashlib
import errno
import os
import stat
import tempfile
import threading
import uuid
from pathlib import Path


_CHUNK_SIZE = 1024 * 1024

class MediaSourceError(RuntimeError):
    """A media source could not be safely acquired or used."""

    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


def _stat_identity(value: os.stat_result) -> tuple[int, int, int, int, int]:
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns


def _lstat_regular(path: Path) -> os.stat_result:
    try:
        value = path.lstat()
    except OSError as exc:
        raise MediaSourceError("SOURCE_UNREADABLE") from exc
    if not stat.S_ISREG(value.st_mode):
        raise MediaSourceError("SOURCE_NOT_REGULAR")
    return value


def _open_source(path: Path) -> int:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        return os.open(path, flags)
    except OSError as exc:
        if isinstance(exc, PermissionError) or exc.errno in (errno.EACCES, errno.ENOENT):
            raise MediaSourceError("SOURCE_UNREADABLE") from exc
        if exc.errno == errno.ELOOP:
            raise MediaSourceError("SOURCE_NOT_REGULAR") from exc
        raise MediaSourceError("SOURCE_OPEN_FAILED") from exc


def _write_all(fd: int, content: bytes, digest: "hashlib._Hash") -> None:
    offset = 0
    while offset < len(content):
        try:
            count = os.write(fd, content[offset:])
        except OSError as exc:
            raise MediaSourceError("SNAPSHOT_WRITE_FAILED") from exc
        if count <= 0:
            raise MediaSourceError("SNAPSHOT_WRITE_FAILED")
        digest.update(content[offset : offset + count])
        offset += count


def _copy_bounded(source_fd: int, snapshot_fd: int, max_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    copied = 0
    while True:
        try:
            chunk = os.read(source_fd, _CHUNK_SIZE)
        except OSError as exc:
            raise MediaSourceError("SOURCE_READ_FAILED") from exc
        if not chunk:
            break
        if copied + len(chunk) > max_bytes:
            raise MediaSourceError("BYTE_LIMIT_EXCEEDED")
        _write_all(snapshot_fd, chunk, digest)
        copied += len(chunk)
    return digest.hexdigest(), copied


def _read_and_hash(fd: int, *, max_bytes: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    while True:
        try:
            chunk = os.read(fd, _CHUNK_SIZE)
        except OSError as exc:
            raise MediaSourceError("SNAPSHOT_READ_FAILED") from exc
        if not chunk:
            break
        size += len(chunk)
        if size > max_bytes:
            raise MediaSourceError("SNAPSHOT_REHASH_MISMATCH")
        digest.update(chunk)
    return digest.hexdigest(), size


def _safe_remove(path: Path | None, expected_identity: tuple[int, int] | None, *, directory: bool) -> str | None:
    if path is None:
        return None
    if expected_identity is None:
        try:
            path.lstat()
        except FileNotFoundError:
            return None
        except OSError:
            return "CLEANUP_STAT_FAILED"
        return "CLEANUP_IDENTITY_UNAVAILABLE"
    try:
        observed = path.lstat()
        if (observed.st_dev, observed.st_ino) != expected_identity:
            return "CLEANUP_TARGET_CHANGED"
        if directory:
            path.rmdir()
        else:
            path.unlink()
        return None
    except FileNotFoundError:
        return None
    except OSError as exc:
        return "CLEANUP_FAILED_" + exc.__class__.__name__.upper()


def _cleanup_paths(path: Path | None, path_identity: tuple[int, int] | None,
                   directory: Path | None, directory_identity: tuple[int, int] | None) -> tuple[str, ...]:
    errors = []
    path_error = _safe_remove(path, path_identity, directory=False)
    if path_error:
        errors.append(path_error)
    directory_error = _safe_remove(directory, directory_identity, directory=True)
    if directory_error:
        errors.append(directory_error)
    return tuple(errors)


class MediaSourceCapability:
    """Opaque live reference to one verified private snapshot."""

    __slots__ = (
        "_path", "_source_locators", "_snapshot_identity", "_directory", "_directory_identity",
        "_live", "_secret", "_source_occurrence", "_attempt_id", "_acquisition_id",
        "_expected_sha256", "_verified_sha256", "_byte_count", "_source_identity",
        "_lock", "_condition", "_state", "_active_uses", "_cleanup_errors",
    )

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("MediaSourceCapability is immutable")

    def __init__(self, *args, **kwargs):
        raise TypeError("MediaSourceCapability instances are minted only by acquisition")

    @property
    def source_occurrence(self) -> str:
        self._require_live()
        return self._source_occurrence

    @property
    def attempt_id(self) -> str:
        self._require_live()
        return self._attempt_id

    @property
    def acquisition_id(self) -> str:
        self._require_live()
        return self._acquisition_id

    @property
    def expected_sha256(self) -> str:
        self._require_live()
        return self._expected_sha256

    @property
    def verified_sha256(self) -> str:
        self._require_live()
        return self._verified_sha256

    @property
    def byte_count(self) -> int:
        self._require_live()
        return self._byte_count

    def _require_live(self) -> None:
        lock = getattr(self, "_lock", None)
        if lock is None or getattr(self, "_live", False) is not True:
            raise MediaSourceError("CAPABILITY_EXPIRED")
        with lock:
            if getattr(self, "_state", None) == "CLOSED" or getattr(self, "_live", False) is not True:
                raise MediaSourceError("CAPABILITY_EXPIRED")


    def _tool_input_path(self) -> Path:
        self._require_live()
        return self._path

    def _use_guard(self):
        """Context manager for in-flight tool operations.

        Atomically increments active-use count if OPEN; rejects if CLOSING or CLOSED.
        Releases active-use on exit and notifies waiting close() callers.
        """
        capability = self

        class _Guard:
            def __enter__(self):
                with capability._lock:
                    if capability._state != "OPEN" or not capability._live:
                        raise MediaSourceError("CAPABILITY_EXPIRED")
                    object.__setattr__(capability, "_active_uses", capability._active_uses + 1)
                return capability

            def __exit__(self, exc_type, exc, tb):
                with capability._lock:
                    object.__setattr__(capability, "_active_uses", capability._active_uses - 1)
                    if capability._active_uses == 0:
                        capability._condition.notify_all()

        return _Guard()

    def verify_snapshot(self) -> tuple[str, int]:
        self._require_live()
        try:
            directory_stat = self._directory.lstat()
            if (directory_stat.st_dev, directory_stat.st_ino) != self._directory_identity:
                raise MediaSourceError("SNAPSHOT_CORRUPTED")
            if not stat.S_ISDIR(directory_stat.st_mode) or stat.S_IMODE(directory_stat.st_mode) != 0o700:
                raise MediaSourceError("SNAPSHOT_CORRUPTED")
            flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
            fd = os.open(self._path, flags)
        except MediaSourceError:
            raise
        except OSError as exc:
            raise MediaSourceError("SNAPSHOT_CORRUPTED") from exc
        try:
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) != self._snapshot_identity:
                raise MediaSourceError("SNAPSHOT_CORRUPTED")
            if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600:
                raise MediaSourceError("SNAPSHOT_CORRUPTED")
            try:
                digest, count = _read_and_hash(fd, max_bytes=self._byte_count)
            except MediaSourceError as exc:
                if exc.code == "SNAPSHOT_REHASH_MISMATCH":
                    raise MediaSourceError("SNAPSHOT_CORRUPTED") from exc
                raise
        finally:
            os.close(fd)
        if digest != self._verified_sha256 or count != self._byte_count:
            raise MediaSourceError("SNAPSHOT_CORRUPTED")
        return digest, count

    def _expire(self) -> tuple[str, ...]:
        with self._lock:
            if self._state == "CLOSED":
                return self._cleanup_errors
            if self._state == "CLOSING":
                while self._state == "CLOSING":
                    self._condition.wait()
                return self._cleanup_errors

            object.__setattr__(self, "_state", "CLOSING")
            while self._active_uses > 0:
                self._condition.wait()

            # All active uses completed, perform cleanup once
            try:
                cleanup_errors = _cleanup_paths(
                    self._path, self._snapshot_identity, self._directory, self._directory_identity
                )
            finally:
                object.__setattr__(self, "_live", False)
                object.__setattr__(self, "_state", "CLOSED")
                object.__setattr__(self, "_cleanup_errors", cleanup_errors if 'cleanup_errors' in locals() else ())
                self._condition.notify_all()

            return self._cleanup_errors


class MediaSourceLease:
    """Context-managed owner of a single capability and its private paths."""

    __slots__ = ("_capability", "_entered", "_closed", "_lock")

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("MediaSourceLease is immutable")

    def __init__(self, *args, **kwargs):
        raise TypeError("MediaSourceLease instances are minted only by acquisition")

    def __enter__(self) -> MediaSourceCapability:
        with self._lock:
            if self._entered or self._closed:
                raise MediaSourceError("LEASE_NOT_REUSABLE")
            object.__setattr__(self, "_entered", True)
            return self._capability

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            self.close()
        except MediaSourceError as cleanup_exc:
            if exc is None:
                raise
            if hasattr(exc, "add_note"):
                exc.add_note(str(cleanup_exc))
            return None

    def close(self) -> None:
        cleanup_errors = self._capability._expire()
        with self._lock:
            object.__setattr__(self, "_closed", True)
        if cleanup_errors:
            raise MediaSourceError("CLEANUP_FAILED: " + ",".join(cleanup_errors))




def acquire_media_source(*, source_occurrence: str, external_locator: str | os.PathLike[str],
                         expected_sha256: str, attempt_id: str | int, max_bytes: int,
                         temp_root: str | os.PathLike[str] | None = None) -> MediaSourceLease:
    """Copy and verify a regular source into a unique private snapshot lease."""
    if not isinstance(source_occurrence, str) or not source_occurrence.strip():
        raise MediaSourceError("INVALID_SOURCE_OCCURRENCE")
    if not isinstance(attempt_id, (str, int)) or not str(attempt_id).strip():
        raise MediaSourceError("INVALID_ATTEMPT_ID")
    if isinstance(attempt_id, int) and attempt_id < 0:
        raise MediaSourceError("INVALID_ATTEMPT_ID")
    if not isinstance(expected_sha256, str) or len(expected_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_sha256):
        raise MediaSourceError("INVALID_EXPECTED_SHA256")
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 0:
        raise MediaSourceError("INVALID_BYTE_LIMIT")

    source = Path(external_locator).absolute()
    source_locators = tuple(dict.fromkeys((os.fspath(external_locator), os.fspath(source))))
    before = _lstat_regular(source)
    source_fd = -1
    snapshot_fd = -1
    directory: Path | None = None
    snapshot: Path | None = None
    directory_identity = None
    snapshot_identity = None
    published = False
    failure: BaseException | None = None
    try:
        try:
            source_fd = _open_source(source)
        except OSError as exc:
            raise MediaSourceError("SOURCE_UNREADABLE") from exc
        opened = os.fstat(source_fd)
        if not stat.S_ISREG(opened.st_mode) or _stat_identity(before) != _stat_identity(opened):
            raise MediaSourceError("SOURCE_CHANGED_DURING_COPY")

        try:
            directory = Path(tempfile.mkdtemp(prefix="vip-media-source-", dir=temp_root))
            directory_stat = directory.lstat()
            directory_identity = (directory_stat.st_dev, directory_stat.st_ino)
            os.chmod(directory, 0o700)
            snapshot = directory / "source.snapshot"
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
            snapshot_fd = os.open(snapshot, flags, 0o600)
            snapshot_stat = os.fstat(snapshot_fd)
            snapshot_identity = (snapshot_stat.st_dev, snapshot_stat.st_ino)
            os.fchmod(snapshot_fd, 0o600)
            snapshot_stat = os.fstat(snapshot_fd)
            if not stat.S_ISREG(snapshot_stat.st_mode):
                raise MediaSourceError("SNAPSHOT_CREATE_FAILED")
            snapshot_identity = (snapshot_stat.st_dev, snapshot_stat.st_ino)
        except MediaSourceError:
            raise
        except OSError as exc:
            raise MediaSourceError("SNAPSHOT_CREATE_FAILED") from exc

        copied_sha, copied_count = _copy_bounded(source_fd, snapshot_fd, max_bytes)
        try:
            os.fsync(snapshot_fd)
        except OSError as exc:
            raise MediaSourceError("SNAPSHOT_FLUSH_FAILED") from exc
        os.close(snapshot_fd)
        snapshot_fd = -1

        after_fd = os.fstat(source_fd)
        after_path = _lstat_regular(source)
        if _stat_identity(opened) != _stat_identity(after_fd) or _stat_identity(opened) != _stat_identity(after_path):
            raise MediaSourceError("SOURCE_CHANGED_DURING_COPY")
        if copied_sha != expected_sha256:
            raise MediaSourceError("DIGEST_MISMATCH")

        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            snapshot_read_fd = os.open(snapshot, flags)
        except OSError as exc:
            raise MediaSourceError("SNAPSHOT_REHASH_MISMATCH") from exc
        try:
            snapshot_stat = os.fstat(snapshot_read_fd)
            if (snapshot_stat.st_dev, snapshot_stat.st_ino) != snapshot_identity:
                raise MediaSourceError("SNAPSHOT_REHASH_MISMATCH")
            private_sha, private_count = _read_and_hash(snapshot_read_fd, max_bytes=max_bytes)
        finally:
            os.close(snapshot_read_fd)
        if private_sha != copied_sha or private_count != copied_count or private_sha != expected_sha256:
            raise MediaSourceError("SNAPSHOT_REHASH_MISMATCH")

        acquisition_id = uuid.uuid4().hex
        capability = object.__new__(MediaSourceCapability)
        shared_lock = threading.Lock()
        shared_condition = threading.Condition(shared_lock)
        for name, value in (
            ("_path", snapshot), ("_source_locators", source_locators),
            ("_source_identity", (opened.st_dev, opened.st_ino)),
            ("_snapshot_identity", snapshot_identity), ("_directory", directory),
            ("_directory_identity", directory_identity), ("_live", True),
            ("_source_occurrence", source_occurrence), ("_attempt_id", str(attempt_id)),
            ("_acquisition_id", acquisition_id), ("_expected_sha256", expected_sha256),
            ("_verified_sha256", private_sha), ("_byte_count", private_count),
            ("_lock", shared_lock), ("_condition", shared_condition),
            ("_state", "OPEN"), ("_active_uses", 0), ("_cleanup_errors", ()),
        ):
            object.__setattr__(capability, name, value)
        lease = object.__new__(MediaSourceLease)
        object.__setattr__(lease, "_capability", capability)
        object.__setattr__(lease, "_entered", False)
        object.__setattr__(lease, "_closed", False)
        object.__setattr__(lease, "_lock", shared_lock)
        published = True
        return lease
    except MediaSourceError as exc:
        failure = exc
        raise
    except OSError as exc:
        failure = MediaSourceError("SOURCE_ACQUISITION_FAILED")
        raise failure from exc
    finally:
        if source_fd >= 0:
            os.close(source_fd)
        if snapshot_fd >= 0:
            os.close(snapshot_fd)
        if not published and snapshot is not None:
            cleanup_errors = _cleanup_paths(snapshot, snapshot_identity, directory, directory_identity)
            if cleanup_errors:
                cleanup_message = "snapshot acquisition cleanup: " + ",".join(cleanup_errors)
                if failure is not None and hasattr(failure, "add_note"):
                    failure.add_note(cleanup_message)
                elif failure is None:
                    raise MediaSourceError("CLEANUP_FAILED: " + ",".join(cleanup_errors))
        elif not published and directory is not None:
            cleanup_errors = _cleanup_paths(None, None, directory, directory_identity)
            if cleanup_errors:
                if failure is not None and hasattr(failure, "add_note"):
                    failure.add_note("snapshot acquisition cleanup: " + ",".join(cleanup_errors))
                elif failure is None:
                    raise MediaSourceError("CLEANUP_FAILED: " + ",".join(cleanup_errors))


def capability_from_record(_record: object) -> None:
    """Durable descriptions never restore or mint a live capability."""
    return None
