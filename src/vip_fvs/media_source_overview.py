"""Bounded, source-native overview selection over already admitted media samples.

New source decoding/publication remains unavailable until new-frame membership
is admitted. The existing derivative publisher applies only to frames already
present in the verified workload.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Any

from .media_presentation import MediaPresentationDenied, MediaPresentationService
from .media_presentation_contracts import MediaScope, SourceKey


class MediaSourceOverviewDenied(ValueError):
    """A source overview request failed its source or service binding."""


def choose_source_pts(
    points: tuple[int, ...], *, start_pts: int, end_pts_exclusive: int, count: int = 6,
) -> tuple[int, ...]:
    """Choose unique admitted PTS values nearest rational targets in a half-open interval."""
    if type(points) is not tuple or any(type(point) is not int for point in points):
        raise ValueError("SOURCE_OVERVIEW_POINTS_INVALID")
    if (type(start_pts) is not int or type(end_pts_exclusive) is not int
            or end_pts_exclusive <= start_pts):
        raise ValueError("SOURCE_OVERVIEW_INTERVAL_INVALID")
    if type(count) is not int or count < 1 or count > 64:
        raise ValueError("SOURCE_OVERVIEW_COUNT_INVALID")
    admitted = tuple(sorted({point for point in points if start_pts <= point < end_pts_exclusive}))
    if not admitted:
        return ()
    targets = ((Fraction(start_pts) if count == 1 else
                Fraction(start_pts * (count - 1) + i * (end_pts_exclusive - start_pts), count - 1))
               for i in range(count))
    chosen: set[int] = set()
    for target in targets:
        nearest = min(admitted, key=lambda point: (abs(Fraction(point) - target), point))
        chosen.add(nearest)
    return tuple(sorted(chosen))


def _source_samples(source: SourceKey, service: MediaPresentationService) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        if type(source) is not SourceKey or source != service.source_key:
            raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_SOURCE_MISMATCH")
        summary = service.summary(source)
        scope = MediaScope("SOURCE", source=source)
        samples: list[dict[str, Any]] = []
        offset = 0
        commitment: str | None = None
        for _ in range(16):  # At most 128 rendition rows (64 physical samples).
            manifest = service.manifest(scope, 8, offset)
            current_commitment = manifest.get("manifest_commitment_sha256")
            if commitment is None:
                commitment = current_commitment
            elif current_commitment != commitment:
                raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_MANIFEST_CHANGED")
            page = manifest.get("samples")
            if type(page) is not list or any(type(row) is not dict for row in page):
                raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_MANIFEST_INVALID")
            samples.extend(page)
            next_offset = manifest.get("next_offset")
            if next_offset is None:
                break
            if type(next_offset) is not int or next_offset <= offset or next_offset != offset + len(page):
                raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_MANIFEST_INVALID")
            offset = next_offset
        else:
            raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_MANIFEST_PAGE_BOUND_EXCEEDED")
    except MediaSourceOverviewDenied:
        raise
    except (AttributeError, MediaPresentationDenied, TypeError, ValueError) as exc:
        raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_ADMISSION_DENIED") from exc
    if summary.get("source") != source.to_dict():
        raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_SOURCE_MISMATCH")
    return samples, summary


def _verified_full_source_bounds(summary: dict[str, Any], source: SourceKey) -> dict[str, int] | None:
    bounds = summary.get("verified_source_bounds")
    if bounds is None:
        return None
    fields = {"state", "source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
              "timebase_num", "timebase_den", "evidence_sha256"}
    if type(bounds) is not dict or set(bounds) != fields:
        raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_BOUNDS_INVALID")
    if (bounds["state"] != "VERIFIED_FULL_SOURCE" or bounds["source_sha256"] != source.source_sha256
            or bounds["stream_index"] != source.stream_index
            or type(bounds["evidence_sha256"]) is not str or len(bounds["evidence_sha256"]) != 64
            or any(char not in "0123456789abcdef" for char in bounds["evidence_sha256"])):
        raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_BOUNDS_SOURCE_MISMATCH")
    for field in ("stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den"):
        if type(bounds[field]) is not int:
            raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_BOUNDS_INVALID")
    if (bounds["stream_index"] < 0 or bounds["timebase_num"] <= 0 or bounds["timebase_den"] <= 0
            or bounds["end_pts_exclusive"] <= bounds["start_pts"]):
        raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_BOUNDS_INVALID")
    return bounds


def preparation_status(
    source: SourceKey, *, admission: object, service: MediaPresentationService,
) -> dict[str, object]:
    """Read-only status for cached admitted samples and separately authorized preparation."""
    samples, summary = _source_samples(source, service)
    ready: dict[int, dict[str, Any]] = {}
    for sample in samples:
        if (type(sample) is dict and sample.get("timing_basis") == "SOURCE_NATIVE_PTS"
                and sample.get("media_state") == "READY" and sample.get("profile") == "CARD"
                and type(sample.get("pts")) is int):
            ready.setdefault(sample["pts"], sample)
    rows = [{key: sample[key] for key in ("sample_id", "pts", "timebase_num", "timebase_den", "media_state")}
            for _, sample in sorted(ready.items())]
    return {
        "source": source.to_dict(),
        "state": "REUSED" if rows else "UNAVAILABLE",
        "coverage": "SPARSE" if rows else "UNKNOWN",
        "sample_count": len(rows),
        "samples": rows,
        "preparation_available": False,
        "recovery_eligible": False,
        "reason": "NEW_SAMPLE_MEMBERSHIP_NOT_ESTABLISHED_EXISTING_DERIVATIVE_PUBLISHER_REQUIRES_ADMITTED_FRAME",
        "evidence_domain": summary.get("evidence_domain", "NOT_OBSERVED"),
        "verified_source_bounds": summary.get("verified_source_bounds"),
    }


def prepare_source_overview(
    source: SourceKey, *, admission: object, service: MediaPresentationService, count: int = 6,
) -> dict[str, object]:
    """Select rationally across admitted samples; never decode or admit new frames here."""
    if type(count) is not int or not 1 <= count <= 64:
        raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_COUNT_INVALID")
    status = preparation_status(source, admission=admission, service=service)
    samples = status["samples"]
    points = tuple(sample["pts"] for sample in samples)
    if not points:
        status.update({"selected_pts": (), "selection_basis": "NO_ADMITTED_SAMPLES",
                       "source_extent": "UNKNOWN"})
        return status

    bounds = _verified_full_source_bounds({"verified_source_bounds": status["verified_source_bounds"]}, source)
    if bounds is None:
        start_pts, end_pts_exclusive = min(points), max(points) + 1
        basis, extent = "OBSERVED_SAMPLE_EXTENT", "OBSERVED_SAMPLE_EXTENT"
    else:
        timebases = {(sample["timebase_num"], sample["timebase_den"]) for sample in samples}
        if timebases != {(bounds["timebase_num"], bounds["timebase_den"])}:
            raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_BOUNDS_TIMEBASE_MISMATCH")
        start_pts, end_pts_exclusive = bounds["start_pts"], bounds["end_pts_exclusive"]
        if any(not start_pts <= point < end_pts_exclusive for point in points):
            raise MediaSourceOverviewDenied("SOURCE_OVERVIEW_BOUNDS_EXCLUDE_ADMITTED_SAMPLE")
        basis, extent = "VERIFIED_FULL_SOURCE_BOUNDS", "FULL_SOURCE_BOUNDS_VERIFIED"
    selected_pts = choose_source_pts(points, start_pts=start_pts,
                                     end_pts_exclusive=end_pts_exclusive, count=count)
    sample_by_pts = {sample["pts"]: sample for sample in samples}
    selected = [sample_by_pts[pts] for pts in selected_pts]
    result = dict(status)
    result["samples"] = selected
    result["sample_count"] = len(selected)
    result["selected_pts"] = selected_pts
    result["selection_basis"] = basis
    result["source_extent"] = extent
    result["coverage"] = "SPARSE" if bounds is not None else "UNKNOWN"
    return result
