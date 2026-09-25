# Gate 2 Falsification Matrix — Stage 05

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-r`  
**Stage:** 05 — adversarial falsification and no-premature-infrastructure audit  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Stage-04 input head:** `0ab357ed69e465bc5f79a05786a3f1c02ac869d4`  
**Prompt blob:** `605d24ed57241381451e32d4b5cb612ef2b1774c`  
**Authority:** Chapter-2A protocol/design only; no empirical execution, provider/model activity, protected media, infrastructure adoption, Gate promotion, or canonical-main mutation.

## 1. Falsification standard

A defense passes only if an adversarial but protocol-conforming reader cannot turn missing attempts, retries, state ambiguity, invalid constructed conditions, cherry-picked workload tiers, or mechanism language into a stronger conclusion than the evidence supports.

Residual classification is separate from decision state:

- `ROOT_R_CLOSED` — Root-R can close the scientific-design defect now.
- `CROSS_GATE_CONVERGENCE_REQUIRED` — common statistical treatment must be settled with Root-T/common convergence.
- `DEFERRED_INTERFACE_BINDING` — scientific rule is frozen; exact accepted-software/API/collector binding waits for Chapter 2B/R2.
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` — values/applicability require accepted earlier-gate or target-population evidence.

## 2. Adversarial matrix

| ID | Attack | Exploit path if unguarded | Stage-05 closure | Decision state | Residual |
| --- | --- | --- | --- | --- | --- |
| F05-01 | Survivor-only throughput | Summarize only successful attempts, making a failure-heavy run look fast. | Decision-bearing report must preserve planned units, launches, first-attempt outcomes, total attempts, failures, completed units, retry burden, and cohort time; success-conditioned metrics are secondary only. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-02 | Hidden failed attempts / launch ambiguity | A process starts or creates effects before a ledger row exists, then failure is relabeled “not launched.” | Planned-unit identity precedes launch; every planned unit closes; unknown launch state stays explicit; proven accounting loss → `INVALID_PROTOCOL`, otherwise missing required launch observation → `INSUFFICIENT_EVIDENCE`. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-03 | Retry masking | A successful retry overwrites the parent failure or restarts the denominator/clock. | Retry has a new immutable identity; first-attempt outcome remains; retry never resets primary cohort clock/denominator; eventual success is separate episode-level information. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-04 | Inconsistent warm/cold boundaries | Warm preconditioning work is hidden, reset semantics differ, or lower-level caches are claimed cleared without evidence. | Warm attempt links preconditioning identity; preconditioning cost/effects are separately recorded; steady-state metric is labeled; compared arms share application-state semantics; stronger cache claims require observation. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-05 | Invalid fault construction | Fault never fires, fires after completion, or misses the declared progress/durability window but episode is called recovery-under-fault success. | Target-window reach and actual fault/interruption delivery must be observed and attributable; undelivered/out-of-window fault cannot populate recovery-under-fault success. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-06 | Recovery false positive | Exit zero, self-reported resume state, or eventual output is treated as complete recovery. | Frozen durability frontier/required-effect checks and all applicable completeness/integrity validators must pass; missing load-bearing validation → `INSUFFICIENT_EVIDENCE`. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-07 | Contention ambiguity | “Intended” overlap is assumed realized; differing workload/state arms confound the contrast. | Realized overlap evidence is required; absent overlap evidence cannot mean “no contention effect”; paired reference matches all non-contention material dimensions. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-08 | Scale-tier outcome selection | Choose the worst tier to manufacture a representative deficit or the best tier to manufacture adequacy. | All preregistered profiles in scope remain reportable; representativeness is prospective; stress-only stays stress-only; no null-result escalation past frozen envelope. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-09 | Premature mechanism adoption | `ELIGIBLE_FOR_LATER_EVALUATION` is read as permission to implement/adopt. | Deficit → abstract class eligibility → later comparison → product/implementation selection → adoption authority remain separate transitions; none is implied by the previous one. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-10 | Named-infrastructure recommendation leakage | A named queue/database/service/scheduler becomes the de facto frozen architecture because it appears in the protocol. | Named infrastructure may appear only as prohibition/nonbinding illustration; it cannot be a required/default scientific-core recommendation. | `FROZEN_SCIENTIFIC_CORE` | `ROOT_R_CLOSED` |
| F05-11 | Current-archive fact fabrication | Tier/profile values are populated from assumed archive size, concurrency, hardware, or failure incidence. | Representative values and conditional scenario activation require accepted prior-gate/population evidence and prospective freeze. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |
| F05-12 | Post-hoc statistical rule | Thresholds, repeat counts, censoring, uncertainty, or multiplicity are chosen after outcomes to get a desired state. | Root-R freezes “prospective and fail-closed”; exact shared numeric/statistical rules route to Root-T/common convergence. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | `CROSS_GATE_CONVERGENCE_REQUIRED` |
| F05-13 | Exact-interface leakage | Attempt reservation, reset, injection, overlap, validator, reducer, API, path, or command is frozen before accepted software exists. | Scientific observability/validity requirements are frozen; exact runtime/serialization bindings remain 2B/R2. | `DEFERRED_INTERFACE_BINDING` | `DEFERRED_INTERFACE_BINDING` |

## 3. Attempt/result-accounting reconstruction test

A valid decision-bearing result must permit this reconstruction without inference:

`frozen workload plan → planned unit → launch state → attempt(s) → retry/recovery relation → scenario/state provenance → metric availability → terminal outcome → integrity/completeness validation → decision cohort`.

The following are falsifiers:

- a planned unit with no auditable closure;
- an output/side effect with no attributable attempt;
- a launched attempt omitted because it failed or lacked a metric;
- a retry represented as mutation of its parent;
- a cohort clock or denominator restarted at the successful retry;
- a recovery episode whose constructed fault was not shown to have occurred validly;
- a contention claim whose realized overlap is not established;
- a decision-bearing summary made while required lineage/validation states are dangling.

## 4. No-premature-infrastructure scan

The pre-Stage-05 Root-R artifacts contain named infrastructure only in negative/nonbinding contexts (for example, explicit statements that named products/services, queues, schedulers, databases/vector services, or multi-writer architecture are not prescribed or adopted).

Stage 05 does not convert any of those references into a recommendation. The machine-readable contract now makes the boundary explicit:

- `named_infrastructure_may_be_required_or_default = false`;
- `eligibility_creates_implementation_authority = false`;
- `later_comparison_success_creates_adoption_authority = false`.

No current API/CLI/path/provider/model symbol is promoted into the frozen scientific core.

## 5. Residual register

| Residual ID | Item | Classification | Decision state | Next binding point |
| --- | --- | --- | --- | --- |
| R05-STAT | Exact materiality thresholds, repeat counts, censoring/uncertainty estimators, multiplicity/common statistical treatment. | `CROSS_GATE_CONVERGENCE_REQUIRED` | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Root-T/common convergence before scored execution. |
| R05-BIND | Exact attempt-ledger/launch-reservation serialization, cache/reset/warm-up controls, fault delivery controls, realized-overlap observation, validator commands, reducer/API/path wiring. | `DEFERRED_INTERFACE_BINDING` | `DEFERRED_INTERFACE_BINDING` | Chapter 2B/R2 against accepted final software. |
| R05-EVID | Representative workload/profile values, target-population construction, optional scenario applicability, evidence-backed stress envelope. | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | Prospectively from authorized prior-gate/population evidence. |

All Root-R-owned Stage-05 falsification defects are `ROOT_R_CLOSED`; the rows above are dependencies, not unresolved Root-R scientific defects.

## 6. Scope scan

Stage-05 authored content contains no:

- real workload/result claim;
- provider/model commitment or call;
- model download;
- protected/archive-media assumption or activity;
- scored execution;
- production render/export;
- Gate promotion;
- canonical-main mutation;
- exact Chapter-1/Chapter-2 implementation binding.

The Stage-05 terminal boundary is Stage 05 only. Stage 06 is not executed.
