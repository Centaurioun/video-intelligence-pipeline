"""Bounded-memory incremental UTF-8 JSON reader and streaming FFprobe parser.

Reads staged ``probe-raw.json`` files in fixed 256 KiB text chunks and extracts
stream/format metadata plus per-stream integer presentation ticks without
retaining raw frame or packet row dicts in RAM.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .ffprobe_frame_rows import (
    FRAME_PRESENTATION_ALIASES,
    PACKET_PRESENTATION_ALIASES,
    FfprobePayloadShapeError,
)

_READ_CHUNK_CHARS = 256 * 1024  # 256 KiB text buffer chunk
_COMPACT_THRESHOLD_CHARS = 128 * 1024
_MAX_SINGLE_VALUE_CHARS = 16 * 1024 * 1024  # 16 MiB cap for any single JSON element
_WHITESPACE = " \t\r\n"
_SIGNED_INT_RE = re.compile(r"-?[0-9]+")

_METADATA_PASSTHROUGH_KEYS = frozenset({
    "schema",
    "raw_probe_sha256",
    "raw_probe_byte_count",
    "source_bytes_sha256",
    "stream_index",
    "media_timescale",
    "pts_ticks",
    "frame_pts_by_stream",
    "packet_pts_by_stream",
})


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
class _LegacyRowTableSpec:
    aliases: tuple[str, ...]
    not_array_code: str
    row_code_prefix: str


_FRAMES_TABLE_SPEC = _LegacyRowTableSpec(
    aliases=FRAME_PRESENTATION_ALIASES,
    not_array_code="FFPROBE_PAYLOAD_FRAMES_NOT_ARRAY",
    row_code_prefix="FFPROBE_PAYLOAD_FRAMES_ROW",
)
_PACKETS_TABLE_SPEC = _LegacyRowTableSpec(
    aliases=PACKET_PRESENTATION_ALIASES,
    not_array_code="FFPROBE_PAYLOAD_PACKETS_NOT_ARRAY",
    row_code_prefix="FFPROBE_PAYLOAD_PACKETS_ROW",
)


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"Non-standard JSON constant not permitted: {token}")


_STRICT_DECODER = json.JSONDecoder(parse_constant=_reject_json_constant)


def is_plain_int(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    return isinstance(value, int)


def parse_int_or_signed_str(value: Any) -> int | None:
    if is_plain_int(value):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    if _SIGNED_INT_RE.fullmatch(text):
        return int(text)
    return None


def _str_stream_identity_token(value: str) -> tuple[str, Any]:
    text = value.strip()
    if text.lstrip("-").isdigit():
        return "int", int(text)
    return "str", text


def _stream_identity_token(value: Any) -> tuple[str, Any]:
    if is_plain_int(value):
        return "int", value
    if isinstance(value, str):
        return _str_stream_identity_token(value)
    return "other", repr(value)


def _parse_identity_int(value: Any) -> int | None:
    if is_plain_int(value):
        return value
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if stripped.lstrip("-").isdigit():
        return int(stripped)
    return None


def _presentation_identity_token(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[str, Any]:
    for alias in aliases:
        parsed = _parse_identity_int(row.get(alias))
        if parsed is not None:
            return "int", parsed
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


def _record_row_tick(
    buckets: dict[int, list[int]],
    row: Mapping[str, Any],
    aliases: tuple[str, ...],
) -> None:
    stream_index = parse_int_or_signed_str(row.get("stream_index"))
    if stream_index is None:
        return
    for alias in aliases:
        tick = parse_int_or_signed_str(row.get(alias))
        if tick is not None:
            buckets.setdefault(stream_index, []).append(tick)
            return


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

    def _maybe_compact(self) -> None:
        if self._pos >= _COMPACT_THRESHOLD_CHARS:
            self._compact()

    def _read_more(self) -> bool:
        if self._eof:
            return False
        self._maybe_compact()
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

    def _advance_ws_in_buffer(self) -> bool:
        buf = self._buf
        pos = self._pos
        end = len(buf)
        while pos < end:
            if buf[pos] not in _WHITESPACE:
                self._pos = pos
                return True
            pos += 1
        self._buf = ""
        self._pos = 0
        return False

    def skip_ws(self) -> None:
        while not self._advance_ws_in_buffer():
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

    def consume_separator(self, closing: str) -> bool:
        sep = self.peek()
        if sep == ",":
            self._pos += 1
            return True
        if sep == closing:
            self._pos += 1
            return False
        raise json.JSONDecodeError(f"Expected ',' or {closing!r}", self._buf, self._pos)

    def read_string(self) -> str:
        if self.peek() != '"':
            raise json.JSONDecodeError("Expected JSON string", self._buf, self._pos)
        value, end = self._decode_next_value()
        if not isinstance(value, str):
            raise json.JSONDecodeError("Expected JSON string", self._buf, self._pos)
        self._pos = end
        self._maybe_compact()
        return value

    def _can_buffer_more(self) -> bool:
        if self._eof:
            return False
        if (len(self._buf) - self._pos) >= _MAX_SINGLE_VALUE_CHARS:
            return False
        return self._read_more()

    def _decode_next_value(self) -> tuple[Any, int]:
        while True:
            try:
                return _STRICT_DECODER.raw_decode(self._buf, self._pos)
            except json.JSONDecodeError:
                if not self._can_buffer_more():
                    raise

    def _needs_primitive_refill(self, self_delimited: bool, end: int) -> bool:
        if self_delimited:
            return False
        if end != len(self._buf):
            return False
        return self._read_more()

    def read_value(self) -> Any:
        """Read a single complete JSON value from the stream."""
        first = self.peek()
        if not first:
            raise json.JSONDecodeError("Unexpected EOF while reading JSON value", self._buf, self._pos)
        self_delimited = first in ('"', "{", "[")
        while True:
            value, end = self._decode_next_value()
            if self._needs_primitive_refill(self_delimited, end):
                continue
            self._pos = end
            self._maybe_compact()
            return value

    def _skip_object(self) -> None:
        self._pos += 1
        if self.peek() == "}":
            self._pos += 1
            return
        while True:
            self.read_string()
            self.consume_char(":")
            self.skip_value()
            if not self.consume_separator("}"):
                return

    def _skip_array(self) -> None:
        self._pos += 1
        if self.peek() == "]":
            self._pos += 1
            return
        while True:
            self.skip_value()
            if not self.consume_separator("]"):
                return

    def skip_value(self) -> None:
        """Skip one JSON value with strict syntax validation and bounded memory."""
        ch = self.peek()
        if not ch:
            raise json.JSONDecodeError("Unexpected EOF", self._buf, self._pos)
        if ch == "{":
            self._skip_object()
            return
        if ch == "[":
            self._skip_array()
            return
        self.read_value()

    def iter_array_values(self) -> Iterator[Any]:
        """Yield elements of a JSON array one by one without materializing the array."""
        self.consume_char("[")
        if self.peek() == "]":
            self._pos += 1
            return
        while True:
            yield self.read_value()
            if not self.consume_separator("]"):
                return

    def assert_eof(self) -> None:
        self.skip_ws()
        if self.peek() != "":
            raise json.JSONDecodeError("Extra trailing data after JSON root", self._buf, self._pos)


class _RowStreamAccumulator:
    """Tracks count, identity hash, and per-stream PTS ticks for one row table."""

    def __init__(self) -> None:
        self.seen = False
        self.collected_ticks = False
        self.count = 0
        self.digest = hashlib.sha256()
        self.pts_by_stream: dict[int, list[int]] = {}

    def reset(self, *, collect_ticks: bool = False) -> None:
        self.seen = True
        self.collected_ticks = collect_ticks
        self.count = 0
        self.digest = hashlib.sha256()
        self.pts_by_stream = {}

    def record(self, row: Mapping[str, Any], aliases: tuple[str, ...]) -> None:
        self.count += 1
        _update_row_identity_hash(self.digest, row, aliases)
        if self.collected_ticks:
            _record_row_tick(self.pts_by_stream, row, aliases)

    def matches_layout(self, other: _RowStreamAccumulator) -> bool:
        if self.count != other.count:
            return False
        return self.digest.digest() == other.digest.digest()


class _ProbeStreamAccumulator:
    """Mutable accumulator populated while streaming top-level FFprobe JSON keys."""

    def __init__(self) -> None:
        self.streams: list[Any] = []
        self.has_streams = False
        self.format_info: Any = None
        self.has_format = False
        self.metadata: dict[str, Any] = {}
        self.legacy_frames = _RowStreamAccumulator()
        self.legacy_packets = _RowStreamAccumulator()
        self.has_merged = False
        self.merged_row_count = 0
        self.merged_frames = _RowStreamAccumulator()
        self.merged_packets = _RowStreamAccumulator()


def _consume_legacy_rows(
    reader: _IncrementalJsonReader,
    stats: _RowStreamAccumulator,
    spec: _LegacyRowTableSpec,
    *,
    collect_ticks: bool,
) -> None:
    if reader.peek() != "[":
        reader.skip_value()
        raise FfprobePayloadShapeError(spec.not_array_code)
    stats.reset(collect_ticks=collect_ticks)
    for index, entry in enumerate(reader.iter_array_values()):
        if not isinstance(entry, Mapping):
            raise FfprobePayloadShapeError(f"{spec.row_code_prefix}_{index}_NOT_OBJECT")
        stats.record(entry, spec.aliases)


def _consume_merged_row(
    entry: Any,
    index: int,
    acc: _ProbeStreamAccumulator,
) -> None:
    if not isinstance(entry, Mapping):
        raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_MERGED_ROW_{index}_NOT_OBJECT")
    acc.merged_row_count += 1
    kind = entry.get("type")
    if kind == "frame":
        acc.merged_frames.record(entry, FRAME_PRESENTATION_ALIASES)
        return
    if kind == "packet":
        acc.merged_packets.record(entry, PACKET_PRESENTATION_ALIASES)
        return
    raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_MERGED_ROW_{index}_KIND_UNPROVEN")


def _consume_merged_rows(reader: _IncrementalJsonReader, acc: _ProbeStreamAccumulator) -> None:
    if reader.peek() != "[":
        reader.skip_value()
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_PACKETS_AND_FRAMES_NOT_ARRAY")
    acc.has_merged = True
    acc.merged_row_count = 0
    acc.merged_frames.reset(collect_ticks=not acc.legacy_frames.collected_ticks)
    acc.merged_packets.reset(collect_ticks=not acc.legacy_packets.collected_ticks)
    for index, entry in enumerate(reader.iter_array_values()):
        _consume_merged_row(entry, index, acc)


def _consume_row_table_field(
    reader: _IncrementalJsonReader,
    key: str,
    acc: _ProbeStreamAccumulator,
) -> bool:
    if key == "frames":
        _consume_legacy_rows(
            reader, acc.legacy_frames, _FRAMES_TABLE_SPEC, collect_ticks=not acc.merged_frames.collected_ticks,
        )
        return True
    if key == "packets":
        _consume_legacy_rows(
            reader, acc.legacy_packets, _PACKETS_TABLE_SPEC, collect_ticks=not acc.merged_packets.collected_ticks,
        )
        return True
    if key == "packets_and_frames":
        _consume_merged_rows(reader, acc)
        return True
    return False


def _consume_metadata_field(
    reader: _IncrementalJsonReader,
    key: str,
    acc: _ProbeStreamAccumulator,
) -> bool:
    if key == "streams":
        val = reader.read_value()
        acc.has_streams = True
        acc.streams = val
        acc.metadata["streams"] = val
        return True
    if key == "format":
        val = reader.read_value()
        acc.has_format = True
        acc.format_info = val
        acc.metadata["format"] = val
        return True
    if key in _METADATA_PASSTHROUGH_KEYS:
        acc.metadata[key] = reader.read_value()
        return True
    return False


def _consume_top_level_field(
    reader: _IncrementalJsonReader,
    key: str,
    acc: _ProbeStreamAccumulator,
) -> None:
    if _consume_metadata_field(reader, key, acc):
        return
    if _consume_row_table_field(reader, key, acc):
        return
    reader.skip_value()


def _assert_table_agreement(
    legacy: _RowStreamAccumulator,
    merged: _RowStreamAccumulator,
    error_code: str,
) -> None:
    if not legacy.seen:
        return
    if not legacy.matches_layout(merged):
        raise FfprobePayloadShapeError(error_code)


def _sorted_pts_table(
    legacy: _RowStreamAccumulator,
    merged: _RowStreamAccumulator,
) -> dict[int, tuple[int, ...]]:
    raw = legacy.pts_by_stream if legacy.collected_ticks else merged.pts_by_stream
    return {k: tuple(sorted(v)) for k, v in sorted(raw.items())}


def _has_legacy_rows(acc: _ProbeStreamAccumulator) -> bool:
    if acc.legacy_frames.seen:
        return True
    return acc.legacy_packets.seen


def _record_merged_summary(acc: _ProbeStreamAccumulator) -> None:
    if not acc.has_merged:
        return
    if acc.merged_row_count > 0:
        acc.metadata["packets_and_frames"] = {"row_count": acc.merged_row_count}


def _finalize_parsed_probe(acc: _ProbeStreamAccumulator) -> ParsedRawProbe:
    if acc.has_merged:
        _assert_table_agreement(acc.legacy_frames, acc.merged_frames, "FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT")
        _assert_table_agreement(acc.legacy_packets, acc.merged_packets, "FFPROBE_PAYLOAD_PACKETS_LAYOUT_CONFLICT")
    _record_merged_summary(acc)
    return ParsedRawProbe(
        streams=acc.streams,
        has_streams=acc.has_streams,
        format_info=acc.format_info,
        has_format=acc.has_format,
        frame_pts_by_stream=_sorted_pts_table(acc.legacy_frames, acc.merged_frames),
        packet_pts_by_stream=_sorted_pts_table(acc.legacy_packets, acc.merged_packets),
        metadata=acc.metadata,
        has_legacy_rows=_has_legacy_rows(acc),
        has_merged_rows=acc.has_merged,
        merged_row_count=acc.merged_row_count,
    )


def _consume_object_entries(reader: _IncrementalJsonReader, acc: _ProbeStreamAccumulator) -> None:
    if reader.peek() == "}":
        reader.consume_char("}")
        return
    while True:
        key = reader.read_string()
        reader.consume_char(":")
        _consume_top_level_field(reader, key, acc)
        if not reader.consume_separator("}"):
            return


def _stream_parse_probe_stream(stream: io.TextIOBase) -> ParsedRawProbe:
    reader = _IncrementalJsonReader(stream)
    first = reader.peek()
    if not first:
        raise json.JSONDecodeError("Empty JSON input", "", 0)
    if first != "{":
        reader.read_value()
        reader.assert_eof()
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_NOT_OBJECT")

    reader.consume_char("{")
    acc = _ProbeStreamAccumulator()
    _consume_object_entries(reader, acc)
    reader.assert_eof()
    return _finalize_parsed_probe(acc)


def stream_parse_raw_probe(path: str | os.PathLike[str]) -> ParsedRawProbe:
    """Stream-parse a staged FFprobe JSON file without loading row dicts into RAM."""
    with Path(path).open("r", encoding="utf-8", errors="strict") as handle:
        return _stream_parse_probe_stream(handle)
