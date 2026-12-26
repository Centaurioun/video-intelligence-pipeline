"""Verified private read-only snapshot binding for path-based model loaders.

Streams each required model asset once through an ``O_NOFOLLOW`` file descriptor
into a private ``0o700`` staging directory, hashes the exact streamed bytes,
locks the staged files (``0o400``) and directory (``0o500``), and keeps the
source file descriptors open across loader execution so source unlink/replace
cannot reuse the verified inode.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

from .local_model import (
    _O_CLOEXEC,
    _O_NOFOLLOW,
    _assert_regular_single_link_stat,
    _lstat_regular_single_link,
    _open_regular_file_nofollow,
)
from .model_space import canonical_json

_CHUNK_BYTES = 1 << 20
_STAGE_FILE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_NOFOLLOW | _O_CLOEXEC


@dataclass(frozen=True)
class VerifiedAssetRecord:
    """Digest and stat identity of a verified source asset and its staged copy."""

    name: str
    sha256: str
    source_stat: tuple[int, int, int, int, int]
    staged_stat: tuple[int, int, int, int, int]


def _write_all(fd: int, payload: bytes) -> None:
    view = memoryview(payload)
    written = 0
    while written < len(view):
        written += os.write(fd, view[written:])


def _copy_and_hash_fd(
    src_fd: int, dst_path: Path
) -> tuple[str, tuple[int, int, int, int, int]]:
    dst_fd = os.open(os.fspath(dst_path), _STAGE_FILE_FLAGS, 0o600)
    try:
        hasher = hashlib.sha256()
        while True:
            chunk = os.read(src_fd, _CHUNK_BYTES)
            if not chunk:
                break
            hasher.update(chunk)
            _write_all(dst_fd, chunk)
        os.fchmod(dst_fd, 0o400)
        staged_stat = _assert_regular_single_link_stat(os.fstat(dst_fd), dst_path)
    finally:
        os.close(dst_fd)
    return hasher.hexdigest(), staged_stat


def _stage_single_asset(
    source_root: Path, staged_root: Path, name: str, missing_code: str
) -> tuple[VerifiedAssetRecord, int]:
    source_path = source_root / name
    _lstat_regular_single_link(source_path, missing_code=missing_code)
    src_fd = _open_regular_file_nofollow(source_path, missing_code)
    try:
        stat_before = _assert_regular_single_link_stat(os.fstat(src_fd), source_path)
        digest, staged_stat = _copy_and_hash_fd(src_fd, staged_root / name)
        stat_after = _lstat_regular_single_link(source_path, missing_code=missing_code)
        if stat_after != stat_before:
            raise ValueError(f"MODEL_ASSET_IDENTITY_CHANGED:{name}")
    except BaseException:
        os.close(src_fd)
        raise
    record = VerifiedAssetRecord(
        name=name,
        sha256=digest,
        source_stat=stat_after,
        staged_stat=staged_stat,
    )
    return record, src_fd


def _close_fds(fds: Sequence[int]) -> None:
    for fd in fds:
        try:
            os.close(fd)
        except OSError:
            pass


def _make_writable_for_cleanup(path: Path) -> None:
    try:
        st = os.lstat(path)
    except OSError:
        return
    if stat.S_ISDIR(st.st_mode):
        os.chmod(path, 0o700)
        for child in path.iterdir():
            _make_writable_for_cleanup(child)
    elif stat.S_ISREG(st.st_mode):
        os.chmod(path, 0o600)


def _cleanup_stage_parent(stage_parent: Path) -> None:
    _make_writable_for_cleanup(stage_parent)
    shutil.rmtree(stage_parent, ignore_errors=True)


def _check_staged_file_record(staged_root: Path, record: VerifiedAssetRecord) -> None:
    target = staged_root / record.name
    st = os.lstat(target)
    observed = _assert_regular_single_link_stat(st, target)
    if stat.S_IMODE(st.st_mode) != 0o400 or observed != record.staged_stat:
        raise ValueError(f"MODEL_STAGED_ASSET_TAMPERED:{record.name}")


def _check_held_source_inode(source_root: Path, name: str, src_fd: int) -> None:
    missing = (
        "MODEL_WEIGHTS_NOT_FOUND"
        if name == "model.safetensors"
        else f"PROCESSOR_ASSET_MISSING:{name}"
    )
    fd_stat = os.fstat(src_fd)
    path_stat = _lstat_regular_single_link(source_root / name, missing_code=missing)
    if fd_stat.st_nlink != 1 or (fd_stat.st_dev, fd_stat.st_ino) != path_stat[:2]:
        raise ValueError(f"MODEL_ASSET_IDENTITY_CHANGED:{name}")


class VerifiedModelSnapshot:
    """Private read-only verified snapshot paired with open source file descriptors."""

    def __init__(
        self,
        paths: tuple[Path, Path, Path],
        records: tuple[VerifiedAssetRecord, tuple[VerifiedAssetRecord, ...], str],
        source_fds: tuple[tuple[str, int], ...],
    ) -> None:
        source_root, stage_parent, staged_root = paths
        weights_record, processor_records, processor_digest = records
        self.source_root = source_root
        self.stage_parent = stage_parent
        self.staged_root = staged_root
        self.weights_record = weights_record
        self.processor_records = processor_records
        self.processor_digest = processor_digest
        self._source_fds = source_fds
        self._closed = False

    def __enter__(self) -> VerifiedModelSnapshot:
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        _close_fds([fd for _, fd in self._source_fds])
        _cleanup_stage_parent(self.stage_parent)

    def processor_asset_digests(self) -> tuple[tuple[str, str], ...]:
        return tuple((rec.name, rec.sha256) for rec in self.processor_records)

    def asset_digest(self, name: str) -> str:
        for rec in self.processor_records:
            if rec.name == name:
                return rec.sha256
        raise ValueError(f"PROCESSOR_ASSET_MISSING:{name}")

    def verify_staged_integrity(self) -> None:
        dir_stat = os.lstat(self.staged_root)
        if not stat.S_ISDIR(dir_stat.st_mode) or stat.S_IMODE(dir_stat.st_mode) != 0o500:
            raise ValueError("MODEL_STAGED_ROOT_TAMPERED")
        _check_staged_file_record(self.staged_root, self.weights_record)
        for rec in self.processor_records:
            _check_staged_file_record(self.staged_root, rec)

    def verify_source_inodes_unchanged(self) -> None:
        for name, fd in self._source_fds:
            _check_held_source_inode(self.source_root, name, fd)


def _compute_processor_digest(records: Sequence[VerifiedAssetRecord]) -> str:
    items = [{"name": rec.name, "sha256": rec.sha256} for rec in records]
    payload = canonical_json({"identity_mapping": "vip-processor-assets-v1", "assets": items})
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_verified_model_snapshot(
    source_root: Path, asset_names: Sequence[str]
) -> VerifiedModelSnapshot:
    """Verify and materialize required model assets into a locked private snapshot."""
    root = Path(source_root)
    stage_parent = Path(tempfile.mkdtemp(prefix="vip-verified-siglip2-"))
    staged_root = stage_parent / (root.name or "model")
    opened_fds: list[tuple[str, int]] = []
    try:
        os.mkdir(staged_root, 0o700)
        weights_rec, weights_fd = _stage_single_asset(
            root, staged_root, "model.safetensors", "MODEL_WEIGHTS_NOT_FOUND"
        )
        opened_fds.append(("model.safetensors", weights_fd))
        proc_records: list[VerifiedAssetRecord] = []
        for name in sorted(asset_names):
            rec, fd = _stage_single_asset(
                root, staged_root, name, f"PROCESSOR_ASSET_MISSING:{name}"
            )
            opened_fds.append((name, fd))
            proc_records.append(rec)
        processor_digest = _compute_processor_digest(proc_records)
        os.chmod(staged_root, 0o500)
    except BaseException:
        _close_fds([fd for _, fd in opened_fds])
        _cleanup_stage_parent(stage_parent)
        raise
    return VerifiedModelSnapshot(
        paths=(root, stage_parent, staged_root),
        records=(weights_rec, tuple(proc_records), processor_digest),
        source_fds=tuple(opened_fds),
    )


def verify_snapshot_digests(
    snapshot: VerifiedModelSnapshot,
    expected_weights: Sequence[str],
    expected_processor_digest: str | None = None,
) -> VerifiedModelSnapshot:
    """Verify snapshot digests against expected values, closing snapshot on mismatch."""
    try:
        if set(expected_weights) != {snapshot.weights_record.sha256}:
            raise ValueError("MODEL_WEIGHTS_DIGEST_MISMATCH")
        if (
            expected_processor_digest is not None
            and snapshot.processor_digest != expected_processor_digest
        ):
            raise ValueError("MODEL_PROCESSOR_DIGEST_MISMATCH")
    except BaseException:
        snapshot.close()
        raise
    return snapshot


def run_loader_in_verified_snapshot(
    snapshot: VerifiedModelSnapshot | None,
    root: Path,
    loader: Callable[[Path], Any],
    post_load: Callable[[], None],
) -> Any:
    """Execute a path-based loader against a locked snapshot and run post-load checks."""
    if snapshot is None:
        result = loader(root)
        post_load()
        return result
    with snapshot:
        result = loader(snapshot.staged_root)
        snapshot.verify_staged_integrity()
        snapshot.verify_source_inodes_unchanged()
        post_load()
        return result

