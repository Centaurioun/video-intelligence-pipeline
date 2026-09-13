"""A deliberately small JSON-Schema subset for Gate-2-local artifacts.

Supports type (including a union list), required, properties,
additionalProperties, items, enum, pattern, minimum, and a non-standard
``placeholder: false`` extension that rejects placeholder values.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schemas" / "gate2"

PLACEHOLDERS = frozenset({"", "todo", "tbd", "xxx", "placeholder", "changeme", "0" * 64})

_TYPES = {
    "object": lambda v: isinstance(v, Mapping),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}


class SchemaError(ValueError):
    """The document violates the schema.  Fail closed."""


def load_schema(name: str) -> dict[str, Any]:
    return json.loads((SCHEMA_DIR / f"{name}.json").read_text(encoding="utf-8"))


def expected_types(schema: Mapping[str, Any]) -> tuple[str, ...]:
    declared = schema.get("type")
    if declared is None:
        return ()
    if isinstance(declared, str):
        return (declared,)
    return tuple(declared)


def validate(document: Any, schema: Mapping[str, Any], path: str = "$") -> None:
    types = expected_types(schema)
    if types:
        unknown = [name for name in types if name not in _TYPES]
        if unknown:
            raise SchemaError(f"{path}: unsupported schema type(s) {unknown}")
        if not any(_TYPES[name](document) for name in types):
            raise SchemaError(f"{path}: expected one of {types}")

    if "enum" in schema and document not in schema["enum"]:
        raise SchemaError(f"{path}: value not in enum")

    if isinstance(document, str):
        # Placeholder detection comes first, so a placeholder is rejected for being
        # a placeholder rather than incidentally failing the field's pattern.
        if schema.get("placeholder") is False and document.strip().casefold() in PLACEHOLDERS:
            raise SchemaError(f"{path}: placeholder value rejected")
        if "pattern" in schema and re.fullmatch(schema["pattern"], document) is None:
            raise SchemaError(f"{path}: pattern mismatch")

    if isinstance(document, (int, float)) and not isinstance(document, bool):
        if "minimum" in schema and document < schema["minimum"]:
            raise SchemaError(f"{path}: below minimum")

    if isinstance(document, Mapping):
        for name in schema.get("required", ()):
            if name not in document:
                raise SchemaError(f"{path}: missing required field {name}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for name in document:
                if name not in properties:
                    raise SchemaError(f"{path}: unknown field {name}")
        for name, subschema in properties.items():
            if name in document:
                validate(document[name], subschema, f"{path}.{name}")

    if isinstance(document, list) and "items" in schema:
        for index, item in enumerate(document):
            validate(item, schema["items"], f"{path}[{index}]")
