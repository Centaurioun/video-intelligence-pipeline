# Metrics and Statistical Protocol

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)

**Repair overlay:** R5 DECISION_MATRIX docs-stream repair set (M-01 acceptance cross-reference, M-04 pair-consistency diagnostic, M-09 precedence, S-05 precision/MDE); pack state `REPAIRED_PROPOSED`, still `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Predeclare how retrieval quality will be summarized so metrics are not changed after seeing which model benefits.

This protocol prioritizes paired effect sizes and practical utility over p-value-driven winner selection.

## Analytical Unit

The primary unit is the **query**.

All candidate comparisons are paired by identical `query_id`.

Do not treat returned hits within a query as independent observations for candidate-level uncertainty.

## Estimand and Common Evaluable Denominator

The primary estimand is `ITT_FROZEN_DENOM`:

- the denominator is the **full frozen query set**, fixed before execution;
- a missing, short, failed, or otherwise incomplete candidate result counts as 0 for the affected query metric under the existing **Missing Results** rule of this protocol;
- no query, sample, or arm may be dropped after results are seen in order to improve a candidate's value.

The secondary estimand is `COMPLETE_CASE`:

- denominator = queries for which all three arms returned a full Top-20 result list;
- reported with its own query count `N_common_complete_case_queries`;
- never substituted for the primary value and never used to rescue a primary comparison.

`N_common_*` values are functions of the frozen inputs only (frozen query set, frozen sample plan, frozen Top-20 pool depth, frozen eligibility rules). They must be computed and frozen in `B16` before any comparative output is inspected; they cannot be re-derived, narrowed, or widened after results are seen.

Under the default three-arm design all three arms are scored on the same frozen denominator. An arm whose coverage is incomplete is scored on that denominator, flagged in the report, and cannot be selected as winner on the strength of its missing queries (`B13_WINNER_DECISION_RULES.md`).

### Metric computation vs outcome selection (M-09 precedence)

The B07 and B13 rules are not contradictory; they govern different objects and the following precedence is authoritative:

- **B07 governs metric computation.** An arm with incomplete result coverage is scored on the **full frozen denominator** under `ITT_FROZEN_DENOM` (missing query results count as 0 for Success@K; ranking metrics use the predeclared missing-rank rule), and the arm is flagged `ARM_COVERAGE_INCOMPLETE` in the report.
- **B13 governs the outcome enum.** `B13_WINNER_DECISION_RULES.md` Step 0's `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` clause applies only when an arm is **ineligible, absent, or unable to produce a valid frozen-denominator result set at all** (failed eligibility gate, invalid run, or no result artifact). It does **not** apply merely because some query results within an otherwise valid result set are missing.
- If the texts ever appear to conflict: B13's eligibility clause controls *whether an outcome may be emitted*; this B07 rule controls *what number is computed*. Neither may silently override the other, and both the computed metric and the recorded coverage flag are reported.

### Estimand cross-reference (distinct vocabularies)

`ITT_FROZEN_DENOM` here is the **metric denominator estimand** and is a different concept from the run-manifest `estimand_plan` field (`THREE_ARM_FULL` / `REDUCED_TWO_ARM`, B11/B13), which selects the **comparison scope**. Neither subsumes the other, they use disjoint vocabularies, and they are never interchanged.

## Relevance

Graded relevance uses:

- 3 = direct/strong match;
- 2 = relevant;
- 1 = partial/weak;
- 0 = irrelevant.

Binary relevance threshold:

`relevant = grade >= 2`

Use adjudicated final grades when adjudication exists.

## Primary Retrieval Metrics

### Success@1

For each query:

```text
1 if rank-1 result is relevant
0 otherwise
```

Report macro-average across queries.

This is equivalent to binary top-1 success, not classification accuracy over frames.

### Success@5

For each query:

```text
1 if any relevant item occurs in ranks 1..5
0 otherwise
```

### Success@10

Same rule for ranks 1..10.

Success@K is valid under pooled judging when all returned items inside the evaluated K have judgments.

## Recall@K

True Recall@K is reported **only** when the query has complete ground truth.

For query q:

```text
Recall@K(q) =
number of known relevant items retrieved in top K
/
total number of known relevant items in frozen corpus/target set
```

Eligible ground-truth modes:

- `EXHAUSTIVE`;
- `TARGET_SET` when the target set is complete by construction.

For `POOLED` queries without exhaustive ground truth:

`Recall@K = NOT_COMPUTABLE`

Do not rename Success@K as Recall@K.

### Recall@5 / Recall@10

Compute at K=5 and K=10 for eligible queries.

Report:

- number of eligible queries;
- macro-average recall across eligible queries;
- distribution/median;
- candidate-paired delta.

## nDCG@10

Use graded relevance at ranks 1..10.

Default gain:

`gain(rel) = 2^rel - 1`

Discount:

`1 / log2(rank + 1)`

DCG@10:

```text
sum over ranks 1..10:
(2^relevance - 1) / log2(rank + 1)
```

nDCG@10:

```text
DCG@10 / IDCG@10
```

If IDCG is zero because no relevant item exists in the judged/ground-truth set, mark the query `NOT_COMPUTABLE_FOR_NDCG` rather than assigning a convenient score.

For pooled judgments, label the metric explicitly:

`pooled_nDCG@10`

and compute IDCG from the judged pooled relevance universe for that query. Do not present pooled nDCG as if the entire corpus relevance universe were exhaustively known.

## Primary nDCG Estimator (Owner decision pending)

Two mutually exclusive estimators are designed for the primary nDCG@10 aggregate. The choice is an Owner decision and is **not** made by this document.

1. **Single-estimator `J_q_v1` over all frozen queries (design recommendation).**
   For each frozen query `q`, one relevance/IDCG universe `J_q` is built from the frozen judged set for that query. `J_q` is arm-independent because the benchmark execution protocol freezes the deduplicated union of all three arms' Top-20 results before any metric is computed. nDCG@10 is then macro-averaged over all frozen queries under the single estimator `J_q_v1`.
2. **Per-mode weighted means.**
   nDCG@10 is computed within each judgment-universe mode (`EXHAUSTIVE`, `TARGET_SET`, `POOLED`, `MIXED`) and combined using a predeclared weighting over the frozen mode histogram.

Status: `PROVISIONAL_DESIGN`; `OWNER_DECISION_PENDING`; frozen at the B16 pre-execution freeze after real corpus/model evidence (BQ-11/M1).

Rules:

- no primary aggregate may mix estimators — a run reports exactly one primary estimator, named with the value;
- the estimator choice is required before the B16 freeze; a run without a recorded choice has no primary nDCG value;
- the estimator choice must be recorded in the `B16` receipt before the primary value is computed;
- the judgment-universe mode is descriptive only and does not change the primary value under `J_q_v1`.

## Irrelevant-Result Burden

Report:

`Irrelevant@K = count(grade 0 in top K) / K`

Recommended K:

- 5;
- 10.

Lower is better.

This is useful because two candidates can have the same Success@5 while one returns much more noise.

`Recall@5/10` and `Irrelevant@5/10` are secondary/diagnostic metrics: they are reported but do not select a winner under `B13_WINNER_DECISION_RULES.md`.

## Editorial Usefulness

Keep editorial usefulness separate from relevance.

Suggested summaries:

- mean/median hit-level usefulness in top 5;
- proportion of top-5 hits scored usefulness >=2;
- optional query-level blinded reviewer preference after individual judgments are frozen.

Editorial usefulness is secondary and should not override a major retrieval failure without an explicit winner rule.

## Language Analysis

For matched Turkish/English concept pairs:

- report each language separately;
- report paired TR–EN delta within each candidate;
- report whether model ranking changes by language.

Do not average languages together without also publishing stratified results.

## Category / Difficulty Analysis

Report stratified metrics by:

- taxonomy category;
- difficulty D1/D2/D3;
- ground-truth mode.

These are diagnostic slices.

Avoid declaring a winner from a tiny subgroup alone unless winner rules explicitly allow it.

## Candidate Pairing

Required pairwise comparisons:

- V1 Base vs V2 Base;
- V1 Base vs V2 So400m;
- V2 Base vs V2 So400m.

For each metric report:

- per-candidate aggregate;
- paired mean/median delta where meaningful;
- win/tie/loss count across queries;
- query count included;
- excluded/not-computable count and reason.

## Uncertainty

Preferred descriptive uncertainty:

**paired cluster bootstrap over frozen query clusters**

Define the resampling cluster as:

- `analysis_cluster_id = concept_pair_id` for matched Turkish/English concept pairs;
- otherwise `analysis_cluster_id = query_id`.

This prevents translated versions of the same semantic concept from being treated as statistically independent.

Because pair members share a cluster, pooled uncertainty and pooled agreement statistics can hide Turkish/English intra-pair annotation disagreement. The mandatory per-pair `pair_binary_agreement` / `pair_graded_mean_absolute_difference` diagnostic and the translation-equivalence attestation are defined in the B05 Annotation Quality Acceptance Gate and are recorded in the B16 receipt; a measured pair agreement below `pair_consistency_floor` is an annotation-quality failure (`ANNOTATION_QUALITY_BLOCKED`, recorded there as `pair_consistency_status = PAIR_CONSISTENCY_WARNING`), while missing or incomplete attestation/evidence is the separate `NOT_APPLICABLE_UNATTESTED` guardrail condition.

Procedure:

1. sample `analysis_cluster_id` values with replacement;
2. include all query rows belonging to each sampled cluster;
3. preserve candidate pairing within every included query;
4. compute the candidate delta using the frozen macro-query aggregation;
5. repeat a predeclared number of times;
6. report a 95% percentile interval.

Default planning value:

`10,000 paired cluster-bootstrap resamples`

The final run manifest must record the random seed, bootstrap unit, and number of unique analysis clusters.

These intervals describe uncertainty within the frozen query-cluster set/resampling procedure. Because the corpus/query set is purposively selected rather than a random sample of all possible archive use cases, do not overinterpret them as population-wide confidence intervals.

## Annotation Agreement Diagnostics and Acceptance

Before adjudicated judgments are collapsed into final relevance labels, report reviewer-agreement diagnostics:

- exact graded agreement;
- mean absolute grade difference;
- exact binary-relevance agreement at grade >=2;
- **Krippendorff's alpha (ordinal)** over pre-adjudication 0–3 grades, reported overall and per language (`tr`, `en`);
- optionally, linearly weighted Cohen's kappa when exactly two reviewers have a sufficiently large common set.

Agreement is **not diagnostics-only**. The `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md` Annotation Quality Acceptance Gate defines the acceptance metric (Krippendorff's alpha), the acceptance floor `iaa_acceptance_floor` (`PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`, proposed 0.67, frozen at B16), the adjudicated-share floor, and the TR/EN intra-pair consistency diagnostic. If any acceptance check fails, the judgment set is `ANNOTATION_QUALITY_BLOCKED`, no metric in this protocol is computable, and no winner-bearing outcome may be emitted.

These diagnostics describe annotation reliability. They are not candidate quality metrics and must not be used as a post-hoc winner tie-breaker.

## Precision Target and Minimum Detectable Effect

Winner selection uses practical-equivalence bands (B13), but a band is only interpretable if the frozen design can resolve a difference of that size. Before execution:

- **MDE definition.** The minimum detectable effect `mde_success5` is the smallest true paired difference in Success@5 that the frozen design (frozen `N_common_success5` query count and `analysis_cluster_id` cluster structure) can detect with the predeclared two-sided alpha and power, computed from the frozen inputs only. The MDE method, alpha and power must be recorded (`mde_method`, `mde_alpha`, `mde_power`); the method and its planning values are `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (B1) and are frozen at B16.
- **Precision requirement.** The frozen design must satisfy `mde_success5 <= success5_band`. If it does not, the design is `UNDERPOWERED_FOR_BAND`: B16 is `BLOCKED_DO_NOT_RUN`, and the only resolutions are increasing the frozen common query count (new benchmark version) or a pre-freeze Owner decision on the band policy. The precision requirement may not be waived after results are seen.
- **Selection consequence.** A candidate difference inside `(-mde_success5, +mde_success5)` is `INDETERMINATE_PRECISION` and may not by itself drive `SELECT_*`; B13's band rules apply only to differences the design can resolve.

**Practical threshold is not statistical significance.** The equivalence bands and the success-band floor are governance thresholds chosen for decision usefulness. They are not confidence intervals, not significance tests, and passing or failing a band says nothing about statistical significance. The paired cluster-bootstrap interval is descriptive and is not used to declare a winner.

## Optional Inferential Tests

Formal hypothesis tests are **not required** for winner selection.

If added later, they must be declared before final result interpretation and appropriate to the paired, clustered query design.

Do not add a test after seeing a borderline result.

If multiple pairwise tests are performed, define multiplicity handling before execution.

## Missing Results

If a candidate fails to return K results for a query:

- preserve the failure;
- do not backfill from another run;
- missing ranks count as no successful/relevant hit for Success@K;
- ranking metrics use the predeclared missing-rank rule;
- operational failure is also recorded separately.

If a candidate cannot process a frozen sample because of a technical failure, do not silently replace the sample with a nearby frame.

## Ties

For deterministic exact retrieval, equal similarity scores should use the candidate implementation's predeclared deterministic tie-breaking rule.

Record that rule in the benchmark execution protocol.

Do not break ties manually based on relevance.

## Macro vs Micro Aggregation

Primary candidate quality summaries use **macro aggregation by query** so long videos/queries with many relevant samples do not dominate.

Micro counts may be reported as supplementary diagnostics.

## Minimum Report Content

For every headline metric include:

- metric definition/version;
- K where relevant;
- ground-truth mode restrictions;
- number of queries;
- number of unique analysis clusters;
- number not computable per metric (not only a single pooled count);
- candidate value;
- pairwise deltas;
- uncertainty method if used.

The report must also include:

- editorial-usefulness median and the proportion of top-5 hits with usefulness >=2;
- warm-query latency p90/min/max (not only the median);
- model-load minimum/maximum and the model-load repetition count;
- process RSS before model load and after model load;
- metadata-storage bytes and thumbnail-cache bytes;
- index rows per second;
- index seconds per source second (the inverse of the source-duration-to-index-time ratio);
- the identity digest set consumed by the run (per the `B09` identity bindings).

## Winner-Rule Boundary

This file defines metrics.

It does not decide how much quality gain is required to justify additional model/runtime cost.

That is reserved for `B13_WINNER_DECISION_RULES.md`, which must be frozen before final comparative interpretation.
