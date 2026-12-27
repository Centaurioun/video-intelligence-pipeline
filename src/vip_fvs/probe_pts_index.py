"""Bounded-memory incremental FFprobe JSON reader and versioned compact PTS index.

This module replaces full-tree ``json.loads`` of ``-show_frames -show_packets``
FFprobe payloads with a pure-Python incremental JSON token reader over staged
disk files.  Only stream/format metadata and per-stream integer presentation
ticks (preserving duplicate multiplicity per Root G §3.2(7)) are retained in
RAM and persisted in the versioned, canonical, SHA-256-sealed
``probe-pts-index.json`` artifact.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
from typing import Any

from ._streaming_hash import stream_file_sha256
from .ffprobe_frame_rows import (
    FRAME_PRESENTATION_ALIASES,
    PACKET_PRESENTATION_ALIASES,
    FfprobePayloadShapeError,
)

PROBE_PTS_INDEX_SCHEMA = "vip_fvs.probe_pts_index.v1"

_READ_CHUNK_CHARS = 256 * 1024  # 256 KiB text buffer chunk
_COMPACT_THRESHOLD_CHARS = 128 * 1024
_MAX_SINGLE_VALUE_CHARS = 16 * 1024 * 1024  # 16 MiB cap for any single JSON element
_WHITESPACE = " \t\r\n"
_SIGNED_INT_RE = re.compile(r"-?[0-9]+")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


class ProbeEvidenceDigestMismatch(ValueError):
    """Raised when a probe artifact's streamed SHA-256 does not match its expected digest."""


class ProbeEvidenceInvalid(ValueError):
    """Raised when a compact PTS index or legacy probe artifact is malformed or unsupported."""


@dataclass(frozen=True)
class ParsedRawProbe:
    streams: list[Any]
    has_streams: bool
    format_info: Any
    has_format: bool
    frame_pts_by_stream: dict[int, tuple[int, ...]]
    packet_pts_by_stream: dict[int, tuple[int, ...]]
    metadata: dict[str, Any]
    has_legacy_rows: bool = False
    has_merged_rows: bool = False
    merged_row_count: int = 0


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
            ticks: list[int] = []
            for stream_ticks in self.frame_pts_by_stream.values():
                ticks.extend(stream_ticks)
            return tuple(sorted(ticks))
        return self.frame_pts_by_stream.get(stream_index, ())

    def packet_pts_for_stream(self, stream_index: int | None) -> tuple[int, ...]:
        if stream_index is None:
            ticks: list[int] = []
            for stream_ticks in self.packet_pts_by_stream.values():
                ticks.extend(stream_ticks)
            return tuple(sorted(ticks))
        return self.packet_pts_by_stream.get(stream_index, ())

    def combined_pts_for_stream(self, stream_index: int | None) -> tuple[int, ...]:
        frames = self.frame_pts_for_stream(stream_index)
        packets = self.packet_pts_for_stream(stream_index)
        if not packets:
            return frames
        if not frames:
            return packets
        return tuple(sorted((*frames, *packets)))


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not permitted: {token}")


_STRICT_DECODER = json.JSONDecoder(parse_constant=_reject_json_constant)


def _is_plain_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _parse_int_or_signed_str(value: Any) -> int | None:
    if _is_plain_int(value):
        return value
    if isinstance(value, str):
        text = value.strip()
        if _SIGNED_INT_RE.fullmatch(text):
            return int(text)
    return None


def _stream_identity_token(value: Any) -> tuple[str, Any]:
    if isinstance(value, bool):
        return "other", repr(value)
    if isinstance(value, int):
        return "int", value
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit():
            return "int", int(text)
        return "str", text
    return "other", repr(value)


def _presentation_identity_token(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[str, Any]:
    for alias in aliases:
        value = row.get(alias)
        if isinstance(value, int) and not isinstance(value, bool):
            return "int", value
        if isinstance(value, str) and value.strip().lstrip("-").isdigit():
            return "int", int(value.strip())
    return "absent", None


def _update_row_identity_hash(
    digest: Any,
    row: Mapping[str, Any],
    aliases: tuple[str, ...],
) -> None:
    token = (
        _stream_identity_token(row.get("stream_index")),
        _presentation_identity_token(row, aliases),
    )
    digest.update(
        json.dumps(token, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    )
    digest.update(b"\n")


class _IncrementalJsonReader:
    """Strict, bounded-memory incremental JSON reader over a UTF-8 text stream."""

    def __init__(self, stream: io.TextIOBase, *, chunk_chars: int = _READ_CHUNK_CHARS) -> None:
        self._stream = stream
        self._chunk_chars = chunk_chars
        self._buf = ""
        self._pos = 0
        self._eof = False

    def _compact(self) -> None:
        if self._pos > 0:
            self._buf = self._buf[self._pos:]
            self._pos = 0

    def _read_more(self) -> bool:
        if self._eof:
            return False
        if self._pos >= _COMPACT_THRESHOLD_CHARS:
            self._compact()
        chunk = self._stream.read(self._chunk_chars)
        if not chunk:
            self._eof = True
            return False
        self._buf += chunk
        return True

    def _ensure(self, count: int = 1) -> bool:
        while len(self._buf) - self._pos < count:
            if not self._read_more():
                return False
        return True

    def skip_ws(self) -> None:
        while True:
            buf = self._buf
            pos = self._pos
            n = len(buf)
            while pos < n and buf[pos] in _WHITESPACE:
                pos += 1
            self._pos = pos
            if pos < n:
                return
            self._buf = ""
            self._pos = 0
            if not self._read_more():
                return

    def peek(self) -> str:
        self.skip_ws()
        if not self._ensure(1):
            return ""
        return self._buf[self._pos]

    def consume_char(self, expected: str) -> None:
        ch = self.peek()
        if ch != expected:
            raise json.JSONDecodeError(
                f"Expected {expected!r}, got {ch!r}",
                self._buf,
                self._pos,
            )
        self._pos += 1

    def read_string(self) -> str:
        self.skip_ws()
        if not self._ensure(1) or self._buf[self._pos] != '"':
            raise json.JSONDecodeError("Expected JSON string", self._buf, self._pos)
        while True:
            try:
                value, end = _STRICT_DECODER.raw_decode(self._buf, self._pos)
                if not isinstance(value, str):
                    raise json.JSONDecodeError("Expected JSON string", self._buf, self._pos)
                self._pos = end
                if self._pos >= _COMPACT_THRESHOLD_CHARS:
                    self._compact()
                return value
            except json.JSONDecodeError:
                if self._eof or (len(self._buf) - self._pos) >= _MAX_SINGLE_VALUE_CHARS:
                    raise
                if not self._read_more():
                    raise

    def read_value(self) -> Any:
        """Read a single complete JSON value from the stream."""
        self.skip_ws()
        if not self._ensure(1):
            raise json.JSONDecodeError("Unexpected EOF while reading JSON value", self._buf, self._pos)
        start_ch = self._buf[self._pos]
        self_delimited = start_ch in ('"', "{", "[")
        while True:
            try:
                value, end = _STRICT_DECODER.raw_decode(self._buf, self._pos)
            except json.JSONDecodeError:
                if self._eof or (len(self._buf) - self._pos) >= _MAX_SINGLE_VALUE_CHARS:
                    raise
                if not self._read_more():
                    raise
                continue
            # A primitive (number, true, false, null) ending exactly at the
            # buffer boundary may be truncated across chunks (e.g. "123" + "45").
            if not self_delimited and end == len(self._buf) and not self._eof:
                if self._read_more():
                    continue
            self._pos = end
            if self._pos >= _COMPACT_THRESHOLD_CHARS:
                self._compact()
            return value

    def skip_value(self) -> None:
        """Skip one JSON value with strict syntax validation and bounded memory."""
        ch = self.peek()
        if not ch:
            raise json.JSONDecodeError("Unexpected EOF", self._buf, self._pos)
        if ch == "{":
            self._pos += 1
            if self.peek() == "}":
                self._pos += 1
                return
            while True:
                self.read_string()
                self.consume_char(":")
                self.skip_value()
                sep = self.peek()
                if sep == ",":
                    self._pos += 1
                elif sep == "}":
                    self._pos += 1
                    return
                else:
                    raise json.JSONDecodeError("Expected ',' or '}'", self._buf, self._pos)
        elif ch == "[":
            self._pos += 1
            if self.peek() == "]":
                self._pos += 1
                return
            while True:
                self.skip_value()
                sep = self.peek()
                if sep == ",":
                    self._pos += 1
                elif sep == "]":
                    self._pos += 1
                    return
                else:
                    raise json.JSONDecodeError("Expected ',' or ']'", self._buf, self._pos)
        else:
            self.read_value()

    def iter_array_values(self):
        """Yield elements of a JSON array one by one without materializing the array."""
        self.consume_char("[")
        if self.peek() == "]":
            self._pos += 1
            return
        while True:
            yield self.read_value()
            sep = self.peek()
            if sep == ",":
                self._pos += 1
            elif sep == "]":
                self._pos += 1
                return
            else:
                raise json.JSONDecodeError("Expected ',' or ']'", self._buf, self._pos)

    def assert_eof(self) -> None:
        self.skip_ws()
        if self.peek() != "":
            raise json.JSONDecodeError("Extra trailing data after JSON root", self._buf, self._pos)


def _record_row_tick(
    buckets: dict[int, list[int]],
    row: Mapping[str, Any],
    aliases: tuple[str, ...],
) -> None:
    stream_index = _parse_int_or_signed_str(row.get("stream_index"))
    if stream_index is None:
        return
    for alias in aliases:
        tick = _parse_int_or_signed_str(row.get(alias))
        if tick is not None:
            buckets.setdefault(stream_index, []).append(tick)
            return


def _stream_parse_probe_stream(stream: io.TextIOBase) -> ParsedRawProbe:
    reader = _IncrementalJsonReader(stream)
    first = reader.peek()
    if not first:
        raise json.JSONDecodeError("Empty JSON input", "", 0)
    if first != "{":
        # Validate whether this is valid non-object JSON (shape error) or invalid JSON.
        reader.read_value()
        reader.assert_eof()
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_NOT_OBJECT")

    reader.consume_char("{")

    streams: list[Any] = []
    has_streams = False
    format_info: Any = None
    has_format = False
    metadata: dict[str, Any] = {}

    has_legacy_frames = False
    legacy_frame_count = 0
    legacy_frame_hash = hashlib.sha256()
    legacy_frame_pts: dict[int, list[int]] = {}

    has_legacy_packets = False
    legacy_packet_count = 0
    legacy_packet_hash = hashlib.sha256()
    legacy_packet_pts: dict[int, list[int]] = {}

    has_merged = False
    merged_row_count = 0
    merged_frame_count = 0
    merged_frame_hash = hashlib.sha256()
    merged_frame_pts: dict[int, list[int]] = {}
    merged_packet_count = 0
    merged_packet_hash = hashlib.sha256()
    merged_packet_pts: dict[int, list[int]] = {}

    if reader.peek() != "}":
        while True:
            key = reader.read_string()
            reader.consume_char(":")
            if key == "streams":
                val = reader.read_value()
                has_streams = True
                streams = val
                metadata["streams"] = val
            elif key == "format":
                val = reader.read_value()
                has_format = True
                format_info = val
                metadata["format"] = val
            elif key in ("schema", "raw_probe_sha256", "raw_probe_byte_count",
                         "source_bytes_sha256", "stream_index", "media_timescale",
                         "pts_ticks", "frame_pts_by_stream", "packet_pts_by_stream"):
                metadata[key] = reader.read_value()
            elif key == "frames":
                if reader.peek() != "[":
                    reader.skip_value()
                    raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_FRAMES_NOT_ARRAY")
                has_legacy_frames = True
                legacy_frame_count = 0
                legacy_frame_hash = hashlib.sha256()
                legacy_frame_pts = {}
                for index, entry in enumerate(reader.iter_array_values()):
                    if not isinstance(entry, Mapping):
                        raise FfprobePayloadShapeError(
                            f"FFPROBE_PAYLOAD_FRAMES_ROW_{index}_NOT_OBJECT"
                        )
                    legacy_frame_count += 1
                    _update_row_identity_hash(legacy_frame_hash, entry, FRAME_PRESENTATION_ALIASES)
                    if not has_merged:
                        _record_row_tick(legacy_frame_pts, entry, FRAME_PRESENTATION_ALIASES)
            elif key == "packets":
                if reader.peek() != "[":
                    reader.skip_value()
                    raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_PACKETS_NOT_ARRAY")
                has_legacy_packets = True
                legacy_packet_count = 0
                legacy_packet_hash = hashlib.sha256()
                legacy_packet_pts = {}
                for index, entry in enumerate(reader.iter_array_values()):
                    if not isinstance(entry, Mapping):
                        raise FfprobePayloadShapeError(
                            f"FFPROBE_PAYLOAD_PACKETS_ROW_{index}_NOT_OBJECT"
                        )
                    legacy_packet_count += 1
                    _update_row_identity_hash(legacy_packet_hash, entry, PACKET_PRESENTATION_ALIASES)
                    if not has_merged:
                        _record_row_tick(legacy_packet_pts, entry, PACKET_PRESENTATION_ALIASES)
            elif key == "packets_and_frames":
                if reader.peek() != "[":
                    reader.skip_value()
                    raise FfprobePayloadShapeError(
                        "FFPROBE_PAYLOAD_PACKETS_AND_FRAMES_NOT_ARRAY"
                    )
                has_merged = True
                merged_row_count = 0
                merged_frame_count = 0
                merged_frame_hash = hashlib.sha256()
                merged_frame_pts = {}
                merged_packet_count = 0
                merged_packet_hash = hashlib.sha256()
                merged_packet_pts = {}
                for index, entry in enumerate(reader.iter_array_values()):
                    if not isinstance(entry, Mapping):
                        raise FfprobePayloadShapeError(
                            f"FFPROBE_PAYLOAD_MERGED_ROW_{index}_NOT_OBJECT"
                        )
                    merged_row_count += 1
                    kind = entry.get("type")
                    if kind == "frame":
                        merged_frame_count += 1
                        _update_row_identity_hash(
                            merged_frame_hash, entry, FRAME_PRESENTATION_ALIASES
                        )
                        if not has_legacy_frames:
                            _record_row_tick(
                                merged_frame_pts, entry, FRAME_PRESENTATION_ALIASES
                            )
                    elif kind == "packet":
                        merged_packet_count += 1
                        _update_row_identity_hash(
                            merged_packet_hash, entry, PACKET_PRESENTATION_ALIASES
                        )
                        if not has_legacy_packets:
                            _record_row_tick(
                                merged_packet_pts, entry, PACKET_PRESENTATION_ALIASES
                            )
                    else:
                        raise FfprobePayloadShapeError(
                            f"FFPROBE_PAYLOAD_MERGED_ROW_{index}_KIND_UNPROVEN"
                        )
            else:
                reader.skip_value()

            sep = reader.peek()
            if sep == ",":
                reader.consume_char(",")
            elif sep == "}":
                break
            else:
                raise json.JSONDecodeError("Expected ',' or '}'", reader._buf, reader._pos)

    reader.consume_char("}")
    reader.assert_eof()

    if has_merged:
        if has_legacy_frames and (
            legacy_frame_count != merged_frame_count
            or legacy_frame_hash.digest() != merged_frame_hash.digest()
        ):
            raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT")
        if has_legacy_packets and (
            legacy_packet_count != merged_packet_count
            or legacy_packet_hash.digest() != merged_packet_hash.digest()
        ):
            raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_PACKETS_LAYOUT_CONFLICT")

    raw_frame_pts = legacy_frame_pts if has_legacy_frames else merged_frame_pts
    raw_packet_pts = legacy_packet_pts if has_legacy_packets else merged_packet_pts

    sorted_frame_pts = {k: tuple(sorted(v)) for k, v in sorted(raw_frame_pts.items())}
    sorted_packet_pts = {k: tuple(sorted(v)) for k, v in sorted(raw_packet_pts.items())}

    if has_merged and merged_row_count > 0:
        metadata["packets_and_frames"] = {"row_count": merged_row_count}

    return ParsedRawProbe(
        streams=streams,
        has_streams=has_streams,
        format_info=format_info,
        has_format=has_format,
        frame_pts_by_stream=sorted_frame_pts,
        packet_pts_by_stream=sorted_packet_pts,
        metadata=metadata,
        has_legacy_rows=has_legacy_frames or has_legacy_packets,
        has_merged_rows=has_merged,
        merged_row_count=merged_row_count,
    )


def stream_parse_raw_probe(path: str | os.PathLike[str]) -> ParsedRawProbe:
    """Stream-parse a staged FFprobe JSON file without loading row dicts into RAM."""
    with Path(path).open("r", encoding="utf-8", errors="strict") as handle:
        return _stream_parse_probe_stream(handle)


def build_compact_pts_index(
    *,
    raw_probe_sha256: str,
    raw_probe_byte_count: int,
    parsed: ParsedRawProbe,
) -> dict[str, Any]:
    """Build the versioned, canonical compact PTS index document."""
    if not isinstance(raw_probe_sha256, str) or not _SHA256_RE.fullmatch(raw_probe_sha256):
        raise ProbeEvidenceInvalid("RAW_PROBE_SHA256_INVALID")
    if not _is_plain_int(raw_probe_byte_count) or raw_probe_byte_count < 0:
        raise ProbeEvidenceInvalid("RAW_PROBE_BYTE_COUNT_INVALID")
    index: dict[str, Any] = {
        "schema": PROBE_PTS_INDEX_SCHEMA,
        "raw_probe_sha256": raw_probe_sha256,
        "raw_probe_byte_count": raw_probe_byte_count,
        "streams": parsed.streams,
        "frame_pts_by_stream": {
            str(stream_idx): list(ticks)
            for stream_idx, ticks in sorted(parsed.frame_pts_by_stream.items())
        },
        "packet_pts_by_stream": {
            str(stream_idx): list(ticks)
            for stream_idx, ticks in sorted(parsed.packet_pts_by_stream.items())
        },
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


def _validate_pts_by_stream_map(raw: Any, label: str) -> dict[int, tuple[int, ...]]:
    if not isinstance(raw, Mapping):
        raise ProbeEvidenceInvalid(f"{label}_NOT_MAPPING")
    result: dict[int, tuple[int, ...]] = {}
    for raw_key, raw_ticks in raw.items():
        if not isinstance(raw_key, str) or not _SIGNED_INT_RE.fullmatch(raw_key):
            raise ProbeEvidenceInvalid(f"{label}_STREAM_KEY_INVALID")
        stream_idx = int(raw_key)
        if stream_idx in result:
            raise ProbeEvidenceInvalid(f"{label}_DUPLICATE_STREAM_KEY")
        if not isinstance(raw_ticks, list):
            raise ProbeEvidenceInvalid(f"{label}_TICKS_NOT_LIST")
        ticks: list[int] = []
        prev: int | None = None
        for item in raw_ticks:
            if not _is_plain_int(item):
                raise ProbeEvidenceInvalid(f"{label}_TICK_NOT_INT")
            if prev is not None and item < prev:
                raise ProbeEvidenceInvalid(f"{label}_TICKS_NOT_ORDERED")
            ticks.append(item)
            prev = item
        result[stream_idx] = tuple(ticks)
    return result


def is_compact_pts_index(payload: Any) -> bool:
    return isinstance(payload, Mapping) and payload.get("schema") == PROBE_PTS_INDEX_SCHEMA


def validate_compact_pts_index(payload: Mapping[str, Any]) -> tuple[
    dict[int, tuple[int, ...]],
    dict[int, tuple[int, ...]],
    str,
    int,
]:
    """Validate a ``vip_fvs.probe_pts_index.v1`` mapping and return typed tables."""
    if not isinstance(payload, Mapping):
        raise ProbeEvidenceInvalid("PTS_INDEX_NOT_MAPPING")
    schema = payload.get("schema")
    if schema != PROBE_PTS_INDEX_SCHEMA:
        raise ProbeEvidenceInvalid(f"UNSUPPORTED_PTS_INDEX_SCHEMA:{schema}")
    forbidden_legacy = {"frames", "packets", "packets_and_frames"}
    if forbidden_legacy.intersection(payload):
        raise ProbeEvidenceInvalid("PTS_INDEX_CONTAINS_LEGACY_ROWS")
    raw_sha = payload.get("raw_probe_sha256")
    if not isinstance(raw_sha, str) or not _SHA256_RE.fullmatch(raw_sha):
        raise ProbeEvidenceInvalid("PTS_INDEX_RAW_SHA256_INVALID")
    raw_bytes = payload.get("raw_probe_byte_count")
    if not _is_plain_int(raw_bytes) or raw_bytes < 0:
        raise ProbeEvidenceInvalid("PTS_INDEX_RAW_BYTE_COUNT_INVALID")
    streams = payload.get("streams")
    if not isinstance(streams, list) or any(not isinstance(item, Mapping) for item in streams):
        raise ProbeEvidenceInvalid("PTS_INDEX_STREAMS_INVALID")
    if "format" in payload and not isinstance(payload["format"], Mapping):
        raise ProbeEvidenceInvalid("PTS_INDEX_FORMAT_INVALID")
    if "frame_pts_by_stream" not in payload or "packet_pts_by_stream" not in payload:
        raise ProbeEvidenceInvalid("PTS_INDEX_TABLES_MISSING")
    frame_map = _validate_pts_by_stream_map(payload["frame_pts_by_stream"], "FRAME_PTS_BY_STREAM")
    packet_map = _validate_pts_by_stream_map(payload["packet_pts_by_stream"], "PACKET_PTS_BY_STREAM")
    return frame_map, packet_map, raw_sha, raw_bytes


def load_verified_probe_evidence(
    path: str | os.PathLike[str],
    *,
    expected_digest: str,
) -> LoadedProbeEvidence:
    """Verify SHA-256 in 1 MiB chunks and load either a compact PTS index or legacy probe JSON."""
    target = Path(path)
    byte_count, actual_digest = stream_file_sha256(target)
    if not isinstance(expected_digest, str) or actual_digest != expected_digest:
        raise ProbeEvidenceDigestMismatch("EVIDENCE_DIGEST_MISMATCH")

    try:
        parsed = stream_parse_raw_probe(target)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError, FfprobePayloadShapeError) as exc:
        raise ProbeEvidenceInvalid(str(exc)) from exc

    if "schema" in parsed.metadata:
        if parsed.has_legacy_rows or parsed.has_merged_rows or parsed.frame_pts_by_stream or parsed.packet_pts_by_stream:
            raise ProbeEvidenceInvalid("PTS_INDEX_CONTAINS_LEGACY_ROWS")
        frame_map, packet_map, raw_sha, raw_bytes = validate_compact_pts_index(parsed.metadata)
        return LoadedProbeEvidence(
            schema=PROBE_PTS_INDEX_SCHEMA,
            metadata=parsed.metadata,
            frame_pts_by_stream=frame_map,
            packet_pts_by_stream=packet_map,
            raw_probe_sha256=raw_sha,
            raw_probe_byte_count=raw_bytes,
            artifact_sha256=actual_digest,
            artifact_byte_count=byte_count,
        )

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


__all__ = [
    "LoadedProbeEvidence",
    "PROBE_PTS_INDEX_SCHEMA",
    "ParsedRawProbe",
    "ProbeEvidenceDigestMismatch",
    "ProbeEvidenceInvalid",
    "build_compact_pts_index",
    "canonical_pts_index_bytes",
    "is_compact_pts_index",
    "load_verified_probe_evidence",
    "stream_parse_raw_probe",
    "validate_compact_pts_index",
]
