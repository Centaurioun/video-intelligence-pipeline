"""Closed JSON Schema tests for schemas/gate0/adjudicated_gold_events.json."""
from __future__ import annotations

import json
from pathlib import Path

import jsonschema

from gate0.labels import build_adjudicated_gold_events, build_queries

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = json.loads((ROOT / "schemas/gate0/adjudicated_gold_events.json").read_text(encoding="utf-8"))
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)

CANONICAL_EVIDENCE_CLASSES = (
    "MEASURED",
    "MATCHED",
    "VISUALLY_OBSERVED",
    "AUDIO_OBSERVED",
    "EDITORIAL_INFERENCE",
)


def _queries() -> tuple[dict, ...]:
    specs = (
        [(f"q{i}", f"query {i}", ("APPEARANCE", "POSITIVE")) for i in range(24)]
        + [(f"a{i}", f"absent {i}", ("VISIBLE_ACTION", "ABSENT")) for i in range(8)]
        + [(f"d{i}", f"dev {i}", ("INTERACTION", "POSITIVE")) for i in range(8)]
    )
    split = {
        **{f"q{i}": "EVALUATION" for i in range(24)},
        **{f"a{i}": "EVALUATION" for i in range(8)},
        **{f"d{i}": "DEVELOPMENT" for i in range(8)},
    }
    return build_queries(specs, split, "q-v1")


def _event(reviewer_id: str, **overrides: object) -> dict:
    event: dict[str, object] = {
        "query_id": "q0",
        "revision_id": "r1",
        "reviewer_id": reviewer_id,
        "grade": 2,
        "rationale": "visible",
        "stream_index": 0,
        "start": (0, 1),
        "end": (4, 1),
        "uncertainty": {
            "start": {"numerator": 0, "denominator": 1},
            "end": {"numerator": 0, "denominator": 1},
        },
    }
    event.update(overrides)
    return event


def _producer_record(**overrides: object) -> dict:
    records = build_adjudicated_gold_events(
        [_event("u1", **overrides), _event("u2", **overrides)],
        _queries(),
        "gold-v1",
    )
    assert len(records) == 1
    return records[0]


def _errors(record: dict) -> list[jsonschema.ValidationError]:
    return list(VALIDATOR.iter_errors(record))


def test_producer_adjudicated_gold_record_matches_closed_schema():
    record = _producer_record()
    assert record["record_type"] == "adjudicated_gold_event"
    assert len(record["payload"]["source_assertion_ids"]) == 2
    assert _errors(record) == []


def test_producer_disagreement_adjudicated_gold_record_matches_closed_schema():
    records = build_adjudicated_gold_events(
        [
            _event("u1", grade=2, adjudicated_grade=0, adjudication_ref="adj_ref_1"),
            _event("u2", grade=0, adjudicated_grade=0, adjudication_ref="adj_ref_1"),
        ],
        _queries(),
        "gold-v1",
    )
    assert len(records) == 1
    assert records[0]["payload"]["grade"] == 0
    assert records[0]["payload"]["adjudication_ref"] == "adj_ref_1"
    assert _errors(records[0]) == []


def test_adjudicated_schema_enforces_source_assertion_ids_and_evidence_class():
    record = _producer_record()
    for bad_sources in (
        [],
        ["assertion_1"],
        ["assertion_1", "assertion_1"],
        ["assertion_1", "assertion_2", "assertion_3"],
    ):
        bad = json.loads(json.dumps(record))
        bad["payload"]["source_assertion_ids"] = bad_sources
        assert _errors(bad), bad_sources

    for ev_class in CANONICAL_EVIDENCE_CLASSES:
        good = json.loads(json.dumps(record))
        good["payload"]["evidence_class"] = ev_class
        assert _errors(good) == [], ev_class

    for bad_class in ("NOT_OBSERVED", "UNKNOWN", ""):
        bad = json.loads(json.dumps(record))
        bad["payload"]["evidence_class"] = bad_class
        assert _errors(bad), bad_class

    extra = json.loads(json.dumps(record))
    extra["payload"]["reviewer_id"] = "u1"
    assert _errors(extra)
