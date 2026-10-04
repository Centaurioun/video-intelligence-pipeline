# H3-F03 Split Implementation Plan

> **For implementation:** Use the repository's `dispatching-parallel-agents` workflow for genuinely independent, dependency-safe work. Do not use stock `subagent-driven-development` as the default executor. Steps use checkbox syntax for tracking.

**Goal:** Implement F03 as three independently testable milestones so decision semantics, deterministic verification, and CLI integration cannot collapse into one HEAVY_CPU monolith.

**Architecture:** M1 owns the decision procedure, closed disposition schema, and decision tests, and freezes a typed API at its terminal commit. M2 consumes that API to bind and verify preregistration, current-run observations, decisions, and output safety; M3 consumes the frozen decision and verifier APIs for machine-readable CLI operations and end-to-end scale/restart decision integration. M2 may overlap only with M3 read-only/fixture work after M1's API freeze; M3 implementation waits for M2's verifier interface freeze.

**Tech Stack:** Python; the repository's existing Gate-2 package/test conventions; JSON Schema; current F02 generated/synthetic apparatus and exact dependency receipts. No new runtime dependency is planned.

**Authority:** H3-F03 Frozen Core `h3-f03-core-v1.0.0`, SHA-256 `426dffec0606b65f50dd73e1d90aa9c98cb90e68233db05ee45d6d7e2166e037`; prebuild audit commit `f559a401c5967f9b69fc3e5c1f5f1855501ba447`.

## Global Constraints

- F02 is not `BUILD_GREEN`; no M1 implementation starts until an exact F02 `BUILD_GREEN` candidate, receipt, current dependency set, and launch reconciliation exist.
- A changed consumed contract marks F03 `DIRTY_BY_CONTRACT_DELTA`; reconcile before using any descendant result.
- Preserve exact BR-1..BR-9 meanings and precedence: BR-9, BR-2, BR-3, BR-7, BR-4, BR-5, BR-6, BR-8, BR-1.
- `NOT_OBSERVED` is an availability/status value, never an evidence class, numeric zero, or proof of BR-1.
- Every mechanism row must contain boolean `adoption: false`; BR-8 means eligibility for a separately authorized later comparison only.
- No request field, environment variable, preset, or CLI option selects or activates infrastructure. Infrastructure mapping is frozen by the reviewed decision implementation.
- Historical Attempt-4 measurements are historical context/oracle constraints only and cannot populate a current carrier, repetition, crossing, or clean negative.
- Every result carries `scope: "generated_synthetic"`, `production_eligible: false`, `gate_promotion: false`, and `mechanism_adopted: false` as verifier-owned constants.
- Generated/synthetic scope only; no protected/archive media, provider/cloud activity, model download, production output, Gate promotion, or canonical-main integration.
- F03 measurement execution uses the HEAVY_CPU lease in resource-policy-v5; decision, verification, and fixture tests are lightweight work and do not consume a HEAVY_CPU measurement lease.

## Review Focus

- Missing carrier versus complete negative: `NOT_OBSERVED` must route to BR-7 and never to BR-1; covered by M1 and verifier mutation tests.
- Same observation with changed dependency/workload/config/fault/repetition identity: verification rejects before evaluating a numeric crossing; covered by M2 mutation matrix.
- Attempt-4 values copied into current observation slots: verifier rejects by historical identity/provenance; covered by M2 and M3 end-to-end tests.
- Caller-supplied mechanism, eligibility, or output flags: closed schema/CLI reject or recompute them; all outputs retain `adoption=false`; covered by M1, M2, and M3.
- Valid, reproduced crossing with ambiguous or unmapped class: BR-5/BR-6 remain reachable without mechanism adoption; covered by M1 decision tests.

---

## Entry Gate: F02 and Launch Reconciliation

This is a readiness condition, not an F03 implementation milestone. The prebuild audit at `f559a401…` explicitly records `f02_dependency_state: NOT_OBSERVED_UNRESOLVED_HARD_BUILD`, with no F02 `BUILD_GREEN` head or receipt. Its reviewed status `F03_PREBUILD_ORACLES_READY` does not satisfy the HARD_BUILD dependency.

- [ ] Confirm one exact H3-F02 `BUILD_GREEN` head and terminal receipt exist in durable run state.
- [ ] Confirm F02 itself is reconciled to exact current F01, C04, and E05 heads and consumed fingerprints; in particular, do not treat the prebuild audit's then-unbound C04/E05 as implementations.
- [ ] Compare F02's produced workload, metric, fault, observation, attempt, and provenance interfaces with the F03 frozen core and prebuild oracle matrix.
- [ ] Record launch base, dependency heads, candidate generation, branch/worktree, resource lease, and contract deltas in the F03 launch overlay/run state.
- [ ] If any required interface or semantic assumption differs, mark the packet `DIRTY_BY_CONTRACT_DELTA` and reconcile the frozen packet before implementation.

**Gate:** M1 enters `READY` only after all checks above pass. Otherwise retain `PARKED`/`BLOCKED` with exact missing evidence; do not write product files or run F03 measurements.

## Frozen API at the End of M1

M1 exports these names from `gate2.decision`; M2 and M3 consume them without signature changes. M1's terminal handoff records the API text and its digest. Any later signature/meaning change is a contract delta and invalidates dependent work until reconciled.

```python
from dataclasses import dataclass
from enum import Enum
from typing import Mapping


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
    direction: str             # "upper" or "lower"
    value: int | float
    required_repetition_ids: tuple[str, ...]


@dataclass(frozen=True)
class MetricObservation:
    metric_id: str
    repetition_id: str
    status: ObservationStatus
    value: int | float | None
    unit: str | None
    evidence_class: str | None  # canonical evidence class; None for NOT_OBSERVED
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

The function accepts no mechanism mapping, mechanism-selection, policy-request, or adoption argument. It emits the nine fixed mechanism rows in the audit-defined order. Decision precedence is deterministic; complete current-run measured observations with no crossing can reach BR-1, while carrier/coverage gaps and C7 reach BR-7. BR-9 is exclusively the pre-run unmet-precondition stop. The closed `schemas/gate2/disposition.json` describes `DecisionResult.to_dict()` including the four immutable safety fields and a digest over the canonical payload before the digest field is added.

`ObservationStatus.OBSERVED` is distinct from canonical evidence class `MEASURED`; numeric outcome logic accepts only their valid combination. `NOT_OBSERVED` remains a status with no numeric value and no evidence class.

## Milestone 1: Decision Procedure, Schema, and Unit Tests

**Files:**

- Create/modify: `src/gate2/decision.py`
- Create/modify: `schemas/gate2/disposition.json`
- Create/modify: `tests/gate2/unit/test_decision.py`
- Durable state: `.orchestration/remaining-work/runs/H3-F03/milestones/M1/`

**Consumes:** F02 `BUILD_GREEN` receipt and reconciled F02 measurement/provenance contracts; prebuild oracle matrix from commit `f559a401…`.

**Produces:** Exact frozen API above, closed disposition schema, unit tests covering every BR branch, and an M1 handoff with API digest and candidate HEAD.

- [ ] Confirm the F02 entry gate and create the M1 run record with exact base/dependency SHA and write ownership.
- [ ] Add tests for the nine branch meanings, branch precedence, each C1-C7 class, one-class-only attribution, fixed mechanism row order, and deterministic decision digest.
- [ ] Add tests proving `NOT_OBSERVED` is not a class or zero, missing carrier/coverage cannot yield BR-1, and a complete no-crossing measured case can yield BR-1.
- [ ] Add tests proving all mechanism rows have literal boolean `adoption is False`, BR-8 never implies adoption, and non-BR-8 results cannot claim eligibility.
- [ ] Implement only `decision.py` to satisfy those tests; accept the typed `DecisionInput` contract above and keep mechanism mapping internal/fixed.
- [ ] Define a closed disposition schema with `additionalProperties: false` at every object level, exact BR enum, fixed safety flags, nine mechanism records, and digest shape.
- [ ] Run the focused decision test command from the F03 core and schema validation using the repository's existing schema validator.
- [ ] Review the exported names/signatures, serialize a representative clean-negative and BR-8 result, and bind their schema-valid shape to the unit tests.
- [ ] Write the M1 handoff recording `BASE_SHA`, `HEAD_SHA`, changed paths, test command/result, API source text digest, schema digest, dependency receipt, contract deltas, and open Problems.
- [ ] Mark the API `FROZEN_M1` only when tests and schema checks pass; commit M1 paths as one coherent milestone checkpoint.

**M1 exit gate:** no open API ambiguity; API digest recorded; all BR semantics and safety invariants covered. M2 and read-only M3 fixture work remain parked until this exit gate.

## Milestone 2: Deterministic Verifier and Adversarial Mutation Matrix

**Files:**

- Create/modify: `src/gate2/verify.py`
- Create/modify: `tests/gate2/unit/test_verify.py`
- Durable state: `.orchestration/remaining-work/runs/H3-F03/milestones/M2/`
- Read-only consumption: M1 `decision.py`, disposition schema, and API digest.

**Consumes:** M1 `FROZEN_M1` API and exact M1 candidate; F02 exact candidate/receipt; frozen preregistration and run/evidence artifact shapes.

**Produces:** Typed verifier input/result API, deterministic verifier, unit tests for the mutation matrix, and a verifier API digest for M3.

The verifier owns stale/incomplete rejection before decision evaluation. Its input must bind the exact freeze digest, candidate/dependency heads, workload/configuration identities, metric definitions/units/bounds/direction, repetition identities/completion, fault schedule, observation carrier/evidence state, and decision digest. It calls M1 `decide(request=DecisionInput(...))` only after the frozen envelope passes validation. It never uses Attempt-4 data as a current observation.

- [ ] Bind the M1 API digest and exact F02/M1 heads in the M2 run record; reject stale M1 or F02 identities before tests execute.
- [ ] Freeze the verifier input/result types and validation order in `verify.py`: preregistration/freeze, dependency identity, policy/identity, protocol shape, carrier/coverage, current observation provenance, decision digest, output safety.
- [ ] Add one adversarial test per oracle mutation: freeze digest; dependency head; workload identity; config identity; fault schedule; metric unit; bound/direction; repetition plan/completion; evidence class; decision digest; mechanism adoption; eligibility; output safety flags; `NOT_OBSERVED` inflation; historical Attempt-4 provenance.
- [ ] Assert each mutation fails closed with its stable machine-readable rejection code before a crossing or clean-negative conclusion is returned.
- [ ] Add positive controls for a valid BR-1 negative, a valid reproduced crossing reaching BR-8 eligibility, and explicit BR-7 when a carrier or coverage is unavailable.
- [ ] Implement `verify.py` using only frozen input identities and M1 decision API; reject unknown fields and caller-supplied infrastructure choices.
- [ ] Run focused verifier plus decision/schema regressions; run the test suite entrypoint required by the reconciled F02 receipt for its apparatus interfaces.
- [ ] Write the M2 handoff with verifier API/signature digest, mutation-to-test mapping, exact candidate SHA, checks, and any contract delta; mark `FROZEN_M2` only after the focused gates pass.

**M2 exit gate:** every mutation oracle is executable and fails closed; valid BR-1 and BR-8 cases pass; no historical value can satisfy a current observation slot. M3's CLI implementation waits for this verifier API freeze.

## Milestone 3: CLI, Integration Tests, and Scale/Restart Decision Integration

**Files:**

- Create/modify: `src/gate2/cli.py`
- Create/modify: `tests/gate2/integration/test_cli.py`
- Create/modify: `tests/gate2/integration/test_scale_restart_decision.py`
- Durable state: `.orchestration/remaining-work/runs/H3-F03/milestones/M3/`

**Consumes:** Frozen M1 and M2 APIs; exact F02 measurement/restart fixtures and candidate; immutable integration fixture identities.

**Produces:** Machine-readable F03 CLI and black-box tests for decision/verification flow, scale/restart evidence and historical firewall.

**CLI contract:** `python -m gate2.cli f03 decide --input <json> [--output <json>]` validates with M2, calls M1, validates the closed output schema, and emits canonical JSON. `python -m gate2.cli f03 verify --input <json>` emits a machine-readable verification result. Inputs contain evidence/identity fields only; there is no infrastructure name/selection flag, mechanism activation flag, policy override, evidence-class override, or mutable bound option on a decision request. Exit code is `0` for a verified disposition, `2` for invalid/stale/incomplete input, and `64` for CLI syntax/unknown fields. Outputs always carry the four M1/M2-owned safety fields.

- [ ] After M1 API freeze, create read-only scale/restart fixture descriptors and mutation-case fixtures under the M3 run fixture directory; do not edit M2-owned source/tests or decide new semantics in fixtures.
- [ ] Once M2 API is frozen, bind its API digest, M1 digest, F02 receipt, and exact fixture hashes in the M3 run record.
- [ ] Add black-box CLI tests for canonical deterministic JSON, exit codes, unknown-field rejection, no infrastructure selection surface, safety flags, BR branch preservation, and schema conformance.
- [ ] Add `test_scale_restart_decision.py` using F02's exact generated restart/recovery fixtures: complete measured recovery with no bound crossing; repeated valid crossing; missing carrier; incomplete repetition; changed F02 head; and Attempt-4 values offered as current observations.
- [ ] Assert the CLI routes all cases through M2 verification before M1 disposition and cannot turn missing evidence into a clean negative or BR-8 into adoption.
- [ ] Implement only CLI wiring and integration adapters required to consume the frozen APIs; do not add workload generation or heavy measurements to CLI code.
- [ ] Run the focused four-file test command from the frozen core, full `tests/gate2/`, F02-required recovery regressions, schema validation, and `git diff --check`.
- [ ] Write M3 handoff recording exact M1/M2/F02 API and candidate refs, changed paths, tests, contract deltas, Problems, and final candidate generation.

**M3 exit gate:** CLI/integration path proves the end-to-end current evidence flow and every hard safety oracle against exact candidate identities. A `BUILD_GREEN` result is only synthetic/generated scope and does not promote a Gate or satisfy production readiness.

## Concurrency and Ownership Map

| Work item | Earliest start | Write ownership | Relationship |
|---|---|---|---|
| M1 decision/schema/tests | F02 entry gate passes | Three M1 paths only | Sole writer; freezes shared API |
| M2 verifier and mutation tests | M1 API frozen | Two M2 paths only | May execute alongside fixture preparation |
| M3 fixture descriptor/mutation data preparation | M1 API frozen | `.orchestration/remaining-work/runs/H3-F03/milestones/M3/fixtures/` only | Read-only with respect to product code; may overlap M2 |
| M3 CLI and CLI tests | M2 verifier API frozen | `cli.py`, `test_cli.py`, and `.orchestration/remaining-work/runs/H3-F03/milestones/M3/cli/` only | Hard dependency on M2 contract |
| M3 scale/restart integration test | M1 API frozen for fixtures; implementation after M2 API freeze | `test_scale_restart_decision.py` and `.orchestration/remaining-work/runs/H3-F03/milestones/M3/integration/` only | Fixture prep may overlap M2; runnable integration waits for verifier |
| Final F03 focused/full regression | M1, M2, M3 candidates integrated | No parallel writers | Serial candidate-bound verification |

If a fixture uncovers a required semantic change to M1 or F02, record a contract delta and stop affected descendants; do not silently patch the frozen API.

## Final Verification and Completion

- [ ] Confirm exact F02, M1, M2, and M3 candidate identities and handoffs; no stale descendant result is integrated.
- [ ] Run: `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/gate2/unit/test_decision.py tests/gate2/unit/test_verify.py tests/gate2/integration/test_cli.py tests/gate2/integration/test_scale_restart_decision.py`.
- [ ] Run: `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/gate2/` and the focused F02 recovery/verifier regressions named by its receipt.
- [ ] Validate `schemas/gate2/disposition.json` against all serialized outputs and run `git diff --check`.
- [ ] Confirm no protected/archive inputs, provider/cloud calls, model activity, heavy work outside the lease, forbidden request fields, output-flag changes, or Attempt-4/current-evidence conflation occurred.
- [ ] Queue the H3 feature-level code review on the asynchronous VERIFY frontier for the exact `BUILD_GREEN` candidate; this review does not block unrelated BUILD work.
- [ ] Persist the compact F03 handoff and execution-branch checkpoint; report canonical-main observation separately and do not integrate to `main`.

## Self-Review

The prebuild audit matrix is the normative branch/class/mutation oracle. The milestone map assigns each oracle to a test-owning milestone; the frozen API has one authority point; verifier semantics precede CLI consumption; and scale/restart integration tests exercise current F02 fixtures without moving heavy measurement into M3. Search this plan for `TBD`, `TODO`, and `implement later` before execution. F02 remains an explicit hard entry gate throughout.
