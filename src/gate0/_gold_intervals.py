"""Exact rational and typed-interval helpers shared by Gate-0 labels and evaluation."""
from __future__ import annotations

from fractions import Fraction
from typing import Any, Mapping

from gate0._gold_rationals import is_exact_int, optional_rational, parse_exact_rational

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


def _default_stream_index(required: bool) -> int:
    if required:
        raise ValueError("reviewer and typed gold fields required")
    return 0


def validate_stream_index(event: Mapping[str, Any], *, required: bool = False) -> int:
    if "stream_index" not in event:
        return _default_stream_index(required)
    value = event["stream_index"]
    if not is_exact_int(value) or value < 0:
        raise ValueError("invalid gold stream_index")
    return value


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


def _parse_candidate_rational(candidate: Mapping[str, Any], key: str, *, positive: bool = False) -> Fraction:
    try:
        return parse_exact_rational(candidate[key], field=f"candidate {key}", positive=positive)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"candidate {key} evidence is invalid protocol") from exc


def _candidate_meta(candidate: Mapping[str, Any]) -> tuple[Fraction, Fraction]:
    mapping_ref = candidate.get("mapping_ref")
    if not isinstance(mapping_ref, str) or not mapping_ref:
        raise ValueError("candidate mapping/origin/time-base evidence is required")
    return (
        _parse_candidate_rational(candidate, "origin"),
        _parse_candidate_rational(candidate, "time_base", positive=True),
    )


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
    c_domain = validate_time_domain(candidate)
    g_origin = optional_rational(gold, "origin", Fraction(0, 1))
    g_time_base = optional_rational(gold, "time_base", _UNIT_TIME_BASE, positive=True)
    c_coord = (validate_stream_index(candidate), c_domain, c_origin)
    g_coord = (validate_stream_index(gold), validate_time_domain(gold), g_origin)
    if c_coord != g_coord:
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
