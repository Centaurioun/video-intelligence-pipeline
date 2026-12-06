# Task 079 Source-to-Test Acceptance Matrix

| Finding | Status | Source (`src/vip_fvs/eval_metrics.py`) | Tests (`tests/vip_fvs/unit/test_eval_metrics.py`) |
| :--- | :--- | :--- | :--- |
| `F79-01` Judgment completeness & populations | `IMPLEMENTED_AND_VERIFIED` | `_ACTUAL_JUDGMENT_LABELS`, `gallery_complete` | `test_explicit_unknown_does_not_establish_complete_gallery` |
| `F79-02` Frozen judgment pool enforcement | `IMPLEMENTED_AND_VERIFIED` | `QueryMetricInput.__post_init__` | `test_judgment_outside_frozen_pool_is_refused` |
| `F79-03` Ranking depth & policy integrity | `IMPLEMENTED_AND_VERIFIED` | `SUCCESS_TRUNCATED`, `policy_digest`, `compute_query_metrics` | `test_truncated_ranking_does_not_establish_unavailable_cutoff_metrics`, `test_calculation_rejects_policy_mismatch`, `test_metric_commitment_changes_on_policy_k_values_mutation` |
| `F79-04` Paired comparison compatibility | `IMPLEMENTED_AND_VERIFIED` | `ComparisonScope`, `PairedComparisonCase.__post_init__` | `test_paired_comparison_refuses_different_gallery_universes` |
| `F79-05` Aggregate & bootstrap contracts | `IMPLEMENTED_AND_VERIFIED` | `AggregateMetricsReport`, `BootstrapConfig`, `bootstrap_paired_components` | `test_bootstrap_preserves_query_weighted_estimand_on_unequal_components` |
| `F79-06` Synthetic-only & commitment verification | `IMPLEMENTED_AND_VERIFIED` | `EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION`, `expected_input_commitment` | `test_metric_engine_refuses_real_evaluation_domain`, `test_metric_engine_refuses_stale_expected_commitment` |
