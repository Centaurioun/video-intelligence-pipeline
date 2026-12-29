"""Validity-window and role checks for pinned operational trust configs."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from vip_fvs.pilot_authority import PilotAuthorityUnavailable


_CANONICAL_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def _require_value(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _require_authority(condition: bool, message: str) -> None:
    if not condition:
        raise PilotAuthorityUnavailable(message)


def _is_canonical_utc_text(value: object) -> bool:
    if type(value) is not str:
        return False
    return _CANONICAL_UTC.fullmatch(value) is not None


def parse_canonical_utc(value: object) -> datetime:
    """Parse a canonical ``YYYY-MM-DDTHH:MM:SSZ`` UTC timestamp."""
    _require_value(_is_canonical_utc_text(value), "timestamp must be canonical UTC seconds")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _parse_config_bound(field_name: str, value: object) -> datetime:
    try:
        return parse_canonical_utc(value)
    except ValueError as exc:
        raise ValueError(f"operational trust config {field_name} is invalid") from exc


def validate_config_validity_interval(effective_at: object, expires_at: object) -> None:
    """Validate canonical UTC ``effective_at`` / ``expires_at`` config bounds."""
    start = _parse_config_bound("effective_at", effective_at)
    end = _parse_config_bound("expires_at", expires_at)
    _require_value(start < end, "operational trust config validity interval is invalid")


def _has_utc_offset(value: datetime) -> bool:
    if value.tzinfo is None:
        return False
    return value.utcoffset() is not None


def _is_aware_datetime(value: object) -> bool:
    if not isinstance(value, datetime):
        return False
    return _has_utc_offset(value)


def _coerce_utc_datetime(value: object) -> datetime:
    _require_authority(
        _is_aware_datetime(value),
        "pinned operational trust verification time must be timezone-aware",
    )
    return value.astimezone(timezone.utc)


def _parse_now_text(now_utc: str) -> datetime:
    try:
        return parse_canonical_utc(now_utc)
    except ValueError as exc:
        raise PilotAuthorityUnavailable("pinned operational trust verification time is invalid") from exc


def _coerce_utc_timestamp(now_utc: object) -> datetime:
    if type(now_utc) is str:
        return _parse_now_text(now_utc)
    return _coerce_utc_datetime(now_utc)


def _parse_window_bounds(effective_at: object, expires_at: object) -> tuple[datetime, datetime]:
    try:
        return parse_canonical_utc(effective_at), parse_canonical_utc(expires_at)
    except ValueError as exc:
        raise PilotAuthorityUnavailable("pinned operational trust validity window is invalid") from exc


def _parse_validity_window(effective_at: object, expires_at: object) -> tuple[datetime, datetime]:
    start, end = _parse_window_bounds(effective_at, expires_at)
    _require_authority(start < end, "pinned operational trust validity window is invalid")
    return start, end


def require_active_window(effective_at: object, expires_at: object, now_utc: object) -> None:
    """Require ``effective_at <= now_utc < expires_at`` in UTC."""
    current = _coerce_utc_timestamp(now_utc)
    start, end = _parse_validity_window(effective_at, expires_at)
    _require_authority(current >= start, "pinned operational trust configuration is not yet effective")
    _require_authority(current < end, "pinned operational trust configuration is expired")


def _is_permitted_role(role: object, permitted_roles: frozenset[str]) -> bool:
    if type(role) is not str:
        return False
    return role in permitted_roles


def require_valid_role(role: object, permitted_roles: frozenset[str]) -> str:
    """Require ``role`` to be a recognized operational role string."""
    _require_authority(
        _is_permitted_role(role, permitted_roles),
        "pinned operational trust role is unavailable",
    )
    return role
