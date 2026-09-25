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
from . import schema_validator
from .splits import FrozenSplit, RelationDeclaration, SourceRecord, SourceRelation, validate_split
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
_SYNTHETIC_FIXTURE_KIND = "SYNTHETIC"
# Provider statuses that assert an actual provider invocation. Under a synthetic claim
# class they are fabricated observations; UNSUPPORTED asserts no invocation and stays legal.
_SYNTHETIC_FORBIDDEN_PROVIDER_STATUS = frozenset({"SUCCESS", "PARTIAL", "FAILED", "ESCALATED"})
_SYNTHETIC_NONCLAIM = (
    "synthetic fixture only; no real capability, provider, runtime, corpus, or benchmark claim"
)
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
# The closed decision-rule vocabulary. Any other operator is a protocol defect, never a
# reason to reinterpret the comparison direction.
_COMPARISON_OPERATORS = frozenset({">=", "<="})
# schemas/gate1/evaluation_report.v1.json declares exactly these keys with
# additionalProperties:false; the emitted document matches it field for field.
_EVALUATION_REPORT_KEYS = frozenset({
    "schema_version", "execution_status", "validity", "outcome", "metric_name",
    "metric_value", "threshold", "comparison", "accounted_units", "label_version",
    "conclusion", "digest",
})
# Closed source_split.v1 shape, taken from the shipped schema defs.
_SOURCE_SPLIT_SCHEMA_VERSION = "source_split.v1"
_SOURCE_SPLIT_KEYS = frozenset({"schema_version", "members", "relations", "relations_digest"})
_SOURCE_SPLIT_MEMBER_KEYS = frozenset(
    {"occurrence_id", "revision_id", "byte_identity", "leakage_groups", "split", "custody", "canonicality"}
)
_SOURCE_SPLIT_MEMBER_REQUIRED = frozenset(
    {"occurrence_id", "revision_id", "byte_identity", "leakage_groups", "split", "custody", "canonicality"}
)
_BYTE_IDENTITY_KEYS = frozenset({"digest_algorithm", "digest", "byte_count"})
_SOURCE_SPLIT_RELATION_KEYS = frozenset(
    {"left", "right", "relation_class", "evidence_class", "threshold", "review_rule", "declaration"}
)
_RELATION_DECLARATION_KEYS = frozenset(
    {"relation_class", "evidence_class", "threshold", "review_rule"}
)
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
                value = item["evidence_class"]
                # A non-string value is not a class name at all; set membership would
                # raise TypeError for an unhashable value, escaping the closed vocabulary.
                if not isinstance(value, str) or value not in _EVIDENCE_CLASSES:
                    _fail("INVALID_EVIDENCE_CLASS", f"{path}: {value!r}")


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
    # The nonclaim is the artifact-level disclaimer, so it must equal its declared
    # constant exactly. A substring denylist let paraphrase through ("real performance
    # of a real provider was measured"), which neuters the disclaimer.
    if result.get("synthetic_nonclaim") != _SYNTHETIC_NONCLAIM:
        _fail("SYNTHETIC_NONCLAIM_VIOLATION",
              "result.json must carry the exact declared synthetic nonclaim")
    for key in result:
        if any(term in str(key).lower() for term in _REAL_CLAIM_TERMS):
            _fail("SYNTHETIC_NONCLAIM_VIOLATION", f"{key}: a synthetic run cannot claim real performance")
    # Persisted claim LANGUAGE, not only claim keys, is rejected.
    for key, value in result.items():
        text = str(value).lower()
        if any(term in text for term in _CLAIM_TERMS):
            _fail("SYNTHETIC_NONCLAIM_VIOLATION", f"result.json:{key} claims real standing")


def _verify_payload_schemas(payloads, registry) -> None:
    """Prove every registered payload conforms to the shipped schema it declares.

    This is the coherence check the adjudication requires: the registry names a schema
    identifier for each artifact, and that shipped schema must actually accept the
    payload. Object-encoded documents validate whole; JSONL artifacts validate row by
    row, because their schema describes a row rather than the stream.
    """
    for spec in registry.specs:
        payload = payloads.get(spec.path)
        if payload is None:
            continue
        if spec.encoding == "jsonl":
            if not isinstance(payload, list):
                _fail("INVALID_ARTIFACT_PAYLOAD", f"{spec.path} must be JSONL rows")
            for index, row in enumerate(payload):
                schema_validator.validate_document(
                    row, spec.schema_version, f"{spec.path}[{index}]")
        else:
            schema_validator.validate_document(payload, spec.schema_version, spec.path)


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
    """T10-3: capability descriptors must satisfy the closed descriptor contract.

    The run's claim class is synthetic, so every descriptor must be synthetic too. A
    descriptor asserting ``fixture_kind: OBSERVED`` inside a SYNTHETIC run would let a
    synthetic fixture carry an observed/real claim through verification, so the claim
    class is bound to the run mode here rather than left to the producer.
    """
    if not isinstance(rows, list) or not rows:
        _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be a non-empty list of descriptors")
    for row in rows:
        if not isinstance(row, Mapping):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name}: descriptor rows must be objects")
        if row.get("fixture_kind") != _SYNTHETIC_FIXTURE_KIND:
            _fail("FIXTURE_KIND_MISMATCH",
                  f"{name}: a {_SYNTHETIC_MODE} run admits only "
                  f"{_SYNTHETIC_FIXTURE_KIND} descriptors, found {row.get('fixture_kind')!r}")
        validate_descriptor(dict(row))


def _verify_comparison(projection: Mapping[str, Any], descriptors: object) -> None:
    """T10-3: the persisted comparison must be exactly one varying axis with pinned controls."""
    if not isinstance(descriptors, list) or not descriptors:
        _fail("INVALID_ARTIFACT_PAYLOAD", "capability_descriptors.jsonl is empty")
    allowed = {"schema_version", "comparison_id", "arm_ids", "query_ids", "candidate_ids", "treatment", "pinned_controls"}
    extra = set(projection) - allowed
    if extra:
        _fail("INVALID_COMPARISON_SPEC", f"comparison.json carries undeclared keys {sorted(extra)}")
    treatment = projection.get("treatment")
    arm_ids = projection.get("arm_ids")
    pins = projection.get("pinned_controls")
    queries = projection.get("query_ids")
    if not isinstance(treatment, Mapping) or not isinstance(arm_ids, list) or not isinstance(pins, Mapping):
        _fail("INVALID_COMPARISON_SPEC", "comparison.json is not a closed comparison document")
    if not isinstance(queries, list) or not queries:
        _fail("INVALID_COMPARISON_QUERIES",
              "comparison.json must declare the frozen preregistered query universe")
    candidates = projection.get("candidate_ids")
    if not isinstance(candidates, list) or not candidates:
        _fail("INVALID_COMPARISON_CANDIDATES",
              "comparison.json must declare the frozen preregistered candidate universe")
    spec = ComparisonSpec(
        str(projection.get("comparison_id", "")),
        tuple(str(arm) for arm in arm_ids),
        TreatmentAxis(str(treatment.get("field", "")), tuple(treatment.get("values", ()))),
        PinnedControls(dict(pins)),
        tuple(str(query) for query in queries),
        tuple(str(candidate) for candidate in candidates),
    )
    validate_comparison(spec, [validate_descriptor(dict(row)) for row in descriptors])


def _verify_split(projection: Mapping[str, Any]) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    if set(projection) != _SOURCE_SPLIT_KEYS:
        _fail("INVALID_ARTIFACT_PAYLOAD",
              "source_split.json keys must be exactly " + repr(sorted(_SOURCE_SPLIT_KEYS)))
    if projection.get("schema_version") != _SOURCE_SPLIT_SCHEMA_VERSION:
        _fail("UNSUPPORTED_SCHEMA_VERSION", "source_split.json schema_version")
    members = projection.get("members")
    if not isinstance(members, list) or not members:
        _fail("INVALID_SPLIT_MEMBERSHIP", "source_split.json declares no members")
    records = []
    for member in members:
        if not isinstance(member, Mapping):
            _fail("INVALID_SPLIT_MEMBERSHIP", "each split member must be an object")
        if set(member) - _SOURCE_SPLIT_MEMBER_KEYS:
            _fail("INVALID_SPLIT_MEMBERSHIP", "split member has an undeclared key")
        if set(member) < _SOURCE_SPLIT_MEMBER_REQUIRED:
            _fail("INVALID_SPLIT_MEMBERSHIP", "split member is missing required keys")
        for name in ("occurrence_id", "revision_id", "split"):
            value = member.get(name)
            if not isinstance(value, str) or not value:
                _fail("INVALID_SPLIT_MEMBERSHIP", f"split member {name} must be a non-empty string")
        identity = member.get("byte_identity")
        if identity is not None:
            if not isinstance(identity, Mapping) or set(identity) != _BYTE_IDENTITY_KEYS:
                _fail("INVALID_SPLIT_MEMBERSHIP", "byte_identity must be exactly algorithm/digest/byte_count")
        groups = member.get("leakage_groups", [])
        if not isinstance(groups, list) or any(not isinstance(group, str) for group in groups):
            _fail("INVALID_SPLIT_MEMBERSHIP", "leakage_groups must be an array of strings")
        records.append(SourceRecord(
            SourceOccurrenceId(member["occurrence_id"]),
            SourceRevisionId(member["revision_id"]),
            None if identity is None else ByteIdentity(
                identity["digest_algorithm"], identity["digest"], identity["byte_count"]),
            tuple(LeakageGroupId(group) for group in groups),
            member["split"], member.get("custody", "UNKNOWN"), member.get("canonicality", "UNKNOWN"),
        ))
    raw_relations = projection.get("relations", [])
    if not isinstance(raw_relations, list):
        _fail("INVALID_SOURCE_RELATION", "relations must be an array")
    relations = []
    for raw in raw_relations:
        if not isinstance(raw, Mapping):
            _fail("INVALID_SOURCE_RELATION", "each relation must be an object")
        if set(raw) != _SOURCE_SPLIT_RELATION_KEYS:
            _fail("INVALID_SOURCE_RELATION",
                  "relation keys must be exactly " + repr(sorted(_SOURCE_SPLIT_RELATION_KEYS)))
        declaration = raw.get("declaration")
        if declaration is not None:
            if not isinstance(declaration, Mapping) or set(declaration) != _RELATION_DECLARATION_KEYS:
                _fail("INVALID_SOURCE_RELATION",
                      "declaration keys must be exactly " + repr(sorted(_RELATION_DECLARATION_KEYS)))
            declaration = RelationDeclaration(
                declaration["relation_class"], declaration["evidence_class"],
                declaration["threshold"], declaration["review_rule"],
            )
        for name in ("left", "right", "relation_class", "evidence_class"):
            value = raw.get(name)
            if not isinstance(value, str) or not value:
                _fail("INVALID_SOURCE_RELATION", f"relation {name} must be a non-empty string")
        relations.append(SourceRelation(
            SourceOccurrenceId(raw["left"]), SourceOccurrenceId(raw["right"]),
            raw["relation_class"], raw["evidence_class"],
            raw.get("threshold"), raw.get("review_rule"), declaration,
        ))
    relations = tuple(relations)
    # The persisted digest binds the complete ordered relation/evidence state. It must be
    # recomputed from those relations, never trusted as an opaque value: otherwise a
    # self-consistent forged split retains a stale digest and verifies.
    expected_digest = SourceRelation.relations_digest(relations)
    if projection.get("relations_digest") != expected_digest:
        _fail("FROZEN_SPLIT_CHANGED", "source_split.json relations_digest does not match its relations")
    validate_split(FrozenSplit(tuple(records)), relations)
    return (
        frozenset(str(record.occurrence_id) for record in records),
        frozenset(str(record.revision_id) for record in records),
        frozenset(record.split for record in records),
    )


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


def _metric_operator(inputs: Mapping[str, Any]) -> str:
    """Read the declared decision rule, refusing anything outside the closed vocabulary.

    A silently coerced operator inverts the benchmark decision: a genuine FAIL under
    ``>=`` must never verify as PASS because an out-of-vocabulary operator fell through
    to ``<=``. Unknown, empty, non-string, and boolean operators therefore fail closed.
    """
    comparison = inputs.get("comparison")
    if not isinstance(comparison, str) or comparison not in _COMPARISON_OPERATORS:
        _fail("INVALID_METRIC_RULES", repr(comparison))
    return comparison


def _metric_threshold(inputs: Mapping[str, Any]) -> float:
    threshold = inputs.get("threshold")
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
        _fail("INVALID_METRIC_RULES", f"threshold {threshold!r} is not numeric")
    return float(threshold)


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
    threshold = _metric_threshold(inputs)
    comparison = _metric_operator(inputs)
    met = metric >= threshold if comparison == ">=" else metric <= threshold
    if status is ExecutionStatus.FAILED:
        return "FAIL"
    return "PASS" if met else "FAIL"


def _require_execution_status_agrees_with_accounting(status: ExecutionStatus, summary, ran: bool,
                                                     executed: bool) -> None:
    """The declared execution status must be consistent with the persisted accounting.

    ``execution_status`` reports what the attempt did while dispositions account for the
    planned units, so the two are separate namespaces -- but they describe the same run
    and may not contradict each other. Without this check a coordinated forgery could
    declare SUCCEEDED in result.json and evaluation_report.json over a run whose own
    unit_dispositions.jsonl still records every unit FAILED or OMITTED, and verify as
    PASS. Only the mutual implications are enforced; no status is derived from the other.

    Not contradictions, and therefore permitted:
      * a QUARANTINED unit under SUCCEEDED: the attempts ran and succeeded, and the
        protocol was invalidated for an independent reason (validity, not execution);
      * BLOCKED attempts: a blocked attempt is explicitly recorded as never executed.
    """
    if status is ExecutionStatus.SUCCEEDED:
        if not executed:
            _fail("RECOMPUTATION_MISMATCH",
                  "execution_status SUCCEEDED but no unit records an executed attempt")
        if summary.failed or summary.omitted:
            _fail("RECOMPUTATION_MISMATCH",
                  f"execution_status SUCCEEDED contradicts the accounting "
                  f"(failed={summary.failed}, omitted={summary.omitted})")
        if summary.succeeded + summary.quarantined != summary.planned_denominator:
            _fail("RECOMPUTATION_MISMATCH",
                  "execution_status SUCCEEDED but not every planned unit was accounted as executed")
    elif status is ExecutionStatus.FAILED:
        if summary.succeeded + summary.quarantined == summary.planned_denominator:
            _fail("RECOMPUTATION_MISMATCH",
                  "execution_status FAILED contradicts a fully executed accounting")
    elif status is ExecutionStatus.NOT_RUN:
        if ran:
            _fail("RECOMPUTATION_MISMATCH",
                  "execution_status NOT_RUN contradicts a recorded terminal attempt")


def _declared_universe(payloads: Mapping[str, Any]) -> dict[str, frozenset[str]]:
    """Read the declared candidate universe and arm set from the run's own artifacts."""
    candidates = payloads.get("candidate_outputs.jsonl")
    if not isinstance(candidates, list) or not candidates:
        _fail("INVALID_ARTIFACT_PAYLOAD", "candidate_outputs.jsonl declares no candidates")
    recorded_candidates = [str(row["candidate_id"]) for row in candidates]
    if len(set(recorded_candidates)) != len(recorded_candidates):
        _fail("RECOMPUTATION_MISMATCH", "candidate_outputs.jsonl declares a duplicate candidate")
    # The candidate AUTHORITY is the preregistered comparison contract; candidate_outputs
    # is a projection of it and may not redefine its own population.
    comparison_for_candidates = _mapping(payloads["comparison.json"], "comparison.json")
    declared_candidate_ids = comparison_for_candidates.get("candidate_ids")
    if not isinstance(declared_candidate_ids, list) or not declared_candidate_ids:
        _fail("INVALID_COMPARISON_CANDIDATES",
              "comparison.json must declare a non-empty frozen candidate universe")
    if len(set(declared_candidate_ids)) != len(declared_candidate_ids):
        _fail("INVALID_COMPARISON_CANDIDATES", "comparison.json declares a duplicate candidate")
    if set(recorded_candidates) != {str(candidate) for candidate in declared_candidate_ids}:
        _fail("RECOMPUTATION_MISMATCH",
              "candidate_outputs.jsonl candidates do not match the preregistered candidate universe")
    candidate_ids = frozenset(str(candidate) for candidate in declared_candidate_ids)

    descriptors = payloads.get("capability_descriptors.jsonl")
    if not isinstance(descriptors, list) or not descriptors:
        _fail("INVALID_ARTIFACT_PAYLOAD", "capability_descriptors.jsonl declares no descriptors")
    descriptor_ids = frozenset(str(row["capability_id"]) for row in descriptors)
    if len(descriptor_ids) != len(descriptors):
        _fail("RECOMPUTATION_MISMATCH", "capability_descriptors.jsonl declares a duplicate capability_id")

    arm_outputs = payloads.get("arm_outputs.jsonl")
    if not isinstance(arm_outputs, list) or not arm_outputs:
        _fail("INVALID_ARTIFACT_PAYLOAD", "arm_outputs.jsonl declares no arms")
    arm_ids = frozenset(str(row["arm_id"]) for row in arm_outputs)
    if len(arm_ids) != len(arm_outputs):
        _fail("INVALID_ARTIFACT_PAYLOAD", "arm_outputs.jsonl declares a duplicate arm")

    comparison = _mapping(payloads["comparison.json"], "comparison.json")
    declared_arms = comparison.get("arm_ids")
    if not isinstance(declared_arms, list) or len(declared_arms) != len(arm_outputs):
        _fail("RECOMPUTATION_MISMATCH",
              "comparison.json arm_ids and arm_outputs.jsonl disagree")
    # Order matters: comparison.arm_ids is index-aligned with the descriptor rows and the
    # treatment levels are positionally bound to those arms, so a reorder would silently
    # re-attribute which arm used which configuration.
    arm_order = [str(row["arm_id"]) for row in arm_outputs]
    if [str(arm) for arm in declared_arms] != arm_order:
        _fail("RECOMPUTATION_MISMATCH",
              "comparison.json arm_ids are not in the declared arm_outputs.jsonl order")
    declared_queries = comparison.get("query_ids")
    if not isinstance(declared_queries, list) or not declared_queries or any(
            not isinstance(query, str) or not query for query in declared_queries):
        _fail("INVALID_COMPARISON_QUERIES",
              "comparison.json must declare a non-empty frozen query universe")
    if len(set(declared_queries)) != len(declared_queries):
        _fail("INVALID_COMPARISON_QUERIES", "comparison.json declares a duplicate query")
    artifact_ids = frozenset(spec.artifact_id for spec in synthetic_v1_registry().specs)
    split_projection = _mapping(payloads["source_split.json"], "source_split.json")
    occurrences = frozenset(str(member["occurrence_id"]) for member in split_projection["members"])
    revisions = frozenset(str(member["revision_id"]) for member in split_projection["members"])
    splits = frozenset(str(member["split"]) for member in split_projection["members"])
    return {
        "candidates": candidate_ids,
        "descriptors": descriptor_ids,
        "arms": arm_ids,
        "queries": frozenset(declared_queries),
        "query_order": tuple(declared_queries),
        "artifacts": artifact_ids,
        "source_occurrences": occurrences,
        "source_revisions": revisions,
        "splits": splits,
    }


def _require_binding_to_declared_universe(payloads: Mapping[str, Any], envelope: Mapping[str, Any],
                                          result: Mapping[str, Any], unit_ids: frozenset[str] = frozenset()) -> None:
    """Every ranked candidate/arm and every comparison identity must be declared.

    Ranking inputs, candidate production, and arm outputs are derived only from the
    frozen non-label inputs declared for those stages, and the preregistered comparison
    names the arm set. Without this binding a re-digested ranking over a disjoint
    candidate universe, or a 3-arm ranking under a 2-arm preregistration, would verify.
    """
    universe = _declared_universe(payloads)
    comparison_id = str(_mapping(payloads["comparison.json"], "comparison.json").get("comparison_id", ""))

    ranking_rows = payloads.get("ranking_inputs.jsonl")
    if not isinstance(ranking_rows, list) or not ranking_rows:
        _fail("INVALID_ARTIFACT_PAYLOAD", "ranking_inputs.jsonl declares no rows")
    # The authority query population is the PREREGISTERED comparison contract rather than
    # the ranking artifact. This removes self-declaration by the artifact under check: a
    # ranking can no longer define its own query set. It does NOT establish an out-of-band
    # ground truth, because comparison.json is itself a run artifact -- binding the
    # preregistration to an external expectation is a later convergence concern.
    declared_query_ids = universe["queries"]
    query_ids = set()
    for index, row in enumerate(ranking_rows):
        arm = str(row["arm_id"])
        if arm not in universe["arms"]:
            _fail("RECOMPUTATION_MISMATCH", f"ranking_inputs.jsonl[{index}] ranks undeclared arm {arm!r}")
        query = str(row["query_id"])
        if query not in declared_query_ids:
            _fail("RECOMPUTATION_MISMATCH",
                  f"ranking_inputs.jsonl[{index}] names query {query!r} outside the preregistered universe")
        query_ids.add(query)
        scores = row["scores"]
        # Exact coverage, not a subset. The producer contract requires every ranking input
        # to score exactly the frozen candidate universe, so a subset check would let a
        # re-digested ranking silently omit a candidate -- which can flip the top-1 result
        # while still verifying.
        scored = [str(candidate) for candidate in scores]
        if len(set(scored)) != len(scored):
            _fail("RECOMPUTATION_MISMATCH", f"ranking_inputs.jsonl[{index}] repeats a candidate")
        if set(scored) != set(universe["candidates"]):
            missing = sorted(set(universe["candidates"]) - set(scored))
            foreign = sorted(set(scored) - set(universe["candidates"]))
            _fail("RECOMPUTATION_MISMATCH",
                  f"ranking_inputs.jsonl[{index}] does not cover the frozen candidate universe "
                  f"(missing={missing}, foreign={foreign})")
    # Exact cardinality: the recorded query set must BE the preregistered set, not a subset.
    if query_ids != set(declared_query_ids):
        missing = sorted(set(declared_query_ids) - query_ids)
        foreign = sorted(query_ids - set(declared_query_ids))
        _fail("RECOMPUTATION_MISMATCH",
              f"ranking_inputs.jsonl query universe differs from comparison.json "
              f"(missing={missing}, foreign={foreign})")

    for name in ("candidate_outputs.jsonl", "arm_outputs.jsonl"):
        rows = payloads.get(name)
        if not isinstance(rows, list):
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} must be JSONL rows")
    for name in ("ranked_outputs.jsonl",):
        rows = payloads.get(name)
        if not isinstance(rows, list) or not rows:
            _fail("INVALID_ARTIFACT_PAYLOAD", f"{name} declares no rows")
        for index, row in enumerate(rows):
            arm = str(row["arm_id"])
            if arm not in universe["arms"]:
                _fail("RECOMPUTATION_MISMATCH", f"{name}[{index}] ranks undeclared arm {arm!r}")
            if str(row["query_id"]) not in query_ids:
                _fail("RECOMPUTATION_MISMATCH", f"{name}[{index}] ranks an undeclared query")
            extra = {str(candidate) for candidate in row["ranking"]} - universe["candidates"]
            if extra:
                _fail("RECOMPUTATION_MISMATCH", f"{name}[{index}] ranks undeclared candidates {sorted(extra)}")
            # A ranking must be a total ordering of the frozen candidate universe; omitting
            # a candidate would let a shortened ranking verify while changing the outcome.
            if len(row["ranking"]) != len(universe["candidates"]):
                _fail("RECOMPUTATION_MISMATCH",
                      f"{name}[{index}] does not rank the frozen candidate universe "
                      f"({len(row['ranking'])} of {len(universe['candidates'])})")

    # The recorded ranking row set must be exactly the declared arm x query universe.
    expected_keys = {(arm, query) for arm in universe["arms"] for query in query_ids}
    actual_keys = {(str(row["arm_id"]), str(row["query_id"])) for row in ranking_rows}
    if actual_keys != expected_keys:
        _fail("RECOMPUTATION_MISMATCH",
              f"ranking_inputs.jsonl covers {len(actual_keys)} arm/query rows, expected {len(expected_keys)}")

    # Comparison identity must be consistent across the comparison, the envelope, and result.
    if comparison_id and str(envelope.get("comparison_id", "")) != comparison_id:
        _fail("RECOMPUTATION_MISMATCH", "evaluation_envelope.json comparison_id does not match comparison.json")
    if str(envelope.get("arm_id", "")) not in universe["arms"]:
        _fail("RECOMPUTATION_MISMATCH", "evaluation_envelope.json arm_id is not a declared arm")
    _verify_envelope_references(
        envelope, universe, artifact_ids=universe["artifacts"],
        unit_ids=unit_ids, split_ids=universe["splits"])
    # A declared envelope query surface must agree with the preregistered universe; it may
    # not introduce or omit a query relative to the frozen comparison contract.
    envelope_queries = envelope.get("query_refs")
    if envelope_queries is not None:
        if not isinstance(envelope_queries, list):
            _fail("INVALID_TYPED_REFERENCE", "evaluation_envelope.json query_refs must be an array")
        named = set()
        for ref in envelope_queries:
            if not isinstance(ref, Mapping) or set(ref) != {"query_id"} or not isinstance(ref["query_id"], str):
                _fail("INVALID_TYPED_REFERENCE", "evaluation_envelope.json query_refs entries must be {query_id}")
            named.add(ref["query_id"])
        # Exact cardinality, not just set equality: a repeated query_ref would otherwise
        # verify even though comparison.query_ids refuses duplicates.
        if named != set(universe["queries"]) or len(named) != len(envelope_queries):
            _fail("RECOMPUTATION_MISMATCH",
                  "evaluation_envelope.json query_refs do not match the preregistered query universe")


def _verify_envelope_claim_class(envelope: Mapping[str, Any]) -> None:
    """Bind the evaluation envelope to the synthetic run's claim class.

    The run shape is synthetic, so no envelope field may structurally assert a real
    provider/model invocation. SUCCESS, PARTIAL, FAILED and ESCALATED all describe the
    outcome of an actual provider invocation, so under a synthetic claim class they are
    fabricated observations rather than statuses. UNSUPPORTED remains permitted because
    it asserts no invocation (the capability was unsupported), which is the fail-closed
    representation the contract already has; nothing is faked as NOT_OBSERVED.
    """
    provider_status = envelope.get("provider_status")
    if provider_status is not None and provider_status in _SYNTHETIC_FORBIDDEN_PROVIDER_STATUS:
        _fail("SYNTHETIC_RESOLUTION_FORBIDDEN",
              f"evaluation_envelope.json provider_status {provider_status!r} asserts a real "
              f"provider invocation under a synthetic run")


def _verify_envelope_references(envelope: Mapping[str, Any], universe: Mapping[str, Any],
                                artifact_ids: frozenset[str], unit_ids: frozenset[str],
                                split_ids: frozenset[str]) -> None:
    """Every typed reference in the evaluation envelope must resolve inside this run.

    The historical Task-2 contract requires typed, resolvable references: an
    evaluation-only ref may exist only when the closed synthetic run actually declares
    the identity it names. A foreign or dangling ref would otherwise let a synthetic run
    borrow real provenance it never had.
    """
    expected_tags = {
        "capability_ref": ("capability_id", universe["descriptors"]),
        "split_ref": ("split_id", split_ids),
        # A field that names a SPECIFIC artifact must resolve to that artifact, not merely
        # to any declared artifact: otherwise ranking_artifact_ref could point at the
        # evaluation report and gold_label_refs at the comparison document.
        "ranking_artifact_ref": ("artifact_id", frozenset({"ranked_outputs"})),
        "report_artifact_ref": ("report_artifact_id", frozenset({"evaluation_report"})),
        "evaluation_input_refs": ("artifact_id", frozenset({"frozen_evaluation_inputs"})),
        "query_refs": ("query_id", universe["queries"]),
        "gold_label_refs": ("artifact_id", frozenset({"frozen_evaluation_inputs"})),
        "judgment_refs": ("artifact_id", frozenset({"frozen_evaluation_inputs"})),
        "reviewer_refs": ("artifact_id", frozenset({"frozen_evaluation_inputs"})),
        "adjudication_refs": ("artifact_id", frozenset({"frozen_evaluation_inputs"})),
        "label_version_ref": ("artifact_id", frozenset({"frozen_evaluation_inputs"})),
        "source_refs": ("source_occurrence_id", universe["source_occurrences"]),
        "revision_refs": ("source_revision_id", universe["source_revisions"]),
        "execution_input_refs": ("artifact_id", artifact_ids),
        "output_artifact_refs": ("artifact_id", artifact_ids),
        "coverage_refs": ("unit_id", unit_ids),
        "failure_refs": ("unit_id", unit_ids),
        # The synthetic run shape declares no real invocation, policy decision, or
        # resource observation. These fields are typed ref fields in the contract, so if
        # one is present it names a real-world identity this run never had and must be
        # refused rather than archived as a fabricated observation.
        "invocation_refs": ("invocation_id", frozenset()),
        "policy_decision_refs": ("policy_decision_id", frozenset()),
        "resource_observation_refs": ("evaluation_input_id", frozenset()),
    }
    for field, (tag, allowed) in expected_tags.items():
        if field not in envelope:
            continue
        value = envelope[field]
        refs = value if isinstance(value, list) else [value]
        for ref in refs:
            if not isinstance(ref, Mapping):
                _fail("INVALID_TYPED_REFERENCE", f"{field}: every reference must be an object")
            if set(ref) != {tag}:
                _fail("INVALID_TYPED_REFERENCE",
                      f"{field}: expected exactly the {tag!r} tag, found {sorted(ref)}")
            target = str(ref[tag])
            if target not in allowed:
                _fail("INVALID_TYPED_REFERENCE",
                      f"{field}: {target!r} does not resolve inside this closed run")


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
    _verify_payload_schemas(payloads, registry)
    _verify_descriptors(payloads["capability_descriptors.jsonl"], "capability_descriptors.jsonl")
    _verify_comparison(_mapping(payloads["comparison.json"], "comparison.json"),
                       payloads["capability_descriptors.jsonl"])
    envelope = _mapping(payloads["evaluation_envelope.json"], "evaluation_envelope.json")
    validate_envelope(dict(envelope), "evaluation")
    _verify_envelope_claim_class(envelope)
    _verify_split(_mapping(payloads["source_split.json"], "source_split.json"))

    population = _frozen_population(_mapping(payloads["frozen_population.json"], "frozen_population.json"))
    planned_ids = frozenset(str(unit) for unit in population.ids)
    # Reference closure needs the frozen unit population, so it runs once that is known.
    _require_binding_to_declared_universe(payloads, envelope, result, planned_ids)
    for path in _PRE_EVALUATION_ARTIFACTS:
        _reject_label_material(path, payloads[path], planned_ids)
    disposition_rows = _disposition_rows(payloads["unit_dispositions.jsonl"], "unit_dispositions.jsonl")
    summary = account_units(population, disposition_rows)
    # Bind the declared execution status to the accounting evidence that accompanies it.
    try:
        declared_status = ExecutionStatus(result.get("execution_status"))
    except (ValueError, TypeError):
        _fail("INVALID_EXECUTION_STATUS", repr(result.get("execution_status")))
    _require_execution_status_agrees_with_accounting(
        declared_status, summary,
        ran=any(attempt.execution_status is not ExecutionStatus.NOT_RUN
                for row in disposition_rows for attempt in row.attempts),
        executed=any(attempt.execution_status is ExecutionStatus.SUCCEEDED
                    for row in disposition_rows for attempt in row.attempts))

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
    # The report is a closed document: schemas/gate1/evaluation_report.v1.json declares
    # additionalProperties:false with exactly these keys. Closing it here denies the
    # channel that let winner/superiority prose ride in on an added key.
    if set(report) != _EVALUATION_REPORT_KEYS:
        _fail("UNKNOWN_ENVELOPE_FIELD",
              "evaluation_report.json keys must be exactly " + repr(sorted(_EVALUATION_REPORT_KEYS)))
    if report.get("execution_status") != result.get("execution_status"):
        _fail("RECOMPUTATION_MISMATCH", "evaluation_report.json execution_status")
    try:
        report_status = ExecutionStatus(report.get("execution_status"))
    except (ValueError, TypeError):
        _fail("INVALID_EXECUTION_STATUS", repr(report.get("execution_status")))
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
    # Every sibling digest field is recomputed; the report's own digest must be too.
    # It binds the report's declared document, so a tampered digest -- or a field that
    # disagrees with the digest it claims -- is refused rather than carried as opaque.
    report_document = {
        "schema_version": report.get("schema_version"),
        "execution_status": report.get("execution_status"),
        "validity": report.get("validity"),
        "outcome": report.get("outcome"),
        "metric_name": report.get("metric_name"),
        "metric_value": report.get("metric_value"),
        "threshold": report.get("threshold"),
        "comparison": report.get("comparison"),
        "accounted_units": report.get("accounted_units"),
        "label_version": report.get("label_version"),
    }
    if report.get("digest") != sha256_hex(report_document):
        _fail("RECOMPUTATION_MISMATCH", "evaluation_report.json digest")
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
