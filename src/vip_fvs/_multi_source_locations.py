"""Hit location extraction and validation helpers for multi-source retrieval."""
from __future__ import annotations

from collections.abc import Sequence as AbcSequence
from pathlib import Path
from typing import Sequence

from .reels_contracts import MULTI_SOURCE_LOCATION_SET_MISMATCH


def _validate_registered_location(item: object) -> str:
    if not isinstance(item, str) or not item:
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
    if "\x00" in item:
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
    return item


def _validate_legacy_path_consistency(locs: Sequence[str], legacy_path: object) -> None:
    if legacy_path is None:
        return
    if len(locs) > 1 or str(legacy_path) != locs[0]:
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)


def _extract_registered_locations(hit: object, reg: object) -> tuple[str, ...]:
    if isinstance(reg, (str, bytes)) or not isinstance(reg, AbcSequence):
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
    if len(reg) == 0:
        raise ValueError("SOURCE_LOCATION_MISSING")
    locs = list(map(_validate_registered_location, reg))
    if len(set(locs)) != len(locs):
        raise ValueError(MULTI_SOURCE_LOCATION_SET_MISMATCH)
    _validate_legacy_path_consistency(locs, getattr(hit, "source_path", None))
    return tuple(locs)


def _extract_legacy_location(hit: object) -> tuple[str, ...]:
    locator = getattr(hit, "source_path", None)
    if not isinstance(locator, (str, Path)):
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    text = str(locator)
    if not text or "\x00" in text:
        raise ValueError("MULTI_SOURCE_HIT_PROVENANCE_REQUIRED")
    return (text,)


def extract_hit_locations(hit: object) -> tuple[str, ...]:
    reg = getattr(hit, "registered_locations", None)
    if reg is not None:
        return _extract_registered_locations(hit, reg)
    return _extract_legacy_location(hit)
