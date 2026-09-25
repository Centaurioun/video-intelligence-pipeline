"""GAP-I-001: artifact instances must be enforced against the registered schemas.

These tests exercise the deterministic, stdlib-only JSON-Schema subset
validator embedded in ``scripts/verify-gate0.py`` and the ``--schemas``
instance-validation wiring.  No ``jsonschema`` (or any third-party) package is
used or required.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
VERIFIER_PATH = ROOT / "scripts" / "verify-gate0.py"
SCHEMA_ROOT = ROOT / "schemas" / "gate0"
FIXTURE_ROOT = ROOT / "tests/gate0/fixtures" / "semantic-closure"
REGISTRY = json.loads((SCHEMA_ROOT / "registry.json").read_text(encoding="utf-8"))
DIGEST = "a" * 64

OBJECT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["name", "count"],
    "properties": {
        "name": {"type": "string", "minLength": 3},
        "count": {"type": "integer", "minimum": 1},
    },
}


def _load_verifier():
    spec = importlib.util.spec_from_file_location("gate0_verifier_under_test", VERIFIER_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def verifier():
    return _load_verifier()


def _schema(name: str) -> dict:
    return json.loads((SCHEMA_ROOT / REGISTRY["schemas"][name]).read_text(encoding="utf-8"))


def _run(*args: str):
    return subprocess.run(
        [sys.executable, str(VERIFIER_PATH), *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
    )


def _envelope(record_id: str, record_type: str, payload: dict, version: str = "gate0.v1") -> dict:
    return {
        "record_id": record_id,
        "record_type": record_type,
        "record_schema_version": version,
        "record_digest": DIGEST,
        "payload": payload,
    }


# --------------------------------------------------------------------------
# subset semantics: each mandated rejection
# --------------------------------------------------------------------------

def test_missing_required_property_is_rejected(verifier):
    errors = verifier.validate_instance({"name": "abc"}, OBJECT_SCHEMA)
    assert any("count" in error and "required" in error for error in errors), errors


def test_value_outside_enum_is_rejected(verifier):
    schema = {"type": "object", "required": ["status"], "properties": {"status": {"enum": ["A", "B"]}}}
    errors = verifier.validate_instance({"status": "C"}, schema)
    assert any("status" in error and "enum" in error for error in errors), errors


def test_value_violating_pattern_is_rejected(verifier):
    schema = {"type": "object", "required": ["id"], "properties": {"id": {"type": "string", "pattern": "^[a-z]+$"}}}
    errors = verifier.validate_instance({"id": "ABC"}, schema)
    assert any("id" in error and "pattern" in error for error in errors), errors


def test_value_violating_minimum_is_rejected(verifier):
    errors = verifier.validate_instance({"name": "abc", "count": 0}, OBJECT_SCHEMA)
    assert any("count" in error and "minimum" in error for error in errors), errors


def test_value_violating_exclusive_minimum_is_rejected(verifier):
    schema = {"type": "object", "required": ["den"], "properties": {"den": {"type": "integer", "exclusiveMinimum": 0}}}
    errors = verifier.validate_instance({"den": 0}, schema)
    assert any("den" in error and "exclusiveMinimum" in error for error in errors), errors


def test_value_violating_min_length_is_rejected(verifier):
    errors = verifier.validate_instance({"name": "ab", "count": 1}, OBJECT_SCHEMA)
    assert any("name" in error and "minLength" in error for error in errors), errors


def test_unexpected_property_under_additional_properties_false_is_rejected(verifier):
    errors = verifier.validate_instance({"name": "abc", "count": 1, "extra": True}, OBJECT_SCHEMA)
    assert any("extra" in error and "additionalProperties" in error for error in errors), errors


def test_const_mismatch_is_rejected_without_boolean_number_coercion(verifier):
    schema = {"type": "object", "required": ["flag"], "properties": {"flag": {"const": False}}}
    errors = verifier.validate_instance({"flag": 0}, schema)
    assert any("flag" in error and "const" in error for error in errors), errors


def test_if_then_clause_is_enforced(verifier):
    schema = {
        "type": "object",
        "required": ["kind"],
        "properties": {"kind": {"type": "string"}, "detail": {"type": "string"}},
        "allOf": [{"if": {"required": ["kind"], "properties": {"kind": {"const": "A"}}}, "then": {"required": ["detail"]}}],
    }
    assert verifier.validate_instance({"kind": "B"}, schema) == []
    errors = verifier.validate_instance({"kind": "A"}, schema)
    assert any("detail" in error for error in errors), errors


# --------------------------------------------------------------------------
# named refusals: never a silent skip
# --------------------------------------------------------------------------

def test_unresolvable_local_ref_is_a_named_error_not_a_crash(verifier):
    schema = {
        "type": "object",
        "properties": {"id": {"$ref": "#/$defs/missing"}},
        "$defs": {"id": {"type": "string"}},
    }
    with pytest.raises(verifier.SchemaError) as excinfo:
        verifier.validate_instance({"id": "abc"}, schema)
    message = str(excinfo.value)
    assert "$ref" in message and "missing" in message, message
    refusals = verifier.check_schema(schema)
    assert any("missing" in refusal for refusal in refusals), refusals


def test_unsupported_keyword_is_a_named_refusal_not_a_silent_pass(verifier):
    schema = {"type": "object", "properties": {"name": {"type": "string", "oneOf": [{"minLength": 99}]}}}
    refusals = verifier.check_schema(schema)
    assert any("oneOf" in refusal and "unsupported" in refusal for refusal in refusals), refusals
    with pytest.raises(verifier.SchemaError) as excinfo:
        verifier.validate_instance({"name": "abc"}, schema)
    assert "oneOf" in str(excinfo.value)


def test_supported_keyword_inventory_covers_every_registered_schema(verifier):
    for name, rel in REGISTRY["schemas"].items():
        if not rel.endswith(".json"):
            continue
        schema = json.loads((SCHEMA_ROOT / rel).read_text(encoding="utf-8"))
        assert verifier.check_schema(schema, name=name) == [], name


def test_local_ref_to_valid_defs_target_is_applied(verifier):
    schema = {
        "type": "object",
        "required": ["id"],
        "properties": {"id": {"$ref": "#/$defs/opaque"}},
        "$defs": {"opaque": {"type": "string", "pattern": "^[a-z]+$"}},
    }
    assert verifier.validate_instance({"id": "abc"}, schema) == []
    assert verifier.validate_instance({"id": "ABC"}, schema) != []


# --------------------------------------------------------------------------
# real registered schemas: valid instances accepted, reconciled vocabulary
# --------------------------------------------------------------------------

def _queries_instance() -> dict:
    return _envelope(
        "query_1",
        "query",
        {
            "query_id": "query_1",
            "text": "synthetic query",
            "family": "APPEARANCE",
            "presence": "POSITIVE",
            "split": "DEVELOPMENT",
            "query_version": "v1",
            "query_version_digest": DIGEST,
        },
    )


def _ranked_instance() -> dict:
    return _envelope(
        "ranked_candidate_1",
        "ranked_candidate",
        {
            "candidate_id": "candidate_1",
            "query_id": "query_1",
            "representation_id": "representation_1",
            "score_status": "FINITE",
            "coverage_status": "SELECTED",
            "gold_accessed": False,
            "score": 1.0,
            "rank": 1,
        },
    )


def _sample_target_instance() -> dict:
    return _envelope(
        "sample_target_1",
        "sample_target",
        {
            "target_id": "target_1",
            "window_id": "window_1",
            "interval_id": "interval_1",
            "tick": 0,
            "target_offset": {"numerator": 0, "denominator": 1},
            "pts_status": "AMBIGUOUS",
            "coverage_status": "SELECTED",
            "mapping_ref": "target_1-f0", "normalized_pts": {"numerator": 0, "denominator": 1},
            "stream_index": 0,
            "dts_ticks": 1234,
            "frame_index": 7,
            "source_frame_identity": "frame_identity_1",
        },
    )


def _policy_instance(sensitivity_consent: str) -> dict:
    return _envelope(
        "policy_decision_1",
        "policy_decision",
        {
            "policy_decision_id": "policy_decision_1",
            "revision_scope": ["rev_1"],
            "purpose": "PROCESS",
            "sensitivity_consent": sensitivity_consent,
            "allowed_artifact_types": ["source_manifest"],
            "retention_class": "SOURCE_REFERENCE",
            "expires_at": "2099-01-01T00:00:00Z",
            "egress_manifest_digest": DIGEST,
            "decision": "ALLOW",
            "effective_at_use": True,
        },
    )


def test_valid_minimal_instance_for_queries_schema_is_accepted(verifier):
    assert verifier.validate_instance(_queries_instance(), _schema("queries.jsonl")) == []


def test_valid_minimal_instance_for_ranked_candidates_schema_is_accepted(verifier):
    assert verifier.validate_instance(_ranked_instance(), _schema("ranked_candidates.jsonl")) == []


def test_valid_minimal_instance_for_window_sample_manifest_schema_is_accepted(verifier):
    assert verifier.validate_instance(_sample_target_instance(), _schema("window_sample_manifest.jsonl")) == []


def test_window_sample_manifest_schema_uses_frozen_gate0_record_schema_version(verifier):
    schema = _schema("window_sample_manifest.jsonl")
    assert schema["properties"]["record_schema_version"] == {"const": "gate0.v1"}
    instance = _sample_target_instance()
    assert instance["record_schema_version"] == "gate0.v1"
    assert verifier.validate_instance(instance, schema) == []


def test_window_sample_manifest_payload_is_closed_over_the_emitted_properties(verifier):
    schema = _schema("window_sample_manifest.jsonl")
    payload = schema["properties"]["payload"]
    for emitted in ("stream_index", "dts_ticks", "frame_index", "source_frame_identity"):
        assert emitted in payload["properties"], emitted
    assert payload["additionalProperties"] is False


def test_policy_decisions_schema_admits_synthetic_sensitivity_consent(verifier):
    schema = _schema("policy_decisions.jsonl")
    assert "SYNTHETIC" in schema["properties"]["payload"]["properties"]["sensitivity_consent"]["enum"]
    assert verifier.validate_instance(_policy_instance("SYNTHETIC"), schema) == []


def test_ranked_candidates_schema_uses_frozen_gate0_record_schema_version(verifier):
    schema = _schema("ranked_candidates.jsonl")
    assert schema["properties"]["record_schema_version"] == {"const": "gate0.v1"}
    instance = _ranked_instance()
    assert instance["record_schema_version"] == "gate0.v1"
    assert verifier.validate_instance(instance, schema) == []


# --------------------------------------------------------------------------
# verifier wiring: --schemas must execute, not merely stat
# --------------------------------------------------------------------------

def test_schema_mode_rejects_a_real_checked_in_candidate_root():
    result = _run("--schemas", "--candidate-root", str(FIXTURE_ROOT))
    assert result.returncode == 30, result.stdout + result.stderr
    assert "SCHEMA_INVALID:" in result.stderr, result.stderr
    assert "record_id" in result.stderr, result.stderr


def test_schema_mode_accepts_a_fully_valid_candidate_root(tmp_path):
    root = _write_valid_candidate_root(tmp_path)
    result = _run("--schemas", "--candidate-root", str(root))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "schema_instances_validated=12" in result.stdout, result.stdout
    assert "schema_not_machine_readable=gate_decision.md" in result.stdout, result.stdout
    assert "schemas=PASS" in result.stdout, result.stdout


def test_schema_mode_without_candidate_root_still_passes_the_registry_check():
    result = _run("--schemas", "--artifact-count=13")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "schemas=PASS" in result.stdout


def _write_valid_candidate_root(tmp_path: Path) -> Path:
    root = tmp_path / "candidate"
    root.mkdir()
    (root / "gate_decision.md").write_text((FIXTURE_ROOT / "gate_decision.md").read_text(encoding="utf-8"), encoding="utf-8")
    documents = {
        "source_manifest.json": _envelope(
            "source_manifest_1",
            "occurrence_revision",
            {
                "occurrence_id": "occurrence_1",
                "revision_id": "rev_1",
                "content_id": "content_1",
                "locator": "synthetic://archive/one",
                "byte_count": 1,
                "digest_algorithm": "sha256",
                "content_digest": DIGEST,
                "stream_refs": [{"stream_index": 0, "stream_type": "video"}],
                "probe_ref": "probe_1",
                "discovery_authorization_id": "auth_1",
                "source_status": "INCLUDED",
                "relation_ids": [],
            },
        ),
        "discovery_authorizations.jsonl": _envelope(
            "discovery_authorization_1",
            "discovery_authorization",
            {
                "discovery_authorization_id": "auth_1",
                "occurrence_scope": ["occurrence_1"],
                "locator_scope": ["synthetic://archive/one"],
                "authority": "synthetic-authority",
                "purpose": "DISCOVER",
                "operations": ["DISCOVER"],
                "expires_at": "2099-01-01T00:00:00Z",
                "decision": "ALLOW",
                "decision_digest": DIGEST,
                "policy_decision_id": "policy_decision_1",
            },
        ),
        "policy_decisions.jsonl": _policy_instance("SYNTHETIC"),
        "split_manifest.json": _envelope(
            "split_manifest_1",
            "split_allocation",
            {
                "split_version": "v1",
                "relation_component_id": "component_1",
                "allocation": "DEVELOPMENT",
                "frozen_at": "2026-01-01T00:00:00Z",
                "relation_inventory_digest": DIGEST,
                "leakage_status": "VALID",
            },
        ),
        "queries.jsonl": _queries_instance(),
        "gold_events.jsonl": _envelope(
            "gold_event_1",
            "gold_event",
            {
                "assertion_id": "assertion_1",
                "interval_id": "interval_1",
                "query_id": "query_1",
                "revision_id": "rev_1",
                "reviewer_id": "reviewer_1",
                "grade": 1,
                "rationale": "synthetic",
                "label_version": "v1",
                "review_status": "ACCEPTED",
                "evidence_class": "MEASURED",
                "stream_index": 0,
                "time_domain": "SOURCE_PTS",
                "origin": {"numerator": 0, "denominator": 1},
                "start": {"numerator": 0, "denominator": 1},
                "end": {"numerator": 1, "denominator": 1},
                "time_base": {"numerator": 1, "denominator": 25},
                "endpoint_semantics": "HALF_OPEN",
                "precision": "tick",
                "producer_attempt_id": "attempt_1",
                "refinement_eligibility": "ELIGIBLE",
            },
        ),
        "window_judgments.jsonl": _envelope(
            "window_judgment_1",
            "window_judgment",
            {
                "judgment_id": "judgment_1",
                "assertion_id": "assertion_1",
                "query_id": "query_1",
                "window_id": "window_1",
                "arm_id": "arm_1",
                "reviewer_id": "reviewer_1",
                "grade": 1,
                "ambiguity": "NONE",
                "review_status": "ACCEPTED",
            },
        ),
        "window_sample_manifest.jsonl": _sample_target_instance(),
        "ranked_candidates.jsonl": _ranked_instance(),
        "run_manifest.json": {
            "schema_version": "gate0.run_manifest.v1",
            "run_id": "run_1",
            "gate_owner_id": "owner_1",
            "source_revision_ids": ["rev_1"],
            "config_digest": DIGEST,
            "dependency_lock_digest": DIGEST,
            "policy_decision_ids": ["policy_decision_1"],
            "thresholds": {
                "semantic_hit_at_10_num": 0,
                "semantic_hit_at_10_den": 1,
                "paired_lift_num": 0,
                "paired_lift_den": 1,
                "family_hit_at_10_num": 0,
                "family_hit_at_10_den": 1,
            },
            "runtime": {
                "python_version": "3.11.9",
                "os_release_digest": DIGEST,
                "runtime_executable_digest": DIGEST,
                "dependency_lock_digest": DIGEST,
                "config_digest": DIGEST,
                "blas_thread_control_digest": DIGEST,
                "tool_environment_digest": DIGEST,
            },
            "sandbox": {
                "bwrap_path": "/usr/bin/bwrap",
                "bwrap_version": "0.0.0",
                "bwrap_digest": DIGEST,
                "interpreter_path": "/usr/bin/python3",
                "interpreter_version": "3.11.9",
                "interpreter_digest": DIGEST,
                "read_only_mounts": ["REPO_ROOT"],
                "writable_mounts": ["OUTPUT_ROOT"],
                "clearenv": True,
                "net_unshared": True,
                "argv_digest": DIGEST,
                "mount_policy_digest": DIGEST,
                "child_network_sentinel": True,
            },
            "invocations": [],
            "blinding": {
                "mapping_version": "v1",
                "blind_mapping_digest": DIGEST,
                "token_map": [],
                "reviewer_count": 1,
                "reviewer_visible_fields": ["arm"],
                "reviewer_hidden_fields": ["model"],
                "access_scope": "T08_only",
            },
            "stage_transitions": [],
            "attempts": [],
            "artifact_envelopes": [],
            "representations": [],
            "repeat_comparisons": [],
            "status": "SUCCEEDED",
        },
        "runtime_and_failure_ledger.json": {"schema_version": "gate0.runtime_and_failure_ledger.v1", "events": []},
        "metrics.json": {"schema_version": "gate0.metrics.v1", "metrics": []},
    }
    assert set(documents) | {"gate_decision.md"} == set(REGISTRY["artifacts"])
    for name, document in documents.items():
        text = json.dumps(document) + "\n" if name.endswith(".jsonl") else json.dumps(document)
        (root / name).write_text(text, encoding="utf-8")
    return root


# --------------------------------------------------------------------------
# R7 DEFECT 1/2: the registered `$defs.repeat` row, its `$defs.id` pattern, and
# the write-side guard that refuses a non-conformant row before it is persisted.
# --------------------------------------------------------------------------

def _repeat_row(**changes) -> dict:
    row = {
        "comparison_id": "comparison_1",
        "attempt_id": "attempt_1",
        "mode": "frozen-index",
        "expected_input_digest": DIGEST,
        "observed_input_digest": DIGEST,
        "equal": True,
        "evidence_state": "MEASURED",
        "source_revision_ids": ["rev_1"],
        "metrics_digest": DIGEST,
        "created_at": "1970-01-01T00:00:00Z",
        "first_difference": None,
        "expected_observation_id": "predecessor_923135756928e8f394c6f67aac4b80ee",
        "observed_observation_id": "attempt_1",
        "expected_projection_digest": DIGEST,
        "observed_projection_digest": DIGEST,
    }
    row.update(changes)
    return row


def test_repeat_row_colon_bearing_identity_still_fails_the_registered_id_pattern(verifier):
    """`$defs.id` is NOT loosened: an opaque id must keep rejecting colons."""
    schema = _schema("run_manifest.json")
    row_schema = {"$defs": schema["$defs"], **schema["$defs"]["repeat"]}

    assert verifier.validate_instance(_repeat_row(), row_schema) == []
    errors = verifier.validate_instance(
        _repeat_row(expected_observation_id="predecessor:run-1"), row_schema)
    assert any("expected_observation_id" in error and "pattern" in error for error in errors), errors
    assert schema["$defs"]["id"]["pattern"] == "^[a-z0-9][a-z0-9_-]{0,127}$"


def test_cli_repeat_row_guard_refuses_a_colon_bearing_or_short_identity():
    """The write-side guard refuses before a violating row is ever appended."""
    from gate0.cli import _repeat_row_refusal_reason

    assert _repeat_row_refusal_reason(_repeat_row()) is None
    assert _repeat_row_refusal_reason(
        _repeat_row(expected_observation_id="predecessor:run-1")) == \
        "REPEAT_OBSERVATION_ID_NOT_SCHEMA_CONFORMANT"
    assert _repeat_row_refusal_reason(
        _repeat_row(observed_observation_id="Attempt-1")) == \
        "REPEAT_OBSERVATION_ID_NOT_SCHEMA_CONFORMANT"
    assert _repeat_row_refusal_reason(_repeat_row(expected_input_digest="0" * 63)) == \
        "REPEAT_COMPARISON_DIGEST_INVALID"
    assert _repeat_row_refusal_reason({**_repeat_row(), "extra": 1}) == \
        "REPEAT_COMPARISON_FIELD_MISMATCH"
