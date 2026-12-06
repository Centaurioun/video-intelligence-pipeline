# Task 076 Source-to-Test Acceptance Matrix

| Requirement | Status | Source | Tests |
| :--- | :--- | :--- | :--- |
| `T2-01` Validated inventory boundary | `IMPLEMENTED_AND_VERIFIED` | `PartitionInventory`, `SupplementalLineageRecord` | 5/5 tests in `test_eval_partitions.py` |
| `T2-02` Complete connected-component leakage graph | `IMPLEMENTED_AND_VERIFIED` | `build_eval_partitions` + `gate0.split.relation_components` | 16/16 tests (incl. 9-axis parametrization) |
| `T2-03` Primary group-disjoint evaluation | `IMPLEMENTED_AND_VERIFIED` | `build_eval_partitions`, `QuarantineReason` | 11/11 tests (incl. 5-field missing-group parametrization) |
| `T2-04` Explicit challenge partition governance | `IMPLEMENTED_AND_VERIFIED` | `ChallengeDefinition`, `EvalPartitionName` | 7/7 tests |
| `T2-05` Versioned near-duplicate policy | `IMPLEMENTED_AND_VERIFIED` | `NearDuplicatePolicy`, `hamming_distance_hex` | 4/4 tests |
| `T2-06` Frozen partition manifest | `IMPLEMENTED_AND_VERIFIED` | `PartitionManifest`, `digest_json` | 6/6 tests |
