"""Preregistered one-axis comparison validation for Gate 1."""

from collections.abc import Mapping
from dataclasses import dataclass
import json
from typing import Any

from .errors import ErrorCode, Gate1Error
from .descriptors import MATERIAL_DESCRIPTOR_FIELDS


# Owner ruling (E-DELTA-3): `operation` and `input_mode` are material capability fields
# and required pinned controls, but they are NOT eligible treatment axes in the normal
# one-axis comparison primitive. `fixture_kind` and `provenance_refs` are not material at
# all, so they are excluded automatically.
_TREATMENT_FORBIDDEN_FIELDS = frozenset({"operation", "input_mode"})
_TREATABLE_FIELDS = MATERIAL_DESCRIPTOR_FIELDS - _TREATMENT_FORBIDDEN_FIELDS
_ABSENT = {"present": False}


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode(code), detail)


def _canonical(value: Any) -> str:
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError) as exc:
        _fail("INVALID_COMPARISON_VALUE", str(exc))


@dataclass(frozen=True, slots=True)
class TreatmentAxis:
    field: str
    values: tuple[Any, ...]

    def __post_init__(self) -> None:
        if self.field not in _TREATABLE_FIELDS:
            _fail("TREATMENT_FIELD_FORBIDDEN", str(self.field))
        if not isinstance(self.values, tuple) or len(self.values) < 2:
            _fail("INVALID_TREATMENT_VALUES", "at least two ordered values are required")
        if len({_canonical(value) for value in self.values}) != len(self.values):
            _fail("INVALID_TREATMENT_VALUES", "values must be unique")


@dataclass(frozen=True, slots=True)
class PinnedControls:
    values: dict[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.values, dict):
            _fail("INVALID_PINNED_CONTROLS", "expected object")
        unknown = set(self.values) - MATERIAL_DESCRIPTOR_FIELDS
        if unknown:
            _fail("PINNED_FIELD_FORBIDDEN", ", ".join(sorted(unknown)))
        for value in self.values.values():
            _canonical(value)


@dataclass(frozen=True, slots=True)
class ComparisonSpec:
    comparison_id: str
    arm_ids: tuple[str, ...]
    treatment: TreatmentAxis
    pinned: PinnedControls
    query_ids: tuple[str, ...] = ()
    candidate_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.comparison_id, str) or not self.comparison_id.strip():
            _fail("INVALID_COMPARISON_ID")
        if not isinstance(self.arm_ids, tuple) or len(self.arm_ids) < 2 or any(not isinstance(x, str) or not x.strip() for x in self.arm_ids):
            _fail("INVALID_COMPARISON_ARMS")
        if len(set(self.arm_ids)) != len(self.arm_ids):
            _fail("INVALID_COMPARISON_ARMS", "duplicate arm id")
        if self.treatment.field in self.pinned.values:
            _fail("TREATMENT_FIELD_ALSO_PINNED", self.treatment.field)
        # The frozen query universe is preregistration material: it must be declared here,
        # not derived from the ranking artifact the verifier is checking.
        if not isinstance(self.query_ids, tuple) or not self.query_ids or any(
                not isinstance(query, str) or not query.strip() for query in self.query_ids):
            _fail("INVALID_COMPARISON_QUERIES", "query_ids must be a non-empty tuple of identifiers")
        if len(set(self.query_ids)) != len(self.query_ids):
            _fail("INVALID_COMPARISON_QUERIES", "duplicate query id")
        # The candidate universe is preregistration material for the same reason: if it is
        # declared only by the candidate/ranking artifacts, a consistent relabel can
        # redefine its own population. Both universes are frozen here.
        if not isinstance(self.candidate_ids, tuple) or not self.candidate_ids or any(
                not isinstance(candidate, str) or not candidate.strip() for candidate in self.candidate_ids):
            _fail("INVALID_COMPARISON_CANDIDATES",
                  "candidate_ids must be a non-empty tuple of identifiers")
        if len(set(self.candidate_ids)) != len(self.candidate_ids):
            _fail("INVALID_COMPARISON_CANDIDATES", "duplicate candidate id")

    def to_canonical_projection(self) -> dict[str, Any]:
        """Project this preregistration into the closed ``comparison.v1`` document shape."""
        return {
            "schema_version": "1.0",
            "comparison_id": self.comparison_id,
            "arm_ids": list(self.arm_ids),
            "query_ids": list(self.query_ids),
            "candidate_ids": list(self.candidate_ids),
            "treatment": {
                "field": self.treatment.field,
                "values": [_jsonable(value) for value in self.treatment.values],
            },
            "pinned_controls": {
                field: _jsonable(self.pinned.values[field]) for field in sorted(self.pinned.values)
            },
        }


def _jsonable(value: Any) -> Any:
    """Reduce a projection value to plain JSON data (freezing artefacts included)."""
    if isinstance(value, Mapping):
        return {str(key): _jsonable(child) for key, child in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonable(child) for child in value]
    if isinstance(value, (set, frozenset)):
        return sorted((_jsonable(child) for child in value), key=repr)
    return value


def material_projection(descriptor: Any) -> dict[str, Any]:
    values = descriptor.values if hasattr(descriptor, "values") else descriptor
    if not isinstance(values, dict):
        _fail("INVALID_DESCRIPTOR_PROJECTION", "expected descriptor object")
    return {
        field: {"present": True, "value": values[field]} if field in values else dict(_ABSENT)
        for field in sorted(MATERIAL_DESCRIPTOR_FIELDS)
    }


def validate_comparison(spec: ComparisonSpec, arms: Any) -> None:
    from .descriptors import CapabilityDescriptor, validate_descriptor

    if not isinstance(spec, ComparisonSpec):
        _fail("INVALID_COMPARISON_SPEC")
    if not isinstance(arms, (list, tuple)) or len(arms) != len(spec.arm_ids):
        _fail("COMPARISON_ARM_COUNT_MISMATCH")
    descriptors = [
        arm if isinstance(arm, CapabilityDescriptor) else validate_descriptor(arm)
        for arm in arms
    ]
    projections = [material_projection(arm) for arm in descriptors]
    axis = spec.treatment.field

    # The frozen query universe must be declared by the preregistration itself. Without
    # this, a consistently re-digested ranking input/output could redefine its own query
    # population (relabel, drop or add) and still verify against nothing.
    projection = spec.to_canonical_projection()
    declared_queries = projection.get("query_ids")
    if not isinstance(declared_queries, list) or not declared_queries:
        _fail("INVALID_COMPARISON_QUERIES", "comparison must declare its frozen query universe")
    if list(spec.query_ids) != [str(query) for query in declared_queries]:
        _fail("INVALID_COMPARISON_QUERIES", "declared query_ids do not match the comparison spec")
    declared_candidates = projection.get("candidate_ids")
    if not isinstance(declared_candidates, list) or not declared_candidates:
        _fail("INVALID_COMPARISON_CANDIDATES",
              "comparison must declare its frozen candidate universe")
    if list(spec.candidate_ids) != [str(candidate) for candidate in declared_candidates]:
        _fail("INVALID_COMPARISON_CANDIDATES",
              "declared candidate_ids do not match the comparison spec")

    # Every arm must carry the same synthetic/observed claim class: mixing them inside one
    # comparison would let a synthetic arm borrow the authority of an observed one.
    fixture_kinds = {_canonical(arm.values.get("fixture_kind")) for arm in descriptors}
    if len(fixture_kinds) > 1:
        _fail("FIXTURE_KIND_MISMATCH", ", ".join(sorted(str(arm.values.get("fixture_kind")) for arm in descriptors)))

    # Canonical space must be common to all arms even when a representation varies.
    spaces = {_canonical(projection["canonical_space_ref"]) for projection in projections}
    if len(spaces) > 1:
        _fail("INCOMPATIBLE_SPACE_OR_REPRESENTATION", "canonical_space_ref differs across arms")

    changed = {
        field
        for field in MATERIAL_DESCRIPTOR_FIELDS
        if len({_canonical(projection[field]) for projection in projections}) > 1
    }
    if axis not in changed:
        _fail("TREATMENT_AXIS_NOT_VARYING", axis)
    # A material field that drifts without ever being declared in the frozen pin map is
    # undeclared drift. Only a field the preregistration actually pinned can count as a
    # second axis, so an omitted pin cannot conceal a difference (spec section 5).
    undeclared = (changed - {axis}) - set(spec.pinned.values)
    if undeclared:
        _fail("UNDECLARED_MATERIAL_DRIFT", ", ".join(sorted(changed - {axis})))
    if len(changed) > 1:
        _fail("MULTIPLE_MATERIAL_AXES", ", ".join(sorted(changed)))

    for index, projection in enumerate(projections):
        if not projection[axis].get("present"):
            _fail("TREATMENT_LEVEL_ABSENT", f"{axis}@{spec.arm_ids[index]}")
    # Arm identity and treatment level must stay index-bound. Comparing the treatment
    # levels as a set would accept a descriptor-row swap or an arm_ids reorder, letting a
    # run certify a false "this arm used that configuration" attribution.
    actual_treatments = [_canonical(projection[axis]["value"]) for projection in projections]
    declared_treatments = [_canonical(value) for value in spec.treatment.values]
    if len(declared_treatments) != len(projections):
        _fail("TREATMENT_VALUES_MISMATCH",
              f"{axis}: {len(declared_treatments)} declared levels for {len(projections)} arms")
    for index, (actual, declared) in enumerate(zip(actual_treatments, declared_treatments)):
        if actual != declared:
            _fail("TREATMENT_VALUES_MISMATCH",
                  f"{axis}@{spec.arm_ids[index]}: declared {declared!r}, arm records {actual!r}")

    expected_pins = MATERIAL_DESCRIPTOR_FIELDS - {axis}
    supplied_pins = set(spec.pinned.values)
    if supplied_pins != expected_pins:
        missing = expected_pins - supplied_pins
        extra = supplied_pins - expected_pins
        _fail("PINNED_CONTROL_SET_MISMATCH", f"missing={sorted(missing)}, extra={sorted(extra)}")
    mismatches = []
    for field in sorted(expected_pins):
        pin = spec.pinned.values[field]
        for index, projection in enumerate(projections):
            if _canonical(projection[field]) != _canonical(pin):
                mismatches.append(f"{field}@{spec.arm_ids[index]}")
    if mismatches:
        _fail("PINNED_CONTROL_MISMATCH", ", ".join(mismatches))

    # A ``canonical_space_ref`` treatment can never reach this point: differing canonical
    # spaces are rejected above as an incompatible space, so a representation axis is the
    # only interpretable representation-level treatment and it shares one canonical space.
