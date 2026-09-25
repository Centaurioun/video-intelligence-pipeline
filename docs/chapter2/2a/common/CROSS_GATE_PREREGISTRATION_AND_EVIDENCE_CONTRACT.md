# Chapter 2A — Cross-Gate Preregistration and Evidence Contract

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-t` — Cross-Gate Statistics, Evidence, and Preregistration  
**Stage:** 01 — Bootstrap, scope, and cross-gate methods question  
**Status:** Stage-01 framework; detailed identity, statistical, evidence, and falsification rules are intentionally deferred to later Root-T stages  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## 1. Purpose

Root T establishes common cross-Gate conventions for evidence, preregistration, analysis governance, and reproducibility.

The cross-Gate objective is **consistent evidence and analysis governance**, not one universal metric, one universal statistical test, one universal denominator, or one centrally imposed scientific estimand.

Gate-specific roots P/Q/R/S retain ownership of their Gate-specific scientific questions, populations, primary estimands, primary outcomes, and scientifically necessary Gate-specific rules. Root T supplies common conventions/defaults, records cross-Gate conflicts, and defines how a Gate may depart from a common default without silently rewriting either the common contract or the Gate's science.

## 2. Authority boundary

Root T may define cross-Gate conventions and defaults under:

- `docs/chapter2/2a/common/**`;
- `.orchestration/chapter2-empirical-program-20260925-v1/goals/root-t/**`.

Root T does **not** own P/Q/R/S files and must not rewrite their Gate-specific primary scientific estimands.

A Gate-specific root may identify an explicit conflict between its scientific protocol and a Root-T common default. Such a conflict is not silently resolved by Root T. It is recorded, versioned, and carried to Chapter-2A convergence for reconciliation.

This contract creates no authority for:

- Chapter-1 product or `src/**` changes;
- current product schema/API/CLI names to become frozen scientific requirements;
- provider/model calls;
- model/checkpoint downloads;
- protected/archive media;
- scored empirical execution;
- production render/export;
- Gate promotion;
- canonical-main mutation.

## 3. Canonical scientific invariants

The following project-wide invariants apply unchanged.

### 3.1 Evidence classes

Assertion-level evidence classes are exactly:

- `MEASURED`
- `MATCHED`
- `VISUALLY_OBSERVED`
- `AUDIO_OBSERVED`
- `EDITORIAL_INFERENCE`

`NOT_OBSERVED` is an availability/state marker, not an evidence class.

No review, successful stage, downstream use, or common convention may silently upgrade the evidence class of an assertion.

### 3.2 Temporal evidence

Semantic/model/provider timestamps identify candidate regions only.

Exact temporal refinement requires deterministic source-native evidence such as source stream, PTS/timebase, frame evidence, and retained measurement derivation. VFR frame identity must never be inferred as `seconds × nominal FPS`.

Technical refinement does not itself constitute an editorial decision.

### 3.3 Source and provenance preservation

Source media is immutable by default. Locator-like identifiers are not canonical content identity.

Derived claims must retain enough provenance to resolve their source revision, input artifacts, producer attempt, and applicable policy. Corrections and later analyses supersede/version prior claims rather than erasing their provenance.

## 4. Cross-Gate methods frame

Stage 01 establishes the following sections and ownership boundaries. It does **not** freeze the later-stage detailed syntax, algorithms, thresholds, field schemas, or Gate-specific scientific choices.

### 4.1 Experiment / run / attempt identity

Cross-Gate governance requires experiment, run, and attempt identities to remain distinguishable, immutable once issued, and version-aware.

Retries or repeated executions must not silently reuse an attempt identity in a way that hides failure history.

Detailed identity structure, uniqueness rules, retry semantics, and lineage bindings are deferred to Root-T Stage 02.

### 4.2 Lineage

Every material empirical or analytical artifact must have reconstructable lineage to its relevant protocol version, inputs, producing attempt, analysis version, and upstream evidence.

Lineage is append-preserving: a correction, rerun, or replacement does not rewrite the historical parentage of an earlier artifact.

Detailed lineage rules are deferred to Root-T Stage 02.

### 4.3 Protocol versioning

Preregistered scientific protocols are versioned artifacts.

A protocol change that materially changes an estimand, metric, denominator, exclusion rule, treatment/arm definition, population, or decision rule requires an explicit new version rather than silent in-place mutation.

Gate-specific protocol content remains owned by P/Q/R/S. Root T governs only the cross-Gate versioning convention.

Detailed protocol-version semantics are deferred to later Root-T stages.

### 4.4 Freeze timing

Before the first scored execution governed by a protocol version, the load-bearing scientific protocol and the identities of the corresponding analysis/metric implementation, run manifest, and expected result contract must be frozen together as required by the approved Chapter-2 design.

Outcome-visible changes cannot be represented as if they were part of the original preregistration.

The exact freeze package and timing mechanics are deferred to Root-T Stage 03 and future 2B binding.

### 4.5 Missingness

Missing results, unsupported outputs, failed attempts, incomplete coverage, and unavailable observations must remain explicit.

They must not silently disappear from the frozen population or denominator unless the Gate-specific preregistered estimand explicitly requires that treatment.

Root T will later define common missingness defaults; P/Q/R/S retain authority over Gate-specific estimand semantics.

Detailed missingness rules are deferred to Root-T Stage 03.

### 4.6 Exclusions

Every exclusion must retain a reason and timing record sufficient to distinguish preregistered eligibility rules from outcome-visible post hoc removal.

Hidden exclusions and survivor-only analysis are prohibited.

A Gate-specific scientifically necessary departure from a common exclusion default must use the override/conflict procedure in Section 6.

Detailed exclusion rules are deferred to Root-T Stage 03.

### 4.7 Uncertainty

Uncertainty must be represented rather than suppressed when the scientific claim requires it.

Root T does not impose one universal confidence interval, resampling method, variance estimator, or inferential framework across all Gates at Stage 01.

Common defaults and conditions for Gate-specific alternatives are deferred to Root-T Stage 04.

### 4.8 Multiplicity

Multiplicity must be handled transparently when multiple confirmatory claims, outcomes, contrasts, or families are present.

Stage 01 does not select a universal multiplicity correction or redefine any Gate's primary scientific outcome.

Common defaults, scope-of-family conventions, and exception handling are deferred to Root-T Stage 04.

### 4.9 Evidence classes

All downstream claims must preserve the canonical five evidence classes in Section 3.1 and the distinction between evidence strength and availability.

Synthetic/generated fixtures may support protocol or software validation but do not become real empirical observations merely because they are well formed.

Detailed cross-Gate evidence enforcement and falsification rules are deferred to Root-T Stage 05.

### 4.10 Analysis versioning

Preregistered primary analysis and later secondary/exploratory analysis must be distinguishable by durable version identity.

Outcome-visible changes to analysis logic require a new version and an explicit label; they may not masquerade as the frozen primary analysis.

Detailed analysis-versioning rules are deferred to Root-T Stage 05.

### 4.11 Reproducibility package

Each empirical evidence package must ultimately make the governing protocol, population/input identity, run/attempt lineage, software/harness identity, analysis identity, produced artifacts, failures/missingness, and relevant decision records reconstructable.

Stage 01 freezes that requirement at the conceptual level only. Exact machine-readable schemas and repository bindings belong to later Root-T stages and Chapter 2B.

### 4.12 Decision ledger

Material cross-Gate decisions must be durable, attributable, versioned, and assigned exactly one allowed Chapter-2A decision state.

The ledger must preserve the decision source, owning root or authority, affected scope, and any conflict/override relationship.

Exact ledger serialization is deferred; the Stage-01 decision-state table appears in Section 5.

## 5. Decision-state table

Every material Chapter-2A decision is exactly one of:

- `FROZEN_SCIENTIFIC_CORE`
- `DEFERRED_INTERFACE_BINDING`
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`

| Decision | State | Owner / effect |
| --- | --- | --- |
| Cross-Gate objective is consistent evidence/analysis governance, not one universal metric | `FROZEN_SCIENTIFIC_CORE` | Root T common contract |
| Root T defines common conventions/defaults only and cannot rewrite P/Q/R/S primary scientific estimands | `FROZEN_SCIENTIFIC_CORE` | Cross-root authority boundary |
| Canonical evidence classes remain exactly the five project classes; `NOT_OBSERVED` remains a state marker | `FROZEN_SCIENTIFIC_CORE` | All Gates |
| Semantic/model/provider time remains candidate evidence; exact temporal work remains source-native | `FROZEN_SCIENTIFIC_CORE` | All Gates |
| Missingness/failure/exclusion history may not be silently hidden or used to shrink a frozen denominator | `FROZEN_SCIENTIFIC_CORE` | Common default; Gate-specific estimand semantics remain Gate-owned |
| Outcome-visible analysis changes require a new version and explicit labeling | `FROZEN_SCIENTIFIC_CORE` | All Gates |
| Current Chapter-1 implementation symbols, API names, CLI names, and product schemas are not frozen cross-Gate science | `DEFERRED_INTERFACE_BINDING` | Exact binding waits for Chapter 2B / accepted immutable Chapter-1 candidate |
| Exact machine-readable identity, lineage, run-envelope, statistics-code, and reproducibility schema bindings | `DEFERRED_INTERFACE_BINDING` | Later Root-T detail and Chapter 2B |
| Any rule whose applicability depends on an actual prior-Gate empirical outcome remains explicitly outcome-gated | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | No downstream eligibility or promotion is assumed in advance |
| A Gate-specific departure from a common default is permitted only through recorded/versioned override plus conflict reporting | `FROZEN_SCIENTIFIC_CORE` | Gate owns science; convergence owns reconciliation |

## 6. Gate-specific override procedure

A Root-T common default is a governance default, not a license to overwrite Gate-specific science.

When P/Q/R/S concludes that a common default is scientifically inappropriate for its Gate-specific estimand, the Gate must record an override before convergence. At minimum the record must identify:

1. the Gate/root;
2. the common default being departed from;
3. the Gate-specific rule that replaces it for that protocol;
4. the scientific reason for the departure;
5. the affected estimand, denominator, missingness, exclusion, uncertainty, multiplicity, or evidence interpretation;
6. whether the departure was defined before or after outcome visibility;
7. the applicable protocol/analysis version consequence;
8. the Chapter-2A decision state;
9. a conflict identifier if the departure creates a cross-root incompatibility.

The override must not be implemented by Root T editing a sibling Gate file.

An override that is only an implementation/API accommodation is `DEFERRED_INTERFACE_BINDING`; it must not be disguised as a scientific-core change.

An override whose applicability depends on an actual prior-Gate outcome is `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`; it must not be treated as already satisfied.

## 7. Conflict reporting

Cross-root conflicts are first-class outputs.

A conflict exists when Root T and a Gate-specific root cannot simultaneously preserve both the common convention and the Gate's scientifically necessary protocol without an explicit exception or reconciliation.

Conflict reports must:

- identify all affected roots;
- identify the exact convention/decision in conflict;
- preserve each side's authoritative rationale rather than silently selecting one;
- state whether the conflict is blocking or can be represented as a versioned Gate-specific override;
- preserve the relevant decision states;
- remain unresolved until the Chapter-2A convergence process records the resolution source.

Root T does not merge sibling branches and does not resolve a Gate-specific scientific conflict by unilateral rewrite.

## 8. Stage-01 adversarial check

### 8.1 Does T accidentally choose Gate-specific primary outcomes?

No. This contract explicitly reserves Gate-specific primary scientific estimands and outcomes to P/Q/R/S and defines only common governance.

### 8.2 Can a Gate override a common default without recording/versioning the reason?

No. Section 6 requires a durable reason, timing, version consequence, decision state, and conflict record where applicable.

### 8.3 Does any section imply current product schema names are frozen cross-Gate science?

No. Current implementation/API/schema names are explicitly `DEFERRED_INTERFACE_BINDING`.

### 8.4 Placeholder / drift / exclusion / evidence / 2B-binding scan

- No unresolved implementation placeholder is used as a scientific rule.
- No outcome-visible analysis change is permitted to retain the original preregistered identity.
- Missingness and exclusions must remain explicit; hidden denominator shrinkage is prohibited.
- Evidence-class upgrades are prohibited.
- No current Chapter-1 API, CLI, function, class, or product schema is bound as frozen cross-Gate science.
- Detailed identity, statistical, evidence-enforcement, and machine-readable rules remain assigned to later Root-T stages rather than being prematurely executed here.

## 9. Stage boundary

Stage 01 ends with this framework and its durable receipt.

It does **not** execute:

- Stage 02 identity/lineage rule definition;
- Stage 03 freeze/missingness/exclusion rule definition;
- Stage 04 statistical/uncertainty/multiplicity defaults;
- Stage 05 evidence/analysis-versioning falsification;
- Stage 06 final reconciliation/handoff;
- Chapter 2B interface binding;
- any scored or real empirical execution.

The next safe action is to wait for the owner to send the Stage 02 launcher.
