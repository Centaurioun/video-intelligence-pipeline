"""Private mmap vector prefix validation, bulk SQLite loaders, and seal artifact resolvers."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import hashlib
import mmap
import os
from pathlib import Path
import sqlite3
from typing import Protocol

import numpy as np

from persistent_local_index._video_streaming_reader import (
    VECTOR_NORM_CHUNK_ROWS,
    CapturedAdmittedVideoArtifacts,
    stream_sha256_path,
)


class _AdmittedPathsLike(Protocol):
    manifest: Path
    database: Path
    vectors: Path
    seal_receipt: Path
    admission_receipt: Path


@dataclass(frozen=True)
class VectorPrefixValidationRequest:
    rows: int
    dimension: int
    tolerance: float
    vectors_path: Path
    vector_payload: bytes | None = None
    vectors_fd: int | None = None


def _open_vector_fd(req: VectorPrefixValidationRequest) -> tuple[int, int | None]:
    if req.vectors_fd is not None:
        return req.vectors_fd, None
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    owned_fd = os.open(req.vectors_path, os.O_RDONLY | nofollow)
    return owned_fd, owned_fd


def _open_payload_vector_view(
    vector_payload: bytes,
    expected_bytes: int,
) -> tuple[memoryview, mmap.mmap | None, int | None]:
    if len(vector_payload) < expected_bytes:
        raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
    return memoryview(vector_payload)[:expected_bytes], None, None


def _open_mmap_vector_view(
    req: VectorPrefixValidationRequest,
    expected_bytes: int,
) -> tuple[memoryview, mmap.mmap | None, int | None]:
    fd, owned_fd = _open_vector_fd(req)
    try:
        if os.fstat(fd).st_size < expected_bytes:
            raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
        vector_mmap = mmap.mmap(fd, 0, access=mmap.ACCESS_READ)
    except BaseException:
        if owned_fd is not None:
            os.close(owned_fd)
        raise
    return memoryview(vector_mmap)[:expected_bytes], vector_mmap, owned_fd


def _open_vector_source(
    req: VectorPrefixValidationRequest,
    expected_bytes: int,
) -> tuple[memoryview, mmap.mmap | None, int | None]:
    if req.vector_payload is not None:
        return _open_payload_vector_view(req.vector_payload, expected_bytes)
    return _open_mmap_vector_view(req, expected_bytes)


def _release_vector_source(
    vector_view: memoryview | None,
    vector_mmap: mmap.mmap | None,
    owned_fd: int | None,
) -> None:
    if vector_view is not None:
        vector_view.release()
    if vector_mmap is not None:
        vector_mmap.close()
    if owned_fd is not None:
        os.close(owned_fd)


def _validate_vector_chunk_hashes(
    windows_chunk: list[sqlite3.Row],
    vector_view: memoryview,
    row_bytes: int,
    domain_sha_fn: Callable[[bytes, bytes | memoryview], str],
) -> None:
    for row in windows_chunk:
        offset = row["vector_row_id"] * row_bytes
        with vector_view[offset:offset + row_bytes] as row_slice:
            if len(row_slice) != row_bytes:
                raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")
            digest = domain_sha_fn(b"VIP07:VIDEO-WINDOW-VECTOR:v1\x00", row_slice)
            if digest != row["vector_sha256"]:
                raise ValueError("VIDEO_COMMITTED_VECTOR_CORRUPT")


def _validate_vector_chunk_norms(chunk_matrix: np.ndarray, tolerance: float) -> None:
    if not np.isfinite(chunk_matrix).all():
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
    norms = np.linalg.norm(chunk_matrix.astype(np.float64), axis=1)
    if not np.isfinite(norms).all():
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")
    if np.any(np.abs(norms - 1.0) > tolerance):
        raise ValueError("VIDEO_COMMITTED_VECTOR_CONTRACT_INVALID")


def validate_committed_vector_prefix(
    windows: list[sqlite3.Row],
    req: VectorPrefixValidationRequest,
    domain_sha_fn: Callable[[bytes, bytes | memoryview], str],
) -> None:
    """Validate per-row vector SHA-256 digests and unit norms over read-only mmap chunks."""
    if req.rows == 0:
        return
    row_bytes = req.dimension * 4
    expected_bytes = req.rows * row_bytes
    vector_view: memoryview | None = None
    vector_mmap: mmap.mmap | None = None
    owned_fd: int | None = None
    vector_matrix: np.ndarray | None = None
    try:
        vector_view, vector_mmap, owned_fd = _open_vector_source(req, expected_bytes)
        vector_matrix = np.frombuffer(
            vector_view, dtype="<f4", count=req.rows * req.dimension,
        ).reshape(req.rows, req.dimension)
        for chunk_start in range(0, req.rows, VECTOR_NORM_CHUNK_ROWS):
            chunk_end = min(chunk_start + VECTOR_NORM_CHUNK_ROWS, req.rows)
            _validate_vector_chunk_hashes(
                windows[chunk_start:chunk_end], vector_view, row_bytes, domain_sha_fn,
            )
            _validate_vector_chunk_norms(vector_matrix[chunk_start:chunk_end], req.tolerance)
    finally:
        vector_matrix = None
        _release_vector_source(vector_view, vector_mmap, owned_fd)


def _load_frames_by_row(conn: sqlite3.Connection) -> dict[int, list[sqlite3.Row]]:
    frames_by_row: dict[int, list[sqlite3.Row]] = {}
    for frame in conn.execute(
        "SELECT vector_row_id,ordinal,frame_id,pts,decoded_input_sha256 "
        "FROM video_window_frames ORDER BY vector_row_id,ordinal"
    ):
        frames_by_row.setdefault(frame["vector_row_id"], []).append(frame)
    return frames_by_row


def _load_receipts_by_row(conn: sqlite3.Connection) -> dict[int, sqlite3.Row]:
    return {
        receipt["vector_row_id"]: receipt
        for receipt in conn.execute("SELECT * FROM video_processor_receipts ORDER BY vector_row_id")
    }


def _load_bindings_by_row(conn: sqlite3.Connection) -> dict[int, list[tuple[object, ...]]]:
    bindings_by_row: dict[int, list[tuple[object, ...]]] = {}
    for binding in conn.execute(
        "SELECT vector_row_id,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"
    ):
        bindings_by_row.setdefault(binding["vector_row_id"], []).append((
            binding["occurrence_id"],
            binding["source_revision_id"],
            binding["authorization_ref"],
            binding["temporal_binding_sha256"],
        ))
    return bindings_by_row


def load_committed_prefix_tables(
    conn: sqlite3.Connection,
) -> tuple[dict[int, list[sqlite3.Row]], dict[int, sqlite3.Row], dict[int, list[tuple[object, ...]]]]:
    """Bulk-load committed prefix child tables in 3 constant-time SQLite queries."""
    return (
        _load_frames_by_row(conn),
        _load_receipts_by_row(conn),
        _load_bindings_by_row(conn),
    )


def load_expected_occurrences_by_ordinal(
    conn: sqlite3.Connection,
) -> dict[int, list[dict[str, object]]]:
    """Bulk-load expected window occurrence bindings grouped by expected_ordinal."""
    bindings_by_ordinal: dict[int, list[dict[str, object]]] = {}
    for binding in conn.execute(
        "SELECT expected_ordinal,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_expected_occurrences ORDER BY expected_ordinal,occurrence_id"
    ):
        bindings_by_ordinal.setdefault(binding["expected_ordinal"], []).append({
            "occurrence_id": binding["occurrence_id"],
            "source_revision_id": binding["source_revision_id"],
            "authorization_ref": binding["authorization_ref"],
            "temporal_binding_sha256": binding["temporal_binding_sha256"],
        })
    return bindings_by_ordinal


def load_window_occurrences_by_row(
    conn: sqlite3.Connection,
    occurrence_cls: Callable[[str, str, str, str], object],
) -> dict[int, list[object]]:
    """Bulk-load committed window occurrences grouped by vector_row_id."""
    bindings_by_row: dict[int, list[object]] = {}
    for binding in conn.execute(
        "SELECT vector_row_id,occurrence_id,source_revision_id,authorization_ref,temporal_binding_sha256 "
        "FROM video_window_occurrences ORDER BY vector_row_id,occurrence_id"
    ):
        bindings_by_row.setdefault(binding["vector_row_id"], []).append(
            occurrence_cls(
                binding["occurrence_id"],
                binding["source_revision_id"],
                binding["authorization_ref"],
                binding["temporal_binding_sha256"],
            )
        )
    return bindings_by_row


def resolve_database_sha256(
    database_path: Path,
    database_sha256: str | None,
    database_payload: bytes | None,
) -> str:
    if database_sha256 is not None:
        return database_sha256
    if database_payload is not None:
        return hashlib.sha256(database_payload).hexdigest()
    digest, _ = stream_sha256_path(database_path)
    return digest


def _resolve_vector_size(
    vectors_path: Path,
    vector_size: int | None,
    vectors_fd: int | None,
) -> int:
    if vector_size is not None:
        return vector_size
    if vectors_fd is not None:
        return os.fstat(vectors_fd).st_size
    return vectors_path.stat().st_size


def resolve_vector_digest_and_size(
    vectors_path: Path,
    precomputed: tuple[str | None, int | None],
    vector_payload: bytes | None,
    vectors_fd: int | None,
) -> tuple[str, int]:
    vector_sha256, vector_size = precomputed
    if vector_sha256 is not None:
        return vector_sha256, _resolve_vector_size(vectors_path, vector_size, vectors_fd)
    if vector_payload is not None:
        return hashlib.sha256(vector_payload).hexdigest(), len(vector_payload)
    return stream_sha256_path(vectors_path)


@dataclass(frozen=True)
class ResolvedAdmittedArtifacts:
    manifest_bytes: bytes
    seal_bytes: bytes
    admission_bytes: bytes
    manifest_sha256: str
    database_sha256: str
    vector_sha256: str
    seal_sha256: str
    vector_size: int
    database_fd: int | None
    vectors_fd: int | None
    database_bytes: bytes | None
    vector_bytes: bytes | None


def _artifacts_from_captured(
    captured: CapturedAdmittedVideoArtifacts,
) -> ResolvedAdmittedArtifacts:
    return ResolvedAdmittedArtifacts(
        manifest_bytes=captured.small_payloads["manifest"],
        seal_bytes=captured.small_payloads["seal"],
        admission_bytes=captured.small_payloads["admission"],
        manifest_sha256=captured.digests["manifest"],
        database_sha256=captured.digests["database"],
        vector_sha256=captured.digests["vectors"],
        seal_sha256=captured.digests["seal"],
        vector_size=captured.sizes["vectors"],
        database_fd=captured.database_fd,
        vectors_fd=captured.vectors_fd,
        database_bytes=None,
        vector_bytes=None,
    )


def _artifacts_from_payloads(
    payloads: Mapping[str, bytes],
    fds: tuple[int | None, int | None],
) -> ResolvedAdmittedArtifacts:
    database_fd, vectors_fd = fds
    manifest_bytes = payloads["manifest"]
    database_bytes = payloads["database"]
    vector_bytes = payloads["vectors"]
    seal_bytes = payloads["seal"]
    return ResolvedAdmittedArtifacts(
        manifest_bytes=manifest_bytes,
        seal_bytes=seal_bytes,
        admission_bytes=payloads["admission"],
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        database_sha256=hashlib.sha256(database_bytes).hexdigest(),
        vector_sha256=hashlib.sha256(vector_bytes).hexdigest(),
        seal_sha256=hashlib.sha256(seal_bytes).hexdigest(),
        vector_size=len(vector_bytes),
        database_fd=database_fd,
        vectors_fd=vectors_fd,
        database_bytes=database_bytes,
        vector_bytes=vector_bytes,
    )


def _artifacts_from_paths(
    paths: _AdmittedPathsLike,
    fds: tuple[int | None, int | None],
) -> ResolvedAdmittedArtifacts:
    database_fd, vectors_fd = fds
    manifest_bytes = paths.manifest.read_bytes()
    seal_bytes = paths.seal_receipt.read_bytes()
    admission_bytes = paths.admission_receipt.read_bytes()
    database_sha256, _ = stream_sha256_path(paths.database)
    vector_sha256, vector_size = stream_sha256_path(paths.vectors)
    return ResolvedAdmittedArtifacts(
        manifest_bytes=manifest_bytes,
        seal_bytes=seal_bytes,
        admission_bytes=admission_bytes,
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        database_sha256=database_sha256,
        vector_sha256=vector_sha256,
        seal_sha256=hashlib.sha256(seal_bytes).hexdigest(),
        vector_size=vector_size,
        database_fd=database_fd,
        vectors_fd=vectors_fd,
        database_bytes=None,
        vector_bytes=None,
    )


def resolve_seal_digests(
    paths: _AdmittedPathsLike,
    artifacts: ResolvedAdmittedArtifacts | None,
    database_payload: bytes | None,
    vector_payload: bytes | None,
) -> tuple[str, str, int]:
    """Return (database_sha256, vector_sha256, vector_size) without buffering large files."""
    if artifacts is not None:
        return artifacts.database_sha256, artifacts.vector_sha256, artifacts.vector_size
    db_sha = resolve_database_sha256(paths.database, None, database_payload)
    vec_sha, vec_size = resolve_vector_digest_and_size(paths.vectors, (None, None), vector_payload, None)
    return db_sha, vec_sha, vec_size


def resolve_admitted_artifacts(
    paths: _AdmittedPathsLike,
    captured: CapturedAdmittedVideoArtifacts | None,
    payloads: Mapping[str, bytes] | None,
    fds: tuple[int | None, int | None],
) -> ResolvedAdmittedArtifacts:
    if captured is not None:
        return _artifacts_from_captured(captured)
    if payloads is not None:
        return _artifacts_from_payloads(payloads, fds)
    return _artifacts_from_paths(paths, fds)
