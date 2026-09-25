import dataclasses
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


QUERY_IDS = ("q1", "q2")
CANDIDATE_IDS = ("c1", "c2", "c3")


def spec(field, arms, pins=None, **updates):
    values = []
    for d in arms:
        value = d.values.get(field)
        if value not in values:
            values.append(value)
    updates.setdefault("query_ids", QUERY_IDS)
    updates.setdefault("candidate_ids", CANDIDATE_IDS)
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
    comparison = ComparisonSpec("cmp-1", ("arm-a", "arm-b"), TreatmentAxis("config_digest", ("a" * 64, "b" * 64)), PinnedControls({}), QUERY_IDS, CANDIDATE_IDS)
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
def test_omitted_pin_does_not_hide_material_drift(field, changed):
    """The approved plan's essential oracle for Task 3.

    A material field that differs across arms but was never declared in the
    preregistered pin map is *undeclared drift*, which is a distinct rejection
    from two-or-more declared axes (spec section 5).
    """
    left = {"canonical_representation_ref": {"representation_id": "repr-a"}}
    right = {"canonical_representation_ref": {"representation_id": "repr-b"}, field: changed}
    arms = pair(left, right)
    axis = "canonical_representation_ref"
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f not in {axis, field}}
    with pytest.raises(Gate1Error, match="UNDECLARED_MATERIAL_DRIFT") as err:
        validate_comparison(spec(axis, arms, pins), arms)
    assert field in str(err.value)


def test_axis_level_absent_on_an_arm_is_a_named_error():
    # api_revision is optional and absent from the default descriptor: one arm declares it,
    # the other does not, so the declared axis has no level on the second arm. That must be
    # a named Gate1Error rather than a raw KeyError escaping the fail-closed contract.
    arms = [descriptor(api_revision="api-2"), descriptor()]
    with pytest.raises(Gate1Error, match="TREATMENT_LEVEL_ABSENT"):
        validate_comparison(spec("api_revision", arms, {}), arms)


def test_mixed_synthetic_and_observed_arms_are_rejected():
    arms = [
        descriptor(fixture_kind="SYNTHETIC", canonical_representation_ref={"representation_id": "repr-a"}),
        descriptor(fixture_kind="OBSERVED", canonical_representation_ref={"representation_id": "repr-b"}),
    ]
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    with pytest.raises(Gate1Error, match="FIXTURE_KIND_MISMATCH"):
        validate_comparison(spec("canonical_representation_ref", arms, pins), arms)


def test_measured_runtime_indicators_cannot_be_pinned():
    with pytest.raises(Gate1Error, match="PINNED_FIELD_FORBIDDEN") as err:
        PinnedControls({"wall_clock_ms": 1.0, "memory_bytes": 100})
    assert "wall_clock_ms" in str(err.value) and "memory_bytes" in str(err.value)


def test_comparison_spec_projection_matches_closed_schema():
    schema_path = Path(__file__).parents[3] / "schemas" / "gate1" / "comparison.v1.json"
    schema = json.loads(schema_path.read_text())
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}},
    )
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    projection = spec("canonical_representation_ref", arms, pins).to_canonical_projection()
    assert set(projection) == set(schema["required"]) == set(schema["properties"])
    assert projection["treatment"]["field"] == "canonical_representation_ref"
    assert len(projection["arm_ids"]) >= 2
    assert json.loads(json.dumps(projection, sort_keys=True)) == json.loads(json.dumps(projection))


def test_canonical_space_drift_is_rejected_as_incompatible():
    arms = pair({"canonical_representation_ref": {"representation_id": "repr-a"}}, {"canonical_space_ref": {"space_id": "space-b"}, "canonical_representation_ref": {"representation_id": "repr-b"}})
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    with pytest.raises(Gate1Error, match="INCOMPATIBLE_SPACE_OR_REPRESENTATION"):
        validate_comparison(spec("canonical_representation_ref", arms, pins), arms)


@pytest.mark.parametrize("field", ["capability_id", "capability_revision", "provenance_refs", "fixture_kind",
                                    "operation", "input_mode"])
def test_identity_provenance_and_fixture_fields_cannot_be_treatment(field):
    arms = pair()
    with pytest.raises(Gate1Error, match="TREATMENT_FIELD_FORBIDDEN"):
        TreatmentAxis(field=field, values=("a", "b"))


def test_policy_authorization_arm_path_order_and_record_identity_cannot_be_treatments():
    for field in ("policy_decision_id", "authorization_id", "arm_id", "path", "order", "record_id"):
        with pytest.raises(Gate1Error, match="TREATMENT_FIELD_FORBIDDEN"):
            TreatmentAxis(field=field, values=("a", "b"))


def test_generic_compound_bypass_is_not_accepted():
    # A compound comparison cannot be expressed: the model accepts no such argument
    # and the closed comparison schema declares no such property.
    with pytest.raises(TypeError):
        ComparisonSpec("cmp", ("a", "b"), TreatmentAxis("config_digest", ("x", "y")), PinnedControls({}), compound=True)
    assert "compound" not in {field.name for field in dataclasses.fields(ComparisonSpec)}
    schema_path = Path(__file__).parents[3] / "schemas" / "gate1" / "comparison.v1.json"
    assert "compound" not in json.loads(schema_path.read_text())["properties"]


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
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != "canonical_representation_ref"}
    # Unequal measured runtime observations on otherwise pinned arms must not fail validation.
    validate_comparison(spec("canonical_representation_ref", arms, pins), arms)
    # Measured runtime quantities are absent from the material projection, so they can be
    # neither pinned by default nor used as a treatment axis.
    assert "wall_clock_ms" not in MATERIAL_DESCRIPTOR_FIELDS and "memory_bytes" not in MATERIAL_DESCRIPTOR_FIELDS
    with pytest.raises(Gate1Error, match="PINNED_FIELD_FORBIDDEN"):
        PinnedControls({"wall_clock_ms": 1.0, "memory_bytes": 9000})
    with pytest.raises(Gate1Error, match="TREATMENT_FIELD_FORBIDDEN"):
        TreatmentAxis(field="wall_clock_ms", values=(1.0, 900.0))


@pytest.mark.parametrize("field,value", [("requested_model", "model-b"), ("runtime", "runtime-b"), ("backend", "backend-b"), ("config_digest", "b" * 64)])
def test_applicable_model_runtime_backend_or_configuration_can_be_treatment(field, value):
    arms = pair({field: "model-a" if field != "config_digest" else "a" * 64}, {field: value})
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f != field}
    validate_comparison(spec(field, arms, pins), arms)


def test_material_projection_uses_underlying_values_not_opaque_ids():
    arms = pair({"capability_id": "opaque-a", "canonical_representation_ref": {"representation_id": "repr-a"}}, {"capability_id": "opaque-b", "canonical_representation_ref": {"representation_id": "repr-b"}})
    assert material_projection(arms[0])["canonical_representation_ref"] != material_projection(arms[1])["canonical_representation_ref"]
    assert set(material_projection(arms[0])) == MATERIAL_DESCRIPTOR_FIELDS


# --- Owner ruling (E-DELTA-3): operation and input_mode are MATERIAL + PINNED, not treatments ---

@pytest.mark.parametrize("field", ["operation", "input_mode"])
def test_owner_ruling_forbids_operation_and_input_mode_as_treatment(field):
    with pytest.raises(Gate1Error, match="TREATMENT_FIELD_FORBIDDEN"):
        TreatmentAxis(field=field, values=("a", "b"))


@pytest.mark.parametrize("field", ["operation", "input_mode"])
def test_ruling_keeps_operation_and_input_mode_in_the_material_projection(field):
    assert field in MATERIAL_DESCRIPTOR_FIELDS
    assert field in material_projection(descriptor())


def test_ruling_requires_operation_as_a_pinned_control():
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}},
    )
    axis = "canonical_representation_ref"
    # omitting the operation pin must fail closed
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f not in {axis, "operation"}}
    with pytest.raises(Gate1Error, match="PINNED_CONTROL_SET_MISMATCH") as err:
        validate_comparison(spec(axis, arms, pins), arms)
    assert "operation" in str(err.value)


def test_ruling_differing_unpinned_operation_still_fails_closed():
    arms = pair(
        {"canonical_representation_ref": {"representation_id": "repr-a"}},
        {"canonical_representation_ref": {"representation_id": "repr-b"}, "operation": "embed_video"},
    )
    axis = "canonical_representation_ref"
    pins = {f: material_projection(arms[0])[f] for f in MATERIAL_DESCRIPTOR_FIELDS if f not in {axis, "operation"}}
    with pytest.raises(Gate1Error, match="UNDECLARED_MATERIAL_DRIFT"):
        validate_comparison(spec(axis, arms, pins), arms)


def test_shipped_schema_treatment_enum_matches_the_owner_ruling():
    """Finding 3: the shipped comparison schema must not admit operation/input_mode as axes."""
    schema = json.loads((Path(__file__).parents[3] / "schemas" / "gate1" / "comparison.v1.json").read_text())
    treatment = set(schema["$defs"]["treatmentField"]["enum"])
    assert treatment == set(MATERIAL_DESCRIPTOR_FIELDS) - {"operation", "input_mode"}
    assert set(schema["$defs"]["materialField"]["enum"]) == set(MATERIAL_DESCRIPTOR_FIELDS)
