"""Fail-closed Gate-1 artifact, schema, and synthetic-boundary verifier.

Every check raises `VerificationError`. There is no partial acceptance and no
network operation.
"""
from __future__ import annotations

import ast
import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from gate1.artifacts import (
    ARTIFACT_FILENAMES,
    JSONL_ARTIFACTS,
    ENVELOPE_OWNED_FIELDS,
    ArtifactError,
    capability_descriptor_from_payload,
    comparison_contract_from_payload,
    contract_digest,
    derived_run_id,
    descriptor_digest,
    embedding_record_from_payload,
    frozen_protocol_digest,
    judgment_from_payload,
    load_artifact_root,
    policy_decision_from_payload,
    policy_digest,
    ranked_candidate_payload,
)
from gate1.canonical_json import canonical_jsonl
from gate1.contracts.types import BENCHMARK_STATUSES
from gate1.evaluation import evaluate_comparison
from gate1.ranking import rank_arm

_SHA40 = re.compile(r"^[0-9a-f]{40}$")

EXECUTION_MODES = frozenset({"SYNTHETIC", "REAL"})
SYNTHETIC_BACKEND = "NOT_OBSERVED"
GATE0_CONTINUATION_BASE_SHA = "865c55c30147eb5320a80b70344f6201f98332f8"
INVALID_VALIDITY = "INVALID_PROTOCOL"
VALID_VALIDITY = "VALID"

ENVELOPE_REQUIRED_FIELDS = frozenset(
    {
        "record_id",
        "comparison_id",
        "run_id",
        "attempt_id",
        "arm_id",
        "input_refs",
        "consumed_coverage",
        "raw_response_artifact_ref",
        "absence_reason",
        "requested_model",
        "resolved_backend",
        "config_digest",
        "policy_decision_id",
        "provider_status",
        "per_item_errors",
        "wall_time_ms",
    }
)

#: Module roots that would create a provider, network, model, or vector-service path.
FORBIDDEN_IMPORT_ROOTS = frozenset(
    {
        "requests",
        "httpx",
        "aiohttp",
        "urllib",
        "socket",
        "http",
        "openai",
        "anthropic",
        "google",
        "boto3",
        "botocore",
        "torch",
        "transformers",
        "sentence_transformers",
        "qdrant_client",
        "lancedb",
        "numpy",
        "scipy",
    }
)

#: The frozen rebuild input set: the artifacts a ranking can be rebuilt from.
RANKING_INPUT_ARTIFACTS = frozenset(
    {
        "comparison_contract.json",
        "capability_descriptors.jsonl",
        "embedding_results.jsonl",
    }
)

#: Gate-1 schema namespace, resolved relative to the package.
DEFAULT_SCHEMA_ROOT = Path(__file__).resolve().parents[2] / "schemas" / "gate1"

CREDENTIAL_FILENAMES = (".env", ".env.local", ".env.production", "credentials.json")

PROHIBITED_RUNTIME_DIRS = (
    "models",
    "model_weights",
    "media",
    "videos",
    "proxies",
    "renders",
    "qdrant_storage",
    "cache",
    "caches",
    "output",
    "outputs",
)


class VerificationError(ValueError):
    """Raised when a Gate-1 candidate violates a frozen protocol requirement."""


def _require(condition: Any, message: str) -> None:
    if not condition:
        raise VerificationError(message)


# --------------------------------------------------------------------------- #
# Candidate verification
# --------------------------------------------------------------------------- #

def _verify_closure(candidate: Mapping[str, Any]) -> None:
    _require(set(candidate) == set(ARTIFACT_FILENAMES),
             "candidate must contain exactly the ten named artifacts")
    for name in ARTIFACT_FILENAMES:
        if name in JSONL_ARTIFACTS:
            _require(isinstance(candidate[name], list), f"{name} must be a list of records")
            try:
                canonical_jsonl(candidate[name])
            except ValueError as exc:
                raise VerificationError(f"{name} is not canonical JSONL: {exc}") from exc
        else:
            _require(isinstance(candidate[name], Mapping), f"{name} must be a JSON object")


def _verify_digests(candidate: Mapping[str, Any]) -> None:
    manifest = candidate["run_manifest.json"]
    contract = candidate["comparison_contract.json"]
    descriptors = candidate["capability_descriptors.jsonl"]
    policies = candidate["policy_decisions.jsonl"]

    _require(manifest["contract_digest"] == contract_digest(contract),
             "contract_digest does not recompute exactly")
    _require(manifest["descriptor_digest"] == descriptor_digest(descriptors),
             "descriptor_digest does not recompute exactly")
    _require(manifest["policy_digest"] == policy_digest(policies),
             "policy_digest does not recompute exactly")
    _require(
        manifest["frozen_protocol_digest"]
        == frozen_protocol_digest(contract, descriptors, policies, manifest),
        "frozen_protocol_digest does not recompute exactly",
    )
    _require(manifest["run_id"] == derived_run_id(manifest["frozen_protocol_digest"]),
             "run_id must derive from the frozen protocol digest")


def _verify_references(candidate: Mapping[str, Any]) -> None:
    contract = candidate["comparison_contract.json"]
    manifest = candidate["run_manifest.json"]
    descriptors = candidate["capability_descriptors.jsonl"]
    policies = candidate["policy_decisions.jsonl"]
    embeddings = candidate["embedding_results.jsonl"]
    rankings = candidate["ranked_candidates.jsonl"]
    judgments = candidate["judgments.jsonl"]
    report = candidate["benchmark_report.json"]

    policy_ids = {policy["policy_decision_id"] for policy in policies}
    descriptor_by_arm = {descriptor["arm_id"]: descriptor for descriptor in descriptors}
    arm_ids = set(contract["arm_ids"])

    representations_by_arm: dict[str, set[str]] = {arm: set() for arm in arm_ids}
    query_ids: set[str] = set()
    candidate_ids: set[str] = set()

    for row in embeddings:
        envelope = row["envelope"]
        payload = row["payload"]
        arm_id = envelope["arm_id"]
        _require(arm_id in arm_ids, f"embedding envelope arm {arm_id!r} is not a declared arm")
        _require(envelope["comparison_id"] == contract["comparison_id"],
                 "embedding envelope comparison_id does not resolve")
        _require(envelope["run_id"] == manifest["run_id"],
                 "embedding envelope run_id does not resolve to the frozen run")
        _require(envelope["policy_decision_id"] in policy_ids,
                 f"embedding envelope policy {envelope['policy_decision_id']!r} does not resolve")
        descriptor = descriptor_by_arm.get(arm_id)
        _require(descriptor is not None, f"no descriptor for arm {arm_id!r}")
        _require(envelope["resolved_backend"] == descriptor["resolved_backend"],
                 f"envelope/descriptor resolved_backend disagree for arm {arm_id!r}")
        _require(envelope["config_digest"] == descriptor["config_digest"],
                 f"envelope/descriptor config_digest disagree for arm {arm_id!r}")
        _require(envelope["requested_model"] == descriptor["requested_model"],
                 f"envelope/descriptor requested_model disagree for arm {arm_id!r}")
        _require(payload["space_id"] == descriptor["space_id"],
                 f"payload space_id does not match descriptor for arm {arm_id!r}")
        representations_by_arm[arm_id].add(payload["representation_id"])
        if payload["query_id"] is not None:
            query_ids.add(payload["query_id"])
        if payload["candidate_id"] is not None:
            candidate_ids.add(payload["candidate_id"])

    for row in rankings:
        arm_id = row["arm_id"]
        _require(arm_id in arm_ids, f"ranked candidate arm {arm_id!r} is not a declared arm")
        _require(row["representation_id"] in representations_by_arm[arm_id],
                 f"ranked candidate representation {row['representation_id']!r} does not resolve")
        _require(row["space_id"] == descriptor_by_arm[arm_id]["space_id"],
                 f"ranked candidate space does not match descriptor for arm {arm_id!r}")
        _require(row["query_id"] in query_ids,
                 f"ranked candidate query {row['query_id']!r} does not resolve")
        _require(row["candidate_id"] in candidate_ids,
                 f"ranked candidate {row['candidate_id']!r} does not resolve")

    for row in judgments:
        _require(row["query_id"] in query_ids,
                 f"judgment query {row['query_id']!r} does not resolve")
        _require(row["candidate_id"] in candidate_ids,
                 f"judgment candidate {row['candidate_id']!r} does not resolve")

    _require(report["comparison_id"] == contract["comparison_id"],
             "report comparison_id does not resolve")


def _verify_envelope_firewall(candidate: Mapping[str, Any]) -> None:
    for index, row in enumerate(candidate["embedding_results.jsonl"]):
        _require(set(row) == {"envelope", "payload"},
                 f"embedding record {index} must separate envelope and payload exactly")
        envelope = row["envelope"]
        payload = row["payload"]
        missing = ENVELOPE_REQUIRED_FIELDS - set(envelope)
        _require(not missing,
                 f"embedding record {index} envelope is missing {sorted(missing)}")
        overlap = set(payload) & ENVELOPE_OWNED_FIELDS
        _require(not overlap,
                 f"embedding record {index} payload carries envelope-owned fields {sorted(overlap)}")


def _verify_synthetic_boundary(candidate: Mapping[str, Any], mode: str) -> None:
    if mode != "SYNTHETIC":
        return
    for descriptor in candidate["capability_descriptors.jsonl"]:
        _require(descriptor["resolved_backend"] == SYNTHETIC_BACKEND,
                 f"synthetic descriptor {descriptor['arm_id']!r} claims an observed backend")
    for index, row in enumerate(candidate["embedding_results.jsonl"]):
        _require(row["envelope"]["resolved_backend"] == SYNTHETIC_BACKEND,
                 f"synthetic embedding record {index} claims an observed backend")


def _verify_report_status(candidate: Mapping[str, Any]) -> None:
    report = candidate["benchmark_report.json"]
    status = report["benchmark_status"]
    validity = report["validity"]
    _require(status in BENCHMARK_STATUSES,
             f"benchmark_status {status!r} is outside the canonical namespace")
    _require(validity in {VALID_VALIDITY, INVALID_VALIDITY},
             f"validity {validity!r} is not a recognised validity state")
    if validity == INVALID_VALIDITY:
        _require(status == INVALID_VALIDITY,
                 "an invalid protocol can never yield PASS or any outcome status")
    else:
        _require(status != INVALID_VALIDITY,
                 "a valid protocol cannot carry the INVALID_PROTOCOL status")


def _verify_receipt(candidate: Mapping[str, Any], mode: str) -> None:
    manifest = candidate["run_manifest.json"]
    contract = candidate["comparison_contract.json"]
    receipt = candidate["synthetic_receipt.json"]

    for field, expected in (
        ("real_benchmark_executed", False),
        ("provider_calls", 0),
        ("network_egress_bytes", 0),
        ("protected_media_used", False),
        ("model_download_or_change", False),
        ("winner_observed", False),
        ("gate_promotion", False),
        ("real_model_provider_claims", "NOT_OBSERVED"),
    ):
        _require(receipt[field] == expected,
                 f"synthetic receipt must state {field}={expected!r}")

    _require(receipt["execution_mode"] == mode, "receipt execution_mode mismatch")
    _require(receipt["spec_sha"] == manifest["spec_sha"], "receipt spec_sha mismatch")
    _require(receipt["execution_authority_sha"] == manifest["execution_authority_sha"],
             "receipt execution_authority_sha mismatch")
    _require(receipt["canonical_contract_blob"] == manifest["canonical_contract_blob"],
             "receipt canonical_contract_blob mismatch")

    gate0_sha = contract["dependency_refs"].get("gate0_terminal_sha")
    if mode == "SYNTHETIC":
        _require(gate0_sha is None,
                 "synthetic mode must not bind a Gate-0 terminal SHA")
        _require(receipt["gate0_terminal_sha"] is None,
                 "synthetic receipt must not bind a Gate-0 terminal SHA")
        return

    _require(isinstance(gate0_sha, str) and bool(_SHA40.match(gate0_sha)),
             "real mode requires an exact 40-hex Gate-0 terminal receipt SHA")
    _require(gate0_sha != GATE0_CONTINUATION_BASE_SHA,
             "the Gate-0 continuation base can never satisfy the real-execution prerequisite")
    _require(receipt["gate0_terminal_sha"] == gate0_sha,
             "receipt Gate-0 terminal SHA must match the frozen dependency reference")


def _report_payload(report: Any) -> dict[str, Any]:
    return {
        "comparison_id": report.comparison_id,
        "validity": report.validity,
        "benchmark_status": report.benchmark_status,
        "primary_metric_id": report.primary_metric_id,
        "primary_value": report.primary_value,
        "arm_values": dict(report.arm_values),
        "coverage": dict(report.coverage),
        "failure_class": report.failure_class,
        "conclusion": report.conclusion,
    }


def _verify_recomputation(candidate: Mapping[str, Any]) -> None:
    """Recompute the outcome from the frozen inputs and require it to match.

    The frozen protocol digest covers the comparison inputs. Without an
    independent recomputation of the rankings and the report, a self-consistent
    post-freeze forgery of the scientific outcome would otherwise verify. The
    verifier therefore rebuilds both from the stored inputs and judgments and
    refuses any artifact that is not the deterministic result.
    """
    try:
        contract = comparison_contract_from_payload(candidate["comparison_contract.json"])
        records = [embedding_record_from_payload(row)
                   for row in candidate["embedding_results.jsonl"]]
        judgments = tuple(judgment_from_payload(row) for row in candidate["judgments.jsonl"])

        grouped: dict[str, dict[str, dict[str, Any]]] = {}
        for record in records:
            bucket = grouped.setdefault(record.envelope.arm_id, {"query": {}, "candidate": {}})
            kind = record.payload.kind
            key = record.payload.query_id if kind == "query" else record.payload.candidate_id
            if key is None:
                raise VerificationError("an embedding record is missing its query/candidate key")
            bucket[kind][key] = record

        rankings: dict[str, tuple[Any, ...]] = {}
        for arm_id in contract.arm_ids:
            bucket = grouped.get(arm_id, {"query": {}, "candidate": {}})
            candidate_keys = sorted(bucket["candidate"])
            rows: list[Any] = []
            for query_key in sorted(bucket["query"]):
                if not candidate_keys:
                    continue
                rows.extend(
                    rank_arm(
                        bucket["query"][query_key],
                        tuple(bucket["candidate"][key] for key in candidate_keys),
                    )
                )
            rankings[arm_id] = tuple(rows)

        expected_rankings = sorted(
            (ranked_candidate_payload(row) for rows in rankings.values() for row in rows),
            key=lambda row: row["record_id"],
        )
        _require(candidate["ranked_candidates.jsonl"] == expected_rankings,
                 "ranked_candidates.jsonl is not the deterministic ranking of the frozen inputs")

        synthetic_fault = candidate["run_manifest.json"]["synthetic_fault"]
        failures = ({"event_type": "RESOURCE_OPERABILITY"},) if (
            synthetic_fault == "RESOURCE_OPERABILITY"
        ) else ()
        report = evaluate_comparison(
            contract, rankings, judgments, failures, synthetic_fault=synthetic_fault
        )
        _require(candidate["benchmark_report.json"] == _report_payload(report),
                 "benchmark_report.json is not the deterministic evaluation of the "
                 "frozen inputs and judgments")
    except VerificationError:
        raise
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise VerificationError(f"outcome recomputation failed closed: {exc}") from exc


def verify_artifact_set(
    candidate: Mapping[str, Any], *, mode: str, schema_root: Path | None = None
) -> None:
    """Verify one loaded artifact root, failing closed at the first defect."""
    _require(mode in EXECUTION_MODES, f"unknown verification mode {mode!r}")
    _verify_closure(candidate)

    manifest = candidate["run_manifest.json"]
    contract = candidate["comparison_contract.json"]
    _require(manifest["execution_mode"] == mode, "run-manifest execution_mode mismatch")
    _require(contract["execution_mode"] == mode, "contract execution_mode mismatch")

    _verify_instances(candidate, schema_root)
    _verify_digests(candidate)
    _verify_references(candidate)
    _verify_envelope_firewall(candidate)
    _verify_synthetic_boundary(candidate, mode)
    _verify_recomputation(candidate)
    _verify_report_status(candidate)
    _verify_failure_ledger(candidate)
    _verify_receipt(candidate, mode)


def verify_path(path: Path, *, mode: str = "SYNTHETIC") -> None:
    """Load and verify an artifact root on disk."""
    root = Path(path)
    if not root.is_dir():
        raise VerificationError(f"artifact root {root} does not exist")
    try:
        candidate = load_artifact_root(root)
    except ArtifactError as exc:
        raise VerificationError(str(exc)) from exc
    verify_artifact_set(candidate, mode=mode)


# --------------------------------------------------------------------------- #
# Schema and synthetic-boundary verification
# --------------------------------------------------------------------------- #

def _iter_object_schemas(node: Any, path: str = "$"):
    if isinstance(node, dict):
        if node.get("type") == "object":
            yield path, node
        for key, value in node.items():
            if key in {"properties", "patternProperties", "$defs", "definitions"}:
                if isinstance(value, dict):
                    for sub_key, sub_value in value.items():
                        yield from _iter_object_schemas(sub_value, f"{path}.{key}.{sub_key}")
            elif key in {"items", "additionalProperties", "allOf", "anyOf", "oneOf"}:
                if isinstance(value, list):
                    for index, sub_value in enumerate(value):
                        yield from _iter_object_schemas(sub_value, f"{path}.{key}[{index}]")
                else:
                    yield from _iter_object_schemas(value, f"{path}.{key}")


def verify_schemas(schema_root: Path) -> None:
    """Verify the Gate-1 schema namespace closure and registry integrity."""
    root = Path(schema_root)
    registry_path = root / "registry.json"
    _require(registry_path.is_file(), f"missing schema registry at {registry_path}")
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    _require(registry.get("schema_version") == "gate1.v1", "unexpected schema_version")
    _require(set(registry.get("artifacts", ())) == set(ARTIFACT_FILENAMES),
             "registry artifacts must be exactly the ten artifact owners")

    for artifact in registry["artifacts"]:
        schema_name = registry["schemas"][artifact]
        schema_path = root / schema_name
        _require(schema_path.is_file(), f"missing schema {schema_name} for {artifact}")
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        _require(schema.get("required"), f"{artifact} schema declares no required fields")
        object_schemas = list(_iter_object_schemas(schema))
        _require(object_schemas, f"{artifact} schema declares no object type")
        for path, node in object_schemas:
            if "properties" in node:
                _require(node.get("additionalProperties") is False,
                         f"{artifact} object schema {path} is not closed")
            else:
                _require("additionalProperties" in node,
                         f"{artifact} map schema {path} must declare additionalProperties")


def verify_synthetic_only(repo_root: Path) -> None:
    """Static scan proving the synthetic surface has no provider/model path.

    Imports are parsed with `ast`, so `from x import y`, `import x.y`, and
    literal-argument dynamic imports are all detected rather than only the
    literal `import x` spelling.
    """
    root = Path(repo_root)
    source_root = root / "src" / "gate1"
    if source_root.is_dir():
        for source in sorted(source_root.rglob("*.py")):
            text = source.read_text(encoding="utf-8")
            try:
                tree = ast.parse(text, filename=str(source))
            except SyntaxError as exc:
                raise VerificationError(f"{source} is not valid Python: {exc}") from exc
            hits = sorted(_import_roots(tree) & FORBIDDEN_IMPORT_ROOTS)
            _require(not hits, f"{source} imports forbidden modules {hits}")
    for name in CREDENTIAL_FILENAMES:
        _require(not (root / name).exists(), f"credential file {name} must not be present")
    for name in PROHIBITED_RUNTIME_DIRS:
        _require(not (root / name).exists(),
                 f"prohibited runtime directory {name} must not be present")


def _import_roots(tree: ast.AST) -> set[str]:
    """Collect every imported module root, including literal dynamic imports."""
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                roots.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call):
            func = node.func
            if isinstance(func, ast.Attribute):
                name = func.attr
            elif isinstance(func, ast.Name):
                name = func.id
            else:
                continue
            if name in {"import_module", "__import__"} and node.args:
                argument = node.args[0]
                if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                    roots.add(argument.value.split(".")[0])
    return roots


# --------------------------------------------------------------------------- #
# Dependency-free schema instance validation
# --------------------------------------------------------------------------- #

_TYPE_CHECKS = {
    "object": lambda value: isinstance(value, Mapping),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
    "number": lambda value: isinstance(value, (int, float)) and not isinstance(value, bool),
    "boolean": lambda value: isinstance(value, bool),
    "null": lambda value: value is None,
}


def _matches_type(value: Any, types: Sequence[str]) -> bool:
    return any(_TYPE_CHECKS.get(name, lambda _value: True)(value) for name in types)


def _validate_instance(schema: Any, instance: Any, path: str) -> None:
    """Validate one instance against the subset of JSON Schema these schemas use."""
    if not isinstance(schema, Mapping):
        return
    if "const" in schema:
        _require(instance == schema["const"], f"{path} must equal {schema['const']!r}")
    if "enum" in schema:
        _require(instance in schema["enum"], f"{path} must be one of {schema['enum']}")

    declared = schema.get("type")
    if declared is not None:
        types = declared if isinstance(declared, list) else [declared]
        _require(_matches_type(instance, types), f"{path} must be of type {types}")
        if instance is None:
            return

    if isinstance(instance, Mapping):
        for required in schema.get("required", ()):
            _require(required in instance, f"{path} is missing required field {required!r}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False and properties:
            extra = sorted(set(instance) - set(properties))
            _require(not extra, f"{path} declares undeclared fields {extra}")
        for key, subschema in properties.items():
            if key in instance:
                _validate_instance(subschema, instance[key], f"{path}.{key}")
        extra_schema = schema.get("additionalProperties")
        if isinstance(extra_schema, Mapping):
            for key, value in instance.items():
                if key not in properties:
                    _validate_instance(extra_schema, value, f"{path}.{key}")

    if isinstance(instance, list):
        items = schema.get("items")
        if isinstance(items, Mapping):
            for index, item in enumerate(instance):
                _validate_instance(items, item, f"{path}[{index}]")
        if "minItems" in schema:
            _require(len(instance) >= schema["minItems"], f"{path} has too few items")
        if "maxItems" in schema:
            _require(len(instance) <= schema["maxItems"], f"{path} has too many items")
        if schema.get("uniqueItems"):
            fingerprints = {json.dumps(item, sort_keys=True, default=str) for item in instance}
            _require(len(fingerprints) == len(instance), f"{path} items must be unique")

    if isinstance(instance, str):
        if "minLength" in schema:
            _require(len(instance) >= schema["minLength"], f"{path} is shorter than minLength")
        if "pattern" in schema:
            _require(re.match(schema["pattern"], instance) is not None,
                     f"{path} does not match pattern {schema['pattern']}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema:
            _require(instance >= schema["minimum"], f"{path} is below the declared minimum")


def _verify_instances(candidate: Mapping[str, Any], schema_root: Path | None = None) -> None:
    """Apply the Gate-1 schemas to the artifact instances (no external dependency)."""
    root = DEFAULT_SCHEMA_ROOT if schema_root is None else Path(schema_root)
    registry_path = root / "registry.json"
    _require(registry_path.is_file(), f"missing schema registry at {registry_path}")
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    _require(set(registry.get("artifacts", ())) == set(ARTIFACT_FILENAMES),
             "registry artifacts must be exactly the ten artifact owners")
    for artifact in ARTIFACT_FILENAMES:
        schema = json.loads(
            (root / registry["schemas"][artifact]).read_text(encoding="utf-8")
        )
        instance = candidate[artifact]
        if artifact in JSONL_ARTIFACTS:
            for index, row in enumerate(instance):
                _validate_instance(schema, row, f"{artifact}[{index}]")
        else:
            _validate_instance(schema, instance, artifact)


def _verify_failure_ledger(candidate: Mapping[str, Any]) -> None:
    """The failure/omission ledger must be run-bound and agree with the report."""
    manifest = candidate["run_manifest.json"]
    contract = candidate["comparison_contract.json"]
    report = candidate["benchmark_report.json"]
    ledger = candidate["failure_ledger.json"]

    _require(ledger["run_id"] == manifest["run_id"],
             "failure ledger run_id does not resolve to the frozen run")
    _require(ledger["comparison_id"] == contract["comparison_id"],
             "failure ledger comparison_id does not resolve")
    _require(set(manifest["ranking_input_artifacts"]) == RANKING_INPUT_ARTIFACTS,
             "ranking_input_artifacts must name exactly the frozen rebuild inputs")

    if report["validity"] == INVALID_VALIDITY:
        return
    if report.get("failure_class") == "RESOURCE_OPERABILITY":
        _require(ledger["event_type"] == "RESOURCE_OPERABILITY",
                 "a resource failure must be recorded in the failure ledger")
    else:
        _require(ledger["event_type"] != "RESOURCE_OPERABILITY",
                 "the ledger records a resource failure the report does not")
