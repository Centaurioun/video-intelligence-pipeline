"""Immutable domain vocabulary and records for local synthetic Gate-2 work."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional, Tuple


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


def _required(*values: str) -> None:
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError("required identity fields must be non-empty strings")


@dataclass(frozen=True)
class AttemptRecord:
    run_id: str
    attempt_id: str
    process_id: str
    terminal_state: AttemptTerminalState
    validity: ProtocolValidity

    def __post_init__(self) -> None:
        _required(self.run_id, self.attempt_id, self.process_id)
        if not isinstance(self.terminal_state, AttemptTerminalState) or not isinstance(self.validity, ProtocolValidity):
            raise TypeError("terminal_state and validity must use their closed enums")


@dataclass(frozen=True)
class MetricObservation:
    metric_id: str
    unit: str
    value: Optional[float]
    derivation: str
    source_id: str
    run_id: str
    attempt_id: str
    evidence_class: Optional[EvidenceClass]
    availability: Availability = Availability.OBSERVED
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        _required(self.metric_id, self.unit, self.derivation, self.source_id, self.run_id, self.attempt_id)
        if not isinstance(self.availability, Availability):
            raise TypeError("availability must use Availability")
        if self.evidence_class is not None and not isinstance(self.evidence_class, EvidenceClass):
            raise TypeError("evidence_class must use EvidenceClass")
        if self.availability is Availability.NOT_OBSERVED and self.value is not None:
            raise ValueError("unobserved metrics cannot carry a value")
        if self.availability is Availability.NOT_OBSERVED and not self.reason:
            raise ValueError("unobserved metrics require a reason")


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
        if not isinstance(self.raw_observations, tuple) or self.n != len(self.raw_observations):
            raise ValueError("n must equal the retained raw observation count")
        if self.n < 2 and any(value is not None for value in (self.minimum, self.maximum, self.mean)):
            raise ValueError("distribution statistics require at least two observations")


@dataclass(frozen=True)
class ArtifactRef:
    artifact_id: str
    path: str
    sha256: str
    artifact_type: str
    producer_attempt_id: str

    def __post_init__(self) -> None:
        _required(self.artifact_id, self.path, self.sha256, self.artifact_type, self.producer_attempt_id)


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
    schema_version: str
    protocol_version: str
    preregistration_id: str
    generation_id: str
    parent_generation_id: Optional[str]
    execution_commit: str
    execution_digest: str
    root_c_commit: str
    workload: WorkloadSpec
    fault: FaultSpec
    metric_ids: Tuple[str, ...]
    run_ids: Tuple[str, ...]
    attempt_ids: Tuple[str, ...]
    runtime_identity: Tuple[Tuple[str, str], ...]
    resource_bounds: Tuple[Tuple[str, Any], ...]
    policy_decision_refs: Tuple[str, ...]
    scope: Scope = Scope.SYNTHETIC_LOCAL

    def __post_init__(self) -> None:
        _required(self.schema_version, self.protocol_version, self.preregistration_id, self.generation_id,
                  self.execution_commit, self.execution_digest, self.root_c_commit)
        if self.scope is not Scope.SYNTHETIC_LOCAL:
            raise ValueError("preregistration scope must be synthetic_local")


@dataclass(frozen=True)
class ProtocolCheck:
    check_id: str
    validity: ProtocolValidity
    reasons: Tuple[str, ...]
    preregistration_id: str
    run_id: str

    def __post_init__(self) -> None:
        _required(self.check_id, self.preregistration_id, self.run_id)


@dataclass(frozen=True)
class AccountingSummary:
    expected_attempt_ids: Tuple[str, ...]
    observed_attempt_ids: Tuple[str, ...]
    completed: int
    failed: int
    omitted: int
    excluded: int


@dataclass(frozen=True)
class GenerationSpec:
    generation_id: str
    dimension: int
    dtype: str
    expected_rows: int
    expected_bytes: int

    def __post_init__(self) -> None:
        _required(self.generation_id, self.dtype)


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

    def __post_init__(self) -> None:
        _required(self.observation_id, self.run_id, self.attempt_id, self.generation_id, self.predicate)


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


@dataclass(frozen=True)
class RecoveryAssessment:
    assessment_id: str
    run_id: str
    attempt_id: str
    predicate_results: Tuple[Tuple[str, bool], ...]
    invariant_preserved: bool
    availability: Availability

    def __post_init__(self) -> None:
        _required(self.assessment_id, self.run_id, self.attempt_id)


@dataclass(frozen=True)
class DecisionResult:
    decision_id: str
    preregistration_id: str
    run_id: str
    disposition: Disposition
    rationale: str
    scope: Scope = Scope.SYNTHETIC_LOCAL

    def __post_init__(self) -> None:
        _required(self.decision_id, self.preregistration_id, self.run_id, self.rationale)
        if not isinstance(self.disposition, Disposition) or self.scope is not Scope.SYNTHETIC_LOCAL:
            raise ValueError("decision requires a closed disposition and synthetic_local scope")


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


@dataclass(frozen=True)
class BundleManifest:
    bundle_id: str
    files: Tuple[ArtifactRef, ...]
    sha256: str
    scope: Scope = Scope.SYNTHETIC_LOCAL

    def __post_init__(self) -> None:
        _required(self.bundle_id, self.sha256)


@dataclass(frozen=True)
class VerificationReport:
    report_id: str
    bundle_id: str
    valid: bool
    errors: Tuple[str, ...]
    derived_disposition: Optional[Disposition]

    def __post_init__(self) -> None:
        _required(self.report_id, self.bundle_id)
        if self.derived_disposition is not None and not isinstance(self.derived_disposition, Disposition):
            raise TypeError("derived_disposition must use Disposition")
