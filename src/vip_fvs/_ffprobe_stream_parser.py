"""Incremental streaming JSON parser for FFprobe ``-of json`` output.

Extracts ``streams``, ``format``, and per-stream ordered integer PTS ticks from
``frames``, ``packets``, and FFprobe 9 ``packets_and_frames`` without ever
holding the full frame/packet dict arrays in Python memory.
"""
from __future__ import annotations

import codecs
import hashlib
import json
from collections.abc import Mapping
from typing import Any

from .ffprobe_frame_rows import (
    COMPACT_PTS_SCHEMA_VERSION,
    FRAME_PRESENTATION_ALIASES,
    PACKET_PRESENTATION_ALIASES,
    FfprobePayloadShapeError,
    _presentation_identity,
    _stream_identity,
)

_WHITESPACE = " \t\r\n"
_PRIMITIVE_CHARS = frozenset("0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.+-")
_STREAM_ARRAY_KEYS = frozenset({"frames", "packets", "packets_and_frames"})
_COMPACT_THRESHOLD = 32768

_STATE_START = "start"
_STATE_OBJ_KEY_OR_END = "obj_key_or_end"
_STATE_OBJ_KEY = "obj_key"
_STATE_OBJ_COLON = "obj_colon"
_STATE_OBJ_VALUE = "obj_value"
_STATE_ARRAY_ITEM_OR_END = "array_item_or_end"
_STATE_ARRAY_ITEM = "array_item"
_STATE_ARRAY_COMMA_OR_END = "array_comma_or_end"
_STATE_OBJ_COMMA_OR_END = "obj_comma_or_end"
_STATE_END = "end"


class FfprobeStreamParseError(ValueError):
    """Malformed or truncated JSON encountered while streaming FFprobe output."""


class _RowStreamAccumulator:
    """Bounded-memory accumulator for per-stream PTS ticks and conflict hashing."""

    def __init__(self) -> None:
        self.count = 0
        self._digest = hashlib.sha256()
        self.ticks_by_stream: dict[str, list[int]] = {}

    def record(self, row: Mapping[str, Any], aliases: tuple[str, ...]) -> None:
        stream_id = _stream_identity(row.get("stream_index"))
        pres_id = _presentation_identity(row, aliases)
        token = f"{stream_id[0]}:{stream_id[1]}|{pres_id[0]}:{pres_id[1]}\n"
        self._digest.update(token.encode("utf-8"))
        self.count += 1
        if stream_id[0] == "int" and pres_id[0] == "int":
            self.ticks_by_stream.setdefault(str(stream_id[1]), []).append(pres_id[1])

    def agrees_with(self, other: _RowStreamAccumulator) -> bool:
        return self.count == other.count and self._digest.digest() == other._digest.digest()


def _skip_ws(buf: str, pos: int) -> int:
    length = len(buf)
    while pos < length and buf[pos] in _WHITESPACE:
        pos += 1
    return pos


def _scan_json_string_end(buf: str, pos: int) -> int:
    """Return index of closing quote starting at opening quote ``pos``, or -1 if incomplete."""
    idx = pos + 1
    length = len(buf)
    while idx < length:
        ch = buf[idx]
        if ch == "\\":
            idx += 2
            continue
        if ch == '"':
            return idx
        idx += 1
    return -1


def _string_is_incomplete(buf: str, pos: int) -> bool:
    return _scan_json_string_end(buf, pos) < 0


def _container_is_incomplete(buf: str, pos: int) -> bool:
    depth = 0
    idx = pos
    length = len(buf)
    while idx < length:
        ch = buf[idx]
        if ch == '"':
            end = _scan_json_string_end(buf, idx)
            if end < 0:
                return True
            idx = end + 1
            continue
        depth += 1 if ch in "{[" else (-1 if ch in "}]" else 0)
        if depth == 0:
            return False
        idx += 1
    return True


def _primitive_is_incomplete(buf: str, pos: int) -> bool:
    idx = pos
    length = len(buf)
    while idx < length and buf[idx] in _PRIMITIVE_CHARS:
        idx += 1
    return idx >= length


def _value_is_incomplete(buf: str, pos: int) -> bool:
    if pos >= len(buf):
        return True
    ch = buf[pos]
    if ch == '"':
        return _string_is_incomplete(buf, pos)
    if ch in "{[":
        return _container_is_incomplete(buf, pos)
    return _primitive_is_incomplete(buf, pos)


def _needs_more_primitive_bytes(buf: str, pos: int, next_pos: int) -> bool:
    return next_pos == len(buf) and buf[pos] not in '{["'


def _decode_one(
    decoder: json.JSONDecoder, buf: str, pos: int, eof: bool,
) -> tuple[Any, int] | None:
    try:
        value, next_pos = decoder.raw_decode(buf, pos)
    except json.JSONDecodeError as exc:
        if not eof and _value_is_incomplete(buf, pos):
            return None
        raise FfprobeStreamParseError(str(exc)) from exc
    if not eof and _needs_more_primitive_bytes(buf, pos, next_pos):
        return None
    return value, next_pos


class FfprobeStreamParser:
    """Streaming parser that extracts a compact ``v2_compact_pts`` projection."""

    def __init__(self) -> None:
        self._utf8 = codecs.getincrementaldecoder("utf-8")(errors="strict")
        self._decoder = json.JSONDecoder()
        self._buf = ""
        self._pos = 0
        self._state = _STATE_START
        self._current_key = ""
        self._row_index = 0
        self._has_streams = False
        self._streams: Any = None
        self._has_format = False
        self._format: Any = None
        self._legacy_frames: _RowStreamAccumulator | None = None
        self._legacy_packets: _RowStreamAccumulator | None = None
        self._merged_frames: _RowStreamAccumulator | None = None
        self._merged_packets: _RowStreamAccumulator | None = None

    def feed(self, chunk: bytes) -> None:
        """Feed one raw UTF-8 byte chunk from FFprobe stdout."""
        if not chunk:
            return
        try:
            text = self._utf8.decode(chunk, final=False)
        except UnicodeDecodeError as exc:
            raise FfprobeStreamParseError(str(exc)) from exc
        if text:
            self._buf += text
            self._drain(eof=False)

    def finish(self) -> dict[str, Any]:
        """Finalize stream decoding, validate layout agreement, and return compact payload."""
        try:
            tail = self._utf8.decode(b"", final=True)
        except UnicodeDecodeError as exc:
            raise FfprobeStreamParseError(str(exc)) from exc
        if tail:
            self._buf += tail
        self._drain(eof=True)
        if self._state != _STATE_END:
            raise FfprobeStreamParseError("truncated FFprobe JSON stream")
        return self._build_compact_payload()

    def _compact_buffer(self) -> None:
        if self._pos >= _COMPACT_THRESHOLD:
            self._buf = self._buf[self._pos:]
            self._pos = 0

    def _drain(self, *, eof: bool) -> None:
        handlers = {
            _STATE_START: self._step_start,
            _STATE_OBJ_KEY_OR_END: self._step_obj_key_or_end,
            _STATE_OBJ_KEY: self._step_obj_key,
            _STATE_OBJ_COLON: self._step_obj_colon,
            _STATE_OBJ_VALUE: self._step_obj_value,
            _STATE_ARRAY_ITEM_OR_END: self._step_array_item_or_end,
            _STATE_ARRAY_ITEM: self._step_array_item,
            _STATE_ARRAY_COMMA_OR_END: self._step_array_comma_or_end,
            _STATE_OBJ_COMMA_OR_END: self._step_obj_comma_or_end,
            _STATE_END: self._step_end,
        }
        while True:
            self._pos = _skip_ws(self._buf, self._pos)
            if self._pos >= len(self._buf):
                self._buf = ""
                self._pos = 0
                return
            if not handlers[self._state](eof):
                self._compact_buffer()
                return
            self._compact_buffer()

    def _step_start(self, _eof: bool) -> bool:
        if self._buf[self._pos] != "{":
            raise FfprobeStreamParseError("expected top-level JSON object")
        self._pos += 1
        self._state = _STATE_OBJ_KEY_OR_END
        return True

    def _step_obj_key_or_end(self, eof: bool) -> bool:
        if self._buf[self._pos] == "}":
            self._pos += 1
            self._state = _STATE_END
            return True
        return self._step_obj_key(eof)

    def _step_obj_key(self, eof: bool) -> bool:
        if self._buf[self._pos] != '"':
            raise FfprobeStreamParseError("expected JSON object key string")
        decoded = _decode_one(self._decoder, self._buf, self._pos, eof)
        if decoded is None:
            return False
        self._current_key, self._pos = decoded
        self._state = _STATE_OBJ_COLON
        return True

    def _step_obj_colon(self, _eof: bool) -> bool:
        if self._buf[self._pos] != ":":
            raise FfprobeStreamParseError("expected ':' after object key")
        self._pos += 1
        self._state = _STATE_OBJ_VALUE
        return True

    def _begin_stream_array(self) -> None:
        self._row_index = 0
        if self._current_key == "frames":
            self._legacy_frames = _RowStreamAccumulator()
        elif self._current_key == "packets":
            self._legacy_packets = _RowStreamAccumulator()
        else:
            self._merged_frames = _RowStreamAccumulator()
            self._merged_packets = _RowStreamAccumulator()
        self._pos += 1
        self._state = _STATE_ARRAY_ITEM_OR_END

    def _step_obj_value(self, eof: bool) -> bool:
        if self._current_key in _STREAM_ARRAY_KEYS:
            if self._buf[self._pos] != "[":
                raise FfprobePayloadShapeError(
                    f"FFPROBE_PAYLOAD_{self._current_key.upper()}_NOT_ARRAY"
                )
            self._begin_stream_array()
            return True
        decoded = _decode_one(self._decoder, self._buf, self._pos, eof)
        if decoded is None:
            return False
        value, self._pos = decoded
        self._store_top_level(self._current_key, value)
        self._state = _STATE_OBJ_COMMA_OR_END
        return True

    def _store_top_level(self, key: str, value: Any) -> None:
        if key == "streams":
            self._has_streams = True
            self._streams = value
        elif key == "format":
            self._has_format = True
            self._format = value

    def _step_array_item_or_end(self, eof: bool) -> bool:
        if self._buf[self._pos] == "]":
            self._pos += 1
            self._state = _STATE_OBJ_COMMA_OR_END
            return True
        return self._step_array_item(eof)

    def _step_array_item(self, eof: bool) -> bool:
        decoded = _decode_one(self._decoder, self._buf, self._pos, eof)
        if decoded is None:
            return False
        item, self._pos = decoded
        self._consume_row(item)
        self._row_index += 1
        self._state = _STATE_ARRAY_COMMA_OR_END
        return True

    def _consume_merged_row(self, item: Mapping[str, Any]) -> None:
        kind = item.get("type")
        if kind == "frame":
            assert self._merged_frames is not None
            self._merged_frames.record(item, FRAME_PRESENTATION_ALIASES)
        elif kind == "packet":
            assert self._merged_packets is not None
            self._merged_packets.record(item, PACKET_PRESENTATION_ALIASES)
        else:
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_MERGED_ROW_{self._row_index}_KIND_UNPROVEN"
            )

    def _consume_row(self, item: Any) -> None:
        if not isinstance(item, Mapping):
            label = "MERGED" if self._current_key == "packets_and_frames" else self._current_key.upper()
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_{label}_ROW_{self._row_index}_NOT_OBJECT"
            )
        if self._current_key == "frames":
            assert self._legacy_frames is not None
            self._legacy_frames.record(item, FRAME_PRESENTATION_ALIASES)
        elif self._current_key == "packets":
            assert self._legacy_packets is not None
            self._legacy_packets.record(item, PACKET_PRESENTATION_ALIASES)
        else:
            self._consume_merged_row(item)

    def _step_array_comma_or_end(self, _eof: bool) -> bool:
        ch = self._buf[self._pos]
        if ch == ",":
            self._pos += 1
            self._state = _STATE_ARRAY_ITEM
            return True
        if ch == "]":
            self._pos += 1
            self._state = _STATE_OBJ_COMMA_OR_END
            return True
        raise FfprobeStreamParseError("expected ',' or ']' in array")

    def _step_obj_comma_or_end(self, _eof: bool) -> bool:
        ch = self._buf[self._pos]
        if ch == ",":
            self._pos += 1
            self._state = _STATE_OBJ_KEY
            return True
        if ch == "}":
            self._pos += 1
            self._state = _STATE_END
            return True
        raise FfprobeStreamParseError("expected ',' or '}' in object")

    def _step_end(self, _eof: bool) -> bool:
        raise FfprobeStreamParseError("unexpected trailing data after JSON object")

    @staticmethod
    def _assert_pair_agrees(
        legacy: _RowStreamAccumulator | None,
        merged: _RowStreamAccumulator | None,
        reason: str,
    ) -> None:
        if legacy is None or merged is None:
            return
        if not legacy.agrees_with(merged):
            raise FfprobePayloadShapeError(reason)

    def _validate_layout_agreement(self) -> None:
        self._assert_pair_agrees(
            self._legacy_frames, self._merged_frames, "FFPROBE_PAYLOAD_FRAMES_LAYOUT_CONFLICT",
        )
        self._assert_pair_agrees(
            self._legacy_packets, self._merged_packets, "FFPROBE_PAYLOAD_PACKETS_LAYOUT_CONFLICT",
        )

    def _build_compact_payload(self) -> dict[str, Any]:
        self._validate_layout_agreement()
        frames_acc = self._merged_frames if self._merged_frames is not None else self._legacy_frames
        packets_acc = self._merged_packets if self._merged_packets is not None else self._legacy_packets
        compact: dict[str, Any] = {
            "schema_version": COMPACT_PTS_SCHEMA_VERSION,
            "frame_pts_ticks": frames_acc.ticks_by_stream if frames_acc is not None else {},
            "packet_pts_ticks": packets_acc.ticks_by_stream if packets_acc is not None else {},
        }
        if self._has_streams:
            compact["streams"] = self._streams
        if self._has_format:
            compact["format"] = self._format
        return compact
