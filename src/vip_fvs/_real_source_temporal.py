"""Private temporal and PTS projection helpers for real-source preparation."""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Mapping

from .ffprobe_frame_rows import (
    FfprobePayloadShapeError,
    normalized_frame_rows,
    normalized_packet_rows,
)
from .probe_pts_index import (
    ProbeEvidenceInvalid,
    is_compact_pts_index,
    validate_compact_pts_index,
)
from .real_source_probe import RealSourceProbeBinding


class RealSourcePreparationRefusal(RuntimeError):
    """Fail-closed refusal before a real-source bundle is published."""


def _refuse(reason: str) -> RealSourcePreparationRefusal:
    return RealSourcePreparationRefusal(reason)


def _value(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, Mapping) else getattr(value, name, default)


def _is_int_tick(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_positive_int(value: Any) -> bool:
    return _is_int_tick(value) and value > 0


def _as_pts_tick(value: Any) -> int | None:
    """Parse a lossless integer or signed-digit string PTS tick."""
    if _is_int_tick(value):
        return value
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text.lstrip("-").isdigit():
        return None
    return int(text)


def _matches_stream(item: Mapping[str, Any], selected_stream_index: int) -> bool:
    stream_index = item.get("stream_index")
    if stream_index is None:
        return False
    try:
        return int(stream_index) == selected_stream_index
    except (TypeError, ValueError):
        return False


def _top_level_pts_ticks(payload: Any, selected_stream_index: int) -> list[Any]:
    if not isinstance(payload, Mapping):
        return []
    pts_ticks = payload.get("pts_ticks")
    if not isinstance(pts_ticks, (list, tuple)):
        return []
    if payload.get("stream_index") != selected_stream_index:
        return []
    return list(pts_ticks)


def _collect_row_ticks(
    rows: tuple[Mapping[str, Any], ...],
    selected_stream_index: int,
    fields: tuple[str, ...],
) -> list[Any]:
    values: list[Any] = []
    for item in rows:
        if _matches_stream(item, selected_stream_index):
            values.extend(item.get(field) for field in fields)
    return values


def _compact_pts_index(probe: RealSourceProbeBinding) -> Mapping[str, Any] | None:
    compact_index = getattr(probe, "pts_index", None)
    if compact_index is None and is_compact_pts_index(probe.ffprobe_json):
        return probe.ffprobe_json
    return compact_index


def _compact_frame_pts(probe: RealSourceProbeBinding) -> tuple[int, ...] | None:
    compact_index = _compact_pts_index(probe)
    if compact_index is None:
        return None
    try:
        frame_map, _, _, _ = validate_compact_pts_index(compact_index)
    except ProbeEvidenceInvalid as exc:
        raise _refuse("SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED") from exc
    return frame_map.get(probe.selected_stream_index, ())


def _observed_pts(probe: RealSourceProbeBinding) -> tuple[int, ...]:
    """Return a broad observed-timestamp inventory for diagnostics only.

    This helper deliberately unions every explicit presentation alias with packet
    ``pts`` so callers can report what the probe saw.  It is **not** endpoint
    authority: exact source-PTS endpoints come only from
    :func:`_frame_presentation_pts`.
    """
    compact_index = _compact_pts_index(probe)
    if compact_index is not None:
        frame_map, packet_map, _, _ = validate_compact_pts_index(compact_index)
        ticks = sorted({
            *frame_map.get(probe.selected_stream_index, ()),
            *packet_map.get(probe.selected_stream_index, ()),
        })
        return tuple(ticks)
    payload = probe.ffprobe_json
    values = _top_level_pts_ticks(payload, probe.selected_stream_index)
    frame_fields = ("best_effort_timestamp", "pts", "pkt_pts")
    values.extend(_collect_row_ticks(normalized_frame_rows(payload), probe.selected_stream_index, frame_fields))
    values.extend(_collect_row_ticks(normalized_packet_rows(payload), probe.selected_stream_index, ("pts",)))
    ticks = sorted({tick for value in values if (tick := _as_pts_tick(value)) is not None})
    return tuple(ticks)


def _first_frame_pts_tick(item: Mapping[str, Any]) -> int | None:
    for field in ("best_effort_timestamp", "pts", "pkt_pts"):
        tick = _as_pts_tick(item.get(field))
        if tick is not None:
            return tick
    return None


def _frame_presentation_pts(probe: RealSourceProbeBinding) -> tuple[int, ...]:
    """Return ascending presentation-order frame ticks for the selected stream.

    Per frame the presentation aliases are inspected in order:
    ``best_effort_timestamp`` -> ``pts`` -> ``pkt_pts``.  Ticks are returned in
    ascending presentation order with duplicate multiplicity preserved
    deliberately (Root G §3.2(7), matching
    ``real_preview_verifier._evidence_facts``).  Packets and a top-level
    ``pts_ticks`` key are never consulted here.
    """
    compact_ticks = _compact_frame_pts(probe)
    if compact_ticks is not None:
        return compact_ticks
    try:
        frames = normalized_frame_rows(probe.ffprobe_json)
    except FfprobePayloadShapeError as exc:
        raise _refuse("SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED") from exc
    ticks: list[int] = []
    for item in frames:
        if not _matches_stream(item, probe.selected_stream_index):
            continue
        tick = _first_frame_pts_tick(item)
        if tick is not None:
            ticks.append(tick)
    return tuple(sorted(ticks))


def _locator_timebase(hit: Any, probe: RealSourceProbeBinding) -> None:
    """Refuse unless locator timebase is exact-rationally equivalent to probe."""
    locator_num = _value(hit, "timebase_num", None)
    locator_den = _value(hit, "timebase_den", None)
    if not _is_positive_int(locator_num) or not _is_positive_int(locator_den):
        raise _refuse("SOURCE_LOCATOR_TIMEBASE_INVALID")
    if locator_num * probe.timebase_den != probe.timebase_num * locator_den:
        raise _refuse("SOURCE_LOCATOR_TIMEBASE_MISMATCH")


def _next_presentation_tick(observed: tuple[int, ...], pts: int) -> int:
    following = tuple(tick for tick in observed if tick > pts)
    if not following:
        raise _refuse("SOURCE_PTS_INTERVAL_NOT_OBSERVED")
    return min(following)


def _source_pts_interval(hit: Any, probe: RealSourceProbeBinding) -> dict[str, Any]:
    _locator_timebase(hit, probe)
    observed = _frame_presentation_pts(probe)
    if not observed:
        raise _refuse("SOURCE_FRAME_PRESENTATION_PTS_NOT_OBSERVED")
    pts = _value(hit, "pts", None)
    if not _is_int_tick(pts) or pts not in observed:
        raise _refuse("SOURCE_PTS_NOT_OBSERVED")
    end = _next_presentation_tick(observed, pts)
    return {"start": pts, "end": end, "time_domain": "source_pts", "endpoint_semantics": "half_open"}


def _display_presentation(source_pts: Mapping[str, Any], tb: Mapping[str, int]) -> dict[str, Any]:
    """Project an exact source PTS interval into display-only presentation seconds."""
    timebase = Fraction(tb["num"], tb["den"])
    return {
        "display_only": True,
        "start_seconds": float(Fraction(source_pts["start"]) * timebase),
        "end_seconds": float(Fraction(source_pts["end"]) * timebase),
    }
