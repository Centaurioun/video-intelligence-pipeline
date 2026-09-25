# Chapter 2A — Cross-Gate Statistical Conventions

**Root:** T — Cross-Gate Statistics, Evidence, and Preregistration  
**Stage:** 06 — Final Root-T reconciliation and terminal handoff  
**Scope:** interface-independent scientific conventions only  
**Authority:** companion to `CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md`  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## 1. Purpose

This document carries forward the Stage-03 population/denominator/missingness/exclusion rules and Stage-04 uncertainty/multiplicity defaults, and freezes Stage-05 common analysis-identity, code-freeze, post-outcome versioning, and falsification conventions.

It does **not** define one universal Gate-specific estimand. P/Q/R/S retain ownership of their primary scientific estimands and may use the recorded override/conflict process when a common default is scientifically inappropriate.

These defaults are conservative and interface-independent. They constrain analysis conduct without forcing one universal Gate-specific estimand, effect measure, model, denominator, or inferential procedure.

## 2. Freeze-before-visibility convention

For a scored protocol/run, the scientific decision process must freeze, before outcome-bearing information is visible:

- protocol version;
- population/sample/eligibility rule;
- primary estimand;
- primary denominator rule;
- exclusion criteria and denominator consequences;
- treatment/arm definition;
- required missingness/failure disposition semantics;
- result-bearing analysis identity/version when applicable;
- any branch condition whose later resolution depends on prior-Gate evidence.

A later change does not erase the earlier freeze point. Material scientific or result-bearing analysis changes are versioned.

## 3. Outcome-bearing information

Information is outcome-bearing when it can reveal a scored endpoint or materially reveal its direction, availability, failure incidence, or comparative performance.

This may include missingness and failures. For example, when reliability/failure rate is itself an endpoint, failure logs are outcome-bearing rather than merely administrative.

A Gate may preregister a bounded blinded operational-inspection channel only when the scientific decision-maker cannot use that access to alter the protocol/analysis and the accessible information cannot reveal the scored outcome.

When classification is uncertain, treat the information as outcome-bearing.

## 4. Analysis-disposition categories

The following meanings are common even when Gate-specific denominators differ:

| Disposition | Meaning | Default denominator implication |
| --- | --- | --- |
| `NO_RESULT` | No eligible result for a planned/eligible analysis opportunity, not better explained by another category. | No automatic removal. |
| `RUNTIME_FAILURE` | Technical execution/measurement failure prevents an eligible result. | No automatic removal. |
| `INVALID_PROTOCOL` | The result/attempt cannot support the target claim because a frozen protocol/integrity requirement was violated. | No automatic removal; retain lineage. |
| `UNAVAILABLE_ARM` | The planned treatment/capability arm cannot be instantiated under recorded availability/eligibility conditions. | Gate-specific; must be frozen. |
| `NOT_ASSESSED` | A planned relevant assessment was not performed/recorded. | No automatic negative value or removal. |
| `EXCLUDED` | A recorded exclusion/eligibility rule applicable to that analysis removes the unit from that analysis population. | Removal only according to the frozen rule. |

These are analysis semantics, not assertion-level evidence classes.

## 5. Denominator conventions

### 5.1 Denominator is part of the estimand

The denominator rule is frozen with the estimand. It cannot be reconstructed after outcome visibility by simply counting available results.

### 5.2 Missingness does not silently redefine the population

`NO_RESULT`, `RUNTIME_FAILURE`, `INVALID_PROTOCOL`, `UNAVAILABLE_ARM`, and `NOT_ASSESSED` do not by themselves authorize denominator shrinkage.

A Gate-specific protocol must state how each relevant disposition contributes to:

- the target population;
- the analysis denominator;
- any failure/missingness summary;
- any secondary/sensitivity analysis if one is preregistered.

### 5.3 Exclusion is rule-based, not convenience-based

`EXCLUDED` is reserved for a scientific/eligibility rule with durable reason provenance. It may not be used as a generic sink for unavailable, failed, unassessed, invalid, or unfavorable outcomes.

### 5.4 No universal complete-case default

Root T does not impose one complete-case, all-planned, available-case, or other universal analysis rule across Gates. The relevant Gate preregisters the scientifically defensible mapping from dispositions to its estimand and denominator.

## 6. Exclusion timing conventions

| Situation | Treatment |
| --- | --- |
| Rule frozen before outcome visibility; condition known before visibility | Apply prospectively and record reason/provenance. |
| Rule frozen before visibility; factual condition discovered after visibility; classification is outcome-independent | May apply the original rule, but record that discovery occurred after visibility and retain history. |
| New or broadened exclusion criterion created after outcome visibility | New protocol/analysis version required; cannot rewrite original preregistered denominator. |
| Unit/result is inconvenient or unfavorable | Never a valid exclusion reason by itself. |
| Data/attempt is invalid under a preregistered integrity rule | Record `INVALID_PROTOCOL` and/or the preregistered exclusion consequence as specified; retain the underlying lineage. |
| Unexpected integrity problem not covered by the frozen rule | Preserve the original analysis identity and create an explicit versioned amendment/sensitivity/later analysis as appropriate; no silent deletion. |

## 7. Exclusion reason provenance

A scientifically effective exclusion must be traceable to:

- affected scientific object(s);
- protocol version;
- exclusion/eligibility rule;
- factual basis;
- determination source/actor;
- determination time;
- outcome-visibility state;
- estimand/denominator effect;
- any supersession/amendment relation.

Concrete field names and schemas are deferred to Chapter 2B.

## 8. Amendment conventions

### 8.1 Before outcome visibility

A material scientific change creates a new protocol version. A result-bearing analysis change creates a new analysis identity/version.

If an already-issued run's object-defining bindings are affected, do not mutate that run in place. Close/abort it as appropriate and issue a new run under the new protocol version.

### 8.2 After outcome visibility

A material scientific or result-bearing change is explicitly post-outcome and versioned. The original frozen protocol/analysis remains retained and reconstructable when possible.

The later analysis may be useful, but its status must remain distinguishable from the original preregistered primary analysis.

### 8.3 Visibility cannot be undone

Hiding files or transferring work to another operator does not return an exposed protocol/run lineage to a pre-visibility state.

## 9. Conditional prior-Gate decisions

A rule that depends on real prior-Gate evidence remains `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` until the required evidence exists and is valid.

A preregistered conditional branch resolves by an append-only decision event referencing the prior evidence. Resolution instantiates the old rule; it does not modify the old preregistration.

If prior evidence suggests an unregistered branch, create a new downstream protocol version before downstream outcome visibility.

## 10. Gate-specific override convention

A Gate may depart from a common Stage-03 default only through the existing recorded override/conflict process.

The override record must state the replaced default, replacement rule, scientific reason, affected estimand/denominator/disposition/exclusion logic, timing relative to outcome visibility, protocol/analysis version consequence, one allowed Chapter-2A decision state, and any convergence conflict identifier.

A post-outcome override cannot be backdated into the original preregistration.

## 11. Decision-state summary

`FROZEN_SCIENTIFIC_CORE`:

- outcome-visibility boundary;
- freeze-before-visibility requirements;
- semantic separation of missing/failure/invalid/unavailable/not-assessed/excluded;
- prohibition on silent denominator shrinkage;
- exclusion timing/provenance;
- amendment/versioning rules;
- append-only resolution of preregistered prior-Gate conditions.

`DEFERRED_INTERFACE_BINDING`:

- exact enums/field names;
- machine-readable schemas;
- registry/storage layout;
- API/CLI bindings;
- exact executable enforcement;
- exact Chapter-1 software/harness references.

`CONDITIONAL_ON_PRIOR_GATE_EVIDENCE`:

- the actual resolution of any downstream branch whose applicability depends on valid prior-Gate outcome evidence.

## 12. Adversarial examples

### Example A — failure removed from denominator after a poor result

A unit experiences `RUNTIME_FAILURE`. The Gate had frozen an all-planned denominator. Removing the failed unit because it worsens performance is prohibited. The failure remains in the denominator according to the frozen rule and in provenance.

### Example B — exclusion condition discovered late

A unit violates a preregistered eligibility criterion, but the fact is discovered only after outcomes are visible. If the criterion and denominator consequence were frozen and the determination is outcome-independent, the exclusion may be applied with late-discovery provenance. No new exclusion criterion has been created.

### Example C — new exclusion invented after seeing an outlier

The protocol had no such criterion. The unit cannot be silently deleted from the original primary analysis. Any new exclusion rule requires a new protocol/analysis version and a clearly later analysis.

### Example D — prior Gate activates a downstream branch

A downstream protocol froze branches A and B conditional on an immutable prior-Gate result. When that result becomes valid, the condition is evaluated and the selected branch is recorded. The older preregistration is not rewritten.

## 13. Stage-04 default model

The common policy is **default-plus-override**, not a universal statistical test recipe. P/Q/R/S retain ownership of their scientific estimands. Root T supplies conservative defaults that apply unless a Gate prospectively records a scientifically justified replacement through the override/conflict procedure.

Before outcome visibility, each inferentially interpreted estimand must freeze, as applicable:

- the target estimand and effect scale;
- the unit of inference and relevant dependence or cluster structure;
- paired, blocked, repeated, crossed, or independent comparison structure;
- uncertainty level and sidedness;
- uncertainty method or the prospective rule that selects it;
- the resampling unit and within-unit structure that must be preserved;
- primary, confirmatory-secondary, descriptive-secondary, or exploratory claim status;
- the multiplicity family and correction, simultaneous-interval, gatekeeping, joint-decision, or descriptive rule;
- how missing/failure dispositions enter the estimand, denominator, and uncertainty calculation;
- any practical decision threshold or margin;
- any planned sensitivity analysis that can affect interpretation of the scored claim.

Exact executable fields, libraries, schemas, RNG/seed mechanics, APIs/CLIs, and report generators remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B.

## 14. Effect estimates and uncertainty intervals

### 14.1 Estimate first

For an inferentially interpreted quantitative comparison, report the Gate-owned point estimate on its declared effect scale and, when the design and independent information support it, an uncertainty interval. A p-value is not a substitute for an effect estimate or its uncertainty.

Root T imposes no universal effect-size metric. Differences, ratios, proportions, rates, latency/resource contrasts, reliability quantities, agreement measures, or other scales remain Gate-specific when scientifically justified.

### 14.2 Default interval

Unless a Gate prospectively freezes a justified alternative, the common default is a **two-sided 95% interval**. A one-sided interval is allowed only for an intrinsically directional scientific claim whose sidedness was frozen before outcome visibility; it may not be chosen after seeing result direction or magnitude.

### 14.3 Analytic versus resampling intervals

No single interval algorithm is valid for every Gate. Prefer a design-appropriate analytic or exact interval when its assumptions and sampling unit are justified. Otherwise, when resampling is appropriate, use a dependence-aware nonparametric procedure over the independent sampling/assignment unit or the highest cluster needed to preserve relevant dependence.

If the effective number of independent units is too small, the resampling distribution is degenerate, or the design cannot support a defensible interval, report the estimate, independent-unit counts, and limitation instead of manufacturing precision from lower-level observations.

If bootstrap/resampling is used, its interval construction must be frozen before outcome visibility. Root T does not force percentile, BCa, studentized, or another construction across all Gates.

## 15. Dependence-aware resampling and pseudo-replication

### 15.1 Inferential unit governs resampling

The number of rows, candidates, frames, reviewer ratings, retry attempts, or repeated measurements is not automatically the inferential sample size. The protocol must identify the independent unit or cluster supporting the target generalization, such as source, query, reviewer, workload/run, source-query block, or another scientifically justified unit.

If lower-level observations are nested within a higher-level independent unit, resampling the lower-level observations as if they were independent is prohibited when it would exaggerate precision.

### 15.2 Preserve dependence

A resampled cluster carries the observations needed to preserve relevant dependence. Pairing, blocks, repeated measures, and frozen treatment relationships are not broken to increase nominal resample size.

When intended generalization spans multiple random dimensions, such as both source items and reviewers, the Gate must preregister a method reflecting that structure. A one-dimensional candidate bootstrap is not a valid fallback merely because it is convenient.

### 15.3 Runs and retries

A retry attempt of the same frozen run is not an additional independent scientific replicate. Repeated successful runs contribute independent information only when the Gate protocol actually defines them as independent repeats under its sampling design.

## 16. Paired versus independent comparisons

A comparison is paired only when both conditions are observed on the same prospectively defined scientific unit or on a prospectively defined matched/block unit whose linkage is scientifically meaningful. The within-pair contrast is the primitive comparison; pair/block membership must be preserved in analysis and resampling.

Use an independent comparison only when observations arise from distinct independent scientific units and no valid pairing/block relation applies. Shared source, reviewer, workload, repeated-run family, or other relevant dependence must still be preserved or modeled.

An incomplete pair does not authorize silent complete-case restriction. The frozen Gate-specific missingness/denominator rule determines its treatment, and the uncertainty calculation follows that same population definition.

## 17. Multiplicity

### 17.1 Families are prospective

Multiplicity is governed by claims that can independently support the same scientific conclusion or decision, not by every number in one report. Before outcome visibility, comparisons must be identified as primary inferential, confirmatory secondary, descriptive secondary, or exploratory/post-hoc.

A comparison cannot become primary because its observed result is favorable.

### 17.2 Single primary claim

When exactly one preregistered primary inferential claim controls a decision, no multiplicity adjustment is required merely because additional descriptive metrics are reported. Those metrics do not acquire confirmatory status by proximity to the primary result.

### 17.3 Multiple independently decision-enabling claims

When two or more preregistered inferential comparisons can each independently justify the same positive conclusion, the common default is **strong familywise error control** over that family.

When adjusted p-values are the chosen implementation and no more design-appropriate simultaneous method was preregistered, the default is **Holm's step-down procedure**. Equivalent simultaneous-confidence-interval or design-specific procedures may be used when prospectively justified.

A Gate may instead preregister a joint rule requiring all co-primary conditions to succeed, hierarchical gatekeeping, or another design-specific structure. That structure must be frozen and justified, not retrofitted after outcomes are visible.

### 17.4 Descriptive and discovery-oriented analyses

Formal multiplicity correction is not mandatory for an explicitly descriptive family that cannot independently create a confirmatory pass/fail, superiority, non-inferiority, equivalence, or promotion claim. Descriptive reporting should emphasize effect estimates, uncertainty where meaningful, independent-unit counts, and disposition counts; it must not mine unadjusted significance thresholds to create a confirmatory claim.

False-discovery-rate procedures are not the cross-Gate default. They may be preregistered for a genuinely discovery-oriented family through the Gate-specific override record.

Unrelated Gate-specific families are not automatically combined into one portfolio-wide multiplicity family. A cross-Gate family exists only if a preregistered joint decision actually depends on those claims together.

Unplanned repeated outcome looks, stopping, selection, or continuation are part of the statistical decision process. If sequential looks are required, their stopping or error-control logic must be preregistered; otherwise later outcome-driven looks are post-outcome analyses.

## 18. Missingness and failure in uncertainty

The uncertainty population and denominator must match the frozen estimand. An interval calculation may not silently switch an all-planned estimand to an available-case estimand merely because complete observations are easier to analyze.

If `NO_RESULT`, `RUNTIME_FAILURE`, `INVALID_PROTOCOL`, `UNAVAILABLE_ARM`, or `NOT_ASSESSED` contributes to the frozen target outcome or denominator, the uncertainty procedure preserves that treatment. If a prospectively frozen exclusion rule removes a unit, provenance and disposition counts remain reportable.

Root T imposes no universal imputation rule. Imputation, censoring, model-based missing-data procedures, worst/best-case constructions, or missingness sensitivity analyses that affect a scored claim must be Gate-specific and prospectively justified, or explicitly labeled as later sensitivity/exploratory analysis.

When missingness prevents a defensible estimate or interval under the frozen analysis, report that limitation rather than silently redefining the estimand.

## 19. Effect magnitude, uncertainty, tests, and decision thresholds

The effect estimate, uncertainty interval, hypothesis-test quantity when used, and practical or Gate-specific decision threshold are distinct objects.

Statistical significance is not an effect size. A narrow interval does not establish practical importance unless a practical threshold was defined. An interval crossing a conventional null is not automatically a Gate failure, and a small p-value is not automatically a Gate success or promotion. Any practical superiority, equivalence, non-inferiority, reliability, latency, cost, or quality margin remains Gate-specific and must be frozen before outcome visibility when it controls a scored decision.

## 20. Gate-specific statistical override record

A Gate may replace a Stage-04 common default only through the recorded override/conflict process. The record must state:

1. Gate/root and affected protocol/analysis identity;
2. exact common default being replaced;
3. replacement method or decision rule;
4. scientific reason;
5. affected estimand and effect scale;
6. unit of inference and dependence/cluster structure;
7. paired/independent/blocked/repeated structure as applicable;
8. uncertainty level, sidedness, method, and resampling unit as applicable;
9. multiplicity family and correction/gatekeeping/descriptive rule as applicable;
10. missing/failure and denominator implications;
11. decision-threshold implication, if any;
12. timing relative to outcome visibility;
13. protocol/analysis version consequence;
14. exactly one allowed Chapter-2A decision state;
15. convergence conflict identifier when required.

An override may not waive dependence-aware inference, the prohibition on pseudo-replication, prospective primary/secondary/exploratory status, denominator and missing/failure provenance, separation of effect magnitude from uncertainty and decision thresholds, or the project evidence taxonomy. Root T does not edit P/Q/R/S artifacts; unresolved conflicts go to Chapter-2A convergence.

## 21. Stage-04 decision states

| Material decision | State |
| --- | --- |
| Effect estimate plus defensible uncertainty interval; default two-sided 95% | `FROZEN_SCIENTIFIC_CORE` |
| Resampling follows the independent unit/required cluster and preserves dependence | `FROZEN_SCIENTIFIC_CORE` |
| Retry attempts are not independent scientific replicates by default | `FROZEN_SCIENTIFIC_CORE` |
| Pairing requires prospectively meaningful shared/matched units | `FROZEN_SCIENTIFIC_CORE` |
| One primary inferential claim needs no correction solely because descriptive metrics exist | `FROZEN_SCIENTIFIC_CORE` |
| Multiple claims independently enabling the same positive decision default to familywise control; Holm is the default adjusted-p procedure absent a better preregistered method | `FROZEN_SCIENTIFIC_CORE` |
| Descriptive secondary reporting may remain unadjusted only while explicitly non-confirmatory | `FROZEN_SCIENTIFIC_CORE` |
| Effect, uncertainty, test quantity, and decision threshold remain distinct | `FROZEN_SCIENTIFIC_CORE` |
| Exact libraries, executable implementation, schema fields, report layout, RNG/seeds, and Chapter-1 bindings | `DEFERRED_INTERFACE_BINDING` |
| Actual selection among preregistered statistical branches depending on valid prior-Gate evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 22. Stage-04 adversarial check

Candidate-level resampling can exaggerate precision when source/query/reviewer/workload/run or another higher unit is independent; such pseudo-replication is prohibited.

A secondary, descriptive, or exploratory metric cannot become the preregistered primary metric after outcome visibility. A later promotion creates a new analysis/protocol version and remains post-outcome for already observed data.

The multiplicity rule is a default, not authority to rewrite a Gate-specific estimand. A scientifically different joint decision structure must use the override/conflict record and, if unresolved, convergence.

No uncertainty procedure may create a hidden complete-case exclusion or silent denominator shrinkage. Statistical precision or significance does not upgrade assertion-level evidence class. No Chapter-1 function/class/CLI/API/product schema or statistical library is frozen here.

## 23. Stage-04 boundary

Stage 04 ends with the uncertainty, dependence-aware resampling, paired/independent comparison, multiplicity, missingness-in-uncertainty, effect/threshold separation, and statistical-override defaults above.

It does **not** execute Stage 05 or Stage 06, Chapter 2B executable binding, provider/model calls or downloads, protected/archive-media access, scored empirical execution, production render/export, or Gate promotion.

The next safe action is to wait for the owner to send the Stage-05 launcher.

## 24. Stage-05 analysis freeze roles

Stage 05 adds a cross-Gate identity requirement to the Stage-04 statistical defaults. Before scored execution and before outcome-bearing information is visible, the statistical decision process must bind immutable identities or immutable references for:

- the governing protocol version;
- result-bearing metric computation code/specification;
- result-bearing statistics/analysis code/specification;
- the run manifest;
- the expected-result schema.

These are semantic freeze roles. Exact executable schema fields, digest algorithms, repository paths, libraries, and API/CLI bindings remain `DEFERRED_INTERFACE_BINDING` for Chapter 2B.

The expected-result schema defines structure and validation semantics, not preferred numeric outcomes. A schema selected or altered after viewing outcomes to make a favorable result appear valid is outcome-selected analysis drift.

## 25. Post-outcome analysis disposition

For already visible scored data, a result-bearing change to metric computation, statistical analysis, uncertainty construction, multiplicity handling, denominator treatment, exclusion logic, model specification, or another load-bearing analysis rule cannot retain the original preregistered primary-analysis identity.

The changed procedure receives a new analysis/code identity and is reported explicitly as a later secondary analysis (including sensitivity/corrective analysis) or as exploratory analysis according to purpose. The original frozen analysis remains reconstructable and historically retained when its inputs remain valid.

A formal new preregistration may designate the changed method as primary only for a new future run frozen before its outcomes are visible. Re-running old visible data under the changed method does not become prospectively primary by changing the label.

A non-result-bearing representation or packaging correction does not automatically create a new scientific analysis, but it may not mutate the immutable freeze record. If the change can alter any scored value, eligibility/disposition, denominator, interval, significance quantity, decision threshold application, or result-validity judgment, it is result-bearing.

## 26. Freeze drift, denominators, and exclusions

Changing code identity or result validation after outcome visibility must not be used to smuggle a denominator/exclusion change into the analysis.

In particular:

- a failed/unavailable result cannot disappear because revised code now omits the row;
- an expected-result schema cannot be loosened after viewing outcomes to convert an invalid/missing output into an eligible result without later-analysis/version status;
- a new exclusion discovered only because an outcome was inconvenient cannot enter the original primary denominator;
- a retry cannot replace the historical failed attempt or create an unregistered independent replicate;
- a metric/statistics implementation cannot silently change the scientific unit of inference or multiplicity family.

The Stage-03 missingness/exclusion record and Stage-04 uncertainty/multiplicity record remain binding constraints on Stage-05 analysis versioning.

## 27. Reporting and reproducibility

A scored evidence package must make it possible to reconstruct which frozen protocol, metric implementation, statistics/analysis implementation, run manifest, expected-result schema, software candidate/harness where applicable, and source artifacts produced each reported primary result.

Primary preregistered outputs and post-outcome analyses must be separable without relying on prose memory. A later analysis may be scientifically informative, but its later status is part of the result.

Evidence-class labels remain separate from statistical result status. Precision, agreement, statistical significance, low p-values, narrow intervals, or successful reproduction do not upgrade assertion-level evidence class.

## 28. Gate-specific override/version record

A Gate-specific scientific reason may require a different analysis convention, but the replacement must use the common override/conflict mechanism and state its timing relative to outcome visibility and its protocol/run/analysis version consequence.

A post-outcome replacement is never backdated into the original primary analysis. Root T records the common rule and conflict semantics only; it does not rewrite P/Q/R/S primary estimands or analysis artifacts.

## 29. Stage-05 decision states

| Material decision | State |
| --- | --- |
| Protocol/metric/statistics/run-manifest/expected-result-schema roles are frozen before scored execution/outcome visibility | `FROZEN_SCIENTIFIC_CORE` |
| Result-bearing post-outcome changes receive new identity and later-analysis status for already visible data | `FROZEN_SCIENTIFIC_CORE` |
| Expected-result schema is structural and cannot be outcome-selected to encode preferred results | `FROZEN_SCIENTIFIC_CORE` |
| Analysis-versioning cannot hide denominator, exclusion, missingness, dependence, or multiplicity drift | `FROZEN_SCIENTIFIC_CORE` |
| Exact code/package fields, digest/canonicalization, runtime libraries, validators, and Chapter-1 bindings | `DEFERRED_INTERFACE_BINDING` |
| Resolution of a preregistered statistical branch depending on valid prior-Gate evidence | `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` |

## 30. Stage-05 adversarial check

A script edited after outcomes are visible cannot still be called the preregistered primary implementation when the edit is result-bearing. A new name or file path without a new immutable identity is insufficient.

`NOT_OBSERVED` cannot be substituted for a measured zero/absence in a statistical table merely to complete a denominator. If a Gate prospectively maps a no-result disposition to a scored quantity, that mapping is a frozen estimand rule and remains distinct from assertion-level evidence class.

Synthetic/generated fixtures may validate analysis mechanics, but their outputs do not become real empirical observations or human visual/audio observations by passing statistical checks.

A cross-Gate override without timing, scientific reason, version consequence, decision state, and provenance is invalid; unresolved scientific conflicts go to Chapter-2A convergence.

## 31. Stage-05 boundary

Stage 05 ends with the analysis freeze-role, post-outcome versioning, and falsification conventions above.

It does **not** execute Stage 06, Chapter 2B executable binding, provider/model calls or downloads, protected/archive-media access, scored empirical execution, production render/export, or Gate promotion.

The next safe action is to wait for the owner to send the Stage-06 launcher.

## 32. Stage-06 terminal statistical reconciliation

The statistical convention set is terminal for Root T Chapter 2A. It preserves Gate ownership of the primary estimand while fixing the common anti-drift constraints: prospective population/denominator rules; explicit failure/missing/exclusion dispositions; dependence-aware inference; estimate-plus-uncertainty reporting; prospectively defined pairing and multiplicity families; separation of effect, uncertainty, test quantity, and decision threshold; and new immutable analysis identity for result-bearing post-outcome changes.

For convergence, statistical conflicts use the categories `T-C01-PRIMARY-SCIENCE`, `T-C03-MISSINGNESS-EXCLUSION-DENOMINATOR`, `T-C04-STATISTICAL-INFERENCE`, and `T-C06-ANALYSIS-VERSIONING` from the common contract. Interface-only implementation differences use `T-C07-INTERFACE-BINDING`; prior-evidence-dependent applicability uses `T-C08-PRIOR-GATE-CONDITIONAL`.

A Gate-specific statistical override must preserve the common default reference, Gate protocol/analysis identity, replacement method, scientific reason, inferential unit/dependence structure, denominator/missingness implications, timing relative to outcome visibility, version consequence, decision state, and convergence conflict identifier. The original common and Gate records remain reconstructable after convergence.

No Gate-specific primary estimand is selected or rewritten here. No empirical result is claimed. Provider activity, model download, protected/archive-media activity, and scored execution are `NONE`.

This Stage-06 section supersedes earlier intra-root “wait for Stage 05/06 launcher” next-action lines. The terminal next safe action is `OWNER_COORDINATOR_REVIEW_ROOT_T_TERMINAL; DO_NOT_RUN_CONVERGENCE`.
