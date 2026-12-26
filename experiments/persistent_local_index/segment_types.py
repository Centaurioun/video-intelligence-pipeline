"""Core dataclasses, constants, and Merkle tree math for schema v3 vector segments."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from persistent_local_index.model_space import canonical_json

SEGMENT_SCHEMA_VERSION = 3
SEGMENT_PROVENANCE_CONTRACT_VERSION = 2

#: Default fixed cap per immutable segment file (16 MiB, row-aligned at write time).
DEFAULT_MAX_SEGMENT_BYTES = 16 * 1024 * 1024

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")

_MERKLE_EMPTY_PREFIX = b"vip-merkle-empty-v2"
_MERKLE_LEAF_PREFIX = b"vip-merkle-leaf-v2\0"
_MERKLE_NODE_PREFIX = b"vip-merkle-node-v2\0"


@dataclass(frozen=True)
class SegmentEntry:
    """One immutable content-addressed vector segment in global row order."""

    segment_index: int
    segment_sha256: str
    row_start: int
    row_end: int
    row_count: int
    byte_length: int

    def to_dict(self) -> dict[str, object]:
        return {
            "segment_index": self.segment_index,
            "segment_sha256": self.segment_sha256,
            "row_start": self.row_start,
            "row_end": self.row_end,
            "row_count": self.row_count,
            "byte_length": self.byte_length,
        }


@dataclass(frozen=True)
class StagedSegment:
    """A staged vector segment written outside the exclusive lock with digest computed once."""

    stage_path: Path
    segment_sha256: str
    row_count: int
    byte_length: int


@dataclass(frozen=True)
class SegmentManifest:
    """Deterministic segment index bound to a generation's space, sampling policy, and Merkle root."""

    schema_version: int
    provenance_contract_version: int
    generation_id: str
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str
    embedding_dim: int
    dtype: str
    normalization: str
    base_receipt_sha256: str | None
    committed_rows: int
    committed_vector_bytes: int
    merkle_root: str
    segments: tuple[SegmentEntry, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "provenance_contract_version": self.provenance_contract_version,
            "generation_id": self.generation_id,
            "space_id": self.space_id,
            "sampling_policy_id": self.sampling_policy_id,
            "sampling_policy_version": self.sampling_policy_version,
            "sampling_interval_seconds": self.sampling_interval_seconds,
            "selected_stream_policy": self.selected_stream_policy,
            "embedding_dim": self.embedding_dim,
            "dtype": self.dtype,
            "normalization": self.normalization,
            "base_receipt_sha256": self.base_receipt_sha256,
            "committed_rows": self.committed_rows,
            "committed_vector_bytes": self.committed_vector_bytes,
            "merkle_root": self.merkle_root,
            "segments": [entry.to_dict() for entry in self.segments],
        }


def is_valid_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256_HEX_RE.fullmatch(value) is not None


def segment_leaf_digest(
    segment_sha256: str,
    *,
    row_start: int,
    row_end: int,
    byte_length: int,
) -> str:
    """Domain-separated Merkle leaf digest binding content digest and global row range."""
    if not is_valid_sha256(segment_sha256):
        raise ValueError(f"SEGMENT_DIGEST_INVALID:{segment_sha256!r}")
    payload = canonical_json(
        {
            "segment_sha256": segment_sha256,
            "row_start": int(row_start),
            "row_end": int(row_end),
            "byte_length": int(byte_length),
        }
    ).encode("utf-8")
    return hashlib.sha256(_MERKLE_LEAF_PREFIX + payload).hexdigest()


def _merkle_step(level: list[str]) -> list[str]:
    next_level: list[str] = []
    for idx in range(0, len(level), 2):
        if idx + 1 < len(level):
            pair = level[idx].encode("ascii") + b":" + level[idx + 1].encode("ascii")
            next_level.append(hashlib.sha256(_MERKLE_NODE_PREFIX + pair).hexdigest())
        else:
            next_level.append(level[idx])
    return next_level


def compute_segments_merkle_root(segments: Sequence[SegmentEntry]) -> str:
    """Compute the deterministic binary Merkle root over ordered segment entries."""
    if not segments:
        return hashlib.sha256(_MERKLE_EMPTY_PREFIX).hexdigest()
    level = [
        segment_leaf_digest(
            entry.segment_sha256,
            row_start=entry.row_start,
            row_end=entry.row_end,
            byte_length=entry.byte_length,
        )
        for entry in segments
    ]
    while len(level) > 1:
        level = _merkle_step(level)
    return level[0]


def _parse_int_field(item: Mapping[str, object], key: str, idx: int) -> int:
    value = item.get(key)
    if type(value) is not int:
        raise ValueError(f"PROVENANCE_SEGMENT_ENTRY_INVALID:{idx}")
    return value


def _check_parsed_entry_bounds(entry: SegmentEntry, idx: int, expected_row: int, row_width: int) -> None:
    if entry.row_count <= 0 or entry.row_start != expected_row:
        raise ValueError(f"PROVENANCE_SEGMENT_ENTRY_INVALID:{idx}")
    if entry.row_end != expected_row + entry.row_count:
        raise ValueError(f"PROVENANCE_SEGMENT_ENTRY_INVALID:{idx}")
    if entry.byte_length != entry.row_count * row_width:
        raise ValueError(f"PROVENANCE_SEGMENT_ENTRY_INVALID:{idx}")


def parse_segment_entry(item: object, idx: int, expected_row: int, row_width: int) -> SegmentEntry:
    if not isinstance(item, Mapping):
        raise ValueError("PROVENANCE_SEGMENT_ENTRY_INVALID")
    seg_index = _parse_int_field(item, "segment_index", idx)
    seg_sha = item.get("segment_sha256")
    if seg_index != idx or not is_valid_sha256(seg_sha):
        raise ValueError(f"PROVENANCE_SEGMENT_ENTRY_INVALID:{idx}")
    entry = SegmentEntry(
        segment_index=seg_index,
        segment_sha256=str(seg_sha),
        row_start=_parse_int_field(item, "row_start", idx),
        row_end=_parse_int_field(item, "row_end", idx),
        row_count=_parse_int_field(item, "row_count", idx),
        byte_length=_parse_int_field(item, "byte_length", idx),
    )
    _check_parsed_entry_bounds(entry, idx, expected_row, row_width)
    return entry
