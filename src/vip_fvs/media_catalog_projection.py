"""Metadata-only projection of the currently declared source manifest."""
from __future__ import annotations

from collections import Counter
import math
import os
import stat
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from .media_presentation_contracts import SourceKey

_FILTER_KEYS = frozenset({"text", "presence", "index_state", "preview_state"})
_PRESENCE_STATES = frozenset({"PRESENT", "MISSING", "UNKNOWN"})
_INDEX_STATES = frozenset({
    "INDEXED", "UNINDEXED", "NOT_INDEXED", "STALE", "INCOMPATIBLE", "UNVERIFIED", "UNKNOWN",
})
_PREVIEW_STATES = frozenset({"READY", "UNAVAILABLE", "NOT_OBSERVED", "UNKNOWN"})
_SHA256_LEN = 64


def _identity(entry: object) -> tuple[object, object, object, object]:
    return (
        getattr(entry, "occurrence_id", None),
        getattr(entry, "revision_id", None),
        getattr(entry, "source_sha256", None),
        getattr(entry, "selected_stream_index", None),
    )


def _valid_sha256(value: object) -> bool:
    return (type(value) is str and len(value) == _SHA256_LEN
            and all(ch in "0123456789abcdef" for ch in value))


def _valid_identity(entry: object) -> bool:
    occurrence, revision, digest, stream = _identity(entry)
    return (type(occurrence) is str and bool(occurrence.strip()) and len(occurrence) <= 256
            and "\x00" not in occurrence and type(revision) is str and bool(revision.strip())
            and len(revision) <= 256 and "\x00" not in revision
            and _valid_sha256(digest) and type(stream) is int and 0 <= stream <= (1 << 63) - 1)


def _presence_state(entry: object) -> str:
    """Probe one trusted locator's filesystem metadata without reading its bytes."""
    locator = getattr(entry, "source_path", None)
    if not isinstance(locator, (str, os.PathLike)):
        return "UNKNOWN"
    try:
        info = os.stat(locator, follow_symlinks=False)
    except FileNotFoundError:
        return "MISSING"
    except (OSError, ValueError, TypeError):
        return "UNKNOWN"
    if stat.S_ISLNK(info.st_mode):
        return "UNKNOWN"
    return "PRESENT" if stat.S_ISREG(info.st_mode) else "UNKNOWN"


def _label(entry: object) -> str:
    """Return a local display label; never use it as an identity."""
    candidate = getattr(entry, "display_name", None)
    if type(candidate) is str and candidate.strip():
        return candidate.strip().replace("\\", "/").rsplit("/", 1)[-1] or "Unknown source"
    locator = getattr(entry, "source_path", None)
    try:
        name = Path(locator).name if locator is not None else ""
    except (TypeError, ValueError):
        name = ""
    return name or "Unknown source"


def _matched_metadata(context: object, entry: object,
                      metadata_lookup: Callable[[object, object], object]) -> Mapping[str, Any] | None:
    try:
        row = metadata_lookup(context, entry)
    except (OSError, RuntimeError, TypeError, ValueError, KeyError):
        return None
    if not isinstance(row, Mapping) or row.get("match_state") != "MATCHED":
        return None
    occurrence, revision, digest, stream = _identity(entry)
    if (row.get("occurrence_id"), row.get("revision_id"), row.get("source_sha256"), row.get("stream_index")) != (
        occurrence, revision, digest, stream
    ):
        return None
    return row


def _optional_duration(value: object) -> int | float | None:
    if type(value) is int:
        return value if value >= 0 else None
    if type(value) is not float or not math.isfinite(value) or value < 0:
        return None
    return value


def _geometry(row: Mapping[str, Any] | None) -> dict[str, int] | None:
    if row is None:
        return None
    width, height = row.get("width"), row.get("height")
    if type(width) is not int or type(height) is not int or width <= 0 or height <= 0:
        return None
    return {"width": width, "height": height}


def _index_state(row: Mapping[str, Any] | None) -> str:
    value = row.get("index_state") if row is not None else None
    return value if type(value) is str and value in _INDEX_STATES else "UNKNOWN"


def _preview_states(context: object, preview_summary: Callable[[object], object]) -> Mapping[Any, Any]:
    try:
        summary = preview_summary(context)
    except (OSError, RuntimeError, TypeError, ValueError, KeyError):
        return {}
    if not isinstance(summary, Mapping):
        return {}
    return summary


def _safe_filter(value: object) -> dict[str, Any]:
    if type(value) is not dict or set(value) - _FILTER_KEYS:
        raise ValueError("MEDIA_CATALOG_FILTER_INVALID")
    result = {"text": None, "presence": None, "index_state": None, "preview_state": None}
    result.update(value)
    text = result["text"]
    if text is not None and type(text) is not str:
        raise ValueError("MEDIA_CATALOG_FILTER_INVALID")
    for key, allowed in (("presence", _PRESENCE_STATES), ("index_state", _INDEX_STATES),
                         ("preview_state", _PREVIEW_STATES)):
        state = result[key]
        if state is not None and (type(state) is not str or state not in allowed):
            raise ValueError("MEDIA_CATALOG_FILTER_INVALID")
    return result


def _limit_offset(limit: object, offset: object) -> tuple[int, int]:
    if type(limit) is not int or not 1 <= limit <= 50 or type(offset) is not int or offset < 0:
        raise ValueError("MEDIA_CATALOG_PAGE_INVALID")
    return limit, offset


def validate_catalog_arguments(filter: object, limit: object, offset: object):
    limit, offset = _limit_offset(limit, offset)
    return _safe_filter(filter), limit, offset


def _project_records(context: object, *, metadata_lookup: Callable[[object, object], object],
                     preview_summary: Callable[[object], object]) -> list[dict[str, Any]]:
    manifest = getattr(context, "manifest", None)
    entries = getattr(manifest, "entries", None)
    if type(entries) not in (tuple, list):
        raise ValueError("MEDIA_CATALOG_CONTEXT_INVALID")
    entries = tuple(entries)
    preview_states = _preview_states(context, preview_summary)
    occurrence_counts = Counter(
        entry.occurrence_id for entry in entries
        if type(getattr(entry, "occurrence_id", None)) is str
    )
    records: list[dict[str, Any]] = []
    for ordinal, entry in enumerate(entries):
        identity = _identity(entry)
        row = _matched_metadata(context, entry, metadata_lookup)
        occurrence = identity[0]
        verified = (getattr(entry, "occurrence_identity_state", None) == "VERIFIED"
                    and type(occurrence) is str and occurrence_counts[occurrence] == 1)
        identity_state = "AMBIGUOUS" if type(occurrence) is str and occurrence_counts[occurrence] > 1 else (
            "VERIFIED" if verified and _valid_identity(entry) else "UNKNOWN"
        )
        source_key = None
        manifest_digest = getattr(manifest, "manifest_digest", None)
        if identity_state == "VERIFIED" and _valid_sha256(manifest_digest):
            source_key = SourceKey(
                catalog_sha256=manifest_digest,
                occurrence_id=identity[0],
                source_revision_id=identity[1],
                source_sha256=identity[2],
                stream_index=identity[3],
            ).to_dict()
        preview_key = identity
        preview = preview_states.get(preview_key, "UNKNOWN")
        if type(preview) is not str or preview not in _PREVIEW_STATES:
            preview = "UNKNOWN"
        duration = _optional_duration(row.get("duration_seconds")) if row is not None else None
        time_basis = row.get("time_basis") if row is not None and type(row.get("time_basis")) is str else None
        records.append({
            "_ordinal": ordinal,
            "source_key": source_key,
            "label": _label(entry),
            "presence_state": _presence_state(entry),
            "identity_state": identity_state,
            "index_state": _index_state(row),
            "preview_state": preview,
            "duration_seconds": duration,
            "time_basis": time_basis,
            "geometry": _geometry(row),
        })
    return sorted(records, key=lambda item: (
        (item["source_key"] or {}).get("occurrence_id", ""),
        (item["source_key"] or {}).get("source_revision_id", ""),
        (item["source_key"] or {}).get("stream_index", -1),
        (item["source_key"] or {}).get("source_sha256", ""),
        item["_ordinal"],
    ))


def _scope(declared_count: int) -> dict[str, Any]:
    return {
        "basis": "CURRENT_MANIFEST",
        "declared_entry_count": declared_count,
        "archive_coverage_state": "NOT_OBSERVED",
    }


def _summaries(records: list[dict[str, Any]], declared_count: int) -> dict[str, Any]:
    return {
        "declared_count": declared_count,
        "presence_counts": dict(sorted(Counter(row["presence_state"] for row in records).items())),
        "index_counts": dict(sorted(Counter(row["index_state"] for row in records).items())),
        "preview_counts": dict(sorted(Counter(row["preview_state"] for row in records).items())),
        "scope": _scope(declared_count),
        "coverage_state": "UNKNOWN",
    }


def _filter_records(records: list[dict[str, Any]], filters: dict[str, Any]) -> list[dict[str, Any]]:
    needle = (filters["text"] or "").casefold()
    return [row for row in records
            if (not needle or needle in row["label"].casefold())
            and (filters["presence"] is None or row["presence_state"] == filters["presence"])
            and (filters["index_state"] is None or row["index_state"] == filters["index_state"])
            and (filters["preview_state"] is None or row["preview_state"] == filters["preview_state"])]


def project_media_catalog(context: object, *, metadata_lookup: Callable[[object, object], object],
                          preview_summary: Callable[[object], object], filter: dict,
                          limit: int, offset: int) -> dict[str, Any]:
    """Project declared manifest metadata, filtering the whole scope before paging.

    ``metadata_lookup(context, entry)`` must return a MATCHED record bound to the
    entry's complete manifest identity. ``preview_summary(context)`` returns a
    bounded mapping keyed by ``(occurrence_id, revision_id, source_sha256,
    stream_index)``. Neither callback is given permission to open source media.
    """
    filters, limit, offset = validate_catalog_arguments(filter, limit, offset)
    records = _project_records(context, metadata_lookup=metadata_lookup, preview_summary=preview_summary)
    declared_count = len(records)
    filtered = _filter_records(records, filters)
    page = filtered[offset:offset + limit]
    next_offset = offset + len(page) if offset + len(page) < len(filtered) else None
    summary = _summaries(records, declared_count)
    return {
        "status": "OK",
        "items": [{key: value for key, value in row.items() if key != "_ordinal"} for row in page],
        **summary,
        "filtered_count": len(filtered),
        "limit": limit,
        "offset": offset,
        "next_offset": next_offset,
    }


def summarize_media_catalog(context: object, *, metadata_lookup: Callable[[object, object], object],
                             preview_summary: Callable[[object], object]) -> dict[str, Any]:
    """Summarize the full declared manifest without claiming archive coverage."""
    records = _project_records(context, metadata_lookup=metadata_lookup, preview_summary=preview_summary)
    return _summaries(records, len(records))


__all__ = ["project_media_catalog", "summarize_media_catalog"]
