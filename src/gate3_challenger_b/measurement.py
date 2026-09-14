"""Narrow ISO-BMFF timing remeasurement for Challenger B.

The decisive classifications in this module are derived from bytes opened by path. No
caller-authored VFR classification is accepted as measurement authority.
"""
from __future__ import annotations

from fractions import Fraction
import hashlib
from pathlib import Path
import struct

_CONTAINER_TYPES = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}


def _iter_boxes(blob: bytes, start: int = 0, end: int | None = None):
    if end is None:
        end = len(blob)
    pos = start
    while pos < end:
        if end - pos < 8:
            raise ValueError("truncated ISO-BMFF box header")
        size, kind = struct.unpack_from(">I4s", blob, pos)
        header = 8
        if size == 1:
            if end - pos < 16:
                raise ValueError("truncated ISO-BMFF large-size header")
            size = struct.unpack_from(">Q", blob, pos + 8)[0]
            header = 16
        elif size == 0:
            size = end - pos
        if size < header or pos + size > end:
            raise ValueError(f"invalid ISO-BMFF box size for {kind!r}")
        payload_start = pos + header
        payload_end = pos + size
        yield kind, payload_start, payload_end
        pos += size
    if pos != end:
        raise ValueError("ISO-BMFF box traversal did not end on boundary")


def _children(blob: bytes, start: int, end: int, wanted: bytes):
    return [(s, e) for kind, s, e in _iter_boxes(blob, start, end) if kind == wanted]


def _parse_mdhd(blob: bytes, start: int, end: int) -> tuple[int, int]:
    if end - start < 4:
        raise ValueError("truncated mdhd")
    version = blob[start]
    p = start + 4
    if version == 0:
        if end - p < 16:
            raise ValueError("truncated mdhd v0")
        _creation, _modification, timescale, duration = struct.unpack_from(">IIII", blob, p)
    elif version == 1:
        if end - p < 28:
            raise ValueError("truncated mdhd v1")
        _creation, _modification, timescale, duration = struct.unpack_from(">QQIQ", blob, p)
    else:
        raise ValueError(f"unsupported mdhd version {version}")
    if timescale <= 0:
        raise ValueError("mdhd timescale must be positive")
    return timescale, duration


def _parse_stts(blob: bytes, start: int, end: int) -> tuple[int, ...]:
    if end - start < 8:
        raise ValueError("truncated stts")
    version = blob[start]
    if version != 0:
        raise ValueError(f"unsupported stts version {version}")
    entry_count = struct.unpack_from(">I", blob, start + 4)[0]
    p = start + 8
    durations: list[int] = []
    for _ in range(entry_count):
        if end - p < 8:
            raise ValueError("truncated stts entry")
        count, delta = struct.unpack_from(">II", blob, p)
        p += 8
        if count == 0 or delta == 0:
            raise ValueError("stts entries must have positive count and delta")
        durations.extend([delta] * count)
    if p != end:
        raise ValueError("unexpected trailing stts bytes")
    if not durations:
        raise ValueError("stts contains no samples")
    return tuple(durations)


def _timing_from_track(blob: bytes, trak_start: int, trak_end: int):
    if _children(blob, trak_start, trak_end, b"edts"):
        raise ValueError("edit-list origin mapping is unsupported by Challenger B")
    mdias = _children(blob, trak_start, trak_end, b"mdia")
    if len(mdias) != 1:
        return None
    mdia_start, mdia_end = mdias[0]
    mdhds = _children(blob, mdia_start, mdia_end, b"mdhd")
    minfs = _children(blob, mdia_start, mdia_end, b"minf")
    if len(mdhds) != 1 or len(minfs) != 1:
        return None
    timescale, duration = _parse_mdhd(blob, *mdhds[0])
    minf_start, minf_end = minfs[0]
    stbls = _children(blob, minf_start, minf_end, b"stbl")
    if len(stbls) != 1:
        return None
    stts_boxes = _children(blob, *stbls[0], b"stts")
    if len(stts_boxes) != 1:
        return None
    if _children(blob, *stbls[0], b"ctts"):
        raise ValueError("ctts composition offsets require presentation-PTS support")
    sample_deltas = _parse_stts(blob, *stts_boxes[0])
    return timescale, duration, sample_deltas


def measure_iso_bmff_timing(container_path: str | Path) -> dict:
    """Open and measure the named ISO-BMFF bytes; fail closed if they are unusable."""
    path = Path(container_path)
    blob = path.read_bytes()
    top = list(_iter_boxes(blob))
    moovs = [(s, e) for kind, s, e in top if kind == b"moov"]
    if len(moovs) != 1:
        raise ValueError("exactly one moov box is required")
    trak_boxes = _children(blob, *moovs[0], b"trak")
    timing_tracks = []
    for trak_ordinal, (s, e) in enumerate(trak_boxes):
        timing = _timing_from_track(blob, s, e)
        if timing is not None:
            timing_tracks.append((trak_ordinal, timing))
    if not timing_tracks:
        raise ValueError("no timing-bearing track with mdhd+stts")
    if len(timing_tracks) != 1:
        raise ValueError("multiple timing-bearing tracks require an explicit stream selector")
    stream_index, (timescale, declared_duration, sample_deltas) = timing_tracks[0]
    pts: list[int] = []
    tick = 0
    for delta in sample_deltas:
        pts.append(tick)
        tick += delta
    derived_duration = tick
    return {
        "source_bytes_sha256": hashlib.sha256(blob).hexdigest(),
        "media_timescale": timescale,
        "duration_ts": declared_duration,
        "declared_duration_ticks": declared_duration,
        "derived_duration_ticks": derived_duration,
        "duration_consistency": "MATCH" if declared_duration == derived_duration else "MISMATCH",
        "sample_deltas": sample_deltas,
        "pts_ticks": tuple(pts),
        "stream_index": stream_index,
        "stream_count": len(timing_tracks),
        "derivation": "stts_cumulative_sum/mdhd_timescale",
    }


def classify_vfr(measurement: dict) -> dict:
    """T7: measured-span-primary, one-tick conformity, metadata-rate independent."""
    pts = tuple(measurement.get("pts_ticks") or ())
    if len(pts) < 2:
        return {
            "vfr": "unknown",
            "reference_period_ticks": None,
            "basis": "measured_span_primary",
            "nonconforming_deltas": [],
        }
    if any(b < a for a, b in zip(pts, pts[1:])):
        raise ValueError("PTS sequence must be non-decreasing")
    p = Fraction(pts[-1] - pts[0], len(pts) - 1)
    deltas = [b - a for a, b in zip(pts, pts[1:])]
    nonconforming = [d for d in deltas if abs(Fraction(d, 1) - p) > 1]
    return {
        "vfr": "true" if nonconforming else "false",
        "reference_period_ticks": {"numerator": p.numerator, "denominator": p.denominator},
        "basis": "measured_span_primary",
        "nonconforming_deltas": nonconforming,
    }
