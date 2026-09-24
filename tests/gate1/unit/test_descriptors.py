import pytest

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
