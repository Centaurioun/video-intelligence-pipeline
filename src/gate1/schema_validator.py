"""Closed, self-contained JSON Schema validation for the shipped Gate-1 schemas.

Gate 1 must prove that every registered artifact payload conforms to the schema the
registry declares for it. The repository deliberately has no third-party JSON Schema
dependency, so this module implements exactly the draft 2020-12 keyword subset the
shipped ``schemas/gate1/*.json`` documents actually use, and refuses any keyword it
does not implement rather than silently ignoring it.

Refusing unknown keywords is the fail-closed property that matters here: if a future
schema starts using a keyword this validator does not understand, validation fails
loudly instead of accepting a payload the schema was meant to reject.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping

from .errors import ErrorCode, Gate1Error

# Keywords this validator implements. Anything else in a schema is an unsupported
# contract and fails closed.
_SUPPORTED_KEYWORDS = frozenset({
    "$schema", "$id", "$defs", "$ref", "title", "description",
    "type", "enum", "const",
    "properties", "required", "additionalProperties", "minProperties", "maxProperties",
    "items", "prefixItems", "minItems", "maxItems", "uniqueItems",
    "minLength", "maxLength", "pattern",
    "minimum", "maximum",
    "oneOf", "not", "propertyNames",
})

def _is_integer(value: Any) -> bool:
    """Draft 2020-12 integer semantics: a number with a zero fractional part."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, float) and value.is_integer()


_JSON_TYPES = {
    "object": lambda v: isinstance(v, Mapping),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    # Draft 2020-12: "integer" matches any number with a zero fractional part, so
    # 1.0 is a valid integer. Booleans are excluded (they are not JSON numbers).
    "integer": _is_integer,
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}

SCHEMA_DIRECTORY = Path(__file__).resolve().parents[2] / "schemas" / "gate1"
# A schema identifier is a bare shipped name, never a filesystem path.
_SCHEMA_IDENTIFIER = re.compile(r"[a-z0-9_]+(?:[._][a-z0-9_]+)*")


def load_schema(schema_version: str, directory: Path | None = None) -> Mapping[str, Any]:
    """Load the shipped schema document named by a registry schema identifier.

    The identifier is a bare schema name, never a path: it must match ``<name>.v<n>`` and
    resolve inside the schema directory. Without that confinement a registry could name
    ``/tmp/pwned`` or ``../gate1/comparison.v1`` and have the verifier certify a contract
    from an arbitrary document outside the shipped schema set.
    """
    if not isinstance(schema_version, str) or not schema_version:
        raise _fail("UNSUPPORTED_SCHEMA_VERSION", repr(schema_version))
    if not _SCHEMA_IDENTIFIER.fullmatch(schema_version):
        raise _fail("UNSUPPORTED_SCHEMA_VERSION",
                    f"schema identifier must be a bare name like 'comparison.v1': {schema_version!r}")
    directory = (Path(directory) if directory is not None else SCHEMA_DIRECTORY).resolve()
    path = (directory / f"{schema_version}.json").resolve()
    if path.parent != directory:
        raise _fail("UNSUPPORTED_SCHEMA_VERSION",
                    f"schema identifier escapes the schema directory: {schema_version!r}")
    if not path.is_file():
        raise _fail("UNSUPPORTED_SCHEMA_VERSION",
                    f"no shipped schema file for identifier {schema_version!r}")
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        raise _fail("INVALID_ARTIFACT_PAYLOAD", f"{path.name}: unreadable schema ({exc})")
    if not isinstance(document, Mapping):
        raise _fail("INVALID_ARTIFACT_PAYLOAD", f"{path.name}: schema must be an object")
    return document


def _fail(code: str, detail: str) -> None:
    raise Gate1Error(ErrorCode(code), detail)


def _resolve_ref(document: Mapping[str, Any], reference: str) -> Any:
    if not reference.startswith("#/"):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"unsupported external $ref {reference!r}")
    node: Any = document
    for part in reference[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, Mapping) or part not in node:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"unresolvable $ref {reference!r}")
        node = node[part]
    return node


def _matches_type(value: Any, declared: Any) -> bool:
    names = declared if isinstance(declared, list) else [declared]
    for name in names:
        check = _JSON_TYPES.get(name)
        if check is None:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"unsupported JSON type {name!r}")
        if check(value):
            return True
    return False


def _validate(schema: Any, value: Any, document: Mapping[str, Any], path: str, errors: list[str]) -> None:
    if not isinstance(schema, Mapping):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{path}: schema node must be an object")

    unsupported = set(schema) - _SUPPORTED_KEYWORDS
    if unsupported:
        _fail("INVALID_ARTIFACT_PAYLOAD",
              f"{path}: schema uses unsupported keyword(s) {sorted(unsupported)}")

    # Draft 2020-12 applies $ref ALONGSIDE its sibling keywords, so a resolved
    # reference must not short-circuit them. The shipped registry.v1 relies on this:
    # its per-index path entries carry both a $ref to a typed artifact reference and a
    # sibling const naming the exact path, which is inert if $ref returns early.
    if "$ref" in schema:
        _validate(_resolve_ref(document, schema["$ref"]), value, document, path, errors)
        remaining = {key: child for key, child in schema.items() if key != "$ref"}
        if remaining:
            _validate(remaining, value, document, path, errors)
        return

    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: must equal {schema['const']!r}")
        return
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']!r}")
        return
    if "type" in schema and not _matches_type(value, schema["type"]):
        errors.append(f"{path}: expected {schema['type']!r}, found {type(value).__name__}")
        return
    if "not" in schema:
        nested: list[str] = []
        _validate(schema["not"], value, document, path, nested)
        if not nested:
            errors.append(f"{path}: matches a forbidden shape")

    for combinator in ("oneOf",):
        if combinator in schema:
            branches = schema[combinator]
            if not isinstance(branches, list) or not branches:
                _fail("INVALID_ARTIFACT_PAYLOAD", f"{path}: {combinator} must be a non-empty array")
            matched = 0
            for branch in branches:
                branch_errors: list[str] = []
                _validate(branch, value, document, path, branch_errors)
                if not branch_errors:
                    matched += 1
            if matched != 1:
                errors.append(f"{path}: must match exactly one {combinator} branch (matched {matched})")

    if isinstance(value, Mapping):
        _validate_object(schema, value, document, path, errors)
    elif isinstance(value, list):
        _validate_array(schema, value, document, path, errors)
    elif isinstance(value, str):
        _validate_string(schema, value, path, errors)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        _validate_number(schema, value, path, errors)


def _validate_object(schema, value, document, path, errors) -> None:
    properties = schema.get("properties", {})
    if not isinstance(properties, Mapping):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{path}: properties must be an object")
    required = schema.get("required", [])
    if not isinstance(required, list):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{path}: required must be an array")
    for name in required:
        if name not in value:
            errors.append(f"{path}: missing required property {name!r}")
    if "minProperties" in schema and len(value) < schema["minProperties"]:
        errors.append(f"{path}: needs at least {schema['minProperties']} properties")
    if "maxProperties" in schema and len(value) > schema["maxProperties"]:
        errors.append(f"{path}: allows at most {schema['maxProperties']} properties")
    additional = schema.get("additionalProperties", True)
    for name, child in value.items():
        child_path = f"{path}.{name}"
        if name in properties:
            _validate(properties[name], child, document, child_path, errors)
        elif additional is False:
            errors.append(f"{child_path}: undeclared property")
        elif isinstance(additional, Mapping):
            _validate(additional, child, document, child_path, errors)
    if "propertyNames" in schema:
        for name in value:
            _validate(schema["propertyNames"], name, document, f"{path}.<key>", errors)


def _json_equal(left: Any, right: Any) -> bool:
    """JSON value equality per draft 2020-12.

    Numbers compare mathematically across int/float (1 == 1.0); booleans are their own
    type and never equal a number; arrays compare element-wise and objects key-wise.
    """
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if left is None or right is None:
        return left is None and right is None
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _json_equal(a, b) for a, b in zip(left, right))
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return set(left) == set(right) and all(
            _json_equal(left[key], right[key]) for key in left)
    return False


def _validate_array(schema, value, document, path, errors) -> None:
    if "minItems" in schema and len(value) < schema["minItems"]:
        errors.append(f"{path}: needs at least {schema['minItems']} items")
    if "maxItems" in schema and len(value) > schema["maxItems"]:
        errors.append(f"{path}: allows at most {schema['maxItems']} items")
    if schema.get("uniqueItems") is True:
        # Draft 2020-12 equality is mathematical for numbers (1 and 1.0 are the SAME
        # value) and type-distinct otherwise (true is not 1). Pairwise comparison avoids
        # both the json.dumps conflation of true/1 and the canonical-key collisions a
        # serialized key introduces for arrays and objects.
        for index, item in enumerate(value):
            for other in value[index + 1:]:
                if _json_equal(item, other):
                    errors.append(f"{path}: items must be unique ({item!r})")
                    break
            else:
                continue
            break
    prefix = schema.get("prefixItems")
    start = 0
    if isinstance(prefix, list):
        for index, branch in enumerate(prefix):
            if index < len(value):
                _validate(branch, value[index], document, f"{path}[{index}]", errors)
        start = len(prefix)
    if "items" in schema:
        for index in range(start, len(value)):
            _validate(schema["items"], value[index], document, f"{path}[{index}]", errors)


def _validate_string(schema, value, path, errors) -> None:
    if "minLength" in schema and len(value) < schema["minLength"]:
        errors.append(f"{path}: shorter than minLength {schema['minLength']}")
    if "maxLength" in schema and len(value) > schema["maxLength"]:
        errors.append(f"{path}: longer than maxLength {schema['maxLength']}")
    if "pattern" in schema:
        try:
            if re.search(schema["pattern"], value) is None:
                errors.append(f"{path}: does not match pattern {schema['pattern']!r}")
        except re.error as exc:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{path}: unusable schema pattern ({exc})")


def _validate_number(schema, value, path, errors) -> None:
    if "minimum" in schema and value < schema["minimum"]:
        errors.append(f"{path}: below minimum {schema['minimum']}")
    if "maximum" in schema and value > schema["maximum"]:
        errors.append(f"{path}: above maximum {schema['maximum']}")


def validate_document(payload: Any, schema_version: str, label: str,
                      directory: Path | None = None) -> None:
    """Validate one payload against its declared shipped schema, or fail closed."""
    schema = load_schema(schema_version, directory)
    errors: list[str] = []
    _validate(schema, payload, schema, label, errors)
    if errors:
        _fail("INVALID_ARTIFACT_PAYLOAD", "; ".join(errors[:8]))
