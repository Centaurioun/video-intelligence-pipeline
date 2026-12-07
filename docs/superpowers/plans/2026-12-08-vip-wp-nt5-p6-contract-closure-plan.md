# VIP-07 WP-NT5-P6 F81 Evaluation-Contract Closure Implementation Plan

> **For agentic workers:** This document is an implementation plan only. It grants no implementation or evaluation authority. If separately authorized, execute under the current repository native-thread/worktree protocol and the then-current task grant; do not invoke a reviewer-after-every-task subagent loop.

**Goal:** Close the F81 evaluation-contract gaps with model-free synthetic contract verification while keeping P6 integration qualification held until route-dependent evidence is independently available.

**Architecture:** Extend the existing P6-T1/T2/T3 contracts in place, preserving their shared `MovementInstanceUnit`, original-rank and judgment semantics. Introduce explicit versioned commitment boundaries and derive metric scope from committed authorities; keep P3 `VIDEO_WINDOW` outcome qualification outside this model-free closure.

**Tech Stack:** Python dataclasses/enums, canonical JSON and digest helpers in `src/gate0`, exact `fractions.Fraction` timebase arithmetic, pytest, deterministic synthetic fixtures only.

**Spec:** `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-f81-contract-closure-design.md`; preserve the accepted design unchanged. This plan also retains the frozen historical baseline in `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-design.md` and its plan at `docs/superpowers/plans/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-plan.md`.

## Global Constraints

- Current P6 domain remains `EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION`; synthetic results establish contract/control-flow behavior only.
- Preserve `UNKNOWN`, missing judgment, `IRRELEVANT`, and `NOT_OBSERVED` as distinct states.
- Preserve contiguous submitted ranks; mapping failure, duplicate movement credit, and unknown/missing judgments never compress ranks.
- Coordinate comparison requires independently committed source/revision/occurrence/selected-stream/timebase/domain/origin authority; defaults and matching domain strings do not establish authority.
- Keep legacy annotation, partition, and result artifacts readable only under their historical schemas; never backfill origin evidence or reinterpret an old digest.
- Keep challenge evidence diagnostic and outside primary membership, judgments, and primary metric denominators.
- Keep P2/P3 arms separate and retain the frozen pure-dense order: Text→POINT, Text→VIDEO_WINDOW, Image→POINT, Video→VIDEO_WINDOW.
- No production/archive data, model or provider calls, cloud access, data admission, T4, dependency changes, route execution, or Gate promotion.
- P3-dependent `VIDEO_WINDOW` route qualification remains blocked until accepted P3 result/provenance and route-completion contracts and their outcomes are available; do not simulate missing P3 outcomes.
- Scope writes to the paths assigned by the future execution grant; the implementation executor must record its exact ownership set before writing.

## Review Focus

- Commitment substitution: independent expected digests must not come from the objects being verified (Tasks 1–3, 6).
- Origin defaults and cross-timebase mismatch: reject absent/untrusted authority and preserve legacy status (Task 1).
- Challenge/primary leakage: direct relation evidence cannot create relevance or primary eligibility (Task 3).
- Unsupported rank cutoffs and false exhaustion: declared depth or status alone cannot establish a supported prefix (Task 4).
- Incomplete judgments and clustered uncertainty: preserve explicit missingness and refuse unsupported aggregate intervals (Tasks 5–6).

## File and Ownership Map

The paths below are expected implementation surfaces, not authority for this plan-writing lane. A future grant must allocate exclusive path ownership before code work; no concurrent writer may own any of these paths.

- Modify `src/vip_fvs/eval_contracts.py` and `tests/vip_fvs/unit/test_eval_contracts.py`: versioned origin authority, annotation commitments, movement identity and legacy boundary.
- Modify `src/vip_fvs/eval_partitions.py` and `tests/vip_fvs/unit/test_eval_partitions.py`: challenge-evidence projection, committed partition verification and strict diagnostic syntax.
- Modify `src/vip_fvs/eval_metrics.py` and `tests/vip_fvs/unit/test_eval_metrics.py`: supported-prefix result contract, explicit metric populations/denominators, aggregation and paired uncertainty authority.
- Modify `tests/vip_fvs/integration/test_eval_p6_contract_integration.py`: end-to-end synthetic integration with independent fixture commitments and partition-derived query/gallery.
- Modify or create `tests/vip_fvs/fixtures/eval_p6_synthetic.py` only if shared fixtures are needed by more than one suite; keep literal expected commitments in a frozen fixture manifest independent of constructed objects.
- Do not modify the accepted design artifact, archived legacy evidence, P2/P3 route implementations, datasets, runner/provider code or T4.

## Dependency Graph and Schema Boundaries

```text
T1 origin/annotation v3 -> T2 partition v4 -> T3 result + metric/report versions
        \________________ independent expected commitments ______________/
T1 + T2 -> partition-derived integration fixture -> T3 synthetic composed check
P3 accepted VIDEO_WINDOW result/provenance + route outcome -> separate route qualification (blocked)
```

The concrete next schema versions must be new identifiers (annotation manifest v3, movement identity v2, partition manifest v4, and explicit new result/aggregate/uncertainty versions). Do not reuse v2/v3 digests for changed projections. If the existing enum/dataclass serialization has no explicit version field, add one to the commitment projection and validate it. Maintain legacy readers where already supported, but prohibit legacy objects from satisfying new origin-authority requirements. Identity versioning may change movement IDs; do not add an implicit ID-preservation shortcut. Any old-to-new crosswalk or re-adjudication decision is outside this plan and requires separate authority.

## Tasks

### Task 1: Versioned coordinate-origin authority and annotation identity (F81-01, F107-02)

**Files:** `src/vip_fvs/eval_contracts.py`; `tests/vip_fvs/unit/test_eval_contracts.py`.

**Produces:** Immutable typed origin-authority record and independently supplied expected commitment validation; annotation manifest v3 commitment projection; movement identity v2 including origin; mapping rejects missing, default-only, stale, or mismatched authority.

- **Ruling 111, authoritatively restated by Ruling 115 — F111-02 Coordinate-origin authority:**

  > “Exact rational temporal conversion is permitted only when both coordinate systems have independently committed, compatible coordinate-origin authority. Mathematical convertibility alone does not establish temporal equivalence. Origin compatibility must be verified before temporal correspondence is accepted.”

- [ ] Add `test_temporal_mapping_requires_committed_origin_authority_on_both_sides` and `test_rational_convertibility_without_origin_compatibility_is_rejected`; assert exact rational conversion is permitted only when the candidate/source coordinate system and annotated movement coordinate system each bind independently committed, compatible origin authority, and compatibility is checked before temporal correspondence.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k 'temporal_mapping_requires_committed_origin_authority_on_both_sides or rational_convertibility_without_origin_compatibility_is_rejected'`; expect rejection of the current default-only origin behavior.
- [ ] Add failing test `test_annotation_digest_commits_unit_and_binding_origin_and_origin_authority` asserting any origin/authority mutation changes the manifest digest and payload digest remains included without self-reference.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k annotation_digest_commits_unit_and_binding_origin_and_origin_authority`; expect failure because the current manifest projection omits origin.
- [ ] Add `CoordinateOriginAuthority` (frozen dataclass) with source ID/digest/revision, occurrence, selected stream, `RationalTimebase`, coordinate domain, non-empty origin assertion, evidence reference, schema version, and canonical `commitment`; keep separately expected commitment out of the object. Bind it to every `VerifiedSourceOccurrenceBinding` and `MovementInstanceUnit` under the new schema.
- [ ] Add failing tests `test_movement_identity_changes_when_coordinate_origin_changes`, `test_default_only_legacy_origin_cannot_map_candidate`, and `test_origin_authority_scope_mismatch_is_incompatible`; assert distinct v2 IDs or refusal, never aliasing and never implicit legacy upgrade.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k 'movement_identity_changes_when_coordinate_origin_changes or default_only_legacy_origin_cannot_map_candidate or origin_authority_scope_mismatch_is_incompatible'`; expect failures before implementation.
- [ ] Update only the new schema projections and mapping checks; use `Fraction` for all cross-timebase comparisons and validate expected authority commitment independently before comparing source coordinates.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_contracts.py`; expected PASS, including unchanged legacy tests under their declared historical contract.

### Task 2: Independent commitments and verified annotation/partition joins (F81-02, F78-01)

**Files:** `src/vip_fvs/eval_contracts.py`, `src/vip_fvs/eval_partitions.py`; corresponding unit tests.

**Consumes:** Task 1's versioned annotation contract. **Produces:** Verification helpers that take expected commitments as separate immutable inputs and recompute actual content before permitting joins.

- [ ] Add `test_mapping_requires_external_expected_annotation_commitment` using a literal frozen expected digest, then mutate the manifest and assert rejection; ensure the expected value is not read from the mutated manifest.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k mapping_requires_external_expected_annotation_commitment`; expect failure if self-derived expectation remains possible.
- [ ] Add `test_partition_verifier_recomputes_content_and_compares_external_expected_values` with separately frozen inventory and manifest expected digests; mutate content while retaining stored fields and assert rejection.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_partitions.py -k partition_verifier_recomputes_content_and_compares_external_expected_values`; expect failure if verification does not cover full content.
- [ ] Define the verification order: validate schema; recompute canonical inventory, partition and annotation content; compare each recomputed digest to its independent expected value; only then construct joins. Keep expectations in the fixture authority, not as properties copied from objects under test.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_eval_partitions.py`; expected PASS.

### Task 3: Challenge evidence projection and partition-derived metric universe (F81-03, F81-05, F78-02, F78-03)

**Files:** `src/vip_fvs/eval_partitions.py`, `tests/vip_fvs/unit/test_eval_partitions.py`, `tests/vip_fvs/integration/test_eval_p6_contract_integration.py`.

**Consumes:** Task 2 commitments. **Produces:** Partition manifest v4 with immutable direct challenge evidence and a verified primary query/gallery crosswalk.

- [ ] Add `test_partition_manifest_projects_direct_challenge_relation_provenance` asserting direct relation type/status, duplicate distance units and policy commitment, verified-setting provenance, and typed unavailable/exception reason are committed; transitive component overlap alone is not a direct relation.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_partitions.py -k partition_manifest_projects_direct_challenge_relation_provenance`; expect failure because current v3 does not project complete typed evidence.
- [ ] Add `test_challenge_evidence_never_changes_primary_membership_or_judgments` asserting challenge-only participants stay out of primary roles and no challenge record yields a relevance label.
- [ ] Add `test_partition_fingerprint_rejects_non_ascii_hex_syntax` for signs, prefixes, separators, whitespace and invalid characters; preserve the current strict ASCII-only check.
- [ ] Introduce versioned `ChallengeEvidence` with direct relation types, pair status, optional diagnostic value/unit and versioned policy, setting provenance, and typed unavailable reason. Make the v4 digest commit its full canonical records and bump the partition schema/digest version.
- [ ] Add a pure `derive_primary_metric_universe(...)` join from verified `primary_query_ids`/`primary_gallery_ids` through the same asset/source-occurrence bindings and committed annotation manifest. Return explicit counts/states for quarantined, missing, incompatible, unmapped and ambiguous members; do not silently drop them.
- [ ] Add `test_metric_universe_is_derived_from_verified_partition_and_annotation_crosswalk`; assert query population, gallery membership and leakage component IDs equal the committed partition projection and that a manually supplied gallery is rejected.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_partitions.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py`; expected PASS for the new v4 synthetic contract path and historical v3 expectations where explicitly retained.

### Task 4: Result support, cutoff-prefix and completion contract (F81-04, F107-01)

**Files:** `src/vip_fvs/eval_metrics.py`; `tests/vip_fvs/unit/test_eval_metrics.py`.

**Consumes:** Task 3's committed query/gallery universe. **Produces:** Versioned retrieval result with separate emitted count, requested depth, declared supported-prefix depth, and typed completion/exhaustion receipt.

- **Ruling 111, authoritatively restated by Ruling 115 — F111-01 Evidence-qualified ranking and metric availability:**

  > “Preserve existing legacy synthetic evaluator behavior for compatibility. For evidence-qualified evaluation at cutoff K, require independently verified completeness of the ranking prefix through K, or valid exhaustion evidence when fewer than K results exist. A declared ranking depth or SUCCESS response alone does not establish completeness. Insufficient evidence must produce NOT_OBSERVED for the affected metric. Exhaustive Recall@K additionally requires complete relevance judgments across the eligible gallery and a known positive denominator. Full search-universe exhaustion is not necessary for Recall@K when the required ranking prefix and exhaustive relevance denominator are independently established. Unsupported exhaustion assertions must never be accepted as evidence.”

- [ ] Add `test_declared_depth_does_not_establish_cutoff_support` asserting cutoff K is unavailable when depth merely declares K but evidence neither supplies K ranks nor proves an exhausted shorter eligible universe.
- [ ] Add `test_supported_prefix_accepts_complete_k_prefix_or_proven_short_exhaustion`; assert rank positions remain contiguous and mapping/duplicate/unknown state never compresses them.
- [ ] Add `test_status_enum_alone_does_not_prove_exhaustion` and `test_emitted_candidate_count_is_distinct_from_unique_movement_count`; bind receipt to eligible-universe digest and route search outcome.
- [ ] Add/specify parameterized `test_result_status_cutoff_acceptance_matrix` in `tests/vip_fvs/unit/test_eval_metrics.py` with these exact expected outcomes:

  | Evidence-qualified status and evidence | Expected outcome at cutoff K |
  |---|---|
  | Legacy synthetic evaluator: observed successful empty `SUCCESS` result with known positive denominator | Preserve the existing compatibility result exactly; do not apply new evidence-qualified behavior to this legacy domain. |
  | Evidence-qualified empty `SUCCESS` with no independently verified prefix/exhaustion evidence | `NOT_OBSERVED` for affected cutoff metrics; `SUCCESS` alone establishes neither completeness nor exhaustion. |
  | `SUCCESS` with K contiguous returned ranks and independently verified complete prefix through K | Cutoff K is supported; compute metrics subject to their denominators. Do not assert full search-universe exhaustion. |
  | `SUCCESS_EXHAUSTED` with fewer than K ranks and valid independently bound exhaustion evidence for the complete eligible universe | Accept the shorter complete result; preserve emitted count separately from declared depth and universe size; compute only metrics whose ranking and relevance denominators are established. |
  | `SUCCESS_EXHAUSTED` with no valid eligible-universe-bound exhaustion evidence | Reject the exhaustion assertion or mark affected metrics `NOT_OBSERVED`; never infer validity from the status label. |
  | `SUCCESS_TRUNCATED` with a verified prefix of length P, where P >= K | Cutoff K is supported and metrics are calculated subject to their denominators. |
  | `SUCCESS_TRUNCATED` with a verified prefix P < K, including P = 0 | Return per-cutoff `NOT_OBSERVED` for K; never zero-fill or infer completion beyond P. |

  In every row preserve contiguous original ranks and keep emitted rank count, declared ranking depth, requested cutoff, and eligible-universe exhaustion as separate facts. Add a separate assertion that Exhaustive Recall@K is observed only with complete relevance judgments over the eligible gallery and a known positive denominator; full search-universe exhaustion is not required if the K-prefix and exhaustive relevance denominator are independently established.
- [ ] Add `test_evidence_qualified_cutoff_requires_prefix_or_valid_short_exhaustion`, `test_success_response_alone_does_not_establish_prefix_completeness`, `test_exhaustion_receipt_rejects_unbound_or_incomplete_universe`, and `test_exhaustive_recall_at_k_requires_complete_gallery_judgments_and_positive_denominator_without_full_search_exhaustion`. Assert `NOT_OBSERVED` per unsupported metric, no full search exhaustion requirement when independent prefix and complete eligible-gallery judgments plus positive denominator hold, and no acceptance of unsupported exhaustion claims.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'declared_depth_does_not_establish_cutoff_support or supported_prefix_accepts_complete_k_prefix_or_proven_short_exhaustion or status_enum_alone_does_not_prove_exhaustion or emitted_candidate_count_is_distinct_from_unique_movement_count or result_status_cutoff_acceptance_matrix or evidence_qualified_cutoff_requires_prefix_or_valid_short_exhaustion or success_response_alone_does_not_establish_prefix_completeness or exhaustion_receipt_rejects_unbound_or_incomplete_universe or exhaustive_recall_at_k_requires_complete_gallery_judgments_and_positive_denominator_without_full_search_exhaustion'`; expect failure before code changes.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'declared_depth_does_not_establish_cutoff_support or supported_prefix_accepts_complete_k_prefix_or_proven_short_exhaustion or status_enum_alone_does_not_prove_exhaustion or emitted_candidate_count_is_distinct_from_unique_movement_count or result_status_cutoff_acceptance_matrix'`; expect failure before code changes.
- [ ] Add a versioned `RankPrefixSupport`/completion receipt contract with `emitted_rank_count`, `requested_search_depth`, `declared_ranking_depth`, supported cutoff, eligible-universe digest, and typed completion/truncation/exhaustion evidence. Validate only relationships defined by this result contract; do not equate emitted count, declared depth, or requested depth by assumption.
- [ ] Preserve existing legacy synthetic evaluator behavior unchanged for compatibility. For evidence-qualified evaluation, distinguish observed synthetic empty-list behavior from route-result evidence: `SUCCESS` alone never establishes prefix completeness; `SUCCESS_EXHAUSTED` requires valid independently verified exhaustion evidence; `SUCCESS_TRUNCATED` beyond its proven prefix yields per-cutoff `NOT_OBSERVED`. Exhaustive Recall@K requires complete judgments over the eligible gallery and a known positive denominator, but does not require full search-universe exhaustion if the independent ranking-prefix and relevance-denominator conditions hold.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py`; expected PASS with original-rank and legacy-policy regressions.

### Task 5: Population, denominator and aggregate report contract (F81-06)

**Files:** `src/vip_fvs/eval_metrics.py`; `tests/vip_fvs/unit/test_eval_metrics.py`.

**Consumes:** Task 4 supported-prefix and Task 3 committed universe. **Produces:** Versioned deterministic aggregate report derived only from committed per-query outputs.

- [ ] Add tests `test_aggregate_reports_per_metric_denominators_and_unobserved_reasons`, `test_confirmed_no_positive_requires_complete_gallery`, `test_exhaustive_recall_requires_all_gallery_judgments`, and `test_no_observed_population_returns_not_observed_not_zero`.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'aggregate_reports_per_metric_denominators_and_unobserved_reasons or confirmed_no_positive_requires_complete_gallery or exhaustive_recall_requires_all_gallery_judgments or no_observed_population_returns_not_observed_not_zero'`; expect failure for current limited aggregate fields.
- [ ] Extend the aggregate report under a new schema with bound evaluation/track/partition and metric-policy scope; query-population totals by class; per-metric observed/unobserved counts and explicit denominator; strict/broad estimates; and ordered input result commitments plus report commitment.
- [ ] Retain separate known-positive, confirmed-no-positive (complete actual judgments only), and insufficient-judgment populations. Report unknown and missing judgment counts separately; never impute `NOT_OBSERVED` as zero.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py`; expected PASS including all historical toy formulas and rank behavior.

### Task 6: Paired scope and authority-bound component bootstrap (F81-06, F107-03)

**Files:** `src/vip_fvs/eval_metrics.py`; `tests/vip_fvs/unit/test_eval_metrics.py`.

**Consumes:** Task 5 scope/report contracts and Task 3 component IDs. **Produces:** Immutable paired uncertainty report bound to evaluation authority.

- **Ruling 111, authoritatively restated by Ruling 115 — F111-03 Paired evaluation and component bootstrap:**

  > “Precommit the evaluation population and applicable evaluation policy before observing results. Apply the minimum independent-component requirement separately to the distinct components contributing valid paired observations for each metric. Preserve query-level weighting and sampled component multiplicity during component bootstrap resampling. Report missingness and exclusions explicitly. Do not silently substitute the nominal partition population for the actual metric-eligible paired population.”

- [ ] Add `test_paired_uncertainty_requires_matching_case_component_and_scope`, `test_bootstrap_uses_shared_component_draws_and_query_weighted_estimand`, `test_insufficient_components_reports_typed_not_observed_reason`, `test_bootstrap_authority_is_precommitted_before_results`, `test_minimum_components_applies_per_metric_eligible_paired_population`, `test_bootstrap_preserves_sampled_component_multiplicity_and_query_weighting`, and `test_paired_report_does_not_substitute_nominal_partition_population`.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'paired_uncertainty_requires_matching_case_component_and_scope or bootstrap_uses_shared_component_draws_and_query_weighted_estimand or insufficient_components_reports_typed_not_observed_reason or bootstrap_authority_is_precommitted_before_results or minimum_components_applies_per_metric_eligible_paired_population or bootstrap_preserves_sampled_component_multiplicity_and_query_weighting or paired_report_does_not_substitute_nominal_partition_population'`; expect failure for absent authority bindings/reason fields.
- [ ] Before accepting results, bind the evaluation population, per-metric policy, nominal partition scope, confidence, seed, resample count, and minimum independent-component threshold from immutable evaluation authority. For each metric, compute the actual eligible paired cases and distinct contributing components after applying both arms' result availability and scope rules; apply the minimum-component threshold separately to that metric-specific component set.
- [ ] Preserve the query-weighted mean-delta estimand. In each bootstrap replicate, sample connected-component IDs with replacement, retain sampled component multiplicity, and include all eligible query cases for each sampled occurrence; use the same sampled component occurrences for both arms. Do not deduplicate repeated component draws or substitute nominal partition membership for metric-eligible paired population.
- [ ] Record per-metric nominal, eligible, observed and excluded query/component counts, typed exclusions and missingness, input result commitments, interval method and config commitment. Return explicit `NOT_OBSERVED` with `INSUFFICIENT_INDEPENDENT_COMPONENTS` or an equivalent typed reason below that metric's bound minimum; no CI is fabricated.
- [ ] Run `pytest -q tests/vip_fvs/unit/test_eval_metrics.py`; expected PASS and deterministic repeated synthetic intervals for the same frozen seed/config.

### Task 7: Composed synthetic integration from independent authorities

**Files:** `tests/vip_fvs/integration/test_eval_p6_contract_integration.py`; shared synthetic fixture path only if authorized by the execution ownership map.

**Consumes:** Tasks 1–6. **Produces:** End-to-end synthetic proof of validation ordering and commitment-derived metric scope.

- [ ] Replace self-derived expected manifest/inventory digests and hand-built gallery in the positive integration case with literal/frozen values in an independent fixture authority.
- [ ] Add `test_end_to_end_rejects_post_commit_judgment_content_or_membership_tamper_before_metrics` with independently frozen expected judgment-manifest commitment; mutate a judgment value and separately alter a judgment's movement-instance membership after commitment, and assert both fail before any per-query metric or aggregate report can be returned.
- [ ] Add positive `test_end_to_end_t1_t2_t3_uses_independent_authorities_and_partition_universe` that validates annotation origin, inventory/partition commitments, partition-derived universe, preserved rank support, judgments, metrics, aggregate and paired output commitments.
- [ ] Add negative `test_end_to_end_rejects_authority_substitution_partition_or_judgment_membership_tamper_and_unsupported_prefix` covering altered expected commitments, partition membership mutation, post-commit judgment content/membership mutation, and unsupported cutoff; assert validation refuses before any metric or aggregate success is emitted. Keep the independently frozen judgment-manifest expectation outside the mutated judgment object.
- [ ] Run `pytest -q tests/vip_fvs/integration/test_eval_p6_contract_integration.py`; expected PASS, all fixtures synthetic and model-free.

### Task 8: Contract suite, scope audit, and stop disposition

**Files:** only the authorized files above; no accepted design or legacy evidence edits.

- [ ] Run focused suites: `pytest -q tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_eval_partitions.py tests/vip_fvs/unit/test_eval_metrics.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py`; expected PASS.
- [ ] Run `git diff --check` and a targeted diff/status audit; verify only the grant's exclusive paths changed and no generated files, credentials, data, models, or external content entered the tree.
- [ ] Audit every design acceptance obligation §11 and every F81/F107 row against a named test above; audit preserved legacy evidence and schema reader boundaries.
- [ ] Record model-free test evidence as contract/control-flow evidence only. Do not report P3 outcomes, real retrieval quality, human relevance, production readiness, T4 activation, or Gate promotion.
- [ ] Stop with final integration qualification **HELD** and T4 **NOT ACTIVATED**. Queue separately authorized independent review; no route-dependent qualification begins until the accepted P3 result/provenance contract and actual route outcomes exist and are independently verified.

## F81 and F107 Traceability

| Obligation | Plan tasks | Acceptance coverage |
|---|---:|---|
| F81-01 / F76-02: explicit committed coordinate origin and identity boundary | 1 | Origin authority, digest mutation, identity no-alias, legacy-default refusal tests |
| F81-02: independent expected commitments | 2, 7 | Literal fixture expectations, substitution/tamper rejection |
| F81-03: partition-derived query/gallery | 3, 7 | Derived universe membership/component equality; manual gallery rejection |
| F81-04: count/depth/status/exhaustion reconciliation | 4, 7 | Explicit `test_result_status_cutoff_acceptance_matrix` expected outcomes for legacy/evidence-qualified empty `SUCCESS`, complete non-empty `SUCCESS`, valid/invalid short `SUCCESS_EXHAUSTED`, and supported/beyond-prefix `SUCCESS_TRUNCATED`; emitted count, declared depth and universe exhaustion remain separate |
| F81-05 / F78-02: direct challenge evidence and isolation | 3 | Full committed projection, direct/transitive separation, no primary or judgment leakage |
| F81-06: aggregate/paired denominators and uncertainty | 5, 6, 7 | Population counts, committed report, paired scopes, component bootstrap, typed unavailable interval, and judgment membership tamper refusal before metric/aggregate success |
| F107-01: cutoff-prefix support | 4 | Supported complete K prefix or evidenced short exhaustion only |
| F107-02: origin authority | 1 | Full identity-bound independent origin authority; defaults/domain equality rejected |
| F107-03: paired uncertainty authority | 6 | Authority-bound estimand, population/components/policy/config and missingness |
| F111-01 (Ruling 111, authoritatively restated by Ruling 115): evidence-qualified ranking and metric availability | 4, 5 | Exact clause in Task 4; status/cutoff matrix, valid-prefix/exhaustion tests, `NOT_OBSERVED` tests, exhaustive Recall@K denominator test without requiring full search exhaustion; legacy synthetic behavior retained |
| F111-02 (Ruling 111, authoritatively restated by Ruling 115): coordinate-origin authority | 1 | Exact clause in Task 1; independently committed authority on both coordinate systems, compatibility checked before mapping, rational convertibility alone rejected |
| F111-03 (Ruling 111, authoritatively restated by Ruling 115): paired evaluation and component bootstrap | 6 | Exact clause in Task 6; precommitted population/policy, per-metric eligible component minimum, component multiplicity and query weighting, explicit missingness/exclusions, no nominal-population substitution |
| Ruling 111/112 execution-scope clarifications supplied with this lane | All; scope gates in Global Constraints and Task 8 | Documentation-only plan artifact, no implementation/test execution or T4/data/model/provider/archive work, and separate non-simulated route qualification |

## Model-Free Closure vs. Route-Dependent Qualification

Tasks 1–8 can establish deterministic schema validation, content commitments, partition joins, rank support logic, synthetic metric outputs, and uncertainty code behavior without loading a model or touching an archive. They cannot establish retrieval utility or route correctness. The four arms' identities and order remain frozen in the design, but only synthetic placeholders may be used in this closure.

Route-dependent qualification is a separate future work item and is not executable from this plan alone. It requires an independently accepted P3 `VIDEO_WINDOW` result/provenance and completion contract, actual authorized route outcomes, source-native attribution, and an explicit later authority. Do not invent field names beyond the accepted route contract, fake exhaustion receipts, or simulate route results to satisfy a synthetic test. Until those prerequisites are evidenced, the qualification remains `BLOCKED_BY_ROUTE_DEPENDENCY` while model-free contract closure can be reviewed independently; overall P6 final integration stays **HELD**.

## Six-Cycle Iterative Refinement Record (plan adaptation)

1. **Baseline and ownership:** Read the accepted F81 design, existing P6 plan and current T1/T2/T3 modules/tests; kept the new artifact to the assigned plan path and left the design untouched.
2. **Obligation mapping:** Mapped F81-01..06 and F107-01..03 to implementation tasks and named acceptance tests; retained F76/F78 predecessors where still binding.
3. **Schema/version audit:** Separated annotation identity/manifest, partition, ranking support, aggregate and uncertainty version boundaries; preserved historical artifacts without implicit migration.
4. **Dependency audit:** Made annotation→partition→metric joins explicit and left P3 route outcome qualification as a hard, non-simulated dependency.
5. **Adversarial audit:** Checked substitution, mutation, origin defaults, challenge leakage, unsupported depth, false exhaustion, unknown/missing labels, incompatible paired scope and insufficient clusters.
6. **Execution/scope audit:** Confirmed the plan calls for deterministic RED/GREEN commands and model-free tests only, names stop states, does not activate T4 or authorize implementations, and ends with separate independent review.

**Ruling 115 amendment note:** Added the authoritative F111-01/02/03 clauses and mapped reviewer-requested status-matrix and judgment-tamper cases to named tests. This is a bounded plan correction; no additional brainstorming or Six-Cycle pass was run, as directed by Ruling 115.

## Self-Review

- **Spec coverage:** Every F81-01..06, F107-01..03, and the verbatim Ruling 115 F111-01..03 clauses map to explicit tasks and acceptance tests in the traceability table; design §§5–11 topics are distributed across Tasks 1–8.
- **Step scan:** Each checkbox names one test, implementation action, command, or disposition; no TODO/TBD placeholder is left as an implementation decision.
- **Type/interface consistency:** Authority is passed as an independent expected commitment; Task 3 consumes Task 2 verification; Tasks 4–6 consume the universe/result/scope outputs of earlier tasks; integration uses those exact outputs.
- **Review focus:** All five high-risk input classes have named negative tests in their owning task.
- **Proportion and limits:** This is a bounded plan for incremental existing-contract closure, not a replacement evaluator. Route outcomes, real data, models, production, T4 and Gate claims are explicitly excluded.

---

**Plan status:** Updated local candidate, pending independent review of this exact plan revision. Do not publish or begin implementation before that review. This document does not authorize implementation. Preserve `P6` final qualification **HELD** and `P6-T4` **NOT ACTIVATED**.
