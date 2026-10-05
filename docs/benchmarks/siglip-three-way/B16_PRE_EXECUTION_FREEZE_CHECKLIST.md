# Benchmark Pre-Execution Freeze Checklist

**Information state:** `TEMPLATE` + `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Provide one fail-closed gate immediately before the first three-way benchmark run.

This checklist converts the distributed corpus/query/relevance/metric/performance/winner protocols into one frozen preregistration receipt.

Completing this checklist does **not** authorize protected-media execution; the applicable current authorization must already exist.

## A. Candidate Eligibility

- [ ] **A01** V1 Base is independently reproducible and passed its post-migration/baseline verification requirements.
- [ ] **A02** V2 Base is independently reproducible and passed `27_POST_MIGRATION_VERIFICATION_CHECKLIST.md`.
- [ ] **A03** V2 So400m is independently reproducible and passed `27_POST_MIGRATION_VERIFICATION_CHECKLIST.md`.
- [ ] **A04** Exact code SHA, model revision, weights digest, processor/preprocessing identity, runtime receipt, and semantic-space ID exist for each arm.
- [ ] **A05** Each arm has an isolated index/generation root.

## B. Corpus and Sample Plan Freeze

- [ ] **B01** Corpus selection completed under `B01_CORPUS_SELECTION_AND_FREEZE_PROTOCOL.md`.
- [ ] **B02** Corpus manifest is frozen and its digest recorded.
- [ ] **B03** Exact source-native sample positions are materialized in a B17-compatible sample-plan artifact.
- [ ] **B04** Sample-plan artifact contains integer PTS and timebase for every frozen sample.
- [ ] **B05** Sample-plan digest is frozen.
- [ ] **B06** Same sample-plan identity will be used by all candidate arms.
- [ ] **B07** No protected local filesystem path is committed in the benchmark package.

## C. Query Freeze

- [ ] **C01** Query set is frozen before comparative outputs are inspected.
- [ ] **C02** Every row has a stable `query_id`.
- [ ] **C03** Every row has an `analysis_cluster_id`; matched Turkish/English concept pairs share a cluster.
- [ ] **C04** Language/category/difficulty/ground-truth mode are frozen.
- [ ] **C05** Query-set digest is frozen.
- [ ] **C06** No query wording was tuned to a candidate output.

## D. Relevance / Annotation Freeze

- [ ] **D01** Relevance scale 0–3 is frozen.
- [ ] **D02** Binary relevance threshold remains grade >=2.
- [ ] **D03** Blinding/deduplication/randomization procedure is frozen.
- [ ] **D04** Pool depth is frozen.
- [ ] **D05** Reviewer/adjudication workflow is frozen.
- [ ] **D06** Annotation randomization seed-generation procedure is frozen.
- [ ] **D07** Relevance protocol digest is frozen.

## E. Metrics and Statistical Freeze

- [ ] **E01** Success@1/5/10 definitions are frozen.
- [ ] **E02** Recall eligibility rules are frozen.
- [ ] **E03** nDCG@10 / pooled_nDCG@10 definitions are frozen.
- [ ] **E04** Primary macro query aggregation is frozen.
- [ ] **E05** Paired cluster-bootstrap unit is frozen: `analysis_cluster_id`.
- [ ] **E06** Bootstrap repetition count and seed policy are frozen.
- [ ] **E07** Metrics protocol digest is frozen.

## F. Winner-Rule Freeze

- [ ] **F01** B13 winner rules are frozen before comparative interpretation.
- [ ] **F02** Actual Success@5 practical-equivalence band is calculated from the frozen common query count.
- [ ] **F03** Actual Success@1 secondary practical-equivalence band is calculated from the frozen common query count.
- [ ] **F04** Actual Turkish Success@5 guardrail band is calculated from the frozen common Turkish query count.
- [ ] **F05** nDCG@10 practical-equivalence band is frozen.
- [ ] **F06** Editorial-usefulness and Irrelevant@10 secondary bands are frozen.
- [ ] **F07** So400m cost-tier thresholds are frozen.
- [ ] **F08** Winner-rules digest is frozen.

## G. Performance Protocol Freeze

- [ ] **G01** Hardware/runtime comparison envelope is frozen.
- [ ] **G02** Candidate order schedule is frozen.
- [ ] **G03** Index-build repetition/fallback rule is frozen.
- [ ] **G04** Warm/cold query probes and repetition counts are frozen.
- [ ] **G05** Memory/storage measurement methods are frozen.
- [ ] **G06** MPS environment/fallback variables are recorded.
- [ ] **G07** Performance-protocol digest is frozen.

## H. Schema / Reproducibility Freeze

- [ ] **H01** Benchmark execution protocol version and digest recorded.
- [ ] **H02** Result schema version and digest recorded.
- [ ] **H03** Run-manifest template version and digest recorded.
- [ ] **H04** Deterministic tie-breaker frozen.
- [ ] **H05** Benchmark code SHA frozen.
- [ ] **H06** Invalid-run rules frozen.
- [ ] **H07** All protocol/schema digests are copied into the run-manifest template instance.

## I. Authorization

- [ ] **I01** Current benchmark-media execution authorization is recorded.
- [ ] **I02** Current model-use/acquisition authority is recorded where applicable.
- [ ] **I03** Full-archive indexing remains unauthorized unless a separate explicit authority says otherwise.
- [ ] **I04** No Gate promotion is inferred from this checklist.

## Freeze Receipt

```text
benchmark_id:
freeze_date:
benchmark_code_sha:
benchmark_protocol_version:
benchmark_protocol_digest:
corpus_version:
corpus_manifest_digest:
sample_plan_digest:
query_set_version:
query_set_digest:
relevance_protocol_digest:
metrics_protocol_digest:
performance_protocol_digest:
winner_rules_digest:
result_schema_version:
result_schema_digest:
run_manifest_template_version:
run_manifest_template_digest:
common_success5_query_count:
success5_equivalence_band:
common_success1_query_count:
success1_equivalence_band:
ndcg10_equivalence_band:
editorial_usefulness_equivalence_band:
irrelevant10_equivalence_band:
common_turkish_query_count:
turkish_success5_guardrail_band:
pool_depth:
bootstrap_unit:
bootstrap_resamples:
candidate_ids:
benchmark_media_execution_authority:
blocking_items:
freeze_status:
```

## Decision

Choose exactly one:

- [ ] `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION`
- [ ] `BLOCKED_DO_NOT_RUN`

Any substantive change to a frozen field after this point creates a new benchmark version and requires affected candidate arms to be rerun consistently.
