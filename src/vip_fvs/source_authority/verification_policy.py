"""Pure time, scope, and envelope checks used by source-authority verification."""
from __future__ import annotations

from datetime import datetime, timezone

from .contracts import ExpectedGrantScope, GrantContractError, GrantPayload, parse_envelope


class VerificationDenied(ValueError):
    """Grant failed structural, scope, time, trust, or signature checks."""


def parse_grant(envelope_bytes: bytes):
    try:
        return parse_envelope(envelope_bytes)
    except GrantContractError as exc:
        raise VerificationDenied(f"invalid grant: {exc}") from exc


def validate_expected_scope(payload: GrantPayload, expected: ExpectedGrantScope) -> None:
    exact_match = (
        payload.purpose == expected.purpose
        and payload.operations == expected.operations
        and payload.artifact_types == expected.artifact_types
        and payload.retention_scope == expected.retention_scope
    )
    if not exact_match:
        raise VerificationDenied("purpose or permission scope mismatch")
    if payload.scope != expected.scope:
        raise VerificationDenied("grant scope mismatch")


def _parse_time(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return _parse_datetime(value)
    return _parse_timestamp(value)


def _parse_datetime(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise VerificationDenied("invalid use time: timezone required")
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def _parse_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != value:
            raise ValueError
        return parsed
    except (TypeError, ValueError) as exc:
        raise VerificationDenied("invalid use time: expected canonical UTC seconds") from exc


def validate_expiry(payload: GrantPayload, now: str | datetime) -> None:
    use_time = _parse_time(now)
    if use_time < _parse_time(payload.issued_at):
        raise VerificationDenied("grant is not yet valid")
    if use_time >= _parse_time(payload.expires_at):
        raise VerificationDenied("grant expired")
