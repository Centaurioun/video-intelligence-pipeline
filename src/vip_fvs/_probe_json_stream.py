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
from collections.abc import Iterator, Mapping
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

    def _advance_whitespace(self) -> bool:
        buf_len = len(self._buf)
        while self._pos < buf_len and self._buf[self._pos] in _WHITESPACE:
            self._pos += 1
        return self._pos < buf_len

    def _skip_ws(self) -> None:
        while not self._advance_whitespace():
            if not self._refill():
                return

    def peek_char(self) -> str:
        self._skip_ws()
        if self._pos >= len(self._buf):
            return ""
        return self._buf[self._pos]

    def consume_char(self, expected: str) -> None:
        if self.peek_char() != expected:
            raise json.JSONDecodeError(f"Expected '{expected}'", self._buf, self._pos)
        self._pos += 1

    def _try_raw_decode(self) -> tuple[bool, Any]:
        try:
            value, end = self._decoder.raw_decode(self._buf, self._pos)
        except json.JSONDecodeError:
            return False, None
        self._pos = end
        return True, value

    def decode_value(self) -> Any:
        self._skip_ws()
        while True:
            ok, value = self._try_raw_decode()
            if ok:
                return value
            if not self._refill():
                value, end = self._decoder.raw_decode(self._buf, self._pos)
                self._pos = end
                return value


def _as_pts_tick(value: Any) -> int | None:
    if type(value) is int:
        return value
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if stripped.lstrip("-").isdigit():
        return int(stripped)
    return None


def _stream_identity(value: Any) -> tuple[str, Any]:
    if isinstance(value, bool):
        return "other", repr(value)
    if isinstance(value, int):
        return "int", value
    if isinstance(value, str):
        text = value.strip()
        return ("int", int(text)) if text.lstrip("-").isdigit() else ("str", text)
    return "other", repr(value)


def _presentation_identity(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[str, Any]:
    for alias in aliases:
        tick = _as_pts_tick(row.get(alias))
        if tick is not None:
            return "int", tick
    return "absent", None


def _row_identity(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[Any, Any]:
    return _stream_identity(row.get("stream_index")), _presentation_identity(row, aliases)


def _collect_alias_ticks(
    row: Mapping[str, Any],
    aliases: tuple[str, ...],
    *,
    first_alias_only: bool,
) -> list[int]:
    ticks = [tick for name in aliases if (tick := _as_pts_tick(row.get(name))) is not None]
    return ticks[:1] if first_alias_only else ticks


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
    return _collect_alias_ticks(row, aliases, first_alias_only=first_alias_only)


def _has_more_delimited_items(reader: _ChunkedJsonReader, closing: str) -> bool:
    ch = reader.peek_char()
    if ch == ",":
        reader.consume_char(",")
        return True
    if ch == closing:
        return False
    raise json.JSONDecodeError(f"Expected ',' or '{closing}'", "", 0)


def _iter_json_array_items(
    reader: _ChunkedJsonReader, not_array_code: str,
) -> Iterator[tuple[int, Any]]:
    if reader.peek_char() != "[":
        raise FfprobePayloadShapeError(not_array_code)
    reader.consume_char("[")
    if reader.peek_char() == "]":
        reader.consume_char("]")
        return
    index = 0
    while True:
        yield index, reader.decode_value()
        index += 1
        if not _has_more_delimited_items(reader, "]"):
            reader.consume_char("]")
            return


def _assert_layout_agreement(
    legacy_ids: list[tuple[Any, Any]] | None,
    merged_ids: list[tuple[Any, Any]] | None,
    error_code: str,
) -> None:
    if legacy_ids is None or merged_ids is None:
        return
    if legacy_ids != merged_ids:
        raise FfprobePayloadShapeError(error_code)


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

    def _record_row(
        self,
        entry: Mapping[str, Any],
        ids: list[tuple[Any, Any]],
        ticks: list[int],
        aliases: tuple[str, ...],
        *,
        first_alias_only: bool,
    ) -> None:
        ids.append(_row_identity(entry, aliases))
        ticks.extend(
            _extract_row_ticks(entry, self._selected, aliases, first_alias_only=first_alias_only),
        )

    def consume_legacy(self, reader: _ChunkedJsonReader, key: str) -> None:
        is_frame = key == _LEGACY_FRAME_KEY
        aliases = FRAME_PRESENTATION_ALIASES if is_frame else PACKET_PRESENTATION_ALIASES
        first_only = self._first_frame_alias_only if is_frame else True
        ticks = self._legacy_frame_ticks if is_frame else self._legacy_packet_ticks
        ids: list[tuple[Any, Any]] = []
        upper = key.upper()
        for idx, entry in _iter_json_array_items(reader, f"FFPROBE_PAYLOAD_{upper}_NOT_ARRAY"):
            if not isinstance(entry, Mapping):
                raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_{upper}_ROW_{idx}_NOT_OBJECT")
            self._record_row(entry, ids, ticks, aliases, first_alias_only=first_only)
        if is_frame:
            self._legacy_frame_ids = ids
        else:
            self._legacy_packet_ids = ids

    def _consume_merged_row(
        self,
        idx: int,
        entry: Any,
        frame_ids: list[tuple[Any, Any]],
        packet_ids: list[tuple[Any, Any]],
    ) -> None:
        if not isinstance(entry, Mapping):
            raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_MERGED_ROW_{idx}_NOT_OBJECT")
        kind = entry.get("type")
        if kind == "frame":
            self._record_row(
                entry, frame_ids, self._merged_frame_ticks,
                FRAME_PRESENTATION_ALIASES, first_alias_only=self._first_frame_alias_only,
            )
            return
        if kind == "packet":
            self._record_row(
                entry, packet_ids, self._merged_packet_ticks,
                PACKET_PRESENTATION_ALIASES, first_alias_only=True,
            )
            return
        raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_MERGED_ROW_{idx}_KIND_UNPROVEN")

    def consume_merged(self, reader: _ChunkedJsonReader) -> None:
        frame_ids: list[tuple[Any, Any]] = []
        packet_ids: list[tuple[Any, Any]] = []
        items = _iter_json_array_items(reader, "FFPROBE_PAYLOAD_PACKETS_AND_FRAMES_NOT_ARRAY")
        for idx, entry in items:
            self._consume_merged_row(idx, entry, frame_ids, packet_ids)
        self._merged_frame_ids = frame_ids
        self._merged_packet_ids = packet_ids

    def finalize(self) -> tuple[int, ...]:
        _assert_layout_agreement(
            self._legacy_frame_ids, self._merged_frame_ids, "FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT",
        )
        _assert_layout_agreement(
            self._legacy_packet_ids, self._merged_packet_ids,
            "FFPROBE_PAYLOAD_PACKETS_LAYOUT_CONFLICT",
        )
        frames = (
            self._merged_frame_ticks
            if self._merged_frame_ids is not None
            else self._legacy_frame_ticks
        )
        packets = (
            self._merged_packet_ticks
            if self._merged_packet_ids is not None
            else self._legacy_packet_ticks
        )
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


def _consume_object_opening(reader: _ChunkedJsonReader) -> None:
    if reader.peek_char() == "{":
        reader.consume_char("{")
        return
    # Distinguish invalid JSON syntax from a valid non-object JSON value.
    value = reader.decode_value()
    if not isinstance(value, Mapping):
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_NOT_OBJECT")


def _consume_object_entry(reader: _ChunkedJsonReader, collector: _StreamPtsCollector) -> None:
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


def _consume_top_level_object(reader: _ChunkedJsonReader, collector: _StreamPtsCollector) -> None:
    _consume_object_opening(reader)
    if reader.peek_char() == "}":
        reader.consume_char("}")
        return
    while True:
        _consume_object_entry(reader, collector)
        if not _has_more_delimited_items(reader, "}"):
            reader.consume_char("}")
            return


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
        _consume_top_level_object(reader, collector)
        if reader.peek_char() != "":
            raise json.JSONDecodeError("Extra data", "", 0)
    return collector.finalize()
