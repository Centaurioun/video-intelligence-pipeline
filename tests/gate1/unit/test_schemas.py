"""Gate-1 closed machine-readable schema contracts.

RED-first: asserts the exact ten-artifact closure, closed object schemas, the
envelope/payload separation, canonical space/representation projections, and the
canonical benchmark-status namespace with no winner/promotion vocabulary.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

SCHEMA_ROOT = Path(__file__).resolve().parents[3] / "schemas" / "gate1"

TEN_ARTIFACT_OWNERS = (
    "benchmark_report.json",
    "capability_descriptors.jsonl",
    "comparison_contract.json",
    "embedding_results.jsonl",
    "failure_ledger.json",
    "judgments.jsonl",
    "policy_decisions.jsonl",
    "ranked_candidates.jsonl",
    "run_manifest.json",
    "synthetic_receipt.json",
)

CANONICAL_BENCHMARK_STATUSES = {
    "PLANNED",
    "VALID",
    "INVALID_PROTOCOL",
    "PASS",
    "FAIL",
    "NOT_RUN",
}

FORBIDDEN_STATUS_VOCABULARY = {"WINNER", "PROMOTED", "SELECTED", "CHAMPION", "BEST"}

ENVELOPE_REQUIRED_FIELDS = {
    "record_id",
    "comparison_id",
    "run_id",
    "attempt_id",
    "arm_id",
    "input_refs",
    "consumed_coverage",
    "raw_response_artifact_ref",
    "absence_reason",
    "requested_model",
    "resolved_backend",
    "config_digest",
    "policy_decision_id",
    "provider_status",
    "per_item_errors",
    "wall_time_ms",
}

EMBEDDING_PAYLOAD_FIELDS = {
    "space_id",
    "representation_id",
    "query_id",
    "candidate_id",
    "kind",
    "vector",
    "failure_reason",
}

ENVELOPE_OWNED_FIELDS = {
    "comparison_id",
    "run_id",
    "attempt_id",
    "arm_id",
    "provider_status",
    "resolved_backend",
    "requested_model",
    "policy_decision_id",
    "config_digest",
    "raw_response_artifact_ref",
    "absence_reason",
    "consumed_coverage",
    "per_item_errors",
    "wall_time_ms",
}


def _load(name: str) -> dict:
    path = SCHEMA_ROOT / name
    assert path.is_file(), f"missing schema file: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _iter_object_schemas(node, path="$"):
    """Yield (path, schema) for every schema node declared as an object."""
    if isinstance(node, dict):
        if node.get("type") == "object":
            yield path, node
        for key, value in node.items():
            if key in {"properties", "patternProperties", "$defs", "definitions"}:
                if isinstance(value, dict):
                    for sub_key, sub_value in value.items():
                        yield from _iter_object_schemas(sub_value, f"{path}.{key}.{sub_key}")
            elif key in {"items", "additionalProperties", "allOf", "anyOf", "oneOf"}:
                if isinstance(value, list):
                    for index, sub_value in enumerate(value):
                        yield from _iter_object_schemas(sub_value, f"{path}.{key}[{index}]")
                else:
                    yield from _iter_object_schemas(value, f"{path}.{key}")


def test_registry_declares_exactly_the_ten_artifact_owners():
    registry = _load("registry.json")
    assert registry["schema_version"] == "gate1.v1"
    assert set(registry["artifacts"]) == set(TEN_ARTIFACT_OWNERS)
    assert len(registry["artifacts"]) == 10


def test_every_declared_artifact_has_an_existing_schema_file():
    registry = _load("registry.json")
    for artifact in registry["artifacts"]:
        schema_name = registry["schemas"][artifact]
        _load(schema_name)


def test_every_schema_declares_required_fields():
    registry = _load("registry.json")
    for artifact in registry["artifacts"]:
        schema = _load(registry["schemas"][artifact])
        assert schema.get("required"), f"{artifact} schema has no required fields"


def test_every_object_schema_is_closed_or_an_explicit_open_map():
    """Property-bearing objects must be closed; map fields must state their policy.

    The plan's `additionalProperties:false` closure rule is applied to every
    object schema that declares `properties` (the standard meaning of a closed
    object schema). Free-form mapping fields declare their `additionalProperties`
    policy explicitly rather than being silently open. See the Gate-1 execution
    ledger `.gate1-bootstrap/progress.md` for the controller ruling.
    """
    registry = _load("registry.json")
    for artifact in registry["artifacts"]:
        schema = _load(registry["schemas"][artifact])
        object_schemas = list(_iter_object_schemas(schema))
        assert object_schemas, f"{artifact} schema declares no object type"
        for path, node in object_schemas:
            if "properties" in node:
                assert node.get("additionalProperties") is False, (
                    f"{artifact} object schema {path} declares properties but is not closed"
                )
            else:
                assert "additionalProperties" in node, (
                    f"{artifact} map schema {path} must declare additionalProperties explicitly"
                )


def test_embedding_result_requires_separate_envelope_and_payload_objects():
    schema = _load("embedding_result.json")
    assert {"envelope", "payload"} <= set(schema["required"])
    assert schema["properties"]["envelope"]["type"] == "object"
    assert schema["properties"]["payload"]["type"] == "object"


def test_embedding_envelope_carries_the_common_envelope_fields():
    envelope = _load("embedding_result.json")["properties"]["envelope"]
    assert ENVELOPE_REQUIRED_FIELDS <= set(envelope["required"])
    assert ENVELOPE_REQUIRED_FIELDS <= set(envelope["properties"])


def test_embedding_payload_is_restricted_to_embedding_specific_fields():
    payload = _load("embedding_result.json")["properties"]["payload"]
    assert set(payload["required"]) == EMBEDDING_PAYLOAD_FIELDS
    assert set(payload["properties"]) == EMBEDDING_PAYLOAD_FIELDS


def test_embedding_payload_cannot_carry_envelope_owned_provider_or_policy_fields():
    payload = _load("embedding_result.json")["properties"]["payload"]
    overlap = ENVELOPE_OWNED_FIELDS & set(payload["properties"])
    assert overlap == set(), f"payload carries envelope-owned fields: {sorted(overlap)}"


def test_embedding_payload_requires_canonical_representation_id():
    payload = _load("embedding_result.json")["properties"]["payload"]
    assert "representation_id" in payload["required"]


def test_capability_descriptor_projects_canonical_space_id_only():
    schema = _load("capability_descriptor.json")
    properties = schema["properties"]
    assert "space_id" in schema["required"]
    assert "space_id" in properties
    rival_fields = {
        name
        for name in properties
        if "space" in name and name != "space_id"
    }
    assert rival_fields == set(), f"rival compatibility fields: {sorted(rival_fields)}"
    assert "representation_id" not in properties, (
        "capability descriptor must not own an arm-level representation_id"
    )


def test_benchmark_report_status_enum_is_exactly_canonical():
    schema = _load("benchmark_report.json")
    status = schema["properties"]["benchmark_status"]
    assert set(status["enum"]) == CANONICAL_BENCHMARK_STATUSES


def test_benchmark_report_status_excludes_winner_and_promotion_vocabulary():
    schema = _load("benchmark_report.json")
    status = schema["properties"]["benchmark_status"]
    assert set(status["enum"]) & FORBIDDEN_STATUS_VOCABULARY == set()
    assert "conclusion" in schema["properties"], "conclusion text must be separate"


def test_all_schemas_avoid_winner_and_promotion_status_vocabulary():
    registry = _load("registry.json")
    for artifact in registry["artifacts"]:
        schema = _load(registry["schemas"][artifact])
        for path, node in _iter_object_schemas(schema):
            enum = node.get("enum")
            if enum and "benchmark_status" in path:
                assert not set(enum) & FORBIDDEN_STATUS_VOCABULARY
