"""Manifest, location, stream, and occurrence binding helpers for multi-source retrieval."""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
import re
from typing import Any, Literal, Sequence

from ._manifest_binding import CallScopedOccurrenceCache
from ._multi_source_locations import extract_hit_locations
from .reels_contracts import (
    MULTI_SOURCE_HIT_STREAM_MISMATCH,
    MULTI_SOURCE_LOCATION_SET_MISMATCH,
    MULTI_SOURCE_STREAM_SELECTION_CONFLICT,
    OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST,
)
from .source_adapter import SourceManifestEntry

_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def bind_hit(
    hit: object,
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]],
) -> SourceManifestEntry:
    locator = getattr(hit, "source_path", None)
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(locator, (str, Path)) or not isinstance(digest, str):
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")

    # Keep the locator spelling exact: resolving paths would collapse distinct
    # occurrence identities and could bind a hit to a different manifest row.
    matches = entries_by_locator_and_sha256.get((str(locator), digest), ())
    if len(matches) != 1:
        raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
    return matches[0]


def bind_hit_at_location(
    hit: object,
    entries_by_locator_and_sha256: Mapping[tuple[str, str], tuple[SourceManifestEntry, ...]],
    locator: str,
) -> SourceManifestEntry:
    digest = require_hit_sha256(hit)
    matches = entries_by_locator_and_sha256.get((locator, digest), ())
    if len(matches) != 1:
        raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
    return matches[0]


def resolve_hit_stream_attribution(
    hit: object, manifest_stream: int
) -> tuple[int | None, Literal["VERIFIED", "UNESTABLISHED"]]:
    hit_stream = getattr(hit, "stream_index", None)
    if hit_stream is None:
        # Never default selected_stream_index to 0 when unestablished (Erratum B).
        return None, "UNESTABLISHED"
    if type(hit_stream) is not int:
        raise ValueError(MULTI_SOURCE_HIT_STREAM_MISMATCH)
    if hit_stream < 0 or hit_stream != manifest_stream:
        raise ValueError(MULTI_SOURCE_HIT_STREAM_MISMATCH)
    return manifest_stream, "VERIFIED"


def require_hit_sha256(hit: object) -> str:
    digest = getattr(hit, "source_sha256", None)
    if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    return digest


def match_manifest_entries(
    hit: object,
    digest: str,
    lookup: Any,
) -> tuple[SourceManifestEntry, ...]:
    locations = extract_hit_locations(hit)
    matched_entries = lookup.entries_by_sha256.get(digest, ())
    if not matched_entries:
        raise ValueError("MULTI_SOURCE_HIT_MANIFEST_BINDING_FAILED")
    entry_paths = {str(entry.source_path) for entry in matched_entries}
    if len(locations) != len(matched_entries) or set(locations) != entry_paths:
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
    return matched_entries


def resolve_manifest_stream(matched_entries: Sequence[SourceManifestEntry]) -> int:
    entry_streams = {entry.selected_stream_index for entry in matched_entries}
    if len(entry_streams) != 1:
        raise ValueError(MULTI_SOURCE_STREAM_SELECTION_CONFLICT)
    return next(iter(entry_streams))


def _verified_occurrence_ids(
    resolved: Sequence[tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]],
) -> list[str]:
    return [
        occ_id for occ_id, state in resolved if state == "VERIFIED" and occ_id is not None
    ]


def resolve_verified_occurrences(
    matched_entries: Sequence[SourceManifestEntry],
    occurrence_cache: CallScopedOccurrenceCache,
) -> list[tuple[str | None, Literal["VERIFIED", "NOT_RECORDED_IN_V1_MANIFEST"]]]:
    resolved = [occurrence_cache.resolve_entry(entry) for entry in matched_entries]
    if len(matched_entries) <= 1:
        return resolved
    occ_ids = _verified_occurrence_ids(resolved)
    if len(occ_ids) != len(matched_entries) or len(set(occ_ids)) != len(matched_entries):
        raise ValueError(OCCURRENCE_IDENTITY_UNPROVEN_IN_V1_MANIFEST)
    return resolved
