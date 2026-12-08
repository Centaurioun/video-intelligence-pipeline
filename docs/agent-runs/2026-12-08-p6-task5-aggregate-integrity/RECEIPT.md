# VIP07-P6-TASK5-R119 Receipt

- **Run/lane:** `VIP07-P6-TASK5-R119`
- **Authority:** Architect Ruling 133 lane grant; Ruling 119 execution addendum §§3.1–3.2, 4.1–4.4.
- **Base:** `ae86519d2b53565aac23825e3be05acf905aa8c9` (tree `ba58a692e63d52a2bba7ca8e22c591fa4600c89d`)
- **Branch:** `codex/vip07-p6-task5-metrics-r119`
- **Write scope:** `src/vip_fvs/eval_metrics.py`, `tests/vip_fvs/unit/test_eval_metrics.py`, and this receipt only.

## Changes

- Added `ArmIdentity` with the four permitted query-modality/target-representation pairs. The default identity is explicitly synthetic and does not assert route execution. Input commitments and comparison scopes include the arm identity.
- Aggregate compatibility now checks the shared metric scope and full arm identity. Query-specific case, gallery, pool, and relevance commitments remain attached to each ordered query result, rather than requiring those naturally query-varying values to be equal across an evaluation.
- Added per-metric aggregate numerator, denominator, observed/unobserved counts, typed reason counts, and `OBSERVED`/`NOT_OBSERVED` values. Strict population class counts are explicit.
- Added canonical query-result and aggregate-report digests. `verify_query_metrics_result` and `verify_aggregate_report` compare recomputed projections to independently supplied expected digests. Ordered query-result digests, report membership, and metric values are included in the report projection; retaining an expected digest after content mutation fails verification.
- Versioned the extended comparison scope as `vip.eval.comparison_scope.v2`, query results as `vip.eval.query_metrics_result.v2`, and aggregate reports as `vip.eval.aggregate_metrics_report.v2`.
- Preserved `UNKNOWN` as distinct from judged labels, confirmed-no-positive only with complete eligible-gallery judgments, exhaustive recall only with complete judgments and a positive denominator, and empty observation populations as `NOT_OBSERVED` rather than zero.

## Verification

- Environment: existing cached `/Users/yusuf/.codex/envs/pr258-final-py314/bin/python`, Python 3.14.9, pytest 8.3.3, NumPy 2.5.4; `PYTHONPATH=src:experiments`. No install, environment sync, or network use.
- Before implementation, the accepted selector names found no Task 5 tests in the owning test file (`39 deselected`); four pre-existing behavioral cases passed when initially added. Therefore chronological behavioral RED for the new report-integrity fields is **NOT_OBSERVED**.
- Focused Task 5 tests after implementation: `6 passed, 39 deselected`.
- Owning unit suite: `45 passed`.
- `git diff --check`: passed.

## Scope limitations and status

- The current `QueryMetricInput` contract carries evaluation domain, track, annotation version, judgment manifest ID, gallery and pool membership, metric policy, partition class, and arm identity. It does not carry the independently verified partition manifest/commitment, annotation identity schema/commitment, query-population commitment, judgment-manifest schema/content commitment, or component/leakage assignment commitment listed in addendum §3.1. Task 5 binds all available input and result fields, but complete cross-manifest scope binding remains **NOT_OBSERVED / unresolved shared-surface dependency**; no substitute roots were fabricated.
- Query-level expected digests are supported by an independent verifier, but the caller must retain and supply those expected roots. The aggregate verifier likewise requires an externally held expected report commitment.
- Evidence is synthetic contract/control-flow only. This does not qualify a route, model, retrieval quality, human relevance, P6 integration, or T4. P6 integration remains **HELD** and T4 **NOT ACTIVATED**.

## Problem IDs

- No repository Problem ID created. The missing cross-manifest scope inputs are documented above for coordinator disposition; this lane did not edit shared contracts or broaden its write set.
