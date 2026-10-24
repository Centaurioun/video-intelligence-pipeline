# Post-Run Benchmark Audit Checklist

**Information state:** `TEMPLATE` + `NOT_AUTHORIZED_FOR_EXECUTION`
**Repair revision:** r2 documentation-repair candidate (BQ register run-20261020-root-d-gate1-prep-repair)
**Repair overlay:** R5 DECISION_MATRIX docs-stream repair set (M-01..M-05, S-01..S-05 audit predicates and receipt fields); pack state `REPAIRED_PROPOSED`, still `NOT_AUTHORIZED_FOR_EXECUTION`

## Purpose

Provide the final audit gate between completed benchmark runs plus a mechanically computed **provisional** B13 outcome and publication of the final representation decision.

This checklist audits evidence integrity, not model desirability.

## A. Authority and Protocol

- [ ] A01 Benchmark execution was explicitly authorized for the selected media.
- [ ] A02 ADR-0002 remained current.
- [ ] A03 Benchmark protocol version and digest recorded.
- [ ] A04 Winner-rule version and digest recorded.
- [ ] A05 No full-archive indexing was performed as part of this benchmark unless separately authorized.
- [ ] A06 `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` passed before Run 1 and its freeze receipt is preserved.

## B. Candidate Identity

For every candidate:

- [ ] B01 exact code SHA recorded;
- [ ] B02 exact model ID recorded;
- [ ] B03 immutable model revision recorded;
- [ ] B04 weights digest recorded;
- [ ] B05 processor/preprocessing identity recorded;
- [ ] B06 semantic-space ID recorded;
- [ ] B07 runtime/dependency receipt recorded;
- [ ] B08 candidate passed post-migration verification;
- [ ] B09 candidate run status is valid or all deviations are documented.

## C. Frozen Inputs

- [ ] C01 corpus manifest digest matches all candidate runs;
- [ ] C02 `sample_plan_digest` matches all candidate runs.
- [ ] C03 query-set digest matches all candidate runs;
- [ ] C04 relevance protocol version matches;
- [ ] C05 metrics protocol version matches;
- [ ] C06 source revisions match across arms;
- [ ] C07 For every `sample_id` the 9-field identity tuple is byte-identical across all three arms; `sample_identity_table_digest` equal.
- [ ] C08 B17-compatible sample-plan artifact/digest validates and contains integer PTS/timebase for every frozen sample.
- [ ] C09 relevance/metrics/performance/winner protocol digests match all candidate run manifests.
- [ ] C10 `sampling_policy_id` identical in all three manifests and equal to the B17 column.
- [ ] C11 no `include_in_all_arms=false` row without a matching exclusion-ledger row; per-arm asymmetry fails closed.
- [ ] C12 per-sample `frame_pixel_digest` and `frame_extraction_manifest_digest` equal across arms.
- [ ] C13 held-out pool is source-disjoint from the visible corpus (`held_out_source_disjointness` = `COMPUTED_DISJOINT`, intersection count 0); no "unseen"/"held-out-source" language otherwise (S-01).
- [ ] C14 near-duplicate control is computed and recorded (`near_duplicate_control_status` = `COMPUTED_PASS` with algorithm, thresholds, group count, duplicate fraction); a self-declared status fails the audit (M-05).

Note: the `selected_stream` value domain is `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (N2); frozen at B16 pre-execution freeze after real corpus/model evidence.

## D. Result Integrity

- [ ] D01 Top-20 raw results preserved for every query/candidate;
- [ ] D02 deterministic tie-breaker recorded;
- [ ] D03 short/failed result lists preserved;
- [ ] D04 raw candidate-local similarity scores used only for within-space audit;
- [ ] D05 no cross-space score comparison used for winner selection;
- [ ] D06 result files validate against the frozen `B10_result-schema.json` version/digest;
- [ ] D07 run manifests validate against the frozen `B11_run-manifest.schema.json` schema reference and field-set digest recorded in B16 H12.
- [ ] D08 every query result has the frozen `analysis_cluster_id`.
- [ ] D09 hit ranks are unique, strictly ordered, and within 1..20 for each query result.
- [ ] D10 stable `hit_id` values are not duplicated within one candidate/query ranking.
- [ ] D11 every hit `hit_id == query_id + ":" + sample_id` and resolves to exactly one B17 row.
- [ ] D12 the B09 determinism rerun was executed; comparison key and result recorded; any nondeterminism disclosed.

## E. Annotation Integrity

- [ ] E01 pooled hits deduplicated by stable sample identity;
- [ ] E02 candidate origin removed before blinded relevance judging;
- [ ] E03 randomization seed recorded;
- [ ] E04 relevance judgments frozen before candidate comparison;
- [ ] E05 adjudication records preserved;
- [ ] E06 the full judgment-join procedure was applied: exactly one effective judgment per `(query_id, sample_id)` (`ADJUDICATED`, else the agreed single reviewer grade, else unresolved/BLOCKING), left-joined onto each arm's retrieved hits, with zero unjoined retrieved hits.
- [ ] E07 no reviewer used candidate identity to resolve relevance ambiguity.
- [ ] E08 reviewer-agreement diagnostics were reported before adjudication when multiple reviewers were available.
- [ ] E09 every retrieved hit carries a defined `judgment_status` (`JUDGED` or `NOT_JUDGABLE`) and every query result's `judgment_join_status` is `COMPLETE` or `INCOMPLETE_NOT_JUDGABLE` (never `JOIN_FAILED`).
- [ ] E10 no `(query_id, sample_id)` has two conflicting effective grades.
- [ ] E11 `N_common` derived from the common identity set, not per-arm availability.
- [ ] E12 annotation quality acceptance gate passed: `annotation_quality_status` = `GATE_PASSED`, Krippendorff alpha meets `iaa_acceptance_floor` overall and per language, `adjudicated_dispute_share` = 1.00, `adjudicated_pooled_item_share` meets `adjudicated_share_floor` (M-01, M-02).
- [ ] E13 annotation staffing receipt present with minimum independent reviewer count, qualification/calibration, TR+EN language competence, independence attestation, and conflict-of-interest declarations (M-03).
- [ ] E14 TR/EN intra-pair annotation-consistency diagnostic computed and compared with `pair_consistency_floor` (M-04).
- [ ] E15 every matched pair used for the cross-language guardrail has a translation-equivalence attestation and computable pair-consistency evidence; pairs missing either are `NOT_APPLICABLE_UNATTESTED` and were not used, and measured agreement below `pair_consistency_floor` failed the annotation-quality gate (S-02).

## F. Metrics Integrity

- [ ] F01 Success@1/5/10 computed per frozen definition;
- [ ] F02 Recall@5/10 limited to eligible queries;
- [ ] F03 nDCG formula matches B07;
- [ ] F04 not-computable cases preserved;
- [ ] F05 macro query aggregation used for headline quality;
- [ ] F06 paired cluster-bootstrap uses frozen `analysis_cluster_id` resampling;
- [ ] F07 bootstrap seed and repetition count recorded;
- [ ] F08 language/category/difficulty slices use frozen query metadata;
- [ ] F09 no post-hoc metric substitution occurred.
- [ ] F10 `mde_success5` recorded and <= `success5_band`; sub-MDE differences reported as `INDETERMINATE_PRECISION`, and no practical-equivalence band presented as statistical significance (S-05).

## G. Performance Integrity

- [ ] G01 performance run order follows/fairly implements B08;
- [ ] G02 index-build repetition count/fallback documented;
- [ ] G03 model-load and warm-query timing separated;
- [ ] G04 warm-up calls excluded from timed warm results;
- [ ] G05 memory method documented;
- [ ] G06 storage method documented;
- [ ] G07 failed/OOM runs retained;
- [ ] G08 hardware/runtime differences disclosed;
- [ ] G09 no small-corpus timing presented as measured 400h timing.

## H. Bias Audit

- [ ] H01 `B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md` completed;
- [ ] H02 no unresolved Critical bias finding exists;
- [ ] H03 known limitations copied into final report;
- [ ] H04 winner sensitivity analysis completed.

## I. Winner-Rule Audit

- [ ] I01 all candidates pass/fail eligibility gate explicitly;
- [ ] I02 primary metric deltas calculated correctly;
- [ ] I03 denominator-derived practical-equivalence bands from frozen B13/B16 were applied before cost;
- [ ] I04 So400m cost tier calculated from frozen operational measures;
- [ ] I05 Turkish guardrail evaluated;
- [ ] I06 stability veto evaluated;
- [ ] I07 no weighted composite invented post hoc;
- [ ] I08 provisional outcome follows B13 exactly or is marked inconclusive; no final project decision has been published before this audit.
- [ ] I09 `ENVELOPE_MISMATCH` was handled by the single B13 Step 10 rule (cost comparison voided only; not by itself inconclusive; non-cost selection justification recorded); no contradictory second rule was used (S-03).
- [ ] I10 the leave-one-query sensitivity trigger was operational and recorded: every single-query/single-source removal was recomputed, and any flip produced `INCONCLUSIVE_NEW_BENCHMARK_REQUIRED` (S-04).

## J. Reproducibility

- [ ] J01 every candidate has a run manifest;
- [ ] J02 raw ranked outputs are retained;
- [ ] J03 relevance judgments are retained;
- [ ] J04 metric outputs are retained;
- [ ] J05 performance outputs are retained;
- [ ] J06 report references immutable/reproducible artifacts;
- [ ] J07 invalid/failed runs are preserved and labeled.

## Audit Outcome

Choose exactly one:

- [ ] `AUDIT_PASS_DECISION_ELIGIBLE`
- [ ] `AUDIT_PASS_WITH_NONBLOCKING_LIMITATIONS`
- [ ] `AUDIT_FAIL_RERUN_REQUIRED`
- [ ] `AUDIT_BLOCKED`

## Audit Receipt

```text
benchmark_id:
protocol_version:
protocol_digest:
result_schema_version:
result_schema_digest:
run_manifest_template_version:
run_manifest_template_digest:
audit_date:
auditor:
candidate_run_ids:
corpus_manifest_digest:
sample_plan_digest:
sample_plan_artifact_digest:
query_set_digest:
relevance_protocol_digest:
metrics_protocol_digest:
performance_protocol_digest:
winner_rules_digest:
sample_identity_table_digest:
frame_extraction_manifest_digest:
judgment_set_digest:
judgment_join_digest:
sampling_policy_id:
sampling_policy_digest:
selected_stream_policy_digest:
digest_algorithm:
canonicalization_version:
envelope_status:
envelope_mismatches:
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
annotation_staffing_receipt_digest:
held_out_source_disjointness:
heldout_visible_source_intersection_count:
duplicate_detection_algorithm:
duplicate_detection_thresholds:
duplicate_group_count:
duplicate_media_fraction:
near_duplicate_control_status:
mde_success5:
mde_method:
mde_alpha:
mde_power:
leave_one_query_sensitivity_trigger:
sensitivity_units:
sensitivity_flip_count:
sensitivity_flip_units:
determinism_rerun_count:
pre_execution_freeze_receipt:
metrics_output_digest:
performance_output_digest:
bias_status:
critical_findings:
nonblocking_limitations:
audit_outcome:
```

`digest_algorithm` and `canonicalization_version` values are `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` (DG1); frozen at B16 pre-execution freeze after real corpus/model evidence. Envelope strictness (`envelope_status`) follows the `PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` V2 decision.

A passing audit makes the provisional B13 outcome eligible to become the final benchmark representation decision.

It does not authorize full-archive indexing or production promotion.
