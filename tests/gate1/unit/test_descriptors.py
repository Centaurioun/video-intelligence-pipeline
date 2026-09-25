import pytest
import json
from pathlib import Path

from gate1.descriptors import ALLOWED_DESCRIPTOR_FIELDS, validate_descriptor
from gate1.errors import Gate1Error


def synthetic_descriptor(**updates):
    value = {
        "capability_id": "cap-1",
        "capability_revision": "r1",
        "operation": "embed_text",
        "input_modalities": [{"modality": "text", "mode": "query"}],
        "output_modalities": [{"modality": "vector"}],
        "config_digest": "a" * 64,
        "runtime_status": "NOT_OBSERVED",
        "backend_status": "NOT_OBSERVED",
        "timing_status": "NOT_OBSERVED",
        "provider_family": "unknown",
        "provenance_refs": [],
        "canonical_space_ref": {"space_id": "space-1"},
        "fixture_kind": "SYNTHETIC",
    }
    value.update(updates)
    return value


def test_descriptor_requires_capability_revision_and_tagged_modalities():
    raw = synthetic_descriptor()
    assert validate_descriptor(raw).values["capability_revision"] == "r1"
    for key in ("capability_revision", "input_modalities", "output_modalities"):
        missing = dict(raw)
        missing.pop(key)
        with pytest.raises(Gate1Error):
            validate_descriptor(missing)


def test_descriptor_rejects_missing_operation_or_config_digest():
    for key in ("operation", "config_digest"):
        raw = synthetic_descriptor()
        raw.pop(key)
        with pytest.raises(Gate1Error):
            validate_descriptor(raw)


def test_closed_descriptor_rejects_unknown_field():
    raw = synthetic_descriptor(surprise=True)
    with pytest.raises(Gate1Error, match="UNKNOWN_DESCRIPTOR_FIELD"):
        validate_descriptor(raw)
    assert set(synthetic_descriptor()) <= ALLOWED_DESCRIPTOR_FIELDS


def test_unobserved_runtime_backend_and_timing_remain_unresolved():
    result = validate_descriptor(synthetic_descriptor())
    assert result.runtime_status == "NOT_OBSERVED"


def test_synthetic_fixture_cannot_claim_resolved_provider_or_measured_timing():
    for key, value in (("provider_status", "OBSERVED"), ("model_status", "OBSERVED"), ("backend_status", "OBSERVED"), ("runtime_status", "OBSERVED"), ("api_status", "OBSERVED"), ("timing_status", "OBSERVED"), ("validation_status", "OBSERVED")):
        with pytest.raises(Gate1Error, match="SYNTHETIC_RESOLUTION_FORBIDDEN"):
            validate_descriptor(synthetic_descriptor(**{key: value}))


def test_provider_family_does_not_imply_operation_support():
    raw = synthetic_descriptor(provider_family="vendor-x")
    assert validate_descriptor(raw).values["operation"] == "embed_text"


def test_descriptor_provenance_refs_are_typed_and_resolvable():
    with pytest.raises(Gate1Error, match="INVALID_PROVENANCE_REF"):
        validate_descriptor(synthetic_descriptor(provenance_refs=[{"id": "x"}]))


def test_descriptor_references_canonical_space_without_redefining_it():
    assert validate_descriptor(synthetic_descriptor()).to_canonical_projection()["canonical_space_ref"] == {"space_id": "space-1"}
    with pytest.raises(Gate1Error, match="CANONICAL_SPACE_REDEFINITION"):
        validate_descriptor(synthetic_descriptor(space_id="other"))


def test_scalar_typed_refs_and_status_ids_are_validated():
    from gate1.descriptors import validate_envelope

    for key, value in (("capability_ref", "cap"), ("split_ref", {"artifact_id": "wrong-kind"}), ("ranking_artifact_ref", "rank"), ("report_artifact_ref", "report")):
        env = {"comparison_id": "cmp", "protocol_id": "p", "arm_id": "a", "run_id": "r", "attempt_id": "t", "stage_status": "SUCCEEDED", "ranking_artifact_ref": {"artifact_id": "rank"}, "ranking_artifact_digest": "b" * 64, "evaluation_input_refs": [{"evaluation_input_id": "ev"}], key: value}
        with pytest.raises(Gate1Error):
            validate_envelope(env, "evaluation")
    for key, value in (("run_id", ""), ("attempt_id", " "), ("stage_status", "")):
        env = {"comparison_id": "cmp", "protocol_id": "p", "arm_id": "a", "run_id": "r", "attempt_id": "t", "stage_status": "SUCCEEDED", key: value}
        with pytest.raises(Gate1Error):
            validate_envelope(env, "ranking")


@pytest.mark.parametrize("kind", ["ranking", "candidate", "arm_output"])
def test_pre_evaluation_envelope_rejects_evaluation_and_report_artifact_refs(kind):
    from gate1.descriptors import validate_envelope

    base = {"comparison_id": "cmp", "protocol_id": "p", "arm_id": "a", "run_id": "r", "attempt_id": "t", "stage_status": "SUCCEEDED"}
    for key, value in (("evaluation_input_refs", [{"evaluation_input_id": "eval-in"}]), ("report_artifact_ref", {"report_artifact_id": "report"}), ("ranking_artifact_ref", {"artifact_id": "rank"}), ("ranking_artifact_digest", "b" * 64)):
        with pytest.raises(Gate1Error):
            validate_envelope({**base, key: value}, kind)


def test_descriptor_observation_scalar_types_and_modality_tag_parity():
    for key in ("provider_family", "requested_model", "resolved_model", "backend", "runtime", "api_revision", "timing_semantics"):
        with pytest.raises(Gate1Error):
            validate_descriptor(synthetic_descriptor(**{key: 1}))
    with pytest.raises(Gate1Error):
        validate_descriptor(synthetic_descriptor(fixture_kind=None))
    with pytest.raises(Gate1Error):
        validate_descriptor(synthetic_descriptor(output_modalities=[{"modality": "vector", "mode": "invalid"}]))


def test_canonical_reference_tag_must_match_field():
    with pytest.raises(Gate1Error):
        validate_descriptor(synthetic_descriptor(canonical_space_ref={"representation_id": "rep-1"}))
    with pytest.raises(Gate1Error):
        validate_descriptor(synthetic_descriptor(canonical_representation_ref={"space_id": "space-1"}))


def test_schema_partitions_and_python_contract_stay_aligned():
    root = Path(__file__).parents[3] / "schemas" / "gate1"
    descriptor_schema = json.loads((root / "capability_descriptor.v1.json").read_text())
    assert "fixture_kind" in descriptor_schema["required"]
    assert descriptor_schema["properties"]["fixture_kind"]["enum"] == ["SYNTHETIC", "OBSERVED"]
    for name in ("ranking", "candidate", "arm_output"):
        schema = json.loads((root / f"{name}_envelope.v1.json").read_text())
        assert not {"ranking_artifact_ref", "ranking_artifact_digest", "evaluation_input_refs", "report_artifact_ref"} & set(schema["properties"])
    evaluation = json.loads((root / "evaluation_envelope.v1.json").read_text())
    assert {"ranking_artifact_ref", "ranking_artifact_digest", "evaluation_input_refs", "report_artifact_ref"} <= set(evaluation["properties"])
    label_ref = evaluation["properties"]["label_version_ref"]
    assert label_ref["required"] == ["artifact_id"]
    assert set(label_ref["properties"]) == {"artifact_id"}
    assert label_ref["additionalProperties"] is False


def test_envelope_schema_uses_only_kind_as_discriminator():
    root = Path(__file__).parents[3] / "schemas" / "gate1"
    for name in ("ranking", "candidate", "arm_output", "evaluation"):
        schema = json.loads((root / f"{name}_envelope.v1.json").read_text())
        assert "stage" not in schema["properties"]
    from gate1.descriptors import validate_envelope

    with pytest.raises(Gate1Error, match="UNKNOWN_ENVELOPE_FIELD"):
        validate_envelope({"comparison_id": "cmp", "protocol_id": "p", "arm_id": "a", "run_id": "r", "attempt_id": "t", "stage_status": "SUCCEEDED", "stage": "ranking"}, "ranking")


def test_schema_scalar_reference_domains_and_nonempty_fields_match_python():
    root = Path(__file__).parents[3] / "schemas" / "gate1"
    for name in ("ranking", "candidate", "arm_output", "evaluation"):
        props = json.loads((root / f"{name}_envelope.v1.json").read_text())["properties"]
        for field, identifier in (("capability_ref", "capability_id"), ("split_ref", "split_id"), ("ranking_artifact_ref", "artifact_id"), ("report_artifact_ref", "report_artifact_id")):
            if field not in props:
                continue
            schema = props[field]
            assert schema["required"] == [identifier]
            assert set(schema["properties"]) == {identifier}
        for field in ("comparison_id", "protocol_id", "arm_id", "run_id", "attempt_id"):
            assert props[field]["minLength"] == 1
        assert props["stage_status"]["minLength"] == 1
    descriptor_props = json.loads((root / "capability_descriptor.v1.json").read_text())["properties"]
    for field, identifier in (("canonical_space_ref", "space_id"), ("canonical_representation_ref", "representation_id")):
        assert descriptor_props[field]["required"] == [identifier]
        assert set(descriptor_props[field]["properties"]) == {identifier}


@pytest.mark.parametrize("kind", ["ranking", "candidate", "arm_output"])
def test_each_pre_evaluation_envelope_rejects_label_fields_and_label_refs(kind):
    from gate1.descriptors import validate_envelope

    envelope = {"comparison_id": "cmp", "protocol_id": "p", "arm_id": "a", "capability_ref": "c", "stage": kind}
    for key in ("gold_label_refs", "judgment_refs", "reviewer_refs", "label_version_ref"):
        with pytest.raises(Gate1Error):
            validate_envelope({**envelope, key: ["label-1"]}, kind)


def test_evaluation_envelope_binds_labels_only_after_sealed_ranking():
    from gate1.descriptors import validate_envelope

    base = {"comparison_id": "cmp", "protocol_id": "p", "arm_id": "a", "run_id": "r", "attempt_id": "t", "stage_status": "SUCCEEDED", "ranking_artifact_ref": {"artifact_id": "rank"}, "ranking_artifact_digest": "b" * 64, "evaluation_input_refs": [{"evaluation_input_id": "eval-in"}], "label_version_ref": {"artifact_id": "labels"}}
    assert validate_envelope(base, "evaluation").to_canonical_projection()["ranking_artifact_digest"] == "b" * 64
    with pytest.raises(Gate1Error, match="EVALUATION_REQUIRES_SEALED_RANKING_AND_INPUTS"):
        validate_envelope({k: v for k, v in base.items() if k != "ranking_artifact_ref"}, "evaluation")
