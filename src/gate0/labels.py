"""Typed pre-ranking query/gold label construction with a blinded rank boundary."""
from __future__ import annotations
from typing import Iterable, Mapping
from gate0.canonical_json import canonical_bytes
from gate0.contracts.types import record_digest
from gate0.identity import digest_bytes, digest_json, opaque_id

FAMILIES = {"APPEARANCE", "VISIBLE_ACTION", "INTERACTION", "SCENE_COMPOSITION_CAMERA_MOVEMENT"}
PRESENCE = {"POSITIVE", "ABSENT"}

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
    if reviewer_count < 2: raise ValueError("two independent reviewers required")
    events = tuple(events)
    if events and len({str(event.get("reviewer_id")) for event in events if event.get("reviewer_id")}) < 2:
        raise ValueError("two independent reviewers required")
    rows = []
    for event in events:
        required = ("query_id", "revision_id", "reviewer_id", "grade", "rationale", "stream_index", "start", "end")
        if any(key not in event for key in required): raise ValueError("reviewer and typed gold fields required")
        query = query_map.get(event["query_id"])
        if query is None: raise ValueError("typed query/gold join failed")
        if query["split"] != "EVALUATION": raise ValueError("gold labels require evaluation query")
        if event["grade"] not in (0, 1, 2): raise ValueError("invalid grade")
        payload = {"assertion_id": opaque_id("assertion", event), "interval_id": opaque_id("interval", {"query_id": event["query_id"], "revision_id": event["revision_id"], "start": event["start"], "end": event["end"]}), "query_id": event["query_id"], "revision_id": event["revision_id"], "reviewer_id": event["reviewer_id"], "grade": int(event["grade"]), "rationale": str(event["rationale"]), "label_version": label_version, "review_status": event.get("review_status", "UNREVIEWED"), "evidence_class": event.get("evidence_class", "VISUALLY_OBSERVED"), "stream_index": int(event["stream_index"]), "time_domain": event.get("time_domain", "SOURCE_PTS"), "origin": _rational(event.get("origin", (0, 1))), "start": _rational(event["start"]), "end": _rational(event["end"]), "time_base": event.get("time_base", {"numerator": 1, "denominator": 1}), "endpoint_semantics": "HALF_OPEN", "precision": event.get("precision", "semantic-interval"), "producer_attempt_id": event.get("producer_attempt_id", opaque_id("attempt", label_version)), "refinement_eligibility": event.get("refinement_eligibility", "INELIGIBLE")}
        rows.append(_record("gold_event", payload, "gold"))
    return tuple(sorted(rows, key=lambda row: row["record_id"]))

def ranking_inputs(queries: Iterable[dict]) -> dict:
    return {"queries": tuple(queries), "labels_access": "FORBIDDEN"}
