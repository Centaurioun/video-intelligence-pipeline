# VIP-07 WP-NT5-P6 Ruling 119 Execution Addendum

**Run/lane:** `VIP07-P6-R119-ADDENDUM`
**Authority:** Owner/Architect Ruling 119 as relayed in the lane grant.
**Base:** `68a3ce9e83acf92f0414b6e5f939663c43a7e224`
**Branch:** `codex/vip07-p6-r119-execution`
**Write scope:** this addendum only.
**Status:** execution contract closure; model-free and synthetic-only.
**Accepted inputs:** plan commit `af183bb5f9bde03a5c09452488fd36bb90a602af`, plan blob `d314634159c1b974b2eae5446c9361c394659708`; accepted design as present at `0dc6dcc65b0581f9409dc9c981f1066584b0bdf7` (design blob `4bdca8810bd0ccdae25146abc92e2b249cc267fb`). Both are read-only inputs and remain unchanged.

This addendum resolves the execution choices left open by F119-01 through F119-04. It narrows no existing P6 semantics and does not authorize route qualification, data admission, real/archive execution, model/provider activity, dependency installation, T4, or Gate promotion. The accepted design and plan remain the architecture and task-order authorities.

## 1. Six-axis refinement record

| Axis | Frozen decision for this execution |
|---|---|
| Authority | Ruling 119 authorizes only model-free contract-closure implementation under the exact branch/base and exclusive paths below. It does not authorize P3 route qualification, T4, model/provider/archive/data work, installs, or Gate promotion. The accepted design and plan are immutable. |
| Contract | Judgment membership and content have their own versioned, independently committed authority. Frozen-pool membership is precommitted separately from result-derived judgments. Reports bind exact ordered input commitments, full comparison scope, arm identity, metric policy and their own recomputed content commitment. |
| Ownership | Judgment manifest and pool contracts belong to `eval_contracts.py`; partition-derived asset-to-movement crosswalk verification belongs to `eval_partitions.py`; route-result, comparison, aggregate and uncertainty contracts belong to `eval_metrics.py`. No second owner may modify those paths. Exact path allocation is in §4. |
| Failure | `FAILED` and `UNEXECUTED` are not empty successful results. Rank gaps and duplicate positions reject the route result. Cutoff support is per cutoff: valid cutoffs remain computable when another requested cutoff is unsupported; unsupported metrics are individually `NOT_OBSERVED` with typed reasons. |
| Dependency | T1 contract/judgment authority precedes T2 committed partition and crosswalk; T3 input/result/report contracts follow T1+T2. `eval_metrics.py` Tasks 4, 5, and 6 are strictly serialized 4 → 5 → 6 because they change the same module and consume one another's contracts. P3 is a hard external dependency only for later route-dependent qualification. |
| Evidence | RED commands run against pre-implementation code in the already available cached test environment; GREEN commands run after each task and at closure. No package installation or network access is permitted. Results prove synthetic contract/control-flow behavior only. |

## 2. F119-01 — judgment authority and frozen membership

### 2.1 Independent authorities

Implement an immutable, versioned judgment-manifest contract over canonical judgment records. Its commitment covers schema/version, evaluation identity, track, annotation identity, ordered query IDs, ordered judgment records (including every label, provenance reference and movement-instance ID), and the commitment to frozen judgment-pool membership. Do not derive an expected commitment from the manifest instance being checked.

Represent the frozen judgment pool as a separately versioned, precommitted membership authority scoped to evaluation ID, track, query, annotation version and gallery universe. Its canonical projection contains the complete sorted eligible movement-instance membership and explicit membership policy. Its expected digest comes from the fixture authority in synthetic tests, separately frozen from the manifest and records under test.

For every validation: (1) validate schema and scope; (2) recompute canonical pool membership and judgment content commitments; (3) compare each with independently supplied expected commitments; (4) verify every judgment's query/track/annotation/manifest identity and pool membership; and only then (5) construct metric inputs. A post-commit content or membership mutation must fail before per-query metrics or aggregate reports can be returned. No circular digest: a report or manifest cannot supply its own expected digest, and a digest projection cannot include its own resulting digest.

Preserve `UNKNOWN`, missing records, `IRRELEVANT`, and `NOT_OBSERVED` distinctly. Challenge evidence is diagnostic and cannot create judgments, relevance, pool membership, or primary eligibility. Judgment records do not establish real human gold merely by passing synthetic contract validation.

### 2.2 Production-code ownership

- `src/vip_fvs/eval_contracts.py` exclusively owns the judgment-manifest schema and canonical projection, frozen-pool authority record/projection, their independent-expectation verification entrypoints, and judgment-to-pool scope validation.
- `src/vip_fvs/eval_partitions.py` exclusively owns deriving the eligible query/gallery asset IDs from a commitment-verified partition and verifying the asset/source-occurrence-to-movement-instance crosswalk against the independently committed annotation manifest. It returns explicit counts/states for quarantined, missing, incompatible, unmapped and ambiguous members; it cannot silently omit them.
- `src/vip_fvs/eval_metrics.py` consumes verified immutable authorities and derived universe outputs. It does not author, infer, or repair judgment membership or the crosswalk.
- The integration test owns only fixture orchestration and literal frozen expected commitments. It is not a production authority implementation.

Production-gate coverage is required at the owning module boundary, before integration: `tests/vip_fvs/unit/test_eval_contracts.py` must reject judgment-manifest content tamper, frozen-pool membership tamper, and an external expected-commitment mismatch; `tests/vip_fvs/unit/test_eval_partitions.py` must reject a post-commit asset/source-occurrence-to-movement crosswalk tamper before it can return a primary metric universe. Each test asserts that no verified authority/universe (and therefore no metric input/output) is produced. Task 7 integration coverage supplements these gates; it does not replace them.

## 3. F119-02 — report integrity, scope, and arm identity

### 3.1 Complete comparison scope

Every result and report binds the complete comparison scope, with no field omitted from equality checks or the canonical commitment:

- evaluation ID and evaluation domain;
- partition manifest ID and independently verified partition commitment;
- annotation manifest version, identity schema and independently verified annotation commitment;
- query-population commitment and ordered query IDs;
- gallery-universe commitment and ordered gallery movement IDs;
- frozen judgment-pool commitment and ordered pool membership;
- judgment-manifest ID, schema version and independently verified content commitment;
- judgment track and annotation version;
- metric-policy version and digest, including cutoff set, max depth, tie-break and duplicate-credit policies;
- partition class and component/leakage assignment commitment;
- arm identity (arm ID, query modality, target representation, route contract/version, generation/revision, semantic-space/profile identity);
- input result commitments in deterministic query/rank order.

P2/P3 arms remain separate. Preserve the frozen pure-dense order: Text→POINT, Text→VIDEO_WINDOW, Image→POINT, Video→VIDEO_WINDOW. Never merge their ranks or compare raw scores as calibrated probabilities. The synthetic fixture uses explicit stable placeholder identities and does not assert that a route ran.

### 3.2 Recomputed commitments

Each query result commits its validated input commitment, complete scope, complete arm identity, ordered original ranks and mapping states, execution status, emitted count, requested and declared depths, support receipts, per-cutoff metric states/values/reasons, population classification, coverage and exclusions.

Aggregate reports commit the complete compatible scope, ordered query-result commitments, query population counts, each metric's numerator/denominator and observed/unobserved counts, typed unobserved reasons, and the resulting metric values. Paired and uncertainty reports additionally commit ordered paired input commitments, compatible arm identities, actual metric-eligible paired query/component membership, exclusions/missingness, estimand, interval method and all bound bootstrap configuration.

For both query and report objects, calculate the content digest from the complete canonical projection excluding the digest field itself. A verifier recomputes from actual records and compares against an independently held expected digest. Equality between a stored field and a digest recomputed from that same untrusted object is not independent validation. Mutating report content while retaining its stored digest, substituting an arm, reordering inputs where order is material, or changing scope/membership must be rejected.

Paired compatibility requires exact equality of the full scope fields above except the explicitly arm-specific identity. Cases must also share the same evaluation case/query and connected-component assignment. Never accept partial compatibility based only on track, policy, or partition label.

## 4. F119-04 — schema/interface/version and execution freeze

### 4.1 Schema identifiers

Use these exact new identifiers for changed projections; do not reuse historical digests:

- movement identity: `vip.eval.movement_instance.v2`;
- annotation manifest: `vip.eval.movement_annotation_manifest.v3`;
- judgment record: `vip.eval.judgment_record.v2`;
- judgment manifest: `vip.eval.judgment_manifest.v1`;
- frozen judgment pool: `vip.eval.frozen_judgment_pool.v1`;
- partition manifest: `vip.eval.partition_manifest.v4`;
- metric input: `vip.eval.metric_input.v3`;
- comparison scope: `vip.eval.comparison_scope.v2`;
- route result/support receipt: `vip.eval.retrieval_result.v1`;
- per-query metric result: `vip.eval.query_metrics_result.v2`;
- aggregate report: `vip.eval.aggregate_metrics_report.v2`;
- paired report: `vip.eval.paired_comparison_report.v2`;
- uncertainty report/config: `vip.eval.bootstrap_uncertainty_report.v2` / `vip.eval.bootstrap_config.v2`.

A version is part of every changed canonical digest projection. Legacy readers retain their historical behavior and cannot satisfy new authority checks through defaults or implicit upgrade. Keep the legacy synthetic evaluator's established behavior exactly under its historical schema/domain.

### 4.2 Public interface freeze

These are the exact public entrypoints at base `68a3ce9e83acf92f0414b6e5f939663c43a7e224`. Preserve their current signatures. Candidate mapping has no positional binding argument, and partition verification has no inventory argument. The future verifier/derivation APIs listed below are new APIs and do not alter these signatures:

```python
def map_candidate_to_movement_instances(
    candidate: Union[PointCandidateIdentity, VideoWindowCandidateIdentity],
    manifest: MovementAnnotationManifest,
    *,
    expected_manifest_digest: str,
) -> CandidateMappingResult: ...

def verify_partition_manifest_commitment(
    manifest: PartitionManifest,
    *,
    expected_input_commitment: str,
    expected_manifest_digest: str,
) -> bool: ...

def verify_metric_input_commitment(
    validated_input: QueryMetricInput, *, expected_commitment: str
) -> bool: ...

def compute_query_metrics(
    validated_input: QueryMetricInput,
    *,
    policy: MetricPolicy,
    expected_input_commitment: str,
) -> QueryMetricsResult: ...

def aggregate_query_metrics(results: tuple[QueryMetricsResult, ...]) -> AggregateMetricsReport: ...

def compute_paired_comparison(cases: tuple[PairedComparisonCase, ...]) -> PairedComparisonReport: ...

def bootstrap_paired_components(
    cases: tuple[PairedComparisonCase, ...],
    *,
    config: BootstrapConfig,
) -> BootstrapUncertaintyReport: ...
```

At this base, `verify_metric_input_commitment(validated_input: QueryMetricInput, *, expected_commitment: str) -> bool` takes an external expected commitment; `compute_query_metrics` takes `validated_input`, keyword-only `policy`, and keyword-only `expected_input_commitment`. The bootstrap function takes only cases and keyword-only `config`. The `expected_*` arguments shown above belong only to the exact base APIs that already have them. New independent expected values belong on new verification APIs and must never be populated from the object under validation. The new bootstrap authority is precommitted before result observation and binds population, per-metric policy, nominal partition, confidence, seed, resample count and minimum independent-component threshold.

Implement immutable, typed public records (frozen dataclasses or enums) for `CoordinateOriginAuthority`, judgment manifest, frozen-pool authority, `AssetMovementCrosswalk`/universe derivation output, `ArmIdentity`, `RankPrefixSupport`/completion receipt, `BootstrapAuthority`, and typed unobserved reasons. Constructor field names must follow the frozen semantic fields in §§2–3; no generic untyped metadata bag may stand in for authority. These are new, versioned outputs/APIs, not existing base interfaces:

```python
def verify_judgment_authorities(
    records: tuple[EvalJudgmentRecord, ...],
    manifest: JudgmentManifest,
    pool: FrozenJudgmentPool,
    *,
    expected_manifest_commitment: str,
    expected_pool_commitment: str,
) -> VerifiedJudgmentAuthorities: ...

def verify_movement_annotation_manifest(
    manifest: MovementAnnotationManifest,
    *,
    expected_manifest_digest: str,
) -> VerifiedMovementAnnotationManifest: ...

def verify_partition_manifest(
    manifest: PartitionManifest,
    *,
    expected_input_commitment: str,
    expected_manifest_digest: str,
) -> VerifiedPartitionManifest: ...

def derive_primary_metric_universe(
    verified_partition: VerifiedPartitionManifest,
    verified_annotation: VerifiedMovementAnnotationManifest,
) -> PrimaryMetricUniverse: ...
```

`verify_movement_annotation_manifest` is owned by `eval_contracts.py`. It validates the new annotation schema, recomputes the full canonical manifest projection (including unit payload digests, binding/unit origins and origin-authority commitments), and compares with the independently supplied `expected_manifest_digest`. It returns an immutable `VerifiedMovementAnnotationManifest` carrying the verified source manifest, schema identifier `vip.eval.verified_movement_annotation_manifest.v1`, and verified commitment; invalid input raises `ValueError`. A caller cannot create a trusted output merely by copying the manifest's stored digest. `verify_partition_manifest` is owned by `eval_partitions.py`; it returns `VerifiedPartitionManifest` (`vip.eval.verified_partition_manifest.v1`) only after validating the partition schema and independently checking expected input and recomputed manifest commitments; invalid input raises `ValueError`. `derive_primary_metric_universe` consumes only those verified outputs and returns versioned `PrimaryMetricUniverse` (`vip.eval.primary_metric_universe.v1`) with partition-derived membership and explicit member dispositions. These wrapper/output identifiers are new addendum contracts, not schemas observed in the base source.

The route-result receipt carries emitted rank count, requested search depth, declared ranking depth, independently supported prefix/cutoffs, eligible-universe digest and typed completion/truncation/exhaustion evidence. Do not equate these fields by assumption. Preserve original contiguous submitted ranks; mapping failures, duplicate movement credit and unknown/missing labels never compress positions.

### 4.3 Metric failure and cutoff semantics

- Reject rank gaps and duplicate rank positions before metric computation; never sort-and-repair or compress submitted ranks.
- Reject an execution marked `FAILED` or `UNEXECUTED` if it carries a success/exhaustion assertion or candidates. Preserve the failure status and reason as an unavailable result; do not convert it into an observed empty ranking, zero score, or successful report.
- For `FAILED` or `UNEXECUTED`, any attached prefix-support or exhaustion receipt is invalid for support; it cannot make any cutoff observed, even when no candidates are attached.
- `SUCCESS` alone proves neither prefix completeness nor exhaustion. A verified complete prefix of length P supports each requested cutoff K where P ≥ K.
- Valid, independently committed eligible-universe exhaustion may support a shorter result where fewer than K candidates exist. Status text alone is not evidence.
- `SUCCESS_TRUNCATED` supports cutoffs through the independently verified prefix length only.
- Evaluate each requested cutoff independently. If K=5 is unsupported but K=1 is supported, return the observed K=1 metric and `NOT_OBSERVED` for K=5 with a typed reason. Do not invalidate a separately supported cutoff or fill an unsupported cutoff with zero.
- Exhaustive Recall@K additionally requires complete relevance judgments over the eligible gallery and a known positive denominator; it does not require full search-universe exhaustion when the prefix and relevance conditions are independently established.
- Preserve legacy synthetic behavior exactly, including historical empty-success semantics, only within the historical schema/domain. New evidence-qualified behavior cannot leak into legacy interpretation.

### 4.4 Exclusive paths and sequence

The implementation execution owns exactly:

- `src/vip_fvs/eval_contracts.py`;
- `src/vip_fvs/eval_partitions.py`;
- `src/vip_fvs/eval_metrics.py`;
- `tests/vip_fvs/unit/test_eval_contracts.py`;
- `tests/vip_fvs/unit/test_eval_partitions.py`;
- `tests/vip_fvs/unit/test_eval_metrics.py`;
- `tests/vip_fvs/integration/test_eval_p6_contract_integration.py`;
- optionally `tests/vip_fvs/fixtures/eval_p6_synthetic.py`, only if shared by more than one suite.

No design/accepted plan, other code/test path, dataset, runner/provider, lockfile, config, external repository, generated asset, model or data path is writable. No other writer may own any listed path during this lane. Do not edit the accepted design or accepted plan.

Dependency/order DAG:

```
T1 eval_contracts: origin + annotation/identity + judgment/pool authorities
  -> T2 eval_partitions: committed challenge evidence + verified crosswalk + derived query/gallery universe
    -> T3.4 eval_metrics Task 4: route result/support and per-cutoff status behavior
      -> T3.5 eval_metrics Task 5: aggregate/report integrity
        -> T3.6 eval_metrics Task 6: paired scope/bootstrap authority
          -> T7 composed synthetic integration
            -> T8 focused verification and stop disposition
```

Tasks 4–6 are serialized in this single lane and single module. T1/T2 tests may be run when each owner task is complete. Do not start integration before T1, T2, and all of T3.4–T3.6 are green. P3 accepted VIDEO_WINDOW provenance/route outcomes are a separate hard dependency for any later route qualification and are unavailable in this grant.

## 5. Exact RED/GREEN commands and environment

Use only the already available cached project/user Python and pytest environment. **No install, sync, lockfile edit, registry/CDN access, or other network activity.** First select and record an existing environment where `python --version` and `pytest --version` succeed. If none is available, stop before RED and record the exact missing executable/environment; environment failure is not behavioral RED.

Task-specific RED tests (run before changing the owning implementation):

```sh
pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k 'temporal_mapping_requires_committed_origin_authority_on_both_sides or rational_convertibility_without_origin_compatibility_is_rejected or annotation_digest_commits_unit_and_binding_origin_and_origin_authority or movement_identity_changes_when_coordinate_origin_changes or default_only_legacy_origin_cannot_map_candidate or origin_authority_scope_mismatch_is_incompatible or mapping_requires_external_expected_annotation_commitment or judgment_manifest_verifier_rejects_content_tamper or frozen_judgment_pool_verifier_rejects_membership_tamper or judgment_authority_verifier_rejects_external_expected_commitment_mismatch'
pytest -q tests/vip_fvs/unit/test_eval_partitions.py -k 'partition_verifier_recomputes_content_and_compares_external_expected_values or partition_manifest_projects_direct_challenge_relation_provenance or challenge_evidence_never_changes_primary_membership_or_judgments or partition_fingerprint_rejects_non_ascii_hex_syntax or metric_universe_is_derived_from_verified_partition_and_annotation_crosswalk or primary_metric_crosswalk_rejects_post_commit_asset_source_occurrence_movement_tamper_before_metric_input'
pytest -q tests/vip_fvs/unit/test_eval_metrics.py -k 'declared_depth_does_not_establish_cutoff_support or supported_prefix_accepts_complete_k_prefix_or_proven_short_exhaustion or status_enum_alone_does_not_prove_exhaustion or emitted_candidate_count_is_distinct_from_unique_movement_count or result_status_cutoff_acceptance_matrix or evidence_qualified_cutoff_requires_prefix_or_valid_short_exhaustion or success_response_alone_does_not_establish_prefix_completeness or exhaustion_receipt_rejects_unbound_or_incomplete_universe or exhaustive_recall_at_k_requires_complete_gallery_judgments_and_positive_denominator_without_full_search_exhaustion or aggregate_reports_per_metric_denominators_and_unobserved_reasons or confirmed_no_positive_requires_complete_gallery or exhaustive_recall_requires_all_gallery_judgments or no_observed_population_returns_not_observed_not_zero or paired_uncertainty_requires_matching_case_component_and_scope or bootstrap_uses_shared_component_draws_and_query_weighted_estimand or insufficient_components_reports_typed_not_observed_reason or bootstrap_authority_is_precommitted_before_results or minimum_components_applies_per_metric_eligible_paired_population or bootstrap_preserves_sampled_component_multiplicity_and_query_weighting or paired_report_does_not_substitute_nominal_partition_population'
```

For each task, GREEN means the full owning suite passes after its implementation; do not label the initial RED chronological proof if an environment failure prevented it. Exact GREEN commands:

```sh
pytest -q tests/vip_fvs/unit/test_eval_contracts.py
pytest -q tests/vip_fvs/unit/test_eval_partitions.py
pytest -q tests/vip_fvs/unit/test_eval_metrics.py
pytest -q tests/vip_fvs/integration/test_eval_p6_contract_integration.py
pytest -q tests/vip_fvs/unit/test_eval_contracts.py tests/vip_fvs/unit/test_eval_partitions.py tests/vip_fvs/unit/test_eval_metrics.py tests/vip_fvs/integration/test_eval_p6_contract_integration.py
git diff --check
```

The first three full-suite commands are run in dependency order after their corresponding RED/implementation work. The integration and combined commands run only after all dependencies are green. Report exact command/outcome/environment; synthetic tests establish contract/control-flow behavior only.

The four named F119-01 tests are mandatory RED/GREEN gates in the `eval_contracts.py` and `eval_partitions.py` owning suites regardless of broader selectors. Run their focused GREEN commands after each owner implementation:

```sh
pytest -q tests/vip_fvs/unit/test_eval_contracts.py -k 'judgment_manifest_verifier_rejects_content_tamper or frozen_judgment_pool_verifier_rejects_membership_tamper or judgment_authority_verifier_rejects_external_expected_commitment_mismatch'
pytest -q tests/vip_fvs/unit/test_eval_partitions.py -k 'primary_metric_crosswalk_rejects_post_commit_asset_source_occurrence_movement_tamper_before_metric_input'
```

Integration tamper tests remain additional end-to-end checks.

## 6. Stop boundaries and disposition

Stop this lane after the authorized model-free closure, exact-path audit, and required independent review handoff. Keep final P6 integration qualification **HELD** and P6-T4 **NOT ACTIVATED**.

Do not execute or represent as complete:

- P3 route qualification, real route execution, or VIDEO_WINDOW outcome simulation;
- T4 or any Gate promotion;
- model/provider inference, downloads, archive/source data access, data admission, cloud or external service requests;
- package installation, environment synchronization, lock/config change;
- canonical-main integration or force push.

If a required contract cannot be implemented within the frozen public interfaces and exclusive paths, record the exact `UNPLANNED_SHARED_SURFACE`, consumers and proposed contract delta; stop that dependent work rather than silently widening ownership. Do not manufacture a fourth digest authority from an object under test. Final evidence must distinguish synthetic contract proof from route quality, human relevance, production readiness or qualification.

## 7. Unresolved design ambiguities retained

This execution freezes the implementation contract but does not adjudicate these later evidence/policy questions from the accepted design: admissible real-source evidence for coordinate-origin assertions; the collision-free migration/crosswalk policy for legacy movement IDs; who supplies independently expected roots for any separately authorized real evaluation; P3's concrete route-result/exhaustion fields before its accepted contract exists; and the minimum independent-component policy if later authority changes it. Until then, refuse or return typed `NOT_OBSERVED`; do not guess.
