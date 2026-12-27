"""Streaming SHA-256 verification, mmap vector views, and batched SQLite helpers."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import hashlib
import mmap
import os
from pathlib import Path
import sqlite3
import stat
from typing import TypeVar

import numpy as np

_STREAM_HASH_CHUNK_BYTES = 1024 * 1024
_VECTOR_VALIDATION_CHUNK_BYTES = 4 * 1024 * 1024
_INLINE_VECTOR_SNAPSHOT_BYTES = 4 * 1024 * 1024
MAX_ADMITTED_VIDEO_CONTROL_FILE_BYTES = 16 * 1024 * 1024
_CONTROL_KEYS = ("manifest", "seal", "admission")

_T = TypeVar("_T")


def _file_signature(path: Path) -> tuple[int, int, int, int, int]:
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _fstat_signature(fd: int) -> tuple[os.stat_result, tuple[int, int, int, int, int]]:
    info = os.fstat(fd)
    sig = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return info, sig


def _read_exact_fd(fd: int, size: int) -> bytes:
    if size <= 0:
        return b""
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = os.read(fd, min(_STREAM_HASH_CHUNK_BYTES, remaining))
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _append_bounded_chunk(
    captured: list[bytes] | None, chunk: bytes, total_read: int, capture_limit: int | None,
) -> list[bytes] | None:
    if captured is None or capture_limit is None:
        return None
    if total_read <= capture_limit:
        captured.append(chunk)
        return captured
    return None


def _check_stream_size(total_read: int, expected_size: int | None) -> None:
    if expected_size is not None and total_read > expected_size:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _stream_sha256_fd(
    fd: int, *, expected_size: int | None = None, capture_limit: int | None = None,
) -> tuple[str, int, bytes | None]:
    hasher = hashlib.sha256()
    total_read = 0
    captured: list[bytes] | None = [] if capture_limit is not None else None
    while True:
        chunk = os.read(fd, _STREAM_HASH_CHUNK_BYTES)
        if not chunk:
            break
        hasher.update(chunk)
        total_read += len(chunk)
        captured = _append_bounded_chunk(captured, chunk, total_read, capture_limit)
        _check_stream_size(total_read, expected_size)
    raw = b"".join(captured) if captured is not None else None
    return hasher.hexdigest(), total_read, raw


def _stream_sha256_path(path: Path) -> tuple[str, int]:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, os.O_RDONLY | nofollow)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("VIDEO_SNAPSHOT_FILE_NOT_REGULAR")
        digest, total_read, _ = _stream_sha256_fd(fd)
        return digest, total_read
    finally:
        os.close(fd)


def _view_readonly_buffer(
    buf: mmap.mmap | bytes, row_count: int, dimension: int,
) -> np.ndarray:
    arr = np.frombuffer(buf, dtype="<f4", count=row_count * dimension).reshape(row_count, dimension)
    arr.flags.writeable = False
    return arr


def _build_inline_vector_array(
    inline_buffer: bytes, row_count: int, dimension: int,
) -> tuple[np.ndarray, str]:
    if len(inline_buffer) != row_count * dimension * 4:
        raise ValueError("VIDEO_VECTOR_VIEW_GEOMETRY_INVALID")
    return _view_readonly_buffer(inline_buffer, row_count, dimension), "buffer"


def _build_readonly_vector_array(
    row_count: int, dimension: int, mapping: mmap.mmap | None, inline_buffer: bytes | None,
) -> tuple[np.ndarray, str]:
    if row_count == 0:
        arr = np.empty((0, dimension), dtype="<f4")
        arr.flags.writeable = False
        return arr, "empty"
    if mapping is not None:
        return _view_readonly_buffer(mapping, row_count, dimension), "mmap"
    if inline_buffer is not None:
        return _build_inline_vector_array(inline_buffer, row_count, dimension)
    raise ValueError("VIDEO_VECTOR_VIEW_BACKING_REQUIRED")


class MappedVideoVectorSequence(Sequence[bytes]):
    """Read-only sequence view over contiguous float32 vectors (mmap or inline buffer)."""

    __slots__ = ("_mmap", "_inline_buffer", "_array", "_row_count", "_dimension", "_row_bytes", "_closed", "backing_kind")

    def __init__(
        self, *, row_count: int, dimension: int,
        mapping: mmap.mmap | None = None, inline_buffer: bytes | None = None,
    ) -> None:
        if row_count < 0 or dimension <= 0:
            raise ValueError("VIDEO_VECTOR_VIEW_GEOMETRY_INVALID")
        self._row_count = row_count
        self._dimension = dimension
        self._row_bytes = dimension * 4
        self._mmap = mapping
        self._inline_buffer = inline_buffer
        self._closed = False
        self._array: np.ndarray | None
        self._array, self.backing_kind = _build_readonly_vector_array(
            row_count, dimension, mapping, inline_buffer,
        )

    @classmethod
    def from_verified_fd(
        cls, fd: int, *, row_count: int, dimension: int, inline_bytes: bytes | None = None,
    ) -> "MappedVideoVectorSequence":
        expected_bytes = row_count * dimension * 4
        if row_count == 0:
            return cls(row_count=0, dimension=dimension)
        if inline_bytes is not None and len(inline_bytes) == expected_bytes:
            return cls(row_count=row_count, dimension=dimension, inline_buffer=inline_bytes)
        mapping = mmap.mmap(fd, expected_bytes, access=mmap.ACCESS_READ)
        try:
            return cls(row_count=row_count, dimension=dimension, mapping=mapping)
        except BaseException:
            mapping.close()
            raise

    @property
    def closed(self) -> bool:
        return self._closed

    def as_float32_array(self) -> np.ndarray:
        if self._closed or self._array is None:
            raise ValueError("VIDEO_SNAPSHOT_CLOSED")
        return self._array

    def __len__(self) -> int:
        return self._row_count

    def _normalize_index(self, index: int) -> int:
        if index < 0:
            index += self._row_count
        if index < 0 or index >= self._row_count:
            raise IndexError("vector index out of range")
        return index

    def _read_row_bytes(self, index: int) -> bytes:
        norm_idx = self._normalize_index(index)
        start = norm_idx * self._row_bytes
        end = start + self._row_bytes
        if self._mmap is not None:
            return bytes(self._mmap[start:end])
        assert self._inline_buffer is not None
        return self._inline_buffer[start:end]

    def __getitem__(self, index: int | slice) -> bytes | tuple[bytes, ...]:
        if self._closed:
            raise ValueError("VIDEO_SNAPSHOT_CLOSED")
        if isinstance(index, slice):
            return tuple(self[i] for i in range(*index.indices(self._row_count)))
        if not isinstance(index, int):
            raise TypeError("vector index must be int or slice")
        return self._read_row_bytes(index)

    def _equals_mapped(self, other: "MappedVideoVectorSequence") -> bool:
        if self._closed or other._closed:
            return False
        if (self._row_count, self._dimension) != (other._row_count, other._dimension):
            return False
        return bool(np.array_equal(self.as_float32_array(), other.as_float32_array()))

    def _equals_sequence(self, other: Sequence[object]) -> bool:
        if len(other) != self._row_count:
            return False
        return all(self[i] == other[i] for i in range(self._row_count))

    def __eq__(self, other: object) -> bool:
        if self is other:
            return True
        if isinstance(other, MappedVideoVectorSequence):
            return self._equals_mapped(other)
        if isinstance(other, Sequence) and not isinstance(other, (str, bytes, bytearray)):
            return self._equals_sequence(other)
        return NotImplemented

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._array = None
        self._inline_buffer = None
        mapping = self._mmap
        self._mmap = None
        if mapping is not None:
            try:
                mapping.close()
            except BufferError:
                pass

    def __del__(self) -> None:
        try:
            self.close()
        except Exception:
            pass


@dataclass(frozen=True)
class _CapturedAdmittedVideoArtifacts:
    control_payloads: Mapping[str, bytes]
    digests: Mapping[str, str]
    sizes: Mapping[str, int]
    signatures: Mapping[str, tuple[int, int, int, int, int]]
    database_fd: int
    vectors_fd: int
    inline_vectors: bytes | None

    def close(self) -> None:
        for fd in (self.database_fd, self.vectors_fd):
            try:
                os.close(fd)
            except OSError:
                pass


def _stream_control_artifact_fd(fd: int, expected_size: int) -> tuple[str, int, bytes]:
    if expected_size > MAX_ADMITTED_VIDEO_CONTROL_FILE_BYTES:
        raise ValueError("VIDEO_ADMITTED_CONTROL_FILE_LIMIT_EXCEEDED")
    digest, total_read, raw = _stream_sha256_fd(
        fd, expected_size=expected_size, capture_limit=MAX_ADMITTED_VIDEO_CONTROL_FILE_BYTES,
    )
    if raw is None or total_read != expected_size:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    return digest, total_read, raw


def _stream_data_artifact_fd(key: str, fd: int, expected_size: int) -> tuple[str, int, bytes | None]:
    capture_limit = _INLINE_VECTOR_SNAPSHOT_BYTES if key == "vectors" else None
    digest, total_read, raw = _stream_sha256_fd(
        fd, expected_size=expected_size, capture_limit=capture_limit,
    )
    if total_read != expected_size:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    os.lseek(fd, 0, os.SEEK_SET)
    return digest, total_read, raw


def _stream_artifact_fd(key: str, fd: int, expected_size: int) -> tuple[str, int, bytes | None]:
    if key in _CONTROL_KEYS:
        return _stream_control_artifact_fd(fd, expected_size)
    return _stream_data_artifact_fd(key, fd, expected_size)


def _verify_opened_artifact_fd(
    fd: int, expected_sig: tuple[int, int, int, int, int],
) -> tuple[os.stat_result, tuple[int, int, int, int, int]]:
    before, before_sig = _fstat_signature(fd)
    if not stat.S_ISREG(before.st_mode) or before_sig != expected_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")
    return before, before_sig


def _verify_unchanged_after_stream(
    fd: int, path: Path, before_sig: tuple[int, int, int, int, int],
) -> None:
    _, after_sig = _fstat_signature(fd)
    if before_sig != after_sig or _file_signature(path) != before_sig:
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _capture_single_artifact(
    key: str, path: Path, expected_sig: tuple[int, int, int, int, int],
) -> tuple[str, int, bytes | None, int | None]:
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, os.O_RDONLY | nofollow)
    try:
        before, before_sig = _verify_opened_artifact_fd(fd, expected_sig)
        digest, total_read, raw = _stream_artifact_fd(key, fd, before.st_size)
        _verify_unchanged_after_stream(fd, path, before_sig)
    except BaseException:
        os.close(fd)
        raise
    if key in ("database", "vectors"):
        return digest, total_read, raw, fd
    os.close(fd)
    return digest, total_read, raw, None


def _close_fds(fds: Mapping[str, int]) -> None:
    for fd in fds.values():
        try:
            os.close(fd)
        except OSError:
            pass


def _require_files_present(
    named_paths: Mapping[str, Path], keys: tuple[str, ...], error_code: str,
) -> None:
    for key in keys:
        if not named_paths[key].is_file():
            raise ValueError(error_code)


def _require_control_sizes_bounded(
    signatures: Mapping[str, tuple[int, int, int, int, int]],
) -> None:
    for key in _CONTROL_KEYS:
        if signatures[key][2] > MAX_ADMITTED_VIDEO_CONTROL_FILE_BYTES:
            raise ValueError("VIDEO_ADMITTED_CONTROL_FILE_LIMIT_EXCEEDED")


def _validate_and_stat_artifacts(paths: object) -> tuple[dict[str, Path], dict[str, tuple[int, int, int, int, int]]]:
    named_paths = {
        "manifest": paths.manifest, "database": paths.database, "vectors": paths.vectors,
        "seal": paths.seal_receipt, "admission": paths.admission_receipt,
    }
    _require_files_present(named_paths, ("manifest", "database", "vectors"), "VIDEO_REVISION_INCOMPLETE")
    _require_files_present(named_paths, ("seal", "admission"), "VIDEO_ADMISSION_RECEIPT_MISSING")
    initial = {key: _file_signature(path) for key, path in named_paths.items()}
    _require_control_sizes_bounded(initial)
    return named_paths, initial


def _record_captured_artifact(
    key: str,
    result: tuple[str, int, bytes | None, int | None],
    state: dict[str, object],
) -> None:
    digest, total_read, raw, kept_fd = result
    state["digests"][key] = digest
    state["sizes"][key] = total_read
    if key in _CONTROL_KEYS and raw is not None:
        state["control_payloads"][key] = raw
    elif key == "vectors":
        state["inline_vectors"] = raw
    if kept_fd is not None:
        state["kept_fds"][key] = kept_fd


def _capture_admitted_video_artifacts(paths: object) -> _CapturedAdmittedVideoArtifacts:
    named_paths, initial = _validate_and_stat_artifacts(paths)
    state: dict[str, object] = {
        "control_payloads": {}, "digests": {}, "sizes": {}, "kept_fds": {}, "inline_vectors": None,
    }
    try:
        for key, path in named_paths.items():
            _record_captured_artifact(key, _capture_single_artifact(key, path, initial[key]), state)
    except BaseException:
        _close_fds(state["kept_fds"])
        raise
    kept_fds = state["kept_fds"]
    if "database" not in kept_fds or "vectors" not in kept_fds:
        _close_fds(kept_fds)
        raise ValueError("VIDEO_DATABASE_SNAPSHOT_DESCRIPTOR_REQUIRED")
    return _CapturedAdmittedVideoArtifacts(
        control_payloads=state["control_payloads"], digests=state["digests"], sizes=state["sizes"],
        signatures=initial, database_fd=kept_fds["database"], vectors_fd=kept_fds["vectors"],
        inline_vectors=state["inline_vectors"],
    )


def _ensure_admitted_payloads_unchanged(
    paths: object,
    signatures: Mapping[str, tuple[int, int, int, int, int]],
) -> None:
    named_paths = {
        "manifest": paths.manifest,
        "database": paths.database,
        "vectors": paths.vectors,
        "seal": paths.seal_receipt,
        "admission": paths.admission_receipt,
    }
    if any(_file_signature(named_paths[key]) != signature for key, signature in signatures.items()):
        raise ValueError("VIDEO_SNAPSHOT_FILE_CHANGED")


def _load_committed_prefix_batches(
    conn: sqlite3.Connection,
) -> tuple[dict[int, list[sqlite3.Row]], dict[int, sqlite3.Row], dict[int, list[tuple[object, ...]]]]:
    frames_by_row: dict[int, list[sqlite3.Row]] = {}
    for frame in conn.execute(
        "SELECT vector_row_id,ordinal,frame_id,pts,decoded_input_sha256 "
        "FROM video_window_frames ORDER BY vector_row_id,ordinal"
    ):
        frames_by_row.setdefault(frame["vector_row_id"], []).append(frame)
    receipts_by_row: dict[int, sqlite3.Row] = {
        receipt["vector_row_id"]: receipt
        for receipt in conn.execute("SELECT * FROM video_processor_receipts ORDER BY vector_row_id")
    }
    occurrences_by_row: dict[int, list[tuple[object, ...]]] = {}
    for occ in conn.execute(
        "SELECT vector_row_id,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"
    ):
        occurrences_by_row.setdefault(occ[0], []).append((occ[1], occ[2], occ[3], occ[4]))
    return frames_by_row, receipts_by_row, occurrences_by_row


def _load_expected_occurrences_by_ordinal(
    conn: sqlite3.Connection, fields: tuple[str, ...],
) -> dict[int, list[dict[str, object]]]:
    bindings_by_ordinal: dict[int, list[dict[str, object]]] = {}
    for binding in conn.execute(
        "SELECT expected_ordinal,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_expected_occurrences ORDER BY expected_ordinal,occurrence_id"
    ):
        bindings_by_ordinal.setdefault(binding[0], []).append(dict(zip(fields, binding[1:])))
    return bindings_by_ordinal


def _load_window_occurrences_by_row(
    conn: sqlite3.Connection, factory: Callable[..., _T],
) -> dict[int, list[_T]]:
    occurrences_by_row: dict[int, list[_T]] = {}
    for binding in conn.execute(
        "SELECT vector_row_id,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"
    ):
        occurrences_by_row.setdefault(binding[0], []).append(factory(*binding[1:]))
    return occurrences_by_row


@dataclass(frozen=True)
class _VectorValidationSource:
    dimension: int
    tolerance: float
    vector_payload: bytes | None
    vector_fd: int | None
    vectors_path: Path


def _read_vector_chunk(
    source: _VectorValidationSource, handle: object | None, start_row: int, chunk_byte_len: int,
) -> bytes:
    if source.vector_payload is not None:
        offset = start_row * source.dimension * 4
        return source.vector_payload[offset:offset + chunk_byte_len]
    if source.vector_fd is not None:
        return _read_exact_fd(source.vector_fd, chunk_byte_len)
    assert handle is not None
    return handle.read(chunk_byte_len)


def _verify_chunk_vector_digests(
    chunk_bytes: bytes,
    chunk_windows: Sequence[sqlite3.Row],
    row_width: int,
    domain_sha: Callable[[bytes, bytes | memoryview], str],
) -> None:
    chunk_mv = memoryview(chunk_bytes)
    for local_idx, row in enumerate(chunk_windows):
        row_slice = chunk_mv[local_idx * row_width:(local_idx + 1) * row_width]
        if domain_sha(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", row_slice) != row["vector_sha256"]:
            raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")


def _verify_chunk_vector_norms(
    chunk_bytes: bytes, chunk_count: int, dimension: int, tolerance: float,
) -> None:
    chunk_vectors = np.frombuffer(chunk_bytes, dtype="<f4").reshape(chunk_count, dimension)
    if not np.isfinite(chunk_vectors).all():
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
    chunk_norms = np.linalg.norm(chunk_vectors.astype(np.float64), axis=1)
    if not np.isfinite(chunk_norms).all():
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
    if np.any(np.abs(chunk_norms - 1.0) > tolerance):
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")


def _validate_vector_chunk(
    chunk_bytes: bytes, chunk_windows: Sequence[sqlite3.Row],
    source: _VectorValidationSource, domain_sha: Callable[[bytes, bytes | memoryview], str],
) -> None:
    row_width = source.dimension * 4
    chunk_count = len(chunk_windows)
    if len(chunk_bytes) != chunk_count * row_width:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
    _verify_chunk_vector_digests(chunk_bytes, chunk_windows, row_width, domain_sha)
    _verify_chunk_vector_norms(chunk_bytes, chunk_count, source.dimension, source.tolerance)


def _open_optional_vector_handle(source: _VectorValidationSource) -> object | None:
    if source.vector_payload is not None or source.vector_fd is not None:
        return None
    return source.vectors_path.open("rb")


def _seek_vector_fd_start(source: _VectorValidationSource) -> None:
    if source.vector_fd is not None:
        os.lseek(source.vector_fd, 0, os.SEEK_SET)


def _validate_committed_vectors_chunked(
    windows: Sequence[sqlite3.Row],
    source: _VectorValidationSource,
    domain_sha: Callable[[bytes, bytes | memoryview], str],
) -> None:
    rows = len(windows)
    row_width = source.dimension * 4
    chunk_rows = max(1, _VECTOR_VALIDATION_CHUNK_BYTES // row_width)
    handle = _open_optional_vector_handle(source)
    try:
        _seek_vector_fd_start(source)
        for chunk_start in range(0, rows, chunk_rows):
            chunk_end = min(rows, chunk_start + chunk_rows)
            chunk_bytes = _read_vector_chunk(source, handle, chunk_start, (chunk_end - chunk_start) * row_width)
            _validate_vector_chunk(chunk_bytes, windows[chunk_start:chunk_end], source, domain_sha)
    finally:
        if handle is not None:
            handle.close()


def _resolve_vector_digest_and_size(
    vectors_path: Path, vector_payload: bytes | None, vector_sha256: str | None, vector_size: int | None,
) -> tuple[str, int]:
    if vector_sha256 is not None:
        return vector_sha256, (vector_size if vector_size is not None else vectors_path.stat().st_size)
    if vector_payload is not None:
        return hashlib.sha256(vector_payload).hexdigest(), len(vector_payload)
    return _stream_sha256_path(vectors_path)


def _resolve_seal_file_digests(
    paths: object,
    *,
    database_payload: bytes | None = None,
    vector_payload: bytes | None = None,
    digests_and_size: tuple[str | None, str | None, int | None] = (None, None, None),
) -> tuple[str, str, int]:
    database_sha256, vector_sha256, vector_size = digests_and_size
    if database_sha256 is not None:
        actual_db_sha = database_sha256
    elif database_payload is not None:
        actual_db_sha = hashlib.sha256(database_payload).hexdigest()
    else:
        actual_db_sha = _stream_sha256_path(paths.database)[0]
    actual_vec_sha, actual_vec_size = _resolve_vector_digest_and_size(
        paths.vectors, vector_payload, vector_sha256, vector_size,
    )
    return actual_db_sha, actual_vec_sha, actual_vec_size


@dataclass(frozen=True)
class _ResolvedSnapshotInputs:
    manifest_bytes: bytes
    seal_bytes: bytes
    admission_bytes: bytes
    database_bytes: bytes | None
    vector_bytes: bytes | None
    manifest_sha256: str
    database_sha256: str
    vector_sha256: str
    seal_sha256: str
    vector_size: int


def _resolve_snapshot_inputs(
    paths: object,
    captured: _CapturedAdmittedVideoArtifacts | None,
    payloads: Mapping[str, bytes] | None,
) -> _ResolvedSnapshotInputs:
    if captured is not None:
        return _ResolvedSnapshotInputs(
            manifest_bytes=captured.control_payloads["manifest"],
            seal_bytes=captured.control_payloads["seal"],
            admission_bytes=captured.control_payloads["admission"],
            database_bytes=None, vector_bytes=None,
            manifest_sha256=captured.digests["manifest"],
            database_sha256=captured.digests["database"],
            vector_sha256=captured.digests["vectors"],
            seal_sha256=captured.digests["seal"],
            vector_size=captured.sizes["vectors"],
        )
    if payloads is not None:
        return _ResolvedSnapshotInputs(
            manifest_bytes=payloads["manifest"], seal_bytes=payloads["seal"],
            admission_bytes=payloads["admission"], database_bytes=payloads["database"],
            vector_bytes=payloads["vectors"],
            manifest_sha256=hashlib.sha256(payloads["manifest"]).hexdigest(),
            database_sha256=hashlib.sha256(payloads["database"]).hexdigest(),
            vector_sha256=hashlib.sha256(payloads["vectors"]).hexdigest(),
            seal_sha256=hashlib.sha256(payloads["seal"]).hexdigest(),
            vector_size=len(payloads["vectors"]),
        )
    manifest_bytes = paths.manifest.read_bytes()
    seal_bytes = paths.seal_receipt.read_bytes()
    admission_bytes = paths.admission_receipt.read_bytes()
    db_sha, _ = _stream_sha256_path(paths.database)
    vec_sha, vec_size = _stream_sha256_path(paths.vectors)
    return _ResolvedSnapshotInputs(
        manifest_bytes=manifest_bytes, seal_bytes=seal_bytes, admission_bytes=admission_bytes,
        database_bytes=None, vector_bytes=None,
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        database_sha256=db_sha, vector_sha256=vec_sha,
        seal_sha256=hashlib.sha256(seal_bytes).hexdigest(),
        vector_size=vec_size,
    )
