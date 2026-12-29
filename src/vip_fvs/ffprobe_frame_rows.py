"""Canonical extraction of FFprobe frame and packet rows.

FFprobe 9.x changed the JSON layout when ``-show_frames`` and ``-show_packets``
are requested together: instead of separate ``frames`` and ``packets`` arrays it
emits one ``packets_and_frames`` array whose entries are discriminated by
``type``.  Every VIP FVS reader needs the same rows, so this module is the only
place that knows the payload layout.  It deliberately returns the raw row
mappings unchanged: alias precedence, multiplicity, stream selection, and
de-duplication stay with the reader that owns them.

The adapter is fail-closed.  A malformed layout, an unknown merged row kind, or
two layouts that are both present but disagree about the measured rows raises
:class:`FfprobePayloadShapeError`.  It never silently returns an empty result in
that case, because "no rows" is indistinguishable from "unreadable rows"
downstream and would mask a probe-layout regression as missing evidence.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

COMPACT_PTS_SCHEMA_VERSION = "v2_compact_pts"
FRAME_PRESENTATION_ALIASES: tuple[str, ...] = (
    "best_effort_timestamp",
    "pts",
    "pkt_pts",
)
PACKET_PRESENTATION_ALIASES: tuple[str, ...] = ("pts",)

_LEGACY_FRAME_KEY = "frames"
_LEGACY_PACKET_KEY = "packets"
_MERGED_KEY = "packets_and_frames"
_COMPACT_FRAME_KEY = "frame_pts_ticks"
_COMPACT_PACKET_KEY = "packet_pts_ticks"


class FfprobePayloadShapeError(ValueError):
    """The FFprobe payload does not expose an unambiguous row layout."""


def is_compact_pts_payload(payload: Mapping[str, Any]) -> bool:
    """Return True when ``payload`` declares the ``v2_compact_pts`` schema."""
    return isinstance(payload, Mapping) and payload.get("schema_version") == COMPACT_PTS_SCHEMA_VERSION


def _check_schema_version(payload: Mapping[str, Any]) -> bool:
    if not isinstance(payload, Mapping):
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_NOT_OBJECT")
    if "schema_version" not in payload:
        return False
    if payload["schema_version"] != COMPACT_PTS_SCHEMA_VERSION:
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_UNSUPPORTED_SCHEMA_VERSION")
    return True


def _parse_int_value(value: Any) -> int | None:
    if type(value) is int:
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    digits = text.removeprefix("-")
    return int(text) if digits.isdigit() else None


def _parse_compact_tick_list(raw_ticks: Any, bucket_key: str, stream_key: str) -> tuple[int, ...]:
    if not isinstance(raw_ticks, list):
        raise FfprobePayloadShapeError(
            f"FFPROBE_PAYLOAD_{bucket_key.upper()}_{stream_key}_NOT_ARRAY"
        )
    for index, tick in enumerate(raw_ticks):
        if type(tick) is not int:
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_{bucket_key.upper()}_{stream_key}_{index}_NOT_INT"
            )
    return tuple(raw_ticks)


def _compact_bucket(payload: Mapping[str, Any], bucket_key: str) -> dict[int, tuple[int, ...]]:
    raw = payload.get(bucket_key)
    if not isinstance(raw, Mapping):
        raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_{bucket_key.upper()}_NOT_OBJECT")
    result: dict[int, tuple[int, ...]] = {}
    for raw_key, raw_ticks in raw.items():
        stream_idx = _parse_int_value(raw_key) if isinstance(raw_key, str) else None
        if stream_idx is None:
            raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_{bucket_key.upper()}_KEY_INVALID")
        result[stream_idx] = _parse_compact_tick_list(raw_ticks, bucket_key, raw_key)
    return result


def _first_alias_tick(row: Mapping[str, Any], aliases: tuple[str, ...]) -> int | None:
    for alias in aliases:
        tick = _parse_int_value(row.get(alias))
        if tick is not None:
            return tick
    return None


def _group_legacy_ticks(
    rows: tuple[Mapping[str, Any], ...], aliases: tuple[str, ...],
) -> dict[int, tuple[int, ...]]:
    grouped: dict[int, list[int]] = {}
    for row in rows:
        stream_idx = _parse_int_value(row.get("stream_index"))
        if stream_idx is None:
            continue
        tick = _first_alias_tick(row, aliases)
        if tick is not None:
            grouped.setdefault(stream_idx, []).append(tick)
    return {idx: tuple(ticks) for idx, ticks in grouped.items()}


def _nonempty_bucket(bucket: dict[int, tuple[int, ...]]) -> dict[int, tuple[int, ...]]:
    return {idx: ticks for idx, ticks in bucket.items() if ticks}


def _has_legacy_row_keys(payload: Mapping[str, Any]) -> bool:
    return any(key in payload for key in (_LEGACY_FRAME_KEY, _LEGACY_PACKET_KEY, _MERGED_KEY))


def _validated_compact_bucket(
    payload: Mapping[str, Any],
    bucket_key: str,
    legacy_key: str,
    aliases: tuple[str, ...],
) -> dict[int, tuple[int, ...]]:
    compact = _compact_bucket(payload, bucket_key)
    if _has_legacy_row_keys(payload):
        legacy_rows = _rows(payload, legacy_key, aliases)
        if _nonempty_bucket(compact) != _group_legacy_ticks(legacy_rows, aliases):
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_{legacy_key.upper()}_COMPACT_CONFLICT"
            )
    return compact


def _select_bucket_ticks(
    bucket: dict[int, tuple[int, ...]], stream_index: int | None,
) -> tuple[int, ...]:
    if stream_index is not None:
        return bucket.get(stream_index, ())
    ticks: list[int] = []
    for idx in sorted(bucket):
        ticks.extend(bucket[idx])
    return tuple(ticks)


def _extract_ticks(
    payload: Mapping[str, Any],
    stream_index: int | None,
    bucket_key: str,
    legacy_key: str,
) -> tuple[int, ...]:
    aliases = FRAME_PRESENTATION_ALIASES if legacy_key == _LEGACY_FRAME_KEY else PACKET_PRESENTATION_ALIASES
    if _check_schema_version(payload):
        bucket = _validated_compact_bucket(payload, bucket_key, legacy_key, aliases)
        return _select_bucket_ticks(bucket, stream_index)
    rows = _rows(payload, legacy_key, aliases)
    grouped = _group_legacy_ticks(rows, aliases)
    return _select_bucket_ticks(grouped, stream_index)


def extracted_frame_pts_ticks(
    payload: Mapping[str, Any], stream_index: int | None = None,
) -> tuple[int, ...]:
    """Return ordered integer frame PTS ticks preserving duplicate multiplicity.

    Accepts both legacy full-row payloads and ``v2_compact_pts`` projections
    without materializing per-frame dicts for compact payloads.
    """
    return _extract_ticks(payload, stream_index, _COMPACT_FRAME_KEY, _LEGACY_FRAME_KEY)


def extracted_packet_pts_ticks(
    payload: Mapping[str, Any], stream_index: int | None = None,
) -> tuple[int, ...]:
    """Return ordered integer packet PTS ticks preserving duplicate multiplicity.

    Accepts both legacy full-row payloads and ``v2_compact_pts`` projections
    without materializing per-packet dicts for compact payloads.
    """
    return _extract_ticks(payload, stream_index, _COMPACT_PACKET_KEY, _LEGACY_PACKET_KEY)


def _synthesize_rows(
    bucket: dict[int, tuple[int, ...]], field_name: str,
) -> tuple[Mapping[str, Any], ...]:
    return tuple(
        {"stream_index": idx, field_name: tick}
        for idx in sorted(bucket)
        for tick in bucket[idx]
    )


def normalized_frame_rows(payload: Mapping[str, Any]) -> tuple[Mapping[str, Any], ...]:
    """Return the frame rows of an FFprobe payload in payload order.

    Legacy ``frames`` rows, ffprobe-9 ``packets_and_frames`` rows with
    ``type == "frame"``, and ``v2_compact_pts`` projections are all accepted.
    When multiple layouts are present they must describe the same measured rows
    or the payload is refused.
    """
    if _check_schema_version(payload):
        bucket = _validated_compact_bucket(
            payload, _COMPACT_FRAME_KEY, _LEGACY_FRAME_KEY, FRAME_PRESENTATION_ALIASES,
        )
        return _synthesize_rows(bucket, "best_effort_timestamp")
    return _rows(payload, _LEGACY_FRAME_KEY, FRAME_PRESENTATION_ALIASES)


def normalized_packet_rows(payload: Mapping[str, Any]) -> tuple[Mapping[str, Any], ...]:
    """Return the packet rows of an FFprobe payload in payload order.

    Legacy ``packets`` rows, ffprobe-9 ``packets_and_frames`` rows with
    ``type == "packet"``, and ``v2_compact_pts`` projections are all accepted.
    When multiple layouts are present they must describe the same measured rows
    or the payload is refused.
    """
    if _check_schema_version(payload):
        bucket = _validated_compact_bucket(
            payload, _COMPACT_PACKET_KEY, _LEGACY_PACKET_KEY, PACKET_PRESENTATION_ALIASES,
        )
        return _synthesize_rows(bucket, "pts")
    return _rows(payload, _LEGACY_PACKET_KEY, PACKET_PRESENTATION_ALIASES)


def _rows(
    payload: Mapping[str, Any], legacy_key: str, aliases: tuple[str, ...],
) -> tuple[Mapping[str, Any], ...]:
    if not isinstance(payload, Mapping):
        raise FfprobePayloadShapeError("FFPROBE_PAYLOAD_NOT_OBJECT")
    legacy = _legacy_rows(payload, legacy_key)
    merged = _merged_rows(payload)
    merged_rows = None if merged is None else (
        merged[0] if legacy_key == _LEGACY_FRAME_KEY else merged[1])
    if merged_rows is None:
        return legacy if legacy is not None else ()
    if legacy is not None and not _rows_agree(legacy, merged_rows, aliases):
        raise FfprobePayloadShapeError(
            f"FFPROBE_PAYLOAD_{legacy_key.upper()}_LAYOUT_CONFLICT")
    return merged_rows


def _legacy_rows(payload: Mapping[str, Any], key: str) -> tuple[Mapping[str, Any], ...] | None:
    if key not in payload:
        return None
    raw = payload[key]
    if not isinstance(raw, list):
        raise FfprobePayloadShapeError(f"FFPROBE_PAYLOAD_{key.upper()}_NOT_ARRAY")
    rows: list[Mapping[str, Any]] = []
    for index, entry in enumerate(raw):
        if not isinstance(entry, Mapping):
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_{key.upper()}_ROW_{index}_NOT_OBJECT")
        rows.append(entry)
    return tuple(rows)


def _merged_rows(
    payload: Mapping[str, Any],
) -> tuple[tuple[Mapping[str, Any], ...], tuple[Mapping[str, Any], ...]] | None:
    if _MERGED_KEY not in payload:
        return None
    raw = payload[_MERGED_KEY]
    if not isinstance(raw, list):
        raise FfprobePayloadShapeError(
            "FFPROBE_PAYLOAD_PACKETS_AND_FRAMES_NOT_ARRAY")
    frames: list[Mapping[str, Any]] = []
    packets: list[Mapping[str, Any]] = []
    for index, entry in enumerate(raw):
        if not isinstance(entry, Mapping):
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_MERGED_ROW_{index}_NOT_OBJECT")
        kind = entry.get("type")
        if kind == "frame":
            frames.append(entry)
        elif kind == "packet":
            packets.append(entry)
        else:
            # Only the two kinds ffprobe actually emits are proven.  Refuse an
            # unknown/missing discriminator instead of guessing a bucket.
            raise FfprobePayloadShapeError(
                f"FFPROBE_PAYLOAD_MERGED_ROW_{index}_KIND_UNPROVEN")
    return tuple(frames), tuple(packets)


def _rows_agree(
    legacy: tuple[Mapping[str, Any], ...],
    merged: tuple[Mapping[str, Any], ...],
    aliases: tuple[str, ...],
) -> bool:
    if len(legacy) != len(merged):
        return False
    return all(
        _row_identity(left, aliases) == _row_identity(right, aliases)
        for left, right in zip(legacy, merged)
    )


def _row_identity(row: Mapping[str, Any], aliases: tuple[str, ...]) -> tuple[Any, Any]:
    return _stream_identity(row.get("stream_index")), _presentation_identity(row, aliases)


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
        value = row.get(alias)
        if isinstance(value, int) and not isinstance(value, bool):
            return "int", value
        if isinstance(value, str) and value.strip().lstrip("-").isdigit():
            return "int", int(value.strip())
    return "absent", None
