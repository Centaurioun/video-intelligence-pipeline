"""Self-contained custody I/O and exclusive atomic sealing for real-source probes.

Provides symlink-ancestor rejection (with macOS /private system-root alias
handling), O_NOFOLLOW | O_NONBLOCK regular-file validation and streaming
SHA-256 hashing, isolated 0o700 temporary probe roots, and exclusive os.link
artifact publication in small, low-complexity helpers.
"""
from __future__ import annotations

import errno
import hashlib
import os
import stat
import sys
import tempfile
import uuid
from pathlib import Path

_CHUNK_SIZE = 1024 * 1024
_DARWIN_SYSTEM_ALIASES = frozenset({(os.sep, "tmp"), (os.sep, "var"), (os.sep, "etc")})


class ProbeCustodyError(RuntimeError):
    """Internal custody I/O failure carrying a fail-closed refusal reason."""

    def __init__(self, reason: str, detail: str = "") -> None:
        self.reason = reason
        self.detail = detail
        super().__init__(f"{reason}: {detail}" if detail else reason)


def _read_symlink_target(path: Path) -> str:
    try:
        return os.readlink(path)
    except OSError:
        return ""


def _is_darwin_private_alias(ancestors: tuple[str, ...]) -> bool:
    if sys.platform != "darwin":
        return False
    if ancestors[:2] not in _DARWIN_SYSTEM_ALIASES:
        return False
    component = ancestors[1]
    target = _read_symlink_target(Path(os.sep, component))
    return target in (f"private/{component}", f"/private/{component}")


def _darwin_alias_start(ancestors: tuple[str, ...]) -> tuple[Path, int]:
    if _is_darwin_private_alias(ancestors):
        return Path(os.sep, "private", ancestors[1]), 2
    return Path(ancestors[0]), 1


def _absolute_raw_path(target: Path) -> Path:
    if target.is_absolute():
        return target
    return Path(os.getcwd()) / target


def _handle_missing_lstat(cur: Path, *, reason: str, allow_missing: bool, exc: OSError) -> None:
    if not allow_missing:
        raise ProbeCustodyError(reason, f"path does not exist: {cur}") from exc


def _lstat_or_none(cur: Path, *, reason: str, allow_missing: bool) -> os.stat_result | None:
    try:
        return os.lstat(cur)
    except FileNotFoundError as exc:
        _handle_missing_lstat(cur, reason=reason, allow_missing=allow_missing, exc=exc)
        return None
    except OSError as exc:
        raise ProbeCustodyError(reason, str(exc)) from exc


def _assert_not_symlink(st_mode: int, reason: str, detail: str) -> None:
    if stat.S_ISLNK(st_mode):
        raise ProbeCustodyError(reason, detail)


def _check_ancestor(cur: Path, *, reason: str, allow_missing: bool) -> None:
    info = _lstat_or_none(cur, reason=reason, allow_missing=allow_missing)
    if info is None:
        return
    _assert_not_symlink(info.st_mode, reason, f"ancestor is a symlink: {cur}")


def reject_symlink_ancestors(target: Path, *, reason: str, allow_missing: bool = False) -> None:
    """Reject any symlink component among the ancestor directories of ``target``."""
    parts = _absolute_raw_path(target).parts
    if len(parts) <= 2:
        return
    ancestors = parts[:-1]
    cur, start_idx = _darwin_alias_start(ancestors)
    for comp in ancestors[start_idx:]:
        cur = cur / comp
        _check_ancestor(cur, reason=reason, allow_missing=allow_missing)


def _close_fd(fd: int) -> None:
    if fd >= 0:
        os.close(fd)


def _raise_open_error(exc: OSError, target: Path, *, reason: str) -> None:
    if exc.errno == errno.ELOOP:
        raise ProbeCustodyError(reason, f"symlink not allowed: {target}") from exc
    raise ProbeCustodyError(reason, str(exc)) from exc


def _open_nofollow_readonly(target: Path, *, reason: str) -> int:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    try:
        return os.open(os.fspath(target), flags)
    except OSError as exc:
        _raise_open_error(exc, target, reason=reason)
        raise


def _stat_regular_fd(fd: int, target: Path, *, reason: str) -> os.stat_result:
    info = os.fstat(fd)
    if not stat.S_ISREG(info.st_mode):
        raise ProbeCustodyError(reason, f"not a regular file: {target}")
    return info


def _assert_regular_fd(fd: int, target: Path, *, reason: str) -> None:
    _stat_regular_fd(fd, target, reason=reason)


def validate_regular_source(target: Path, *, reason: str = "LOCAL_SOURCE_REQUIRED") -> None:
    """Validate that ``target`` is a regular file with no symlinked ancestors."""
    reject_symlink_ancestors(target, reason=reason)
    fd = _open_nofollow_readonly(target, reason=reason)
    try:
        _assert_regular_fd(fd, target, reason=reason)
    finally:
        _close_fd(fd)


def _hash_fd_chunks(stream: object) -> tuple[int, str]:
    digest = hashlib.sha256()
    total = 0
    for chunk in iter(lambda: stream.read(_CHUNK_SIZE), b""):
        total += len(chunk)
        digest.update(chunk)
    return total, digest.hexdigest()


def _stream_hash_fd_with_identity(
    fd: int, target: Path, *, reason: str,
) -> tuple[int, str, tuple[int, int]]:
    try:
        info = _stat_regular_fd(fd, target, reason=reason)
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            total, digest = _hash_fd_chunks(stream)
            return total, digest, (info.st_dev, info.st_ino)
    finally:
        _close_fd(fd)


def stream_hash_regular_with_identity(
    target: Path, *, reason: str,
) -> tuple[int, str, tuple[int, int]]:
    """Open ``target`` with O_NOFOLLOW | O_NONBLOCK and stream count, SHA-256, and (st_dev, st_ino)."""
    reject_symlink_ancestors(target, reason=reason)
    fd = _open_nofollow_readonly(target, reason=reason)
    return _stream_hash_fd_with_identity(fd, target, reason=reason)


def stream_hash_regular_nofollow(target: Path, *, reason: str) -> tuple[int, str]:
    """Open ``target`` with O_NOFOLLOW | O_NONBLOCK and stream its byte count and SHA-256."""
    total, digest, _ = stream_hash_regular_with_identity(target, reason=reason)
    return total, digest


def _is_inside_or_equal(candidate: Path, parent: Path) -> bool:
    resolved_candidate = _absolute_raw_path(candidate).resolve(strict=False)
    resolved_parent = _absolute_raw_path(parent).resolve(strict=False)
    return resolved_candidate.is_relative_to(resolved_parent)


def _assert_outside_source_parent(run_root: Path, source_parent: Path) -> None:
    if _is_inside_or_equal(run_root, source_parent):
        raise ProbeCustodyError(
            "INVALID_RUN_DIR",
            f"run_dir cannot be equal to or inside source parent: {run_root}",
        )


def _assert_existing_dir(path: Path, *, reason: str) -> None:
    info = _lstat_or_none(path, reason=reason, allow_missing=True)
    if info is None:
        return
    _assert_not_symlink(info.st_mode, reason, f"symlink not allowed: {path}")
    if not stat.S_ISDIR(info.st_mode):
        raise ProbeCustodyError(reason, f"not a directory: {path}")


def validate_explicit_run_dir(run_dir: str | Path, source_parent: Path) -> Path:
    """Validate an explicit ``run_dir`` without creating it on disk."""
    if not str(run_dir).strip():
        raise ProbeCustodyError("INVALID_RUN_DIR", "run_dir must not be blank")
    root = Path(run_dir)
    reject_symlink_ancestors(root, reason="INVALID_RUN_DIR", allow_missing=True)
    _assert_existing_dir(root, reason="INVALID_RUN_DIR")
    _assert_outside_source_parent(root, source_parent)
    return root


def _rmdir_quiet(path: Path) -> None:
    try:
        os.rmdir(path)
    except OSError:
        pass


def create_isolated_probe_root(source_parent: Path) -> Path:
    """Create a 0o700 temporary probe root verified outside ``source_parent``."""
    temp_root = Path(tempfile.mkdtemp(prefix="vip-fvs-probe-"))
    try:
        os.chmod(temp_root, 0o700)
        reject_symlink_ancestors(temp_root, reason="INVALID_RUN_DIR")
        _assert_existing_dir(temp_root, reason="INVALID_RUN_DIR")
        _assert_outside_source_parent(temp_root, source_parent)
    except BaseException:
        _rmdir_quiet(temp_root)
        raise
    return temp_root


def _mkdir_private_if_missing(cur: Path, *, reason: str) -> None:
    try:
        os.mkdir(cur, 0o700)
    except FileExistsError:
        return
    except OSError as exc:
        raise ProbeCustodyError(reason, str(exc)) from exc


def _ensure_dir_component(cur: Path, *, reason: str) -> None:
    info = _lstat_or_none(cur, reason=reason, allow_missing=True)
    if info is None:
        _mkdir_private_if_missing(cur, reason=reason)
        info = _lstat_or_none(cur, reason=reason, allow_missing=False)
    _assert_not_symlink(info.st_mode, reason, f"symlink directory not allowed: {cur}")
    if not stat.S_ISDIR(info.st_mode):
        raise ProbeCustodyError(reason, f"not a directory: {cur}")


def ensure_private_directory(directory: Path, *, reason: str = "PROBE_ARTIFACT_REFUSED") -> None:
    """Create missing directories with 0o700 mode without following symlinks."""
    parts = _absolute_raw_path(directory).parts
    cur, start_idx = _darwin_alias_start(parts)
    for comp in parts[start_idx:]:
        cur = cur / comp
        _ensure_dir_component(cur, reason=reason)


def _fsync_dir_nofollow(directory: Path, *, reason: str) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = -1
    try:
        fd = os.open(os.fspath(directory), flags)
        os.fsync(fd)
    except OSError as exc:
        raise ProbeCustodyError(reason, str(exc)) from exc
    finally:
        _close_fd(fd)


def _read_regular_nofollow(target: Path, *, reason: str) -> bytes:
    fd = _open_nofollow_readonly(target, reason=reason)
    try:
        _assert_regular_fd(fd, target, reason=reason)
        with os.fdopen(fd, "rb") as stream:
            fd = -1
            return stream.read()
    finally:
        _close_fd(fd)


def _verify_existing_sealed_bytes(target: Path, expected: bytes) -> None:
    existing = _read_regular_nofollow(target, reason="PROBE_ARTIFACT_CONFLICT")
    if existing != expected:
        raise ProbeCustodyError("PROBE_ARTIFACT_CONFLICT", f"existing sealed artifact differs: {target}")


def _write_all_and_fsync(fd: int, data: bytes) -> None:
    view = memoryview(data)
    written = 0
    while written < len(view):
        written += os.write(fd, view[written:])
    os.fsync(fd)


def _unlink_quiet(path: Path) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass


def _create_sibling_temp(target: Path, data: bytes) -> Path:
    temp_path = target.parent / f".{target.name}.{uuid.uuid4().hex}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = -1
    try:
        fd = os.open(os.fspath(temp_path), flags, 0o600)
        _write_all_and_fsync(fd, data)
    except OSError as exc:
        _unlink_quiet(temp_path)
        raise ProbeCustodyError("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
    finally:
        _close_fd(fd)
    return temp_path


def _link_exclusive_or_verify(temp_path: Path, target: Path, data: bytes) -> None:
    try:
        os.link(os.fspath(temp_path), os.fspath(target))
    except FileExistsError:
        _verify_existing_sealed_bytes(target, data)
    except OSError as exc:
        raise ProbeCustodyError("PROBE_ARTIFACT_REFUSED", str(exc)) from exc


def seal_probe_artifact(target: Path, data: bytes) -> None:
    """Publish ``data`` to ``target`` exclusively and atomically without following symlinks."""
    reject_symlink_ancestors(target, reason="PROBE_ARTIFACT_REFUSED")
    temp_path = _create_sibling_temp(target, data)
    try:
        _link_exclusive_or_verify(temp_path, target, data)
    finally:
        _unlink_quiet(temp_path)
    _fsync_dir_nofollow(target.parent, reason="PROBE_ARTIFACT_REFUSED")


def unlink_quiet(path: Path) -> None:
    """Best-effort unlink used in cleanup paths."""
    _unlink_quiet(path)


def create_staged_probe_raw_file() -> tuple[int, Path]:
    """Create a private 0o600 temporary file for streaming raw FFprobe stdout."""
    fd, raw_name = tempfile.mkstemp(prefix=".vip-fvs-raw-", suffix=".tmp")
    path = Path(raw_name)
    try:
        os.chmod(path, 0o600)
    except OSError:
        _close_fd(fd)
        _unlink_quiet(path)
        raise
    return fd, path


def _open_regular_stream_nofollow(target: Path, *, reason: str) -> object:
    fd = _open_nofollow_readonly(target, reason=reason)
    try:
        _assert_regular_fd(fd, target, reason=reason)
        return os.fdopen(fd, "rb")
    except BaseException:
        _close_fd(fd)
        raise


def _streams_equal(left: object, right: object) -> bool:
    while True:
        chunk_l = left.read(_CHUNK_SIZE)
        chunk_r = right.read(_CHUNK_SIZE)
        if chunk_l != chunk_r:
            return False
        if not chunk_l:
            return True


def _verify_existing_sealed_file(target: Path, staged_path: Path) -> None:
    with (
        _open_regular_stream_nofollow(target, reason="PROBE_ARTIFACT_CONFLICT") as existing,
        _open_regular_stream_nofollow(staged_path, reason="PROBE_ARTIFACT_REFUSED") as staged,
    ):
        if not _streams_equal(existing, staged):
            raise ProbeCustodyError(
                "PROBE_ARTIFACT_CONFLICT",
                f"existing sealed artifact differs: {target}",
            )


def _copy_staged_to_sibling_temp(target: Path, staged_path: Path) -> Path:
    temp_path = target.parent / f".{target.name}.{uuid.uuid4().hex}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = -1
    try:
        fd = os.open(os.fspath(temp_path), flags, 0o600)
        with _open_regular_stream_nofollow(staged_path, reason="PROBE_ARTIFACT_REFUSED") as src:
            for chunk in iter(lambda: src.read(_CHUNK_SIZE), b""):
                view = memoryview(chunk)
                written = 0
                while written < len(view):
                    written += os.write(fd, view[written:])
        os.fsync(fd)
    except OSError as exc:
        _unlink_quiet(temp_path)
        raise ProbeCustodyError("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
    finally:
        _close_fd(fd)
    return temp_path


def _link_from_sibling_or_verify(target: Path, staged_path: Path) -> None:
    temp_path = _copy_staged_to_sibling_temp(target, staged_path)
    try:
        os.link(os.fspath(temp_path), os.fspath(target))
    except FileExistsError:
        _verify_existing_sealed_file(target, staged_path)
    except OSError as exc:
        raise ProbeCustodyError("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
    finally:
        _unlink_quiet(temp_path)


def seal_probe_artifact_from_file(target: Path, staged_path: Path) -> None:
    """Publish a staged regular file to ``target`` via exclusive O_NOFOLLOW os.link."""
    reject_symlink_ancestors(target, reason="PROBE_ARTIFACT_REFUSED")
    try:
        os.link(os.fspath(staged_path), os.fspath(target))
    except FileExistsError:
        _verify_existing_sealed_file(target, staged_path)
    except OSError as exc:
        if exc.errno == errno.EXDEV:
            _link_from_sibling_or_verify(target, staged_path)
        else:
            raise ProbeCustodyError("PROBE_ARTIFACT_REFUSED", str(exc)) from exc
    _fsync_dir_nofollow(target.parent, reason="PROBE_ARTIFACT_REFUSED")
