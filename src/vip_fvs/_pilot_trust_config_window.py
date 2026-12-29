"""Validity-window and verification-time helpers for pinned operational trust config."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from vip_fvs.pilot_authority import PilotAuthorityUnavailable

_TIMESTAMP_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def parse_utc_timestamp(value: object) -> datetime:
    """Parse a canonical UTC ISO-8601 second timestamp into an aware UTC datetime."""
    if type(value) is not str or _TIMESTAMP_RE.fullmatch(value) is None:
        raise ValueError("timestamp must be canonical UTC seconds")
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _normalize_datetime_utc(value: datetime) -> datetime:
    """Convert a timezone-aware datetime to UTC or fail closed."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise PilotAuthorityUnavailable("operational trust verification time must be timezone-aware")
    return value.astimezone(timezone.utc)


def _parse_verification_time_str(value: str) -> datetime:
    """Parse a canonical UTC timestamp string or fail closed."""
    try:
        return parse_utc_timestamp(value)
    except ValueError as exc:
        raise PilotAuthorityUnavailable("operational trust verification time is invalid") from exc


def _normalize_verification_time(now_utc: str | datetime) -> datetime:
    """Convert an aware datetime or canonical UTC string into an aware UTC datetime."""
    if isinstance(now_utc, datetime):
        return _normalize_datetime_utc(now_utc)
    if type(now_utc) is str:
        return _parse_verification_time_str(now_utc)
    raise PilotAuthorityUnavailable("operational trust verification time is invalid")


def _reject_now_utc_for_audit(now_utc: str | datetime | None) -> None:
    """Fail closed if audit bypass is combined with an explicit verification timestamp."""
    if now_utc is not None:
        raise PilotAuthorityUnavailable("cannot combine now_utc with allow_inactive_for_audit=True")
    return None


def resolve_loader_verification_time(
    now_utc: str | datetime | None,
    allow_inactive_for_audit: bool,
) -> datetime | None:
    """Validate loader time arguments and fail closed unless audit bypass is explicit."""
    if type(allow_inactive_for_audit) is not bool:
        raise PilotAuthorityUnavailable("allow_inactive_for_audit must be a boolean")
    if allow_inactive_for_audit:
        return _reject_now_utc_for_audit(now_utc)
    if now_utc is None:
        raise PilotAuthorityUnavailable("now_utc is required to load pinned operational trust config")
    return _normalize_verification_time(now_utc)


def require_active_trust_window(
    effective_at_str: str,
    expires_at_str: str,
    now_utc: datetime | None,
) -> None:
    """Fail closed when the pinned trust config is outside [effective_at, expires_at)."""
    if now_utc is None:
        return
    effective_at = parse_utc_timestamp(effective_at_str)
    expires_at = parse_utc_timestamp(expires_at_str)
    if not (effective_at <= now_utc < expires_at):
        raise PilotAuthorityUnavailable("operational trust configuration is outside its validity window")


__all__ = [
    "parse_utc_timestamp",
    "require_active_trust_window",
    "resolve_loader_verification_time",
]
