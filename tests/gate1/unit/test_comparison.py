import json
from pathlib import Path

import pytest

from gate1.comparison import (
    ComparisonSpec,
    PinnedControls,
    TreatmentAxis,
    material_projection,
    validate_comparison,
)
from gate1.descriptors import MATERIAL_DESCRIPTOR_FIELDS, validate_descriptor
from gate1.errors import Gate1Error


def descriptor(**updates):
    value = {
        "capability_id": "cap-a",
        "capability_revision": "rev-a",
        "operation": "embed_text",
        "input_modalities": [{"modality": "text", "mode": "query"}],
        "output_modalities": [{"modality": "vector"}],
        "config_digest": "a" * 64,
        "provenance_refs": [{"artifact_id": "prov-a"}],
        "fixture_kind": "SYNTHETIC",
        "canonical_space_ref": {"space_id": "space-a"},
        "canonical_representation_ref": {"representation_id": "repr-a"},
        "requested_model": "model-a",
        "runtime_status": "NOT_OBSERVED",
        "backend_status": "NOT_OBSERVED",
        "provider_status": "NOT_OBSERVED",
    }
    value.update(updates)
    return validate_descriptor(value)


def pair(left=None, right=None):
    return [descriptor(**(left or {})), descriptor(**(right or {}))]


def spec(field, arms, pins=None, **updates):
    values = []
    for d in arms:
        value = d.values.get(field)
        if value not in values:
            values.append(value)
    return ComparisonSpec(
        comparison_id="cmp-1",
        arm_ids=("arm-a", "arm-b"),
        treatment=TreatmentAxis(field=field, values=tuple(values)),
        pinned=PinnedControls(values=pins or {}),
        **updates,
    )


def test_bootstrap_imports_and_comparison_schema_is_closed():
    schema_path = Path(__file__).parents[3] / "schemas" / "gate1" / "comparison.v1.json"
    schema = json.loads(schema_path.read_text())
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["additionalProperties"] is False
    assert schema["$defs"]["treatment"]["additionalProperties"] is False
    assert "compound" not in schema["properties"]


def test_one_declared_material_axis_varies_and_all_other_material_fields_are_pinned():
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}},
    )
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    validate_comparison(spec("canonical_representation_ref", arms, pins), arms)


def test_two_material_axes_are_rejected_with_complete_drift_set():
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}, "operation": "embed_video"},
    )
    comparison = spec("canonical_representation_ref", arms, {"operation": "embed_text"})
    with pytest.raises(Gate1Error, match="MULTIPLE_MATERIAL_AXES") as err:
        validate_comparison(comparison, arms)
    assert "operation" in str(err.value) and "canonical_representation_ref" in str(err.value)


def test_declared_axis_must_actually_vary():
    arms = pair()
    comparison = ComparisonSpec("cmp-1", ("arm-a", "arm-b"), TreatmentAxis("operation", ("embed_text", "embed_video")), PinnedControls({}))
    with pytest.raises(Gate1Error, match="TREATMENT_AXIS_NOT_VARYING"):
        validate_comparison(comparison, arms)


def test_omitted_pin_is_rejected_even_when_the_axis_is_otherwise_clean():
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}},
    )
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f not in {"canonical_representation_ref", "operation"}}
    with pytest.raises(Gate1Error, match="PINNED_CONTROL_SET_MISMATCH") as err:
        validate_comparison(spec("canonical_representation_ref", arms, pins), arms)
    assert "operation" in str(err.value)


@pytest.mark.parametrize("field,changed", [("operation", "embed_video"), ("config_digest", "b" * 64)])
def test_omitted_pin_and_opaque_digest_or_identity_cannot_hide_material_drift(field, changed):
    left = {"canonical_representation_ref": {"representation_id": "repr-a"}}
    right = {"canonical_representation_ref": {"representation_id": "repr-b"}, field: changed}
    arms = pair(left, right)
    axis = "canonical_representation_ref"
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f not in {axis, field}}
    comparison = spec(axis, arms, pins)
    with pytest.raises(Gate1Error, match="MULTIPLE_MATERIAL_AXES") as err:
        validate_comparison(comparison, arms)
    assert field in str(err.value)


def test_canonical_space_drift_is_rejected_as_incompatible():
    arms = pair({"canonical_representation_ref": {"representation_id": "repr-a"}}, {"canonical_space_ref": {"space_id": "space-b"}, "canonical_representation_ref": {"representation_id": "repr-b"}})
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    with pytest.raises(Gate1Error, match="INCOMPATIBLE_SPACE_OR_REPRESENTATION"):
        validate_comparison(spec("canonical_representation_ref", arms, pins), arms)


@pytest.mark.parametrize("field", ["capability_id", "capability_revision", "provenance_refs", "fixture_kind"])
def test_identity_provenance_and_fixture_fields_cannot_be_treatment(field):
    arms = pair()
    with pytest.raises(Gate1Error, match="TREATMENT_FIELD_FORBIDDEN"):
        TreatmentAxis(field=field, values=("a", "b"))


def test_policy_authorization_arm_path_order_and_record_identity_cannot_be_treatments():
    for field in ("policy_decision_id", "authorization_id", "arm_id", "path", "order", "record_id"):
        with pytest.raises(Gate1Error, match="TREATMENT_FIELD_FORBIDDEN"):
            TreatmentAxis(field=field, values=("a", "b"))


def test_generic_compound_bypass_is_not_accepted():
    with pytest.raises(TypeError):
        ComparisonSpec("cmp", ("a", "b"), TreatmentAxis("operation", ("x", "y")), PinnedControls({}), compound=True)


def test_incompatible_space_or_representation_is_rejected():
    arms = pair(
        {"canonical_space_ref": {"space_id": "space-a"}, "canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_space_ref": {"space_id": "space-b"}, "canonical_representation_ref": {"representation_id": "repr-b"}},
    )
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f not in {"canonical_space_ref", "canonical_representation_ref"}}
    with pytest.raises(Gate1Error, match="INCOMPATIBLE_SPACE_OR_REPRESENTATION"):
        validate_comparison(spec("canonical_representation_ref", arms, pins), arms)


def test_measured_runtime_observations_are_not_material_numeric_pins():
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}},
    )
    observations = [{"wall_clock_ms": 1.0, "memory_bytes": 100}, {"wall_clock_ms": 900.0, "memory_bytes": 9000}]
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    validate_comparison(spec("canonical_representation_ref", arms, pins), arms)
    assert observations[0] != observations[1]


@pytest.mark.parametrize("field,value", [("requested_model", "model-b"), ("runtime", "runtime-b"), ("backend", "backend-b"), ("config_digest", "b" * 64)])
def test_applicable_model_runtime_backend_or_configuration_can_be_treatment(field, value):
    arms = pair({field: "model-a" if field != "config_digest" else "a" * 64}, {field: value})
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != field}
    validate_comparison(spec(field, arms, pins), arms)


def test_material_projection_uses_underlying_values_not_opaque_ids():
    arms = pair({"capability_id": "opaque-a", "canonical_representation_ref": {"representation_id": "repr-a"}}, {"capability_id": "opaque-b", "canonical_representation_ref": {"representation_id": "repr-b"}})
    assert material_projection(arms[0])["canonical_representation_ref"] != material_projection(arms[1])["canonical_representation_ref"]
    assert set(material_projection(arms[0])) == MATERIAL_DESCRIPTOR_FIELDS
