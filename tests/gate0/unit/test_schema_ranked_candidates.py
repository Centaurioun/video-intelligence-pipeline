"""Closed-schema contract tests for ``schemas/gate0/ranked_candidates.json`` (D1).

Authority: ``docs/implementation-spec-v1.1.md`` §3:84 ("Query/arm/window/
representation, finite score, rank, total-order key, coverage/status"),
§3:93-99 (technical windows are canonical ``window_sample_manifest.jsonl``
records, never a duplicated logical record), §5:178-181 (primary ranking
tuple), §9.2 closed record matrix; ``contract-owner-proposal.md`` D1.
Owner decision A: an explicit ``arm_id`` is carried on the ranking record and
the metadata arm is never dressed up as a model descriptor.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

from gate0.contracts.types import ARTIFACT_TYPES

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = json.loads((ROOT / "schemas/gate0/ranked_candidates.json").read_text(encoding="utf-8"))
PAYLOAD = SCHEMA["$defs"]["payload"]

# Contract-mandated payload fields: spec §9.2 ranked_candidate (candidate_id,
# query_id, representation_id, score_status, coverage_status, gold_accessed;
# score/rank/tie_key are optional there) plus the Owner-approved explicit
# identity additions arm_id/window_id (plan D1).  The duplicated interval
# coordinates the producer also emits (revision_id, start, end, mapping_ref,
# origin, time_base, input_artifact_refs) are §9.2-unlisted implementation
# extras: they stay accepted for provenance but are NOT required, because
# requiring them would freeze an unapproved contract delta (independent review
# F2, 2026-10-25).
REQUIRED_PAYLOAD = {
    "candidate_id", "query_id", "arm_id", "representation_id", "window_id",
    "score_status", "coverage_status", "gold_accessed",
}
OPTIONAL_OBSERVED_PAYLOAD = {
    "score", "rank", "tie_key", "interval_ref", "revision_id", "start", "end",
    "mapping_ref", "origin", "time_base", "input_artifact_refs",
}


def _validator(subschema: dict) -> Draft202012Validator:
    root = {"$defs": SCHEMA["$defs"]}
    root.update(subschema)
    return Draft202012Validator(root)


def _payload(**overrides: object) -> dict:
    payload = {
        "candidate_id": "representation_abc",
        "query_id": "query_appearance_01",
        "arm_id": "metadata-floor",
        "representation_id": "representation_abc",
        "revision_id": "rev_eval_sunrise",
        "window_id": "rev_eval_sunrise_window_0",
        "start": {"numerator": 0, "denominator": 1},
        "end": {"numerator": 4, "denominator": 1},
        "score": 0.71,
        "score_status": "FINITE",
        "rank": 1,
        "coverage_status": "SELECTED",
        "gold_accessed": False,
        "mapping_ref": "rev_eval_sunrise_map_0_0_000000",
        "origin": {"numerator": 0, "denominator": 1},
        "time_base": {"numerator": 1, "denominator": 12800},
        "input_artifact_refs": [{
            "artifact_id": "artifact_sampling",
            "payload_digest": "0" * 64,
            "artifact_type": "window_sample_manifest.jsonl",
        }],
    }
    payload.update(overrides)
    return payload


def _assert_valid(value: dict) -> None:
    errors = list(_validator(PAYLOAD).iter_errors(value))
    assert not errors, errors


def _assert_invalid(value: dict) -> None:
    with pytest.raises(ValidationError):
        _validator(PAYLOAD).validate(value)


def test_record_schema_version_is_the_governing_gate0_v1() -> None:
    assert SCHEMA["properties"]["record_schema_version"] == {"const": "gate0.v1"}
    assert SCHEMA["properties"]["record_type"] == {"const": "ranked_candidate"}
    record = {
        "record_id": "record_a",
        "record_type": "ranked_candidate",
        "record_schema_version": "gate0.v1",
        "record_digest": "0" * 64,
        "payload": _payload(),
    }
    Draft202012Validator(SCHEMA).validate(record)
    with pytest.raises(ValidationError):
        Draft202012Validator(SCHEMA).validate({**record, "record_schema_version": "gate0.ranked_candidate.v1"})


def test_payload_requires_arm_id_and_window_id() -> None:
    assert REQUIRED_PAYLOAD <= set(PAYLOAD["required"])
    _assert_valid(_payload())
    for key in REQUIRED_PAYLOAD:
        missing = _payload()
        missing.pop(key)
        _assert_invalid(missing)
    for key in ("arm_id", "window_id"):
        assert PAYLOAD["properties"][key] == {"$ref": "#/$defs/id"}


def test_unapproved_duplicate_coordinates_are_optional_but_still_closed() -> None:
    """F2: producer extras stay validated without becoming contract requirements."""
    assert set(PAYLOAD["required"]) == REQUIRED_PAYLOAD
    for key in OPTIONAL_OBSERVED_PAYLOAD:
        assert key in PAYLOAD["properties"], key
        reduced = _payload()
        reduced.pop(key, None)
        _assert_valid(reduced)


def test_payload_closes_every_observed_producer_field_and_refuses_unknown_keys() -> None:
    assert set(PAYLOAD["required"]) == REQUIRED_PAYLOAD
    assert OPTIONAL_OBSERVED_PAYLOAD <= set(PAYLOAD["properties"])
    assert PAYLOAD["additionalProperties"] is False
    assert set(PAYLOAD["properties"]) >= REQUIRED_PAYLOAD
    _assert_invalid(_payload(unknown_identity="x"))
    # The metadata arm must stay an explicit arm id, never a fabricated model
    # descriptor field on the ranking record.
    assert "model_identity" not in PAYLOAD["properties"]
    _assert_invalid(_payload(arm_id="SYNTHETIC_FAKE_EMBEDDER_V1"))
    _assert_valid(_payload(arm_id="offline-development-arm"))


def test_interval_ref_is_an_optional_id_reference() -> None:
    assert "interval_ref" not in PAYLOAD["required"]
    assert PAYLOAD["properties"]["interval_ref"] == {"$ref": "#/$defs/id"}
    _assert_valid(_payload())
    _assert_valid(_payload(interval_ref="interval_rev_eval_sunrise_0"))
    _assert_invalid(_payload(interval_ref="INTERVAL#1"))
    _assert_invalid(_payload(interval_ref=7))


def test_failed_status_rows_keep_null_score_and_rank() -> None:
    _assert_valid(_payload(score=None, rank=None, score_status="FAILED", coverage_status="FAILED"))
    _assert_valid(_payload(score=0.0, rank=1))
    _assert_invalid(_payload(score="0.71"))
    _assert_invalid(_payload(rank=0))
    _assert_invalid(_payload(score_status="MAYBE"))
    _assert_invalid(_payload(coverage_status="MAYBE"))


def test_rationals_and_gold_firewall_are_exact() -> None:
    _assert_invalid(_payload(start={"numerator": 0, "denominator": 0}))
    _assert_invalid(_payload(origin={"numerator": 0.5, "denominator": 1}))
    _assert_invalid(_payload(gold_accessed=True))
    _assert_invalid(_payload(time_base={"numerator": 1}))


def test_input_artifact_refs_use_the_registered_artifact_type_enum() -> None:
    ref = SCHEMA["$defs"]["ref"]
    assert ref["additionalProperties"] is False
    assert tuple(ref["properties"]["artifact_type"]["enum"]) == ARTIFACT_TYPES
    assert len(ref["properties"]["artifact_type"]["enum"]) == 13
    for name in ARTIFACT_TYPES:
        _assert_valid(_payload(input_artifact_refs=[{
            "artifact_id": "artifact_a", "payload_digest": "0" * 64, "artifact_type": name,
        }]))
    _assert_invalid(_payload(input_artifact_refs=[{
        "artifact_id": "artifact_a", "payload_digest": "0" * 64, "artifact_type": "summary.md",
    }]))
    _assert_invalid(_payload(input_artifact_refs=[{
        "artifact_id": "artifact_a", "payload_digest": "0" * 64,
        "artifact_type": "window_sample_manifest.jsonl", "extra": True,
    }]))
