# SigLIP Three-Way Benchmark Report

**Report state:** `TEMPLATE` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Benchmark execution authorization:** not implied by this template.

**Repair revision:** r8 documentation-repair candidate (R5 docs-stream repair; BQ register run-20261020-root-d-gate1-prep-repair)
**Repair overlay:** R5 DECISION_MATRIX docs-stream repair set (annotation-quality, disjointness/duplicate-control, MDE and sensitivity reporting); pack state `REPAIRED_PROPOSED`, still `NOT_AUTHORIZED_FOR_EXECUTION`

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
- adequacy verdict and actuals against `B01` A1–A10: A1 duration floor/target and `duration_feasibility`; A2 reduction declaration; A3 source count; A4 samples per source (minimum and distribution); A5 maximum single-source share; A6 total sample count; A7 query count; A8 unique analysis-cluster count; A9 per-stratum/balance actuals (TR/EN, category, D3, Q9+Q10 share, tier share, language share); A10 balance attestation;
- `estimand_plan` (`THREE_ARM_FULL` default, or pre-declared `REDUCED_TWO_ARM`);
- primary `N_common_*` denominators: `N_common_success5_queries`, `N_common_success1_queries`, `N_common_ndcg_queries`, `N_common_turkish_success5_queries`, `N_common_complete_case_queries`, `N_D3`, and the per-pair values;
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
- identity digests: `corpus_manifest_digest`, `sample_plan_digest`, `sample_plan_artifact_digest`, `query_set_digest`, `judgment_set_digest`, `judgment_join_digest`, `sample_identity_table_digest`, `frame_extraction_manifest_digest`;
- `digest_algorithm` and `canonicalization_version` (PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence — `DG1` proposes `sha256` + `vip-c14n-v1`);
- actual Success@5 practical-equivalence band derived before execution;
- actual Success@1 secondary practical-equivalence band derived before execution;
- frozen nDCG@10/secondary equivalence bands;
- actual Turkish Success@5 guardrail band derived before execution.

A4 (samples per source), A5 (maximum source share), A6 (total sample count), and A9 (stratum/balance minima) are PROVISIONAL_DESIGN; OWNER_DECISION_PENDING; frozen at the B16 pre-execution freeze after real corpus/model evidence. Report actuals against them without presenting the proposed thresholds as measured evidence.

### 3.1 Annotation Quality and Staffing

Record from the completed B16 receipt:

- `min_independent_reviewers` and the actual annotator count;
- `annotation_staffing_receipt_digest` and a summary of qualification/calibration, TR+EN language competence, dance-domain familiarity, independence attestation, and conflict-of-interest declarations;
- `annotation_quality_status` (`GATE_PASSED` / `ANNOTATION_QUALITY_BLOCKED`);
- `iaa_metric` (Krippendorff alpha, ordinal), `iaa_acceptance_floor`, and observed alpha overall / TR / EN;
- `adjudicated_dispute_share` (= 1.00 required) and `adjudicated_pooled_item_share` against `adjudicated_share_floor`;
- matched-pair count and `pair_consistency_min_observed` against `pair_consistency_floor`;
- `query_set_translation_attestation_digest` and how many pairs are `ATTESTED` / `NOT_ATTESTED`.

If `annotation_quality_status` is `ANNOTATION_QUALITY_BLOCKED`, the report must not present any winner metric; state the blocking resolution instead.

## 4. Corpus Coverage

Summarize:

- performance structure;
- dance/performance categories;
- framing;
- stage density;
- lighting;
- duration/sample contribution;
- known imbalance;
- held-out pool size and `held_out_source_disjointness` (`COMPUTED_DISJOINT` required; report `heldout_visible_source_intersection_count`);
- computed duplicate control: `duplicate_detection_algorithm`, `duplicate_detection_thresholds`, `duplicate_group_count`, `duplicate_media_fraction`, and `near_duplicate_control_status` (`COMPUTED_PASS` required; a self-declared status is invalid).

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
| Matched pairs with `ATTESTED` translation equivalence | |
| Analysis clusters | |
| EXHAUSTIVE | |
| POOLED | |
| TARGET_SET | |

## 6. Headline Retrieval Quality

Primary nDCG@10 estimator: `PROVISIONAL_DESIGN`; `OWNER_DECISION_PENDING`; frozen at the B16 pre-execution freeze after real corpus/model evidence (single-estimator `J_q_v1` over all frozen queries is the design recommendation; per-mode weighted means is the alternative — see `B07` §Primary nDCG Estimator). Do not report a primary nDCG value without naming the estimator actually frozen in `B16`.

| Metric | V1 Base | V2 Base | V2 So400m | Not computable |
|---|---:|---:|---:|---:|
| Success@1 | | | | |
| Success@5 | | | | |
| Success@10 | | | | |
| nDCG@10 primary (estimator: OWNER_DECISION_PENDING) | | | | |
| Recall@5 eligible subset | | | | |
| Recall@10 eligible subset | | | | |
| Irrelevant@5 | | | | |
| Irrelevant@10 | | | | |
| Top-5 editorial usefulness mean | | | | |

For every Recall value, state eligible query count. Report not-computable counts per metric, not only a total.

Report `mde_success5`, `mde_method`, `mde_alpha`, and `mde_power` alongside the Success@5 band. Differences smaller than `mde_success5` are `INDETERMINATE_PRECISION`, not evidence of a real difference. State explicitly that the practical-equivalence band is a governance threshold, **not** a statistical significance test.

### 6.1 nDCG by judgment-universe mode (diagnostic)

| Mode | V1 Base | V2 Base | V2 So400m | Not computable |
|---|---:|---:|---:|---:|
| EXHAUSTIVE | | | | |
| TARGET_SET | | | | |
| POOLED | | | | |
| MIXED | | | | |

### 6.2 Judgment-universe mode histogram

| Mode | Query count |
|---|---:|
| EXHAUSTIVE | |
| TARGET_SET | |
| POOLED | |
| MIXED | |
| **Total** | |

The mode histogram must sum to the frozen query count. By-mode values and the histogram are descriptive and do not change the primary value under `J_q_v1`.

`Recall@5/10` and `Irrelevant@5/10` are secondary/diagnostic and do not select a winner.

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

Report the frozen annotation-quality gate from §3.1 first:

- Krippendorff alpha (ordinal) over pre-adjudication grades, overall and per language, against `iaa_acceptance_floor`;
- weighted kappa with reviewer count / common-item count;
- exact graded agreement, mean absolute relevance-grade difference, exact binary-relevance agreement;
- `adjudicated_dispute_share` and `adjudicated_pooled_item_share` against `adjudicated_share_floor`;
- matched-pair `pair_binary_agreement` and graded mean absolute difference against `pair_consistency_floor`;
- `annotation_quality_status`.

If the gate failed, state `ANNOTATION_QUALITY_BLOCKED` and that no metric or winner is computable from this annotation set.

Summarize:

- top-5 usefulness distribution;
- top-5 usefulness median;
- proportion of top-5 hits with usefulness >=2;
- common reasons for semantically relevant but editorially weak results;
- blinded reviewer limitations and adjudicator blinding.

## 11. Performance / Resource Results

| Measure | V1 Base | V2 Base | V2 So400m |
|---|---:|---:|---:|
| Index-build median | | | |
| Index-build min / max | | | |
| Index-build repetitions | | | |
| Rows/sec | | | |
| Index seconds per source second | | | |
| Model-load median | | | |
| Model-load min / max | | | |
| Model-load repetitions | | | |
| Warm query median | | | |
| Warm query p90 / min / max | | | |
| Warm-query timed repetitions per query | | | |
| Cold query median | | | |
| Cold query min / max | | | |
| RSS before model load | | | |
| RSS after model load | | | |
| Peak process RSS | | | |
| Model storage | | | |
| Metadata storage bytes | | | |
| Thumbnail cache bytes | | | |
| Raw vector storage | | | |
| Total index storage | | | |

State actual repetition counts.

### 11.1 Measurement Envelope and Repetitions

Record for every performance table:

- `envelope_status` and any `ENVELOPE_MISMATCH` (`B08` §Equal-Envelope Gate);
- `index_build_repetitions`, `model_load_repetitions`, `timed_repetitions_per_query`, `cold_query_ids`, `latency_probe_query_ids`, `warmup_count`;
- `candidate_order_schedule` and `cooldown_policy`;
- `memory_measurement_method` and `storage_measurement_method`;
- `determinism_rerun_count`.

If a cost comparison is `NOT_COMPUTABLE` because of an envelope mismatch, say so in the table notes; do not present it as a measured cost difference.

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

### 12.1 Leave-One-Query Sensitivity

Record the mandatory B13 Step 11 sensitivity checks:

- `leave_one_query_sensitivity_trigger` (`SENSITIVITY_TRIGGER_FIRED` / `SENSITIVITY_TRIGGER_NOT_FIRED` / `SENSITIVITY_NOT_RUN`);
- `sensitivity_units[]` — the units tested: every single `query_id` removal and every single `pseudonymous_source_id` removal (the trigger scope), plus the diagnostic category, language-slice and pooled-vs-exhaustive splits;
- `sensitivity_flip_count` and `sensitivity_flip_units[]` — the query/source removals that changed the final outcome.

Trigger scope follows B13 Step 11 exactly: only a single-query or single-source removal can fire `SENSITIVITY_TRIGGER_FIRED`, and any such flip makes the final outcome `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`. Category, language-slice and pooled-vs-exhaustive sensitivity are reported diagnostics; they do not by themselves change the outcome. `SENSITIVITY_NOT_RUN` is valid only when the outcome is already `INCONCLUSIVE_*`. State that reduced denominators used by the sensitivity checks were never written into the receipt.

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
6. final outcome;
7. `ENVELOPE_MISMATCH` handling under the single B13 Step 10 rule (cost comparison voided only; not by itself inconclusive; any non-cost selection justification recorded);
8. `leave_one_query_sensitivity_trigger` and whether any single query/source flip forced `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`;
9. `guardrail_state = NOT_APPLICABLE_UNATTESTED` pairs, if any, and confirmation that they were excluded from cross-language guardrail use.

Do not invent a new tie-breaker here. If the outcome depends on a comparison voided by `ENVELOPE_MISMATCH`, the outcome is `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`.

## 15. Decision

Choose one:

- `SELECT_V1_BASE`
- `SELECT_V2_BASE`
- `SELECT_V2_SO400M`
- `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED`

Explain which predeclared rule produced the decision.

## 15.1 Provisional Operating Envelope

The decision record includes a provisional operating envelope. Every field below must be present; if a field is unmeasurable, record `null` plus a reason — never omit the field. Scope is `BENCHMARK_CORPUS_ONLY`.

| Field | Value | Measurement source |
|---|---|---|
| `envelope_version` | | |
| `selected_candidate` | | |
| `model_id` | | |
| `frozen_revision` | | |
| `weights_sha256` | | |
| `processor_digest` | | |
| `image_preprocessing_digest` | | |
| `text_preprocessing_contract` | | |
| `embedding_dimension` | | |
| `dtype` | | |
| `normalization` | | |
| `semantic_space_id` | | |
| `frame_extraction_id` | | |
| `frame_extraction_manifest_digest` | | |
| `sampling_policy_id` | | |
| `runtime_receipt_digest` | | |
| `index_generation_id` | | |
| `index_row_count` | | |
| `raw_vector_storage_bytes` | | |
| `total_index_storage_bytes` | | |
| `index_build_wall_seconds_median` | | |
| `model_load_seconds_median` | | |
| `warm_query_ms_median` | | |
| `warm_query_ms_p90` | | |
| `cold_query_ms_median` | | |
| `peak_process_rss_bytes` | | |
| `scope` | `BENCHMARK_CORPUS_ONLY` | fixed |
| `not_authorized[]` | | |
| `envelope_digest` | | |

The envelope is a benchmark-scope record only; it is not a production configuration or deployment authorization.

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
- `judgment_set_digest`;
- `sample_identity_table_digest`;
- `frame_extraction_manifest_digest`;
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
