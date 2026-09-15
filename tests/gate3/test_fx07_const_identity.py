# tests/gate3/test_fx07_const_identity.py
#
# FX-7 regression module — `schema_subset.validate` must apply STRICT JSON
# IDENTITY for the `const` keyword.
#
# Defect (reproduced on the frozen candidate at base SHA
# 8a224acdbbfc0665104b3b916e20697a162206fd):
#
#   src/gate3/schema_subset.py:23
#       if "const" in schema and inst != schema["const"]: ...
#
#   This uses Python `==`/`!=`, where `0 == False` and `1 == True` are BOTH
#   True. A schema pinning `{"const": false}` therefore ADMITS the integers
#   `0` / `0.0`, and `{"const": true}` ADMITS `1` / `1.0`. JSON (and JSON
#   Schema draft 2020-12) distinguishes booleans from numbers, so all of those
#   records are authority-invalid.
#
#   Authority impact: A.1 `binding_eligible: {"const": false}`,
#   A.1 `asserts_policy_authorization: {"const": false}`,
#   A.11 `production_eligible` / `real_authority_eligible: {"const": false}`,
#   A.3 `produced_by_gate3_refinement_attempt: {"const": true}`.
#   `probe6_schema.py` (certification round 1, lane B) demonstrates case (d):
#   `binding_eligible: 0` validating with ZERO errors.
#
# Scope: `const` ONLY. Every other keyword's behaviour is pinned unchanged by
# the guard class at the bottom (notably `type`, which already excludes `bool`
# from `integer`/`number`). JSON Schema compares numbers mathematically, so
# `1` vs `1.0` MUST stay equal — the fix must distinguish bool from number
# without hardening number-vs-number.
#
# Authority: Appendix A A.1/A.3/A.11 (frozen schema files under schemas/gate3/).

import json
import pathlib
import unittest

from gate3.schema_subset import validate

SCHEMAS = pathlib.Path("schemas/gate3")


def _schema(name):
    """Load one frozen schema document from schemas/gate3/<name>.json."""
    return json.loads((SCHEMAS / f"{name}.json").read_text())


# --- Real-schema payload builders -----------------------------------------
# Each builder returns a record that the corresponding frozen schema ADMITS.
# An override injects exactly one authority-relevant delta, so the
# positive/negative pair differs only by the construct under test.

def _ingress(**over):
    payload = {
        "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
        "stream_index": 0, "time_domain": "source_pts",
        "origin_description": "fixture", "start": 0, "end": 50,
        "endpoint_semantics": "half_open", "evidence_assertion_refs": [],
        "producer_attempt_id": "att_up", "evidence_class": "MEASURED",
        "producer_kind": "deterministic_tool", "invocation_ref": "inv1",
        "precision": "source-pts", "uncertainty": "unknown",
        "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
        "observation_group_key": "grp1", "binding_eligible": False,
        "time_base_or_rate": {"num": 1, "den": 25},
    }
    payload.update(over)
    return payload


def _fixture_attestation(**over):
    payload = {
        "fixture_id": "fx1", "fixture_scope": "SYNTHETIC_FIXTURE",
        "principal_kind": "SYNTHETIC_HUMAN", "production_eligible": False,
        "real_authority_eligible": False,
        "generated_from_recipe_ref": "rec1", "recipe_digest": "rd1",
        "oracle_refs": [], "NOT_OBSERVED": [],
    }
    payload.update(over)
    return payload


def _refinement(**over):
    payload = {
        "refinement_id": "r1", "attempt_id": "att", "source_revision_id": "rev1",
        "source_content_digest": "d1", "stream_index": 0,
        "evidence_class": "MEASURED", "time_domain": "source_pts",
        "precision": "source-pts", "start_ticks": 0, "end_ticks": 50,
        "endpoint_semantics": "half_open", "time_base": {"num": 1, "den": 25},
        "method": {"tool": {"name": "t"}, "derivation": "enumerate",
                   "retained_enumeration": True},
        "method_kind": "deterministic", "replay_availability": "replayable",
        "produced_by_gate3_refinement_attempt": True,
    }
    payload.update(over)
    return payload


# ===========================================================================
# 1. RED — authority-invalid records the frozen validator ADMITS.
#    Every test in this class fails on the pre-fix code with the observed
#    text recorded in the lane memo (`validate(...) == []`, expected non-empty).
# ===========================================================================

class TestFx07ConstIdentityIsStrictInRealSchemas(unittest.TestCase):
    """`0`/`0.0` must never satisfy `{"const": false}`; `1` never `{"const": true}`."""

    # --- A.1 ingress_candidate -------------------------------------------------

    def test_A1_binding_eligible_rejects_integer_zero(self):
        # A.1: binding_eligible {"const": false}. `0 == False` in Python, so the
        # frozen validator returns [] and an authority-ineligible ingress record
        # is admitted as binding-eligible.
        errors = validate(_ingress(binding_eligible=0), _schema("ingress_candidate"))
        self.assertTrue(errors,
                        "A.1 pins binding_eligible to const false; integer 0 was admitted as False")

    def test_A1_binding_eligible_rejects_float_zero(self):
        # JSON Schema numbers are mathematical, but a bool const still only
        # matches a bool. `0.0 == False` in Python -> falsely admitted.
        errors = validate(_ingress(binding_eligible=0.0), _schema("ingress_candidate"))
        self.assertTrue(errors,
                        "A.1 pins binding_eligible to const false; float 0.0 was admitted as False")

    def test_A1_asserts_policy_authorization_rejects_integer_zero(self):
        # A.1: asserts_policy_authorization {"const": false}. An ingress record
        # carrying `0` must not pass the "candidate may not assert policy
        # authorization" pin.
        errors = validate(_ingress(asserts_policy_authorization=0),
                          _schema("ingress_candidate"))
        self.assertTrue(errors,
                        "A.1 pins asserts_policy_authorization to const false; integer 0 was admitted")

    # --- A.11 fixture_attestation ---------------------------------------------

    def test_A11_production_eligible_rejects_integer_zero(self):
        # A.11: production_eligible {"const": false}. A fixture that reports `0`
        # must not be admitted as production-ineligible-by-declaration.
        errors = validate(_fixture_attestation(production_eligible=0),
                          _schema("fixture_attestation"))
        self.assertTrue(errors,
                        "A.11 pins production_eligible to const false; integer 0 was admitted")

    def test_A11_real_authority_eligible_rejects_integer_zero(self):
        # A.11: real_authority_eligible {"const": false}. This is the
        # real-authority bar for synthetic fixtures.
        errors = validate(_fixture_attestation(real_authority_eligible=0),
                          _schema("fixture_attestation"))
        self.assertTrue(errors,
                        "A.11 pins real_authority_eligible to const false; integer 0 was admitted")

    def test_A11_eligible_pins_reject_zero_together(self):
        # probe6_schema.py case (e) — both pins set to `0` at once returned [].
        errors = validate(_fixture_attestation(production_eligible=0,
                                               real_authority_eligible=0),
                          _schema("fixture_attestation"))
        self.assertGreaterEqual(
            len(errors), 2,
            "A.11 pins both eligibility fields to const false; two 0s must yield two errors")

    # --- A.3 refinement --------------------------------------------------------

    def test_A3_produced_by_gate3_refinement_attempt_rejects_integer_one(self):
        # A.3: produced_by_gate3_refinement_attempt {"const": true}. `1 == True`
        # in Python, so `1` was admitted as the positive Gate-3 production mark.
        errors = validate(_refinement(produced_by_gate3_refinement_attempt=1),
                          _schema("refinement"))
        self.assertTrue(errors,
                        "A.3 pins produced_by_gate3_refinement_attempt to const true; integer 1 was admitted")

    def test_A3_produced_by_gate3_refinement_attempt_rejects_float_one(self):
        errors = validate(_refinement(produced_by_gate3_refinement_attempt=1.0),
                          _schema("refinement"))
        self.assertTrue(errors,
                        "A.3 pins produced_by_gate3_refinement_attempt to const true; float 1.0 was admitted")


# ===========================================================================
# 2. RED — the keyword itself must implement strict JSON identity for BOTH
#    directions, including the bool-const/number-instance pairing that no
#    frozen schema exercises (numeric const vs boolean instance).
# ===========================================================================

class TestFx07ConstIdentityKeywordSemantics(unittest.TestCase):
    """Direct `const` matrix: bool<->number must never cross-match."""

    def test_bool_const_false_rejects_zero(self):
        self.assertTrue(validate(0, {"const": False}),
                        "const false must not match the number 0")

    def test_bool_const_false_rejects_float_zero(self):
        self.assertTrue(validate(0.0, {"const": False}),
                        "const false must not match the number 0.0")

    def test_bool_const_true_rejects_one(self):
        self.assertTrue(validate(1, {"const": True}),
                        "const true must not match the number 1")

    def test_bool_const_true_rejects_float_one(self):
        self.assertTrue(validate(1.0, {"const": True}),
                        "const true must not match the number 1.0")

    def test_numeric_const_one_rejects_true(self):
        # The symmetric half: a NUMBER const must not be satisfied by a bool.
        self.assertTrue(validate(True, {"const": 1}),
                        "const 1 must not match the boolean true")

    def test_numeric_const_zero_rejects_false(self):
        self.assertTrue(validate(False, {"const": 0}),
                        "const 0 must not match the boolean false")

    def test_bool_const_false_rejects_bool_true(self):
        self.assertTrue(validate(True, {"const": False}))

    def test_bool_const_true_rejects_bool_false(self):
        self.assertTrue(validate(False, {"const": True}))

    def test_const_rejection_reports_the_pinned_value(self):
        # The error text must name the const and the offending instance so the
        # failure is diagnosable at the authority boundary.
        errors = validate(0, {"const": False})
        self.assertEqual(len(errors), 1)
        self.assertIn("const", errors[0])
        self.assertIn("0", errors[0])

    def test_nested_const_pin_is_enforced_by_identity(self):
        # A `const` nested under properties must obey the same rule (this is the
        # shape every frozen A.1/A.3/A.11 pin actually has).
        schema = {"type": "object", "additionalProperties": False,
                  "properties": {"flag": {"const": False}}, "required": ["flag"]}
        self.assertTrue(validate({"flag": 0}, schema))
        self.assertTrue(validate({"flag": 1}, schema))
        self.assertEqual(validate({"flag": False}, schema), [])

    def test_const_inside_array_items_is_enforced_by_identity(self):
        schema = {"type": "array", "items": {"const": True}}
        self.assertTrue(validate([1], schema))
        self.assertEqual(validate([True], schema), [])


# ===========================================================================
# 3. Positive controls (ALREADY_PASSES) — legitimate pins must stay admitted.
#    These prove the fix is not an over-tightening.
# ===========================================================================

class TestFx07LegitimateConstsStillValidate(unittest.TestCase):
    """The fix must not reject any authority-admitted record."""

    def test_A1_ingress_boolean_false_binding_eligible_is_admitted(self):
        self.assertEqual(validate(_ingress(binding_eligible=False),
                                  _schema("ingress_candidate")), [])

    def test_A1_ingress_boolean_false_asserts_policy_authorization_is_admitted(self):
        self.assertEqual(validate(_ingress(asserts_policy_authorization=False),
                                  _schema("ingress_candidate")), [])

    def test_A1_ingress_string_const_half_open_is_admitted(self):
        self.assertEqual(validate(_ingress(endpoint_semantics="half_open"),
                                  _schema("ingress_candidate")), [])

    def test_A11_boolean_false_eligibility_pins_are_admitted(self):
        self.assertEqual(validate(_fixture_attestation(production_eligible=False,
                                                       real_authority_eligible=False),
                                  _schema("fixture_attestation")), [])

    def test_A11_string_const_fixture_scope_is_admitted(self):
        self.assertEqual(validate(_fixture_attestation(fixture_scope="SYNTHETIC_FIXTURE"),
                                  _schema("fixture_attestation")), [])

    def test_A3_boolean_true_produced_by_gate3_refinement_attempt_is_admitted(self):
        self.assertEqual(validate(_refinement(produced_by_gate3_refinement_attempt=True),
                                  _schema("refinement")), [])

    def test_A3_string_consts_are_admitted(self):
        self.assertEqual(validate(_refinement(evidence_class="MEASURED",
                                              endpoint_semantics="half_open",
                                              method_kind="deterministic"),
                                  _schema("refinement")), [])

    def test_A2_prerevision_string_const_pending_is_admitted(self):
        payload = {"record_id": "pr1", "occurrence_ref": "drive://x",
                   "revision_resolution": "PENDING"}
        self.assertEqual(validate(payload, _schema("prerevision")), [])

    def test_A8_mapping_artifact_string_const_is_admitted(self):
        payload = {"mapping_id": "m1", "artifact_type": "mapping_artifact",
                   "digest": "d1", "parents": ["p1"], "producer_attempt_id": "att",
                   "retention": "RETENTION", "availability": "presentation",
                   "hop": "timeline_to_rendered", "method": "identity",
                   "mapping_form": "affine", "validated_sample": [0],
                   "residual": 0, "reconstruction": True}
        self.assertEqual(validate(payload, _schema("mapping_artifact")), [])

    def test_null_const_is_matched_only_by_null(self):
        self.assertEqual(validate(None, {"const": None}), [])
        self.assertTrue(validate(False, {"const": None}))
        self.assertTrue(validate(0, {"const": None}))

    def test_string_const_is_unaffected(self):
        self.assertEqual(validate("half_open", {"const": "half_open"}), [])
        self.assertTrue(validate("HALF_OPEN", {"const": "half_open"}))
        self.assertTrue(validate(0, {"const": "half_open"}))

    def test_numeric_const_still_accepts_the_mathematically_equal_number(self):
        # JSON Schema compares numbers mathematically: 1 and 1.0 ARE the same
        # JSON value. The fix must distinguish BOOL from NUMBER, not int from
        # float — over-hardening here would be a regression.
        self.assertEqual(validate(1, {"const": 1}), [])
        self.assertEqual(validate(1.0, {"const": 1}), [])
        self.assertEqual(validate(1, {"const": 1.0}), [])
        self.assertTrue(validate(2, {"const": 1}))

    def test_array_and_object_consts_are_unaffected(self):
        self.assertEqual(validate([1, 2], {"const": [1, 2]}), [])
        self.assertEqual(validate({"a": 1}, {"const": {"a": 1}}), [])
        self.assertTrue(validate([1, 3], {"const": [1, 2]}))


# ===========================================================================
# 4. Guard — every OTHER keyword keeps its current behaviour.
#    FX-7 is a `const`-identity fix and nothing else.
# ===========================================================================

class TestFx07OtherKeywordsUnchanged(unittest.TestCase):
    """`type`/`enum`/`minimum`/`minLength`/`minItems` must not regress."""

    def test_type_integer_still_excludes_boolean(self):
        self.assertEqual(validate(1, {"type": "integer"}), [])
        self.assertTrue(validate(True, {"type": "integer"}),
                        "type integer must keep excluding boolean")

    def test_type_number_still_excludes_boolean(self):
        self.assertEqual(validate(1.5, {"type": "number"}), [])
        self.assertTrue(validate(False, {"type": "number"}),
                        "type number must keep excluding boolean")

    def test_type_boolean_still_excludes_integers(self):
        self.assertEqual(validate(True, {"type": "boolean"}), [])
        self.assertTrue(validate(1, {"type": "boolean"}))
        self.assertTrue(validate(0, {"type": "boolean"}))

    def test_type_check_short_circuits_before_const(self):
        # A failing `type` returns early; the const branch must not add noise.
        errors = validate(1, {"type": "string", "const": "x"})
        self.assertEqual(len(errors), 1)

    def test_enum_is_unchanged_for_string_vocabularies(self):
        schema = {"enum": ["PASS", "FAIL", "NOT_RUN"]}
        self.assertEqual(validate("PASS", schema), [])
        self.assertTrue(validate("TOTALLY_BOGUS", schema))

    def test_minimum_still_ignores_booleans(self):
        self.assertEqual(validate(True, {"minimum": 5}), [])

    def test_minLength_and_minItems_are_unchanged(self):
        self.assertTrue(validate("", {"minLength": 1}))
        self.assertEqual(validate("x", {"minLength": 1}), [])
        self.assertTrue(validate([], {"minItems": 1}))
        self.assertEqual(validate([0], {"minItems": 1}), [])

    def test_allOf_if_then_conditionals_still_route(self):
        schema = {"allOf": [
            {"if": {"properties": {"k": {"enum": ["a"]}}}, "then": {"required": ["extra"]}}]}
        self.assertTrue(validate({"k": "a"}, schema))
        self.assertEqual(validate({"k": "a", "extra": 1}, schema), [])
        self.assertEqual(validate({"k": "b"}, schema), [])


if __name__ == "__main__":
    unittest.main()
