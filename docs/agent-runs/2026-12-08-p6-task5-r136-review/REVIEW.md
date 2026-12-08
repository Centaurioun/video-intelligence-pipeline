# VIP07 P6 Task5 Ruling136 Independent Review

## Disposition

`READY_FOR_P6_TASK5_CANDIDATE_ADJUDICATION`

No blocking defect was found in the scoped candidate. This is a technical review disposition for candidate adjudication only; it does not admit or integrate the candidate, activate Task6, or qualify any real-media, route, model, retrieval-quality, production, or Gate behavior.

## Candidate and review binding

- Candidate: `a1e8febd1c31a92966af6fc1a3aae6dcb37c038a`
- Tree: `f71dc5858f59f7fe3c7f14e126c746e266b5f3a8`
- Parent/base: `6325c526ac1031d69ac408e982f65c1dcb683d1e`
- Accepted Task4 dependency: `ae86519d2b53565aac23825e3be05acf905aa8c9`
- Review branch: `codex/vip07-p6-task5-r136-review-20261208`
- Candidate signature: verified locally with `git verify-commit`.
- Candidate delta: exactly `docs/agent-runs/2026-12-08-p6-task5-aggregate-integrity/RECEIPT.md`, `src/vip_fvs/eval_metrics.py`, and `tests/vip_fvs/unit/test_eval_metrics.py`.
- The review checkout was clean at the candidate before memo creation. No candidate source or test files were changed.

## Review findings

- `MetricAuthorityBinding` carries token-backed partition and annotation authorities, separately supplied expected partition input/manifest roots, annotation root, and per-query judgment/pool roots. Both initial binding and aggregate-time validation rerun the upstream verifiers and derive `PrimaryMetricUniverse` afresh. A supplied universe is compared by full dataclass content to the freshly derived value (`eval_metrics.py:287-334, 544-559`).
- The binding checks ordered primary query asset IDs against singleton query-specific judgment pools/manifests; verifies each judgment record set and pool against its independent roots; requires one mapped movement for each query asset; and binds the exact query records and pool for the current query. Gallery and pool membership are checked against the derived primary universe (`eval_metrics.py:560-603`). T2 derives the crosswalk from the verified partition/annotation pair, producing one entry per distinct partition asset (`eval_partitions.py:439-518`).
- Scope construction commits the whole ordered authority set into the population commitment, while retaining each query’s manifest, pool, relevance, and evaluation-case values in the separate query-case projection. Result commitments include both the query-case projection and result values; arm identity remains separately projected (`eval_metrics.py:236-282, 978-1010`).
- Aggregation re-verifies authorities, requires every result’s query ID to bind to the corresponding query-specific judgment/pool and derived gallery/component assignment, compares population scope while permitting the query-varying manifest/pool values, and rejects duplicate, missing, extra, or reordered query IDs (`eval_metrics.py:1062-1122`). It aggregates observed values across the complete result tuple, so failed/unexecuted results remain represented and unavailable metrics retain their `NOT_OBSERVED` status.
- The new tests exercise a positive two-query aggregate with distinct manifests and pools; rejection of missing/reordered populations; forged universe, independent-root, judgment, pool, gallery, and component-scope substitutions; and existing legacy metric, report-integrity, arm-identity, and unavailable/unexecuted behavior (`test_eval_metrics.py:477-498, 501-587, 895-910`). The receipt reports 57 passing tests and records synthetic-only limits. I inspected the receipt and tests but did not rerun tests because the review request said reruns were optional unless needed.
- Public function signatures and legacy behavior appear preserved in the candidate diff. The changed implementation does not add Task6 behavior.

## Limits

This review inspected the exact signed candidate and its local tests/receipt. Test outcomes are receipt-reported, not independently rerun here. All reported evidence is synthetic contract/control-flow evidence; no real-media, route, model, retrieval quality, P6 integration, Task6, production, or Gate qualification is implied.
