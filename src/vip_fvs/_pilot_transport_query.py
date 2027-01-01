"""Query scope, input limits and operational freshness checks."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta, timezone
import hashlib
import re
from typing import Any

from ._pilot_transport_config import (
    ActualPilotRetrievalConfig,
    HARD_MAX_OPEN_QUERY_CHARS,
    _is_hex64,
    _is_nonempty_str,
)

_ISO_UTC = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


def _is_disallowed_query_control_char(ch: str) -> bool:
    code_point = ord(ch)
    if code_point in (0, 0x7F):
        return True
    return code_point < 0x20 and ch not in ("\t", "\n", "\r")


def _encode_strict_utf8_query(query: object) -> bytes:
    if not _is_nonempty_str(query):
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    assert isinstance(query, str)
    try:
        return query.encode("utf-8", "strict")
    except UnicodeEncodeError as exc:
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID") from exc


def _validate_open_query_input(query: object, *, max_query_chars: int) -> str:
    """Validate bounded multilingual natural-language query text and return UTF-8 SHA-256."""
    encoded = _encode_strict_utf8_query(query)
    assert isinstance(query, str)
    if any(_is_disallowed_query_control_char(ch) for ch in query):
        raise ValueError("ACTUAL_PILOT_QUERY_INVALID")
    if len(query) > max_query_chars or len(encoded) > max_query_chars * 4:
        raise ValueError("ACTUAL_PILOT_QUERY_TOO_LONG")
    return hashlib.sha256(encoded).hexdigest()


def _require_open_query_run_budget(run_budget: object | None) -> None:
    if run_budget is None:
        return
    if getattr(run_budget, "allow_open_queries", False) is not True:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    if getattr(run_budget, "query_sha256", None) is not None:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")


def _validate_open_query_authority_scope(
    config: ActualPilotRetrievalConfig,
    queries: Mapping[str, Any],
    run_budget: object | None,
) -> tuple[str | None, int | None]:
    if config.authority_mode != "LOCAL_POLICY":
        raise ValueError("OPEN_QUERY_REQUIRES_LOCAL_POLICY")
    if set(queries) != {"mode", "max_query_chars"} or queries.get("mode") != "OPEN_QUERY_LOCAL_POLICY":
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    max_chars = queries.get("max_query_chars")
    if type(max_chars) is not int or not 1 <= max_chars <= HARD_MAX_OPEN_QUERY_CHARS:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    _require_open_query_run_budget(run_budget)
    return None, min(config.max_query_chars, max_chars)


def _validate_fixed_query_authority_scope(
    queries: Mapping[str, Any],
    run_budget: object | None,
) -> tuple[str | None, int | None]:
    if queries.get("mode") == "OPEN_QUERY_LOCAL_POLICY":
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    expected_query = queries.get("query_sha256")
    if not _is_hex64(expected_query):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    if run_budget is not None and getattr(run_budget, "allow_open_queries", False) is not False:
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    return expected_query, None


def _validate_retrieval_authority_query_scope(
    config: ActualPilotRetrievalConfig,
    payload: Mapping[str, Any],
    run_budget: object | None = None,
) -> tuple[str | None, int | None]:
    """Validate closed retrieval-authority queries block against config.query_scope_mode."""
    queries = payload.get("queries")
    if not isinstance(queries, Mapping):
        raise ValueError("ACTUAL_PILOT_RETRIEVAL_SCOPE_INVALID")
    if config.query_scope_mode == "OPEN_QUERY":
        return _validate_open_query_authority_scope(config, queries, run_budget)
    return _validate_fixed_query_authority_scope(queries, run_budget)


def _parse_utc_timestamp(value: object, *, code: str) -> datetime:
    if type(value) is not str or _ISO_UTC.fullmatch(value) is None:
        raise ValueError(code)
    try:
        return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ValueError(code) from exc


def _validate_operational_status_window(issued: datetime, expires: datetime, now: datetime) -> None:
    if expires <= issued or expires - issued > timedelta(minutes=15):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if issued > now + timedelta(seconds=60):
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if now - issued > timedelta(minutes=5) or expires <= now:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_EXPIRED")


def _validate_live_operational_status(
    status: object,
    *,
    expected_release_sha256: str | None,
    expected_attempt_id: str,
    now_utc: datetime | None = None,
) -> None:
    """Enforce pilot_operational_status validity, freshness, and active state."""
    from .pilot_operational_status import VerifiedOperationalStatus

    if type(status) is not VerifiedOperationalStatus or status.test_only is not False:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    if status.status != "ACTIVE":
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_REVOKED")
    if status.release_sha256 != expected_release_sha256 or status.attempt_id != expected_attempt_id:
        raise ValueError("ACTUAL_PILOT_OPERATIONAL_STATUS_MISMATCH")
    now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
    issued = _parse_utc_timestamp(status.issued_at, code="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    expires = _parse_utc_timestamp(status.expires_at, code="ACTUAL_PILOT_OPERATIONAL_STATUS_INVALID")
    _validate_operational_status_window(issued, expires, now)
