"""Streaming JSON canonicalization and selected-stream PTS extraction.

Avoids holding full raw/canonical FFprobe JSON byte buffers or full parsed
frame/packet object graphs in RAM when sealing probes or verifying preview
PTS evidence.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ._probe_custody_io import ProbeCustodyError, reject_symlink_ancestors
from .ffprobe_frame_rows import (
    FRAME_PRESENTATION_ALIASES,
    PACKET_PRESENTATION_ALIASES,
    FfprobePayloadShapeError,
)

_JSON_CHUNK_SIZE = 64 * 1024
_WHITESPACE = frozenset(" \t\r\n")
_LEGACY_FRAME_KEY = "frames"
_LEGACY_PACKET_KEY = "packets"
_MERGED_KEY = "packets_and_frames"


def write_canonical_json_and_digest(payload: Mapping[str, Any], dest_fd: int) -> str:
    """Stream canonical UTF-8 JSON to ``dest_fd``, fsync, and return its SHA-256."""
    encoder = json.JSONEncoder(
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    digest = hashlib.sha256()
    with os.fdopen(dest_fd, "wb", closefd=False) as stream:
        for chunk in encoder.iterencode(payload):
            encoded = chunk.encode("utf-8")
            digest.update(encoded)
            stream.write(encoded)
        newline = b"\n"
        digest.update(newline)
        stream.write(newline)
        stream.flush()
        os.fsync(dest_fd)
    return digest.hexdigest()


class _ChunkedJsonReader:
    """Incrementally decode JSON values from a text stream using fixed-size chunks."""

    def __init__(self, stream: Any) -> None:
        self._stream = stream
        self._decoder = json.JSONDecoder()
        self._buf = ""
        self._pos = 0
        self._eof = False

    def _refill(self) -> bool:
        if self._eof:
            return False
        if self._pos > 0:
            self._buf = self._buf[self._pos :]
            self._pos = 0
        chunk = self._stream.read(_JSON_CHUNK_SIZE)
        if not chunk:
            self._eof = True
            return False
        self._buf += chunk
        return True

    def _skip_ws(self) -> None:
        while True:
            buf_len = len(self._buf)
            while self._pos < buf_len and self._buf[self._pos] in _WHITESPACE:
                self._pos += 1
            if self._pos < buf_len:
                return
            if not self._refill():
                return

    def peek_char(self) -> str:
        self._skip_ws()
        if self._pos >= len(self._buf):
            return ""
        return self._buf[self._pos]

    def consume_char(self, expected: str) -> None:
        ch = self.peek_char()
        if ch != expected:
            raise json.JSONDecodeError(f"Expected '{expected}'", self._buf, self._pos)
        self._pos += 1

    def decode_value(self) -> Any:
        self._skip_ws()
        while True:
            try:
                value, end = self._decoder.raw_decode(self._buf, self._pos)
                self._pos = end
                return value
            except json.JSONDecodeError:
                if not self._refill():
                    raise


def _as_pts_tick(value: Any) -> int | None:
    if type(value) is int:
        return value
    if isinstance(value, str) and value.strip().lstrip("-").isdigit():
        return int(value.strip())
    return None


def _stream_identity(value: Any) -> tuple[str, Any]:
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


def _presentation_identity(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[str, Any]:
    for alias in aliases:
        tick = _as_pts_tick(row.get(alias))
        if tick is not None:
            return "int", tick
    return "absent", None


def _row_identity(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[Any, Any]:
    return _stream_identity(row.get("stream_index")), _presentation_identity(row, aliases)


def _extract_row_ticks(
    row: Mapping[str, Any],
    selected_stream_index: int,
    aliases: tuple[str, ...],
    *,
    first_alias_only: bool,
) -> list[int]:
    stream_idx = row.get("stream_index")
    if stream_idx is None or int(stream_idx) != selected_stream_index:
        return []
    found: list[int] = []
    for field_name in aliases:
        tick = _as_pts_tick(row.get(field_name))
        if tick is not None:
            found.append(tick)
            if first_alias_only:
                break
    return found


def _iter_json_array_items(reader: _ChunkedJsonReader, not_array_code: str):
    if reader.peek_char() != "[":
        raise FfprobePayloadShapeError(not_array_code)
    reader.consume_char("[")
    if reader.peek_char() == "]":
        reader.consume_char("]")
        return
    index = 0
    while True:
        item = reader.decode_value()
        yield index, item
        index += 1
        ch = reader.peek_char()
        if ch == ",":
            reader.consume_char(",")
            continue
        if ch == "]":
            reader.consume_char("]")
            return
        raise json.JSONDecodeError("Expected ',' or ']'", "", 0)


class _StreamPtsCollector:
    """Collect selected-stream PTS ticks while checking legacy/merged layout agreement."""

    def __init__(self, selected_stream_index: int, *, first_frame_alias_only: bool) -> None:
        self._selected = selected_stream_index
        self._first_frame_alias_only = first_frame_alias_only
        self._legacy_frame_ids: list[tuple[Any, Any]] | None = None
        self._legacy_packet_ids: list[tuple[Any, Any]] | None = None
        self._merged_frame_ids: list[tuple[Any, Any]] | None = None
        self._merged_packet_ids: list[tuple[Any, Any]] | None = None
        self._legacy_frame_ticks: list[int] = []
        self._legacy_packet_ticks: list[int] = []
        self._merged_frame_ticks: list[int] = []
        self._merged_packet_ticks: list[int] = []

    def consume_legacy(self, reader: _ChunkedJsonReader, key: str) -> None:
        is_frame = key == _LEGACY_FRAME_KEY
        aliases = FRAME_PRESENTATION_ALIASES if is_frame else PACKET_PRESENTATION_ALIASES
        first_only = self._first_frame_alias_only if is_frame else True
        ids: list[tuple[Any, Any]] = []
        ticks = self._legacy_frame_ticks if is_frame else self._legacy_packet_ticks
        for idx, entry in _iter_json_array_items(reader, f"FFPROBE_PAYLOAD_{key.upper()}_NOT_ARRAY"):
            if not isinstance(entry, Mapping):
                raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_{key.upper()}_ROW_{idx}_NOT_OBJECT")
            ids.append(_row_identity(entry, aliases))
            ticks.extend(_extract_row_ticks(entry, self._selected, aliases, first_alias_only=first_only))
        if is_frame:
            self._legacy_frame_ids = ids
        else:
            self._legacy_packet_ids = ids

    def consume_merged(self, reader: _ChunkedJsonReader) -> None:
        frame_ids: list[tuple[Any, Any]] = []
        packet_ids: list[tuple[Any, Any]] = []
        for idx, entry in _iter_json_array_items(reader, "FFPROBE_PAYLOAD_PACKETS_AND_FRAMES_NOT_ARRAY"):
            if not isinstance(entry, Mapping):
                raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_MERGED_ROW_{idx}_NOT_OBJECT")
            kind = entry.get("type")
            if kind == "frame":
                frame_ids.append(_row_identity(entry, FRAME_PRESENTATION_ALIASES))
                self._merged_frame_ticks.extend(
                    _extract_row_ticks(
                        entry, self._selected, FRAME_PRESENTATION_ALIASES,
                        first_alias_only=self._first_frame_alias_only,
                    ),
                )
            elif kind == "packet":
                packet_ids.append(_row_identity(entry, PACKET_PRESENTATION_ALIASES))
                self._merged_packet_ticks.extend(
                    _extract_row_ticks(entry, self._selected, PACKET_PRESENTATION_ALIASES, first_alias_only=True),
                )
            else:
                raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_MERGED_ROW_{idx}_KIND_UNPROVEN")
        self._merged_frame_ids = frame_ids
        self._merged_packet_ids = packet_ids

    def finalize(self) -> tuple[int, ...]:
        if (
            self._merged_frame_ids is not None
            and self._legacy_frame_ids is not None
            and self._legacy_frame_ids != self._merged_frame_ids
        ):
            raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT")
        if (
            self._merged_packet_ids is not None
            and self._legacy_packet_ids is not None
            and self._legacy_packet_ids != self._merged_packet_ids
        ):
            raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_PACKETS_LAYOUT_CONFLICT")
        frames = self._merged_frame_ticks if self._merged_frame_ids is not None else self._legacy_frame_ticks
        packets = self._merged_packet_ticks if self._merged_packet_ids is not None else self._legacy_packet_ticks
        return tuple(sorted(frames + packets))


def _open_regular_text_nofollow(path: Path) -> Any:
    reject_symlink_ancestors(path, reason="SOURCE_PTS_EVIDENCE_INVALID")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(os.fspath(path), flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ProbeCustodyError("SOURCE_PTS_EVIDENCE_INVALID", f"not a regular file: {path}")
        return os.fdopen(fd, "r", encoding="utf-8")
    except BaseException:
        os.close(fd)
        raise


def extract_selected_stream_pts_streaming(
    evidence_path: Path,
    selected_stream_index: int,
    *,
    first_frame_alias_only: bool,
) -> tuple[int, ...]:
    """Stream-parse an FFprobe JSON artifact and return sorted selected-stream PTS ticks."""
    collector = _StreamPtsCollector(
        selected_stream_index, first_frame_alias_only=first_frame_alias_only,
    )
    with _open_regular_text_nofollow(evidence_path) as stream:
        reader = _ChunkedJsonReader(stream)
        if reader.peek_char() != "{":
            # Distinguish invalid JSON syntax from a valid non-object JSON value.
            value = reader.decode_value()
            if not isinstance(value, Mapping):
                raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_NOT_OBJECT")
        reader.consume_char("{")
        if reader.peek_char() != "}":
            while True:
                key = reader.decode_value()
                if not isinstance(key, str):
                    raise json.JSONDecodeError("Expected object key string", "", 0)
                reader.consume_char(":")
                if key in (_LEGACY_FRAME_KEY, _LEGACY_PACKET_KEY):
                    collector.consume_legacy(reader, key)
                elif key == _MERGED_KEY:
                    collector.consume_merged(reader)
                else:
                    reader.decode_value()
                ch = reader.peek_char()
                if ch == ",":
                    reader.consume_char(",")
                    continue
                if ch == "}":
                    break
                raise json.JSONDecodeError("Expected ',' or '}'", "", 0)
        reader.consume_char("}")
        if reader.peek_char() != "":
            raise json.JSONDecodeError("Extra data", "", 0)
    return collector.finalize()
