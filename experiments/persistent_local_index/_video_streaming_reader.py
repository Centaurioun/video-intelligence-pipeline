"""Private streaming SHA-256, mmap vector validation, and bulk SQLite helpers for video_persistence."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence as ABCSequence
from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import stat

import numpy as np


STREAM_HASH_CHUNK_BYTES = 1024 * 1024
VECTOR_NORM_CHUNK_ROWS = 4096
MAX_ADMITTED_VIDEO_METADATA_BYTES = 64 * 1024 * 1024
BOUNDED_METADATA_ARTIFACT_KEYS = frozenset({"manifest", "seal", "admission"})

FileSignature = tuple[int, int, int, int, int]


def _stat_to_signature(info: os.stat_result) -> FileSignature:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _close_single_fd(fd: int) -> BaseException | None:
    try:
        os.close(fd)
    except BaseException as exc:
        return exc
    return None


def _close_fds_collect_first_error(fds: tuple[int, ...]) -> BaseException | None:
    first_error: BaseException | None = None
    for fd in fds:
        err = _close_single_fd(fd)
        if first_error is None:
            first_error = err
    return first_error


def stream_sha256_fd(
    fd: int,
    *,
    chunk_size: int = STREAM_HASH_CHUNK_BYTES,
) -> tuple[str, int]:
    """Stream-hash an open file descriptor in bounded chunks without buffering it in RAM."""
    os.lseek(fd, 0, os.SEEK_SET)
    hasher = hashlib.sha256()
    total = 0
    while True:
        chunk = os.read(fd, chunk_size)
        if not chunk:
            break
        hasher.update(chunk)
        total += len(chunk)
    return hasher.hexdigest(), total


def stream_sha256_path(
    path: Path,
    *,
    chunk_size: int = STREAM_HASH_CHUNK_BYTES,
) -> tuple[str, int]:
    """Open path with O_RDONLY | O_NOFOLLOW and stream-hash in bounded chunks."""
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, os.O_RDONLY | nofollow)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
        return stream_sha256_fd(fd, chunk_size=chunk_size)
    finally:
        os.close(fd)


def _require_valid_sequence_geometry(row_count: int, dimension: int) -> tuple[int, int]:
    if type(row_count) is not int or row_count < 0:
        raise ValueError("VIDEO_VECTOR_SEQUENCE_GEOMETRY_INVALID")
    if type(dimension) is not int or dimension <= 0:
        raise ValueError("VIDEO_VECTOR_SEQUENCE_GEOMETRY_INVALID")
    row_bytes = dimension * 4
    return row_bytes, row_count * row_bytes


def _as_flat_byte_view(buffer: bytes | memoryview) -> memoryview:
    raw_view = memoryview(buffer)
    if raw_view.ndim != 1 or raw_view.format != "B":
        return raw_view.cast("B")
    return raw_view


def _normalize_row_index(index: object, row_count: int) -> int:
    if not isinstance(index, int):
        raise TypeError("ReadOnlyVectorSequence indices must be integers or slices")
    resolved = index + row_count if index < 0 else index
    if resolved < 0 or resolved >= row_count:
        raise IndexError("ReadOnlyVectorSequence index out of range")
    return resolved


class ReadOnlyVectorSequence(ABCSequence):
    """Read-only sequence view over one contiguous float32 vector buffer."""

    __slots__ = ("_buffer", "_view", "_row_count", "_dimension", "_row_bytes")

    def __init__(
        self,
        buffer: bytes | memoryview,
        *,
        row_count: int,
        dimension: int,
    ) -> None:
        row_bytes, expected_bytes = _require_valid_sequence_geometry(row_count, dimension)
        raw_view = _as_flat_byte_view(buffer)
        if len(raw_view) != expected_bytes:
            raise ValueError("VIDEO_VECTOR_SEQUENCE_LENGTH_INVALID")
        self._buffer = buffer
        self._view = raw_view.toreadonly()
        self._row_count = row_count
        self._dimension = dimension
        self._row_bytes = row_bytes

    @property
    def dimension(self) -> int:
        return self._dimension

    def __len__(self) -> int:
        return self._row_count

    def __getitem__(self, index: int | slice) -> memoryview | tuple[memoryview, ...]:
        if isinstance(index, slice):
            start, stop, step = index.indices(self._row_count)
            return tuple(self[i] for i in range(start, stop, step))
        resolved = _normalize_row_index(index, self._row_count)
        offset = resolved * self._row_bytes
        return self._view[offset:offset + self._row_bytes]

    def as_float32_matrix(self) -> np.ndarray:
        """Return a zero-copy read-only (row_count, dimension) <f4 view."""
        if self._row_count == 0:
            empty = np.empty((0, self._dimension), dtype="<f4")
            empty.flags.writeable = False
            return empty
        matrix = np.frombuffer(
            self._view, dtype="<f4", count=self._row_count * self._dimension,
        ).reshape(self._row_count, self._dimension)
        matrix.flags.writeable = False
        return matrix

    def _equals_sequence(self, other: ReadOnlyVectorSequence) -> bool:
        if self._row_count != other._row_count:
            return False
        if self._dimension != other._dimension:
            return False
        return self._view == other._view

    def _equals_tuple(self, other: tuple[object, ...]) -> bool:
        if len(other) != self._row_count:
            return False
        return all(self[i] == other[i] for i in range(self._row_count))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, ReadOnlyVectorSequence):
            return self._equals_sequence(other)
        if isinstance(other, tuple):
            return self._equals_tuple(other)
        return NotImplemented


def _read_exact_fd_into_buffer(vectors_fd: int, expected_bytes: int) -> bytes:
    os.lseek(vectors_fd, 0, os.SEEK_SET)
    raw = bytearray(expected_bytes)
    mv = memoryview(raw)
    try:
        offset = 0
        while offset < expected_bytes:
            chunk = os.read(vectors_fd, min(STREAM_HASH_CHUNK_BYTES, expected_bytes - offset))
            if not chunk:
                raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
            end = offset + len(chunk)
            mv[offset:end] = chunk
            offset = end
        if os.read(vectors_fd, 1):
            raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    finally:
        mv.release()
    return bytes(raw)


def read_only_vector_sequence_from_fd(
    vectors_fd: int,
    *,
    row_count: int,
    dimension: int,
    expected_bytes: int,
) -> ReadOnlyVectorSequence:
    """Capture the verified vector file into one contiguous read-only sequence view."""
    if expected_bytes != row_count * dimension * 4:
        raise ValueError("VIDEO_SEALED_VECTOR_LENGTH_MISMATCH")
    if expected_bytes == 0:
        return ReadOnlyVectorSequence(b"", row_count=0, dimension=dimension)
    payload = _read_exact_fd_into_buffer(vectors_fd, expected_bytes)
    return ReadOnlyVectorSequence(payload, row_count=row_count, dimension=dimension)


@dataclass
class CapturedAdmittedVideoArtifacts:
    small_payloads: dict[str, bytes]
    digests: dict[str, str]
    sizes: dict[str, int]
    signatures: dict[str, FileSignature]
    database_fd: int
    vectors_fd: int
    _closed: bool = False

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        first_error = _close_fds_collect_first_error((self.database_fd, self.vectors_fd))
        if first_error is not None:
            raise first_error


@dataclass
class _ArtifactCaptureState:
    small_payloads: dict[str, bytes] = field(default_factory=dict)
    digests: dict[str, str] = field(default_factory=dict)
    sizes: dict[str, int] = field(default_factory=dict)
    signatures: dict[str, FileSignature] = field(default_factory=dict)
    captured_metadata_bytes: int = 0
    database_fd: int | None = None
    vectors_fd: int | None = None

    def close_open_fds(self) -> None:
        fds = tuple(fd for fd in (self.database_fd, self.vectors_fd) if fd is not None)
        _close_fds_collect_first_error(fds)


@dataclass(frozen=True)
class _CaptureContext:
    initial: Mapping[str, FileSignature]
    file_signature_fn: Callable[[Path], FileSignature]


def _validate_required_artifact_files(named_paths: Mapping[str, Path]) -> None:
    if any(not named_paths[key].is_file() for key in ("manifest", "database", "vectors")):
        raise ValueError("VIDEO_REVISION_INCOMPLETE")
    if any(not named_paths[key].is_file() for key in ("seal", "admission")):
        raise ValueError("VIDEO_ADMISSION_RECEIPT_MISSING")


def _verify_opened_fd_signature(fd: int, expected_sig: FileSignature) -> tuple[int, FileSignature]:
    before = os.fstat(fd)
    before_sig = _stat_to_signature(before)
    if not stat.S_ISREG(before.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    if before_sig != expected_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    return before.st_size, before_sig


def _read_bounded_chunks(fd: int, max_bytes: int) -> tuple[bytes, str]:
    hasher = hashlib.sha256()
    chunks: list[bytes] = []
    remaining = max_bytes
    while remaining > 0:
        chunk = os.read(fd, min(STREAM_HASH_CHUNK_BYTES, remaining))
        if not chunk:
            break
        hasher.update(chunk)
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks), hasher.hexdigest()


def _read_bounded_artifact_fd(
    fd: int,
    expected_size: int,
    remaining_limit: int,
) -> tuple[bytes, str, int]:
    if expected_size > remaining_limit:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    raw, digest = _read_bounded_chunks(fd, remaining_limit + 1)
    if len(raw) > remaining_limit:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    return raw, digest, len(raw)


def _read_artifact_content(
    key: str,
    fd: int,
    expected_size: int,
    captured_metadata_bytes: int,
) -> tuple[bytes | None, str, int]:
    if key in BOUNDED_METADATA_ARTIFACT_KEYS:
        remaining = MAX_ADMITTED_VIDEO_METADATA_BYTES - captured_metadata_bytes
        return _read_bounded_artifact_fd(fd, expected_size, remaining)
    digest, total_read = stream_sha256_fd(fd)
    return None, digest, total_read


def _verify_post_read_signature(
    fd: int,
    path: Path,
    expected_sig: FileSignature,
    file_signature_fn: Callable[[Path], FileSignature],
) -> None:
    if _stat_to_signature(os.fstat(fd)) != expected_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    if file_signature_fn(path) != expected_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _store_or_close_captured_fd(key: str, fd: int, state: _ArtifactCaptureState) -> None:
    if key == "database":
        state.database_fd = fd
        return
    if key == "vectors":
        state.vectors_fd = fd
        return
    os.close(fd)


def _capture_single_artifact(
    key: str,
    path: Path,
    state: _ArtifactCaptureState,
    context: _CaptureContext,
) -> None:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, os.O_RDONLY | nofollow)
    try:
        expected_size, before_sig = _verify_opened_fd_signature(fd, context.initial[key])
        raw, digest, total_read = _read_artifact_content(
            key, fd, expected_size, state.captured_metadata_bytes,
        )
        if total_read != expected_size:
            raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
        _verify_post_read_signature(fd, path, before_sig, context.file_signature_fn)
        if raw is not None:
            state.small_payloads[key] = raw
            state.captured_metadata_bytes += len(raw)
        state.digests[key] = digest
        state.sizes[key] = total_read
        state.signatures[key] = before_sig
    except BaseException:
        os.close(fd)
        raise
    _store_or_close_captured_fd(key, fd, state)


def _finalize_captured_state(state: _ArtifactCaptureState) -> CapturedAdmittedVideoArtifacts:
    if sum(map(len, state.small_payloads.values())) > MAX_ADMITTED_VIDEO_METADATA_BYTES:
        state.close_open_fds()
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    if state.database_fd is None or state.vectors_fd is None:
        state.close_open_fds()
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    return CapturedAdmittedVideoArtifacts(
        small_payloads=state.small_payloads,
        digests=state.digests,
        sizes=state.sizes,
        signatures=state.signatures,
        database_fd=state.database_fd,
        vectors_fd=state.vectors_fd,
    )


def capture_admitted_video_artifacts(
    named_paths: Mapping[str, Path],
    file_signature_fn: Callable[[Path], FileSignature],
) -> CapturedAdmittedVideoArtifacts:
    """Pin database and vector fds while streaming SHA-256 digests without a 64 MiB cap."""
    _validate_required_artifact_files(named_paths)
    initial = {key: file_signature_fn(path) for key, path in named_paths.items()}
    initial_meta_bytes = sum(initial[key][2] for key in BOUNDED_METADATA_ARTIFACT_KEYS)
    if initial_meta_bytes > MAX_ADMITTED_VIDEO_METADATA_BYTES:
        raise ValueError("VIDEO_ADMITTED_SNAPSHOT_LIMIT_EXCEEDED")
    state = _ArtifactCaptureState()
    context = _CaptureContext(initial=initial, file_signature_fn=file_signature_fn)
    try:
        for key, path in named_paths.items():
            _capture_single_artifact(key, path, state, context)
    except BaseException:
        state.close_open_fds()
        raise
    return _finalize_captured_state(state)
