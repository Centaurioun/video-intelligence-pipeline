# H3-F03 M1 API Contract

**Status:** Proposed for implementation; becomes frozen only at the M1 exit gate.
**Authority:** `h3-f03-core-v1.0.0` SHA-256 `426dffec0606b65f50dd73e1d90aa9c98cb90e68233db05ee45d6d7e2166e037`; prebuild audit commit `f559a401c5967f9b69fc3e5c1f5f1855501ba447`.
**Consumers:** M2 `verify.py`, M3 `cli.py`, and M3 scale/restart decision integration tests.

## Public symbols

Module: `src/gate2/decision.py` (import package name: `gate2.decision`).

```python
class DeficitClass(str, Enum):
    C1 = "C1-capacity"
    C2 = "C2-latency"
    C3 = "C3-durability"
    C4 = "C4-concurrency"
    C5 = "C5-recovery-time"
    C6 = "C6-failure-amplification"
    C7 = "C7-observability"


class Disposition(str, Enum):
    NO_DEFICIT_OBSERVED = "BR-1"
    RUN_INVALID_POLICY_OR_IDENTITY = "BR-2"
    PROTOCOL_INVALID = "BR-3"
    DEFICIT_NOT_REPRODUCED = "BR-4"
    CLASSIFICATION_AMBIGUOUS = "BR-5"
    NO_MECHANISM_MAPPED = "BR-6"
    INSUFFICIENT_OBSERVABILITY = "BR-7"
    MECHANISM_ELIGIBLE_FOR_LATER_EVALUATION = "BR-8"
    PRECONDITION_UNMET = "BR-9"


class ObservationStatus(str, Enum):
    OBSERVED = "OBSERVED"
    NOT_OBSERVED = "NOT_OBSERVED"


@dataclass(frozen=True)
class MetricBound:
    metric_id: str
    unit: str
    direction: str
    value: int | float
    required_repetition_ids: tuple[str, ...]


@dataclass(frozen=True)
class MetricObservation:
    metric_id: str
    repetition_id: str
    status: ObservationStatus
    value: int | float | None
    unit: str | None
    evidence_class: str | None
    carrier_available: bool
    coverage_complete: bool
    carrier_ref: str | None
    source_attempt_id: str


@dataclass(frozen=True)
class DecisionInput:
    precondition_failures: tuple[str, ...]
    policy_identity_valid: bool
    protocol_valid: bool
    bounds: Mapping[str, MetricBound]
    observations: Mapping[str, tuple[MetricObservation, ...]]
    crossing_reproduced: bool
    classes_by_metric: Mapping[str, tuple[DeficitClass, ...]]


@dataclass(frozen=True)
class DecisionResult:
    disposition: Disposition
    mechanism_eligible: bool
    smallest_missing_mechanism: str | None
    mechanisms: tuple[Mapping[str, object], ...]
    notes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]: ...


def decide(*, request: DecisionInput) -> DecisionResult: ...
```

## Call and result rules

- No `mechanism_mapping`, `mechanism`, `adoption`, or infrastructure-selection argument exists on the public API.
- `policy_identity_valid`, `protocol_valid`, `precondition_failures`, carrier availability, coverage, status/evidence class, required repetition IDs, and reproduced crossing remain separate inputs; callers cannot collapse them into one `deficit` boolean.
- `ObservationStatus.NOT_OBSERVED` requires `value=None` and `evidence_class=None`; it cannot be converted to zero or count as a complete negative observation.
- Numeric decision logic accepts an observation only when status is `OBSERVED` and its separate canonical evidence class is exactly `MEASURED`.
- BR-9 means pre-run precondition failure only. BR-2 is policy/identity invalid after preconditions; BR-3 is invalid protocol; BR-7 handles missing carrier, incomplete coverage, or the C7 terminal condition; BR-4 is a non-reproduced valid crossing; BR-5 is unresolved multiple-class attribution; BR-6 is no fixed mapping; BR-8 is later-evaluation eligibility without authority; BR-1 is a complete current-run negative.
- The stable branch precedence is `BR-9 > BR-2 > BR-3 > BR-7 > BR-4 > BR-5 > BR-6 > BR-8 > BR-1`.
- C1-C7 descriptions, positive patterns, and false-suggestion discriminators follow `decision-matrix.json` from prebuild audit commit `f559a401c5967f9b69fc3e5c1f5f1855501ba447`; C7 never maps to a mechanism.
- `DecisionResult.to_dict()` emits exactly `disposition`, `mechanism_eligible`, `smallest_missing_mechanism`, `mechanisms`, `notes`, `scope`, `production_eligible`, `gate_promotion`, `mechanism_adopted`, and `disposition_digest`.
- The mechanism array has the fixed nine-row order from the audit; each row has exact boolean `adoption: false`; only the BR-8 eligible mechanism may have `eligible_for_later_evaluation: true`.
- Safety values are constants: `scope="generated_synthetic"`, `production_eligible=false`, `gate_promotion=false`, `mechanism_adopted=false`.
- `disposition_digest` is SHA-256 over canonical JSON of all preceding result fields in lexicographic-key order, UTF-8, compact separators, with non-finite numbers rejected.

## M2/M3 compatibility rule

M2 calls `decide(*, request: DecisionInput)` only after validating all frozen identities and observation provenance. M3 calls the M2 verifier before decision serialization using `python -m gate2.cli f03 decide --input <json> [--output <json>]` or `python -m gate2.cli f03 verify --input <json>`. Consumers may not construct a second branch enum, duplicate class mapping, infer from missing fields, or reinterpret BR-8 as execution authority. An API change after M1 requires an explicit contract delta, descendant invalidation, and a new API freeze digest.

## Schema boundary

`schemas/gate2/disposition.json` is closed at every object level. It constrains exact BR values; exact safety constants; nine unique mechanism identifiers in frozen order; adoption literal `false`; eligibility consistency with BR-8; nullable smallest mechanism; and a 64-character lowercase hex digest. The schema validates shape and constants; M2 validates that the digest and provenance are true for the frozen inputs.
