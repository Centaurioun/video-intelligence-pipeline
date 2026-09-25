"""Minimal JSON-Schema (2020-12 subset) evaluator written BY HAND for this lane.

HARNESS LIMITATION: ``jsonschema`` is not installed (and the lane is forbidden to
install it), so schema-side agreement is evaluated with this hand-written
subset evaluator rather than a reference implementation.  It supports only the
keywords the two Gate-2 schemas actually use.  Where the evaluator and the
hand-written Python validator disagree, the case is reported as a divergence and
both verdicts are shown.
"""
from __future__ import annotations

import json
import re
from typing import Any


class Unsupported(Exception):
    pass


def _type_ok(value: Any, name: str) -> bool:
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "null":
        return value is None
    raise Unsupported(f"type {name}")


def _unique(items: list) -> bool:
    seen = []
    for item in items:
        key = json.dumps(item, sort_keys=True, separators=(",", ":"))
        if key in seen:
            return False
        seen.append(key)
    return True


def validate(schema: dict, value: Any, root: dict | None = None) -> tuple[bool, str]:
    root = root if root is not None else schema

    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise Unsupported(f"external ref {ref}")
        node: Any = root
        for part in ref[2:].split("/"):
            node = node[part]
        return validate(node, value, root)

    if "not" in schema:
        raise Unsupported("not")

    if "const" in schema and value != schema["const"]:
        return False, f"const {schema['const']!r}"
    if "enum" in schema and value not in schema["enum"]:
        return False, f"enum {schema['enum']!r}"
    if "type" in schema:
        names = schema["type"]
        names = names if isinstance(names, list) else [names]
        if not any(_type_ok(value, name) for name in names):
            return False, f"type {names}"

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            return False, "minLength"
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            return False, "maxLength"
        if "pattern" in schema and re.search(schema["pattern"], value, re.ASCII) is None:
            return False, f"pattern {schema['pattern']}"

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            return False, "minimum"
        if "maximum" in schema and value > schema["maximum"]:
            return False, "maximum"

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            return False, "minItems"
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            return False, "maxItems"
        if schema.get("uniqueItems") and not _unique(value):
            return False, "uniqueItems"
        if "items" in schema:
            for index, item in enumerate(value):
                ok, why = validate(schema["items"], item, root)
                if not ok:
                    return False, f"items[{index}]:{why}"
        if "contains" in schema:
            raise Unsupported("contains")

    if isinstance(value, dict):
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            return False, "minProperties"
        if "maxProperties" in schema and len(value) > schema["maxProperties"]:
            return False, "maxProperties"
        if "required" in schema:
            for name in schema["required"]:
                if name not in value:
                    return False, f"required {name}"
        properties = schema.get("properties", {})
        patterns = schema.get("patternProperties", {})
        for name, item in value.items():
            matched = False
            if name in properties:
                matched = True
                ok, why = validate(properties[name], item, root)
                if not ok:
                    return False, f"properties.{name}:{why}"
            for pattern, subschema in patterns.items():
                if re.search(pattern, name, re.ASCII) is not None:
                    matched = True
                    ok, why = validate(subschema, item, root)
                    if not ok:
                        return False, f"patternProperties.{pattern}:{why}"
            if not matched and schema.get("additionalProperties") is False:
                return False, f"additionalProperties {name}"
            if not matched and isinstance(schema.get("additionalProperties"), dict):
                ok, why = validate(schema["additionalProperties"], item, root)
                if not ok:
                    return False, f"additionalProperties:{why}"
        dependents = schema.get("dependentRequired", {})
        for name, needed in dependents.items():
            if name in value:
                for other in needed:
                    if other not in value:
                        return False, f"dependentRequired {name}->{other}"

    if "allOf" in schema:
        for subschema in schema["allOf"]:
            ok, why = validate(subschema, value, root)
            if not ok:
                return False, f"allOf:{why}"
    if "anyOf" in schema:
        if not any(validate(subschema, value, root)[0] for subschema in schema["anyOf"]):
            return False, "anyOf"
    if "oneOf" in schema:
        matches = [validate(subschema, value, root)[0] for subschema in schema["oneOf"]]
        if sum(1 for match in matches if match) != 1:
            return False, f"oneOf matches={matches}"
    if "if" in schema:
        condition = validate(schema["if"], value, root)[0]
        branch = "then" if condition else "else"
        if branch in schema:
            ok, why = validate(schema[branch], value, root)
            if not ok:
                return False, f"{branch}:{why}"
    return True, ""
