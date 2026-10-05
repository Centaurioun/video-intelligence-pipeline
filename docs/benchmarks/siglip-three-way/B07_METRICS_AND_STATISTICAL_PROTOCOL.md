# Metrics and Statistical Protocol

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Predeclare how retrieval quality will be summarized so metrics are not changed after seeing which model benefits.

This protocol prioritizes paired effect sizes and practical utility over p-value-driven winner selection.

## Analytical Unit

The primary unit is the **query**.

All candidate comparisons are paired by identical `query_id`.

Do not treat returned hits within a query as independent observations for candidate-level uncertainty.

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

## Irrelevant-Result Burden

Report:

`Irrelevant@K = count(grade 0 in top K) / K`

Recommended K:

- 5;
- 10.

Lower is better.

This is useful because two candidates can have the same Success@5 while one returns much more noise.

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

## Annotation Agreement Diagnostics

Before adjudicated judgments are collapsed into final relevance labels, report reviewer-agreement diagnostics when multiple independent reviewers are available:

- exact graded agreement;
- mean absolute grade difference;
- exact binary-relevance agreement at grade >=2;
- optional weighted Cohen's kappa when exactly two reviewers have a sufficiently large common set.

These diagnostics describe annotation reliability. They are not candidate quality metrics and must not be used as a post-hoc winner tie-breaker.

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
- number not computable;
- candidate value;
- pairwise deltas;
- uncertainty method if used.

## Winner-Rule Boundary

This file defines metrics.

It does not decide how much quality gain is required to justify additional model/runtime cost.

That is reserved for `B13_WINNER_DECISION_RULES.md`, which must be frozen before final comparative interpretation.
