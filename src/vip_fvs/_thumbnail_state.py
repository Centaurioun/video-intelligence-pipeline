"""Fail-closed thumbnail state and hit score validation helpers."""
from __future__ import annotations

import math
from typing import Any

ALLOWED_THUMBNAIL_STATUSES = frozenset({"PRESENT", "MISSING", "NOT_OBSERVED", "NOT_REQUESTED"})


def _require_thumbnail_status(thumbnail_status: Any) -> str:
    if not isinstance(thumbnail_status, str):
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATUS_INVALID")
    if thumbnail_status not in ALLOWED_THUMBNAIL_STATUSES:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATUS_INVALID")
    return thumbnail_status


def _require_present_thumbnail_path(thumbnail_path: Any) -> str:
    if not isinstance(thumbnail_path, str):
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_PATH_REQUIRED")
    if not thumbnail_path.strip():
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_PATH_REQUIRED")
    if "\x00" in thumbnail_path:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_PATH_REQUIRED")
    return thumbnail_path


def validate_thumbnail_state(
    thumbnail_path: Any,
    thumbnail_status: Any,
) -> tuple[str | None, str]:
    """Validate thumbnail_status vocabulary and thumbnail_path consistency fail-closed."""
    status = _require_thumbnail_status(thumbnail_status)
    if status == "PRESENT":
        return _require_present_thumbnail_path(thumbnail_path), status
    if thumbnail_path is not None:
        raise ValueError("MULTI_SOURCE_HIT_THUMBNAIL_STATE_CONFLICT")
    return None, status


def validate_hit_score(score: object) -> float:
    if isinstance(score, bool):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    if not isinstance(score, (int, float)):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    if not math.isfinite(score):
        raise ValueError("MULTI_SOURCE_HIT_SCORE_INVALID")
    return float(score)


def validate_hit_thumbnail(hit: object) -> tuple[str | None, str]:
    return validate_thumbnail_state(
        getattr(hit, "thumbnail_path", None),
        getattr(hit, "thumbnail_status", "NOT_OBSERVED"),
    )
