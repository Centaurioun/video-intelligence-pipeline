"""Conditional schema constraints for immutable human decision records.

The checked-in ``schemas/vip_fvs/human_decision.json`` is the declarative half of
the human-decision contract: it must couple ``decision_class`` to
``disposition``/``plan_action``/``requested_modification`` on its own, so that a
hand-forged envelope (never routed through ``_validate_payload``) is still
refused by a schema consumer.  The schema is loaded from the repository root
derived from this file, never from the process working directory.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from gate3.schema_subset import validate

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "schemas" / "vip_fvs" / "human_decision.json"


@pytest.fixture
def schema():
    assert SCHEMA_PATH.is_file(), f"checked-in schema is missing: {SCHEMA_PATH}"
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def record():
    digest = "a" * 64
    return {
        "record_id": "decision:1", "record_type": "vip_fvs.human_decision",
        "record_schema_version": "vip_fvs.human_decision.v1", "record_digest": digest,
        "payload": {
            "decision_id": "decision:1", "bundle_record_digest": digest,
            "bundle_dependency_digest": digest, "principal_kind": "human",
            "principal_ref": "human:editor", "refinement_id": "refinement:1",
            "refinement_evidence_digest": digest, "source_revision_id": "source:1",
            "source_sha256": digest, "target_plan_revision": 1,
            "decision_class": "ACCEPT", "rationale": "Accept measured refinement.",
            "disposition": "ACCEPTED_FOR_PLAN", "plan_action": "BUILD_REAL_PLAN",
            "evidence_class": "EDITORIAL_INFERENCE", "requested_modification": None,
            "accepted_sub_interval_ref": None, "supersedes": None,
        },
    }


def test_schema_declares_conditional_coupling(schema):
    """The coupling must be declarative, not Python-only."""
    payload_schema = schema["$defs"]["payload"]
    clauses = payload_schema.get("allOf")
    assert isinstance(clauses, list) and clauses, "payload schema declares no conditional coupling"
    for clause in clauses:
        assert "if" in clause and "then" in clause, "every payload clause must be an if/then coupling"


def test_schema_admits_supported_decision_relationships(schema):
    payload_schema = schema["$defs"]["payload"]
    assert validate(record()["payload"], payload_schema) == []
    for decision_class, disposition, action, modification in (
        ("REJECT", "REJECTED", "NONE", None),
        ("MODIFY", "MODIFICATION_REQUESTED", "NONE", "Adjust the endpoint."),
    ):
        candidate = record()
        candidate["payload"].update(decision_class=decision_class, disposition=disposition,
                                     plan_action=action, requested_modification=modification)
        assert validate(candidate["payload"], payload_schema) == []


@pytest.mark.parametrize("changes", [
    {"decision_class": "ACCEPT", "disposition": "REJECTED"},
    {"decision_class": "ACCEPT", "plan_action": "NONE"},
    {"decision_class": "ACCEPT", "requested_modification": "change"},
    {"decision_class": "REJECT", "disposition": "ACCEPTED_FOR_PLAN"},
    {"decision_class": "REJECT", "plan_action": "BUILD_REAL_PLAN"},
    {"decision_class": "MODIFY", "disposition": "REJECTED"},
    {"decision_class": "MODIFY", "plan_action": "BUILD_REAL_PLAN"},
    {"decision_class": "MODIFY", "requested_modification": None},
    {"decision_class": "MODIFY", "requested_modification": "  "},
    {"principal_kind": "model"},
    {"evidence_class": "MEASURED"},
    {"target_plan_revision": 0},
])
def test_schema_rejects_inconsistent_decisions(schema, changes):
    candidate = record()
    candidate["payload"].update(changes)
    assert validate(candidate["payload"], schema["$defs"]["payload"])


def test_runtime_payload_validation_consumes_the_checked_in_schema(monkeypatch, tmp_path):
    """The schema must be load-bearing, not decorative.

    ``_validate_payload`` mirrors the coupling in Python, so the only way to
    prove the runtime really consults the checked-in file is to point the module
    at a *stricter* schema and observe the refusal propagate out of
    ``_validate_payload``.
    """
    import vip_fvs.human_decision as module

    strict = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    strict["$defs"]["payload"]["allOf"].append(
        {"if": {"properties": {"decision_class": {"const": "REJECT"}}},
         "then": {"properties": {"rationale": {"const": "only-this-rationale"}}}}
    )
    strict_path = tmp_path / "strict.json"
    strict_path.write_text(json.dumps(strict), encoding="utf-8")

    monkeypatch.setattr(module, "_SCHEMA_PATH", strict_path)
    module._payload_schema.cache_clear()
    try:
        rejected = record()["payload"]
        rejected.update(decision_class="REJECT", disposition="REJECTED",
                        plan_action="NONE", requested_modification=None)
        with pytest.raises(ValueError, match="violates the human decision schema"):
            module._validate_payload(rejected)
    finally:
        module._payload_schema.cache_clear()


def test_missing_checked_in_schema_fails_closed(monkeypatch, tmp_path):
    import vip_fvs.human_decision as module

    monkeypatch.setattr(module, "_SCHEMA_PATH", tmp_path / "absent.json")
    module._payload_schema.cache_clear()
    try:
        with pytest.raises(ValueError, match="schema is unavailable"):
            module._validate_payload(record()["payload"])
    finally:
        module._payload_schema.cache_clear()
