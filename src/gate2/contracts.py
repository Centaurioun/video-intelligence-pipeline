"""Immutable domain vocabulary and records for local synthetic Gate-2 work."""

from dataclasses import dataclass, field
from enum import Enum
import json
import math
import re
from types import MappingProxyType
from typing import Any, Mapping, Optional, Tuple

from gate0.canonical_json import canonical_bytes
from gate0.identity import digest_bytes, validate_digest


class EvidenceClass(str, Enum):
    MEASURED = "MEASURED"
    MATCHED = "MATCHED"
    VISUALLY_OBSERVED = "VISUALLY_OBSERVED"
    AUDIO_OBSERVED = "AUDIO_OBSERVED"
    EDITORIAL_INFERENCE = "EDITORIAL_INFERENCE"


class Availability(str, Enum):
    OBSERVED = "OBSERVED"
    NOT_OBSERVED = "NOT_OBSERVED"


class ProtocolValidity(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"


class AttemptTerminalState(str, Enum):
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    OMITTED = "OMITTED"
    EXCLUDED = "EXCLUDED"


class Disposition(str, Enum):
    INVALID_PROTOCOL = "INVALID_PROTOCOL"
    PRECONDITION_UNMET = "PRECONDITION_UNMET"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    NO_DEFICIT_OBSERVED = "NO_DEFICIT_OBSERVED"
    DEFICIT_REPRODUCED = "DEFICIT_REPRODUCED"
    CLASSIFICATION_AMBIGUOUS = "CLASSIFICATION_AMBIGUOUS"
    NO_MECHANISM_MAPPED = "NO_MECHANISM_MAPPED"
    ELIGIBLE_FOR_LATER_EVALUATION = "ELIGIBLE_FOR_LATER_EVALUATION"


class Scope(str, Enum):
    SYNTHETIC_LOCAL = "synthetic_local"


PREREGISTRATION_SCHEMA_VERSION = "1.0"
"""The published ``schemas/gate2/preregistration.json`` ``schema_version`` const.

Mirrored here as the same closed constant the hand-written validator enforces,
so an unknown protocol schema version fails closed at every sealing entry point
instead of sealing (and verifying VALID) as free text.  ``protocol_version`` is
deliberately NOT pinned: the document declares it as ``type: string`` with
``minLength: 1`` only, so no const may be invented for it.
"""


class UnsupportedSchemaVersionError(ValueError):
    """Fail-closed refusal of a preregistration claiming an unknown schema version."""

    code = "UNKNOWN_PROTOCOL_SCHEMA_VERSION"


PREREGISTRATION_REQUIRED_FIELDS = (
    "schema_version", "protocol_version", "preregistration_id", "generation_id",
    "parent_generation_id", "execution_commit", "execution_digest", "root_c_commit",
    "workload_generator", "workload_version", "seed", "scenario", "fixture_digests",
    "dimension_bounds", "expected_run_ids", "expected_attempt_ids", "fresh_process_requirements",
    "fault_point", "fault_schedule", "fault_injection_confirmation", "metrics", "threshold",
    "threshold_rationale", "runtime_identity", "environment_identity", "configuration_identity",
    "resource_bounds", "artifact_policy_refs", "scope", "allowed_exclusions",
    "candidate_mechanisms", "blocked_pre_attempt_state",
)

CANDIDATE_MECHANISM_FIELDS = ("mechanism_id", "cause_id", "addresses_metric_id", "description")
"""Closed candidate-mechanism record fields (decision D-L-3)."""

BLOCKED_PRE_ATTEMPT_STATE_FIELDS = ("permitted", "reason")
"""Closed blocked-pre-attempt-state fields (decision D-L-4)."""

#: The published interchange contract's closed vocabulary, mirrored so the
#: hand-written validator can never be WIDER than ``schemas/gate2/preregistration.json``
#: (the sanctioned direction is always to make the validator stricter).
#: ``$defs/id`` bounds every id-typed field, and ``fixture_digests`` /
#: ``dimension_bounds`` / ``resource_bounds`` bound their keys with patterns.
#: Digest values additionally go through ``validate_digest``.
#:
#: ``schema_version`` IS mirrored: the document declares ``{"const": "1.0"}`` and
#: :data:`PREREGISTRATION_SCHEMA_VERSION` enforces exactly that const, so an
#: unknown protocol schema version fails closed (falsifier finding XX-01).
#: ``protocol_version`` is NOT pinned, because the document declares only
#: ``type: string`` with ``minLength: 1``; inventing a const for it would make the
#: validator STRICTER than the published contract.
_ID_PATTERN_TEXT = r"^[a-z0-9][a-z0-9_-]{0,127}$"
_ID_PATTERN = re.compile(_ID_PATTERN_TEXT, re.ASCII)
_FIXTURE_KEY_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", re.ASCII)
_BOUND_KEY_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$", re.ASCII)


def _require_payload_id(value: Any, name: str) -> None:
    if not isinstance(value, str) or _ID_PATTERN.fullmatch(value) is None:
        raise ValueError(f"{name} must match the published id pattern {_ID_PATTERN_TEXT}")


def _require_patterned_keys(value: Mapping[str, Any], pattern: "re.Pattern[str]", name: str) -> None:
    for key in value:
        if not isinstance(key, str) or pattern.fullmatch(key) is None:
            raise ValueError(f"{name} keys must match {pattern.pattern}")


def _required(*values: str) -> None:
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError("required identity fields must be non-empty strings")


def validate_candidate_mechanisms(value: Any) -> Tuple[Mapping[str, Any], ...]:
    """Validate the closed candidate-mechanism map carried by a preregistration.

    Decision D-L-3: a list, possibly EMPTY, of records with EXACTLY
    ``mechanism_id``, ``cause_id``, ``addresses_metric_id`` and ``description``;
    every field a non-empty string, no unknown keys, no duplicate mechanism IDs.
    Declaring a mechanism is data the reducer maps onto, never a selector.
    """
    if isinstance(value, (str, bytes)) or not isinstance(value, (list, tuple)):
        raise ValueError("candidate_mechanisms must be a list of closed mechanism records")
    mechanism_ids = []
    for candidate in value:
        if not isinstance(candidate, Mapping) or set(candidate) != set(CANDIDATE_MECHANISM_FIELDS):
            raise ValueError("each candidate mechanism must have exactly the frozen mechanism fields")
        for name in CANDIDATE_MECHANISM_FIELDS:
            if not isinstance(candidate[name], str) or not candidate[name].strip():
                raise ValueError(f"candidate mechanism {name} must be a nonempty string")
        mechanism_ids.append(candidate["mechanism_id"])
    if len(set(mechanism_ids)) != len(mechanism_ids):
        raise ValueError("candidate mechanism IDs must be unique")
    return tuple(value)


def validate_blocked_pre_attempt_state(value: Any) -> Mapping[str, Any]:
    """Validate the closed blocked-pre-attempt-state permission (decision D-L-4).

    ``permitted`` makes "the frozen protocol permits that blocked state"
    machine-checkable instead of prose; ``reason`` must be a non-empty string
    whether or not the blocked state is permitted.
    """
    if not isinstance(value, Mapping) or set(value) != set(BLOCKED_PRE_ATTEMPT_STATE_FIELDS):
        raise ValueError("blocked_pre_attempt_state must declare exactly permitted and reason")
    if not isinstance(value["permitted"], bool):
        raise ValueError("blocked_pre_attempt_state permitted must be boolean")
    if not isinstance(value["reason"], str) or not value["reason"].strip():
        raise ValueError("blocked_pre_attempt_state reason must be a nonempty string")
    return value


@dataclass(frozen=True)
class AttemptRecord:
    run_id: str
    attempt_id: str
    process_id: str
    terminal_state: AttemptTerminalState
    validity: ProtocolValidity
    preregistration_id: Optional[str] = None
    exclusion_reason: Optional[str] = None

    def __post_init__(self) -> None:
        _required(self.run_id, self.attempt_id, self.process_id)
        if not isinstance(self.terminal_state, AttemptTerminalState) or not isinstance(self.validity, ProtocolValidity):
            raise TypeError("terminal_state and validity must use their closed enums")
        if self.terminal_state is AttemptTerminalState.EXCLUDED:
            _required(self.preregistration_id or "", self.exclusion_reason or "")
        elif self.exclusion_reason is not None:
            raise ValueError("only preregistered exclusions may carry an exclusion reason")


@dataclass(frozen=True)
class MetricObservation:
    metric_id: str
    unit: str
    value: Optional[float]
    derivation: str
    source_digest: str
    run_id: str
    attempt_id: str
    evidence_class: Optional[EvidenceClass]
    availability: Availability = Availability.OBSERVED
    reason: Optional[str] = None
    is_assertion: bool = False
    subject_id: Optional[str] = None
    predicate: Optional[str] = None
    value_type: Optional[str] = None
    producer: Optional[str] = None
    producer_ref: Optional[str] = None
    input_refs: Tuple[str, ...] = ()
    input_coverage: Optional[str] = None
    uncertainty: Optional[str] = None
    assertion_status: Optional[str] = None
    review_refs: Tuple[str, ...] = ()
    retention_refs: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _required(self.metric_id, self.unit, self.derivation, self.source_digest, self.run_id, self.attempt_id)
        validate_digest(self.source_digest)
        if not isinstance(self.availability, Availability):
            raise TypeError("availability must use Availability")
        if self.evidence_class is not None and not isinstance(self.evidence_class, EvidenceClass):
            raise TypeError("evidence_class must use EvidenceClass")
        if self.availability is Availability.NOT_OBSERVED:
            if self.value is not None or not isinstance(self.reason, str) or not self.reason.strip():
                raise ValueError("NOT_OBSERVED requires a null value and a non-whitespace reason")
            if self.is_assertion or self.evidence_class is not None:
                raise ValueError("unobserved measurement rows cannot be assertions")
        elif self.value is None or self.reason is not None:
            raise ValueError("observed metrics require a value and cannot carry an unavailable reason")
        elif isinstance(self.value, bool) or not isinstance(self.value, (int, float)):
            raise TypeError("OBSERVED metric value must be a real number (schema: number|null)")
        elif isinstance(self.value, float) and not math.isfinite(self.value):
            raise ValueError("OBSERVED metric value must be a finite number")
        if not isinstance(self.is_assertion, bool):
            raise TypeError("is_assertion must be boolean")
        if self.is_assertion != (self.evidence_class is not None):
            raise ValueError("evidence class is required exactly for assertion rows")
        envelope = (self.subject_id, self.predicate, self.value_type, self.producer, self.producer_ref,
                    self.input_coverage, self.uncertainty, self.assertion_status)
        if self.is_assertion:
            _required(*(value or "" for value in envelope))
            if not isinstance(self.input_refs, tuple) or not self.input_refs:
                raise ValueError("assertions require input artifact references")
            if not isinstance(self.review_refs, tuple) or not isinstance(self.retention_refs, tuple):
                raise TypeError("review_refs and retention_refs must be tuples")
        elif any(value is not None for value in envelope) or self.input_refs or self.review_refs or self.retention_refs:
            raise ValueError("assertion envelope fields are only valid for assertion rows")

    @property
    def identity(self) -> Tuple[str, str, str]:
        return (self.run_id, self.attempt_id, self.metric_id)


@dataclass(frozen=True)
class MetricSummary:
    metric_id: str
    unit: str
    raw_observations: Tuple[MetricObservation, ...]
    n: int
    minimum: Optional[float]
    maximum: Optional[float]
    mean: Optional[float]

    def __post_init__(self) -> None:
        _required(self.metric_id, self.unit)
        if not isinstance(self.raw_observations, tuple) or not isinstance(self.n, int) or self.n != len(self.raw_observations):
            raise ValueError("n must equal the retained raw observation count")
        if self.n < 2 and any(value is not None for value in (self.minimum, self.maximum, self.mean)):
            raise ValueError("distribution statistics require at least two observations")
        if any(row.metric_id != self.metric_id or row.unit != self.unit for row in self.raw_observations):
            raise ValueError("summary observations must share metric ID and unit")
        identities = [row.identity for row in self.raw_observations]
        if len(set(identities)) != len(identities):
            raise ValueError("metric summary cannot contain duplicate observation cells")
        if self.n >= 2:
            # The statistics are derived from the OBSERVED rows only, so the
            # cross-check must run against exactly that subset -- never be
            # skipped merely because some row is NOT_OBSERVED.
            values = [row.value for row in self.raw_observations if row.availability is Availability.OBSERVED]
            statistics = (self.minimum, self.maximum, self.mean)
            if any(value is not None for value in statistics):
                if len(values) < 2:
                    raise ValueError("distribution statistics require at least two observed values")
                if statistics != (min(values), max(values), sum(values) / len(values)):
                    raise ValueError("summary statistics must match raw observations")


@dataclass(frozen=True)
class ArtifactRef:
    artifact_id: str
    path: str
    sha256: str
    artifact_type: str
    producer_attempt_id: str

    def __post_init__(self) -> None:
        _required(self.artifact_id, self.path, self.sha256, self.artifact_type, self.producer_attempt_id)
        validate_digest(self.sha256)


@dataclass(frozen=True)
class WorkloadSpec:
    workload_id: str
    generator: str
    generator_version: str
    seed: int
    scenario: str
    dimension_bounds: Tuple[Tuple[str, int, int], ...]

    def __post_init__(self) -> None:
        _required(self.workload_id, self.generator, self.generator_version, self.scenario)
        if not isinstance(self.seed, int) or isinstance(self.seed, bool):
            raise TypeError("seed must be an integer")
        if not isinstance(self.dimension_bounds, tuple) or any(
            not isinstance(item, tuple) or len(item) != 3 or not isinstance(item[0], str) or
            not item[0].strip() or not isinstance(item[1], int) or not isinstance(item[2], int) or item[1] < 0 or item[2] < item[1]
            for item in self.dimension_bounds
        ):
            raise ValueError("dimension_bounds must be immutable name/min/max triples")


@dataclass(frozen=True)
class SyntheticWorkload:
    workload_id: str
    seed: int
    fixture_refs: Tuple[ArtifactRef, ...]
    parameters: Tuple[Tuple[str, Any], ...]
    scope: Scope = Scope.SYNTHETIC_LOCAL

    def __post_init__(self) -> None:
        _required(self.workload_id)
        if self.scope is not Scope.SYNTHETIC_LOCAL:
            raise ValueError("Gate-2 workloads are synthetic_local only")
        if not isinstance(self.fixture_refs, tuple) or not isinstance(self.parameters, tuple):
            raise TypeError("fixture_refs and parameters must be immutable tuples")


@dataclass(frozen=True)
class FaultSpec:
    fault_id: str
    fault_class: str
    injection_point: str
    schedule: str
    restart_boundary: Optional[str]
    repetitions: int

    def __post_init__(self) -> None:
        _required(self.fault_id, self.fault_class, self.injection_point, self.schedule)
        if self.repetitions < 1:
            raise ValueError("repetitions must be positive")


@dataclass(frozen=True)
class SealedPreregistration:
    payload: Mapping[str, Any]
    digest: str

    def __post_init__(self) -> None:
        frozen = _validate_preregistration_payload(self.payload)
        object.__setattr__(self, "payload", _deep_freeze(frozen))
        validate_digest(self.digest)
        if _payload_digest(frozen) != self.digest:
            raise ValueError("preregistration digest does not match canonical payload")

    def permits_exclusion(self, attempt_id: str) -> bool:
        _required(attempt_id)
        return attempt_id in self.payload["allowed_exclusions"]

    def authorizes_exclusion(self, attempt: AttemptRecord) -> bool:
        if not isinstance(attempt, AttemptRecord):
            raise TypeError("attempt must be AttemptRecord")
        return (
            attempt.terminal_state is AttemptTerminalState.EXCLUDED
            and attempt.preregistration_id == self.payload["preregistration_id"]
            and bool(attempt.exclusion_reason)
            and self.permits_exclusion(attempt.attempt_id)
        )


@dataclass(frozen=True)
class ProtocolCheck:
    check_id: str
    validity: ProtocolValidity
    reasons: Tuple[str, ...]
    preregistration_id: str
    run_id: str

    def __post_init__(self) -> None:
        _required(self.check_id, self.preregistration_id, self.run_id)
        if not isinstance(self.validity, ProtocolValidity) or not isinstance(self.reasons, tuple):
            raise TypeError("protocol check requires closed validity and tuple reasons")
        if any(not isinstance(reason, str) or not reason.strip() for reason in self.reasons):
            raise ValueError("protocol check reasons must be nonempty strings")


@dataclass(frozen=True)
class AccountingSummary:
    """Frozen attempt/measurement accounting interchange record (D-L-1).

    The six historical fields are unchanged and remain the frozen projection of
    the Task-3 producer.  The widened fields carry the reducer read model so the
    Task-9 verifier can recompute accounting while importing ``gate2.contracts``
    classes only.  Every widened field defaults to its FAIL-CLOSED value, so a
    construction that predates the widening never claims a property it did not
    derive.
    """

    expected_attempt_ids: Tuple[str, ...]
    observed_attempt_ids: Tuple[str, ...]
    completed: int
    failed: int
    omitted: int
    excluded: int
    attempts: Tuple[AttemptRecord, ...] = ()
    protocol_valid: bool = False
    required_observations_complete: bool = False
    denominator_conserved: bool = False
    failure_accounting_preserved: bool = False
    metric_summaries: Mapping[str, MetricSummary] = field(default_factory=lambda: MappingProxyType({}))

    def __post_init__(self) -> None:
        if not isinstance(self.expected_attempt_ids, tuple) or not isinstance(self.observed_attempt_ids, tuple):
            raise TypeError("attempt IDs must be immutable tuples")
        if len(set(self.expected_attempt_ids)) != len(self.expected_attempt_ids) or len(set(self.observed_attempt_ids)) != len(self.observed_attempt_ids):
            raise ValueError("attempt accounting IDs must be unique")
        if not set(self.observed_attempt_ids) <= set(self.expected_attempt_ids):
            raise ValueError("observed attempt IDs must be preregistered")
        counts = (self.completed, self.failed, self.omitted, self.excluded)
        if any(not isinstance(value, int) or isinstance(value, bool) or value < 0 for value in counts) or sum(counts) != len(self.observed_attempt_ids):
            raise ValueError("terminal-state counts must conserve observed attempts")
        if not isinstance(self.attempts, tuple) or any(not isinstance(record, AttemptRecord) for record in self.attempts):
            raise TypeError("attempts must be an immutable tuple of AttemptRecord")
        attempt_ids = [record.attempt_id for record in self.attempts]
        if len(set(attempt_ids)) != len(attempt_ids):
            raise ValueError("accounting attempt records must have unique identities")
        for name in ("protocol_valid", "required_observations_complete", "denominator_conserved",
                     "failure_accounting_preserved"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be boolean")
        if not isinstance(self.metric_summaries, Mapping):
            raise TypeError("metric_summaries must map metric IDs to MetricSummary")
        summaries = {}
        for key, value in self.metric_summaries.items():
            if not isinstance(key, str) or not key.strip() or not isinstance(value, MetricSummary):
                raise TypeError("metric_summaries must map metric IDs to MetricSummary")
            if value.metric_id != key:
                raise ValueError("metric summary key must match the summary metric ID")
            summaries[key] = value
        object.__setattr__(self, "metric_summaries", MappingProxyType(summaries))


@dataclass(frozen=True)
class GenerationSpec:
    generation_id: str
    dimension: int
    dtype: str
    expected_rows: int
    expected_bytes: int

    def __post_init__(self) -> None:
        _required(self.generation_id, self.dtype)
        if any(not isinstance(value, int) or value <= 0 for value in (self.dimension, self.expected_rows)) or self.expected_bytes < 0:
            raise ValueError("generation dimensions and rows must be positive and bytes nonnegative")


@dataclass(frozen=True)
class RootCObservation:
    observation_id: str
    run_id: str
    attempt_id: str
    generation_id: str
    predicate: str
    value: Any
    availability: Availability
    artifact_refs: Tuple[ArtifactRef, ...] = ()
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        _required(self.observation_id, self.run_id, self.attempt_id, self.generation_id, self.predicate)
        if not isinstance(self.availability, Availability) or not isinstance(self.artifact_refs, tuple):
            raise TypeError("observation requires Availability and immutable artifact references")
        if self.availability is Availability.NOT_OBSERVED:
            if self.value is not None or not isinstance(self.reason, str) or not self.reason.strip():
                raise ValueError("NOT_OBSERVED root observations require a reason and no value")
        elif self.reason is not None:
            raise ValueError("observed root observations cannot carry an unavailable reason")


@dataclass(frozen=True)
class MultiSourceObservation:
    observation_id: str
    run_id: str
    attempt_id: str
    source_id: str
    disposition: str
    expected_count: int
    observed_count: int

    def __post_init__(self) -> None:
        _required(self.observation_id, self.run_id, self.attempt_id, self.source_id, self.disposition)
        if any(not isinstance(value, int) or value < 0 for value in (self.expected_count, self.observed_count)):
            raise ValueError("source accounting counts must be nonnegative integers")


@dataclass(frozen=True)
class FaultEvent:
    event_id: str
    fault_id: str
    run_id: str
    attempt_id: str
    injection_point: str
    confirmed: bool

    def __post_init__(self) -> None:
        _required(self.event_id, self.fault_id, self.run_id, self.attempt_id, self.injection_point)
        if not isinstance(self.confirmed, bool):
            raise TypeError("fault event confirmation must be boolean")


@dataclass(frozen=True)
class RecoveryAssessment:
    """Frozen recovery assessment (D-L-2).

    The four widened fields let the reducer distinguish a CONFIRMED injection
    from an unconfirmed one, an observed fault from a constructed state, and a
    harness failure from a substrate failure.  They default to the fail-closed
    values so a construction that predates the widening never asserts a
    confirmation, an observed fault point, or a harness failure it did not
    derive.
    """

    assessment_id: str
    run_id: str
    attempt_id: str
    predicate_results: Tuple[Tuple[str, bool], ...]
    invariant_preserved: bool
    availability: Availability
    observed_fault_point: Optional[str] = None
    injection_confirmed: bool = False
    harness_failed: bool = False
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        _required(self.assessment_id, self.run_id, self.attempt_id)
        if not isinstance(self.predicate_results, tuple) or not isinstance(self.invariant_preserved, bool) or not isinstance(self.availability, Availability):
            raise TypeError("recovery assessment fields have invalid types")
        if any(not isinstance(pair, tuple) or len(pair) != 2 or not isinstance(pair[0], str) or
               not pair[0].strip() or not isinstance(pair[1], bool) for pair in self.predicate_results):
            raise ValueError("predicate results must be nonempty names paired with boolean outcomes")
        if not isinstance(self.injection_confirmed, bool) or not isinstance(self.harness_failed, bool):
            raise TypeError("injection_confirmed and harness_failed must be boolean")
        if self.observed_fault_point is not None and (
                not isinstance(self.observed_fault_point, str) or not self.observed_fault_point.strip()):
            raise ValueError("observed_fault_point must be a nonempty string or null")
        if self.reason is not None and (not isinstance(self.reason, str) or not self.reason.strip()):
            raise ValueError("reason must be a nonempty string or null")


@dataclass(frozen=True)
class DecisionResult:
    validity: ProtocolValidity
    disposition: Disposition
    eligible_candidate_id: Optional[str]
    reasons: Tuple[str, ...]
    supporting_attempt_ids: Tuple[str, ...]
    rule_version: str

    def __post_init__(self) -> None:
        if not isinstance(self.validity, ProtocolValidity) or not isinstance(self.disposition, Disposition):
            raise TypeError("decision requires closed validity and disposition values")
        _required(self.rule_version)
        if not isinstance(self.reasons, tuple) or not isinstance(self.supporting_attempt_ids, tuple):
            raise TypeError("decision reasons and supporting attempt IDs must be tuples")
        if any(not isinstance(value, str) or not value.strip() for value in self.reasons + self.supporting_attempt_ids):
            raise ValueError("decision reasons and supporting attempt IDs must be nonempty strings")


@dataclass(frozen=True)
class EvidenceBundle:
    bundle_id: str
    preregistration_id: str
    run_id: str
    attempt_records: Tuple[AttemptRecord, ...]
    metric_observations: Tuple[MetricObservation, ...]
    artifact_refs: Tuple[ArtifactRef, ...]
    scope: Scope = Scope.SYNTHETIC_LOCAL

    def __post_init__(self) -> None:
        _required(self.bundle_id, self.preregistration_id, self.run_id)
        if self.scope is not Scope.SYNTHETIC_LOCAL:
            raise ValueError("evidence scope must be synthetic_local")
        if not all(isinstance(value, tuple) for value in (self.attempt_records, self.metric_observations, self.artifact_refs)):
            raise TypeError("evidence bundle records must use immutable tuples")


@dataclass(frozen=True)
class BundleManifest:
    bundle_id: str
    files: Tuple[ArtifactRef, ...]
    sha256: str
    scope: Scope = Scope.SYNTHETIC_LOCAL

    def __post_init__(self) -> None:
        _required(self.bundle_id, self.sha256)
        if not isinstance(self.files, tuple) or self.scope is not Scope.SYNTHETIC_LOCAL:
            raise TypeError("bundle manifest requires immutable files and synthetic_local scope")
        if len(self.sha256) != 64 or any(ch not in "0123456789abcdef" for ch in self.sha256.lower()):
            raise ValueError("sha256 must be a SHA-256 hex digest")


@dataclass(frozen=True)
class VerificationReport:
    valid: bool
    protocol_validity: ProtocolValidity
    recomputed_disposition: Optional[Disposition]
    eligible_candidate_id: Optional[str]
    failures: Tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.valid, bool) or not isinstance(self.protocol_validity, ProtocolValidity):
            raise TypeError("verification validity fields have invalid types")
        if self.recomputed_disposition is not None and not isinstance(self.recomputed_disposition, Disposition):
            raise TypeError("recomputed_disposition must use Disposition")
        if not isinstance(self.failures, tuple) or any(not isinstance(value, str) or not value.strip() for value in self.failures):
            raise TypeError("failures must be a tuple of nonempty strings")
        if self.valid and self.failures:
            raise ValueError("a valid verification report cannot contain failures")


def _payload_digest(payload: Mapping[str, Any]) -> str:
    return digest_bytes(canonical_bytes(_deep_thaw(payload)))


def _deep_freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _deep_freeze(item) for key, item in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(_deep_freeze(item) for item in value)
    return value


def _deep_thaw(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _deep_thaw(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_deep_thaw(item) for item in value]
    return value


def _validate_preregistration_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, Mapping):
        raise TypeError("preregistration payload must be a mapping")
    keys = set(payload)
    required = set(PREREGISTRATION_REQUIRED_FIELDS)
    if keys != required:
        raise ValueError(f"preregistration fields mismatch; missing={sorted(required - keys)}, unknown={sorted(keys - required)}")
    result = _deep_thaw(payload)
    for name in ("schema_version", "protocol_version", "preregistration_id", "generation_id", "execution_commit",
                 "execution_digest", "root_c_commit", "workload_generator", "workload_version", "scenario",
                 "fault_point", "fault_schedule", "threshold_rationale"):
        value = result[name]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a nonempty string")
    if result["schema_version"] != PREREGISTRATION_SCHEMA_VERSION:
        raise UnsupportedSchemaVersionError(
            "UNKNOWN_PROTOCOL_SCHEMA_VERSION: schema_version must be the frozen const "
            f"{PREREGISTRATION_SCHEMA_VERSION!r}, found {result['schema_version']!r}"
        )
    for name in ("preregistration_id", "generation_id"):
        _require_payload_id(result[name], name)
    if result["parent_generation_id"] is not None and (not isinstance(result["parent_generation_id"], str) or not result["parent_generation_id"].strip()):
        raise ValueError("parent_generation_id must be a nonempty string or null")
    if result["parent_generation_id"] is not None:
        _require_payload_id(result["parent_generation_id"], "parent_generation_id")
    for name in ("execution_digest",):
        validate_digest(result[name])
    if not isinstance(result["seed"], int) or isinstance(result["seed"], bool):
        raise ValueError("seed must be an integer")
    if result["scope"] != Scope.SYNTHETIC_LOCAL.value:
        raise ValueError("scope must be synthetic_local")
    for name in ("fixture_digests", "dimension_bounds", "fresh_process_requirements", "runtime_identity",
                 "environment_identity", "configuration_identity", "resource_bounds", "artifact_policy_refs"):
        if not isinstance(result[name], Mapping):
            raise ValueError(f"{name} must be a mapping")
    if not result["dimension_bounds"] or not result["resource_bounds"]:
        raise ValueError("dimension_bounds and resource_bounds must declare bounded values")
    if not isinstance(result["threshold"], Mapping) or not result["threshold"]:
        raise ValueError("an experiment-local threshold must be preregistered")
    fixture_digests = result["fixture_digests"]
    if not fixture_digests:
        raise ValueError("at least one fixture digest is required")
    _require_patterned_keys(fixture_digests, _FIXTURE_KEY_PATTERN, "fixture_digests")
    for digest in fixture_digests.values():
        validate_digest(digest)
    for name in ("expected_run_ids", "expected_attempt_ids"):
        values = result[name]
        if not isinstance(values, (list, tuple)) or not values or any(not isinstance(v, str) or not v.strip() for v in values) or len(set(values)) != len(values):
            raise ValueError(f"{name} must contain unique nonempty identities")
        for value in values:
            _require_payload_id(value, f"{name} entries")
    _require_patterned_keys(result["dimension_bounds"], _BOUND_KEY_PATTERN, "dimension_bounds")
    _require_patterned_keys(result["resource_bounds"], _BOUND_KEY_PATTERN, "resource_bounds")
    processes = result["fresh_process_requirements"]
    if set(processes) != set(result["expected_attempt_ids"]) or any(not isinstance(v, bool) for v in processes.values()):
        raise ValueError("fresh_process_requirements must specify every expected attempt")
    confirmation = result["fault_injection_confirmation"]
    if not isinstance(confirmation, Mapping) or set(confirmation) != {"required", "method"} or not isinstance(confirmation["required"], bool) or not isinstance(confirmation["method"], str) or not confirmation["method"].strip():
        raise ValueError("fault_injection_confirmation must declare required and method")
    metrics = result["metrics"]
    metric_fields = {"metric_id", "unit", "derivation", "aggregation", "required", "denominator", "exclusions"}
    if not isinstance(metrics, (list, tuple)) or not metrics:
        raise ValueError("metrics must be a nonempty sequence")
    metric_ids = []
    for metric in metrics:
        if not isinstance(metric, Mapping) or set(metric) != metric_fields:
            raise ValueError("each metric must have exactly the frozen metric fields")
        for name in ("metric_id", "unit", "derivation", "aggregation", "denominator"):
            if not isinstance(metric[name], str) or not metric[name].strip():
                raise ValueError(f"metric {name} must be a nonempty string")
        _require_payload_id(metric["metric_id"], "metric metric_id")
        if not isinstance(metric["required"], bool) or not isinstance(metric["exclusions"], (list, tuple)):
            raise ValueError("metric required and exclusions have invalid types")
        for attempt_id in metric["exclusions"]:
            _require_payload_id(attempt_id, "metric exclusions entries")
        metric_ids.append(metric["metric_id"])
    if len(set(metric_ids)) != len(metric_ids):
        raise ValueError("metric IDs must be unique")
    validate_candidate_mechanisms(result["candidate_mechanisms"])
    validate_blocked_pre_attempt_state(result["blocked_pre_attempt_state"])
    if (not isinstance(result["allowed_exclusions"], (list, tuple)) or
            any(v not in result["expected_attempt_ids"] for v in result["allowed_exclusions"]) or
            len(set(result["allowed_exclusions"])) != len(result["allowed_exclusions"])):
        raise ValueError("allowed_exclusions must be a subset of expected attempts")
    if not result["artifact_policy_refs"]:
        raise ValueError("effective ALLOW policy reference required for every governed artifact type")
    for decision in result["artifact_policy_refs"].values():
        if not isinstance(decision, Mapping) or set(decision) != {"decision", "decision_id"} or decision["decision"] != "ALLOW" or not isinstance(decision["decision_id"], str) or not decision["decision_id"].strip():
            raise ValueError("artifact policies must bind an exact ALLOW decision reference")
        _require_payload_id(decision["decision_id"], "artifact policy decision_id")
    for name in ("runtime_identity", "environment_identity", "configuration_identity"):
        for field, value in result[name].items():
            if not isinstance(field, str) or not field.strip():
                raise ValueError("runtime identity keys must be nonempty strings")
            if isinstance(value, Mapping):
                if set(value) != {"availability", "reason"} or value["availability"] != Availability.NOT_OBSERVED.value or not isinstance(value["reason"], str) or not value["reason"].strip():
                    raise ValueError("NOT_OBSERVED identity requires exactly availability and reason")
            elif not isinstance(value, str) or not value.strip():
                raise ValueError("identity values must be nonempty strings or reasoned NOT_OBSERVED")
    # JSON round-tripping also rejects non-JSON objects and non-finite numbers.
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return json.loads(encoded)


def seal_preregistration(payload: Mapping[str, object]) -> SealedPreregistration:
    """Validate a closed preregistration payload and freeze its canonical digest."""
    validated = _validate_preregistration_payload(payload)
    return SealedPreregistration(validated, _payload_digest(validated))


def verify_preregistration(value: SealedPreregistration) -> ProtocolCheck:
    """Revalidate a sealed payload and independently compare its canonical digest."""
    if not isinstance(value, SealedPreregistration):
        raise TypeError("value must be SealedPreregistration")
    failures = []
    try:
        validated = _validate_preregistration_payload(value.payload)
        if _payload_digest(validated) != value.digest:
            failures.append("digest mismatch")
    except (TypeError, ValueError) as error:
        failures.append(str(error))
    validity = ProtocolValidity.INVALID if failures else ProtocolValidity.VALID
    return ProtocolCheck("preregistration-verification", validity, tuple(failures),
                         str(value.payload.get("preregistration_id", "unknown")),
                         str((value.payload.get("expected_run_ids") or ["unknown"])[0]))
