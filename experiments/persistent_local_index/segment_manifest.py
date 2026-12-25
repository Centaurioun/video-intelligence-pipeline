"""Segment manifest construction, atomic persistence, and fail-closed parsing."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Mapping, Sequence

from persistent_local_index.model_space import GenerationSpec, canonical_json
from persistent_local_index.segment_types import (
    SEGMENT_PROVENANCE_CONTRACT_VERSION,
    SEGMENT_SCHEMA_VERSION,
    SegmentEntry,
    SegmentManifest,
    compute_segments_merkle_root,
    is_valid_sha256 as _is_valid_sha256,
    parse_segment_entry,
)


def _validate_entry_geometry(entry: SegmentEntry, idx: int, expected_row: int, row_width: int) -> None:
    if entry.row_count <= 0 or entry.row_start != expected_row:
        raise ValueError(
            f"SEGMENT_ROW_RANGE_INVALID:idx={idx}:start={entry.row_start}:end={entry.row_end}:expected={expected_row}"
        )
    if entry.row_end != expected_row + entry.row_count:
        raise ValueError(
            f"SEGMENT_ROW_RANGE_INVALID:idx={idx}:start={entry.row_start}:end={entry.row_end}:expected={expected_row}"
        )
    if entry.byte_length != entry.row_count * row_width:
        raise ValueError(
            f"SEGMENT_BYTE_LENGTH_INVALID:idx={idx}:bytes={entry.byte_length}:expected={entry.row_count * row_width}"
        )


def _validate_segment_entry(entry: SegmentEntry, idx: int, expected_row: int, row_width: int) -> None:
    if entry.segment_index != idx:
        raise ValueError(f"SEGMENT_INDEX_NON_CONTIGUOUS:{entry.segment_index}!={idx}")
    if not _is_valid_sha256(entry.segment_sha256):
        raise ValueError(f"SEGMENT_DIGEST_INVALID:{entry.segment_sha256!r}")
    _validate_entry_geometry(entry, idx, expected_row, row_width)


def _manifest_from_parts(
    spec: GenerationSpec,
    entries: tuple[SegmentEntry, ...],
    base_receipt_sha256: str | None,
    totals: tuple[int, int, str],
) -> SegmentManifest:
    committed_rows, committed_bytes, merkle_root = totals
    return SegmentManifest(
        schema_version=spec.schema_version,
        provenance_contract_version=int(spec.provenance_contract_version),
        generation_id=spec.generation_id,
        space_id=spec.space_id,
        sampling_policy_id=spec.sampling_policy_id,
        sampling_policy_version=spec.sampling_policy_version,
        sampling_interval_seconds=spec.sampling_interval_seconds,
        selected_stream_policy=spec.selected_stream_policy,
        embedding_dim=spec.space.embedding_dim,
        dtype=spec.space.dtype,
        normalization=spec.space.normalization,
        base_receipt_sha256=base_receipt_sha256,
        committed_rows=committed_rows,
        committed_vector_bytes=committed_bytes,
        merkle_root=merkle_root,
        segments=entries,
    )


def build_segment_manifest(
    spec: GenerationSpec,
    segments: Sequence[SegmentEntry],
    *,
    base_receipt_sha256: str | None = None,
) -> SegmentManifest:
    """Construct a validated SegmentManifest from ordered segment entries."""
    if spec.schema_version != SEGMENT_SCHEMA_VERSION or spec.provenance_contract_version != SEGMENT_PROVENANCE_CONTRACT_VERSION:
        raise ValueError("SEGMENT_MANIFEST_REQUIRES_SCHEMA_V3_CONTRACT_V2")
    if base_receipt_sha256 is not None and not _is_valid_sha256(base_receipt_sha256):
        raise ValueError("SEGMENT_MANIFEST_BASE_RECEIPT_INVALID")
    row_width = spec.space.embedding_dim * 4
    expected_row = 0
    total_bytes = 0
    for idx, entry in enumerate(segments):
        _validate_segment_entry(entry, idx, expected_row, row_width)
        expected_row = entry.row_end
        total_bytes += entry.byte_length
    ordered = tuple(segments)
    merkle_root = compute_segments_merkle_root(ordered)
    return _manifest_from_parts(spec, ordered, base_receipt_sha256, (expected_row, total_bytes, merkle_root))


def write_segment_manifest(path: Path, manifest: SegmentManifest) -> bytes:
    """Atomically write canonical JSON segment manifest via temp file + fsync + os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = canonical_json(manifest.to_dict()).encode("utf-8")
    handle, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".segment-manifest-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return encoded


def load_segment_manifest(path: Path, spec: GenerationSpec) -> SegmentManifest:
    """Load and fail-closed validate ``segment_manifest.json`` against ``spec``."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"PROVENANCE_SEGMENT_MANIFEST_MISSING:{path.name}")
    try:
        raw = path.read_bytes()
        payload = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID") from exc
    if not isinstance(payload, dict):
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID")
    if canonical_json(payload).encode("utf-8") != raw:
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_NONCANONICAL")
    return parse_segment_manifest(payload, spec)


def _check_manifest_header(payload: Mapping[str, object], spec: GenerationSpec) -> str | None:
    expected_fields = {
        "schema_version": spec.schema_version,
        "provenance_contract_version": spec.provenance_contract_version,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "embedding_dim": spec.space.embedding_dim,
        "dtype": spec.space.dtype,
        "normalization": spec.space.normalization,
    }
    for key, expected in expected_fields.items():
        if payload.get(key) != expected:
            raise ValueError(f"PROVENANCE_SEGMENT_MANIFEST_MISMATCH:{key}")
    base_receipt = payload.get("base_receipt_sha256")
    if base_receipt is not None and not _is_valid_sha256(base_receipt):
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID_BASE_RECEIPT")
    return base_receipt


def _verify_committed_counts(payload: Mapping[str, object], expected_row: int, total_bytes: int) -> tuple[int, int]:
    committed_rows = payload.get("committed_rows")
    committed_bytes = payload.get("committed_vector_bytes")
    if type(committed_rows) is not int or type(committed_bytes) is not int:
        raise ValueError("PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH")
    if committed_rows != expected_row or committed_bytes != total_bytes:
        raise ValueError("PROVENANCE_SEGMENT_COMMITTED_COUNTS_MISMATCH")
    return committed_rows, committed_bytes


def _verify_manifest_totals(
    payload: Mapping[str, object],
    entries: list[SegmentEntry],
    expected_row: int,
    total_bytes: int,
) -> tuple[int, int, str]:
    committed_rows, committed_bytes = _verify_committed_counts(payload, expected_row, total_bytes)
    merkle_root = payload.get("merkle_root")
    computed_root = compute_segments_merkle_root(entries)
    if not _is_valid_sha256(merkle_root) or merkle_root != computed_root:
        raise ValueError("PROVENANCE_MERKLE_ROOT_MISMATCH")
    return committed_rows, committed_bytes, computed_root


def parse_segment_manifest(payload: Mapping[str, object], spec: GenerationSpec) -> SegmentManifest:
    """Validate a decoded segment manifest mapping against ``spec`` and Merkle root."""
    base_receipt = _check_manifest_header(payload, spec)
    raw_segments = payload.get("segments")
    if not isinstance(raw_segments, list):
        raise ValueError("PROVENANCE_SEGMENT_MANIFEST_INVALID_SEGMENTS")
    row_width = spec.space.embedding_dim * 4
    expected_row = 0
    total_bytes = 0
    entries: list[SegmentEntry] = []
    for idx, item in enumerate(raw_segments):
        entry = parse_segment_entry(item, idx, expected_row, row_width)
        expected_row = entry.row_end
        total_bytes += entry.byte_length
        entries.append(entry)
    totals = _verify_manifest_totals(payload, entries, expected_row, total_bytes)
    return _manifest_from_parts(spec, tuple(entries), base_receipt, totals)
