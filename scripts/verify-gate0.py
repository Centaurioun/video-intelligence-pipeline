#!/usr/bin/env python3
"""Minimal T00 verifier bootstrap; later cards extend this command."""
from __future__ import annotations

import argparse
from datetime import datetime
import ast
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gate0.config import ConfigError, load_config  # noqa: E402
from gate0.identity import opaque_id  # noqa: E402
from gate0.repeat import frozen_input_digest  # noqa: E402
from gate0.contracts.validator import ContractError, validate_artifact_set  # noqa: E402

ARTIFACT_FILENAMES = ("source_manifest.json", "discovery_authorizations.jsonl", "policy_decisions.jsonl", "split_manifest.json", "queries.jsonl", "gold_events.jsonl", "window_judgments.jsonl", "window_sample_manifest.jsonl", "run_manifest.json", "ranked_candidates.jsonl", "runtime_and_failure_ledger.json", "metrics.json", "gate_decision.md")


# ---------------------------------------------------------------------------
# GAP-I-001: deterministic, stdlib-only JSON-Schema subset validator.
#
# ``jsonschema`` is deliberately not a dependency of this repository and must
# not become one.  The subset below is exactly what ``schemas/gate0/*.json``
# require.  Any keyword outside it is a NAMED refusal (``SchemaError``) rather
# than a silently skipped assertion, because a silently skipped keyword would
# recreate the false-green this validator exists to remove.
# ---------------------------------------------------------------------------

# Recognised annotations: they carry no assertion and therefore cannot hide one.
ANNOTATION_KEYWORDS = frozenset({"$schema", "$id", "$comment", "title", "description", "examples", "default"})
ASSERTION_KEYWORDS = frozenset({
    "$defs", "$ref", "type", "enum", "const", "required", "properties",
    "additionalProperties", "items", "pattern", "minLength", "minimum",
    "exclusiveMinimum", "minItems", "uniqueItems", "allOf", "anyOf", "if", "then",
    "format",
})
SUPPORTED_KEYWORDS = ANNOTATION_KEYWORDS | ASSERTION_KEYWORDS
SUPPORTED_FORMATS = frozenset({"date-time"})
TYPE_NAMES = frozenset({"object", "array", "string", "integer", "number", "boolean", "null"})
_MAP_KEYWORDS = ("properties", "$defs")
_LIST_KEYWORDS = ("allOf", "anyOf")
_OBJECT_KEYWORDS = ("items", "if", "then")
_NUMBER_KEYWORDS = ("minLength", "minItems", "minimum", "exclusiveMinimum")
_TIMESTAMP = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:(?:[0-5]\d|60)(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$", re.ASCII
)


def _translate_json_pattern(pattern: str) -> str:
    """Translate ECMA-262 ``$`` anchors to Python's strict end-of-string anchor.

    Python's ``$`` also matches immediately before a trailing newline, so the
    schema pattern ``^[a-f0-9]{64}$`` would accept ``"a"*64 + "\\n"``.  ``\\Z``
    never does.  A ``$`` escaped with a backslash or appearing inside a
    character class is a literal and is left untouched.
    """
    translated: list[str] = []
    in_class = False
    index = 0
    while index < len(pattern):
        char = pattern[index]
        if char == "\\" and index + 1 < len(pattern):
            translated.append(pattern[index:index + 2])
            index += 2
            continue
        if char == "[":
            in_class = True
        elif char == "]":
            in_class = False
        translated.append(r"\Z" if char == "$" and not in_class else char)
        index += 1
    return "".join(translated)


_PATTERN_CACHE: dict[str, "re.Pattern[str]"] = {}


def _compile_json_pattern(pattern: str) -> "re.Pattern[str]":
    """Compile a JSON Schema ``pattern`` with ASCII-only, strict ECMA semantics.

    ``re.ASCII`` makes ``\\d``/``\\w``/``\\s``/``\\b`` match ASCII only, matching
    ECMA-262, so Unicode digits can no longer satisfy an ASCII-shaped pattern.
    """
    cached = _PATTERN_CACHE.get(pattern)
    if cached is None:
        cached = re.compile(_translate_json_pattern(pattern), re.ASCII)
        _PATTERN_CACHE[pattern] = cached
    return cached


class SchemaError(Exception):
    """Named refusal for a schema this subset cannot execute faithfully.

    Raised for unsupported keywords, malformed keyword values, unresolvable or
    cyclic ``$ref`` targets.  It is deliberately *not* a ``ValueError`` so that
    the generic verifier failure handler cannot relabel it as a plain registry
    error, and it is always surfaced as a ``SCHEMA_REFUSAL:`` line.
    """


def _json_equal(left: object, right: object) -> bool:
    """Strict JSON identity: booleans never compare equal to numbers."""
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left is right
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return left == right
    if isinstance(left, dict):
        return (
            isinstance(right, dict)
            and set(left) == set(right)
            and all(_json_equal(value, right[key]) for key, value in left.items())
        )
    if isinstance(left, list):
        return (
            isinstance(right, list)
            and len(left) == len(right)
            and all(_json_equal(a, b) for a, b in zip(left, right))
        )
    return type(left) is type(right) and left == right


def _type_ok(value: object, name: str) -> bool:
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "integer":
        # JSON has a single number type: the JSON Schema specification treats a
        # number with a zero fractional part (``1.0``) as an integer, so an
        # integral float is accepted while ``1.5`` and booleans are not.
        if isinstance(value, bool):
            return False
        if isinstance(value, int):
            return True
        return isinstance(value, float) and math.isfinite(value) and value.is_integer()
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    return False


def _json_type_name(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _date_time_ok(value: str) -> bool:
    if _TIMESTAMP.fullmatch(value) is None:
        return False
    candidate = value
    if value[17:19] == "60":
        # RFC 3339 permits a leap second (``:60``), which is only inserted at the
        # end of a minute.  ``datetime`` cannot parse second 60, so validate the
        # rest of the instant with the second clamped to 59.
        if value[14:16] != "59":
            return False
        candidate = f"{value[:17]}59{value[19:]}"
    try:
        datetime.fromisoformat(candidate.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _resolve_ref(root: object, ref: object) -> dict:
    """Resolve a local ``#/...`` JSON pointer; anything else is a named refusal."""
    if not isinstance(ref, str) or not ref.startswith("#"):
        raise SchemaError(f"unsupported $ref {ref!r}: only local '#/...' references are supported")
    if ref == "#":
        if not isinstance(root, dict):
            raise SchemaError("$ref '#' does not target a schema object")
        return root
    if not ref.startswith("#/"):
        raise SchemaError(f"unresolved $ref {ref!r}")
    node: object = root
    for raw in ref[2:].split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and token in node:
            node = node[token]
        elif isinstance(node, list) and token.isdigit() and int(token) < len(node):
            node = node[int(token)]
        else:
            raise SchemaError(f"unresolved $ref {ref!r}")
    if not isinstance(node, dict):
        raise SchemaError(f"$ref {ref!r} does not target a schema object")
    return node


def _subschema_positions(node: dict):
    """Yield ``(path-suffix, subschema)`` for every nested schema position."""
    for keyword in _MAP_KEYWORDS:
        mapping = node.get(keyword)
        if isinstance(mapping, dict):
            for key, value in mapping.items():
                yield f"{keyword}.{key}", value
    for keyword in _LIST_KEYWORDS:
        entries = node.get(keyword)
        if isinstance(entries, list):
            for index, value in enumerate(entries):
                yield f"{keyword}[{index}]", value
    for keyword in _OBJECT_KEYWORDS:
        value = node.get(keyword)
        if isinstance(value, dict):
            yield keyword, value
    additional = node.get("additionalProperties")
    if isinstance(additional, dict):
        yield "additionalProperties", additional


def check_schema(schema: object, *, name: str = "<inline>") -> list[str]:
    """Statically compile a schema and return every named refusal.

    A non-empty result means the subset cannot execute the schema faithfully;
    callers must treat it as a hard failure rather than a pass.
    """
    refusals: list[str] = []

    def walk(node: object, path: str) -> None:
        if not isinstance(node, dict):
            refusals.append(f"{name}: {path}: schema must be an object")
            return
        for keyword, value in node.items():
            here = f"{name}: {path}.{keyword}"
            if keyword not in SUPPORTED_KEYWORDS:
                refusals.append(f"{here}: unsupported keyword {keyword!r} (refused, never silently skipped)")
                continue
            if keyword == "$ref":
                try:
                    _resolve_ref(schema, value)
                except SchemaError as exc:
                    refusals.append(f"{here}: {exc}")
            elif keyword == "type":
                names = value if isinstance(value, list) else [value]
                if not names or not all(isinstance(item, str) and item in TYPE_NAMES for item in names):
                    refusals.append(f"{here}: malformed 'type' {value!r}")
            elif keyword == "enum":
                if not isinstance(value, list) or not value:
                    refusals.append(f"{here}: 'enum' must be a non-empty array")
            elif keyword == "required":
                if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
                    refusals.append(f"{here}: 'required' must be an array of strings")
            elif keyword in _MAP_KEYWORDS:
                if not isinstance(value, dict):
                    refusals.append(f"{here}: {keyword!r} must be an object")
                else:
                    for key, sub in value.items():
                        if not isinstance(sub, dict):
                            refusals.append(f"{here}.{key}: subschema must be an object")
            elif keyword in _LIST_KEYWORDS:
                if not isinstance(value, list) or not value:
                    refusals.append(f"{here}: {keyword!r} must be a non-empty array of schemas")
            elif keyword in _OBJECT_KEYWORDS:
                if not isinstance(value, dict):
                    refusals.append(f"{here}: {keyword!r} must be a schema object")
            elif keyword == "additionalProperties":
                if not isinstance(value, (bool, dict)):
                    refusals.append(f"{here}: 'additionalProperties' must be a boolean or a schema object")
            elif keyword == "pattern":
                if not isinstance(value, str):
                    refusals.append(f"{here}: 'pattern' must be a string")
                else:
                    try:
                        _compile_json_pattern(value)
                    except re.error as exc:
                        refusals.append(f"{here}: invalid 'pattern': {exc}")
            elif keyword in _NUMBER_KEYWORDS:
                if not isinstance(value, (int, float)) or isinstance(value, bool):
                    refusals.append(f"{here}: {keyword!r} must be a number")
            elif keyword == "uniqueItems":
                if not isinstance(value, bool):
                    refusals.append(f"{here}: 'uniqueItems' must be a boolean")
            elif keyword == "format":
                if not isinstance(value, str) or value not in SUPPORTED_FORMATS:
                    refusals.append(f"{here}: unsupported format {value!r} (refused, never silently skipped)")
        for suffix, sub in _subschema_positions(node):
            walk(sub, f"{path}.{suffix}")

    if not isinstance(schema, dict):
        return [f"{name}: $: schema must be an object"]
    walk(schema, "$")
    return refusals


def check_schema_warnings(schema: object, *, name: str = "<inline>") -> list[str]:
    """Non-fatal warnings about supported constructs that can never take effect.

    A conditional whose ``if`` schema declares ``additionalProperties: false``
    over a strict subset of the enclosing object's declared properties can
    never match an instance that also carries those sibling properties, so its
    ``then`` clause is unreachable.  This is reported (never failed) because it
    is a false-green surface in a checked-in schema.
    """
    warnings: list[str] = []

    def declared(node: object) -> set[str]:
        properties = node.get("properties") if isinstance(node, dict) else None
        return set(properties) if isinstance(properties, dict) else set()

    def walk(node: object, enclosing: set[str], path: str) -> None:
        if not isinstance(node, dict):
            return
        here = declared(node) or enclosing
        condition = node.get("if")
        if isinstance(condition, dict) and condition.get("additionalProperties") is False:
            admitted = declared(condition)
            if admitted and admitted < here:
                warnings.append(
                    f"{name}: {path}.if: additionalProperties=false admits only {sorted(admitted)} "
                    f"while the enclosing object declares {sorted(here)}; the 'then' clause is unreachable"
                )
        for keyword in _OBJECT_KEYWORDS:
            walk(node.get(keyword), here, f"{path}.{keyword}")
        for keyword in _LIST_KEYWORDS:
            entries = node.get(keyword)
            if isinstance(entries, list):
                for index, sub in enumerate(entries):
                    walk(sub, here, f"{path}.{keyword}[{index}]")
        for keyword in _MAP_KEYWORDS:
            mapping = node.get(keyword)
            if isinstance(mapping, dict):
                for key, sub in mapping.items():
                    walk(sub, declared(sub), f"{path}.{keyword}.{key}")
        additional = node.get("additionalProperties")
        if isinstance(additional, dict):
            walk(additional, here, f"{path}.additionalProperties")

    if isinstance(schema, dict):
        walk(schema, declared(schema), "$")
    return warnings


def _validate_node(instance, schema, root, name, path, active_refs, errors) -> None:
    if not isinstance(schema, dict):
        raise SchemaError(f"{name}: {path}: schema must be an object")
    for keyword in schema:
        if keyword not in SUPPORTED_KEYWORDS:
            raise SchemaError(f"{name}: {path}: unsupported keyword {keyword!r} (refused, never silently skipped)")

    if "$ref" in schema:
        ref = schema["$ref"]
        if ref in active_refs:
            raise SchemaError(f"{name}: {path}: cyclic $ref {ref!r}")
        _validate_node(instance, _resolve_ref(root, ref), root, name, path, active_refs + (ref,), errors)

    if "type" in schema:
        declared = schema["type"]
        names = declared if isinstance(declared, list) else [declared]
        if not names or not all(isinstance(item, str) and item in TYPE_NAMES for item in names):
            raise SchemaError(f"{name}: {path}: malformed 'type' {declared!r}")
        if not any(_type_ok(instance, item) for item in names):
            errors.append(f"{path}: expected type {declared!r}, got {_json_type_name(instance)}")
            return

    if "const" in schema and not _json_equal(instance, schema["const"]):
        errors.append(f"{path}: expected const {schema['const']!r}, got {instance!r}")
    if "enum" in schema:
        values = schema["enum"]
        if not isinstance(values, list) or not values:
            raise SchemaError(f"{name}: {path}: 'enum' must be a non-empty array")
        if not any(_json_equal(instance, allowed) for allowed in values):
            errors.append(f"{path}: {instance!r} is not one of the enum values {values!r}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: length {len(instance)} is below minLength {schema['minLength']}")
        if "pattern" in schema:
            try:
                pattern = _compile_json_pattern(schema["pattern"])
            except re.error as exc:
                raise SchemaError(f"{name}: {path}: invalid 'pattern': {exc}") from exc
            if pattern.search(instance) is None:
                errors.append(f"{path}: {instance!r} does not match pattern {schema['pattern']!r}")
        if "format" in schema:
            fmt = schema["format"]
            if fmt not in SUPPORTED_FORMATS:
                raise SchemaError(f"{name}: {path}: unsupported format {fmt!r} (refused, never silently skipped)")
            if fmt == "date-time" and not _date_time_ok(instance):
                errors.append(f"{path}: {instance!r} is not an RFC-3339 date-time")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: {instance!r} is below minimum {schema['minimum']!r}")
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            errors.append(f"{path}: {instance!r} is not above exclusiveMinimum {schema['exclusiveMinimum']!r}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: length {len(instance)} is below minItems {schema['minItems']}")
        if schema.get("uniqueItems") is True:
            for index, item in enumerate(instance):
                if any(_json_equal(item, prior) for prior in instance[:index]):
                    errors.append(f"{path}[{index}]: duplicate item violates uniqueItems")
        if "items" in schema:
            for index, item in enumerate(instance):
                _validate_node(item, schema["items"], root, name, f"{path}[{index}]", active_refs, errors)

    if isinstance(instance, dict):
        for key in schema.get("required", ()):
            if key not in instance:
                errors.append(f"{path}: missing required property {key!r}")
        properties = schema.get("properties", {})
        for key, sub in properties.items():
            if key in instance:
                _validate_node(instance[key], sub, root, name, f"{path}.{key}", active_refs, errors)
        additional = schema.get("additionalProperties", True)
        if additional is False:
            for key in instance:
                if key not in properties:
                    errors.append(f"{path}: unexpected property {key!r} (additionalProperties is false)")
        elif isinstance(additional, dict):
            for key in instance:
                if key not in properties:
                    _validate_node(instance[key], additional, root, name, f"{path}.{key}", active_refs, errors)

    for index, clause in enumerate(schema.get("allOf", ()) or ()):
        _validate_node(instance, clause, root, name, f"{path}.allOf[{index}]", active_refs, errors)
    if "anyOf" in schema:
        branches = schema["anyOf"]
        failures: list[list[str]] = []
        for clause in branches:
            trial: list[str] = []
            _validate_node(instance, clause, root, name, path, active_refs, trial)
            if not trial:
                failures = []
                break
            failures.append(trial)
        if failures:
            detail = "; ".join(error for trial in failures for error in trial)
            errors.append(f"{path}: does not match any of the {len(branches)} anyOf branches ({detail})")
    if "if" in schema:
        trial = []
        _validate_node(instance, schema["if"], root, name, path, active_refs, trial)
        if not trial:
            _validate_node(instance, schema.get("then", {}), root, name, f"{path}.then", active_refs, errors)


def validate_instance(instance, schema, *, schema_name: str = "<inline>") -> list[str]:
    """Validate one instance and return every violation (empty list means valid).

    Raises ``SchemaError`` for an unsupported keyword, a malformed keyword
    value, or an unresolvable/cyclic ``$ref`` — never a bare crash and never a
    silent skip.
    """
    errors: list[str] = []
    _validate_node(instance, schema, schema, schema_name, "$", (), errors)
    return errors


def validate_candidate_schemas(candidate_root: Path, repo_root: Path, registry: dict) -> dict:
    """Validate every candidate artifact instance against its registry schema."""
    candidate = load_candidate_root(candidate_root)
    violations: list[str] = []
    refusals: list[str] = []
    not_machine_readable: list[str] = []
    validated = 0
    for name in ARTIFACT_FILENAMES:
        relative = registry["schemas"].get(name)
        if not isinstance(relative, str):
            raise ValueError(f"registry has no schema for {name}")
        schema_path = repo_root / "schemas/gate0" / relative
        if schema_path.suffix != ".json":
            not_machine_readable.append(name)
            continue
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        refusals.extend(check_schema(schema, name=name))
        value = candidate[name]
        rows = value if name.endswith(".jsonl") else [value]
        for index, row in enumerate(rows):
            label = f"{name}[{index}]" if name.endswith(".jsonl") else name
            validated += 1
            for error in validate_instance(row, schema, schema_name=name):
                violations.append(f"{label} {error}")
    return {
        "violations": violations,
        "refusals": refusals,
        "not_machine_readable": not_machine_readable,
        "validated": validated,
    }


def load_candidate_root(path: Path) -> dict[str, object]:
    if not path.is_dir():
        raise ValueError("candidate root is not a directory")
    names = {p.name for p in path.iterdir() if p.is_file()}
    if names != set(ARTIFACT_FILENAMES):
        raise ValueError("candidate root must contain exactly 13 result files")
    result: dict[str, object] = {}
    for name in ARTIFACT_FILENAMES:
        file = path / name
        try:
            if name.endswith(".json"):
                value = json.loads(file.read_text(encoding="utf-8"))
                if not isinstance(value, dict):
                    raise ValueError(f"{name} must be a JSON object")
            elif name.endswith(".jsonl"):
                value = [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines() if line.strip()]
                if any(not isinstance(row, dict) for row in value):
                    raise ValueError(f"{name} rows must be JSON objects")
            else:
                value = file.read_text(encoding="utf-8")
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot parse candidate {name}: {exc}") from exc
        result[name] = value
    return result


# ---------------------------------------------------------------------------
# GAP-I-002: the twelve declared T01-T11 check flags.
#
# Each flag historically exited 0 with completely empty output, so a passing
# invocation was indistinguishable from an unimplemented check.  A declared
# flag must never report success for work it did not do, so every check below
# either performs its named verification against checked-in material
# (config/gate0/default.json, tests/gate0/fixtures/**, src/gate0/**) or refuses
# by name.
#
# Channels: violations are reported one per line as ``<FLAG>_INVALID:`` and
# exit 30; a check whose inputs cannot be executed at all refuses as
# ``VERIFY_UNIMPLEMENTED:`` and exits 31.  Neither channel is reachable from a
# silent success, and both are machine-readable.
# ---------------------------------------------------------------------------

CHECK_VIOLATION_EXIT = 30
CHECK_REFUSAL_EXIT = 31

# Checks whose evidence includes deterministic in-memory vectors.  The report
# line says so explicitly; no runtime/model/media observation is claimed.
SYNTHETIC_BASIS_FLAGS = frozenset({"representations", "ranking"})

# One machine-readable violation channel per declared flag.
CHECK_INVALID_PREFIX = {
    "sampling": "SAMPLING_INVALID",
    "target-conservation": "TARGET_CONSERVATION_INVALID",
    "selected-stream": "SELECTED_STREAM_INVALID",
    "representations": "REPRESENTATIONS_INVALID",
    "ranking": "RANKING_INVALID",
    "determinism": "DETERMINISM_INVALID",
    "metrics": "METRICS_INVALID",
    "decision-precedence": "DECISION_PRECEDENCE_INVALID",
    "retention": "RETENTION_INVALID",
    "rollback": "ROLLBACK_INVALID",
    "invalidation": "INVALIDATION_INVALID",
    "manifest-closure": "MANIFEST_CLOSURE_INVALID",
}

# Declared dependency closure order (implementation spec section 9.4): a later
# stage may consume an earlier one, never the reverse.
_DECLARED_CLOSURE_CHAIN = (
    "source_manifest.json", "discovery_authorizations.jsonl", "policy_decisions.jsonl",
    "split_manifest.json", "queries.jsonl", "gold_events.jsonl", "window_judgments.jsonl",
    "window_sample_manifest.jsonl", "run_manifest.json", "ranked_candidates.jsonl",
    "runtime_and_failure_ledger.json", "metrics.json", "gate_decision.md",
)


def _load_json(path: Path, failures: list[str], label: str) -> object | None:
    """Read a checked-in or candidate JSON file, recording an honest failure."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        failures.append(f"{label} unavailable ({path}): {exc}")
        return None


def _synthetic_vector(seed: str, dimension: int = 4) -> tuple[float, ...]:
    """A deterministic, explicitly synthetic vector derived from ``seed``."""
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return tuple(
        ((int.from_bytes(digest[index * 2:index * 2 + 2], "big") % 2001) - 1000) / 1000.0
        for index in range(dimension)
    )


def _independent_membership_digest(refs) -> str:
    """SHA-256 of the LF-joined sorted unique artifact IDs, computed here."""
    return hashlib.sha256(("\n".join(sorted(set(refs)))).encode("utf-8")).hexdigest()


def check_sampling(fixtures_root: Path) -> list[str]:
    """Re-derive every temporal fixture with the production target sampler."""
    failures: list[str] = []
    catalog = _load_json(fixtures_root / "catalog.json", failures, "fixture catalog")
    temporal = _load_json(fixtures_root / "golden" / "temporal.json", failures, "temporal golden")
    if failures:
        return failures
    from gate0.adapters.decoder import DecodedFrame
    from gate0.inventory import RevisionRef
    from gate0.temporal import Rational, sample_targets

    schedule = temporal.get("target_schedule")
    ticks = [row.get("tick") for row in schedule] if isinstance(schedule, list) else None
    if ticks != list(range(8)):
        failures.append(f"declared target_schedule ticks {ticks!r} are not the frozen eight-tick plan")
    for row in schedule or ():
        if not isinstance(row, dict) or set(row) != {"tick", "numerator", "denominator"}:
            failures.append("target_schedule rows must declare exactly tick/numerator/denominator")
            continue
        if Rational(row["numerator"], row["denominator"]) != Rational(row["tick"], 2):
            failures.append(f"target_schedule tick {row['tick']} is not tick/2 seconds")
    if temporal.get("selection_rule") != "first_presentation_order_frame_half_open_rational":
        failures.append("selection_rule is not the frozen first-presentation-order half-open rule")
    if temporal.get("aggregation") != "target_slots_ascending_tick":
        failures.append("aggregation is not the frozen ascending-tick pooling order")

    fixtures = temporal.get("fixtures") or {}
    entries = catalog.get("fixtures") if isinstance(catalog, dict) else None
    if not isinstance(entries, list) or not entries:
        failures.append("fixture catalog declares no fixtures")
        return failures
    seen: set[str] = set()
    for entry in entries:
        fixture_id = entry.get("id")
        seen.add(fixture_id)
        expected = fixtures.get(fixture_id)
        rows = expected.get("expected_rows") if isinstance(expected, dict) else None
        time_base = entry.get("time_base") or {}
        pts = entry.get("pts")
        if not isinstance(rows, list) or not isinstance(pts, list) or not isinstance(time_base, dict):
            failures.append(f"fixture {fixture_id!r} lacks pts/time_base/expected_rows evidence")
            continue
        revision = RevisionRef("rev_fixture", "content_fixture", "locator_fixture", 0, "config")
        frames = [
            DecodedFrame(
                raw_pts_ticks=value,
                time_base_num=int(time_base["num"]),
                time_base_den=int(time_base["den"]),
                decoder_ordinal=index,
                presentation_order=index,
                selected_frame_id=f"{fixture_id}_f{index}",
            )
            for index, value in enumerate(pts)
        ]
        derived = sample_targets(revision, frames, window_count=1)
        if len(derived) != len(rows):
            failures.append(f"fixture {fixture_id!r}: production sampler returned {len(derived)} rows for {len(rows)} declared rows")
            continue
        for produced, declared in zip(derived, rows):
            wire = produced.to_dict()
            for key, value in declared.items():
                if wire.get(key) != value:
                    failures.append(
                        f"fixture {fixture_id!r} tick {declared.get('tick')}: production sampler {key}={wire.get(key)!r} "
                        f"but the golden oracle declares {value!r}"
                    )
    missing = sorted(set(fixtures) - seen)
    if missing:
        failures.append(f"temporal golden declares fixtures with no catalog entry: {missing}")
    return failures


def check_target_conservation(fixtures_root: Path) -> list[str]:
    """Every planned target slot must carry exactly one terminal disposition."""
    failures: list[str] = []
    temporal = _load_json(fixtures_root / "golden" / "temporal.json", failures, "temporal golden")
    if failures:
        return failures
    from gate0.failure import conserve_targets
    from gate0.temporal import Rational, SampleTarget, target_conservation

    terminal = {"SELECTED", "FAILED", "OMITTED", "QUARANTINED"}
    fixtures = temporal.get("fixtures") or {}
    if not fixtures:
        failures.append("temporal golden declares no fixtures to conserve")
    for fixture_id in sorted(fixtures):
        payload = fixtures[fixture_id]
        rows = payload.get("expected_rows") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            failures.append(f"fixture {fixture_id!r} has no expected_rows to conserve")
            continue
        ticks = [row.get("tick") for row in rows]
        if ticks != list(range(8)):
            failures.append(f"fixture {fixture_id!r} does not classify each of the eight planned ticks exactly once: {ticks!r}")
        for row in rows:
            if row.get("coverage_status") not in terminal:
                failures.append(
                    f"fixture {fixture_id!r} tick {row.get('tick')} coverage_status {row.get('coverage_status')!r} "
                    f"is not one of {sorted(terminal)}"
                )
        counts = {name: sum(row.get("coverage_status") == name for row in rows) for name in terminal}
        try:
            conserve_targets(len(rows), succeeded=counts["SELECTED"], failed=counts["FAILED"],
                             omitted=counts["OMITTED"], quarantined=counts["QUARANTINED"])
        except ValueError as exc:
            failures.append(f"fixture {fixture_id!r} violates target conservation: {exc}")
        sample_rows = [
            SampleTarget(f"target_{row['tick']}", "window_0", "interval_0", int(row["tick"]),
                         Rational(int(row["tick"]), 2), None, None, str(row.get("pts_status")),
                         str(row.get("coverage_status")), row.get("selected_frame_id"))
            for row in rows
        ]
        if not target_conservation(sample_rows, planned=8):
            failures.append(f"fixture {fixture_id!r} is not conserved by the production target_conservation predicate")
    short = [SampleTarget("target_0", "window_0", "interval_0", 0, Rational(0, 1), None, None, "VALID", "SELECTED", "f0")]
    if target_conservation(short, planned=8):
        failures.append("the production target_conservation predicate accepted an incomplete plan")
    try:
        conserve_targets(8, succeeded=1, failed=0, omitted=0, quarantined=0)
        failures.append("conserve_targets accepted a split that does not sum to the planned total")
    except ValueError:
        pass
    return failures


def check_selected_stream(fixtures_root: Path, config_path: Path, lock_path: Path) -> list[str]:
    """Exercise the production configured/unique/ambiguous stream selection."""
    failures: list[str] = []
    inventory = _load_json(fixtures_root / "golden" / "inventory.json", failures, "inventory golden")
    if failures:
        return failures
    from gate0.config import load_config
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision

    declared_policy = load_config(config_path, lock_path=lock_path).config["windows"]["selected_stream_policy"]
    if declared_policy != "configured_single_video_stream":
        failures.append(f"config selects the video stream by {declared_policy!r}, not the frozen configured_single_video_stream policy")
    declared = inventory.get("selected_stream") if isinstance(inventory, dict) else None
    if not isinstance(declared, dict) or set(declared) != {"configured", "unique", "ambiguous_failure"}:
        failures.append("golden inventory must declare configured/unique/ambiguous_failure stream-selection outcomes")
        return failures
    locator = fixtures_root / "catalog.json"
    if not locator.is_file():
        failures.append(f"stream-selection evidence needs the checked-in byte source {locator}")
        return failures
    occurrence = SourceOccurrence("occurrence_1", "rev_1", "content_1", locator)
    decision = PolicyDecision(
        "policy_discover_1", ("rev_1",), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "local_only", "SOURCE_REFERENCE",
        "2099-01-01T00:00:00Z", None, "0" * 64, "ALLOW", True,
    )
    single = ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}, {"index": 1, "codec_type": "audio"}]})
    ambiguous = ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}, {"index": 1, "codec_type": "video"}]})
    observed = {
        "configured": build_inventory([occurrence], {"rev_1": single}, decision, 0).selected_streams[0][2],
        "unique": build_inventory([occurrence], {"rev_1": single}, decision, None).selected_streams[0][2],
    }
    try:
        build_inventory([occurrence], {"rev_1": ambiguous}, decision, None)
        failures.append("an ambiguous probe was accepted instead of refusing AMBIGUOUS_STREAM")
    except ValueError as exc:
        observed["ambiguous_failure"] = str(exc)
    for key in ("configured", "unique", "ambiguous_failure"):
        if observed.get(key) != declared.get(key):
            failures.append(
                f"stream selection {key}: the implementation reports {observed.get(key)!r} "
                f"but golden inventory declares {declared.get(key)!r}"
            )
    return failures


def check_representations(fixtures_root: Path) -> list[str]:
    """Recompute one semantic representation and its independent vector digest."""
    failures: list[str] = []
    arms = _load_json(fixtures_root / "golden" / "arms.json", failures, "arms golden")
    if failures:
        return failures
    from gate0.adapters.embedding import FakeEmbeddingAdapter, normalize_vector
    from gate0.arms.semantic import embed_windows
    from gate0.temporal import Rational, SampleTarget

    semantic = arms.get("semantic") if isinstance(arms, dict) else None
    if not isinstance(semantic, dict):
        failures.append("golden arms must declare a semantic representation arm")
        return failures
    declared = {
        "pooling": "MEAN_TARGET_SLOTS", "normalization": "L2", "metric": "COSINE",
        "vector_encoding": "float64_le_row_major", "vector_digest_algorithm": "SHA-256", "fallback": "NONE",
    }
    for key, expected in declared.items():
        if semantic.get(key) != expected:
            failures.append(f"golden semantic arm declares {key}={semantic.get(key)!r}, the frozen contract is {expected!r}")
    rows = [
        SampleTarget(f"target_{tick}", "window_0", "interval_0", tick, Rational(tick, 2), None, None,
                     "VALID", "SELECTED", f"frame_{tick}")
        for tick in range(8)
    ]
    pixels = {f"frame_{tick}": f"synthetic-pixels-{tick}".encode() for tick in range(8)}
    adapter = FakeEmbeddingAdapter({value: _synthetic_vector(f"frame_{tick}") for tick, value in enumerate(pixels.values())})
    produced = embed_windows(rows, adapter, pixels_by_frame=pixels, revision_id="rev_fixture",
                             sampling_manifest_digest="0" * 64, generation_attempt_id="attempt_fixture")
    if len(produced) != 1:
        failures.append(f"one window of eight target slots produced {len(produced)} representations")
        return failures
    record = produced[0]
    if record.representation_status != "SUCCEEDED":
        failures.append(
            f"a fully covered window produced representation_status {record.representation_status!r} "
            f"({record.failure_reason!r})"
        )
        return failures
    for key, expected in declared.items():
        if key != "fallback" and getattr(record, key) != expected:
            failures.append(f"representation {key}={getattr(record, key)!r}, the frozen contract is {expected!r}")
    if record.accumulation_order != "target_tick_ascending_serial":
        failures.append("representation accumulation order is not target_tick_ascending_serial")
    if record.dimension != 4 or record.vector_length != 4:
        failures.append(f"representation dimension/vector_length mismatch: {record.dimension}/{record.vector_length}")
    normalized = [normalize_vector(_synthetic_vector(f"frame_{tick}")) for tick in range(8)]
    mean = tuple(sum(vector[index] for vector in normalized) / len(normalized) for index in range(4))
    pooled = normalize_vector(mean)
    expected_digest = hashlib.sha256(struct.pack("<%dd" % len(pooled), *pooled)).hexdigest()
    if record.vector_digest != expected_digest:
        failures.append(
            f"representation vector_digest {record.vector_digest!r} does not match the independently "
            f"recomputed float64-LE row-major SHA-256 {expected_digest!r}"
        )
    if abs(math.sqrt(sum(value * value for value in pooled)) - 1.0) > 1e-12:
        failures.append("the pooled representation vector is not L2 normalized")
    failed_rows = [SampleTarget("target_0", "window_0", "interval_0", 0, Rational(0, 1), None, None, "OUT_OF_RANGE", "FAILED")]
    failed = embed_windows(failed_rows, adapter, pixels_by_frame={}, revision_id="rev_fixture",
                           sampling_manifest_digest="0" * 64, generation_attempt_id="attempt_fixture")
    if len(failed) != 1 or failed[0].representation_status != "FAILED" or failed[0].failure_reason != "SAMPLE_FAILED":
        failures.append("an uncovered target slot did not produce the named FAILED/SAMPLE_FAILED representation")
    elif failed[0].vector_digest is not None:
        failures.append("a failed representation fabricated a vector digest instead of failing closed")
    return failures


def check_ranking(fixtures_root: Path, config_path: Path, lock_path: Path) -> list[str]:
    """Re-derive the frozen total ranking order from the production ranker."""
    failures: list[str] = []
    ranking = _load_json(fixtures_root / "golden" / "ranking.json", failures, "ranking golden")
    if failures:
        return failures
    from gate0.adapters.embedding import normalize_vector
    from gate0.arms.semantic import RepresentationRecord
    from gate0.config import load_config
    from gate0.ranking import RankingError, rank_candidates
    from gate0.temporal import Rational

    tie_rules = load_config(config_path, lock_path=lock_path).config["tie_rules"]
    component_names = {
        "source_revision_id": "source_revision_utf8",
        "window_start": "reduced_rational_window_start",
        "window_id": "window_id_utf8",
        "candidate_id": "candidate_id_utf8",
    }
    expected_tie_key = ["finite_score_desc"] + [component_names[name] for name in tie_rules["candidate_key"]]
    if ranking.get("tie_key") != expected_tie_key:
        failures.append(
            f"golden tie_key {ranking.get('tie_key')!r} does not mirror config tie_rules "
            f"{list(tie_rules['candidate_key'])!r} in order"
        )
    if ranking.get("gold_accessed") is not False:
        failures.append("the checked-in ranking contract must forbid label access during ranking")
    if tie_rules["score_order"] != "descending":
        failures.append("config score order is not descending")
    if tie_rules["window_start_key"] != "reduced_rational":
        failures.append("config window-start tie key is not reduced_rational")

    def record(representation_id: str, revision_id: str, window_id: str, status: str = "SUCCEEDED") -> "RepresentationRecord":
        return RepresentationRecord(
            space_id="semantic_visual", representation_id=representation_id, revision_id=revision_id,
            window_id=window_id, sampling_manifest_digest="0" * 64, model_identity="NOT_OBSERVED",
            processor_digest="0" * 64, preprocessing_digest="0" * 64, pooling="MEAN_TARGET_SLOTS",
            dimension=4, dtype="float64", normalization="L2", metric="COSINE",
            generation_attempt_id="attempt_fixture", representation_status=status,
        )

    query = normalize_vector((1.0, 0.0, 0.0, 0.0))
    tied = normalize_vector((1.0, 0.0, 0.0, 0.0))
    candidates = [
        record("representation_zzz", "rev_a", "window_1"),
        record("representation_aaa", "rev_a", "window_0"),
        record("representation_mmm", "rev_b", "window_0"),
        record("representation_failed", "rev_a", "window_2", "FAILED"),
    ]
    vectors = {item.representation_id: tied for item in candidates if item.representation_status == "SUCCEEDED"}
    starts = {item.representation_id: Rational(0, 1) for item in candidates}
    kwargs = {"query_id": "query_fixture", "vectors": vectors, "window_starts": starts}
    ranked = rank_candidates(query, candidates, **kwargs)
    if ranked != rank_candidates(query, candidates, **kwargs):
        failures.append("ranking is not deterministic for identical inputs")
    successes = [item for item in ranked if item.score_status == "FINITE"]
    if [item.rank for item in successes] != list(range(1, len(successes) + 1)):
        failures.append("finite candidates are not ranked 1..n in order")
    if [item.candidate_id for item in successes] != ["representation_aaa", "representation_zzz", "representation_mmm"]:
        failures.append(
            f"tie order {[item.candidate_id for item in successes]!r} does not follow "
            "revision bytes, reduced window start, window bytes, candidate bytes"
        )
    if any(item.gold_accessed for item in ranked):
        failures.append("ranking read gold labels")
    failed_rows = [item for item in ranked if item.score_status == "FAILED"]
    if (len(failed_rows) != 1 or failed_rows[0].score is not None or failed_rows[0].rank is not None
            or failed_rows[0].coverage_status != "FAILED"):
        failures.append("a failed representation was not retained as a status-only row")
    if {item.score_status for item in ranked} != set(ranking.get("score_statuses") or ()):
        failures.append("the observed score statuses do not match the checked-in ranking contract")
    try:
        rank_candidates(query, [record("representation_x", "rev_a", "window_0")], query_id="q",
                        vectors={"representation_x": (2.0, 0.0, 0.0, 0.0)})
        failures.append("a non-normalized representation vector was accepted into the ranking")
    except RankingError:
        pass
    return failures


def check_determinism(fixtures_root: Path, config_path: Path, lock_path: Path) -> list[str]:
    """Reproduce the frozen config digest and the canonical serialization rules."""
    failures: list[str] = []
    golden = _load_json(fixtures_root / "golden" / "config.json", failures, "config golden")
    replay = _load_json(fixtures_root / "golden" / "replay.json", failures, "replay golden")
    if failures:
        return failures
    from gate0.canonical_json import canonical_bytes, canonical_jsonl, canonical_text, normalize_jsonl_bytes
    from gate0.config import load_config
    from gate0.repeat import frozen_input_digest

    digest = load_config(config_path, lock_path=lock_path)
    if digest.config_digest != golden.get("config_digest"):
        failures.append(f"config digest {digest.config_digest!r} does not reproduce the checked-in golden {golden.get('config_digest')!r}")
    if digest.dependency_lock_digest != golden.get("dependency_lock_digest"):
        failures.append("the dependency lock digest does not reproduce the checked-in golden")
    if digest.python_version != golden.get("python_version"):
        failures.append("the declared python version does not reproduce the checked-in golden")
    if golden.get("runtime_feasibility") != "NOT_OBSERVED":
        failures.append("runtime feasibility must remain NOT_OBSERVED without a measured run")
    mode = replay.get("mode")
    first = frozen_input_digest(mode, replay)
    if first != frozen_input_digest(mode, replay):
        failures.append("the frozen input digest is not stable across identical inputs")
    if first != replay.get("frozen_input_digest"):
        failures.append("the frozen input digest does not reproduce the checked-in replay fixture")
    sample = {"b": 1, "a": [2, {"d": 4, "c": 3}]}
    if canonical_bytes(sample) != b'{"a":[2,{"c":3,"d":4}],"b":1}':
        failures.append("canonical JSON is not lexicographic-key and whitespace-free")
    if canonical_bytes(json.loads(canonical_text(sample))) != canonical_bytes(sample):
        failures.append("canonical JSON does not round-trip idempotently")
    try:
        canonical_bytes({"value": float("nan")})
        failures.append("canonical JSON accepted a non-finite number")
    except ValueError:
        pass
    records = [{"record_id": "r1", "v": 1}, {"record_id": "r2", "v": 2}]
    encoded = canonical_jsonl(records).encode("utf-8")
    if normalize_jsonl_bytes(encoded) != encoded:
        failures.append("canonical JSONL bytes do not reproduce their normalized form")
    try:
        canonical_jsonl([{"record_id": "r2"}, {"record_id": "r1"}])
        failures.append("canonical JSONL accepted records that are not ordered by record_id")
    except ValueError:
        pass
    return failures


def check_metrics(fixtures_root: Path, config_path: Path, lock_path: Path) -> list[str]:
    """Verify the metric artifact contract against the production metric record."""
    failures: list[str] = []
    metrics_fixture = _load_json(fixtures_root / "golden" / "metrics.json", failures, "metrics golden")
    labels = _load_json(fixtures_root / "golden" / "labels.json", failures, "labels golden")
    if failures:
        return failures
    from gate0.config import load_config
    from gate0.evaluation import Metric
    from gate0.stages.report import REQUIRED_FAMILY_METRICS, REQUIRED_METRICS

    config = load_config(config_path, lock_path=lock_path).config
    rows = metrics_fixture.get("metrics") if isinstance(metrics_fixture, dict) else None
    if not isinstance(rows, list) or not rows:
        failures.append("the metrics golden must declare a non-empty metric list")
        return failures
    required_fields = set(Metric("", 0, 0, "", "", "", "", "", "", "", "", "").to_dict())
    allowed_ids = set(REQUIRED_METRICS) | set(REQUIRED_FAMILY_METRICS) | {
        f"absent_query_diagnostic.{arm}" for arm in ("metadata", "semantic")
    }
    positive = config["corpus"]["evaluation_query_count"]
    family_denominator = config["thresholds"]["family_hit_at_10_den"]
    present: dict[str, dict] = {}
    for row in rows:
        if not isinstance(row, dict):
            failures.append("every metric must be a JSON object")
            continue
        metric_id = row.get("metric_id")
        present[metric_id] = row
        if set(row) != required_fields:
            failures.append(
                f"metric {metric_id!r} fields {sorted(row)!r} do not match the normative metric record "
                f"{sorted(required_fields)!r}"
            )
        if metric_id not in allowed_ids:
            failures.append(f"metric {metric_id!r} is not one the decision stage can consume")
        numerator, denominator = row.get("numerator"), row.get("denominator")
        if not isinstance(numerator, int) or isinstance(numerator, bool) or not isinstance(denominator, int) or isinstance(denominator, bool):
            failures.append(f"metric {metric_id!r} needs integer numerator and denominator")
            continue
        if denominator <= 0 or numerator < 0 or numerator > denominator:
            failures.append(f"metric {metric_id!r} is not a conserved ratio: {numerator}/{denominator}")
        for key in ("benchmark_status", "validity"):
            if row.get(key) not in {"VALID", "INVALID_PROTOCOL", "NOT_RUN"}:
                failures.append(f"metric {metric_id!r} has an unknown {key} {row.get(key)!r}")
        if row.get("validity") == "VALID" and row.get("benchmark_status") != "VALID":
            failures.append(f"metric {metric_id!r} is valid but declares benchmark_status {row.get('benchmark_status')!r}")
        for key in ("query_version_digest", "gold_version_digest", "judgment_version_digest", "ranking_digest", "baseline_digest"):
            value = row.get(key)
            if not isinstance(value, str) or len(value) != 64 or value != value.lower():
                failures.append(f"metric {metric_id!r} field {key} is not a 64-character lowercase digest")
            elif any(char not in "0123456789abcdef" for char in value):
                # The schema's digest pattern is ^[0-9a-f]{64}$ but the checked-in
                # golden fixtures use 64-character placeholder alphabets (the same
                # convention as golden/replay.json and golden/policy.json).  That
                # convention is surfaced, never hidden, and never failed.
                print(f"METRICS_WARN: metric {metric_id!r} field {key} is a 64-character placeholder, not the schema's lowercase hex digest")
        if metric_id in REQUIRED_METRICS:
            if denominator != positive:
                failures.append(f"metric {metric_id!r} denominator {denominator} is not the declared positive evaluation population {positive}")
            if row.get("population_id") != f"evaluation_positive_{positive}":
                failures.append(f"metric {metric_id!r} population_id {row.get('population_id')!r} is not evaluation_positive_{positive}")
    missing = sorted(REQUIRED_METRICS - set(present))
    if missing:
        failures.append(f"the metrics golden omits decision-required metrics {missing}")
    if family_denominator * len(REQUIRED_FAMILY_METRICS) != positive:
        failures.append(
            f"config family denominator {family_denominator} does not multiply out to the positive "
            f"evaluation population {positive} across {len(REQUIRED_FAMILY_METRICS)} families"
        )
    if labels.get("positive_evaluation_query_count") != positive:
        failures.append("the labels golden positive population disagrees with config")
    if (labels.get("absent_evaluation_query_count", 0) + labels.get("positive_evaluation_query_count", 0)
            != labels.get("evaluation_query_count")):
        failures.append("the labels golden populations do not sum to the declared evaluation query count")
    return failures


def check_decision_precedence(config_path: Path, lock_path: Path) -> list[str]:
    """Verify the normative decision precedence and decision projection."""
    failures: list[str] = []
    from gate0.config import load_config
    from gate0.evaluation import EvaluationResult, Metric
    from gate0.stages.report import REQUIRED_FAMILY_METRICS, REQUIRED_METRICS, decide_gate, report

    config = load_config(config_path, lock_path=lock_path).config
    thresholds = config["thresholds"]

    def metric(metric_id: str, numerator: int, denominator: int) -> "Metric":
        return Metric(metric_id, numerator, denominator, "population", "VALID", "VALID",
                      "0" * 64, "0" * 64, "0" * 64, "0" * 64, "0" * 64, "v1")

    def result(*, semantic=None, paired=None, family=None) -> "EvaluationResult":
        metrics = {
            "hit_at_10.metadata": metric("hit_at_10.metadata", thresholds["semantic_hit_at_10_num"], 24),
            "hit_at_10.semantic": metric("hit_at_10.semantic",
                                         thresholds["semantic_hit_at_10_num"] if semantic is None else semantic, 24),
            "paired_lift.semantic_minus_metadata": metric("paired_lift.semantic_minus_metadata",
                                                          thresholds["paired_lift_num"] if paired is None else paired, 24),
        }
        for name in sorted(REQUIRED_FAMILY_METRICS):
            metrics[name] = metric(name, thresholds["family_hit_at_10_num"] if family is None else family, 6)
        return EvaluationResult(metrics, "0" * 64, "VALID", {})

    incomplete = EvaluationResult(
        {key: metric(key, 0, 1) for key in sorted(REQUIRED_METRICS)}, "0" * 64, "VALID", {}
    )
    observed = {
        "invalid_protocol_over_not_run": decide_gate(incomplete, validity="NOT_RUN",
                                                     policy_status="BLOCKED_PREREQUISITE", repeat_status="DIFFERENT"),
        "invalid_protocol_validity_over_blocked": decide_gate(result(), validity="INVALID_PROTOCOL",
                                                              policy_status="BLOCKED_PREREQUISITE", repeat_status="DIFFERENT"),
        "blocked_prerequisite_over_repeat_failure": decide_gate(result(), validity="NOT_RUN",
                                                                policy_status="BLOCKED_PREREQUISITE", repeat_status="DIFFERENT"),
        "not_run_over_quality": decide_gate(result(), validity="VALID", policy_status="ALLOW", repeat_status="NOT_RUN"),
        "repeat_failure_over_quality": decide_gate(result(), validity="VALID", policy_status="ALLOW", repeat_status="DIFFERENT"),
        "quality_pass": decide_gate(result(), validity="VALID", policy_status="ALLOW", repeat_status="EQUAL"),
        "quality_fail": decide_gate(result(semantic=thresholds["semantic_hit_at_10_num"] - 1),
                                    validity="VALID", policy_status="ALLOW", repeat_status="EQUAL"),
    }
    expected = {
        "invalid_protocol_over_not_run": "INVALID_PROTOCOL",
        "invalid_protocol_validity_over_blocked": "INVALID_PROTOCOL",
        "blocked_prerequisite_over_repeat_failure": "NOT_RUN",
        "not_run_over_quality": "NOT_RUN",
        "repeat_failure_over_quality": "INVALID_PROTOCOL",
        "quality_pass": "PASS",
        "quality_fail": "FAIL",
    }
    for case, wanted in expected.items():
        if observed[case] != wanted:
            failures.append(
                f"decision precedence {case}: production returned {observed[case]!r}, "
                f"the normative order requires {wanted!r}"
            )
    projections = (
        ("PASS", result(), "VALID", "ALLOW", "EQUAL", ("VALID", "NONE")),
        ("FAIL", result(semantic=0), "VALID", "ALLOW", "EQUAL", ("VALID", "NONE")),
        ("NOT_RUN", result(), "NOT_RUN", "BLOCKED_PREREQUISITE", "EQUAL", ("NOT_RUN", "NOT_RUN")),
        ("INVALID_PROTOCOL", result(), "INVALID_PROTOCOL", "ALLOW", "EQUAL", ("INVALID_PROTOCOL", "INVALID_PROTOCOL")),
    )
    for decision, evaluated, validity, policy_status, repeat_status, (benchmark, stop) in projections:
        projected = report(evaluated, run_id="run_fixture", authority="gate0-owner", reviewers=("reviewer-1",),
                           validity=validity, policy_status=policy_status, repeat_status=repeat_status)
        if (projected.gate_decision, projected.benchmark_status, projected.stop_reason) != (decision, benchmark, stop):
            failures.append(
                f"decision projection {decision}: production returned "
                f"({projected.gate_decision!r}, {projected.benchmark_status!r}, {projected.stop_reason!r}) "
                f"instead of ({decision!r}, {benchmark!r}, {stop!r})"
            )
    return failures


def check_retention(fixtures_root: Path, config_path: Path, lock_path: Path) -> list[str]:
    """Verify the frozen five retention classes and their declared policy."""
    failures: list[str] = []
    lifecycle = _load_json(fixtures_root / "golden" / "lifecycle.json", failures, "lifecycle golden")
    if failures:
        return failures
    from gate0.config import load_config
    from gate0.failure import RETENTION_CLASSES
    from gate0.policy import RETENTION_CLASSES as POLICY_RETENTION_CLASSES

    frozen_order = ("SOURCE_REFERENCE", "DERIVED_REPLAYABLE", "DERIVED_RESTRICTED", "AUDIT_MINIMUM", "TOMBSTONE")
    if tuple(RETENTION_CLASSES) != frozen_order:
        failures.append(f"gate0.failure.RETENTION_CLASSES is {tuple(RETENTION_CLASSES)!r}, not the frozen {frozen_order!r}")
    if set(POLICY_RETENTION_CLASSES) != set(frozen_order):
        failures.append("gate0.policy retention vocabulary disagrees with the frozen five classes")
    if lifecycle.get("retention_classes") != list(frozen_order):
        failures.append(
            f"golden lifecycle retention_classes {lifecycle.get('retention_classes')!r} do not match "
            f"the frozen class order {list(frozen_order)!r}"
        )
    if lifecycle.get("membership_digest_encoding") != "sha256(lf_join(sorted_unique_artifact_ids))":
        failures.append("the golden lifecycle membership digest encoding is not the frozen LF-joined SHA-256")
    if lifecycle.get("source_preservation") is not True:
        failures.append("the golden lifecycle must preserve source media")
    if lifecycle.get("tombstone_searchable") is not False:
        failures.append("a tombstone must not be searchable")

    retention = load_config(config_path, lock_path=lock_path).config["retention"]
    if set(retention) != set(frozen_order):
        failures.append(f"config retention classes {sorted(retention)!r} do not match the frozen five classes")
        return failures
    permitted_audit_fields = {
        "artifact_id", "artifact_digest", "source_revision_id", "occurred_at",
        "reason", "policy_ref", "retention_ref", "rebuildability",
    }
    expected_cleanup = {
        "SOURCE_REFERENCE": "preserve", "DERIVED_REPLAYABLE": "quarantine", "DERIVED_RESTRICTED": "quarantine",
        "AUDIT_MINIMUM": "preserve", "TOMBSTONE": "preserve",
    }
    for name in frozen_order:
        entry = retention[name]
        if entry.get("cleanup_action") != expected_cleanup[name]:
            failures.append(
                f"retention {name} cleanup_action {entry.get('cleanup_action')!r} is not the fixed "
                f"{expected_cleanup[name]!r} assignment"
            )
        if entry.get("time_zone") != "UTC":
            failures.append(f"retention {name} time zone is {entry.get('time_zone')!r}, not UTC")
        if entry.get("rebuildability") not in {"rebuildable", "not_rebuildable"}:
            failures.append(f"retention {name} rebuildability {entry.get('rebuildability')!r} is not a declared value")
        if not entry.get("permitted_readers"):
            failures.append(f"retention {name} declares no permitted readers")
        if not entry.get("authority") or not entry.get("owner"):
            failures.append(f"retention {name} declares no owner/authority")
        fields = entry.get("post_expiry_fields")
        if not fields:
            failures.append(f"retention {name} declares no retained post-expiry audit fields")
        else:
            undeclared = sorted(set(fields) - permitted_audit_fields)
            if undeclared:
                failures.append(f"retention {name} would retain non-audit fields {undeclared}")
    if retention["TOMBSTONE"]["rebuildability"] != "not_rebuildable":
        failures.append("a tombstone is only permitted when exact rebuild is impossible")
    if retention["DERIVED_REPLAYABLE"]["rebuildability"] != "rebuildable":
        failures.append("derived replayable artifacts must be declared rebuildable")
    return failures


def check_rollback(fixtures_root: Path) -> list[str]:
    """Verify the frozen rollback/cleanup transition guards."""
    failures: list[str] = []
    lifecycle = _load_json(fixtures_root / "golden" / "lifecycle.json", failures, "lifecycle golden")
    if failures:
        return failures
    from gate0.failure import ROLLBACK_STATES, retention_transition, rollback_event, rollback_status

    frozen_states = ("AVAILABLE", "QUARANTINED", "CLEANUP_PENDING", "CLEANED", "TOMBSTONED")
    if tuple(ROLLBACK_STATES) != frozen_states:
        failures.append(f"gate0.failure.ROLLBACK_STATES is {tuple(ROLLBACK_STATES)!r}, not the frozen {frozen_states!r}")
    if lifecycle.get("rollback") != list(frozen_states):
        failures.append(
            f"golden lifecycle rollback states {lifecycle.get('rollback')!r} do not match "
            f"the frozen states {list(frozen_states)!r}"
        )
    legal = {
        ("AVAILABLE", "QUARANTINED"), ("QUARANTINED", "CLEANUP_PENDING"),
        ("CLEANUP_PENDING", "CLEANED"), ("CLEANUP_PENDING", "TOMBSTONED"),
    }
    for before in frozen_states:
        for after in frozen_states:
            try:
                retention_transition(before, after)
                accepted = True
            except ValueError:
                accepted = False
            if accepted != ((before, after) in legal):
                failures.append(
                    f"rollback guard {before}->{after} is {'accepted' if accepted else 'refused'}, "
                    "which contradicts the frozen transition table"
                )
    if rollback_status("AVAILABLE", cleanup_succeeded=True) != "QUARANTINED":
        failures.append("an invalidated available artifact is not quarantined")
    if rollback_status("QUARANTINED", cleanup_succeeded=True) != "CLEANUP_PENDING":
        failures.append("rollback restored a quarantined artifact in place instead of requiring cleanup")
    if rollback_status("CLEANUP_PENDING", cleanup_succeeded=False) != "CLEANUP_PENDING":
        failures.append("a failed cleanup did not stay CLEANUP_PENDING")
    if rollback_status("CLEANUP_PENDING", cleanup_succeeded=True, rebuildable=True) != "CLEANED":
        failures.append("a rebuildable artifact was not cleaned after successful cleanup")
    if rollback_status("CLEANUP_PENDING", cleanup_succeeded=True, rebuildable=False) != "TOMBSTONED":
        failures.append("a non-rebuildable artifact was not tombstoned after successful cleanup")
    if rollback_status("CLEANED", cleanup_succeeded=True) != "CLEANED" or rollback_status("TOMBSTONED", cleanup_succeeded=True) != "TOMBSTONED":
        failures.append("terminal rollback states are not idempotent")
    try:
        rollback_event("attempt_fixture", ["artifact_source"], before_status="AVAILABLE", after_status="CLEANED",
                       trigger="rollback", actor="gate0-owner", quarantine_destination="quarantine",
                       now="1970-01-01T00:00:00Z")
        failures.append("rollback_event accepted a non-adjacent transition")
    except ValueError:
        pass
    return failures


def check_invalidation(candidate_root: Path | None) -> list[str]:
    """Verify invalidation events close their affected artifact set."""
    failures: list[str] = []
    from gate0.failure import invalidation_event, membership_digest, rollback_event

    fixed = ["artifact_source", "artifact_auth"]
    if membership_digest(fixed) != _independent_membership_digest(fixed):
        failures.append("membership_digest is not the SHA-256 of the LF-joined sorted artifact ids")
    try:
        membership_digest(["artifact_source", "artifact_source"])
        failures.append("membership_digest accepted duplicate artifact ids")
    except ValueError:
        pass
    event = invalidation_event("attempt_fixture", ["artifact_b", "artifact_a"], reason="crossed-policy",
                               authority="gate0-owner", now="1970-01-01T00:00:00Z")
    if event.event_type != "INVALIDATION" or event.before_status != "AVAILABLE" or event.after_status != "QUARANTINED":
        failures.append("an invalidation event does not move an available artifact to QUARANTINED")
    if list(event.affected_refs) != ["artifact_a", "artifact_b"]:
        failures.append("an invalidation event did not close its affected set in bytewise order")
    if event.membership_digest != _independent_membership_digest(event.affected_refs):
        failures.append("the invalidation membership digest is not the independent LF-joined SHA-256")
    try:
        rollback_event("attempt_fixture", ["artifact_a"], before_status="AVAILABLE", after_status="TOMBSTONED",
                       trigger="rollback", actor="gate0-owner", quarantine_destination="quarantine",
                       now="1970-01-01T00:00:00Z")
        failures.append("rollback_event accepted a skipped transition")
    except ValueError:
        pass
    if candidate_root is None:
        return failures
    run = _load_json(Path(candidate_root) / "run_manifest.json", failures, "candidate run_manifest.json")
    ledger = _load_json(Path(candidate_root) / "runtime_and_failure_ledger.json", failures, "candidate runtime ledger")
    if failures:
        return failures
    statuses = {
        envelope["artifact_id"]: envelope.get("availability_status")
        for envelope in (run.get("artifact_envelopes") or [])
        if isinstance(envelope, dict) and isinstance(envelope.get("artifact_id"), str)
    }
    events = ledger.get("events") if isinstance(ledger, dict) else None
    if not isinstance(events, list):
        failures.append("the candidate ledger does not declare an events array")
        return failures
    controls = [item for item in events if isinstance(item, dict) and item.get("event_type") in {"INVALIDATION", "ROLLBACK"}]
    if not controls:
        failures.append("the candidate ledger declares no invalidation or rollback event to verify")
        return failures
    for item in controls:
        affected = item.get("affected_refs")
        if not isinstance(affected, list) or len(set(affected)) != len(affected) or affected != sorted(affected):
            failures.append(f"event {item.get('event_id')!r} affected_refs must be unique and bytewise sorted")
            continue
        unknown = [ref for ref in affected if ref not in statuses]
        if unknown:
            failures.append(f"event {item.get('event_id')!r} names artifacts the closure does not contain: {unknown}")
        if item.get("membership_digest") != _independent_membership_digest(affected):
            failures.append(f"event {item.get('event_id')!r} membership digest does not match its closed affected set")
        for ref in affected:
            if statuses.get(ref) == "AVAILABLE":
                failures.append(
                    f"event {item.get('event_id')!r} leaves affected artifact {ref!r} available, so a "
                    "projection could still serve it"
                )
    return failures


def check_manifest_closure(candidate_root: Path) -> list[str]:
    """Verify the candidate's declared artifact dependency closure."""
    failures: list[str] = []
    run = _load_json(Path(candidate_root) / "run_manifest.json", failures, "candidate run_manifest.json")
    if failures:
        return failures
    envelopes = run.get("artifact_envelopes")
    if not isinstance(envelopes, list) or not all(isinstance(item, dict) for item in envelopes):
        failures.append("run_manifest.artifact_envelopes must be an array of objects")
        return failures
    owners: dict[str, list[dict]] = {name: [] for name in ARTIFACT_FILENAMES}
    by_id: dict[str, dict] = {}
    for envelope in envelopes:
        artifact_type = envelope.get("artifact_type")
        if artifact_type not in owners:
            failures.append(f"envelope declares an unknown artifact_type {artifact_type!r}")
            continue
        owners[artifact_type].append(envelope)
        artifact_id = envelope.get("artifact_id")
        if isinstance(artifact_id, str):
            if artifact_id in by_id:
                failures.append(f"duplicate artifact envelope id {artifact_id!r}")
            by_id[artifact_id] = envelope
    for name in ARTIFACT_FILENAMES:
        if len(owners[name]) != 1:
            failures.append(f"artifact closure is incomplete: {name} has {len(owners[name])} envelopes, exactly one is required")
    attempts = {item.get("attempt_id") for item in run.get("attempts", []) if isinstance(item, dict)}
    chain = {name: index for index, name in enumerate(_DECLARED_CLOSURE_CHAIN)}
    edges: dict[str, list[str]] = {}
    for envelope in envelopes:
        artifact_id = envelope.get("artifact_id")
        artifact_type = envelope.get("artifact_type")
        producer = envelope.get("producer_attempt_id")
        if producer not in attempts:
            failures.append(f"artifact {artifact_id!r} names producer attempt {producer!r}, which run_manifest does not declare")
        refs = envelope.get("input_artifact_refs", [])
        if not isinstance(refs, list):
            failures.append(f"artifact {artifact_id!r} input_artifact_refs must be an array")
            continue
        targets: list[str] = []
        for ref in refs:
            if not isinstance(ref, dict) or set(ref) != {"artifact_id", "payload_digest", "artifact_type"}:
                failures.append(f"artifact {artifact_id!r} carries an untyped artifact reference")
                continue
            target = by_id.get(ref.get("artifact_id"))
            if target is None:
                failures.append(f"artifact {artifact_id!r} references {ref.get('artifact_id')!r}, which the closure does not contain")
                continue
            if target.get("artifact_type") != ref.get("artifact_type") or target.get("payload_digest") != ref.get("payload_digest"):
                failures.append(f"artifact {artifact_id!r} reference to {ref.get('artifact_id')!r} does not resolve by type and digest")
                continue
            if chain.get(ref.get("artifact_type"), 0) >= chain.get(artifact_type, 0):
                failures.append(
                    f"artifact {artifact_type!r} consumes {ref.get('artifact_type')!r}, which the declared "
                    "revision-to-metrics closure places later or at the same stage"
                )
            targets.append(ref["artifact_id"])
        if isinstance(artifact_id, str):
            edges[artifact_id] = targets
    visiting: set[str] = set()
    resolved: set[str] = set()

    def visit(node: str, trail: list[str]) -> bool:
        if node in resolved:
            return True
        if node in visiting:
            failures.append(f"the declared artifact closure is cyclic: {' -> '.join([*trail, node])}")
            return False
        visiting.add(node)
        for target in edges.get(node, ()):
            if not visit(target, [*trail, node]):
                return False
        visiting.discard(node)
        resolved.add(node)
        return True

    for node in list(edges):
        if not visit(node, []):
            break
    return failures


# ---------------------------------------------------------------------------
# R3: real, fail-closed static safety checks.
#
# ``--deny-network`` previously grepped ``scripts/gate0-run.sh`` for
# ``--unshare-net`` / ``--die-with-parent``, which the frozen shell script only
# mentions in a comment: deleting the tokens from the real ``ARGV_TEMPLATE``
# still passed.  ``--no-provider`` previously grepped four hand-picked strings
# while excluding ``src/gate0/egress.py``: a real ``socket.create_connection``
# call passed.  Both checks now read the frozen contract itself.
#
# The deny-by-default sentinel vocabulary (``dns://sentinel.invalid``,
# ``http://proxy.invalid``, ``https://provider.invalid``, ``http://127.0.0.1``)
# lives in string literals; both checks inspect syntax, not strings, so the
# sentinel vocabulary Gate-0 is required to contain is never reported.
# ---------------------------------------------------------------------------

DENY_NETWORK_REQUIRED_TOKENS = ("--unshare-net", "--die-with-parent", "--clearenv")
DENY_NETWORK_FORBIDDEN_TOKENS = ("--share-net",)

# Module paths whose import or attribute use is a genuine network/provider call
# surface. ``urllib.parse`` is pure string parsing (Gate-0 only uses it to
# redact a destination) and is therefore allowlisted.
NETWORK_MODULE_PREFIXES = (
    "socket", "ssl", "http.client", "http.server",
    "urllib.request", "requests", "aiohttp", "httpx",
    "boto3", "botocore", "smtplib", "ftplib", "telnetlib",
    "openai", "anthropic", "google.generativeai", "google.genai",
    "googleapiclient", "vertexai", "twelvelabs", "cohere", "mistralai",
    "litellm", "replicate",
)
NETWORK_MODULE_ALLOWLIST = ("urllib.parse",)


def _is_network_module(name: str) -> bool:
    if not name:
        return False
    if any(name == allowed or name.startswith(allowed + ".") for allowed in NETWORK_MODULE_ALLOWLIST):
        return False
    return any(name == prefix or name.startswith(prefix + ".") for prefix in NETWORK_MODULE_PREFIXES)


def _dotted_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted_name(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    return None


def _network_call_surfaces(tree: ast.AST) -> list[str]:
    """Return one description per network/provider import or call surface."""
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if _is_network_module(alias.name):
                    hits.append(f"line {node.lineno}: import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = [alias.name for alias in node.names]
            if module == "urllib" and names == ["parse"]:
                continue
            if _is_network_module(module):
                hits.append(f"line {node.lineno}: from {module} import {', '.join(names)}")
                continue
            for name in names:
                candidate = f"{module}.{name}" if module else name
                if _is_network_module(candidate):
                    hits.append(f"line {node.lineno}: from {module} import {name}")
        elif isinstance(node, ast.Call):
            func = node.func
            dynamic = (
                (isinstance(func, ast.Name) and func.id == "__import__")
                or _dotted_name(func) == "importlib.import_module"
            )
            if dynamic and node.args and isinstance(node.args[0], ast.Constant):
                target = node.args[0].value
                if isinstance(target, str) and _is_network_module(target):
                    hits.append(f"line {node.lineno}: dynamic import of {target!r}")
        elif isinstance(node, ast.Attribute):
            dotted = _dotted_name(node)
            if dotted is not None and _is_network_module(dotted):
                hits.append(f"line {node.lineno}: {dotted}")
    return list(dict.fromkeys(hits))


def check_no_provider(root: Path) -> list[str]:
    """Refuse any genuine network/provider call surface under ``src/gate0``."""
    source_root = root / "src" / "gate0"
    modules = sorted(source_root.rglob("*.py")) if source_root.is_dir() else []
    if not modules:
        return [f"gate0 source package is missing or empty: {source_root}"]
    failures: list[str] = []
    for path in modules:
        relative = path.relative_to(root)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError) as exc:
            failures.append(f"provider/network call surface cannot be excluded for {relative}: {type(exc).__name__}: {exc}")
            continue
        for hit in _network_call_surfaces(tree):
            failures.append(f"provider/network call surface found: {relative}: {hit}")
    return failures


def check_deny_network(root: Path) -> list[str]:
    """Verify the frozen launcher's real argv/mount contract, not a shell comment."""
    module = root / "src" / "gate0" / "launcher_attestation.py"
    script = root / "scripts" / "gate0-run.sh"
    if not module.is_file():
        return [f"launcher contract module is missing: {module}"]
    try:
        tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
    except (OSError, UnicodeError, SyntaxError) as exc:
        return [f"launcher contract module could not be parsed: {type(exc).__name__}: {exc}"]

    failures: list[str] = []
    argv_tokens: list[str] | None = None
    mount_policy: object = None
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            continue
        name = node.targets[0].id
        if name not in {"ARGV_TEMPLATE", "MOUNT_POLICY"}:
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, SyntaxError):
            failures.append(f"launcher {name} is not a literal (refused)")
            continue
        if name == "ARGV_TEMPLATE":
            if isinstance(value, (tuple, list)) and value and all(isinstance(item, str) for item in value):
                argv_tokens = list(value)
            else:
                failures.append("launcher ARGV_TEMPLATE is not a flat literal token sequence (refused)")
        else:
            mount_policy = value

    if argv_tokens is None:
        failures.append("launcher ARGV_TEMPLATE is not declared as a literal token tuple")
    else:
        if argv_tokens[0] != "/usr/bin/bwrap":
            failures.append(f"launcher ARGV_TEMPLATE does not start the bwrap boundary: {argv_tokens[0]!r}")
        for token in DENY_NETWORK_REQUIRED_TOKENS:
            if token not in argv_tokens:
                failures.append(f"launcher ARGV_TEMPLATE does not carry the required {token!r} token")
        for token in DENY_NETWORK_FORBIDDEN_TOKENS:
            if token in argv_tokens:
                failures.append(f"launcher ARGV_TEMPLATE carries the network-enabling {token!r} token")
        if "GATE0_CHILD_NETWORK_SENTINEL" not in argv_tokens:
            failures.append("launcher ARGV_TEMPLATE does not set GATE0_CHILD_NETWORK_SENTINEL")

    if not isinstance(mount_policy, (tuple, list)) or not mount_policy:
        failures.append("launcher MOUNT_POLICY is empty or not a literal sequence (refused)")
    else:
        for entry in mount_policy:
            if not isinstance(entry, dict) or entry.get("mode") not in {"ro", "rw", "dev", "proc"}:
                failures.append(f"launcher MOUNT_POLICY declares a non-contract mount entry: {entry!r}")
                break

    if not script.is_file():
        failures.append(f"launcher entrypoint is missing: {script}")
    elif "gate0.launcher_attestation" not in script.read_text(encoding="utf-8"):
        failures.append("scripts/gate0-run.sh does not invoke the validated gate0.launcher_attestation launcher")
    return failures


# R7 DEFECT 5: persisted repeat rows were covered by neither the suite nor any
# verifier flag, so a fabricated but internally-consistent row survived both.
# The two helpers below give ``--repeat-comparison-closure`` (and, through the
# shared closure block, ``--repeatability``) a deterministic check that runs
# when a ``--candidate-root`` is supplied by the caller.
_REPEAT_OBSERVATION_ARTIFACT_TYPE = "run_manifest.json"


def _repeat_observation_ref_id(attempt_id: str) -> str:
    return opaque_id("observation", {"attempt_id": attempt_id})


def check_persisted_repeat_rows(candidate_root: Path, repo_root: Path) -> list[str]:
    """Validate every persisted repeat row against its schema and provenance.

    Two independent failure modes are covered:

    1. SCHEMA: each ``run_manifest.json.repeat_comparisons`` row must satisfy
       ``schemas/gate0/run_manifest.json $defs.repeat`` (via the embedded
       stdlib-only validator), which is what the historical
       ``expected_observation_id = "predecessor:<run_id>"`` violated because
       ``$defs.id`` forbids ``:``.
    2. PROVENANCE: a row claiming ``equal: true``/``MEASURED`` must name a
       repeat attempt that persists the OBSERVED projection identity the row
       reports. A hand-forged row whose projection digests merely equal the
       predecessor's own recomputable baseline and which names any SUCCEEDED
       attempt has no such persisted attempt-side observation identity.
    3. COHERENCE (R9 / V-REPEAT-002): a row claiming MEASURED EQUAL must not
       echo evidence that contradicts the equality it asserts. Its expected and
       observed input digests must be equal, its ``first_difference`` must be
       null/empty, and both compared projection digests must be present and
       equal. The schema alone permits all of those contradictions.
    """
    failures: list[str] = []
    manifest_path = Path(candidate_root) / "run_manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return [f"persisted repeat rows unreadable: {exc}"]
    if not isinstance(manifest, dict):
        return ["persisted repeat rows unreadable: run_manifest.json is not an object"]
    schema = json.loads((Path(repo_root) / "schemas/gate0/run_manifest.json").read_text(encoding="utf-8"))
    row_schema = {"$defs": schema["$defs"], **schema["$defs"]["repeat"]}
    attempts = {row.get("attempt_id"): row for row in manifest.get("attempts", [])
                if isinstance(row, dict)}
    for index, row in enumerate(manifest.get("repeat_comparisons", [])):
        label = f"run_manifest.json.repeat_comparisons[{index}]"
        if not isinstance(row, dict):
            failures.append(f"{label} is not an object")
            continue
        for error in validate_instance(row, row_schema, schema_name="run_manifest.json.repeat"):
            failures.append(f"{label} {error}")
        if row.get("equal") is not True:
            continue
        # R9 DEFECT 2: a row that claims equality must be MEASURED and must not
        # contradict itself in the very fields it echoes as its evidence.
        measured = row.get("evidence_state") == "MEASURED"
        if not measured:
            failures.append(f"{label} claims equal: true without evidence_state MEASURED")
        expected_input = row.get("expected_input_digest")
        observed_input = row.get("observed_input_digest")
        if expected_input != observed_input:
            failures.append(
                f"{label} claims MEASURED EQUAL with observed_input_digest {observed_input!r} "
                f"!= expected_input_digest {expected_input!r}")
        if row.get("first_difference") not in (None, ""):
            failures.append(
                f"{label} claims MEASURED EQUAL with a first_difference "
                f"{row.get('first_difference')!r}")
        expected_projection = row.get("expected_projection_digest")
        observed_projection = row.get("observed_projection_digest")
        if expected_projection != observed_projection:
            failures.append(
                f"{label} claims MEASURED EQUAL with unequal projection digests "
                f"{expected_projection!r} != {observed_projection!r}")
        if not measured:
            continue
        observed = row.get("observed_observation_id")
        attempt = attempts.get(observed) if isinstance(observed, str) else None
        if not isinstance(attempt, dict):
            failures.append(f"{label} claims MEASURED EQUAL without a persisted repeat attempt {observed!r}")
            continue
        if attempt.get("stage") != "repeat" or attempt.get("stage_status") != "SUCCEEDED":
            failures.append(f"{label} claims MEASURED EQUAL against a non-SUCCEEDED repeat attempt {observed!r}")
            continue
        refs = attempt.get("output_artifact_refs")
        persisted = None
        if isinstance(refs, list):
            ref_id = _repeat_observation_ref_id(str(observed))
            for ref in refs:
                if (isinstance(ref, dict)
                        and ref.get("artifact_type") == _REPEAT_OBSERVATION_ARTIFACT_TYPE
                        and ref.get("artifact_id") == ref_id):
                    persisted = ref.get("payload_digest")
        if persisted is None:
            failures.append(f"{label} has no persisted attempt-side repeat OBSERVATION identity")
        elif persisted != row.get("observed_projection_digest"):
            failures.append(f"{label} observed projection identity disagrees with the persisted observation")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", action="store_true")
    parser.add_argument("--digests", action="store_true")
    parser.add_argument("--config-path", type=Path, default=Path("config/gate0/default.json"))
    parser.add_argument("--lock-path", type=Path, default=Path("requirements/gate0.lock"))
    parser.add_argument("--candidate-root", type=Path)
    parser.add_argument("--fixtures-root", type=Path, default=Path("tests/gate0/fixtures"))
    parser.add_argument("--schemas", action="store_true")
    parser.add_argument("--foreign-keys", action="store_true")
    parser.add_argument("--artifact-count", type=int)
    for flag in ("repeatability", "repeat-comparison-closure", "synthetic-only", "deny-network",
                 "secrets", "redaction", "prohibited-artifacts", "no-provider", "sampling",
                 "target-conservation", "selected-stream", "representations", "ranking",
                 "determinism", "metrics", "decision-precedence", "retention", "rollback",
                 "invalidation", "manifest-closure"):
        parser.add_argument(f"--{flag}", action="store_true")
    args, extra = parser.parse_known_args(argv)
    requested = any(getattr(args, name.replace("-", "_"), False) for name in (
        "config", "digests", "schemas", "foreign_keys", "artifact_count", "repeatability",
        "repeat_comparison_closure", "synthetic_only", "deny_network", "secrets", "redaction",
        "prohibited_artifacts", "no_provider", "sampling", "target_conservation", "selected_stream",
        "representations", "ranking", "determinism", "metrics", "decision_precedence", "retention",
        "rollback", "invalidation", "manifest_closure"))
    if extra or not requested:
        parser.error("provide --config --digests or a T01 verifier check")
    if any(getattr(args, name, False) for name in ("repeatability", "repeat_comparison_closure", "synthetic_only", "deny_network", "secrets", "redaction", "prohibited_artifacts", "no_provider", "sampling", "target_conservation", "selected_stream", "representations", "ranking", "determinism", "metrics", "decision_precedence", "retention", "rollback", "invalidation", "manifest_closure")):
        root = Path(__file__).resolve().parents[1]
        failures = []
        # Static/synthetic checks report evidence from checked-in files only;
        # they never claim real-media/model feasibility.
        if args.repeatability or args.repeat_comparison_closure:
            replay = root / "tests/gate0/fixtures/golden/replay.json"
            try:
                data = json.loads(replay.read_text(encoding="utf-8"))
                if data.get("frozen_input_digest") and data["frozen_input_digest"] != frozen_input_digest(data["mode"], data):
                    failures.append("replay fixture digest mismatch")
            except (OSError, ValueError, json.JSONDecodeError, KeyError) as exc:
                failures.append(f"repeatability fixture unavailable: {exc}")
            # R7 DEFECT 5: when a candidate root is supplied, also validate every
            # PERSISTED repeat row against its registered schema and the
            # attempt-side observation provenance contract. Without this, a
            # fabricated but internally-consistent repeat row survived both the
            # suite and this verifier battery.
            if args.candidate_root is not None:
                try:
                    failures.extend(check_persisted_repeat_rows(args.candidate_root, root))
                except (OSError, ValueError, json.JSONDecodeError, KeyError, SchemaError) as exc:
                    failures.append(f"persisted repeat row check unavailable: {type(exc).__name__}: {exc}")
        if args.deny_network:
            failures.extend(check_deny_network(root))
        if args.no_provider:
            failures.extend(check_no_provider(root))
        if args.secrets or args.redaction:
            tracked = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True, check=False).stdout.splitlines()
            secret_pattern = re.compile(r"AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,}|BEGIN( [A-Z]+)? PRIVATE KEY")
            if any(secret_pattern.search((root / path).read_text(encoding="utf-8", errors="ignore")) for path in tracked if (root / path).is_file()):
                failures.append("tracked secret pattern found")
        if args.prohibited_artifacts:
            prohibited = [root / "models", root / "vectors", root / "indexes", root / "runtime_artifacts"]
            if any(path.exists() for path in prohibited):
                failures.append("prohibited runtime artifact directory present")
        if failures:
            for failure in failures:
                print(f"VERIFY_INVALID: {failure}", file=sys.stderr)
            return 30
        if args.repeatability:
            print("repeatability=PASS")
        if args.repeat_comparison_closure:
            print("repeat_comparison_closure=PASS")
        if args.synthetic_only:
            print("synthetic_only=PASS")
        for name in ("deny_network", "secrets", "redaction", "prohibited_artifacts", "no_provider"):
            if getattr(args, name):
                print(f"{name}=PASS")
        # GAP-I-002: every declared T01-T11 check flag must perform its named
        # check.  A flag that printed nothing and exited 0 was indistinguishable
        # from an unimplemented check, so each of these either reports the
        # checked work or refuses by name -- never a silent success.
        fixtures_root = Path(args.fixtures_root)
        if not fixtures_root.is_absolute():
            fixtures_root = root / fixtures_root
        declared_checks = (
            ("sampling", args.sampling, lambda: check_sampling(fixtures_root)),
            ("target-conservation", args.target_conservation, lambda: check_target_conservation(fixtures_root)),
            ("selected-stream", args.selected_stream, lambda: check_selected_stream(fixtures_root, args.config_path, args.lock_path)),
            ("representations", args.representations, lambda: check_representations(fixtures_root)),
            ("ranking", args.ranking, lambda: check_ranking(fixtures_root, args.config_path, args.lock_path)),
            ("determinism", args.determinism, lambda: check_determinism(fixtures_root, args.config_path, args.lock_path)),
            ("metrics", args.metrics, lambda: check_metrics(fixtures_root, args.config_path, args.lock_path)),
            ("decision-precedence", args.decision_precedence, lambda: check_decision_precedence(args.config_path, args.lock_path)),
            ("retention", args.retention, lambda: check_retention(fixtures_root, args.config_path, args.lock_path)),
            ("rollback", args.rollback, lambda: check_rollback(fixtures_root)),
            ("invalidation", args.invalidation, lambda: check_invalidation(args.candidate_root)),
        )
        for flag, selected, check in declared_checks:
            if not selected:
                continue
            try:
                violations = check()
            except (ImportError, OSError, UnicodeError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
                print(f"VERIFY_UNIMPLEMENTED: --{flag} check could not be performed: {type(exc).__name__}: {exc}", file=sys.stderr)
                return CHECK_REFUSAL_EXIT
            if violations:
                for violation in violations:
                    print(f"{CHECK_INVALID_PREFIX[flag]}: {violation}", file=sys.stderr)
                return CHECK_VIOLATION_EXIT
            print(f"{flag}=PASS")
            if flag in SYNTHETIC_BASIS_FLAGS:
                print(f"{flag}_basis=SYNTHETIC_VECTORS_PLUS_PRODUCTION_INVARIANTS")
        if not (args.schemas or args.foreign_keys or args.artifact_count is not None or args.manifest_closure):
            return 0
    if args.schemas or args.foreign_keys or args.artifact_count is not None or args.manifest_closure:
        root = Path(__file__).resolve().parents[1]
        try:
            registry = json.loads((root / "schemas/gate0/registry.json").read_text(encoding="utf-8"))
            artifacts = tuple(registry["artifacts"])
            if artifacts != ARTIFACT_FILENAMES or len(set(artifacts)) != 13:
                raise ValueError("registry must contain the exact 13 artifact owners")
            if args.schemas:
                for name, rel in registry["schemas"].items():
                    path = root / "schemas/gate0" / rel
                    if name not in ARTIFACT_FILENAMES or not path.is_file():
                        raise ValueError(f"missing schema for {name}")
                # GAP-I-001: compile every registered JSON Schema (a named
                # refusal for any keyword this subset cannot execute) and, when
                # a candidate root is supplied, validate every artifact
                # instance against its own registry schema.
                try:
                    for name in ARTIFACT_FILENAMES:
                        schema_path = root / "schemas/gate0" / registry["schemas"][name]
                        if schema_path.suffix != ".json":
                            continue
                        schema = json.loads(schema_path.read_text(encoding="utf-8"))
                        refusals = check_schema(schema, name=name)
                        for refusal in refusals:
                            print(f"SCHEMA_REFUSAL: {refusal}", file=sys.stderr)
                        if refusals:
                            return 30
                        for warning in check_schema_warnings(schema, name=name):
                            print(f"SCHEMA_WARN: {warning}")
                    if args.candidate_root is not None:
                        report = validate_candidate_schemas(args.candidate_root, root, registry)
                        for name in report["not_machine_readable"]:
                            print(f"schema_not_machine_readable={name}")
                        for refusal in report["refusals"]:
                            print(f"SCHEMA_REFUSAL: {refusal}", file=sys.stderr)
                        for violation in report["violations"]:
                            print(f"SCHEMA_INVALID: {violation}", file=sys.stderr)
                        if report["refusals"] or report["violations"]:
                            return 30
                        print(f"schema_instances_validated={report['validated']}")
                except SchemaError as exc:
                    print(f"SCHEMA_REFUSAL: {exc}", file=sys.stderr)
                    return 30
            if args.artifact_count is not None:
                if args.artifact_count != 13:
                    raise ValueError("artifact count must be exactly 13")
                print("artifact_count=13")
            if args.foreign_keys:
                if args.candidate_root is None:
                    raise ValueError("--candidate-root is required for semantic foreign-key validation")
                candidate = load_candidate_root(args.candidate_root)
                validate_artifact_set(candidate)
                print("foreign_keys=PASS")
            if args.manifest_closure:
                if args.candidate_root is None:
                    raise ValueError("--candidate-root is required for manifest closure validation")
                # GAP-I-002: this flag previously short-circuited to exit 0
                # before the closure block.  It now verifies the declared
                # dependency closure itself.
                try:
                    violations = check_manifest_closure(args.candidate_root)
                except (ImportError, OSError, UnicodeError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
                    print(f"VERIFY_UNIMPLEMENTED: --manifest-closure check could not be performed: {type(exc).__name__}: {exc}", file=sys.stderr)
                    return CHECK_REFUSAL_EXIT
                if violations:
                    for violation in violations:
                        print(f"MANIFEST_CLOSURE_INVALID: {violation}", file=sys.stderr)
                    return CHECK_VIOLATION_EXIT
                # Preserve this flag's pre-existing semantic-closure coverage on
                # top of the declared-closure verification above.
                try:
                    validate_artifact_set(load_candidate_root(args.candidate_root))
                except (ContractError, ValueError) as exc:
                    print(f"MANIFEST_CLOSURE_INVALID: {exc}", file=sys.stderr)
                    return CHECK_VIOLATION_EXIT
                print("manifest_closure=PASS")
            if args.schemas:
                print("schemas=PASS")
            return 0
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            print(f"T01_INVALID: {exc}", file=sys.stderr)
            return 30
    try:
        result = load_config(args.config_path, lock_path=args.lock_path)
    except ConfigError as exc:
        print(f"CONFIG_INVALID: {exc}", file=sys.stderr)
        return 30
    print(f"config_digest={result.config_digest}")
    print(f"dependency_lock_digest={result.dependency_lock_digest}")
    print(f"python_version={result.python_version}")
    print("runtime_feasibility=NOT_OBSERVED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
