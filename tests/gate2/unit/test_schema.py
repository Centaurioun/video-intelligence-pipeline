"""Minimal JSON-Schema-subset validation, including union types."""
import unittest

from gate2.schema import SchemaError, load_schema, validate

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["freeze_digest", "generation", "supersedes"],
    "properties": {
        "freeze_digest": {"type": "string", "pattern": "^[0-9a-f]{64}$", "placeholder": False},
        "generation": {"type": "integer", "minimum": 1},
        "supersedes": {"type": ["string", "null"]},
        "tags": {"type": "array", "items": {"type": "string", "placeholder": False}},
    },
}


def document(**overrides):
    base = {"freeze_digest": "a" * 64, "generation": 1, "supersedes": None}
    base.update(overrides)
    return base


class TestValidate(unittest.TestCase):
    def test_valid_document_passes(self):
        validate(document(), SCHEMA)

    def test_union_type_accepts_each_member_and_rejects_others(self):
        validate(document(supersedes=None), SCHEMA)
        validate(document(supersedes="hyp_gate2_1"), SCHEMA)
        with self.assertRaises(SchemaError):
            validate(document(supersedes=7), SCHEMA)

    def test_missing_required_field_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate({"freeze_digest": "a" * 64, "generation": 1}, SCHEMA)

    def test_unknown_field_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(extra=1), SCHEMA)

    def test_pattern_violation_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(freeze_digest="zz"), SCHEMA)

    def test_placeholder_values_are_rejected(self):
        for bad in ("", "TODO", "TBD", "0" * 64):
            with self.assertRaises(SchemaError):
                validate(document(freeze_digest=bad), SCHEMA)

    def test_minimum_violation_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(generation=0), SCHEMA)

    def test_array_item_placeholder_is_rejected(self):
        with self.assertRaises(SchemaError):
            validate(document(tags=["ok", "TBD"]), SCHEMA)

    def test_repository_preregistration_schema_loads(self):
        self.assertEqual(load_schema("preregistration")["$id"], "gate2.preregistration")
