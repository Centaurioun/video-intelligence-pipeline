"""Typed pre-ranking query/gold label construction with a blinded rank boundary."""
from __future__ import annotations
from typing import Iterable, Mapping
from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes, digest_json, opaque_id

FAMILIES = {"APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT"}
PRESENCE = {"POSITIVE", "ABSENT"}

# Single frozen authority for the assertion-level evidence-class vocabulary
# (AGENTS.md items 6/13, schemas/gate0/gold_events.json evidence_class enum).
# NOT_OBSERVED is an availability/STATUS marker and is NEVER an evidence class,
# so it is deliberately absent here and is refused by name below.
CANONICAL_EVIDENCE_CLASSES = frozenset({
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
})

# Status marker that the field is not allowed to carry; named so the refusal is
# self-describing rather than a bare "invalid value".
NOT_OBSERVED_STATUS = "NOT_OBSERVED"


class EvidenceClassError(ValueError):
    """A gold event carried no usable assertion-level evidence class."""


def _required_evidence_class(event: Mapping) -> str:
    """Fail closed on a missing/unknown/status evidence class; never default one.

    ``build_gold_events`` must not fabricate an observation the reviewer never
    made, so there is no default: an absent field is a refusal, not a class.
    The refusal is deterministic for a given input (it depends only on the
    field's presence and value, never on mapping order or wall-clock) and names
    both the field and the offending value.
    """
    permitted = sorted(CANONICAL_EVIDENCE_CLASSES)
    tail = (
        f"permitted assertion-level evidence classes are exactly {permitted}; "
        f"{NOT_OBSERVED_STATUS} is an availability/status marker, never an evidence class"
    )
    if "evidence_class" not in event:
        raise EvidenceClassError(f"missing evidence_class: field='evidence_class' value=None; {tail}")
    value = event["evidence_class"]
    if type(value) is not str:
        # Non-str values are reported by type, not repr, so the message cannot
        # vary with object identity/address for the same input.
        raise EvidenceClassError(
            f"unsupported evidence_class: field='evidence_class' value=<{type(value).__name__}>; {tail}"
        )
    if value not in CANONICAL_EVIDENCE_CLASSES:
        raise EvidenceClassError(f"unsupported evidence_class: field='evidence_class' value={value!r}; {tail}")
    return value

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

def build_gold_events(events: Iterable[Mapping], queries: Iterable[dict], label_version: str, *, reviewer_count: int = 2) -> tuple[dict, ...]:
    query_map = {r["payload"]["query_id"]: r["payload"] for r in queries}
    if reviewer_count != 2: raise ValueError("exactly two independent reviewers required")
    events = tuple(events)
    if not events:
        raise ValueError("gold event set cannot be empty")
    groups = {}
    for event in events:
        key = (event.get("query_id"), event.get("revision_id"), tuple(event.get("start", ())), tuple(event.get("end", ())))
        groups.setdefault(key, []).append(event)
    for key, group in groups.items():
        reviewers = {str(event.get("reviewer_id")) for event in group if event.get("reviewer_id")}
        if len(group) != 2 or len(reviewers) != 2:
            raise ValueError("exactly two distinct reviewers required per assertion")
        grades = {event.get("grade") for event in group}
        if len(grades) > 1:
            refs = {event.get("adjudication_ref") for event in group}
            adjudicated = {event.get("adjudicated_grade") for event in group}
            if len(refs) != 1 or None in refs or len(adjudicated) != 1 or None in adjudicated:
                raise ValueError("reviewer disagreement requires consistent adjudication")
    rows = []
    for event in events:
        required = ("query_id", "revision_id", "reviewer_id", "grade", "rationale", "stream_index", "start", "end")
        if any(key not in event for key in required): raise ValueError("reviewer and typed gold fields required")
        query = query_map.get(event["query_id"])
        if query is None: raise ValueError("typed query/gold join failed")
        if query["split"] != "EVALUATION": raise ValueError("gold labels require evaluation query")
        if event["grade"] not in (0, 1, 2): raise ValueError("invalid grade")
        evidence_class = _required_evidence_class(event)
        payload = {"assertion_id": opaque_id("assertion", event), "interval_id": opaque_id("interval", {"query_id": event["query_id"], "revision_id": event["revision_id"], "start": event["start"], "end": event["end"]}), "query_id": event["query_id"], "revision_id": event["revision_id"], "reviewer_id": event["reviewer_id"], "grade": int(event["grade"]), "rationale": str(event["rationale"]), "label_version": label_version, "review_status": event.get("review_status", "UNREVIEWED"), "evidence_class": evidence_class, "stream_index": int(event["stream_index"]), "time_domain": event.get("time_domain", "SOURCE_PTS"), "origin": _rational(event.get("origin", (0, 1))), "start": _rational(event["start"]), "end": _rational(event["end"]), "time_base": event.get("time_base", {"numerator": 1, "denominator": 1}), "endpoint_semantics": "HALF_OPEN", "precision": event.get("precision", "semantic-interval"), "producer_attempt_id": event.get("producer_attempt_id", opaque_id("attempt", label_version)), "refinement_eligibility": event.get("refinement_eligibility", "INELIGIBLE")}
        if event.get("adjudication_ref") is not None:
            payload["adjudication_ref"] = str(event["adjudication_ref"])
        rows.append(_record("gold_event", payload, "gold"))
    return tuple(sorted(rows, key=lambda row: row["record_id"]))

def ranking_inputs(queries: Iterable[dict]) -> dict:
    return {"queries": tuple({key: row["payload"][key] for key in ("query_id", "text", "query_version", "query_version_digest")} for row in queries)}
