# Task 077 Source-to-Test Acceptance Matrix

| Finding | Status | Source | Tests |
| :--- | :--- | :--- | :--- |
| `F77-01` Universal evaluation authorization | `IMPLEMENTED_AND_VERIFIED` | `build_eval_partitions` challenge loop | `test_challenge_rejects_missing_query_rights`, `test_challenge_rejects_missing_gallery_rights`, `test_challenge_rejects_ineligible_participants` |
| `F77-02` Complete authoritative partition commitment | `IMPLEMENTED_AND_VERIFIED` | `PartitionInventory.input_commitment`, `PartitionManifest.manifest_digest`, `verify_partition_manifest_commitment` | `test_partition_commitment_changes_on_source_revision_mutation`, `test_partition_commitment_binds_exception_reason_without_pair_change`, `test_partition_manifest_rejects_stale_expected_commitment` |
| `F77-03` Unresolved lineage propagation | `IMPLEMENTED_AND_VERIFIED` | `missing_parent` buckets + `unresolved_components` | `test_unresolved_lineage_propagates_to_affected_component`, `test_shared_missing_parent_relationship_is_preserved` |
| `F77-04` Challenge definition integrity | `IMPLEMENTED_AND_VERIFIED` | `ChallengeDefinition`, `unavailable_challenges` | `test_same_source_alone_does_not_establish_temporal_challenge`, `test_challenge_refuses_self_pair_and_duplicate_definition` |
| `F77-05` Strict inventory & fingerprint validation | `IMPLEMENTED_AND_VERIFIED` | `PartitionInventory.__post_init__`, `_validate_hex_fingerprint` | `test_inventory_refuses_duplicate_supplemental_records`, `test_single_malformed_fingerprint_is_refused_before_comparison` |
