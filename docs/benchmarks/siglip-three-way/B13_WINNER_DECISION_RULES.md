# Winner Decision Rules

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Predeclare how the project will convert benchmark evidence into a representation decision without moving the goalposts after seeing the result.

These rules prioritize retrieval quality first, then operational cost when quality is practically equivalent.

## Outcomes

Exactly one final benchmark outcome is recorded:

- `SELECT_V1_BASE`
- `SELECT_V2_BASE`
- `SELECT_V2_SO400M`
- `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`

## Step 1 — Eligibility Gate

A candidate is benchmark-decision eligible only if:

- candidate identity/provenance is complete;
- index/run is valid;
- required query results exist or failures are fully represented;
- no semantic-space contamination occurred;
- no unresolved Critical benchmark-audit finding exists;
- migration verification checklist permits benchmark use.

An ineligible candidate cannot win because its quality number looks favorable.

If fewer than two candidates are eligible, the benchmark is inconclusive.

## Step 2 — Primary Quality Metrics

Primary quality metrics are:

1. **Success@5**
2. **nDCG@10** or explicitly labeled `pooled_nDCG@10`

Success@1, Success@10, irrelevant-result burden, editorial usefulness, language slices, and D3/fine-grained performance are secondary/diagnostic unless a later benchmark version changes the hierarchy before results are inspected.

## Step 3 — Practical-Equivalence Bands

For pairwise decisions, differences inside these absolute bands are treated as practically equivalent:

- Success@5: **±0.03**
- nDCG@10: **±0.03**

These are project decision thresholds, not universal scientific constants.

They exist to prevent tiny numerical differences from selecting a materially more expensive model.

Secondary metric guidance:

- Success@1: ±0.03
- top-5 editorial usefulness mean on 0–3 scale: ±0.15
- Irrelevant@10: ±0.03

Secondary bands support tie analysis; they do not override a clear primary loss.

## Step 4 — Pairwise Quality Classification

For candidate A versus B:

### `QUALITY_SUPERIOR_A`

Assign when:

- A improves at least one primary metric by more than +0.03;
- A is not worse than B by more than -0.03 on the other primary metric.

### `QUALITY_EQUIVALENT`

Assign when both primary deltas are within ±0.03.

### `QUALITY_CONFLICTED`

Assign when each candidate is better by more than 0.03 on a different primary metric, or one primary result is not computable in a way that prevents a fair comparison.

### `QUALITY_SUPERIOR_B`

Symmetric to A.

Paired bootstrap intervals are reported as uncertainty evidence but do not replace the practical-equivalence rule.

## Step 5 — V2 Base Versus V1 Base

Select **V2 Base over V1 Base** when:

- V2 Base is `QUALITY_SUPERIOR`; and
- no Critical operational/stability regression exists.

If quality is practically equivalent:

- prefer **V1 Base** because it is the already-established reproducible baseline and avoids migration cost/complexity.

If quality is conflicted:

- use secondary evidence only if it is directionally coherent:
  - no material Success@1 degradation;
  - no material editorial-usefulness degradation;
  - no severe Turkish-language regression;
  - no severe D3/fine-grained regression;
  - no major stability problem.

If secondary evidence does not clearly resolve the conflict, outcome remains inconclusive for this pair.

## Step 6 — V2 So400m Versus V2 Base

So400m carries materially greater expected runtime/storage cost.

Therefore:

- if quality is `QUALITY_EQUIVALENT`, select **V2 Base**;
- if V2 Base is quality-superior, select **V2 Base**;
- So400m advances only when it is quality-superior under the primary rule and operationally eligible.

Then classify operational cost using the larger of:

- index-build median ratio;
- peak process-RSS ratio;

relative to V2 Base.

### Cost tier C1 — <=1.5×

Normal quality-superiority rule is sufficient.

### Cost tier C2 — >1.5× and <=3×

So400m must also show at least one of:

- Success@5 improvement >=0.05; or
- nDCG@10 improvement >=0.05;

with no primary metric worse beyond the -0.03 band.

### Cost tier C3 — >3×

So400m must show at least one of:

- Success@5 improvement >=0.10; or
- nDCG@10 improvement >=0.10;

and must not materially degrade:

- the other primary metric;
- Turkish-language headline behavior;
- D3/fine-grained diagnostic behavior.

Otherwise select V2 Base.

If memory cannot be measured reliably, use index-build ratio plus model-storage ratio and state the limitation.

## Step 7 — V2 So400m Versus V1 Base

This comparison is reported for completeness and sanity checking.

The final operational choice should still respect the staged logic:

1. establish whether moving beyond V1 is justified;
2. if V2 is justified, determine whether So400m adds enough over V2 Base.

A direct So400m win over V1 does not erase a failure to justify its extra cost over V2 Base.

## Step 8 — Stability Veto

A candidate cannot be selected if it has an unresolved Critical reliability issue such as:

- reproducible index corruption;
- semantic-space contamination;
- systematic query failure;
- inability to run under the approved local trust boundary;
- repeated out-of-memory failure on the target machine.

A High but non-critical operational cost does not automatically veto a candidate; it is handled by cost tiers.

## Step 9 — Language Guardrail

If the selected candidate would reduce Turkish Success@5 by more than **0.05 absolute** relative to the alternative while overall primary metrics otherwise favor it, classify the decision as `QUALITY_CONFLICTED` and require explicit review.

This reflects the project's bilingual retrieval requirement.

Do not hide a severe Turkish regression inside an overall average.

## Step 10 — Inconclusive Conditions

Return `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` if:

- primary metrics conflict and secondary evidence is not coherent;
- candidate eligibility is compromised;
- benchmark audit identifies material bias;
- corpus/query coverage is too weak to support the intended decision;
- relevance judgments cannot be stabilized;
- runtime conditions differ too much for cost comparison;
- result sensitivity to a single query/source changes the winner.

An inconclusive result is preferable to a forced winner.

## Step 11 — Sensitivity Checks

Before finalizing the winner, report whether the decision changes when:

- each source is removed one at a time;
- each query category is removed one at a time;
- Turkish and English are examined separately;
- pooled-only queries are separated from exhaustive/target-set queries.

These checks do not redefine the primary rule.

If the winner flips repeatedly under reasonable leave-one-group-out checks, mark the result unstable/inconclusive.

## Step 12 — Final Decision Logic

Preferred hierarchy:

```text
Eligibility
  -> primary quality
  -> practical equivalence
  -> operational cost
  -> language/stability guardrails
  -> sensitivity audit
  -> decision
```

Do not create a weighted composite score after results are known.

## Important Interpretation

These thresholds are governance rules for this benchmark.

They are not claims that 0.03, 0.05, or 0.10 are universal clinically/scientifically meaningful effects.

If the project wishes to use different practical thresholds, amend this document **before** comparative outputs are inspected and version the benchmark accordingly.
