# Chapter 2A Convergence — C03 Statistical Reconciliation

**Program:** `chapter2-empirical-program-20260925-v1`  
**Phase:** `2A_CONVERGENCE`  
**Stage:** `C03` — statistics, multiplicity, inter-rater, thresholds, and decision-rule reconciliation  
**Assigned branch:** `planning/chapter2-empirical-program-20260925-v1/2a-convergence`  
**Frozen convergence start:** `e292e4ea966526a2ceec974454e26c40435f6f1f`  
**C03 prompt blob:** `f0ec5fd36a7c5057b5f69ce6bd468a6d06cb71a7`

## 1. Authority and activity boundary

This document is a convergence overlay only. It does not edit or supersede the sealed P/Q/R/S/T root histories. Exact terminal root artifacts remain the scientific source authority.

Terminal statistical inputs re-read for C03:

| Root | Terminal head | Statistical / protocol blob used |
| --- | --- | --- |
| P | `d8e189314736b282e2bcdb840273d1f7ad87989e` | `GATE0_DIAGNOSTIC_PROTOCOL.md@51267178741da77464153a2cd8776c2a7abd806c` |
| Q | `67f16630a750193949f74cb64033cf810fb628f6` | `GATE1_BENCHMARK_PROTOCOL.md@12f8d94719f1018537fd4e193905be448b94f2bb` |
| R | `8adf04772d40d6dd1087deb442b7cb5a2ff82f16` | `GATE2_SCALE_RELIABILITY_PROTOCOL.md@47c1266ee83408a3b0b427e2831cd8df5e1aefe7` |
| S | `90a624ffb43b596a71c5dfdd60deb8838f384c69` | `GATE3_EDITORIAL_QC_PROTOCOL.md@88f6eb0b6a95f67b49f87ae2cba6259faf9cc55f` |
| T | `a7bcb67b37e238d5c1b2d21d9004074da13d65d5` | `STATISTICAL_CONVENTIONS.md@bd5752f48327dccbac30a582eda04f7fa19b455d` |

No provider/model call, model download, protected-media access, scored execution, production render/export, Gate promotion, Chapter-2B work, or canonical-main mutation is performed by C03.

## 2. Common rules retained from terminal Root T

C03 retains, without turning them into universal Gate-specific estimands:

1. effect estimate first, with a two-sided 95% interval as the common default unless a prospectively justified Gate-specific alternative is frozen;
2. the scientifically valid independent unit or highest required cluster governs inference/resampling;
3. pairing, blocks, repeated measures, reviewer structure, and other relevant dependence are preserved rather than broken to inflate nominal sample size;
4. retries are not independent scientific replicates by default;
5. one preregistered primary inferential claim does not require multiplicity correction merely because descriptive secondary metrics are also reported;
6. two or more claims that can independently enable the same positive decision require strong familywise error control;
7. when adjusted p-values are used and no better preregistered method applies, Holm's step-down procedure is the common fallback;
8. missingness/failure/censoring treatment must match the frozen Gate-specific estimand; Root T imposes no universal imputation or censoring estimator;
9. practical thresholds remain Gate-specific and distinct from statistical significance;
10. a Gate-specific departure from a common default must be explicit, prospective, justified, and versioned.

## 3. P — Gate-0 reconciliation

### 3.1 P-CONV-01 — residual cross-query dependence

**Disposition:** `RESOLVED`.

The Gate-0 primary analysis remains exactly the Root-P analysis:

- primary estimand: paired query-level `Delta_10`;
- frozen positive-query denominator: 24;
- primary uncertainty: 95% family-stratified paired nonparametric bootstrap over query IDs;
- six query IDs sampled with replacement within each of four primary families;
- semantic and metadata outcomes carried together within query;
- 20,000 preregistered replicates;
- percentile limits at 2.5% and 97.5%.

Candidate rows, rank positions, frames, windows, source revisions, and repeated manifestations of one event do not become primary independent observations.

Residual dependence caused by distinct query intents sharing a source-relation component, recording/session, or underlying event is handled by a **prospectively frozen descriptive dependence sensitivity**, not by silently replacing the Root-P primary analysis:

1. Before scored outcome visibility, construct a query-relation graph from immutable provenance and gold-review facts only. An edge records a scientifically supported shared source-relation component, recording/session, or underlying event capable of inducing cross-query dependence. Arm performance may not be used to create or remove an edge.
2. The graph's connected components are the **dependence components** for this sensitivity. Report component count, component sizes, family composition, and the query IDs in each component.
3. If a relation dimension needed to establish an edge is unavailable, preserve that fact as `NOT_OBSERVED`; absence of a known edge is not proof of statistical independence.
4. Run a leave-one-dependence-component-out influence sensitivity. For each component, remove that component's query IDs from both arms together, recompute `Delta_10` on the remaining paired queries, and report the resulting values, their range, and the change from the frozen primary point estimate.
5. Label this output `DESCRIPTIVE_DEPENDENCE_SENSITIVITY`. It produces no replacement primary confidence interval, no confirmatory p-value, no altered primary denominator, and no rescue/failure path for the preregistered Gate-0 decision.
6. If every query is a singleton under the available provenance, report that no shared-provenance component was identified; do not claim independence was proven.
7. Any future attempt to make cross-query clustering decision-bearing or to replace the frozen primary bootstrap requires a new prospective Gate-0 protocol/analysis version before outcome visibility.

This exposes influence from shared sources/sessions/events without rewriting Root-P's primary query estimand or manufacturing extra independent replicates.

### 3.2 P-CONV-03 — multiplicity and no-rescue rule

**Disposition:** `RESOLVED`.

Root T's single-primary rule is compatible with Root P. Gate 0 has exactly one primary inferential claim in this protocol version, so no multiplicity adjustment is added merely because family summaries, Hit@1, Hit@5, MRR@10, coverage/failure summaries, source-coverage analyses, absent-query analyses, or `U_UNJUDGEABLE` sensitivity bounds are reported.

All such outputs remain descriptive/sensitivity analyses. None may:

- substitute for `Delta_10`;
- become primary after outcomes are visible;
- rescue a failed, null, negative, or insufficient primary result;
- convert `INSUFFICIENT_EVIDENCE` into a positive result.

A later protocol that creates multiple independently decision-enabling confirmatory Gate-0 claims must prospectively define that new family and apply the common strong-familywise-control rule. It is not part of the current Root-P primary analysis.

### 3.3 Explicit Gate-0 statistical override record

C03 records one explicit override because Root P's already-frozen primary resampling unit is more specific than the Root-T dependence default and cannot be silently replaced.

| Field | Frozen C03 record |
| --- | --- |
| Gate/root | P / Gate 0 |
| Protocol / analysis identity | `gate0-diagnostic-preregistration-v1.1.0` / `gate0-primary-analysis-v1.0.0` |
| Conflict | `P-CONV-01` |
| Common default being displaced for the primary analysis | Resample/model at the highest cluster required to preserve all relevant dependence |
| Gate-specific primary rule retained | Family-stratified paired query-ID bootstrap, 24 positive queries, 20,000 replicates, 95% percentile interval |
| Scientific reason | Query-level useful-moment discovery and balanced query-family inference are the sealed Root-P primary science; replacing the resampling unit during convergence would silently rewrite that science |
| Residual-dependence safeguard | Pre-outcome provenance relation graph plus descriptive leave-one-dependence-component-out influence sensitivity |
| Unit / structure | Query is primary unit; semantic/metadata outcomes paired; family stratification preserved |
| Missingness / denominator effect | None on the primary analysis; sensitivity deletions are explicitly secondary and never redefine the primary 24-query denominator |
| Multiplicity effect | None; one-primary/no-rescue rule remains |
| Threshold effect | None |
| Timing | Frozen at C03 before scored Gate-0 execution |
| Version consequence | A future decision-bearing replacement of the primary dependence treatment requires a new Gate-0 protocol/analysis version; root history is not rewritten |
| Decision state | `RESOLVED` |

No other C03 Gate-specific statistical choice departs from a Root-T default; Q and S select methods where Root T deliberately supplies no universal coefficient/interval construction, and R adopts Root-T defaults.

## 4. Q — Gate-1 reconciliation

### 4.1 Q-T-UNCERTAINTY-MULTIPLICITY

**Disposition:** `RESOLVED`.

C03 freezes the following prospective Gate-1 convention while retaining Q's Gate-owned estimand, independent-cluster definition, frozen strata/weights, failure-inclusive accounting, and direct-comparison pairing.

#### Point estimate and interval

For each inferential direct arm contrast:

1. resample the highest independent Gate-1 population-sampling cluster frozen by Q;
2. preserve frozen strata and target weights;
3. carry all compared-arm outcomes for the sampled cluster together;
4. retain attempted failures as their frozen failure-inclusive contributions rather than resampling successes only;
5. recompute the Gate-1 arm estimands and contrast on the same resampled cluster set;
6. use a two-sided 95% **percentile paired-cluster bootstrap interval**, reporting empirical 2.5% and 97.5% quantiles of the preregistered bootstrap distribution.

The implementation's replicate count, RNG/seed serialization, statistical library, and machine field names remain Chapter-2B bindings, but they must be frozen before scored outcome visibility and cannot change the scientific construction above.

#### Small-sample / non-estimable behavior

No lower-level row, candidate, attempt, frame, or success-only observation may be substituted for insufficient independent clusters.

If the independent-cluster structure is too small, required strata are unsupported, the resampling distribution is degenerate, or the frozen design otherwise cannot support a defensible requested interval, C03 requires:

- report the Gate-owned point estimate when computable;
- report independent-cluster and disposition counts;
- state the interval limitation;
- do not manufacture precision with a lower-level or post-hoc parametric fallback;
- classify a decision that requires inferential adequacy as `INSUFFICIENT_EVIDENCE`.

C03 invents no universal numerical minimum cluster count; analyzability follows the frozen design and observed independent information.

#### Multiplicity family

Within each scientifically comparable Gate-1 family, define `m` before outcome visibility as the number of preregistered primary contrasts that can each independently satisfy the same broader-study positive decision.

- If `m = 1`, the ordinary two-sided 95% percentile paired-cluster interval is decision-bearing.
- If `m > 1`, strong familywise error control at familywise `alpha = 0.05` is required. For interval-based Gate-1 decisions, use **Bonferroni simultaneous percentile intervals** from the same paired-cluster bootstrap: each contrast uses two-sided coverage `1 - 0.05/m`, with percentile tails `0.025/m` and `1 - 0.025/m`.
- If adjusted p-values are additionally reported, Holm's step-down procedure is the common adjusted-p fallback; p-values are not required merely to duplicate an interval-based decision.
- Descriptive secondary metrics cannot independently enable `EVIDENCE_SUPPORTS_BROADER_STUDY` and therefore are not inserted into this confirmatory family merely because they appear in the same report.
- Scientifically incomparable families remain separate; no portfolio-wide family is manufactured.

This is a design-specific simultaneous-interval realization explicitly permitted by terminal Root T, not a deviation from its strong-familywise-control default.

#### Arm-set amendments and analysis versioning

A primary arm-set amendment is permitted only before scored outcome visibility under Q's existing rules. Such an amendment must:

- create the applicable new protocol/analysis version;
- recompute the decision-enabling contrast family and `m`;
- refreeze the simultaneous-interval/multiplicity obligations before execution;
- preserve removed/unavailable-arm history.

After outcome visibility, the original primary family is frozen. A newly available or newly added arm requires a new versioned experiment or an explicitly secondary/exploratory analysis and cannot enter the original confirmatory family.

### 4.2 Q-T-BROADER-STUDY-ADEQUACY

**Disposition:** `RESOLVED_CONDITIONAL_ON_PRIOR_EVIDENCE`.

C03 resolves the state-transition logic prospectively without fabricating arm-specific practical margins that cannot yet be scientifically bound.

For each scientifically comparable Gate-1 family, before scored outcome visibility the future authorized Gate-1 protocol version must freeze:

- the eligible arm/comparator relationships;
- every decision-bearing estimand and practical margin/guardrail;
- whether each predicate is required jointly or can independently enable the broader-study state;
- the multiplicity family implied by those predicates;
- the valid evidence/estimability requirements.

After a valid scored run:

1. **`INSUFFICIENT_EVIDENCE`** — use when the intended family-level decision is scientifically valid in principle but one or more required decision-bearing quantities cannot be defensibly estimated, required simultaneous uncertainty cannot be produced, required evidence is incomplete, or another frozen adequacy requirement is unmet.
2. **`NO_ELIGIBLE_WINNER`** — use only when the family is decision-adequate under every frozen validity/estimability/multiplicity requirement and zero eligible arms satisfy the complete preregistered broader-study predicate.
3. **`EVIDENCE_SUPPORTS_BROADER_STUDY`** — use only when the family is decision-adequate and one or more eligible arms satisfy the complete preregistered broader-study predicate, including any multiplicity-controlled inferential condition and every required practical/operational guardrail.

Multiple arms may satisfy the rule. This state does not rank them, select one winner, authorize adoption, authorize production, or promote a Gate. Scientifically incomparable families receive separate family-level states rather than a manufactured overall winner.

The logical rule is frozen now. Exact family-specific numerical margins/guardrails remain conditional on the future valid Gate-0 prerequisite evidence, the concrete prospectively bound Gate-1 arm/comparability family, and separate execution authority; they may not be chosen after Gate-1 outcomes are visible.

## 5. R — Gate-2 reconciliation

### 5.1 R06-CM-01 — materiality thresholds and repeat/confirmation ownership

**Disposition:** `RESOLVED_CONDITIONAL_ON_PRIOR_EVIDENCE`.

Gate 2 owns:

- materiality thresholds for Gate-2 deficits;
- repeat/confirmation depth required for a Gate-2 scientific decision;
- the relationship of those thresholds/repeats to the selected workload/scenario and Gate-2 estimand.

Root T does not own or invent those values. They remain `CONDITIONAL_ON_PRIOR_GATE_EVIDENCE` until the relevant authorized prior-Gate capability/population/workload evidence exists, and then must be prospectively frozen before scored Gate-2 execution. Retry/recovery attempts do not inflate the independent-repeat count.

No numeric threshold or repeat count is guessed by C03.

### 5.2 R06-CM-05 — uncertainty and multiplicity defaults

**Disposition:** `RESOLVED`.

Root R adopts the terminal Root-T common defaults without a Gate-2 override:

- two-sided 95% interval unless a prospectively justified Gate-2 alternative is frozen;
- dependence-aware analysis/resampling at the Gate-2 independent run/workload/cluster unit defined by its eventual estimand;
- retries are not independent scientific replicates;
- multiple independently decision-enabling claims require strong familywise error control;
- Holm step-down is the adjusted-p fallback absent a better prospectively frozen method;
- descriptive diagnostics cannot rescue a failed decision-bearing Gate-2 criterion.

The exact Gate-2 estimator follows the future prospectively frozen Gate-2 estimand and workload structure rather than being invented by convergence.

### 5.3 R06-CM-06 — statistical censoring method

**Disposition:** `RESOLVED_CONDITIONAL_ON_PRIOR_EVIDENCE`.

C02 already resolved the non-statistical versioning consequence. C03 adds the statistical rule:

1. Gate 2 owns any censoring treatment that changes a Gate-2 estimand, denominator, failure interpretation, latency/throughput/recovery quantity, or decision rule.
2. Root T supplies governance only: censoring must be prospective, attributable, consistent with the frozen population/denominator, and version-bearing when scientifically material.
3. A timeout, interruption, failed attempt, unavailable metric, or incomplete measurement is not silently recoded into an uncensored success or dropped to improve the estimate.
4. C03 does not invent a universal survival/censoring estimator. If a future Gate-2 decision-bearing estimand genuinely contains censored observations, the Gate-2 protocol must prospectively freeze the censoring endpoint, estimator/treatment, assumptions, denominator consequences, and sensitivity/limitation handling before outcome visibility.
5. If the future Gate-2 estimand does not require a censoring estimator, preserve the explicit failure/missing/disposition accounting and do not introduce one merely for statistical ornament.
6. Changing a decision-bearing censoring rule after outcome visibility requires the applicable new protocol/analysis version and cannot be presented as the original preregistered analysis.

The exact censoring estimator therefore remains conditional on the future evidence-selected Gate-2 workload/estimand; this is not an unresolved cross-root authority conflict.

## 6. S — Gate-3 inter-rater reconciliation

### 6.1 S-T-IRR-01 — coefficient family, weighting, uncertainty, small-sample, multiplicity

**Disposition:** `RESOLVED`.

The primary inter-rater coefficient family for Gate-3 pre-adjudication reviewer agreement is **Krippendorff's alpha**, chosen because Root S permits two or more raters, unequal/missing eligible reviewer assignments, categorical/ordinal constructs, and immutable pre-adjudication ratings.

#### Construct separation

Compute agreement separately by declared construct and evidence layer:

- visual-observation constructs remain `VISUALLY_OBSERVED`;
- audio-observation constructs remain `AUDIO_OBSERVED`;
- editorial usefulness/acceptability constructs remain `EDITORIAL_INFERENCE`.

An agreement statistic never changes the evidence class of the underlying records, and agreement in one layer cannot substitute for missing observation in another.

#### Metric / weighting rule

- Binary and nominal/categorical constructs use **Krippendorff alpha with nominal disagreement distance**.
- Ordered categories use **Krippendorff ordinal alpha with the standard ordinal disagreement distance**, with category order frozen by the rubric before outcome visibility and ordinal distances derived under the standard Krippendorff ordinal-alpha definition from the pooled pre-adjudication category distribution. Arbitrary post-hoc linear/quadratic kappa weights are not substituted.
- Percent agreement may be reported descriptively but is not the sole reliability analysis when alpha is applicable.

`UNCERTAIN`, `ABSTAIN`, `NOT_APPLICABLE`, `NOT_OBSERVED`/not-assessed, invalid-package, and blocked opportunities remain explicit accounting states. They are not silently recoded as substantive categories merely to make alpha computable. Any statistic-specific analyzable subset and its exclusion rule are reported alongside the full assignment denominator.

#### Independent unit and uncertainty

The primary reliability generalization is to the frozen target/review-unit population for the eligible reviewer panel; it does not claim a new reviewer-population generalization.

Use a two-sided 95% **percentile cluster bootstrap over the highest independent review-target cluster**:

1. identify the independent review unit, or a higher source/session/event cluster when multiple reviewed targets share dependence that must be preserved;
2. resample those independent clusters with replacement;
3. carry every eligible pre-adjudication reviewer rating, reviewer identity, construct, and frozen target association for each sampled cluster together;
4. recompute the applicable alpha on every valid replicate;
5. report empirical 2.5% and 97.5% percentile limits when the distribution is defensible.

Repeated ratings by the same reviewer remain intra-rater/repeated observations and are never counted as independent raters. Adjudicated ratings are downstream decisions and do not replace the frozen pre-adjudication data used for the primary coefficient.

If a future protocol intends inference to a reviewer population beyond the frozen eligible panel, it must prospectively add a reviewer-aware crossed/multilevel resampling or modeling design before outcome visibility; one-dimensional target resampling cannot silently support that broader claim.

#### Small-sample / undefined behavior

If fewer than two eligible pre-adjudication raters exist for the required analyzable units, expected disagreement is undefined/zero for the coefficient, independent-cluster support is insufficient, or the bootstrap distribution is otherwise degenerate/non-defensible:

- do not manufacture alpha or an interval;
- preserve and report assignment counts, analyzable counts, disagreement counts, and descriptive percent agreement where meaningful;
- label the coefficient/interval `NOT_ESTIMABLE`;
- when a positive Gate-3 reliability decision requires that coefficient, treat reliability evidence as `INSUFFICIENT_EVIDENCE`.

No reviewer rating, candidate row, repeated presentation, or adjudication event is promoted to an independent replicate to escape this condition.

#### Multiplicity

Agreement claims are prospective and construct-specific.

- Purely descriptive reliability diagnostics require no multiplicity correction and cannot independently create a positive Gate-3 disposition.
- If two or more preregistered agreement claims can each independently enable the same positive reliability conclusion, they form one confirmatory family with strong familywise error control; Holm is the adjusted-p fallback if adjusted p-values are used.
- If a Gate-3 decision prospectively requires **all** applicable reliability conditions jointly, the joint intersection rule is retained rather than allowing one high-agreement construct to rescue another. A missing visual, audio, or editorial reliability requirement cannot be compensated by a different evidence layer.
- Visual, audio, and editorial constructs are never pooled into one coefficient merely to increase sample size.

Root T has no universal agreement coefficient or ordinal-weighting default, so selecting Krippendorff alpha and its standard nominal/ordinal distance rules is a Gate-3 method binding, not a deviation requiring an override record.

## 7. C03 deferred implementation bindings

The following are scientific-method implementation bindings reserved for later authorized Chapter 2B and do not change the C03 scientific decisions:

1. exact software realization of the Gate-0 query-relation graph and leave-one-dependence-component-out report;
2. exact Gate-1 statistical library, RNG/seed serialization, replicate count, result-envelope fields, and reporting implementation for the frozen paired-cluster/bootstrap/simultaneous-interval rules;
3. exact Gate-3 alpha/bootstrap library, numerical implementation, review-result fields, and serialization.

No final API, CLI, class/function, schema path, or Chapter-1 implementation symbol is frozen here.

## 8. Conditional prior-evidence items retained by C03

C03 adds no fabricated completed fact. The following remain conditional:

1. Gate-1 concrete family-specific broader-study numerical margins/guardrails — require valid prerequisite Gate-0 evidence, prospectively bound Gate-1 arm/comparability families, and separate scored-execution authority;
2. Gate-2 materiality thresholds and repeat/confirmation values — require the relevant authorized prior-Gate capability/population/workload evidence;
3. Gate-2 decision-bearing censoring estimator/treatment, if one is scientifically required — depends on the future evidence-selected Gate-2 estimand/workload and must be frozen prospectively.

The pre-existing C02 Gate-1 dependency on an exact validity-bearing Gate-0 terminal milestone/receipt remains unsatisfied and unchanged.

## 9. Adversarial self-check

- **T default replacing Gate science:** not observed. P's primary query estimand/bootstrap is retained through an explicit override record; Q's cluster/pair structure is retained; R owns thresholds/repeat/censoring science; S preserves review constructs/evidence classes.
- **Invented prior-evidence values:** none. Q family-specific practical margins and R threshold/repeat/censoring values remain conditional rather than guessed.
- **Secondary rescue:** prohibited for P, Q, R, and S. Descriptive/family diagnostics cannot become post-hoc confirmatory substitutes.
- **Pseudo-replication:** prohibited. Query subrows, attempts/retries, reviewer repeats, adjudications, candidate rows, frames, and other subordinate observations do not become independent samples.
- **Inter-rater evidence upgrade:** prohibited. Reliability never changes `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, or `EDITORIAL_INFERENCE` into another evidence class.
- **Root-history rewrite:** none; all P/Q/R/S/T artifacts remain read-only.
- **Interface leakage:** no final API/CLI/schema/repository-symbol binding is frozen.
- **Empirical overclaim:** no empirical outcome, superiority, reliability result, Gate promotion, or production-readiness fact is claimed.

## 10. C03 conflict disposition summary

| Conflict | C03 disposition |
| --- | --- |
| `P-CONV-01` | `RESOLVED` |
| `P-CONV-03` | `RESOLVED` |
| `Q-T-UNCERTAINTY-MULTIPLICITY` | `RESOLVED` |
| `Q-T-BROADER-STUDY-ADEQUACY` | `RESOLVED_CONDITIONAL_ON_PRIOR_EVIDENCE` |
| `R06-CM-01_GATE2_THRESHOLD_REPEAT_OWNERSHIP` | `RESOLVED_CONDITIONAL_ON_PRIOR_EVIDENCE` |
| `R06-CM-05_UNCERTAINTY_MULTIPLICITY_DEFAULTS` | `RESOLVED` |
| `R06-CM-06_STATISTICAL_CENSORING_METHOD_ONLY` | `RESOLVED_CONDITIONAL_ON_PRIOR_EVIDENCE` |
| `S-T-IRR-01` | `RESOLVED` |

**Blocking statistical conflicts after C03: 0.**

C03 stops here. Frozen-set composition, final conflict-ledger closure, adversarial terminal freeze, and every Chapter-2B action remain outside this stage.
