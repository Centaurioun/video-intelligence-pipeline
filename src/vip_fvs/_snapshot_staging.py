"""Single-pass nofollow snapshot staging and engine dispatch for multi-source indexing."""
from __future__ import annotations

import errno
import hashlib
import inspect
import os
from pathlib import Path
import shutil
import stat
import tempfile

from persistent_local_index import indexer as _persistent_indexer

from .semantic_index import VerifiedSourceSnapshot
from .source_adapter import _open_parent_dir_nofollow, _stat_identity

_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_STREAM_CHUNK_BYTES = 1024 * 1024


def _is_keyword_parameter(param: inspect.Parameter | None) -> bool:
    if param is None:
        return False
    return param.kind in (
        inspect.Parameter.POSITIONAL_OR_KEYWORD,
        inspect.Parameter.KEYWORD_ONLY,
    )


def supports_verified_snapshot_kwarg(fn: object) -> bool:
    """Return True iff ``fn`` accepts ``verified_snapshot`` by keyword."""
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return False
    if _is_keyword_parameter(sig.parameters.get("verified_snapshot")):
        return True
    return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())


def _lstat_regular_source(source_path: Path) -> os.stat_result:
    try:
        linfo = source_path.lstat()
    except OSError as exc:
        raise ValueError("SOURCE_UNREADABLE") from exc
    if stat.S_ISLNK(linfo.st_mode):
        raise ValueError("SOURCE_SYMLINK_REFUSED")
    if not stat.S_ISREG(linfo.st_mode):
        raise ValueError("SOURCE_UNREADABLE")
    if linfo.st_nlink != 1:
        raise ValueError("SOURCE_HARDLINK_REFUSED")
    return linfo


def _fstat_verified_source(fd: int, linfo: os.stat_result) -> os.stat_result:
    before = os.fstat(fd)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("SOURCE_UNREADABLE")
    if before.st_nlink != 1:
        raise ValueError("SOURCE_HARDLINK_REFUSED")
    if (before.st_dev, before.st_ino) != (linfo.st_dev, linfo.st_ino):
        raise ValueError("SOURCE_IDENTITY_CHANGED")
    return before


def _open_verified_source_fd(source_path: Path) -> tuple[int, os.stat_result]:
    linfo = _lstat_regular_source(source_path)
    parent_fd, leaf_name, _ = _open_parent_dir_nofollow(source_path, code_prefix="SOURCE")
    try:
        try:
            fd = os.open(leaf_name, os.O_RDONLY | _O_NOFOLLOW | _O_CLOEXEC, dir_fd=parent_fd)
        except OSError as exc:
            if exc.errno in {errno.ELOOP, getattr(errno, "EMLINK", errno.ELOOP)}:
                raise ValueError("SOURCE_SYMLINK_REFUSED") from exc
            raise ValueError("SOURCE_UNREADABLE") from exc
    finally:
        os.close(parent_fd)
    try:
        return fd, _fstat_verified_source(fd, linfo)
    except BaseException:
        os.close(fd)
        raise


def _create_private_stage_file(stage_dir: Path) -> tuple[Path, int]:
    dir_fd = os.open(
        os.fspath(stage_dir),
        os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_CLOEXEC,
    )
    try:
        dst_fd = os.open(
            "source.snapshot",
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC,
            0o600,
            dir_fd=dir_fd,
        )
    finally:
        os.close(dir_fd)
    return stage_dir / "source.snapshot", dst_fd


def _copy_and_hash_fd(src_fd: int, dst_fd: int) -> str:
    hasher = hashlib.sha256()
    with os.fdopen(dst_fd, "wb") as dst_stream:
        while True:
            chunk = os.read(src_fd, _STREAM_CHUNK_BYTES)
            if not chunk:
                break
            hasher.update(chunk)
            dst_stream.write(chunk)
        dst_stream.flush()
        os.fsync(dst_stream.fileno())
        os.fchmod(dst_stream.fileno(), 0o400)
    return hasher.hexdigest()


def cleanup_staged_snapshot(snapshot: VerifiedSourceSnapshot | None) -> None:
    """Remove a staged snapshot file and its private staging directory."""
    if snapshot is None:
        return
    stage_dir = snapshot.snapshot_path.parent
    try:
        if stage_dir.exists():
            os.chmod(stage_dir, 0o700)
        if snapshot.snapshot_path.exists():
            os.chmod(snapshot.snapshot_path, 0o600)
    except OSError:
        pass
    shutil.rmtree(stage_dir, ignore_errors=True)


def stage_verified_source_snapshot(
    source_path: Path,
    *,
    expected_sha256: str,
) -> VerifiedSourceSnapshot:
    """Stage ``source_path`` once into a private read-only snapshot and verify digest."""
    locator = Path(source_path)
    src_fd, before = _open_verified_source_fd(locator)
    stage_dir = Path(tempfile.mkdtemp(prefix="vip-fvs-stage-")).resolve(strict=True)
    os.chmod(stage_dir, 0o700)
    snapshot_path: Path | None = None
    try:
        try:
            snapshot_path, dst_fd = _create_private_stage_file(stage_dir)
            digest = _copy_and_hash_fd(src_fd, dst_fd)
            after = os.fstat(src_fd)
        finally:
            os.close(src_fd)

        if _stat_identity(after) != _stat_identity(before):
            raise ValueError("SOURCE_MUTATED")
        if digest != expected_sha256:
            raise ValueError("SOURCE_DIGEST_MISMATCH")

        return VerifiedSourceSnapshot(
            snapshot_path=snapshot_path,
            source_path=locator,
            source_sha256=digest,
            last_observed_size=before.st_size,
            last_observed_mtime_ns=before.st_mtime_ns,
            last_observed_at=_persistent_indexer._utc_now(),
        )
    except BaseException:
        if snapshot_path is not None:
            try:
                os.chmod(snapshot_path, 0o600)
            except OSError:
                pass
        shutil.rmtree(stage_dir, ignore_errors=True)
        raise


__all__ = [
    "cleanup_staged_snapshot",
    "stage_verified_source_snapshot",
    "supports_verified_snapshot_kwarg",
]
