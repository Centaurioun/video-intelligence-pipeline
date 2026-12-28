"""Typed pre-ranking query/gold label construction with a blinded rank boundary."""
from __future__ import annotations
from fractions import Fraction
from typing import Iterable, Mapping, Sequence
from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes, digest_json, opaque_id

FAMILIES = {"APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT"}
PRESENCE = {"POSITIVE", "ABSENT"}
# CANONICAL_CONTRACTS.md §4: the eight typed time domains. Reviewer-declared
# semantic intervals default to SEMANTIC_SECONDS; any other spelling (including
# the non-canonical NORMALIZED_PTS) is rejected rather than coerced.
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
# CANONICAL_CONTRACTS.md §2: the five closed assertion-level evidence classes.
# NOT_OBSERVED is an availability/state marker, never an assertion class.
CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})
DEFAULT_GOLD_EVIDENCE_CLASS = "VISUALLY_OBSERVED"

def label_version_digest(records: Iterable[Mapping]) -> str:
    return digest_bytes(canonical_bytes(sorted((dict(row) for row in records), key=lambda row: str(row.get("query_id", row.get("assertion_id", ""))))))

def _record(kind, payload, prefix):
    row = {"record_id": opaque_id(prefix, payload), "record_type": kind, "record_schema_version": "gate0.v1", "record_digest": "", "payload": payload}
    row["record_digest"] = record_digest(row)
    return row

def build_queries(specs: Iterable[tuple[str, str, tuple[str, str]]], split_by_id: Mapping[str, str], query_version: str) -> tuple[dict, ...]:
    specs = tuple(specs)
    if len(specs) != 40: raise ValueError("expected exactly 40 queries")
    rows = []
    for query_id, text, (family, presence) in specs:
        split = split_by_id.get(query_id)
        if not text or family not in FAMILIES or presence not in PRESENCE or split not in {"DEVELOPMENT", "EVALUATION"}: raise ValueError("invalid query")
        payload = {"query_id": str(query_id), "text": str(text), "family": family, "presence": presence, "split": split, "query_version": query_version, "query_version_digest": digest_json({"query_version": query_version, "query_id": query_id, "text": text, "family": family, "presence": presence, "split": split})}
        rows.append(_record("query", payload, "query"))
    eval_rows = [r for r in rows if r["payload"]["split"] == "EVALUATION"]
    dev_rows = [r for r in rows if r["payload"]["split"] == "DEVELOPMENT"]
    if len(eval_rows) != 32 or len(dev_rows) != 8 or sum(r["payload"]["presence"] == "POSITIVE" for r in eval_rows) != 24: raise ValueError("invalid query cardinality")
    return tuple(sorted(rows, key=lambda row: row["record_id"]))

def _rational(value):
    if isinstance(value, Mapping): return {"numerator": int(value["numerator"]), "denominator": int(value["denominator"])}
    return {"numerator": int(value[0]), "denominator": int(value[1])}

def _exact_rational(value, field: str) -> dict:
    """Reduce a declared uncertainty endpoint to an exact rational pair.

    Only integer components are accepted: ``float``/``bool`` inputs raise so no
    binary floating point can leak into interval or uncertainty evidence
    (CANONICAL_CONTRACTS.md §5).
    """
    if isinstance(value, Mapping):
        if set(value) != {"numerator", "denominator"}: raise ValueError("GOLD_UNCERTAINTY_INVALID")
        numerator, denominator = value["numerator"], value["denominator"]
    elif isinstance(value, (tuple, list)):
        if len(value) != 2: raise ValueError("GOLD_UNCERTAINTY_INVALID")
        numerator, denominator = value[0], value[1]
    else:
        raise ValueError("GOLD_UNCERTAINTY_INVALID")
    for component in (numerator, denominator):
        if isinstance(component, bool) or not isinstance(component, int): raise ValueError("GOLD_UNCERTAINTY_INVALID")
    if denominator == 0: raise ValueError("GOLD_UNCERTAINTY_INVALID")
    reduced = Fraction(numerator, denominator)
    return {"numerator": reduced.numerator, "denominator": reduced.denominator}

def _declared_uncertainty(event: Mapping) -> dict:
    declared = event.get("uncertainty")
    if declared is None: raise ValueError("GOLD_UNCERTAINTY_NOT_DECLARED")
    if not isinstance(declared, Mapping): raise ValueError("GOLD_UNCERTAINTY_INVALID")
    keys = set(declared)
    if keys == {"start", "end"}:
        start, end = declared["start"], declared["end"]
    elif keys == {"lower", "upper"}:
        start, end = declared["lower"], declared["upper"]
    else:
        raise ValueError("GOLD_UNCERTAINTY_INVALID")
    return {"start": _exact_rational(start, "start"), "end": _exact_rational(end, "end")}

def _declared_time_domain(event: Mapping) -> str:
    declared = event.get("time_domain")
    if declared is None: return DEFAULT_GOLD_TIME_DOMAIN
    if not isinstance(declared, str) or declared not in CANONICAL_TIME_DOMAINS:
        raise ValueError("GOLD_TIME_DOMAIN_NOT_CANONICAL")
    return declared

def _declared_evidence_class(event: Mapping) -> str:
    declared = event.get("evidence_class")
    if declared is None: return DEFAULT_GOLD_EVIDENCE_CLASS
    if not isinstance(declared, str) or declared not in CANONICAL_EVIDENCE_CLASSES:
        raise ValueError("GOLD_EVIDENCE_CLASS_NOT_CANONICAL")
    return declared

def _validated_grade(value, field: str = "grade") -> int:
    if isinstance(value, bool):
        raise ValueError(f"invalid {field}")
    if not isinstance(value, int):
        raise ValueError(f"invalid {field}")
    if value not in (0, 1, 2):
        raise ValueError(f"invalid {field}")
    return int(value)

def _assertion_coordinate(value) -> tuple:
    """Reduce a declared coordinate to an exact rational identity pair.

    The gold schema's canonical rational is the ``{numerator, denominator}``
    mapping, while callers may also pass a 2-sequence.  Grouping assertions on
    ``tuple(value)`` conflates every mapping-form interval (the tuple of an
    object is its key names), which could bypass the frozen two-distinct-
    reviewers-per-assertion rule.  Both representations reduce to one exact
    pair; unparsable values keep a distinct raw identity and are still rejected
    by the typed per-event checks below.
    """
    try:
        rational = _exact_rational(value, "coordinate")
    except (TypeError, ValueError, KeyError):
        return ("UNPARSED", repr(value))
    return (rational["numerator"], rational["denominator"])


_REQUIRED_GOLD_EVENT_FIELDS = (
    "query_id", "revision_id", "reviewer_id", "grade",
    "rationale", "stream_index", "start", "end",
)
_CONSISTENT_ADJUDICATED_FIELDS = (
    "stream_index", "time_domain", "evidence_class", "origin",
    "time_base", "uncertainty", "precision", "refinement_eligibility",
)


def _group_gold_events(events: Sequence[Mapping]) -> dict[tuple, list[Mapping]]:
    groups: dict[tuple, list[Mapping]] = {}
    for event in events:
        key = (
            event.get("query_id"),
            event.get("revision_id"),
            _assertion_coordinate(event.get("start")),
            _assertion_coordinate(event.get("end")),
        )
        groups.setdefault(key, []).append(event)
    return groups


def _validate_adjudicated_grade_values(adjudicated_values: Sequence[object]) -> None:
    if not any(val is not None for val in adjudicated_values):
        return
    for val in adjudicated_values:
        if val is None:
            raise ValueError("reviewer disagreement requires consistent adjudication")
        _validated_grade(val, "adjudicated_grade")
    if len(set(adjudicated_values)) != 1:
        raise ValueError("reviewer disagreement requires consistent adjudication")


def _has_consistent_value(values: set[object]) -> bool:
    return len(values) == 1 and None not in values


def _distinct_reviewers(group: Sequence[Mapping]) -> set[str]:
    return {str(event.get("reviewer_id")) for event in group if event.get("reviewer_id")}


def _validate_disagreement_adjudication(first: Mapping, second: Mapping) -> None:
    refs = {first.get("adjudication_ref"), second.get("adjudication_ref")}
    if not _has_consistent_value(refs):
        raise ValueError("reviewer disagreement requires consistent adjudication")
    adjudicated = {first.get("adjudicated_grade"), second.get("adjudicated_grade")}
    if not _has_consistent_value(adjudicated):
        raise ValueError("reviewer disagreement requires consistent adjudication")


def _validate_gold_pair(group: Sequence[Mapping]) -> None:
    if len(group) != 2 or len(_distinct_reviewers(group)) != 2:
        raise ValueError("exactly two distinct reviewers required per assertion")
    first, second = group
    _validate_adjudicated_grade_values((first.get("adjudicated_grade"), second.get("adjudicated_grade")))
    if len({first.get("grade"), second.get("grade")}) > 1:
        _validate_disagreement_adjudication(first, second)


def _build_gold_event_record(event: Mapping, query_map: Mapping[str, dict], label_version: str) -> dict:
    if any(field not in event for field in _REQUIRED_GOLD_EVENT_FIELDS):
        raise ValueError("reviewer and typed gold fields required")
    query = query_map.get(event["query_id"])
    if query is None:
        raise ValueError("typed query/gold join failed")
    if query["split"] != "EVALUATION":
        raise ValueError("gold labels require evaluation query")
    grade = _validated_grade(event["grade"], "grade")
    payload = {
        "assertion_id": opaque_id("assertion", event),
        "interval_id": opaque_id("interval", {
            "query_id": event["query_id"],
            "revision_id": event["revision_id"],
            "start": _assertion_coordinate(event["start"]),
            "end": _assertion_coordinate(event["end"]),
        }),
        "query_id": event["query_id"],
        "revision_id": event["revision_id"],
        "reviewer_id": event["reviewer_id"],
        "grade": grade,
        "rationale": str(event["rationale"]),
        "label_version": label_version,
        "review_status": event.get("review_status", "UNREVIEWED"),
        "evidence_class": _declared_evidence_class(event),
        "stream_index": int(event["stream_index"]),
        "time_domain": _declared_time_domain(event),
        "origin": _rational(event.get("origin", (0, 1))),
        "start": _rational(event["start"]),
        "end": _rational(event["end"]),
        "uncertainty": _declared_uncertainty(event),
        "time_base": event.get("time_base", {"numerator": 1, "denominator": 1}),
        "endpoint_semantics": "HALF_OPEN",
        "precision": event.get("precision", "semantic-interval"),
        "producer_attempt_id": event.get("producer_attempt_id", opaque_id("attempt", label_version)),
        "refinement_eligibility": event.get("refinement_eligibility", "INELIGIBLE"),
    }
    if event.get("adjudication_ref") is not None:
        payload["adjudication_ref"] = str(event["adjudication_ref"])
    return _record("gold_event", payload, "gold")


def _validated_gold_groups(events: Iterable[Mapping], queries: Iterable[dict], label_version: str, *, reviewer_count: int = 2) -> list[tuple[list[Mapping], list[dict]]]:
    query_map = {r["payload"]["query_id"]: r["payload"] for r in queries}
    if reviewer_count != 2:
        raise ValueError("exactly two independent reviewers required")
    event_rows = tuple(events)
    if not event_rows:
        raise ValueError("gold event set cannot be empty")
    validated_groups: list[tuple[list[Mapping], list[dict]]] = []
    for group in _group_gold_events(event_rows).values():
        _validate_gold_pair(group)
        pair_records = [_build_gold_event_record(event, query_map, label_version) for event in group]
        validated_groups.append((group, pair_records))
    return validated_groups


def build_gold_events(events: Iterable[Mapping], queries: Iterable[dict], label_version: str, *, reviewer_count: int = 2) -> tuple[dict, ...]:
    rows = [record for _, pair_records in _validated_gold_groups(events, queries, label_version, reviewer_count=reviewer_count) for record in pair_records]
    return tuple(sorted(rows, key=lambda row: row["record_id"]))


def _validate_consistent_pair_metadata(first: Mapping, second: Mapping) -> None:
    for field in _CONSISTENT_ADJUDICATED_FIELDS:
        if first[field] != second[field]:
            raise ValueError(f"inconsistent reviewer {field} across adjudicated pair")


def _resolve_adjudication_metadata(group: Sequence[Mapping], first: Mapping) -> tuple[int, str | None]:
    adjudicated_grade = group[0].get("adjudicated_grade")
    resolved_grade = _validated_grade(adjudicated_grade, "adjudicated_grade") if adjudicated_grade is not None else int(first["grade"])
    refs = {event.get("adjudication_ref") for event in group if event.get("adjudication_ref") is not None}
    if len(refs) > 1:
        raise ValueError("reviewer disagreement requires consistent adjudication")
    return resolved_grade, (str(next(iter(refs))) if refs else None)


def build_adjudicated_gold_events(events: Iterable[Mapping], queries: Iterable[dict], label_version: str, *, reviewer_count: int = 2) -> tuple[dict, ...]:
    rows = []
    for group, pair_records in _validated_gold_groups(events, queries, label_version, reviewer_count=reviewer_count):
        first = pair_records[0]["payload"]
        _validate_consistent_pair_metadata(first, pair_records[1]["payload"])
        resolved_grade, adjudication_ref = _resolve_adjudication_metadata(group, first)
        source_assertion_ids = sorted(record["payload"]["assertion_id"] for record in pair_records)
        base_payload = {
            "interval_id": first["interval_id"],
            "query_id": first["query_id"],
            "revision_id": first["revision_id"],
            "grade": resolved_grade,
            "label_version": label_version,
            "evidence_class": first["evidence_class"],
            "source_assertion_ids": source_assertion_ids,
            "stream_index": first["stream_index"],
            "time_domain": first["time_domain"],
            "origin": first["origin"],
            "start": first["start"],
            "end": first["end"],
            "uncertainty": first["uncertainty"],
            "time_base": first["time_base"],
            "endpoint_semantics": "HALF_OPEN",
            "precision": first["precision"],
            "producer_attempt_id": first["producer_attempt_id"],
            "refinement_eligibility": first["refinement_eligibility"],
        }
        if adjudication_ref is not None:
            base_payload["adjudication_ref"] = adjudication_ref
        payload = {"adjudicated_event_id": opaque_id("adjudicated", base_payload), **base_payload}
        rows.append(_record("adjudicated_gold_event", payload, "adjgold"))
    return tuple(sorted(rows, key=lambda row: row["record_id"]))

def ranking_inputs(queries: Iterable[dict]) -> dict:
    return {"queries": tuple({key: row["payload"][key] for key in ("query_id", "text", "query_version", "query_version_digest")} for row in queries)}
