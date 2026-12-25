"""Exact rational and typed-interval helpers shared by Gate-0 labels and evaluation."""
from __future__ import annotations

from fractions import Fraction
import math
from typing import Any, Mapping

CANONICAL_TIME_DOMAINS = frozenset({
    "SEMANTIC_SECONDS",
    "TECHNICAL_WINDOW",
    "MATCHED_OFFSET",
    "SOURCE_PTS",
    "SOURCE_FRAME",
    "PROXY_TIME",
    "TIMELINE_TIME",
    "RENDERED_OUTPUT",
})
DEFAULT_GOLD_TIME_DOMAIN = "SEMANTIC_SECONDS"
HALF_OPEN = "HALF_OPEN"
_UNIT_TIME_BASE = Fraction(1, 1)


def is_exact_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_time_domain(event: Mapping[str, Any]) -> str:
    declared = event.get("time_domain")
    if declared is None:
        return DEFAULT_GOLD_TIME_DOMAIN
    if not isinstance(declared, str) or declared not in CANONICAL_TIME_DOMAINS:
        raise ValueError("GOLD_TIME_DOMAIN_NOT_CANONICAL")
    return declared


def validate_endpoint_semantics(event: Mapping[str, Any]) -> str:
    declared = event.get("endpoint_semantics")
    if declared is None:
        return HALF_OPEN
    if declared != HALF_OPEN:
        raise ValueError("GOLD_ENDPOINT_SEMANTICS_INVALID")
    return HALF_OPEN


def validate_stream_index(event: Mapping[str, Any], *, required: bool = False) -> int:
    if "stream_index" not in event:
        if required:
            raise ValueError("reviewer and typed gold fields required")
        return 0
    value = event["stream_index"]
    if not is_exact_int(value) or value < 0:
        raise ValueError("invalid gold stream_index")
    return value


def _parse_rational_pair(numerator: Any, denominator: Any, field: str, positive: bool) -> Fraction:
    if not is_exact_int(numerator) or not is_exact_int(denominator):
        raise ValueError(f"{field} must be an exact rational number")
    if denominator <= 0:
        raise ValueError(f"{field} denominator must be positive")
    result = Fraction(numerator, denominator)
    if positive and result <= 0:
        raise ValueError(f"{field} must be positive")
    return result


def _parse_numeric(value: Any, field: str, positive: bool) -> Fraction:
    if is_exact_int(value):
        result = Fraction(value)
    elif isinstance(value, float) and math.isfinite(value):
        result = Fraction(value)
    else:
        raise ValueError(f"{field} must be an exact rational number")
    if positive and result <= 0:
        raise ValueError(f"{field} must be positive")
    return result


def parse_exact_rational(
    value: Any, *, field: str, allow_numeric: bool = False, positive: bool = False
) -> Fraction:
    if isinstance(value, Mapping):
        if set(value) != {"numerator", "denominator"}:
            raise ValueError(f"{field} must be an exact rational object")
        return _parse_rational_pair(value["numerator"], value["denominator"], field, positive)
    if isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise ValueError(f"{field} must be an exact rational pair")
        return _parse_rational_pair(value[0], value[1], field, positive)
    if not allow_numeric:
        raise ValueError(f"{field} must be an exact rational number")
    return _parse_numeric(value, field, positive)


def optional_rational(
    event: Mapping[str, Any], key: str, default: Fraction, *, positive: bool = False
) -> Fraction:
    raw = event.get(key)
    if raw is None:
        return default
    return parse_exact_rational(raw, field=f"gold {key}", positive=positive)


def gold_group_key(
    event: Mapping[str, Any], *, allow_numeric: bool = False, require_stream: bool = False
) -> tuple[Any, ...]:
    stream_index = validate_stream_index(event, required=require_stream)
    time_domain = validate_time_domain(event)
    endpoint_semantics = validate_endpoint_semantics(event)
    try:
        origin = optional_rational(event, "origin", Fraction(0, 1))
        time_base = optional_rational(event, "time_base", _UNIT_TIME_BASE, positive=True)
        start = parse_exact_rational(event["start"], field="gold interval start", allow_numeric=allow_numeric)
        end = parse_exact_rational(event["end"], field="gold interval end", allow_numeric=allow_numeric)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("gold interval evidence is invalid protocol") from exc
    return (
        event.get("query_id"),
        event.get("revision_id"),
        stream_index,
        time_domain,
        origin,
        time_base,
        endpoint_semantics,
        start,
        end,
    )


def _candidate_meta(candidate: Mapping[str, Any]) -> tuple[Fraction, Fraction]:
    mapping_ref = candidate.get("mapping_ref")
    if not isinstance(mapping_ref, str) or not mapping_ref:
        raise ValueError("candidate mapping/origin/time-base evidence is required")
    try:
        c_origin = parse_exact_rational(candidate["origin"], field="candidate origin")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("candidate origin evidence is invalid protocol") from exc
    try:
        c_time_base = parse_exact_rational(candidate["time_base"], field="candidate time_base", positive=True)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("candidate time_base evidence is invalid protocol") from exc
    return c_origin, c_time_base


def _parse_uncertainty_bound(uncertainty: Mapping[str, Any], key: str) -> Fraction:
    try:
        value = parse_exact_rational(uncertainty[key], field=f"gold uncertainty {key}", allow_numeric=True)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("gold uncertainty evidence is invalid protocol") from exc
    if value < 0:
        raise ValueError("gold uncertainty evidence is invalid protocol")
    return value


def _gold_uncertainty(gold: Mapping[str, Any]) -> tuple[Fraction, Fraction]:
    uncertainty = gold.get("uncertainty")
    if not isinstance(uncertainty, Mapping) or not uncertainty:
        raise ValueError("gold uncertainty evidence is required")
    if set(uncertainty) != {"start", "end"}:
        raise ValueError("gold uncertainty evidence is invalid protocol")
    return _parse_uncertainty_bound(uncertainty, "start"), _parse_uncertainty_bound(uncertainty, "end")


def _time_base_compatible(domain: str, c_time_base: Fraction, g_time_base: Fraction) -> bool:
    if c_time_base == g_time_base:
        return True
    return domain == DEFAULT_GOLD_TIME_DOMAIN and g_time_base == _UNIT_TIME_BASE


def _coordinates_compatible(
    candidate: Mapping[str, Any], gold: Mapping[str, Any], c_origin: Fraction, c_time_base: Fraction
) -> bool:
    validate_endpoint_semantics(candidate)
    validate_endpoint_semantics(gold)
    if validate_stream_index(candidate) != validate_stream_index(gold):
        return False
    c_domain = validate_time_domain(candidate)
    if c_domain != validate_time_domain(gold):
        return False
    g_origin = optional_rational(gold, "origin", Fraction(0, 1))
    g_time_base = optional_rational(gold, "time_base", _UNIT_TIME_BASE, positive=True)
    if c_origin != g_origin:
        return False
    return _time_base_compatible(c_domain, c_time_base, g_time_base)


def intervals_intersect(candidate: Mapping[str, Any], gold: Mapping[str, Any]) -> bool:
    c_origin, c_time_base = _candidate_meta(candidate)
    u_start, u_end = _gold_uncertainty(gold)
    if not _coordinates_compatible(candidate, gold, c_origin, c_time_base):
        return False
    try:
        c_start = parse_exact_rational(candidate["start"], field="candidate interval start", allow_numeric=True)
        c_end = parse_exact_rational(candidate["end"], field="candidate interval end", allow_numeric=True)
        g_start = parse_exact_rational(gold["start"], field="gold interval start", allow_numeric=True) - u_start
        g_end = parse_exact_rational(gold["end"], field="gold interval end", allow_numeric=True) + u_end
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("candidate/gold interval evidence is invalid protocol") from exc
    return max(c_start, g_start) < min(c_end, g_end)
