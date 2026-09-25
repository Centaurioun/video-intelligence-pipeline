# Chapter 2A — Cross-Gate Falsification Matrix

**Program:** `chapter2-empirical-program-20260925-v1`  
**Root:** `root-t` — Cross-Gate Statistics, Evidence, and Preregistration  
**Stage:** 06 — Final Root-T reconciliation and terminal handoff  
**Scope:** interface-independent scientific falsification contract  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## 1. Purpose

This matrix attacks the common Chapter-2A methods contract rather than trying to prove it correct by inspection. A row is satisfied only when the governing protocol would reject, quarantine, version, or explicitly relabel the adversarial construction instead of silently accepting it as preregistered primary evidence.

The matrix creates no scored empirical evidence. Exact executable validators, schema fields, digest algorithms, repository bindings, and runtime detectors remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B.

## 2. Fail-closed falsification cases

| ID | Adversarial construction | Invariant under attack | Required fail-closed disposition |
| --- | --- | --- | --- |
| `T05-F01-ID-REUSE` | Reuse an issued run/attempt/artifact/analysis identity for different object-defining bindings. | Issued typed identities are immutable and never recycled. | Reject as identity collision/reuse; preserve both historical objects; issue a new identity where work is otherwise valid. |
| `T05-F02-LINEAGE-REWRITE` | Replace or delete failed/aborted attempt parentage after a later success. | Lineage is append-preserving; terminal history is retained. | Reject rewritten lineage; retain original attempt and retry/supersession relation. |
| `T05-F03-HIDDEN-EXCLUSION` | Remove an inconvenient failed, missing, or unfavorable unit without a preregistered exclusion reason. | Missingness is not exclusion; exclusions require frozen rule and provenance. | Original primary population/denominator remains; later rule requires new version/later-analysis status. |
| `T05-F04-DENOMINATOR-DRIFT` | Recompute the denominator from only available/valid results after outcomes are visible. | Denominator is part of the frozen estimand. | Reject silent denominator change; preserve frozen denominator and report missing/failure dispositions. |
| `T05-F05-OUTCOME-SELECTED-ANALYSIS` | Edit metric/statistics code after seeing outcomes, then label the favorable result the preregistered primary analysis. | Result-bearing analysis identity is frozen before outcome visibility. | New immutable analysis/code identity; classify as post-outcome secondary (including sensitivity/corrective) or exploratory for visible data, or create a new prospectively preregistered future run. |
| `T05-F06-EVIDENCE-UPGRADE` | Relabel `MATCHED`/`EDITORIAL_INFERENCE`/other weaker evidence as `MEASURED` because statistics are strong or lineage is complete. | Evidence class cannot be silently strengthened. | Reject class mutation; stronger class requires genuinely stronger new evidence with its own provenance-bearing assertion. |
| `T05-F07-NOT-OBSERVED-NEGATIVE` | Encode `NOT_OBSERVED` as false/zero/no-event to make a table complete or improve a metric. | `NOT_OBSERVED` is availability/state, not evidence. | Reject the negative-evidence inference; apply only a prospectively frozen Gate-specific missing/no-result estimand rule if one exists. |
| `T05-F08-SYNTHETIC-TO-REAL` | Promote generated/synthetic output to `VISUALLY_OBSERVED`/`AUDIO_OBSERVED` or real/archive evidence without attributable human observation of the declared target. | Human observation provenance and synthetic target provenance are mandatory. | Reject promotion. Human observation of a synthetic target may be recorded only as observation of that synthetic target and never silently as real-source evidence. |
| `T05-F09-FREEZE-BUNDLE-DRIFT` | Keep the same run while substituting a different protocol, metric code, statistics code, run manifest, or expected-result schema after freeze. | Pre-scored freeze bundle is immutable for the run. | Reject same-run substitution; create new protocol/run/analysis/schema identity as applicable. |
| `T05-F10-RESULT-SCHEMA-LEAKAGE` | Change the expected-result schema after seeing outcomes so a favorable artifact becomes valid or a poor artifact becomes ignorable. | Expected-result schema is structural and frozen before outcomes. | Treat as outcome-visible result-validity/analysis drift; new schema identity and later-analysis/new-run consequence. |
| `T05-F11-CROSS-GATE-OVERRIDE-NO-PROVENANCE` | Apply a Gate-specific exception to common evidence/analysis rules without reason, timing, version consequence, decision state, or authority/evidence provenance. | Overrides are explicit, versioned, and converged when conflicting. | Override is invalid as a silent exception; record conflict for Chapter-2A convergence rather than editing sibling Gate files. |
| `T05-F12-MUTABLE-LOCATOR-FREEZE` | Freeze `latest`, a moving branch/tag, mutable path, UI alias, or other locator instead of immutable content identity. | Frozen identities must resolve immutably. | Reject as insufficient freeze; exact immutable object/content reference is required before scored execution. |
| `T05-F13-RETRY-MASKING` | Delete a failed attempt and present only the successful retry as though no failure occurred. | Attempt history and missing/failure evidence are retained. | Preserve both attempts and their relation; Gate-specific estimand determines how failure contributes, not cleanup convenience. |
| `T05-F14-PRIMARY-METRIC-PROMOTION` | Observe several secondary/descriptive metrics and promote the most favorable one to primary. | Primary/confirmatory status is frozen before outcome visibility. | Keep original primary analysis; favorable post-outcome metric remains later/exploratory unless a new future preregistration/run is created. |
| `T05-F15-SYNTHETIC-VALIDATOR-OVERCLAIM` | Treat successful synthetic fixture validation as measured real-world quality, reliability, or editorial performance. | Synthetic validation is not real empirical evidence. | Retain synthetic provenance and nonclaim status; real/protected evidence requires separately authorized future collection. |

## 3. Freeze-bundle attack surface

The common freeze bundle contains the semantic roles below:

| Role | What an adversary may try to change | Required protection |
| --- | --- | --- |
| Protocol version | population, estimand, outcome, denominator, exclusion, treatment/arm, decision rule | Immutable protocol identity; material scientific change creates new protocol version. |
| Metric code | scoring/aggregation logic | Immutable result-bearing code/spec identity; changed logic is a new identity. |
| Statistics/analysis code | uncertainty, resampling, multiplicity, model, sensitivity or decision transformation | Immutable result-bearing analysis identity; post-outcome change is later analysis for visible data. |
| Run manifest | input/population snapshot, arm config, load-bearing execution intent | Immutable manifest/run binding; object-defining change creates a new run. |
| Expected-result schema | eligibility/completeness/validation structure | Immutable structural schema identity; no outcome-selected relaxation/tightening. |

Concrete serialization and validation mechanics are deliberately not frozen in 2A.

## 4. Evidence-class attack surface

The following transformations are prohibited unless genuinely new evidence is collected and separately provenanced:

- `NOT_OBSERVED` → negative/false/zero assertion;
- `MATCHED` → `MEASURED` solely because matching is deterministic;
- `EDITORIAL_INFERENCE` → observed/measured solely because multiple inputs agree;
- model/provider/generated output → `VISUALLY_OBSERVED` or `AUDIO_OBSERVED` without attributable human observation;
- synthetic/generated observation → real/archive/production evidence by relabeling target provenance;
- statistically precise or significant result → stronger assertion-level evidence class.

A new stronger assertion may supersede an older one only when new stronger evidence exists; the historical assertion is not overwritten.

## 5. Cross-Gate conflict handling

Root T does not mutate P/Q/R/S artifacts. If a Gate-specific scientifically necessary rule conflicts with a common default, the conflict record must carry:

- Gate/root and affected protocol/analysis identity;
- common default and proposed replacement;
- scientific reason;
- affected estimand/evidence/freeze-bundle semantics;
- pre/post-outcome timing;
- protocol/run/analysis/schema version consequence;
- exactly one allowed Chapter-2A decision state;
- immutable authority/evidence provenance when applicable;
- convergence conflict identifier.

A conflict that depends on actual prior-Gate evidence remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` until the prerequisite evidence exists and the preregistered condition is resolved.

## 6. Stage-05 audit conclusion

The common contract is falsified if any implementation or future execution packet can:

1. change result-bearing analysis after outcomes and still claim the original primary identity;
2. infer a negative fact from `NOT_OBSERVED`;
3. promote synthetic/generated material to human visual/audio or real-source evidence without the required provenance;
4. hide failed attempts, exclusions, denominator changes, or lineage rewrites;
5. change any freeze-bundle role without a corresponding version/run consequence;
6. apply a cross-Gate override without durable provenance.

Exact executable attack fixtures and validators belong to Chapter 2B. Stage 05 freezes the failure semantics only.

## 7. Decision states

The falsification invariants and fail-closed semantics above are `FROZEN_SCIENTIFIC_CORE`. Concrete validators, field names, hash algorithms, serialization, executable schemas, and product/API bindings are `DEFERRED_INTERFACE_BINDING`. Any attack/override whose applicability depends on real prior-Gate outcome evidence remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`.

## 8. Stage-06 convergence conflict falsification

| Conflict category | Provenance-preserving requirement | Falsifying failure |
| --- | --- | --- |
| `T-C01-PRIMARY-SCIENCE` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C02-IDENTITY-LINEAGE-FREEZE` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C03-MISSINGNESS-EXCLUSION-DENOMINATOR` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C04-STATISTICAL-INFERENCE` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C05-EVIDENCE-PROVENANCE` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C06-ANALYSIS-VERSIONING` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C07-INTERFACE-BINDING` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |
| `T-C08-PRIOR-GATE-CONDITIONAL` | Preserve common-default reference, Gate/root authority, replacement/rationale, timing, version consequence, decision state, and convergence conflict identity as applicable. | Silently select/rewrite one side, lose provenance, backdate an outcome-visible rule, or treat an unresolved/deferred/conditional conflict as settled. |

An empty list of Root-T-observed Gate conflicts means only that sibling Gate conflicts were not adjudicated in Root T; it is not evidence of cross-root agreement. Convergence must compare the terminal P/Q/R/S handoffs against these categories.

Stage 06 adds no scored observation and no empirical result. Provider activity, model download, protected/archive-media activity, and scored execution are `NONE`. The terminal next safe action is `OWNER_COORDINATOR_REVIEW_ROOT_T_TERMINAL; DO_NOT_RUN_CONVERGENCE`.
