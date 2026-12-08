# VIP07 P6 Task6 R139 Independent Review

## Binding and disposition

- Run/lane: `VIP07-P6-TASK6-R139-REVIEW-20261208`
- Candidate: `1a147de615e742409e5a5292f392080566e54f6e`
- Candidate tree: `a223a327184fc397c15cd40904bdcebd0dfc0eab`
- Parent/base: `a1e8febd1c31a92966af6fc1a3aae6dcb37c038a`
- Review branch: `codex/vip07-p6-task6-r138-review-20261208`
- Disposition: **NOT_READY**

The static review found an authority downgrade that bypasses the shared validator, plus an authority/scope comparison omission. These affect both paired comparison and bootstrap because they call the same validator. No implementation edits or tests were made.

## Findings

### R1 — Evidence-qualified results can be downgraded to the legacy bypass

`_validate_authority_bound_paired_population` decides whether to validate authority using only `authority_binding_required` or the simultaneous presence of `comparison_scope.partition_commitment` and `comparison_scope.query_population_commitment` (`src/vip_fvs/eval_metrics.py:1220–1232`). If all these markers are removed or reset, the function returns at `1230–1232` under the comment “Preserve the historical synthetic schema behavior.” That also bypasses complete ordered population, query judgment/pool, and component checks. `bootstrap_paired_components` separately requires a `BootstrapAuthority` only when `authority_binding_required` is true (`1447–1448`), so the same downgrade reaches legacy bootstrap without precommitted authority.

Static probe: starting from authority-backed `QueryMetricsResult` instances, callers can use dataclass replacement to set `authority_binding_required=False`, `authority_binding=None`, and blank both `partition_commitment` and `query_population_commitment` in both arms’ scopes. Keep each pair’s remaining shared fields equal and supply cases in a strict subset or with caller-selected components. The validator's evidence predicate becomes false and does not inspect retained authority-like fields. No signature or immutable provenance distinguishes these results from historical synthetic outputs. The explicitly requested flag-removal/downgrade case is therefore not refused.

**Required repair:** derive the evidence-qualified mode from an immutable, schema-bound authority token/result provenance that cannot be caller-downgraded, or fail closed for comparison-scope v2 / evidence-qualified result schemas. Once evidence qualification is indicated, missing required roots or bindings must raise rather than select legacy behavior. Add paired and bootstrap regression cases that remove each flag/root and attempt subset/component substitution.

### R2 — Verified asset-derived gallery scope is not compared with the result scope

The validator reverifies the partition, annotation and derived `PrimaryMetricUniverse`, but never uses the returned `universe` to check each result's `ordered_gallery_ids` or `gallery_universe_digest` (`1220–1297`). It checks partition/annotation/query-population/component commitments and per-query judgment/pool roots, but two arms with identically altered gallery fields can still pass `PairedComparisonCase`'s shared-scope equality and the shared validator. The result's query commitment is then freshly calculated over the altered result; no independent expected query-result root is available to this function.

**Required repair:** compare every scope field that should follow from verified partition/annotation authority against freshly derived values, including gallery identity/order and the partition manifest identity; ensure query-result commitments are checked against independently retained expected roots when consumed by paired/bootstrap APIs. Add matched-arm mutation cases so simple cross-arm equality cannot mask an authority mismatch.

### R3 — Paired and bootstrap report commitments have no recomputing verifier

`verify_aggregate_report` recomputes an aggregate projection (`1049–1060`), but the module exposes no corresponding verifier for `PairedComparisonReport` or `BootstrapUncertaintyReport`. Both constructors assign a commitment, but downstream code cannot ask this module to recompute it and compare against an independently held expected commitment. This leaves the report-integrity property weaker than Task5's explicit verification boundary and R119 §§3.1–3.2's stated verifier requirement.

**Required repair:** add verification functions that recompute canonical paired/bootstrap report projections from actual report contents, compare to a caller-held expected digest, and cover tampering of observed/excluded membership, query/component IDs, interval/configuration, arm identity and input result commitments.

## Required Task6/Ruling139 coverage review

The seven Task6 tests listed by the accepted plan are present: `test_paired_uncertainty_requires_matching_case_component_and_scope`, `test_bootstrap_uses_shared_component_draws_and_query_weighted_estimand`, `test_insufficient_components_reports_typed_not_observed_reason`, `test_bootstrap_authority_is_precommitted_before_results`, `test_minimum_components_applies_per_metric_eligible_paired_population`, `test_bootstrap_preserves_sampled_component_multiplicity_and_query_weighting`, and `test_paired_report_does_not_substitute_nominal_partition_population` (`tests/vip_fvs/unit/test_eval_metrics.py:817–935`). Static inspection supports shared draws, query weighting, multiplicity preservation, per-metric thresholds, explicit unavailability, and nominal-versus-eligible reporting for ordinary inputs. The Ruling139 tests are also present at `970–1046`: forged nonempty component, component substitution, strict subset, reordered/duplicate/substituted population (parameterized), mismatched judgment/pool authority, unavailable observations, and per-metric component thresholds. The remediation receipt reports nine R139 cases passing.

Those tests do not cover the downgrade in R1, matched-arm derived-gallery mutation in R2, or report tampering via independently held report digests in R3. The existing positive-path assertions do not close those gaps.

## Governing material and limits

Reviewed the accepted Task6 plan (`af183bb5f9bde03a5c09452488fd36bb90a602af`, Task6), R119 addendum (`289e129be6139dd7578714b6f8fefd5913369d54`, §§3–5), candidate source/tests and R138 receipt. Ruling136/138/139 ruling text was not present in the checked-out candidate's tracked docs or commit subjects available locally; the requested Ruling139 scenarios were assessed from the handoff and tests/receipt. This does not affect the concrete code-path findings above, but limits direct clause-by-clause attribution to those rulings.

No tests were rerun: static control-flow inspection reproduced the bypass condition directly, and running a test is not needed to establish it. The implementation receipt's local synthetic test results were not independently repeated; no route, real media, model/provider, integration, production or Gate qualification was performed.
