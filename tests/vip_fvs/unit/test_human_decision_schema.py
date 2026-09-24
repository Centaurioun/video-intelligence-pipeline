"""Conditional schema constraints for immutable human decision records."""
import json
from pathlib import Path

import pytest

from gate3.schema_subset import validate


@pytest.fixture
def schema():
    return json.loads(Path("schemas/vip_fvs/human_decision.json").read_text())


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
