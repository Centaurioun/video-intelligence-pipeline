# Chapter 2A — Cross-Gate Statistical Conventions

**Root:** T — Cross-Gate Statistics, Evidence, and Preregistration  
**Stage:** 03 — Preregistration freeze timing, missingness, and exclusions  
**Scope:** interface-independent scientific conventions only  
**Authority:** companion to `CROSS_GATE_PREREGISTRATION_AND_EVIDENCE_CONTRACT.md`  
**Chapter-1 interface dependency:** `NONE_FOR_FROZEN_CORE`

## 1. Purpose

This document translates the Stage-03 cross-Gate contract into common statistical handling conventions for analysis populations, denominators, missing dispositions, exclusions, and amendments.

It does **not** define one universal Gate-specific estimand. P/Q/R/S retain ownership of their primary scientific estimands and may use the recorded override/conflict process when a common default is scientifically inappropriate.

It also does not execute Stage 04. Confidence-interval methods, resampling/bootstrap defaults, multiplicity adjustments, effect-size defaults, and other uncertainty conventions remain for the Stage-04 launcher.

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

## 13. Stage-03 non-goals and boundary

This Stage does not choose:

- confidence-interval algorithms;
- bootstrap/resampling methods;
- multiplicity adjustments;
- statistical significance thresholds;
- universal effect-size metrics;
- universal Gate-specific denominators;
- Chapter-1 API/CLI names;
- executable schemas or validators.

Those remain for later authorized Stage-04/Stage-05/Chapter-2B work as applicable.

The next safe action is to wait for the owner to send the Stage-04 launcher.
