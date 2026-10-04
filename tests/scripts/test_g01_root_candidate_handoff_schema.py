from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "orchestration" / "g01-root-candidate-handoff.v1.schema.json"
ROOT_TASK_IDS = ["H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03"]


def evidence_ref(label: str = "evidence") -> dict:
    return {
        "locator": {"type": "GIT_BLOB", "object_id": "a" * 40, "path": f"evidence/{label}.json"},
        "source_identity": f"fixture:{label}",
        "source_revision": "b" * 40,
        "sha256": "c" * 64,
    }


def contract_snapshot(label: str) -> dict:
    return {
        "contracts": [{"contract_id": f"contract-{label}", "fingerprint": "d" * 40}],
        "snapshot_ref": evidence_ref(f"{label}-snapshot"),
    }


def valid_document() -> dict:
    task_id = "H3-A07"
    return {
        "schema_version": "g01-root-candidate-handoff.v1",
        "artifact_kind": "G01_ROOT_CANDIDATE_HANDOFF",
        "generation_id": f"g01-root-generation/{task_id}/00000001",
        "generation_ordinal": 1,
        "task_id": task_id,
        "candidate_sha": "1" * 40,
        "tree_sha": "2" * 40,
        "base_sha": "3" * 40,
        "changed_paths": ["src/example.py"],
        "owner": "synthetic-owner",
        "allowed_mechanical_action": "NONE",
        "created_by": "synthetic-controller",
        "created_at": "2026-10-04T10:00:00Z",
        "disposition_ref": evidence_ref("disposition"),
        "prior_ledger_head_sha": None,
        "prior_publication_checkpoint_ref": evidence_ref("empty-checkpoint"),
        "stale_base": {
            "target_identity": "approved-integration-target-fixture",
            "status": "CURRENT",
            "compared_integration_head_sha": "3" * 40,
            "comparison_procedure": "EXACT_SHA_EQUALITY",
            "evidence_ref": evidence_ref("stale-base"),
        },
        "feature_review": {
            "status": "NOT_OBSERVED",
            "candidate_sha": "1" * 40,
            "tree_sha": "2" * 40,
            "generation_id": f"g01-root-generation/{task_id}/00000001",
            "ref": evidence_ref("feature-review"),
            "sha256": "e" * 64,
        },
        "consumed_contracts": [{"contract_id": "contract-launch", "fingerprint": "f" * 40}],
        "produced_contracts": [],
        "contract_snapshot_refs": {
            "consumed": contract_snapshot("consumed"),
            "produced": {"contracts": [], "snapshot_ref": evidence_ref("produced-empty-snapshot")},
        },
        "problems": [],
        "deltas": [],
        "problem_delta_inventory_ref": evidence_ref("problem-delta-inventory"),
        "terminal_receipt_refs": [evidence_ref("terminal-receipt")],
        "evidence_refs": [evidence_ref("candidate-identity"), evidence_ref("supporting-evidence")],
        "supersedes": None,
        "history": {
            "prior_generation_id": None,
            "prior_handoff_ref": None,
            "supersession_reason": None,
        },
    }


def later_generation_document() -> dict:
    document = valid_document()
    document["generation_id"] = "g01-root-generation/H3-A07/00000002"
    document["generation_ordinal"] = 2
    document["prior_ledger_head_sha"] = "7" * 40
    prior_ref = evidence_ref("prior-handoff")
    document["supersedes"] = copy.deepcopy(prior_ref)
    document["history"] = {
        "prior_generation_id": "g01-root-generation/H3-A07/00000001",
        "prior_handoff_ref": copy.deepcopy(prior_ref),
        "supersession_reason": "synthetic later closure",
    }
    return document


def errors(document: dict) -> list:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return list(Draft202012Validator(schema).iter_errors(document))


def test_synthetic_handoff_is_valid_and_schema_is_draft_2020_12():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert errors(valid_document()) == []


@pytest.mark.parametrize("field", ["schema_version", "artifact_kind", "generation_id", "generation_ordinal", "task_id", "candidate_sha", "tree_sha", "base_sha", "changed_paths", "owner", "allowed_mechanical_action", "created_by", "created_at", "disposition_ref", "prior_ledger_head_sha", "prior_publication_checkpoint_ref", "stale_base", "feature_review", "consumed_contracts", "produced_contracts", "contract_snapshot_refs", "problems", "deltas", "problem_delta_inventory_ref", "terminal_receipt_refs", "evidence_refs", "supersedes", "history"])
def test_missing_required_top_level_field_is_rejected(field: str):
    document = valid_document()
    del document[field]
    assert errors(document)


def test_unknown_properties_are_rejected_at_every_object_depth():
    document = valid_document()
    document["unexpected"] = True
    assert errors(document)
    document = valid_document()
    document["stale_base"]["unexpected"] = True
    assert errors(document)
    document = valid_document()
    document["stale_base"]["evidence_ref"]["locator"]["unexpected"] = True
    assert errors(document)


@pytest.mark.parametrize(("field", "value"), [("schema_version", "g01-root-candidate-handoff.v2"), ("artifact_kind", "OTHER"), ("task_id", "H3-X99"), ("generation_id", "latest"), ("generation_id", "g01-root-generation/H3-B05/00000001"), ("generation_ordinal", True), ("generation_ordinal", 0), ("candidate_sha", "a" * 39), ("tree_sha", "g" * 40), ("base_sha", "A" * 64), ("prior_ledger_head_sha", "not-a-sha"), ("allowed_mechanical_action", "MERGE_ANYTHING")])
def test_invalid_constants_ids_shas_ordinals_and_enum_values_are_rejected(field: str, value):
    document = valid_document()
    document[field] = value
    assert errors(document)


def test_illegal_null_and_wrong_nested_status_are_rejected():
    document = valid_document()
    document["prior_publication_checkpoint_ref"] = None
    assert errors(document)
    document = valid_document()
    document["stale_base"]["status"] = "MAYBE_CURRENT"
    assert errors(document)
    document = valid_document()
    document["feature_review"]["status"] = "APPROVED_WITHOUT_REVIEW"
    assert errors(document)


def test_duplicate_paths_or_duplicate_problem_ids_are_rejected_where_structural():
    document = valid_document()
    document["changed_paths"] = ["src/example.py", "src/example.py"]
    assert errors(document)
    document = valid_document()
    problem = {"problem_id": "P-1", "ref": evidence_ref("problem"), "sha256": "a" * 64}
    document["problems"] = [copy.deepcopy(problem), copy.deepcopy(problem)]
    assert errors(document)


def test_generation_ordinal_binding_and_property_id_uniqueness_are_declared_semantic_constraints():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    ordinal_description = schema["properties"]["generation_ordinal"]["description"]
    assert "MUST validate the equality semantically" in ordinal_description
    assert "consumers MUST also reject repeated problem_id" in schema["properties"]["problems"]["description"]
    assert "consumers MUST also reject repeated delta_id" in schema["properties"]["deltas"]["description"]
    assert "consumers MUST also reject repeated contract_id" in schema["properties"]["consumed_contracts"]["description"]
    assert "consumers MUST also reject repeated contract_id" in schema["$defs"]["contractSnapshot"]["properties"]["contracts"]["description"]
    assert "MUST be sorted by contract_id" in schema["properties"]["consumed_contracts"]["description"]
    assert "MUST be sorted by problem_id" in schema["properties"]["problems"]["description"]
    assert "MUST be sorted by delta_id" in schema["properties"]["deltas"]["description"]
    assert "exactly equal the enclosing consumed_contracts or produced_contracts" in schema["$defs"]["contractSnapshot"]["description"]
    assert "MUST be CURRENT iff" in schema["$defs"]["staleBase"]["description"]
    assert "MUST exactly equal the enclosing handoff identity" in schema["$defs"]["featureReview"]["description"]
    history_description = schema["$defs"]["history"]["description"]
    assert "immediate preceding ordinal for the same task_id" in history_description
    assert "MUST be exactly equal to supersedes" in history_description
    mismatch = valid_document()
    mismatch["generation_id"] = "g01-root-generation/H3-A07/00000002"
    assert errors(mismatch) == []
    stale_mismatch = valid_document()
    stale_mismatch["stale_base"]["compared_integration_head_sha"] = "4" * 40
    assert errors(stale_mismatch) == []
    review_mismatch = valid_document()
    review_mismatch["feature_review"]["candidate_sha"] = "5" * 40
    assert errors(review_mismatch) == []
    contract_mismatch = valid_document()
    contract_mismatch["contract_snapshot_refs"]["consumed"]["contracts"][0]["fingerprint"] = "6" * 40
    assert errors(contract_mismatch) == []
    predecessor_mismatch = later_generation_document()
    predecessor_mismatch["history"]["prior_generation_id"] = "g01-root-generation/H3-B05/00000007"
    predecessor_mismatch["history"]["prior_handoff_ref"] = evidence_ref("different-predecessor")
    assert errors(predecessor_mismatch) == []


@pytest.mark.parametrize("locator", [{"type": "URL", "object_id": "a" * 40, "path": "evidence/a.json"}, {"type": "GIT_BLOB", "object_id": "a" * 40, "path": "../mutable.json"}, {"type": "GIT_BLOB", "object_id": "a" * 40, "path": "/tmp/evidence.json"}, {"type": "GIT_BLOB", "object_id": "a" * 40, "path": "https://example.test/evidence.json"}])
def test_invalid_immutable_locator_shapes_are_rejected(locator: dict):
    document = valid_document()
    document["disposition_ref"]["locator"] = locator
    assert errors(document)


def test_wrong_types_and_malformed_sha256_are_rejected():
    document = valid_document()
    document["changed_paths"] = True
    assert errors(document)
    document = valid_document()
    document["disposition_ref"]["sha256"] = "A" * 64
    assert errors(document)
    document = valid_document()
    document["feature_review"]["sha256"] = False
    assert errors(document)
