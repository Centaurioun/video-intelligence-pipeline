from __future__ import annotations

import pytest
from gate3.schema_subset import validate


def test_type_validation_primitives():
    assert validate("hello", {"type": "string"}) == []
    assert validate(42, {"type": "integer"}) == []
    assert validate(3.14, {"type": "number"}) == []
    assert validate(10, {"type": "number"}) == []
    assert validate(True, {"type": "boolean"}) == []
    assert validate(None, {"type": "null"}) == []
    assert validate({}, {"type": "object"}) == []
    assert validate([], {"type": "array"}) == []

    # Bools must not be treated as integers or numbers
    errs_int = validate(True, {"type": "integer"})
    assert len(errs_int) == 1
    assert "$: expected ['integer'], got bool" in errs_int[0]

    errs_num = validate(False, {"type": "number"})
    assert len(errs_num) == 1
    assert "$: expected ['number'], got bool" in errs_num[0]

    # Type list
    schema_multi = {"type": ["string", "null"]}
    assert validate("test", schema_multi) == []
    assert validate(None, schema_multi) == []
    errs_multi = validate(123, schema_multi)
    assert len(errs_multi) == 1
    assert "$: expected ['string', 'null'], got int" in errs_multi[0]


def test_const_validation():
    assert validate("val", {"const": "val"}) == []
    assert validate(10, {"const": 10}) == []
    assert validate(1.0, {"const": 1.0}) == []

    # Mathematical equivalence for non-bool numbers
    assert validate(1, {"const": 1.0}) == []

    # Strict bool vs int/float separation
    errs_bool_int = validate(True, {"const": 1})
    assert len(errs_bool_int) == 1
    assert "$: expected const 1, got True" in errs_bool_int[0]

    errs_int_bool = validate(1, {"const": True})
    assert len(errs_int_bool) == 1
    assert "$: expected const True, got 1" in errs_int_bool[0]

    errs_false_zero = validate(False, {"const": 0})
    assert len(errs_false_zero) == 1


def test_enum_validation():
    schema = {"enum": ["red", "green", "blue", 42]}
    assert validate("red", schema) == []
    assert validate(42, schema) == []

    errs = validate("yellow", schema)
    assert len(errs) == 1
    assert "'yellow' not in enum ['red', 'green', 'blue', 42]" in errs[0]


def test_string_min_length():
    schema = {"type": "string", "minLength": 3}
    assert validate("abc", schema) == []
    assert validate("abcd", schema) == []

    errs = validate("ab", schema)
    assert len(errs) == 1
    assert "$: shorter than minLength 3" in errs[0]


def test_integer_minimum():
    schema = {"type": "integer", "minimum": 10}
    assert validate(10, schema) == []
    assert validate(15, schema) == []

    errs = validate(5, schema)
    assert len(errs) == 1
    assert "$: below minimum 10" in errs[0]


def test_array_min_items_and_items():
    schema = {
        "type": "array",
        "minItems": 2,
        "items": {"type": "integer", "minimum": 0},
    }
    assert validate([1, 2, 3], schema) == []

    errs_min = validate([1], schema)
    assert len(errs_min) == 1
    assert "$: shorter than minItems 2" in errs_min[0]

    errs_items = validate([1, -5, 3], schema)
    assert len(errs_items) == 1
    assert "$[1]: below minimum 0" in errs_items[0]


def test_object_validation():
    schema = {
        "type": "object",
        "required": ["name", "age"],
        "properties": {
            "name": {"type": "string", "minLength": 1},
            "age": {"type": "integer", "minimum": 0},
        },
        "additionalProperties": False,
    }

    assert validate({"name": "Alice", "age": 30}, schema) == []

    errs_req = validate({"name": "Alice"}, schema)
    assert len(errs_req) == 1
    assert "$: missing required 'age'" in errs_req[0]

    errs_prop = validate({"name": "", "age": 30}, schema)
    assert len(errs_prop) == 1
    assert "$.name: shorter than minLength 1" in errs_prop[0]

    errs_add = validate({"name": "Alice", "age": 30, "extra": True}, schema)
    assert len(errs_add) == 1
    assert "$: additional property 'extra' not admitted" in errs_add[0]


def test_all_of_and_conditional_if_then():
    schema = {
        "type": "object",
        "allOf": [
            {
                "if": {"properties": {"kind": {"const": "user"}}},
                "then": {"required": ["username"]},
            },
            {
                "if": {"properties": {"kind": {"const": "bot"}}},
                "then": {"required": ["bot_id"]},
            },
        ],
    }

    # Matches first if, requirement username is met
    assert validate({"kind": "user", "username": "jules"}, schema) == []

    # Matches first if, requirement username missing
    errs_user = validate({"kind": "user"}, schema)
    assert len(errs_user) == 1
    assert "$: missing required 'username'" in errs_user[0]

    # Matches second if, requirement bot_id missing
    errs_bot = validate({"kind": "bot"}, schema)
    assert len(errs_bot) == 1
    assert "$: missing required 'bot_id'" in errs_bot[0]

    # Matches neither if
    assert validate({"kind": "other"}, schema) == []


def test_non_dict_schema_and_custom_path():
    assert validate("anything", None) == []  # Non-dict schema is ignored
    assert validate(123, {"type": "string"}, path="root.val") == ["root.val: expected ['string'], got int"]
