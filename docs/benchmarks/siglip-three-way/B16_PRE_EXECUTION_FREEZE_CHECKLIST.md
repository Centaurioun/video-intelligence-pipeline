# Benchmark Pre-Execution Freeze Checklist

**Information state:** `TEMPLATE` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Repair revision:** r8 documentation-repair candidate (R5 docs-stream repair; BQ register run-20261020-root-d-gate1-prep-repair)
**Repair overlay:** R5 DECISION_MATRIX docs-stream repair set (M-01..M-05, S-01..S-05 consolidated freeze fields and provisional-decision table); pack state `REPAIRED_PROPOSED`, still `NOT_AUTHORIZED_FOR_EXECUTION`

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
- [ ] **B08** `include_in_all_arms` is true-only or backed by a complete exclusion ledger; no false row for a frozen sample.
- [ ] **B09** A single `sampling_policy_id` is frozen and identical across arms.
- [ ] **B10** `coverage_summary` strata counts equal B02 and the B01 balancing review is complete; known imbalances are frozen.

## C. Query Freeze

- [ ] **C01** Query set is frozen before comparative outputs are inspected.
- [ ] **C02** Every row has a stable `query_id`.
- [ ] **C03** Every row has an `analysis_cluster_id`; matched Turkish/English concept pairs share a cluster.
- [ ] **C04** Language/category/difficulty/ground-truth mode are frozen.
- [ ] **C05** Query-set digest is frozen.
- [ ] **C06** No query wording was tuned to a candidate output.
- [ ] **C07** Query counts by language/category/difficulty/matched-pair/cluster and per ground-truth mode are frozen and sum to `query_count`.
- [ ] **C08** Every query declares `ground_truth_mode` and the mode histogram is frozen.

## D. Relevance / Annotation Freeze

- [ ] **D01** Relevance scale 0–3 is frozen.
- [ ] **D02** Binary relevance threshold remains grade >=2.
- [ ] **D03** Blinding/deduplication/randomization procedure is frozen.
- [ ] **D04** Pool depth is frozen.
- [ ] **D05** Reviewer/adjudication workflow is frozen.
- [ ] **D06** Annotation randomization seed-generation procedure is frozen.
- [ ] **D07** Relevance protocol digest is frozen.
- [ ] **D08** Judgment field set and `relevance_grade_source` values are frozen.
- [ ] **D09** Judgment join spec is frozen (pool depth 20, unjudged rule, effective-judgment rule, `hit_id` alias).
- [ ] **D10** Annotation staffing receipt is frozen: the minimum independent reviewer count is met (`min_independent_reviewers` = 2 hard minimum), and every annotator's qualification/calibration status, TR+EN language competence, dance-domain familiarity, independence attestation, and conflict-of-interest declaration is recorded; `annotation_staffing_receipt_digest` frozen (M-02, M-03). Falling below the minimum forces `ANNOTATION_QUALITY_BLOCKED`.
- [ ] **D11** Annotation quality acceptance gate is frozen and passed: Krippendorff alpha (ordinal) over pre-adjudication 0–3 grades is >= `iaa_acceptance_floor` overall and per language; `adjudicated_dispute_share` = 1.00; `adjudicated_pooled_item_share` >= `adjudicated_share_floor`; `pair_binary_agreement` >= `pair_consistency_floor` for every matched TR/EN pair (M-01, M-02, M-04). A gate failure sets `annotation_quality_status = ANNOTATION_QUALITY_BLOCKED`, which blocks this checklist (`BLOCKED_DO_NOT_RUN`) and forbids any winner metric. A pair below `pair_consistency_floor` is this annotation-quality failure, recorded as `pair_consistency_status = PAIR_CONSISTENCY_WARNING`; that warning is the failure status, not an alternative outcome, and it is distinct from `NOT_APPLICABLE_UNATTESTED` (D12).
- [ ] **D12** Translation-equivalence attestation is frozen for every matched TR/EN pair (`translation_equivalence_status`, `translation_equivalence_attestation`, `pair_translation_notes`); a pair with missing or incomplete attestation or pair-consistency evidence is `NOT_APPLICABLE_UNATTESTED` and cannot support the B13 Step 9 guardrail or any cross-language claim, while measured agreement below `pair_consistency_floor` is instead the D11 annotation-quality failure (S-02).

## E. Metrics and Statistical Freeze

- [ ] **E01** Success@1/5/10 definitions are frozen.
- [ ] **E02** Recall eligibility rules are frozen.
- [ ] **E03** nDCG@10 / pooled_nDCG@10 definitions are frozen.
- [ ] **E04** Primary macro query aggregation is frozen.
- [ ] **E05** Paired cluster-bootstrap unit is frozen: `analysis_cluster_id`.
- [ ] **E06** Bootstrap repetition count and seed policy are frozen.
- [ ] **E07** Metrics protocol digest is frozen.
- [ ] **E08** The `J_q_v1` nDCG universe construction is frozen — `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (M1); frozen at B16 pre-execution freeze after real corpus/model evidence.
- [ ] **E09** Zero eligible denominator yields `NOT_COMPUTABLE`; the denominator is never re-derived after the freeze.
- [ ] **E10** The precision requirement is frozen and satisfied: `mde_success5` (minimum detectable paired Success@5 difference at the frozen query/cluster counts, with `mde_method`, `mde_alpha`, `mde_power`) is <= `success5_band`. Otherwise `UNDERPOWERED_FOR_BAND` blocks this checklist (`BLOCKED_DO_NOT_RUN`) (S-05). `mde_success5` and the MDE policy are `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (B1); frozen at B16 pre-execution freeze after real corpus evidence.

## F. Winner-Rule Freeze

- [ ] **F01** B13 winner rules are frozen before comparative interpretation.
- [ ] **F02** The Success@5 practical-equivalence band is derived per pairwise comparison (V1–V2B, V1–So400m, V2B–So400m) from the frozen common-evaluable counts, and all three denominators and bands are stored. The band formula is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (B1); frozen at B16 pre-execution freeze after real corpus/model evidence.
- [ ] **F03** Actual Success@1 secondary practical-equivalence band is calculated from the frozen common query count.
- [ ] **F04** Actual Turkish Success@5 guardrail band is calculated from the frozen common Turkish query count.
- [ ] **F05** nDCG@10 practical-equivalence band is frozen.
- [ ] **F06** Editorial-usefulness and Irrelevant@10 secondary bands are frozen.
- [ ] **F07** So400m cost-tier thresholds are frozen.
- [ ] **F08** Winner-rules digest is frozen.
- [ ] **F09** Cost tiers are frozen as C1 ≤1.5×, C2 >1.5–≤3×, C3 >3×, with numerators and sources recorded.
- [ ] **F10** `ENVELOPE_EQUAL` is evaluated for all three pairs and `envelope_mismatches` is empty, or cost non-comparability is pre-declared. Envelope strictness is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (V2); frozen at B16 pre-execution freeze after real corpus/model evidence.
- [ ] **F11** The provisional operating envelope object is frozen in the receipt with the B10 v3 vocabulary and every unmeasurable field present as `null` + reason.
- [ ] **F12** The single deterministic `ENVELOPE_MISMATCH` rule is frozen (B13 Step 10): it voids only the operational-cost comparison and cost-tier assignment, is not by itself an inconclusive outcome, and any selection made without the cost comparison requires a recorded non-cost justification. No second definition of the rule exists (S-03).
- [ ] **F13** The Success@5 and Success@1 practical-equivalence bands are frozen strictly wider than one query (`success5_band` and `success1_band` = max(0.05, 2/N) at the frozen counts); a Success@5 or Success@1 band <= one query is invalid and must not be frozen. The nDCG@10 band (`ndcg10_band` = 0.03) and the Turkish Success@5 guardrail band (`turkish_success5_guardrail_band` = max(0.05, 1/N)) keep exactly the floors B13 Step 3 defines and are not query-resolution bands (S-05, M-10).

## G. Performance Protocol Freeze

- [ ] **G01** Hardware/runtime comparison envelope is frozen.
- [ ] **G02** Candidate order schedule is frozen.
- [ ] **G03** Index-build repetition/fallback rule is frozen.
- [ ] **G04** Warm/cold query probes and repetition counts are frozen.
- [ ] **G05** Memory/storage measurement methods are frozen.
- [ ] **G06** MPS environment/fallback variables are recorded.
- [ ] **G07** Performance-protocol digest is frozen.
- [ ] **G08** `index_build_repetitions` and the index-build fallback choice are frozen. The fallback trigger is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (B2); frozen at B16 pre-execution freeze after real corpus/model evidence.
- [ ] **G09** `latency_probe_query_ids` (10), `warmup_count` (5), `timed_repetitions_per_query` (20), and `cold_query_ids` (5) are frozen and identical across arms.
- [ ] **G10** The rotating candidate order schedule, cooldown policy, and OS cache state claim are frozen.
- [ ] **G11** `model_load_repetitions` (5) plus the memory and storage measurement methods are frozen.
- [ ] **G12** Frame-extraction identity/digest and decoder identity are equal across arms.

## H. Schema / Reproducibility Freeze

- [ ] **H01** Benchmark execution protocol version and digest recorded.
- [ ] **H02** Result schema version and digest recorded.
- [ ] **H03** Run-manifest template version and digest recorded.
- [ ] **H04** Deterministic tie-breaker frozen.
- [ ] **H05** Benchmark code SHA frozen.
- [ ] **H06** Invalid-run rules frozen.
- [ ] **H07** All protocol/schema digests are copied into the run-manifest template instance.
- [ ] **H08** The frame-extraction contract is frozen and digested, including the `frame_pixel_digest` byte definition (PROVISIONAL_DESIGN + `OWNER_DECISION_PENDING`, N1) and the canonical resolution cap (PROVISIONAL_DESIGN + `OWNER_DECISION_PENDING`, NF1); both frozen at B16 pre-execution freeze after real corpus/model evidence.
- [ ] **H09** `sample_identity_table_digest` is frozen.
- [ ] **H10** Determinism rerun policy is frozen (rerun count and comparison key = ordered `hit_id` sequence).
- [ ] **H11** `sha256` + `vip-c14n-v1` + the digest domain table are frozen — `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (DG1); frozen at B16 pre-execution freeze after real corpus/model evidence.
- [ ] **H12** `run_manifest_template_version`/`digest` and the `B11_run-manifest.schema.json` reference are frozen.
- [ ] **H13** `judgment_set_digest` state is recorded as `DEFERRED_TO_PRE_METRICS_FREEZE`, then replaced with its computed value when the §K block completes.

## I. Authorization

- [ ] **I01** Current benchmark-media execution authorization is recorded.
- [ ] **I02** Current model-use/acquisition authority is recorded where applicable.
- [ ] **I03** Full-archive indexing remains unauthorized unless a separate explicit authority says otherwise.
- [ ] **I04** No Gate promotion is inferred from this checklist.

## J. Adequacy, Balance, Disjointness and Denominator Freeze

- [ ] **J01** Total frozen source duration >= 3600 s and duration_feasibility recorded against the 36000 s target.
- [ ] **J02** Frozen corpus contains >= 10 source videos.
- [ ] **J03** Every frozen source contributes >= 8 frozen samples; per-source counts recorded.
- [ ] **J04** No single source contributes > 25% of frozen samples; actual maximum share recorded.
- [ ] **J05** Frozen query set contains >= 20 queries and >= 10 unique analysis_cluster_id values.
- [ ] **J06** Language/category/difficulty/pair-status/ground-truth-mode counts satisfy the B03 adequacy minima; every absent stratum declared NOT_PRESENT.
- [ ] **J07** Query-balance maxima satisfied (category <=25%, Q9+Q10 <=30%, tier <=60%, language 40-60%).
- [ ] **J08** Held-out pool >= 20% of frozen samples and >= 2 sources reserved and unopened before freeze.
- [ ] **J09** prior_use_registry_digest and heldout_pool_digest recorded; frozen/prior overlap set empty; duplicate groups do not straddle the held-out boundary.
- [ ] **J10** estimand_plan, N_common_* denominators and every B13 band computed from frozen counts and frozen in the receipt.
- [ ] **J11** Third-arm-ineligibility rule recorded (THREE_ARM_FULL => inconclusive; REDUCED_TWO_ARM only if pre-declared here).
- [ ] **J12** adequacy_verdict is ADEQUATE and every section J predicate passes; otherwise BLOCKED_DO_NOT_RUN.
- [ ] **J13** The held-out pool is source-disjoint from the visible corpus: `heldout_source_ids ∩ visible_source_ids` is empty, `heldout_visible_source_intersection_count` = 0, no duplicate group straddles the boundary, and `held_out_source_disjointness` = `COMPUTED_DISJOINT`. `COMPUTED_OVERLAP` is BLOCKED_DO_NOT_RUN and forbids "unseen"/"held-out-source" language (S-01).
- [ ] **J14** Near-duplicate control is computed, not self-declared: B02 `duplicate_group` values are computed by the frozen algorithm/thresholds, and `near_duplicate_control_status` = `COMPUTED_PASS` with `duplicate_detection_algorithm`, `duplicate_detection_thresholds`, `duplicate_group_count`, and `duplicate_media_fraction` recorded; `DUPLICATE_CONTROL_UNDETERMINED` sources are excluded or the run is blocked (M-05).

Provisional values embedded verbatim in §J: the >= 8 samples per source threshold (J03, A4) and the stratum minima/maxima in J06/J07 (A9) are `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; frozen at B16 pre-execution freeze after real corpus/model evidence. `heldout_sample_count`, `heldout_source_count`, `heldout_pool_digest`, `held_out_source_disjointness`, `heldout_visible_source_intersection_count`, and the computed duplicate-control fields (`duplicate_detection_algorithm`, `duplicate_detection_thresholds`, `duplicate_group_count`, `duplicate_media_fraction`, `near_duplicate_control_status`) are recorded in the receipt. `prior_use_registry_digest` is likewise recorded.

## K. Deferred Post-Annotation Freeze

- [ ] **K01** The judgment projection is frozen and `judgment_set_digest` is computed and copied into B11 and B10.
- [ ] **K02** The adjudicated final grade is used for every judged hit with `relevance_grade_source` set.
- [ ] **K03** Reviewer-agreement diagnostics are recorded before adjudication.
- [ ] **K04** Sensitive-result recording: `leave_one_query_sensitivity_trigger`, `sensitivity_units`, `sensitivity_flip_count`, and `sensitivity_flip_units` are filled from the executed B13 Step 11 checks before any winner is reported. `SENSITIVITY_NOT_RUN` is valid only when the final outcome is `INCONCLUSIVE_*`; it is invalid with `SELECT_*` (S-04).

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
sample_plan_artifact_digest:
query_set_version:
query_set_digest:
judgment_set_digest_state:
judgment_set_digest:
judgment_join_digest:
sampling_policy_id:
sampling_policy_digest:
selected_stream_policy_digest:
sample_identity_table_digest:
frame_extraction_manifest_digest:
digest_algorithm:
canonicalization_version:
relevance_protocol_digest:
min_independent_reviewers:
annotation_staffing_receipt_digest:
annotation_quality_status:
iaa_metric:
iaa_acceptance_floor:
iaa_observed_overall:
iaa_observed_tr:
iaa_observed_en:
adjudicated_share_floor:
adjudicated_pooled_item_share:
pair_consistency_floor:
pair_consistency_min_observed:
query_set_translation_attestation_digest:
metrics_protocol_digest:
performance_protocol_digest:
winner_rules_digest:
result_schema_version:
result_schema_digest:
run_manifest_template_version:
run_manifest_template_digest:
run_manifest_schema_reference:
run_manifest_schema_field_set_digest:
adequacy_verdict:
duration_feasibility:
source_count:
total_frozen_duration_s:
sample_count:
max_single_source_share:
query_count:
analysis_cluster_count:
query_mode_histogram:
coverage_summary_digest:
balance_review_status:
heldout_sample_count:
heldout_source_count:
prior_use_registry_digest:
heldout_pool_digest:
held_out_source_disjointness:
heldout_visible_source_intersection_count:
duplicate_detection_algorithm:
duplicate_detection_thresholds:
duplicate_group_count:
duplicate_media_fraction:
near_duplicate_control_status:
estimand_plan:
n_common_samples:
common_query_denominator_by_pair:
common_success5_denominator_by_pair:
common_success1_denominator_by_pair:
common_turkish_denominator_by_pair:
common_success5_query_count:
success5_band:
mde_success5:
mde_method:
mde_alpha:
mde_power:
common_success1_query_count:
success1_band:
ndcg10_band:
editorial_usefulness_band:
irrelevant10_band:
common_turkish_query_count:
turkish_success5_guardrail_band:
three_arm_ineligibility_rule:
leave_one_query_sensitivity_trigger:
sensitivity_units:
sensitivity_flip_count:
sensitivity_flip_units:
ndcg_judgment_universe_rule:
pool_depth:
bootstrap_unit:
bootstrap_resamples:
candidate_ids:
envelope_predicate_version:
envelope_status:
envelope_mismatches:
runtime_receipt_digests:
index_build_repetitions:
latency_probe_query_ids:
warmup_count:
timed_repetitions_per_query:
cold_query_ids:
model_load_repetitions:
candidate_order_schedule:
cooldown_policy:
memory_measurement_method:
storage_measurement_method:
determinism_rerun_count:
determinism_comparison_key:
cost_tier_thresholds:
benchmark_media_execution_authority:
provisional_owner_decision_table:
owner_decision_pending_fields:
provisional_design_fields:
blocking_items:
freeze_status:
```

## Provisional Owner Decisions (Consolidated Table)

The following 15 items are pending provisional Owner decisions. None of them is decided by the benchmark package, this checklist, or any agent. Each keeps its current provisional value until an explicit Owner decision is recorded; each requires an Owner decision before the B16 freeze, and no value listed here is execution authority.

| Decision ID | Current provisional value | Owning document(s) | Freeze status |
| --- | --- | --- | --- |
| `A4` | Every frozen source contributes >= 8 frozen samples | B01, B02 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `A5` | No single source contributes > 25% of frozen samples | B01, B02 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `A6` | >= 80 frozen samples, targeting 240–480 samples | B01, B02 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `A9` | Stratum bounds: tr >= 10, en >= 10, per used category >= 2, D3 >= 3, any category share <= 25%, Q9+Q10 <= 30%, any tier share <= 60%, each language share 40%–60% | B01, B03 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `N1` | `frame_pixel_digest` byte definition (decoded pixel bytes, resolution, channel order, color profile handling) | B09, B17a, B18 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `N2` | Selected-stream policy (which stream is sampled and indexed; stream selection recorded in the manifest) | B09, B17a | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `N3` | `source_revision_or_digest` binding (currently the `<AUTHORIZED_REPRODUCIBILITY_VALUE>` placeholder) | B09, B02 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `H1` | Held-out pool >= 20% of frozen samples and >= 2 sources | B01, B02 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `E2` | Arm coverage floor `0.95`; below it the comparison is `QUALITY_CONFLICTED` | B13, B07 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `DG1` | Digest algorithm `sha256` + canonicalization `vip-c14n-v1` + the domain table (with domain separation) | B18, B09, B11 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `V2` | Envelope strictness policy for the performance comparison | B08, B13 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `NF1` | Canonical resolution cap for the frame-extraction contract | B09, B17a | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `M1` | `J_q_v1` single-estimator nDCG judgment universe construction | B07, B13 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `B1` | Practical-equivalence band formula `max(0.05, 2/N)` (and the MDE policy: method, alpha, power) | B13 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |
| `B2` | Index-build fallback trigger | B08 | `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`; requires Owner decision before B16 freeze |

Additional provisional parameters introduced by the R5 repair overlay (also `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING`, also blocking the freeze until decided): `iaa_acceptance_floor` (proposed 0.67), `adjudicated_share_floor` (proposed 0.10), `pair_consistency_floor` (proposed 0.80), the MDE method/alpha/power, and the duplicate-control thresholds `duplicate_phash_max_hamming` / `duplicate_ssim_min`. They are recorded here so they are not silently treated as decided.

### R5 non-document repair items (recorded, not resolved)

- **M-06 — byte-bound source-media content identity:** an Owner decision, not a documentation repair. The B02 `source_revision_or_digest` placeholder stays a placeholder (`OWNER_DECISION_PENDING`); no identity scheme is chosen here.
- **M-07 — loading constants:** deliberately `PROVISIONAL_DESIGN`; frozen only at the B16 pre-execution freeze after real corpus/model evidence.

## Decision

Choose exactly one:

- [ ] `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION`
- [x] `BLOCKED_DO_NOT_RUN` — checked by the r8 documentation-repair candidate (R5 docs-stream repair round): provisional Owner decisions
  remain pending, no pre-execution freeze is performed, and no execution is authorized.

Any `PROVISIONAL_DESIGN`/`OWNER_DECISION_PENDING` field present forces `BLOCKED_DO_NOT_RUN`; a field may only be promoted out of that state by an explicit owner decision recorded before the freeze. Any substantive change to a frozen field after this point creates a new benchmark version and requires affected candidate arms to be rerun consistently.
