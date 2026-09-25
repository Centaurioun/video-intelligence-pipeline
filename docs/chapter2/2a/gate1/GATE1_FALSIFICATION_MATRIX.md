# Gate 1 Falsification Matrix

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-q`  
**Stage:** `06-final-reconciliation-handoff`  
**Frozen 2A anchor:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**Scope:** adversarial falsification of the provider-neutral Gate-1 benchmark protocol and treatment-matrix contract  
**Execution authority created here:** none

## 1. Purpose

This artifact attempts to falsify the Gate-1 scientific protocol before terminal reconciliation. It does not execute a benchmark, observe a provider/model, populate a concrete arm inventory, or create winner/adoption authority.

The attack standard is fail-closed: if an attack can change the scientific interpretation while remaining invisible in the protocol/result package, the protocol is defective until repaired or the residual is explicitly classified.

Allowed residual classifications for this stage are:

- `ROOT_Q_CLOSED`;
- `CROSS_GATE_CONVERGENCE_REQUIRED`;
- `DEFERRED_INTERFACE_BINDING`;
- `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.

Current empirical state remains `BENCHMARK_NOT_RUN`; representation/capability/model/provider/runtime superiority remains `NOT_OBSERVED`.

## 2. Falsification matrix

| ID | Attack | Adversarial construction | Failure signal | Frozen control / repair | Classification |
| --- | --- | --- | --- | --- | --- |
| F01 | Label/evaluation leakage | Held-out relevance labels, evaluator judgments, gold outputs, or scored outcomes are visible while primary arm membership, representation mapping, configuration, metric, or contrast labels are still mutable | A primary treatment/metric changes after held-out information is visible | Freeze primary arm set, material axis values, capability descriptor, metric parameters, and one-axis/bundled classification before held-out outcome visibility; later changes are new/versioned secondary work | `ROOT_Q_CLOSED` |
| F02 | Treatment-axis confounding | Two arms differ on multiple material axes but the report names only the most marketable/model-like difference | One-axis causal language despite treatment-delta count > 1 | Enumerate the complete material treatment-delta vector; use bundled language unless a preregistered factorial/multifactor design identifies separate effects | `ROOT_Q_CLOSED` |
| F03 | Three-way alias collapse | Later binding exposes different `requested_model`, `canonical_representation`, and `configuration` values, but one row/display label reports them as one treatment or one model effect | Material deltas disappear behind canonicalization, row identity, hash, or provider/model label | Map every scientifically material difference represented by those or equivalent fields into the frozen treatment-delta vector; the three names are adversarial aliases, not frozen API fields | `ROOT_Q_CLOSED` |
| F04 | Descriptor identity/material confusion | Two implementations share the same provider-neutral descriptor/arm ID but differ materially in information budget, preprocessing, coverage, configuration, or output semantics | Descriptor equality is used as proof of scientific equivalence | Materiality criteria control scientific identity; descriptor/ID equality cannot erase material differences and different implementation IDs do not automatically create different scientific treatments | `ROOT_Q_CLOSED` |
| F05 | Unavailable-arm handling | A blocked/unavailable/ineligible arm is deleted, given a zero quality/cost value, or counted as scientific inferiority | Missing durable row/reason, fabricated score, or availability interpreted as quality | Preserve durable arm row and reason; no fabricated quality/latency/cost/resource value; availability and quality remain independent | `ROOT_Q_CLOSED` |
| F06 | Denominator shrinkage | Failures, no-results, invalid outputs, difficult strata, or missing telemetry are removed so an arm is evaluated only on favorable units | Primary population differs by outcome or success status | Frozen population and paired task set remain fixed for attempted arms; failures remain failure-inclusive; missing telemetry is `NOT_OBSERVED`, not deletion permission | `ROOT_Q_CLOSED` |
| F07 | Cost-boundary inconsistency | Arms use different episode boundaries, tax/discount treatment, one-time charge treatment, currency normalization, or success-only subsets | Cost comparison can change by accounting convention rather than treatment | Common provider-neutral episode boundary; prospectively frozen accounting policy; exact parsers/billing mappings remain later bindings; success-only/common-observed subset is secondary only | `ROOT_Q_CLOSED` |
| F08 | Outcome-selected metric | Primary metric, cutoff, rubric, threshold, component weighting, or one-axis/bundled label is chosen after seeing which favors an arm | Outcome-visible analysis drift changes the primary conclusion | Freeze primary metric semantics/parameters before scored visibility; post-outcome changes become versioned secondary/exploratory analyses | `ROOT_Q_CLOSED` |
| F09 | Provider-specific assumption | Provider branding, product tier, documentation, endpoint shape, account convenience, or current availability is treated as scientific capability or superiority | Brand/API facts substitute for provider-neutral capability/materiality evidence | Capability descriptor and materiality rules stay provider-neutral; concrete identity/availability remain later bindings/observations | `ROOT_Q_CLOSED` |
| F10 | Synthetic-to-real leakage | Synthetic rehearsal, protocol completeness, or a descriptor is cited as real capability/quality/latency/cost evidence | Evidence class/state upgraded without real authorized observation | Synthetic/protocol artifacts remain non-empirical; real capability/availability requires later authorized observation | `ROOT_Q_CLOSED` |
| F11 | PASS-to-winner/adoption leakage | Protocol/schema/validator/harness or execution status `PASS` is reported as scientific winner, broader-study mandate, production adoption, or Gate promotion | Conformance state is treated as scientific/promotion authority | `PASS` means only the named validation/execution condition passed; winner requires valid measured evidence; adoption/promotion is separately governed | `ROOT_Q_CLOSED` |
| F12 | Availability-as-superiority | A currently available arm is preferred over a scientifically stronger but unavailable/unobserved arm without scored evidence | Availability rank is presented as quality rank | Availability is an independent state and not evidence of superiority; no forced winner | `ROOT_Q_CLOSED` |
| F13 | Retry masking | A successful retry replaces a failed primary attempt and its latency/cost | Failure disappears from primary quality or attempt lineage | Primary attempt slots are immutable; retries do not erase failures and remain visible with operational consequences | `ROOT_Q_CLOSED` |
| F14 | Selective result package | Only successful outputs, successful-arm means, or success-only latency/cost are published | Primary failure-inclusive evidence is absent | Result package must include full arm registry, frozen denominators, task×arm terminal states, attempt ledger, failure-inclusive quality, failure rates, and accounting provenance | `ROOT_Q_CLOSED` |

## 3. Detailed attack results

### 3.1 F01 — evaluator/label leakage into treatment construction

**Attack.** Keep treatment construction open while a developer can see held-out labels or scored outcomes, then tune prompts, representation mapping, candidate limits, thresholds, routing, fusion, arm membership, metric choice, or the one-axis/bundled label.

**Why the earlier protocol was insufficiently explicit.** The protocol already prohibited labels reaching the arm during inference and prohibited scored-query tuning, but it did not state one consolidated freeze boundary covering all treatment-construction and primary-analysis decisions.

**Repair.** `GATE1_BENCHMARK_PROTOCOL.md` now freezes those decisions before held-out outcome visibility and requires any later change to become a new versioned treatment/experiment or explicitly secondary/exploratory analysis. The JSON projection contains the same prohibition.

**Residual:** `ROOT_Q_CLOSED`.

### 3.2 F02/F03 — hidden multi-axis change and the three-way alias attack

A later Chapter-1/2B binding may expose implementation-facing fields analogous to:

- `requested_model`;
- `canonical_representation`;
- `configuration`.

These names are used only as an adversarial example. They are not frozen Chapter-1 symbols.

Construct two bound arms:

| Alias | Arm A | Arm B |
| --- | --- | --- |
| `requested_model` | A-value | B-value |
| `canonical_representation` | A-value | B-value |
| `configuration` | A-value | B-value |

If all three values differ, the binder must ask which differences are scientifically material under the frozen treatment axes. Any material differences are separate entries in the treatment-delta vector.

It is invalid to report the contrast as “model effect,” “representation effect,” or another one-axis effect merely because one implementation row or provider-facing display name groups the changes together.

If two or more material axes differ, only these interpretations are legal:

1. bundled treatment comparison; or
2. prospectively preregistered factorial/multifactor identification that can estimate separate effects.

Canonicalization, hashing, row identity, branding, or a shared descriptor cannot erase material deltas.

**Residual:** `ROOT_Q_CLOSED`.

### 3.3 F04 — descriptor identity versus material equivalence

A provider-neutral capability descriptor states the scientific operation/information contract. It is not empirical evidence that two implementations satisfy the contract identically.

The following inference is invalid:

`same descriptor -> same scientific treatment`

unless all scientifically material behavior and information-budget differences are prospectively shown equal or controlled under the materiality rule.

The reverse inference is also invalid:

`different implementation/provider/model ID -> different scientific treatment`

unless the difference is scientifically material or intentionally studied.

**Residual:** `ROOT_Q_CLOSED`.

### 3.4 F05/F06 — unavailable arms and denominator shrinkage

Three states must remain separate:

1. pre-execution ineligible/blocked/unavailable;
2. eligible attempted arm failure/missing/timeout/invalid output;
3. valid successful/partial output.

A pre-execution unavailable arm receives no fabricated quality score and no fabricated zero latency/cost. Its registry row and reason remain durable.

An attempted failure remains in the frozen attempted population and contributes according to the failure-inclusive rule. It cannot be reclassified as pre-execution unavailability after the outcome is known.

Missing telemetry does not authorize task deletion. It remains `NOT_OBSERVED` for that operational quantity.

**Residual:** `ROOT_Q_CLOSED`.

### 3.5 F07 — cost-boundary attack

The prior sentence allowing paired cost differences “where both arms were actually executed” could be read as permitting a post-outcome common-executed subset. That would let failures or telemetry gaps change the comparison population.

The repaired rule requires:

- the same prospectively frozen paired task set for direct primary cost comparison;
- failed/partial/timeout/invalid attempts retained;
- missing monetary telemetry represented as `NOT_OBSERVED`, not deleted;
- no fabricated paired comparison when one arm never entered execution;
- taxes, credits/discounts, one-time/episode charge policy, and required currency-normalization policy frozen prospectively and consistently;
- exact parsers, billing-unit mappings, telemetry hooks, and conversion snapshot identity deferred to 2B.

A success-only/common-observed subset may be reported only as a secondary diagnostic.

**Residual:** `ROOT_Q_CLOSED`.

### 3.6 F08 — outcome-selected metric attack

A metric or parameter chosen because it makes an arm look best is not a primary preregistered result.

The following must be frozen before scored outcome visibility for the primary analysis:

- primary metric semantics;
- family-specific primary cutoff/rubric parameters;
- primary treatment set;
- one-axis/bundled classification.

Root T owns common analysis-versioning, interval, confidence-level, multiplicity, and small-sample conventions. Root Q records the dependency and does not edit T.

**Residuals:**
- Gate-1 local metric-selection leakage: `ROOT_Q_CLOSED`;
- common statistical/versioning compatibility: `CROSS_GATE_CONVERGENCE_REQUIRED`.

### 3.7 F09/F12 — provider neutrality and availability

No provider/model/runtime identity is itself a scientific capability definition.

The following are prohibited scientific shortcuts:

- “provider X supports feature Y, therefore the arm is scientifically eligible”;
- “provider X is available to this account, therefore it is superior”;
- “provider Y is unavailable, therefore it is inferior”;
- “two products share a brand/model family, therefore they are one treatment”;
- “provider documentation proves this exact account/runtime behavior.”

Concrete identities and actual availability are later bindings/observations. Scientific interpretation uses the provider-neutral descriptor, treatment axes, materiality rules, and valid benchmark evidence.

**Residual:** `ROOT_Q_CLOSED` for the scientific rule; exact concrete bindings remain `DEFERRED_INTERFACE_BINDING`.

### 3.8 F10 — synthetic-to-real leakage

Synthetic rehearsal can test contract shape, deterministic machinery, or failure handling. It cannot establish real representation quality, provider capability, model superiority, latency, cost, resource behavior, or archive performance.

A synthetic capability descriptor is not evidence that a real implementation is available or satisfies that descriptor.

**Residual:** `ROOT_Q_CLOSED`.

### 3.9 F11 — PASS is not winner/adoption authority

A future `PASS` token may occur in many layers: schema validation, harness self-check, execution packet validation, technical closure, or run completion.

No such PASS is a scientific outcome unless the protocol explicitly defines it as a measured benchmark variable. Even then, a technical PASS alone is not a winner rule.

Scientific broader-study support requires the frozen estimands and valid measured evidence. Production adoption, Gate promotion, or provider selection requires separate governance/owner authority.

**Residual:** `ROOT_Q_CLOSED`.

## 4. Frozen-core provider/interface audit

Stage 05 scanned the frozen scientific core in:

- `docs/chapter2/2a/gate1/GATE1_BENCHMARK_PROTOCOL.md`;
- `docs/chapter2/2a/gate1/GATE1_TREATMENT_MATRIX.json`.

### 4.1 Concrete-name result

No concrete provider company, named model/checkpoint, exact provider endpoint, package dependency, or current Chapter-1 class/function/CLI/API symbol is frozen as a scientific requirement.

Generic terms such as `provider`, `model`, `API`, `CLI`, and `src/**` occur only as:

- scientific category names;
- examples of interface shapes that are explicitly not treatment axes by default;
- negative/interface-independence statements;
- deferred-binding boundaries.

Scientific metric names such as `nDCG@K_f` and `Recall@K_f` are metric semantics, not provider/API bindings.

The adversarial aliases `requested_model`, `canonical_representation`, and `configuration` do not establish required Chapter-1 field names.

### 4.2 Provider-neutrality verdict

The frozen core remains provider-neutral after the Stage-05 repairs.

Concrete provider/model/checkpoint/runtime identity, exact API/schema/field mapping, telemetry hooks, billing parsers, and machine implementation symbols remain later bindings.

## 5. Residual classification

| Residual | Classification | Owner/boundary |
| --- | --- | --- |
| Exact confidence-interval construction and confidence level | `CROSS_GATE_CONVERGENCE_REQUIRED` | Root T/common statistics |
| Multiplicity family/adjustment and arm-set-amendment multiplicity convention | `CROSS_GATE_CONVERGENCE_REQUIRED` | Root T/common statistics |
| Small-sample fallback and common analysis-versioning compatibility | `CROSS_GATE_CONVERGENCE_REQUIRED` | Root T/common statistics |
| Exact broader-study adequacy rule where it depends on the common uncertainty/multiplicity contract | `CROSS_GATE_CONVERGENCE_REQUIRED` | Root-Q/T convergence before scored visibility |
| Exact Chapter-1 field/API/schema mapping | `DEFERRED_INTERFACE_BINDING` | later 2B |
| Concrete provider/model/checkpoint/runtime identities and concrete arm rows | `DEFERRED_INTERFACE_BINDING` | later 2B/future population binding |
| Family-specific implementation binding, telemetry hooks, billing parsers, exact conversion-snapshot identity | `DEFERRED_INTERFACE_BINDING` | later 2B |
| Exact validity-bearing Gate-0 terminal milestone/receipt | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | governing Gate-0 evidence |
| Permission to execute a scored Gate-1 benchmark and make broader-study/winner decision | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` | separate owner/coordinator authority after prerequisite evidence |

All Stage-05 Root-Q-owned falsification defects are closed by the protocol/JSON controls above; no sibling Root-T artifact is edited here.

## 6. Nonclaims and stop boundary

This stage performed no:

- provider/model call;
- model/checkpoint download;
- protected/archive-media access;
- real or scored benchmark execution;
- real cost/latency/resource measurement;
- production render/export;
- Gate promotion;
- canonical-main mutation.

This matrix does not populate a concrete treatment inventory and does not select a provider/model/capability winner.

Stage 06 and later work are not executed here.

## 7. Stage-06 terminal reconciliation

Stage 06 rechecked the Stage-05 attack closure against the terminal protocol and machine-readable treatment contract.

Terminal findings:

- F01-F14 remain covered by frozen Root-Q controls; no Root-Q-owned falsification defect is reopened.
- The stale Stage-03 carry-forward statement about final machine-readable arm-state tokens is resolved: Stage 04 already froze those tokens. Only future concrete arm rows and observed implementation/provenance/availability bindings remain deferred.
- The Markdown and JSON contracts agree on treatment identity, treatment deltas, population/pairing, failure-inclusive quality, attempted-failure accounting, pre-execution availability semantics, nonclaims, no-winner states, and provider neutrality.
- No concrete provider/model/checkpoint/runtime identity, endpoint, current Chapter-1 symbol, or protected-media assumption has entered the frozen scientific core.
- `BENCHMARK_NOT_RUN` remains the empirical state and scientific superiority/winner status remains `NOT_OBSERVED`.

Root-Q terminal convergence surfaces are:

| Item | Counterpart | Terminal disposition |
| --- | --- | --- |
| `Q-T-UNCERTAINTY-MULTIPLICITY` | Root T | `CROSS_GATE_CONVERGENCE_REQUIRED` before inferential scored execution |
| `Q-T-BROADER-STUDY-ADEQUACY` | Root T | `CROSS_GATE_CONVERGENCE_REQUIRED` before scored outcome visibility |
| `Q-P-GATE0-PREREQUISITE` | Root P / governing Gate-0 evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`; Root Q freezes no prerequisite SHA |
| `Q-R-SHARED-METHOD-SURFACE` | Root R | shared-method compatibility check at 2A convergence; no direct Q-to-R outcome dependency asserted |
| `Q-S-SHARED-METHOD-SURFACE` | Root S | shared evidence/temporal compatibility check at 2A convergence; no Gate-1 timestamp-to-edit-boundary upgrade permitted |

This Stage-06 reconciliation performs no provider/model call, model download, protected/archive-media access, scored benchmark, real operational measurement, winner selection, production adoption, Gate promotion, sibling-root mutation, or 2A convergence.

