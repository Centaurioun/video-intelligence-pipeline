"""Versioned compact PTS index schema, validation, and verified evidence loading.

This module defines ``vip_fvs.probe_pts_index.v1`` and validates/loads both
compact PTS indexes and legacy ``probe-canonical.json`` artifacts using the
bounded-memory incremental reader in ``_probe_json_reader.py``.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ._probe_json_reader import (
    ParsedRawProbe,
    is_plain_int,
    stream_parse_raw_probe,
)
from ._streaming_hash import stream_file_sha256
from .ffprobe_frame_rows import FfprobePayloadShapeError

PROBE_PTS_INDEX_SCHEMA = "vip_fvs.probe_pts_index.v1"

_SIGNED_INT_RE = re.compile(r"-?[0-9]+")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_LEGACY_ROW_KEYS = frozenset({"frames", "packets", "packets_and_frames"})


class ProbeEvidenceDigestMismatch(ValueError):
    """Raised when a probe artifact's streamed SHA-256 does not match its expected digest."""


class ProbeEvidenceInvalid(ValueError):
    """Raised when a compact PTS index or legacy probe artifact is malformed or unsupported."""


@dataclass(frozen=True)
class LoadedProbeEvidence:
    schema: str | None
    metadata: Mapping[str, Any]
    frame_pts_by_stream: Mapping[int, tuple[int, ...]]
    packet_pts_by_stream: Mapping[int, tuple[int, ...]]
    raw_probe_sha256: str | None = None
    raw_probe_byte_count: int | None = None
    artifact_sha256: str = ""
    artifact_byte_count: int = 0

    def frame_pts_for_stream(self, stream_index: int | None) -> tuple[int, ...]:
        if stream_index is None:
            return _flatten_sorted_ticks(self.frame_pts_by_stream)
        return self.frame_pts_by_stream.get(stream_index, ())

    def packet_pts_for_stream(self, stream_index: int | None) -> tuple[int, ...]:
        if stream_index is None:
            return _flatten_sorted_ticks(self.packet_pts_by_stream)
        return self.packet_pts_by_stream.get(stream_index, ())

    def combined_pts_for_stream(self, stream_index: int | None) -> tuple[int, ...]:
        frames = self.frame_pts_for_stream(stream_index)
        packets = self.packet_pts_for_stream(stream_index)
        if not packets:
            return frames
        if not frames:
            return packets
        return tuple(sorted((*frames, *packets)))


def _flatten_sorted_ticks(table: Mapping[int, tuple[int, ...]]) -> tuple[int, ...]:
    ticks: list[int] = []
    for stream_ticks in table.values():
        ticks.extend(stream_ticks)
    return tuple(sorted(ticks))


def _validate_sha256_hex(value: Any, error_code: str) -> str:
    if not isinstance(value, str):
        raise ProbeEvidenceInvalid(error_code)
    if not _SHA256_RE.fullmatch(value):
        raise ProbeEvidenceInvalid(error_code)
    return value


def _validate_non_negative_int(value: Any, error_code: str) -> int:
    if not is_plain_int(value):
        raise ProbeEvidenceInvalid(error_code)
    if value < 0:
        raise ProbeEvidenceInvalid(error_code)
    return value


def _serialize_pts_table(table: Mapping[int, tuple[int, ...]]) -> dict[str, list[int]]:
    return {str(stream_idx): list(ticks) for stream_idx, ticks in sorted(table.items())}


def build_compact_pts_index(
    *,
    raw_probe_sha256: str,
    raw_probe_byte_count: int,
    parsed: ParsedRawProbe,
) -> dict[str, Any]:
    """Build the versioned, canonical compact PTS index document."""
    _validate_sha256_hex(raw_probe_sha256, "RAW_PROBE_SHA256_INVALID")
    _validate_non_negative_int(raw_probe_byte_count, "RAW_PROBE_BYTE_COUNT_INVALID")
    index: dict[str, Any] = {
        "schema": PROBE_PTS_INDEX_SCHEMA,
        "raw_probe_sha256": raw_probe_sha256,
        "raw_probe_byte_count": raw_probe_byte_count,
        "streams": parsed.streams,
        "frame_pts_by_stream": _serialize_pts_table(parsed.frame_pts_by_stream),
        "packet_pts_by_stream": _serialize_pts_table(parsed.packet_pts_by_stream),
    }
    if parsed.has_format:
        index["format"] = parsed.format_info
    return index


def canonical_pts_index_bytes(index: Mapping[str, Any]) -> bytes:
    """Serialize a compact PTS index canonically (UTF-8, sorted keys, trailing newline)."""
    return (
        json.dumps(
            index,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")


def _validate_next_tick(item: Any, prev: int | None, label: str) -> int:
    if not is_plain_int(item):
        raise ProbeEvidenceInvalid(f"{label}_TICK_NOT_INT")
    if prev is None:
        return item
    if item < prev:
        raise ProbeEvidenceInvalid(f"{label}_TICKS_NOT_ORDERED")
    return item


def _validate_sorted_tick_list(raw_ticks: Any, label: str) -> tuple[int, ...]:
    if not isinstance(raw_ticks, list):
        raise ProbeEvidenceInvalid(f"{label}_TICKS_NOT_LIST")
    ticks: list[int] = []
    prev: int | None = None
    for item in raw_ticks:
        prev = _validate_next_tick(item, prev, label)
        ticks.append(prev)
    return tuple(ticks)


def _parse_stream_key(raw_key: Any, label: str) -> int:
    if not isinstance(raw_key, str):
        raise ProbeEvidenceInvalid(f"{label}_STREAM_KEY_INVALID")
    if not _SIGNED_INT_RE.fullmatch(raw_key):
        raise ProbeEvidenceInvalid(f"{label}_STREAM_KEY_INVALID")
    return int(raw_key)


def _validate_pts_by_stream_map(raw: Any, label: str) -> dict[int, tuple[int, ...]]:
    if not isinstance(raw, Mapping):
        raise ProbeEvidenceInvalid(f"{label}_NOT_MAPPING")
    result: dict[int, tuple[int, ...]] = {}
    for raw_key, raw_ticks in raw.items():
        stream_idx = _parse_stream_key(raw_key, label)
        if stream_idx in result:
            raise ProbeEvidenceInvalid(f"{label}_DUPLICATE_STREAM_KEY")
        result[stream_idx] = _validate_sorted_tick_list(raw_ticks, label)
    return result


def is_compact_pts_index(payload: Any) -> bool:
    if not isinstance(payload, Mapping):
        return False
    return payload.get("schema") == PROBE_PTS_INDEX_SCHEMA


def _validate_compact_index_header(payload: Mapping[str, Any]) -> tuple[str, int]:
    if not isinstance(payload, Mapping):
        raise ProbeEvidenceInvalid("PTS_INDEX_NOT_MAPPING")
    schema = payload.get("schema")
    if schema != PROBE_PTS_INDEX_SCHEMA:
        raise ProbeEvidenceInvalid(f"UNSUPPORTED_PTS_INDEX_SCHEMA:{schema}")
    if _LEGACY_ROW_KEYS.intersection(payload):
        raise ProbeEvidenceInvalid("PTS_INDEX_CONTAINS_LEGACY_ROWS")
    raw_sha = _validate_sha256_hex(payload.get("raw_probe_sha256"), "PTS_INDEX_RAW_SHA256_INVALID")
    raw_bytes = _validate_non_negative_int(payload.get("raw_probe_byte_count"), "PTS_INDEX_RAW_BYTE_COUNT_INVALID")
    return raw_sha, raw_bytes


def _validate_streams_list(streams: Any) -> None:
    if not isinstance(streams, list):
        raise ProbeEvidenceInvalid("PTS_INDEX_STREAMS_INVALID")
    for item in streams:
        if not isinstance(item, Mapping):
            raise ProbeEvidenceInvalid("PTS_INDEX_STREAMS_INVALID")


def _validate_optional_format(payload: Mapping[str, Any]) -> None:
    if "format" not in payload:
        return
    if not isinstance(payload["format"], Mapping):
        raise ProbeEvidenceInvalid("PTS_INDEX_FORMAT_INVALID")


def _require_pts_table(payload: Mapping[str, Any], key: str, label: str) -> dict[int, tuple[int, ...]]:
    if key not in payload:
        raise ProbeEvidenceInvalid("PTS_INDEX_TABLES_MISSING")
    return _validate_pts_by_stream_map(payload[key], label)


def validate_compact_pts_index(payload: Mapping[str, Any]) -> tuple[
    dict[int, tuple[int, ...]],
    dict[int, tuple[int, ...]],
    str,
    int,
]:
    """Validate a ``vip_fvs.probe_pts_index.v1`` mapping and return typed tables."""
    raw_sha, raw_bytes = _validate_compact_index_header(payload)
    _validate_streams_list(payload.get("streams"))
    _validate_optional_format(payload)
    frame_map = _require_pts_table(payload, "frame_pts_by_stream", "FRAME_PTS_BY_STREAM")
    packet_map = _require_pts_table(payload, "packet_pts_by_stream", "PACKET_PTS_BY_STREAM")
    return frame_map, packet_map, raw_sha, raw_bytes


def _assert_expected_digest(actual_digest: str, expected_digest: str) -> None:
    if not isinstance(expected_digest, str):
        raise ProbeEvidenceDigestMismatch("EVIDENCE_DIGEST_MISMATCH")
    if actual_digest != expected_digest:
        raise ProbeEvidenceDigestMismatch("EVIDENCE_DIGEST_MISMATCH")


def _parse_evidence_file(target: Path) -> ParsedRawProbe:
    try:
        return stream_parse_raw_probe(target)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, FfprobePayloadShapeError) as exc:
        raise ProbeEvidenceInvalid(str(exc)) from exc


def _has_parsed_legacy_rows(parsed: ParsedRawProbe) -> bool:
    if parsed.has_legacy_rows:
        return True
    if parsed.has_merged_rows:
        return True
    return bool(parsed.frame_pts_by_stream)


def _assert_no_legacy_rows_in_index(parsed: ParsedRawProbe) -> None:
    if _has_parsed_legacy_rows(parsed):
        raise ProbeEvidenceInvalid("PTS_INDEX_CONTAINS_LEGACY_ROWS")
    if parsed.packet_pts_by_stream:
        raise ProbeEvidenceInvalid("PTS_INDEX_CONTAINS_LEGACY_ROWS")


def _build_compact_evidence(
    parsed: ParsedRawProbe,
    artifact_sha256: str,
    artifact_byte_count: int,
) -> LoadedProbeEvidence:
    _assert_no_legacy_rows_in_index(parsed)
    frame_map, packet_map, raw_sha, raw_bytes = validate_compact_pts_index(parsed.metadata)
    return LoadedProbeEvidence(
        schema=PROBE_PTS_INDEX_SCHEMA,
        metadata=parsed.metadata,
        frame_pts_by_stream=frame_map,
        packet_pts_by_stream=packet_map,
        raw_probe_sha256=raw_sha,
        raw_probe_byte_count=raw_bytes,
        artifact_sha256=artifact_sha256,
        artifact_byte_count=artifact_byte_count,
    )


def load_verified_probe_evidence(
    path: str | os.PathLike[str],
    *,
    expected_digest: str,
) -> LoadedProbeEvidence:
    """Verify SHA-256 in 1 MiB chunks and load either a compact PTS index or legacy probe JSON."""
    target = Path(path)
    byte_count, actual_digest = stream_file_sha256(target)
    _assert_expected_digest(actual_digest, expected_digest)
    parsed = _parse_evidence_file(target)
    if "schema" in parsed.metadata:
        return _build_compact_evidence(parsed, actual_digest, byte_count)
    return LoadedProbeEvidence(
        schema=None,
        metadata=parsed.metadata,
        frame_pts_by_stream=parsed.frame_pts_by_stream,
        packet_pts_by_stream=parsed.packet_pts_by_stream,
        raw_probe_sha256=None,
        raw_probe_byte_count=None,
        artifact_sha256=actual_digest,
        artifact_byte_count=byte_count,
    )


def _has_pts_index_binding_fields(probe: Any) -> bool:
    if probe.pts_index_artifact_ref is not None:
        return True
    return probe.pts_index_digest is not None


def _pts_index_binding_refs_match(probe: Any) -> bool:
    if probe.pts_index_artifact_ref != probe.canonical_probe_artifact_ref:
        return False
    if probe.pts_index_artifact_ref != probe.probe_artifact_ref:
        return False
    return probe.pts_index_digest == probe.probe_digest


def verify_probe_pts_index_binding(probe: Any) -> bool:
    """Return True when optional compact PTS index binding matches the on-disk SHA-256."""
    if not _has_pts_index_binding_fields(probe):
        return True
    if not _pts_index_binding_refs_match(probe):
        return False
    try:
        _, index_digest = stream_file_sha256(probe.pts_index_artifact_ref)
    except OSError:
        return False
    return index_digest == probe.pts_index_digest


__all__ = [
    "PROBE_PTS_INDEX_SCHEMA",
    "LoadedProbeEvidence",
    "ParsedRawProbe",
    "ProbeEvidenceDigestMismatch",
    "ProbeEvidenceInvalid",
    "build_compact_pts_index",
    "canonical_pts_index_bytes",
    "is_compact_pts_index",
    "load_verified_probe_evidence",
    "stream_parse_raw_probe",
    "validate_compact_pts_index",
    "verify_probe_pts_index_binding",
]
