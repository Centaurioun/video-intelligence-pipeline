# tests/gate3/test_fx08_ingress_boolean_identity.py
#
# FX-8 regression module — the PRODUCER seam of `asserts_policy_authorization`
# must apply boolean IDENTITY, not Python truthiness.
#
# Authority (frozen Appendix A.1):
#   schemas/gate3/ingress_candidate.json:42
#       "asserts_policy_authorization": {"const": false}
#   The only value A.1 admits for this OPTIONAL member is the JSON boolean
#   `false`. JSON Schema `const` equality is type-aware (draft 2020-12): the
#   integer `0`, the float `0.0`, the empty string/array/object and `null` are
#   NOT equal to `false`, so an emitted record carrying any of them fails the
#   frozen schema.
#
# Defect (reproduced on the frozen candidate at base SHA
# ec59280d9699c33c11e449a9d272fa2732f391a3), src/gate3/ingress.py:123:
#
#       if raw.get("asserts_policy_authorization"): reasons.append(...)
#
#   Python truthiness means every FALSY-but-NON-BOOLEAN value (`0`, `0.0`, `""`,
#   `[]`, `{}`, `None`) does not trip `CANDIDATE_MAY_NOT_ASSERT_POLICY`, and the
#   value then lands in the emitted record via `A1_OPTIONAL_FIELDS`
#   (ingress.py:25). The rule "an ingress candidate may never assert policy
#   authorization" is therefore bypassed by a caller sending `0`.
#
#   Lane R3's FX-7 fix made the SCHEMA layer type-aware, so the emitted record is
#   now caught downstream — but "downstream catches it" is not a producer fix:
#   `validate_candidate` must not return ADMITTED with a record it knows is
#   A.1-invalid. This module pins the producer seam itself.
#
# Scope: `asserts_policy_authorization` ONLY. The adjacent latent `enum`
# identity residual recorded by R3 (every frozen enum is string-only, so it is
# not reachable) is deliberately left alone.

import json
import pathlib
import unittest

from gate3.ingress import validate_candidate
from gate3.schema_subset import validate

SCHEMA = json.loads(pathlib.Path("schemas/gate3/ingress_candidate.json").read_text())

# A minimal A.1 payload that the producer ADMITS with no downgrades: the field
# under test is the ONLY delta in every case below.
BASE_A1 = {
    "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
    "stream_index": 0, "time_domain": "semantic_seconds",
    "origin_description": "fx08", "start": 0, "end": 50,
    "endpoint_semantics": "half_open", "evidence_assertion_refs": [],
    "producer_attempt_id": "att_fx08", "evidence_class": "MEASURED",
    "producer_kind": "deterministic_tool", "invocation_ref": "inv1",
    "precision": "semantic-window", "uncertainty": "unknown",
    "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
}

NOT_BOOLEAN = "ASSERTS_POLICY_AUTHORIZATION_NOT_BOOLEAN"
MAY_NOT_ASSERT = "CANDIDATE_MAY_NOT_ASSERT_POLICY"

# Falsy-but-non-boolean values: each is a distinct JSON type outside the
# boolean domain of A.1's `{"const": false}`.
FALSY_NON_BOOLEAN = (0, 0.0, "", [], {}, None)
# Truthy-but-non-boolean values: also outside the boolean domain.
TRUTHY_NON_BOOLEAN = (1, 1.0, "false", [0], {"x": 0})


def _with(value):
    """BASE_A1 plus exactly one `asserts_policy_authorization` delta."""
    raw = dict(BASE_A1)
    raw["asserts_policy_authorization"] = value
    return raw


class TestFx08HonestBaselineIsAdmitted(unittest.TestCase):
    """Positive controls: the pre-fix contract that must be preserved exactly."""

    def test_field_absent_is_admitted(self):
        out = validate_candidate(dict(BASE_A1))
        self.assertEqual(out["disposition"], "ADMITTED")
        self.assertNotIn("asserts_policy_authorization", out["record"])

    def test_genuine_boolean_false_is_admitted(self):
        out = validate_candidate(_with(False))
        self.assertEqual(out["disposition"], "ADMITTED")
        self.assertEqual(out["reason_codes"], [])
        # JSON `false` is exactly what A.1 `{"const": false}` admits, so the
        # emitted record is schema-valid and the value survives as a bool.
        self.assertIs(out["record"]["asserts_policy_authorization"], False)

    def test_absent_and_false_records_validate_against_frozen_a1(self):
        for raw in (dict(BASE_A1), _with(False)):
            with self.subTest(raw=raw.get("asserts_policy_authorization", "<absent>")):
                out = validate_candidate(raw)
                self.assertEqual(out["disposition"], "ADMITTED")
                self.assertEqual(validate(out["record"], SCHEMA), [])


class TestFx08FalsyNonBooleanIsRejected(unittest.TestCase):
    """One permanent regression per falsy-but-non-boolean value."""

    def _assert_rejected(self, value):
        out = validate_candidate(_with(value))
        self.assertEqual(out["disposition"], "REJECTED",
                         f"asserts_policy_authorization={value!r} was {out['disposition']}; "
                         f"A.1 admits only boolean false")
        self.assertIn(NOT_BOOLEAN, out["reason_codes"])
        self.assertNotIn(MAY_NOT_ASSERT, out["reason_codes"])
        self.assertIsNone(out["record"], "a rejected candidate must emit no record")

    def test_integer_zero_is_rejected(self):
        self._assert_rejected(0)

    def test_float_zero_is_rejected(self):
        self._assert_rejected(0.0)

    def test_empty_string_is_rejected(self):
        self._assert_rejected("")

    def test_empty_list_is_rejected(self):
        self._assert_rejected([])

    def test_empty_object_is_rejected(self):
        self._assert_rejected({})

    def test_none_is_rejected(self):
        self._assert_rejected(None)


class TestFx08TruthyNonBooleanIsRejected(unittest.TestCase):
    """A non-boolean is outside the field's declared boolean domain even when truthy."""

    def test_integer_one_is_rejected_as_non_boolean(self):
        out = validate_candidate(_with(1))
        self.assertEqual(out["disposition"], "REJECTED")
        self.assertIn(NOT_BOOLEAN, out["reason_codes"])

    def test_float_one_is_rejected_as_non_boolean(self):
        out = validate_candidate(_with(1.0))
        self.assertEqual(out["disposition"], "REJECTED")
        self.assertIn(NOT_BOOLEAN, out["reason_codes"])

    def test_string_false_is_rejected_as_non_boolean(self):
        # The string "false" is not the JSON boolean false.
        out = validate_candidate(_with("false"))
        self.assertEqual(out["disposition"], "REJECTED")
        self.assertIn(NOT_BOOLEAN, out["reason_codes"])

    def test_every_non_boolean_value_is_rejected(self):
        for value in FALSY_NON_BOOLEAN + TRUTHY_NON_BOOLEAN:
            with self.subTest(value=repr(value)):
                out = validate_candidate(_with(value))
                self.assertEqual(out["disposition"], "REJECTED")
                self.assertIn(NOT_BOOLEAN, out["reason_codes"])


class TestFx08BooleanTrueIsAPolicyAssertion(unittest.TestCase):
    """A genuine `True` IS the assertion A.1 forbids, so it keeps the frozen code."""

    def test_true_is_rejected_with_policy_code(self):
        out = validate_candidate(_with(True))
        self.assertEqual(out["disposition"], "REJECTED")
        self.assertIn(MAY_NOT_ASSERT, out["reason_codes"])
        self.assertNotIn(NOT_BOOLEAN, out["reason_codes"])
        self.assertIsNone(out["record"])

    def test_true_error_text_names_the_field(self):
        out = validate_candidate(_with(True))
        self.assertEqual(out["reason_codes"], [MAY_NOT_ASSERT])


class TestFx08NoNonBooleanValueEverReachesARecord(unittest.TestCase):
    """Producer/schema agreement: whatever the producer emits satisfies A.1."""

    def test_admitted_records_always_validate_against_frozen_a1(self):
        for value in (False, 0, 0.0, "", [], {}, None, True, 1, 1.0, "false"):
            raw = _with(value)
            with self.subTest(value=repr(value)):
                out = validate_candidate(raw)
                if out["disposition"] == "ADMITTED":
                    self.assertEqual(validate(out["record"], SCHEMA), [],
                                     "producer ADMITTED a record A.1 rejects")

    def test_non_boolean_field_value_never_appears_in_a_record(self):
        for value in FALSY_NON_BOOLEAN + TRUTHY_NON_BOOLEAN:
            with self.subTest(value=repr(value)):
                out = validate_candidate(_with(value))
                self.assertIsNone(out["record"])


if __name__ == "__main__":
    unittest.main()
