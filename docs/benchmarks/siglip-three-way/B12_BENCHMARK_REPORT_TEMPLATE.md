# SigLIP Three-Way Benchmark Report

**Report state:** `TEMPLATE`  
**Benchmark execution authorization:** not implied by this template.

## 1. Executive Decision

**Benchmark ID:**  
**Protocol version:**  
**Corpus version:**  
**Query-set version:**  
**Decision date:**  

**Decision status:** `PENDING / SELECT_V1_BASE / SELECT_V2_BASE / SELECT_V2_SO400M / INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`

**Selected representation:**  
**Primary reason:**  
**Important tradeoff:**  

## 2. Candidate Identities

| Candidate | Code SHA | Model revision | Weights digest | Semantic space | Runtime receipt |
|---|---|---|---|---|---|
| VIP V1 Base | | | | | |
| VIP V2 Base | | | | | |
| VIP V2 So400m | | | | | |

## 3. Frozen Comparison Envelope

Record:

- corpus manifest digest;
- source count;
- total source duration;
- sample-plan digest;
- frozen sample count;
- query-set digest;
- query count;
- benchmark-execution protocol version and digest;
- relevance-protocol digest;
- metrics-protocol digest;
- performance-protocol digest;
- winner-rules version and digest;
- result-schema version and digest;
- run-manifest template version and digest;
- completed B16 pre-execution freeze receipt reference;
- actual Success@5 practical-equivalence band derived before execution;
- actual Success@1 secondary practical-equivalence band derived before execution;
- frozen nDCG@10/secondary equivalence bands;
- actual Turkish Success@5 guardrail band derived before execution.

## 4. Corpus Coverage

Summarize:

- performance structure;
- dance/performance categories;
- framing;
- stage density;
- lighting;
- duration/sample contribution;
- known imbalance.

State limitations explicitly.

## 5. Query Coverage

| Slice | Count |
|---|---:|
| Turkish | |
| English | |
| D1 | |
| D2 | |
| D3 | |
| Matched TR/EN pairs | |
| Analysis clusters | |
| EXHAUSTIVE | |
| POOLED | |
| TARGET_SET | |

## 6. Headline Retrieval Quality

| Metric | V1 Base | V2 Base | V2 So400m |
|---|---:|---:|---:|
| Success@1 | | | |
| Success@5 | | | |
| Success@10 | | | |
| nDCG@10 / pooled_nDCG@10 | | | |
| nDCG mode | | | |
| Recall@5 eligible subset | | | |
| Recall@10 eligible subset | | | |
| Irrelevant@5 | | | |
| Irrelevant@10 | | | |
| Top-5 editorial usefulness mean | | | |

For every Recall value, state eligible query count.

## 7. Pairwise Effects

### V1 Base vs V2 Base

- Success@5 delta:
- nDCG@10 delta:
- Success@1 delta:
- editorial-usefulness delta:
- paired cluster-bootstrap intervals:
- win/tie/loss:
- practical-equivalence assessment:

### V1 Base vs V2 So400m

Same fields.

### V2 Base vs V2 So400m

Same fields.

## 8. Turkish / English Results

Report each language separately.

For matched concept pairs include:

- TR metric;
- EN metric;
- within-candidate TR–EN delta;
- whether candidate ordering changes by language.

## 9. Difficulty and Domain Slices

Report D1/D2/D3 and major query categories.

Treat small slices as diagnostic rather than standalone winner evidence unless winner rules explicitly permit otherwise.

## 10. Annotation Reliability and Editorial Usefulness

Before adjudication, report where available:

- exact graded reviewer agreement;
- mean absolute relevance-grade difference;
- exact binary-relevance agreement;
- optional weighted kappa with reviewer count/common-item count.

Then summarize editorial usefulness:


Summarize:

- top-5 usefulness distribution;
- proportion usefulness >=2;
- common reasons for semantically relevant but editorially weak results;
- blinded reviewer limitations.

## 11. Performance / Resource Results

| Measure | V1 Base | V2 Base | V2 So400m |
|---|---:|---:|---:|
| Index-build median | | | |
| Rows/sec | | | |
| Model-load median | | | |
| Warm query median | | | |
| Warm query p95 | | | |
| Cold query median | | | |
| Peak process RSS | | | |
| Model storage | | | |
| Raw vector storage | | | |
| Total index storage | | | |

State actual repetition counts.

## 12. Stability and Failures

For each candidate:

- failed builds;
- failed queries;
- non-finite vectors;
- MPS/runtime issues;
- retries;
- nondeterminism;
- incomplete result lists.

Do not omit failed attempts from the narrative.

## 13. Bias / Failure Audit

Reference completed:

`B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md`

Summarize unresolved concerns.

## 14. Winner-Rule Application

Apply `B13_WINNER_DECISION_RULES.md` mechanically.

Record:

1. eligibility gate result;
2. primary-quality comparison;
3. practical-equivalence result;
4. operational-cost comparison;
5. secondary/diagnostic evidence;
6. final outcome.

Do not invent a new tie-breaker here.

## 15. Decision

Choose one:

- `SELECT_V1_BASE`
- `SELECT_V2_BASE`
- `SELECT_V2_SO400M`
- `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`

Explain which predeclared rule produced the decision.

## 16. What This Decision Does Not Authorize

A selected model does not automatically authorize:

- full ~400-hour indexing;
- destructive old-index cleanup;
- production promotion;
- protected-media execution beyond the benchmark scope;
- editing/export.

Those remain separate decisions/authorizations.

## 17. Limitations

Include:

- purposive corpus limitations;
- query-set limitations;
- annotation limitations;
- hardware/runtime limitations;
- missing or non-computable metrics;
- scale extrapolation limits.

## 18. Reproducibility References

List:

- completed B16 pre-execution freeze receipt;
- frozen B17-compatible sample-plan artifact;
- candidate run manifests;
- raw results;
- relevance judgments;
- metric outputs;
- audit checklist;
- code/model/runtime identities.

## 19. Evidence Classification

Clearly distinguish:

- local measured performance;
- benchmark-matched retrieval outcomes;
- human observations/judgments;
- editorial inference;
- external/paper evidence.
