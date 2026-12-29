"""Validity-window and role checks for pinned operational trust configs."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from vip_fvs.pilot_authority import PilotAuthorityUnavailable


_CANONICAL_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def parse_canonical_utc(value: object) -> datetime:
    """Parse a canonical ``YYYY-MM-DDTHH:MM:SSZ`` UTC timestamp."""
    if type(value) is not str:
        raise ValueError("timestamp must be canonical UTC seconds")
    if _CANONICAL_UTC.fullmatch(value) is None:
        raise ValueError("timestamp must be canonical UTC seconds")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def validate_config_validity_interval(effective_at: object, expires_at: object) -> None:
    """Validate canonical UTC ``effective_at`` / ``expires_at`` config bounds."""
    parsed: list[datetime] = []
    for field_name, value in (("effective_at", effective_at), ("expires_at", expires_at)):
        try:
            parsed.append(parse_canonical_utc(value))
        except ValueError as exc:
            raise ValueError(f"operational trust config {field_name} is invalid") from exc
    if parsed[0] >= parsed[1]:
        raise ValueError("operational trust config validity interval is invalid")


def _coerce_utc_datetime(value: object) -> datetime:
    if not isinstance(value, datetime):
        raise PilotAuthorityUnavailable("pinned operational trust verification time must be timezone-aware")
    if value.tzinfo is None:
        raise PilotAuthorityUnavailable("pinned operational trust verification time must be timezone-aware")
    if value.utcoffset() is None:
        raise PilotAuthorityUnavailable("pinned operational trust verification time must be timezone-aware")
    return value.astimezone(timezone.utc)


def _coerce_utc_timestamp(now_utc: object) -> datetime:
    if type(now_utc) is str:
        try:
            return parse_canonical_utc(now_utc)
        except ValueError as exc:
            raise PilotAuthorityUnavailable("pinned operational trust verification time is invalid") from exc
    return _coerce_utc_datetime(now_utc)


def _parse_validity_window(effective_at: object, expires_at: object) -> tuple[datetime, datetime]:
    try:
        start = parse_canonical_utc(effective_at)
        end = parse_canonical_utc(expires_at)
    except ValueError as exc:
        raise PilotAuthorityUnavailable("pinned operational trust validity window is invalid") from exc
    if start >= end:
        raise PilotAuthorityUnavailable("pinned operational trust validity window is invalid")
    return start, end


def require_active_window(effective_at: object, expires_at: object, now_utc: object) -> None:
    """Require ``effective_at <= now_utc < expires_at`` in UTC."""
    current = _coerce_utc_timestamp(now_utc)
    start, end = _parse_validity_window(effective_at, expires_at)
    if current < start:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is not yet effective")
    if current >= end:
        raise PilotAuthorityUnavailable("pinned operational trust configuration is expired")


def require_valid_role(role: object, permitted_roles: frozenset[str]) -> str:
    """Require ``role`` to be a recognized operational role string."""
    if type(role) is not str:
        raise PilotAuthorityUnavailable("pinned operational trust role is unavailable")
    if role not in permitted_roles:
        raise PilotAuthorityUnavailable("pinned operational trust role is unavailable")
    return role
