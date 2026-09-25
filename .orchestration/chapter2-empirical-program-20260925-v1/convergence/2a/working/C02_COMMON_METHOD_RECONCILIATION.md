# Chapter 2A Convergence — C02 Common-Method Reconciliation

**Program:** `chapter2-empirical-program-20260925-v1`  
**Stage:** `C02 — identity-lineage-missingness-evidence`  
**Scope:** non-statistical common-method reconciliation only  
**Convergence branch:** `planning/chapter2-empirical-program-20260925-v1/2a-convergence`  
**Frozen start:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**C02 prompt blob:** `9731a3f24210dd5ee39237d8034572cc96519a51`

## 1. Authority and boundary

C01 pinned the terminal P/Q/R/S/T heads, handoffs, Stage-06 receipts, and terminal artifacts. This stage reconciles those sealed inputs without editing root-owned files or rewriting root history. Terminal Root T at `a7bcb67b37e238d5c1b2d21d9004074da13d65d5` is the current common-method convergence authority; the earlier Root-T snapshot seen by Root R is history only.

Root T supplies common identity, lineage, missingness, evidence and versioning governance. P/Q/R/S retain Gate-specific primary science. A convergence resolution therefore cannot change a Gate's primary estimand, denominator, treatment science, practical threshold, reviewer science, or evidence actually observed.

C02 deliberately does not adjudicate uncertainty, multiplicity, inter-rater statistics or broader-study decision adequacy. Those are C03 surfaces.

## 2. Gate-0 identity and chronology — P-CONV-02

Root P freezes protocol `gate0-diagnostic-preregistration-v1.1.0` and primary analysis `gate0-primary-analysis-v1.0.0`. Protocol v1.1.0 supersedes v1.0.0 through a pre-execution falsification repair; no scored execution or outcome visibility occurred at that supersession. The primary `Delta_10` estimand, fixed positive-query denominator of 24, thresholds and query-level primary science remain unchanged.

The common lineage projection is:

- the Gate-0 diagnostic objective is one conceptual experiment family; C02 does **not** invent a concrete experiment ID;
- v1.0.0 and v1.1.0 remain immutable protocol-version identities in that experiment family, linked by their existing supersession chronology;
- `gate0-primary-analysis-v1.0.0` remains the immutable analysis identity for the frozen primary procedure;
- no scored Gate-0 run or attempt is instantiated by Chapter 2A;
- a future scored execution, if separately authorized, receives a new run identity bound to the governing frozen protocol/analysis/run bundle;
- a technical retry after failure/abort is a new attempt under the unchanged run and cannot overwrite the prior attempt;
- an independent repeat after an eligible completed run is a new run by default;
- exact ID grammar, registry, schema fields and serialization remain `DEFERRED_INTERFACE_BINDING` for 2B.

This resolves `P-CONV-02` under `T-C02-IDENTITY-LINEAGE-FREEZE` with the associated `T-C06-ANALYSIS-VERSIONING` rule. It does not modify P's primary estimand or denominator.

## 3. Gate-1 prior-Gate dependency — Q-P-GATE0-PREREQUISITE

`Q-P-GATE0-PREREQUISITE` is `T-C08-PRIOR-GATE-CONDITIONAL`. The dependency semantics are frozen, but the prerequisite is **not satisfied**.

C02 does not name any current Gate-0 protocol, root handoff, planning commit, or other design SHA as a validity-bearing Gate-0 empirical result. Future satisfaction requires both:

1. an exact validity-bearing Gate-0 terminal evidence milestone/receipt produced by the separately authorized empirical process; and
2. separate owner/coordinator authorization for the scored Gate-1 execution packet.

Until both exist, Gate-1 scored execution remains unavailable under this condition. Resolving the future condition will append a binding event; it will not rewrite the preregistration.

## 4. Q↔R and Q↔S shared-method checks

### Q↔R — `RESOLVED_NO_CONFLICT`

Gate 1 and Gate 2 are compatible on the C02 surfaces:

- repeated executions do not become independent scientific units by repetition alone;
- attempted failures remain visible and cannot be survivor-filtered out of a frozen comparison/accounting population;
- unavailability is distinct from execution failure and from quality;
- `NOT_OBSERVED` is not zero, inferiority, adequacy, or an evidence class;
- exclusions require frozen/provenanced rules and cannot be outcome-selected denominator repair;
- post-outcome scientific/result-bearing changes require versioned later work;
- both preserve common evidence strength and provenance boundaries.

No direct Q→R outcome dependency is created. Gate-specific estimands and numerical denominator consequences remain Gate-owned.

### Q↔S — `RESOLVED_NO_CONFLICT`

Gate 1 and Gate 3 are also compatible on the C02 surfaces. Q's semantic/model/provider timing remains candidate evidence only; S requires source-native presentation PTS/timebase/frame mapping for exact temporal claims. Missing review/observation does not become a negative observation. Human visual/audio observation in S requires attributable reviewer, target revision, modality, construct and coverage provenance; editorial usefulness remains `EDITORIAL_INFERENCE`.

No Q result is promoted into an editorial decision, exact edit boundary, or Gate-3 validation fact.

## 5. Gate-2 run/attempt/replicate boundary — R06-CM-02

Retries and recovery invocations are lineage-bearing **attempts**, not independent replicates. A retry after technical failure/abort/interruption receives a new attempt identity under the same frozen run only while the run-level scientific/execution bindings remain unchanged. It preserves its motivating/prior attempt relation.

A deliberate independent repetition after an eligible completed run is a **new run** by default, even when protocol/software/harness configuration is intentionally repeated. A later Gate-specific exception would have to be prospectively justified through the common override process. Exact serialization is a 2B interface binding.

## 6. Gate-2 ledger retention versus numerical denominator — R06-CM-03

Audit/lineage retention and numerical estimand inclusion are separate obligations:

- every planned/eligible launch, attempt, retry/recovery, terminal state, missing/unavailable metric and exclusion remains durable and auditable;
- a successful retry never erases the original failure;
- numerical inclusion/exclusion follows only the prospectively frozen Gate-2 estimand and exclusion rule;
- `EXCLUDED` may remove a unit from a particular analysis population only when the applicable exclusion/eligibility rule is valid and prospectively governed;
- exclusion never deletes the underlying lineage or its reason/timing.

Thus Root R's ledger requirement does not force every retained record into every numerical denominator, and the common denominator rule does not permit hidden history loss.

## 7. Gate-2 missingness/disposition crosswalk — R06-CM-04

`NOT_OBSERVED` remains an availability/state marker. It is not a universal missingness category, a negative observation, a measured zero, success, failure, or evidence class. Gate-2 decision states also remain distinct from common analysis dispositions.

| Gate-2 condition | Common disposition | Frozen reconciliation rule |
| --- | --- | --- |
| Eligible attempted execution fails, times out, is cancelled, or is interrupted before an eligible result | `RUNTIME_FAILURE` | Retain the exact Gate-2 terminal event and constructed/unplanned provenance; a constructed interruption is not an observed production failure. |
| Eligible completed opportunity yields no eligible target result and no more specific cause applies | `NO_RESULT` | No automatic denominator removal. |
| Frozen protocol/integrity requirement is violated | `INVALID_PROTOCOL` | Preserve the attempt/artifact lineage; no drop-and-recompute repair. |
| Planned capability/arm cannot be instantiated under frozen availability/eligibility conditions | `UNAVAILABLE_ARM` | Not runtime failure and not quality evidence. |
| Required planned assessment/measurement was not performed or recorded | `NOT_ASSESSED` | Evidence availability is `NOT_OBSERVED`; do not infer negative/zero. |
| Prospectively valid eligibility/exclusion rule removes a unit from a particular analysis population | `EXCLUDED` | Keep lineage/reason/timing; numerical effect follows the Gate-2 frozen estimand. |
| Metric/validation evidence unavailable | cause-dependent | Keep `NOT_OBSERVED`; use the most specific supported disposition such as `NOT_ASSESSED` or `RUNTIME_FAILURE`, never a fabricated zero/success. |
| `NOT_LAUNCHED_PREREQUISITE_FAILURE` / `PRECONDITION_UNMET` | cause-dependent or no scored-result disposition | Actual arm unavailability may map to `UNAVAILABLE_ARM`; an unsatisfied prior-Gate/authorization condition stays a precondition/conditional state and does not fabricate a scored result. |
| `INSUFFICIENT_EVIDENCE` | not a common missingness disposition | Keep the underlying disposition(s)/availability marker(s) that caused insufficiency. |
| `VALID_NO_DEFICIT`, deficit/eligibility outcomes | not missingness dispositions | They remain Gate-2 scientific decision outcomes. |

When several facts exist in one lineage, retain them all but choose the final common analysis disposition from the most specific causally supported category required by the frozen analysis. The workbench JSON carries the same crosswalk mechanically.

## 8. Gate-2 material-change versioning — non-statistical R06-CM-06

A workload-matrix version change can govern a prospective workload-profile change only when the frozen scientific protocol is unchanged. A matrix bump cannot legalize a material change to:

- estimand or metric science;
- denominator or missingness treatment;
- exclusion/eligibility rule;
- treatment/population definition;
- decision rule;
- result-bearing analysis logic.

Such a change requires the applicable common protocol and/or analysis version transition, with the original freeze retained. The exact statistical censoring estimator/treatment is outside C02 and remains a C03 matter where applicable.

## 9. Root-S evidence, temporal and human-observation check

Root S is compatible with `T-C05-EVIDENCE-PROVENANCE` and the canonical project invariants:

- assertion evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`;
- `NOT_OBSERVED` remains a state marker;
- a machine/producer assertion cannot become human visual/audio observation;
- human sensory observation cannot become `MEASURED` by relabeling;
- editorial usefulness/acceptability remains `EDITORIAL_INFERENCE` even when supported by measured or observed facts;
- visual/audio observations require attributable human event, exact target revision, modality, construct and coverage;
- missing/no-comment review never proves absence of a defect;
- semantic/model/provider/display seconds cannot become an exact source boundary;
- exact temporal authority requires source-native presentation PTS/timebase/frame evidence and deterministic mapping where coordinates differ;
- VFR frame identity is never derived as seconds × nominal FPS;
- later favorable revisions or criterion changes do not erase prior evidence/history.

This check is `RESOLVED_NO_CONFLICT`. Root S's Gate-specific review science remains intact. `S-T-IRR-01` is statistical/inter-rater methodology and is intentionally left to C03.

## 10. C03 boundary — not adjudicated here

The following items remain untouched by C02 and must not be interpreted as resolved by this memo:

- `P-CONV-01`
- `P-CONV-03`
- `Q-T-UNCERTAINTY-MULTIPLICITY`
- `Q-T-BROADER-STUDY-ADEQUACY`
- `R06-CM-01_GATE2_THRESHOLD_REPEAT_OWNERSHIP`
- `R06-CM-05_UNCERTAINTY_MULTIPLICITY_DEFAULTS`
- `R06-CM-06_STATISTICAL_CENSORING_METHOD_ONLY`
- `S-T-IRR-01`

They involve statistical inference, multiplicity, inter-rater methodology, broader-study decision adequacy, Gate-2 threshold/repeat statistical ownership, or the statistical part of censoring. C02 creates no conclusion on them.

## 11. Adversarial self-check

- **Root-history rewrite:** none. P/Q/R/S/T artifacts remain sealed read-only inputs.
- **Identity reuse:** none. C02 does not invent or recycle root historical IDs and does not instantiate a scored run.
- **Missing/failure disappearance:** none. All-attempt lineage and disposition provenance remain explicit; numerical denominator effects remain prospectively Gate-owned.
- **`NOT_OBSERVED` upgrade:** none. It remains an availability/state marker and never becomes an evidence class or negative fact.
- **Prior-Gate assumption:** none. `Q-P-GATE0-PREREQUISITE` remains operationally unsatisfied.
- **Temporal upgrade:** none. Semantic/model/provider time remains candidate evidence only.
- **Outcome-visible drift:** none. Material scientific/result-bearing changes require versioned later work.
- **2B binding:** none. Exact ID/schema/field/API/CLI/runtime serialization is deferred rather than invented.
- **Empirical activity:** none; no provider/model call, model download, protected-media activity, scored execution, render/export, Gate promotion, or real human observation occurred.

## 12. C02 disposition

`BLOCKING_CONFLICT_COUNT=0` for the C02 non-statistical surface. Nine conflict/check rows are reconciled in `CONFLICT_WORKBENCH.json`; one is explicitly prior-evidence conditional and three concrete serialization surfaces remain deferred to 2B. Statistical C03 items remain unadjudicated.

C02 stops here.