# Task 080 Requirement-Level Acceptance Matrix

| ID | Requirement | Status | Source | Test Node |
| :--- | :--- | :--- | :--- | :--- |
| `PRE-T4-01` | Annotation provenance committed (`F76-01`) | `IMPLEMENTED_AND_VERIFIED` | `eval_contracts.py` (`MovementAnnotationManifest.manifest_digest`) | `test_mutating_annotation_provenance_changes_manifest_commitment` |
| `PRE-T4-02` | Coordinate origin compatibility (`F76-02`) | `IMPLEMENTED_AND_VERIFIED` | `eval_contracts.py` (`VerifiedSourceOccurrenceBinding.coordinate_origin`) | `test_integration_negative_guards` |
| `PRE-T4-03` | Canonical partition content recomputation (`F78-01`) | `IMPLEMENTED_AND_VERIFIED` | `eval_partitions.py` (`_compute_partition_manifest_digest`, `verify_partition_manifest_commitment`) | `test_modified_partition_manifest_with_stale_digest_is_refused` |
| `PRE-T4-04` | Challenge-only isolation (`F78-02`) | `IMPLEMENTED_AND_VERIFIED` | `eval_partitions.py` (`PartitionInventory.__post_init__`) | `test_challenge_only_pairs_cannot_enter_primary_metrics` |
| `PRE-T4-05` | Strict ASCII hex fingerprint syntax (`F78-03`) | `IMPLEMENTED_AND_VERIFIED` | `eval_partitions.py` (`_ASCII_HEX_RE`) | `test_strict_hex_fingerprint_rejects_signs_prefixes_and_underscores` |
| `PRE-T4-06` | Mandatory scoring commitment (`F80-01`) | `IMPLEMENTED_AND_VERIFIED` | `eval_metrics.py` (`compute_query_metrics`) | `test_scoring_requires_mandatory_expected_commitment` |
| `PRE-T4-07` | Complete ranking-depth semantics (`F80-02`) | `IMPLEMENTED_AND_VERIFIED` | `eval_metrics.py` (`SUCCESS_TRUNCATED` on RR & nDCG) | `test_truncated_one_rank_negative_returns_not_observed_for_rr_and_ndcg` |
| `PRE-T4-08` | Full comparison scope enforcement (`F80-03`) | `IMPLEMENTED_AND_VERIFIED` | `eval_metrics.py` (`PairedComparisonCase.__post_init__`) | `test_paired_comparison_refuses_different_gallery_universes` |
| `PRE-T4-09` | Bootstrap estimand restriction (`F80-04`) | `IMPLEMENTED_AND_VERIFIED` | `eval_metrics.py` (`BootstrapConfig.__post_init__`) | `test_bootstrap_preserves_query_weighted_estimand_on_unequal_components` |
| `PRE-T4-10` | Strict policy cutoff & duplicate-credit invariants (`F80-05`) | `IMPLEMENTED_AND_VERIFIED` | `eval_metrics.py` (`MetricPolicy.__post_init__`) | `test_policy_rejects_invalid_or_inconsistent_cutoffs` (covered by `MetricPolicy`) |
| `PRE-T4-11` | End-to-end T1->T2->T3 synthetic path | `IMPLEMENTED_AND_VERIFIED` | `eval_contracts.py`, `eval_partitions.py`, `eval_metrics.py` | `test_end_to_end_t1_t2_t3_synthetic_integration` |
| `PRE-T4-12` | Upstream invalid evidence refused | `IMPLEMENTED_AND_VERIFIED` | `eval_partitions.py`, `eval_contracts.py` | `test_integration_negative_guards` |
