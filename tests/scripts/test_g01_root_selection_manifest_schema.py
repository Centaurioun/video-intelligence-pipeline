from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "orchestration" / "g01-root-selection-manifest.v1.schema.json"
ROOT_TASK_IDS = ["H3-A07", "H3-B05", "H3-C05", "H3-D05", "H3-E05", "H3-F03"]


def immutable_ref(label: str, identity: str) -> dict:
    return {
        "locator": {"type": "GIT_BLOB", "object_id": "a" * 40, "path": f"evidence/{label}.json"},
        "source_identity": identity,
        "source_revision": "b" * 40,
        "sha256": "c" * 64,
    }


def selection(task_id: str, ordinal: int) -> dict:
    generation_id = f"g01-root-generation/{task_id}/{ordinal:08d}"
    return {
        "task_id": task_id,
        "generation_id": generation_id,
        "generation_ordinal": ordinal,
        "handoff_ref": immutable_ref(f"{task_id}-handoff", f"handoff:{task_id}"),
        "root_ledger_head_sha": "d" * 40,
        "controller_checkpoint_ref": immutable_ref(f"{task_id}-checkpoint", f"checkpoint:{task_id}"),
        "artifact_revision": "e" * 40,
    }


def valid_document() -> dict:
    return {
        "schema_version": "g01-root-selection-manifest.v1",
        "artifact_kind": "G01_ROOT_SELECTION_MANIFEST",
        "created_by": "synthetic-controller",
        "created_at": "2026-10-04T10:00:00Z",
        "repository_revision": "f" * 40,
        "selections": [selection(task_id, index) for index, task_id in enumerate(ROOT_TASK_IDS, 1)],
    }


def errors(document: dict) -> list:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return list(Draft202012Validator(schema).iter_errors(document))


def test_synthetic_six_root_manifest_is_valid_and_schema_is_draft_2020_12():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert errors(valid_document()) == []


@pytest.mark.parametrize("field", ["schema_version", "artifact_kind", "created_by", "created_at", "repository_revision", "selections"])
def test_missing_required_field_is_rejected(field: str):
    document = valid_document()
    del document[field]
    assert errors(document)


def test_unknown_properties_are_rejected_at_top_level_and_selection_depth():
    document = valid_document()
    document["latest"] = True
    assert errors(document)
    document = valid_document()
    document["selections"][0]["branch"] = "main"
    assert errors(document)


@pytest.mark.parametrize(("field", "value"), [("schema_version", "g01-root-selection-manifest.v2"), ("artifact_kind", "G01_OTHER"), ("repository_revision", "latest"), ("created_at", None)])
def test_wrong_constants_and_field_types_are_rejected(field: str, value):
    document = valid_document()
    document[field] = value
    assert errors(document)


def test_wrong_order_missing_extra_and_invalid_root_are_rejected():
    wrong_order = valid_document()
    wrong_order["selections"][0], wrong_order["selections"][1] = wrong_order["selections"][1], wrong_order["selections"][0]
    missing_root = valid_document()
    missing_root["selections"].pop(2)
    extra_root = valid_document()
    extra_root["selections"].append(copy.deepcopy(extra_root["selections"][-1]))
    invalid_root = valid_document()
    invalid_root["selections"][0]["task_id"] = "H3-X99"
    assert errors(wrong_order)
    assert errors(missing_root)
    assert errors(extra_root)
    assert errors(invalid_root)


def test_missing_or_extra_selection_fields_and_wrong_generation_binding_are_rejected():
    missing = valid_document()
    del missing["selections"][0]["generation_id"]
    extra = valid_document()
    extra["selections"][0]["candidate_sha"] = "1" * 40
    wrong_id = valid_document()
    wrong_id["selections"][0]["generation_id"] = "g01-root-generation/H3-B05/00000001"
    assert errors(missing)
    assert errors(extra)
    assert errors(wrong_id)


def test_duplicate_root_ids_and_boolean_integer_ordinals_are_rejected():
    duplicate = valid_document()
    duplicate["selections"][1]["task_id"] = duplicate["selections"][0]["task_id"]
    assert errors(duplicate)
    boolean_ordinal = valid_document()
    boolean_ordinal["selections"][0]["generation_ordinal"] = True
    assert errors(boolean_ordinal)


def test_generation_ordinal_suffix_equality_is_a_declared_semantic_constraint():
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    description = schema["$defs"]["selection"]["properties"]["generation_ordinal"]["description"]
    assert "MUST validate the equality semantically" in description
    assert "MUST verify these cross-field and cross-artifact bindings semantically" in schema["$defs"]["selection"]["description"]
    mismatch = valid_document()
    mismatch["selections"][0]["generation_id"] = "g01-root-generation/H3-A07/00000099"
    assert errors(mismatch) == []


@pytest.mark.parametrize("field", ["root_ledger_head_sha", "artifact_revision"])
def test_malformed_git_shas_are_rejected(field: str):
    document = valid_document()
    document["selections"][0][field] = "z" * 40
    assert errors(document)


def test_malformed_digest_and_illegal_null_are_rejected():
    document = valid_document()
    document["selections"][0]["handoff_ref"]["sha256"] = "A" * 64
    assert errors(document)
    document = valid_document()
    document["selections"][0]["controller_checkpoint_ref"] = None
    assert errors(document)


@pytest.mark.parametrize("locator", [{"type": "URL", "object_id": "a" * 40, "path": "evidence/x.json"}, {"type": "GIT_BLOB", "object_id": "a" * 40, "path": "../mutable.json"}, {"type": "GIT_BLOB", "object_id": "a" * 40, "path": "https://example.test/x"}])
def test_invalid_immutable_locator_shape_is_rejected(locator: dict):
    document = valid_document()
    document["selections"][0]["handoff_ref"]["locator"] = locator
    assert errors(document)


def test_branch_name_or_latest_cannot_replace_immutable_identity():
    document = valid_document()
    document["selections"][0]["root_ledger_head_sha"] = "main"
    assert errors(document)
    document = valid_document()
    document["selections"][0]["handoff_ref"]["source_revision"] = "latest"
    assert errors(document)
