"""Shared Gate-0 gold validation, adjudication resolution, and interval matching.

Both ``gate0.labels`` (construction) and ``gate0.evaluation`` (post-ranking
evaluation) import this module so they enforce one contract without breaking
the label firewall between evaluation and label/ranker modules.

Authority limitation (gate0.v1):
    ``adjudication_ref`` is validated against the canonical opaque-ID syntax,
    paired completeness, disagreement-only override rules, and 1-to-1
    assertion-group binding.  Because ``gate0.v1`` has no separate signed
    adjudication artifact or trust service, a syntactically valid reference
    cannot cryptographically authenticate adjudicator identity.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from gate0._gold_intervals import (
    CANONICAL_TIME_DOMAINS,
    DEFAULT_GOLD_TIME_DOMAIN,
    HALF_OPEN,
    gold_group_key,
    intervals_intersect,
    is_exact_int,
    validate_endpoint_semantics,
    validate_stream_index,
    validate_time_domain,
)
from gate0.identity import validate_opaque_id

__all__ = [
    "CANONICAL_EVIDENCE_CLASSES",
    "CANONICAL_TIME_DOMAINS",
    "DEFAULT_GOLD_EVIDENCE_CLASS",
    "DEFAULT_GOLD_TIME_DOMAIN",
    "HALF_OPEN",
    "gold_group_key",
    "intervals_intersect",
    "resolve_gold_events",
    "validate_adjudication_ref",
    "validate_endpoint_semantics",
    "validate_evidence_class",
    "validate_grade",
    "validate_stream_index",
    "validate_time_domain",
]

CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})
DEFAULT_GOLD_EVIDENCE_CLASS = "VISUALLY_OBSERVED"

_GoldEntry = tuple[Mapping[str, Any], int, int | None, str | None]


def validate_grade(value: Any, field: str) -> int:
    if not is_exact_int(value) or value not in (0, 1, 2):
        raise ValueError(f"invalid {field}")
    return value


def validate_evidence_class(event: Mapping[str, Any]) -> str:
    if "evidence_class" not in event:
        return DEFAULT_GOLD_EVIDENCE_CLASS
    declared = event["evidence_class"]
    if not isinstance(declared, str) or declared not in CANONICAL_EVIDENCE_CLASSES:
        raise ValueError("GOLD_EVIDENCE_CLASS_NOT_CANONICAL")
    return declared


def validate_adjudication_ref(value: Any) -> str:
    try:
        validate_opaque_id(value)
    except ValueError as exc:
        raise ValueError("invalid adjudication_ref") from exc
    return value


def _parse_gold_entry(
    event: Mapping[str, Any], *, require_two_reviewers: bool, allow_numeric: bool
) -> tuple[tuple[Any, ...], _GoldEntry]:
    if "grade" not in event:
        raise ValueError("reviewer and typed gold fields required")
    raw_grade = validate_grade(event["grade"], "grade")
    validate_evidence_class(event)
    adj_grade = validate_grade(event["adjudicated_grade"], "adjudicated_grade") if "adjudicated_grade" in event else None
    adj_ref = validate_adjudication_ref(event["adjudication_ref"]) if "adjudication_ref" in event else None
    key = gold_group_key(event, allow_numeric=allow_numeric, require_stream=require_two_reviewers)
    return key, (event, raw_grade, adj_grade, adj_ref)


def _validate_interval_ids(group: list[_GoldEntry]) -> None:
    ids = {event["interval_id"] for event, _, _, _ in group if event.get("interval_id") is not None}
    if len(ids) > 1:
        raise ValueError("contradictory interval_id in gold group")


def _needs_two_reviewers(group: list[_GoldEntry], require_two_reviewers: bool) -> bool:
    if require_two_reviewers or len(group) != 1:
        return True
    event, _, adj_grade, adj_ref = group[0]
    if "reviewer_id" in event:
        return True
    return adj_grade is not None or adj_ref is not None


def _reviewer_id_for(event: Mapping[str, Any]) -> str:
    reviewer_id = event.get("reviewer_id")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip():
        raise ValueError("exactly two distinct reviewers required per assertion")
    return reviewer_id


def _validate_group_reviewers(group: list[_GoldEntry], require_two_reviewers: bool) -> None:
    if not _needs_two_reviewers(group, require_two_reviewers):
        return
    reviewers = {_reviewer_id_for(event) for event, _, _, _ in group}
    if len(group) != 2 or len(reviewers) != 2:
        raise ValueError("exactly two distinct reviewers required per assertion")


def _extract_single(values: set[Any]) -> Any:
    if len(values) != 1 or None in values:
        raise ValueError("reviewer disagreement requires consistent adjudication")
    return next(iter(values))


def _bind_adjudication_ref(
    ref: str, key: tuple[Any, ...], bound_refs: dict[str, tuple[Any, ...]]
) -> None:
    existing = bound_refs.get(ref)
    if existing is not None and existing != key:
        raise ValueError("adjudication_ref bound to multiple gold assertions")
    bound_refs[ref] = key


def _resolve_agreed_group(
    key: tuple[Any, ...],
    raw_grade: int,
    adj_grades: set[int | None],
    adj_refs: set[str | None],
    bound_refs: dict[str, tuple[Any, ...]],
) -> int:
    if adj_grades == {None} and adj_refs == {None}:
        return raw_grade
    adj_grade = _extract_single(adj_grades)
    ref = _extract_single(adj_refs)
    if adj_grade != raw_grade:
        raise ValueError("unanimous raw grades cannot be overridden by unauthenticated adjudication")
    _bind_adjudication_ref(ref, key, bound_refs)
    return adj_grade


def _resolve_group_grade(
    key: tuple[Any, ...], group: list[_GoldEntry], bound_refs: dict[str, tuple[Any, ...]]
) -> int:
    raw_grades = {raw for _, raw, _, _ in group}
    adj_grades = {adj for _, _, adj, _ in group}
    adj_refs = {ref for _, _, _, ref in group}
    if len(raw_grades) > 1:
        effective = _extract_single(adj_grades)
        _bind_adjudication_ref(_extract_single(adj_refs), key, bound_refs)
        return effective
    return _resolve_agreed_group(key, next(iter(raw_grades)), adj_grades, adj_refs, bound_refs)


def resolve_gold_events(
    gold_events: Iterable[Mapping[str, Any]],
    *,
    require_two_reviewers: bool = True,
    allow_numeric: bool = False,
) -> tuple[tuple[Mapping[str, Any], int], ...]:
    events = tuple(gold_events)
    if not events:
        return ()
    groups: dict[tuple[Any, ...], list[_GoldEntry]] = {}
    ordered_keys: list[tuple[Any, ...]] = []
    for event in events:
        key, entry = _parse_gold_entry(
            event, require_two_reviewers=require_two_reviewers, allow_numeric=allow_numeric
        )
        if key not in groups:
            groups[key] = []
            ordered_keys.append(key)
        groups[key].append(entry)
    bound_refs: dict[str, tuple[Any, ...]] = {}
    resolved: list[tuple[Mapping[str, Any], int]] = []
    for key in ordered_keys:
        group = groups[key]
        _validate_interval_ids(group)
        _validate_group_reviewers(group, require_two_reviewers)
        effective_grade = _resolve_group_grade(key, group, bound_refs)
        resolved.extend((row, effective_grade) for row, _, _, _ in group)
    return tuple(resolved)
