# Winner Decision Rules

**Information state:** `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION`

**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)

## Purpose

Predeclare how the project will convert benchmark evidence into a representation decision without moving the goalposts after seeing the result.

These rules prioritize retrieval quality first, then operational cost when quality is practically equivalent.

## Outcomes

Exactly one final benchmark outcome is recorded:

- `SELECT_V1_BASE`
- `SELECT_V2_BASE`
- `SELECT_V2_SO400M`
- `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`

## Step 0 — Denominator and Estimand Freeze

No rule below is applied until the denominator and estimand are frozen in `B16` before execution. Nothing in this step may be re-derived after results are seen.

### Estimand plan

- Default: `estimand_plan = THREE_ARM_FULL`.
- If any of the three arms is ineligible, missing, or otherwise unable to produce a full frozen-denominator result, the outcome is `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`; a two-arm comparison is not silently substituted.
- `estimand_plan = REDUCED_TWO_ARM` is permitted only if pre-declared in the `B16` receipt before execution (B16 J11).

### Common denominators

`N_common_*` are functions of the frozen inputs only (frozen query set, sample plan, Top-20 pool depth, eligibility rules) and are computed and frozen in `B16`:

- `N_common_success5_queries`, `N_common_success1_queries`, `N_common_turkish_success5_queries`, `N_common_ndcg_queries`, `N_common_complete_case_queries`, `N_D3`, and the corresponding per-pair values.

Every practical-equivalence/guardrail band in Steps 3 and 9 is computed from these frozen counts and frozen in the `B16` receipt. If an eligible denominator is zero, that comparison is `NOT_COMPUTABLE`; no post-run substitution is allowed.

### Coverage floor

Arm coverage below `0.95` forces `QUALITY_CONFLICTED` (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence — BQ-05/E2).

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
2. **nDCG@10** (primary estimator: `PROVISIONAL_DESIGN`; `OWNER_DECISION_PENDING`; frozen at the B16 pre-execution freeze after real corpus/model evidence — single-estimator `J_q_v1` over all frozen queries is the design recommendation, per-mode weighted means the alternative; see `B07` §Primary nDCG Estimator; BQ-11/M1). The `pooled_nDCG@10` label remains the descriptive label for pooled-universe queries when that option is declared.

The primary hierarchy is exactly `{Success@5, nDCG@10}`; no weighted composite is created.

Success@1, Success@10, `Recall@5/10` (eligible subset, reported with eligible query counts), irrelevant-result burden (`Irrelevant@5/10`), editorial usefulness, language slices, and D3/fine-grained performance are secondary/diagnostic unless a later benchmark version changes the hierarchy before results are inspected.

## Step 3 — Practical-Equivalence Bands

Because Success@K is discrete, a fixed band smaller than one query can create false precision when the frozen query set is small.

Before execution, B16 must calculate and freeze the actual bands from the common evaluable query counts.

For a pairwise candidate comparison:

```text
success5_band = max(0.03, 1 / N_common_success5_queries)
ndcg10_band = 0.03
success1_band = max(0.03, 1 / N_common_success1_queries)
turkish_success5_guardrail_band = max(0.05, 1 / N_common_turkish_success5_queries)
```

If an eligible denominator is zero, the corresponding comparison is not computable and cannot be rescued by substituting another denominator after outputs are seen.

Secondary metric guidance:

- top-5 editorial usefulness mean on 0–3 scale: ±0.15;
- Irrelevant@10: ±0.03;
- `Recall@5/10` (eligible query counts reported) and `Irrelevant@5` (fixed-denominator share of grade-0 results in the top 5) are reported as secondary/diagnostic metrics; no practical-equivalence band is fixed for them in this version and they never select a winner (`B07` §Recall@K; §Irrelevant-Result Burden).

These are project governance thresholds, not universal scientific constants.

They prevent sub-query-resolution numerical differences from selecting a materially more expensive model.

## Step 4 — Pairwise Quality Classification

For candidate A versus B, compute the applicable frozen bands above.

### `QUALITY_SUPERIOR_A`

Assign when:

- A improves at least one primary metric by more than that metric's practical-equivalence band;
- A is not worse than B by more than the applicable band on the other primary metric.

### `QUALITY_EQUIVALENT`

Assign when both primary deltas remain within their applicable frozen bands.

### `QUALITY_CONFLICTED`

Assign when each candidate is better beyond the applicable band on a different primary metric, or one primary result is not computable in a way that prevents a fair comparison.

### `QUALITY_SUPERIOR_B`

Symmetric to A.

Paired **cluster-bootstrap** intervals are reported as uncertainty/stability evidence but do not replace the predeclared practical-equivalence rule.

## Step 5 — V2 Base Versus V1 Base

Select **V2 Base over V1 Base** when:

- V2 Base is `QUALITY_SUPERIOR`; and
- no Critical operational/stability regression exists.

If quality is practically equivalent:

1. compare ongoing operational cost using index-build median, warm-query median, peak process RSS, and total index storage;
2. classify V2 Base as having a **clear operational advantage** only if it improves at least two of those four measures by >=20% relative to V1 while worsening none of the four by >20% and introducing no material stability regression;
3. if V2 Base has that clear operational advantage, select **V2 Base**;
4. otherwise prefer **V1 Base**, because a numerically equivalent representation should not replace the established baseline without a material ongoing operational benefit.

Cost comparison requires `ENVELOPE_EQUAL` for the pair (`B08` §Equal-Envelope Gate). On `ENVELOPE_MISMATCH` the cost is `NOT_COMPUTABLE`; the quality comparison may proceed, but no operational advantage is claimed.

The 20% rule is a project governance threshold, not a universal performance standard.

If quality is conflicted:

- use secondary evidence only if it is directionally coherent:
  - no material Success@1 degradation: `Success@1 delta >= -success1_band`;
  - no material editorial-usefulness degradation: top-5 editorial-usefulness mean delta >= -0.15;
  - no severe Turkish-language regression: Turkish Success@5 delta >= -`turkish_success5_guardrail_band` (Step 9);
  - no severe D3/fine-grained regression: D3 delta >= -max(0.05, 1/N_D3) (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence — B1);
  - no major stability problem: no Critical operational event and zero failed index builds (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence — B1).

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

Cost classification requires `ENVELOPE_EQUAL` for the pair (`B08` §Equal-Envelope Gate). On `ENVELOPE_MISMATCH` the cost is `NOT_COMPUTABLE`; the quality comparison may proceed, but no cost tier is applied.

### Cost tier C1 — <=1.5×

Normal quality-superiority rule is sufficient.

### Cost tier C2 — >1.5× and <=3×

So400m must also show at least one of:

- Success@5 improvement >= `max(0.05, success5_band)`; or
- nDCG@10 improvement >=0.05;

with no primary metric worse beyond its applicable practical-equivalence band.

### Cost tier C3 — >3×

So400m must show at least one of:

- Success@5 improvement >= `max(0.10, success5_band)`; or
- nDCG@10 improvement >=0.10;

and must not materially degrade:

- the other primary metric;
- Turkish-language headline behavior;
- D3/fine-grained diagnostic behavior.

Otherwise select V2 Base.

If memory cannot be measured reliably, use index-build ratio plus model-storage ratio and state the limitation.

## Step 7 — V2 So400m Versus V1 Base and Final Candidate Matrix

The direct So400m-versus-V1 comparison is required; So400m is allowed to justify moving beyond V1 even when V2 Base alone does not.

Apply this matrix before guardrails/sensitivity review:

### Case A — Neither V2 candidate is quality-superior to V1

Select **V1 Base** unless one comparison is `QUALITY_CONFLICTED`, in which case return inconclusive rather than forcing V1.

### Case B — V2 Base is quality-superior to V1; So400m is not

Select **V2 Base**, subject to stability/language/sensitivity guardrails.

### Case C — So400m is quality-superior to V1; V2 Base is not

So400m may be selected only if:

- it is operationally eligible;
- its comparison with V2 Base meets the applicable C1/C2/C3 cost-tier requirement from Step 6; and
- it passes stability/language/sensitivity guardrails.

Otherwise:

- if V2 Base is practically equivalent to V1, select **V1 Base**;
- if the evidence is conflicted, return inconclusive.

### Case D — Both V2 Base and So400m are quality-superior to V1

Choose between V2 Base and So400m using Step 6 cost-tier rules.

### Case E — Any required pairwise comparison is materially conflicted or not fairly computable

Return `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` unless the predeclared secondary/guardrail evidence resolves the exact conflict without inventing a new rule.

This matrix prevents a weak V2 Base result from blocking a genuinely strong So400m result while still requiring So400m to justify its additional cost.

Each Case above is evaluated only after `ENVELOPE_EQUAL` for the pairs it consumes. An `ENVELOPE_MISMATCH` voids only the operational-cost comparison and any cost-tier requirement; the quality comparison may still select a candidate when a non-cost rule independently does so.

## Step 8 — Stability Veto

A candidate cannot be selected if it has an unresolved Critical reliability issue such as:

- reproducible index corruption;
- semantic-space contamination;
- systematic query failure;
- inability to run under the approved local trust boundary;
- repeated out-of-memory failure on the target machine.

A High but non-critical operational cost does not automatically veto a candidate; it is handled by cost tiers.

## Step 9 — Language Guardrail

If the selected candidate would reduce Turkish Success@5 by more than the frozen `turkish_success5_guardrail_band = max(0.05, 1/N_common_turkish_success5_queries)` relative to the alternative while overall primary metrics otherwise favor it, classify the decision as `QUALITY_CONFLICTED` and require explicit review.

This reflects the project's bilingual retrieval requirement.

Do not hide a severe Turkish regression inside an overall average.

## Step 10 — Inconclusive Conditions

Return `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` if:

- primary metrics conflict and secondary evidence is not coherent;
- candidate eligibility is compromised;
- benchmark audit identifies material bias;
- corpus/query coverage is too weak to support the intended decision;
- relevance judgments cannot be stabilized;
- `ENVELOPE_MISMATCH` voids the operational-cost comparison for the affected pair (the quality comparison may proceed; `B08` §Equal-Envelope Gate);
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

## Outcome Record

The final outcome record is:

```text
{outcome, operating_envelope}
```

- `outcome` is exactly one of the four outcomes above.
- `operating_envelope` is the provisional operating envelope object (`BQ-04/O1`; `B12` §15.1) with fields:
  `envelope_version`, `selected_candidate`, `model_id`, `frozen_revision`, `weights_sha256`, `processor_digest`, `image_preprocessing_digest`, `text_preprocessing_contract`, `embedding_dimension`, `dtype`, `normalization`, `semantic_space_id`, `frame_extraction_id`, `frame_extraction_manifest_digest`, `sampling_policy_id`, `runtime_receipt_digest`, `index_generation_id`, `index_row_count`, `raw_vector_storage_bytes`, `total_index_storage_bytes`, `index_build_wall_seconds_median`, `model_load_seconds_median`, `warm_query_ms_median`, `warm_query_ms_p90`, `cold_query_ms_median`, `peak_process_rss_bytes`, `scope: BENCHMARK_CORPUS_ONLY`, `not_authorized[]`, `envelope_digest`.
- Every unmeasurable envelope field is present as `null` with a reason; omitted fields make the decision record invalid.
- `scope` is `BENCHMARK_CORPUS_ONLY`.
- `not_authorized[]` lists the actions the decision does not authorize (`B12` §16).
- `envelope_digest` is computed over the canonical envelope object under the frozen digest contract.

## Important Interpretation

These thresholds are governance rules for this benchmark.

They are not claims that 0.03, 0.05, or 0.10 are universal clinically/scientifically meaningful effects.

The actual denominator-derived Success@5/Success@1/Turkish bands must be calculated and frozen in B16 **before** comparative outputs are inspected. If the project wishes to change the base thresholds or formulas, amend this document before that freeze and version the benchmark accordingly.
