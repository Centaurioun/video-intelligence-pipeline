# VIP07 P6 Task 5 scope review

- **Run/lane:** `VIP07-P6-TASK5-SCOPE-REVIEW-135`
- **Candidate:** `6325c526ac1031d69ac408e982f65c1dcb683d1e`
- **Tree:** `d14a7994f3fd163c8db5d7ae1c83333d385fe206`
- **Parent:** `5905313fd915ce40d61ccefcc00ec44e0f7b077a`
- **Branch:** `codex/vip07-p6-task5-scope-repair-20261208`
- **Disposition:** **NOT READY** for P6 Task5 candidate adjudication.

## Identity and scope

The assigned checkout is the requested repository and is clean at the exact candidate commit/tree and parent. `git verify-commit` reports a good RSA signature for the commit. The candidate changes only `RECEIPT.md`, `src/vip_fvs/eval_metrics.py`, and `tests/vip_fvs/unit/test_eval_metrics.py`, consistent with the Task5 source/test/receipt boundary. This review adds only this unique review memo. No tests were run and no source was changed.

## Findings

### High — several claimed scope roots are not independently verified at the metric boundary

`QueryMetricInput.__post_init__` checks that partition and annotation expected/verified strings are SHA-256-shaped and equal (`src/vip_fvs/eval_metrics.py:346-356`), but both values are ordinary constructor inputs. It does not consume `VerifiedPartitionManifest`, `VerifiedMovementAnnotationManifest`, or `PrimaryMetricUniverse`, nor recompute those manifest commitments. The upstream verifiers do perform independent expected-root and content checks (`src/vip_fvs/eval_partitions.py:396-436`, `src/vip_fvs/eval_contracts.py:455-467`), but no Task5 call path binds their typed outputs to these fields; the available integration caller constructs `QueryMetricInput` directly (`tests/vip_fvs/integration/test_eval_p6_contract_integration.py:116-120`). Consequently, a caller can set each expected/verified pair to the same invented hash and receive an evidence-schema input that passes these checks.

The judgment-content and component/leakage assignment roots are only checked for hash syntax (`eval_metrics.py:346-352`); neither has a separate expected root, and neither is recomputed from a judgment manifest or component assignment. The query-population root is recomputed from `ordered_query_ids` (`359-360`), but the query list itself has no independent expected root. Thus these values are committed into later result/report digests, but the digest proves only that the supplied values stayed unchanged; it does not establish that the values came from the governing manifests/content.

**Impact:** the requested “required and verified rather than fabricated from input” condition is not met for the independently anchored partition, annotation, judgment, and component/leakage roots. Report integrity cannot repair this provenance gap because it faithfully commits the unverified scope values.

### Medium — ordered query membership is not bound to the per-query set

The evidence input requires `ordered_query_ids` to include the current `query_id` (`eval_metrics.py:357-358`), then commits that list (`359-360`). It does not establish that the result set supplied to `aggregate_query_metrics` contains exactly those ordered query IDs: aggregation checks only duplicate `(evaluation_case_id, query_id)` identities (`884-887`). A caller can therefore aggregate a strict subset or add a different query set while preserving the same claimed query-population commitment in each input. The report commits the per-result sequence and the copied shared scope (`934-940`), so the report digest is internally stable, but it does not enforce completeness/order agreement with the committed population.

## Checks that passed within scope

- Aggregate compatibility compares the complete shared-scope projection and requires one arm identity throughout (`eval_metrics.py:879-885`).
- Paired comparison requires the complete shared scope to match while retaining each result's own `arm_identity` (`969-973`); the new test exercises distinct arms (`tests/vip_fvs/unit/test_eval_metrics.py:414-430`).
- Query result and aggregate report projections include scope, ordered result commitments, metrics, and arm identity; their verifiers recompute against an externally supplied expected digest (`856-875`, `830-853`).
- Existing metric computation and aggregation paths retain typed metric values and `NOT_OBSERVED` states; this candidate does not alter their calculation rules. No runtime behavior was exercised in this read-only review.
- Metric policy digest includes cutoffs/depth/tie/dedup policy through `MetricPolicy.policy_digest` (`src/vip_fvs/eval_metrics.py:105-124`).

## Limits and authority availability

The checkout contains the Task5 and Task4 receipts and the relevant partition/annotation verifier implementations. It does not contain the text of Ruling 119 §§3.1–3.2 or Ruling 125, so this memo evaluates against the review packet's stated scope checklist and the candidate's own receipt. The receipt accurately labels the evidence synthetic and leaves route/data/retrieval/P6/T4 qualification open. No Task6, production, integration, or Gate conclusion is made here.
