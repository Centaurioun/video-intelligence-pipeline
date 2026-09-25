"""Independent fail-closed Gate-1 verifier.

The verifier re-parses persisted artifacts and recomputes semantic results with its own
formulas. It never calls runner orchestration or producer finalisation entry points
(``gate1.ranking.rank``, ``gate1.evaluation.evaluate``, ``gate1.synthetic``), and it never
trusts a producer-supplied report, conclusion, or aggregate.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .accounting import AttemptRecord, FrozenPopulation, UnitDisposition, account_units
from .artifacts import ARTIFACT_MANIFEST_PATH, load_closed_run, synthetic_v1_registry, validate_registry
from .canonical import canonical_json_loads, sha256_hex
from .comparison import ComparisonSpec, PinnedControls, TreatmentAxis, validate_comparison
from .descriptors import validate_descriptor, validate_envelope
from .errors import ErrorCode, Gate1Error
from .splits import FrozenSplit, SourceRecord, SourceRelation, validate_split
from .types import (
    AttemptId,
    ExecutionStatus,
    ByteIdentity,
    Disposition,
    ExecutionStatus,
    LeakageGroupId,
    SourceOccurrenceId,
    SourceRevisionId,
    UnitId,
)

_SYNTHETIC_MODE = "SYNTHETIC"
_EVIDENCE_CLASSES = frozenset(
    {"MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"}
)
_PRE_EVALUATION_ARTIFACTS = (
    "ranking_inputs.jsonl",
    "candidate_outputs.jsonl",
    "arm_outputs.jsonl",
    "ranked_outputs.jsonl",
)
_LABEL_TERMS = ("gold", "label", "judgment", "judgement", "reviewer", "adjudication", "metric", "report")
# Closed payload shapes taken from the shipped schemas; the verifier enforces them on the
# read path so an artifact's own declared closure has force independently of the manifest digest.
_FROZEN_POPULATION_SCHEMA_VERSION = "gate1.frozen_population.v1"
_FROZEN_POPULATION_KEYS = frozenset(
    {"schema_version", "quality_unit_ids", "operational_unit_ids", "digest"}
)
_UNIT_DISPOSITION_KEYS = frozenset(
    {"unit_id", "disposition", "attempts", "terminal_attempt_id", "reason"}
)
_UNIT_DISPOSITION_REQUIRED = frozenset(
    {"unit_id", "disposition", "attempts", "terminal_attempt_id"}
)
_ATTEMPT_KEYS = frozenset({"attempt_id", "execution_status", "reason"})
_REAL_CLAIM_TERMS = ("real_performance", "provider_result", "superiority", "winner", "promotion")
_CLAIM_TERMS = ("winner", "promoted", "promotion", "superior")
# Verifier-owned conclusion text: a persisted free-text conclusion must match the
# conclusion derived from the recomputed outcome (plan Task 10: reject free-text conclusions).
_VERIFIER_CONCLUSION = {
    "PASS": "the preregistered decision rule was met",
    "FAIL": "the preregistered decision rule was not met",
    "NO_CONCLUSION": "no benchmark outcome conclusion is available",
}


def _fail(code: str, detail: str = "") -> None:
    raise Gate1Error(ErrorCode(code), detail)


@dataclass(frozen=True, slots=True)
class VerifiedRun:
    """Typed verification result: exact artifact bytes, recomputed report, and manifest."""

    artifact_bytes: Mapping[str, bytes]
    report: Mapping[str, Any]
    manifest: Mapping[str, Any]


def _mapping(value: object, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be a JSON object")
    return value


def _walk(value: object):
    yield value
    if isinstance(value, Mapping):
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _walk(child)


def _walk_keys(value: object):
    if isinstance(value, Mapping):
        for key, child in value.items():
            yield key
            yield from _walk_keys(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from _walk_keys(child)


def _verify_evidence_classes(payloads: Mapping[str, Any]) -> None:
    for path, payload in payloads.items():
        for item in _walk(payload):
            if isinstance(item, Mapping) and "evidence_class" in item:
                if item["evidence_class"] not in _EVIDENCE_CLASSES:
                    _fail("INVALID_EVIDENCE_CLASS", f"{path}: {item['evidence_class']!r}")


def _reject_label_material(path: str, payload: object, unit_ids: frozenset[str]) -> None:
    for key in _walk_keys(payload):
        lowered = str(key).lower()
        if any(term in lowered for term in _LABEL_TERMS):
            _fail("LABEL_FIREWALL_VIOLATION", f"{path}:{key}")
    # Renaming the container cannot hide label material: no pre-evaluation artifact may
    # name an evaluated unit identity, under any key or value.
    for item in tuple(_walk_keys(payload)) + tuple(_walk(payload)):
        if isinstance(item, str) and item in unit_ids:
            _fail("LABEL_FIREWALL_VIOLATION", f"{path}: references evaluated unit {item!r}")


def _verify_result(result: Mapping[str, Any]) -> None:
    mode = result.get("mode")
    if mode != _SYNTHETIC_MODE:
        _fail("MODE_OUT_OF_SCOPE", f"persisted mode {mode!r}")
    if not str(result.get("synthetic_nonclaim", "")).strip():
        _fail("SYNTHETIC_NONCLAIM_VIOLATION", "result.json omits the synthetic nonclaim")
    for key in result:
        if any(term in str(key).lower() for term in _REAL_CLAIM_TERMS):
            _fail("SYNTHETIC_NONCLAIM_VIOLATION", f"{key}: a synthetic run cannot claim real performance")
    # Persisted claim LANGUAGE, not only claim keys, is rejected.
    for key, value in result.items():
        text = str(value).lower()
        if any(term in text for term in _CLAIM_TERMS):
            _fail("SYNTHETIC_NONCLAIM_VIOLATION", f"result.json:{key} claims real standing")


def _verify_payload_versions(payloads, manifest, registry) -> None:
    """T9-1/T12-2: each declared artifact's payload schema_version must match the registry.

    The registry's `schema_version` is the artifact schema identifier; the payload-local
    `schema_version` value is declared separately, so the two cannot drift unnoticed.
    """
    validate_registry(registry)
    for spec in registry.specs:
        expected = spec.payload_schema_version
        if expected is None:
            continue
        payload = manifest if spec.path == ARTIFACT_MANIFEST_PATH else payloads.get(spec.path)
        if not isinstance(payload, Mapping) or payload.get("schema_version") != expected:
            _fail("UNSUPPORTED_SCHEMA_VERSION",
                  f"{spec.path}: payload schema_version must be {expected!r}")


def _verify_descriptors(rows: object, name: str) -> None:
    """T10-3: capability descriptors must satisfy the closed descriptor contract."""
    if not isinstance(rows, list) or not rows:
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be a non-empty list of descriptors")
    for row in rows:
        if not isinstance(row, Mapping):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: descriptor rows must be objects")
        validate_descriptor(dict(row))


def _verify_comparison(projection: Mapping[str, Any], descriptors: object) -> None:
    """T10-3: the persisted comparison must be exactly one varying axis with pinned controls."""
    if not isinstance(descriptors, list) or not descriptors:
        _fail("INVALID_ARTIFACT_PAYLOAD", "capability_descriptors.jsonl is empty")
    allowed = {"schema_version", "comparison_id", "arm_ids", "treatment", "pinned_controls"}
    extra = set(projection) - allowed
    if extra:
        _fail("INVALID_COMPARISON_SPEC", f"comparison.json carries undeclared keys {sorted(extra)}")
    treatment = projection.get("treatment")
    arm_ids = projection.get("arm_ids")
    pins = projection.get("pinned_controls")
    if not isinstance(treatment, Mapping) or not isinstance(arm_ids, list) or not isinstance(pins, Mapping):
        _fail("INVALID_COMPARISON_SPEC", "comparison.json is not a closed comparison document")
    spec = ComparisonSpec(
        str(projection.get("comparison_id", "")),
        tuple(str(arm) for arm in arm_ids),
        TreatmentAxis(str(treatment.get("field", "")), tuple(treatment.get("values", ()))),
        PinnedControls(dict(pins)),
    )
    validate_comparison(spec, [validate_descriptor(dict(row)) for row in descriptors])


def _verify_split(projection: Mapping[str, Any]) -> None:
    members = projection.get("members")
    if not isinstance(members, list) or not members:
        _fail("INVALID_SPLIT_MEMBERSHIP", "source_split.json declares no members")
    records = []
    for member in members:
        identity = member.get("byte_identity")
        records.append(SourceRecord(
            SourceOccurrenceId(member["occurrence_id"]),
            SourceRevisionId(member["revision_id"]),
            None if identity is None else ByteIdentity(
                identity["digest_algorithm"], identity["digest"], identity["byte_count"]),
            tuple(LeakageGroupId(group) for group in member.get("leakage_groups", [])),
            member["split"], member.get("custody", "UNKNOWN"), member.get("canonicality", "UNKNOWN"),
        ))
    relations = tuple(
        SourceRelation(
            SourceOccurrenceId(raw["left"]), SourceOccurrenceId(raw["right"]),
            raw["relation_class"], raw["evidence_class"],
            raw.get("threshold"), raw.get("review_rule"), None,
        )
        for raw in projection.get("relations", [])
    )
    validate_split(FrozenSplit(tuple(records)), relations)


def _frozen_population(projection: Mapping[str, Any]) -> FrozenPopulation:
    # The shipped frozen_population.v1 schema is closed: additionalProperties is false and
    # required equals properties. Enforce that declared shape here, so an undeclared key
    # cannot ride into a verified run on the manifest digest alone.
    if set(projection) != _FROZEN_POPULATION_KEYS:
        _fail("INVALID_ARTIFACT_PAYLOAD",
              "frozen_population.json keys must be exactly " + repr(sorted(_FROZEN_POPULATION_KEYS)))
    if projection.get("schema_version") != _FROZEN_POPULATION_SCHEMA_VERSION:
        _fail("UNSUPPORTED_SCHEMA_VERSION", "frozen_population.json schema_version")
    quality = _unit_members(projection.get("quality_unit_ids"), "quality_unit_ids")
    operational = _unit_members(projection.get("operational_unit_ids"), "operational_unit_ids")
    digest = sha256_hex({
        "schema_version": _FROZEN_POPULATION_SCHEMA_VERSION,
        "quality_unit_ids": [unit.value for unit in quality],
        "operational_unit_ids": [unit.value for unit in operational],
    })
    if projection.get("digest") != digest:
        _fail("FROZEN_POPULATION", "frozen population digest does not match its members")
    ids = tuple(sorted((*quality, *operational), key=lambda unit: unit.value))
    return FrozenPopulation(ids, digest, quality, operational, len(quality), len(operational))


def _unit_members(value: object, name: str) -> tuple[UnitId, ...]:
    """A frozen membership list must be a JSON array of non-empty strings."""
    if not isinstance(value, list):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"frozen_population.json {name} must be an array")
    members = []
    for member in value:
        if not isinstance(member, str) or not member:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"frozen_population.json {name} members must be non-empty strings")
        members.append(UnitId(member))
    return tuple(members)


def _attempt_rows(value: object, name: str) -> tuple[AttemptRecord, ...]:
    """Parsed attempt history: every malformed shape is a typed refusal, never a raw error."""
    if not isinstance(value, list):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: attempts must be an array")
    attempts = []
    for attempt in value:
        if not isinstance(attempt, Mapping):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: each attempt must be an object")
        if set(attempt) - _ATTEMPT_KEYS:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: attempt has an undeclared key")
        attempt_id = attempt.get("attempt_id")
        if not isinstance(attempt_id, str) or not attempt_id:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: attempt_id must be a non-empty string")
        status = attempt.get("execution_status")
        if not isinstance(status, str):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: execution_status must be a string")
        try:
            execution_status = ExecutionStatus(status)
        except ValueError:
            _fail("INVALID_EXECUTION_STATUS", f"{name}: {status!r}")
        reason = attempt.get("reason")
        if reason is not None and (not isinstance(reason, str) or not reason):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: attempt reason must be a non-empty string")
        attempts.append(AttemptRecord(AttemptId(attempt_id), execution_status, reason))
    return tuple(attempts)


def _disposition_rows(rows: object, name: str) -> tuple[UnitDisposition, ...]:
    if not isinstance(rows, list):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be JSONL rows")
    parsed = []
    for row in rows:
        if not isinstance(row, Mapping):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: each row must be an object")
        # unit_disposition.v1 declares additionalProperties: false with exactly these keys.
        if set(row) - _UNIT_DISPOSITION_KEYS:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: row has an undeclared key")
        if set(row) < _UNIT_DISPOSITION_REQUIRED:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: row is missing required keys")
        unit_id = row.get("unit_id")
        if not isinstance(unit_id, str) or not unit_id:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: unit_id must be a non-empty string")
        raw_disposition = row.get("disposition")
        if not isinstance(raw_disposition, str):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: disposition must be a string")
        try:
            disposition = Disposition(raw_disposition)
        except ValueError:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: {raw_disposition!r} is not a valid disposition")
        terminal = row.get("terminal_attempt_id")
        if not isinstance(terminal, str) or not terminal:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: terminal_attempt_id must be a non-empty string")
        reason = row.get("reason")
        if reason is not None and (not isinstance(reason, str) or not reason):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: reason must be a non-empty string")
        parsed.append(UnitDisposition(
            UnitId(unit_id), disposition, _attempt_rows(row.get("attempts"), name),
            AttemptId(terminal), reason,
        ))
    return tuple(parsed)


def _recompute_ranking(rows: object, name: str) -> dict[tuple[str, str], list[str]]:
    """Verifier-owned ranking formula: descending score, tie broken by candidate identity."""
    if not isinstance(rows, list):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be JSONL rows")
    expected: dict[tuple[str, str], list[str]] = {}
    for row in rows:
        key = (row["arm_id"], row["query_id"])
        if key in expected:
            _fail("DUPLICATE_RANKING_ROW", f"{name}:{key}")
        scores = row["scores"]
        expected[(row["arm_id"], row["query_id"])] = sorted(
            scores, key=lambda candidate: (-float(scores[candidate]), candidate))
    return expected


def _persisted_ranking(rows: object, name: str) -> dict[tuple[str, str], list[str]]:
    if not isinstance(rows, list):
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be JSONL rows")
    persisted: dict[tuple[str, str], list[str]] = {}
    for row in rows:
        key = (row["arm_id"], row["query_id"])
        if key in persisted:
            _fail("DUPLICATE_RANKING_ROW", f"{name}:{key}")
        persisted[key] = list(row["ranking"])
    return persisted


def _recompute_metric(inputs: Mapping[str, Any]) -> float:
    """Verifier-owned metric formula over the frozen label set; never a producer summary."""
    labels = inputs.get("labels")
    if not isinstance(labels, Mapping) or not labels:
        _fail("INVALID_ARTIFACT_PAYLOAD", "frozen_evaluation_inputs.json declares no labels")
    values = []
    for unit in sorted(labels):
        value = labels[unit]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"label for {unit} must be numeric")
        values.append(float(value))
    return sum(values) / len(values)


def _recompute_outcome(execution_status: object, validity: str, inputs: Mapping[str, Any], metric: float) -> str:
    """Verifier-owned closed state matrix; no producer conclusion is consulted."""
    try:
        status = ExecutionStatus(execution_status)
    except (ValueError, TypeError):
        _fail("INVALID_EXECUTION_STATUS", repr(execution_status))
    if validity == "INVALID_PROTOCOL":
        return "NO_CONCLUSION"
    if status in (ExecutionStatus.NOT_RUN, ExecutionStatus.BLOCKED):
        return "NO_CONCLUSION"
    threshold = float(inputs["threshold"])
    comparison = inputs["comparison"]
    met = metric >= threshold if comparison == ">=" else metric <= threshold
    if status is ExecutionStatus.FAILED:
        return "FAIL"
    return "PASS" if met else "FAIL"


def verify_run(root: Path) -> VerifiedRun:
    """Verify an exact closed run root and recompute its semantics independently."""
    root = Path(root)
    registry = synthetic_v1_registry()
    payloads = load_closed_run(root, registry)
    artifact_bytes = {path: (root / path).read_bytes() for path in registry.expected_paths}
    manifest = _mapping(
        canonical_json_loads((root / ARTIFACT_MANIFEST_PATH).read_bytes()), ARTIFACT_MANIFEST_PATH)

    result = _mapping(payloads["result.json"], "result.json")
    _verify_result(result)
    _verify_evidence_classes(payloads)
    _verify_payload_versions(payloads, manifest, registry)
    _verify_descriptors(payloads["capability_descriptors.jsonl"], "capability_descriptors.jsonl")
    _verify_comparison(_mapping(payloads["comparison.json"], "comparison.json"),
                       payloads["capability_descriptors.jsonl"])
    envelope = _mapping(payloads["evaluation_envelope.json"], "evaluation_envelope.json")
    validate_envelope(dict(envelope), "evaluation")
    _verify_split(_mapping(payloads["source_split.json"], "source_split.json"))

    population = _frozen_population(_mapping(payloads["frozen_population.json"], "frozen_population.json"))
    planned_ids = frozenset(str(unit) for unit in population.ids)
    for path in _PRE_EVALUATION_ARTIFACTS:
        _reject_label_material(path, payloads[path], planned_ids)
    summary = account_units(population, _disposition_rows(payloads["unit_dispositions.jsonl"], "unit_dispositions.jsonl"))

    if _recompute_ranking(payloads["ranking_inputs.jsonl"], "ranking_inputs.jsonl") != _persisted_ranking(
            payloads["ranked_outputs.jsonl"], "ranked_outputs.jsonl"):
        _fail("RECOMPUTATION_MISMATCH", "ranked_outputs.jsonl")
    # Only after the ranking rows are structurally sound: the envelope's claimed ranking
    # digest must be recomputed from those rows, never trusted as a shape-checked value.
    if envelope.get("ranking_artifact_digest") != sha256_hex(payloads["ranked_outputs.jsonl"]):
        _fail("RECOMPUTATION_MISMATCH", "evaluation_envelope.json ranking_artifact_digest")

    inputs = _mapping(payloads["frozen_evaluation_inputs.json"], "frozen_evaluation_inputs.json")
    labels = inputs.get("labels")
    if not isinstance(labels, Mapping) or {str(unit) for unit in labels} != planned_ids:
        _fail("FROZEN_DENOMINATOR_MISMATCH", "labels must name exactly the frozen planned units")
    metric = _recompute_metric(inputs)
    validity = "INVALID_PROTOCOL" if summary.quarantined else "VALID"
    outcome = _recompute_outcome(result.get("execution_status"), validity, inputs, metric)

    report = _mapping(payloads["evaluation_report.json"], "evaluation_report.json")
    if report.get("metric_name") != inputs.get("metric_name") or report.get("metric_value") != metric:
        _fail("RECOMPUTATION_MISMATCH", "evaluation_report.json metric")
    if report.get("outcome") != outcome or report.get("validity") != validity:
        _fail("RECOMPUTATION_MISMATCH", "evaluation_report.json outcome")
    if report.get("conclusion") != _VERIFIER_CONCLUSION[outcome]:
        _fail("RECOMPUTATION_MISMATCH", "evaluation_report.json conclusion is not the derived conclusion")
    for field, expected in (("threshold", float(inputs["threshold"])), ("comparison", inputs["comparison"]),
                            ("label_version", inputs.get("label_version")),
                            ("accounted_units", summary.planned_denominator)):
        if report.get(field) != expected:
            _fail("RECOMPUTATION_MISMATCH", f"evaluation_report.json {field}")
    if result.get("validity") != validity or result.get("outcome") != outcome:
        _fail("RECOMPUTATION_MISMATCH", "result.json outcome")

    verified_report = {
        "execution_status": result.get("execution_status"),
        "validity": validity,
        "outcome": outcome,
        "metric_name": inputs.get("metric_name"),
        "metric_value": metric,
        "accounted_units": summary.planned_denominator,
        "label_version": inputs.get("label_version"),
    }
    return VerifiedRun(dict(artifact_bytes), verified_report, manifest)
