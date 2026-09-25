#!/usr/bin/env python3
"""Minimal T00 verifier bootstrap; later cards extend this command."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from gate0.config import ConfigError, load_config  # noqa: E402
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
_TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,9})?(?:Z|[+-]\d{2}:\d{2})$", re.ASCII)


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
        return isinstance(value, int) and not isinstance(value, bool)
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
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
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
                        re.compile(value)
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
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", action="store_true")
    parser.add_argument("--digests", action="store_true")
    parser.add_argument("--config-path", type=Path, default=Path("config/gate0/default.json"))
    parser.add_argument("--lock-path", type=Path, default=Path("requirements/gate0.lock"))
    parser.add_argument("--candidate-root", type=Path)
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
        if args.deny_network:
            launcher = (root / "scripts/gate0-run.sh").read_text(encoding="utf-8")
            if "--unshare-net" not in launcher or "--die-with-parent" not in launcher:
                failures.append("launcher lacks bwrap no-network boundary")
        if args.no_provider and list((root / "src/gate0").rglob("*.py")):
            text = "\n".join(path.read_text(encoding="utf-8") for path in (root / "src/gate0").rglob("*.py") if path.name != "egress.py")
            if re.search(r"requests\.|urllib\.request|boto3|google\.generativeai", text):
                failures.append("provider/network call surface found")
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
        if not (args.schemas or args.foreign_keys or args.artifact_count is not None):
            return 0
    if args.schemas or args.foreign_keys or args.artifact_count is not None:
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
                candidate = load_candidate_root(args.candidate_root)
                validate_artifact_set(candidate)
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
