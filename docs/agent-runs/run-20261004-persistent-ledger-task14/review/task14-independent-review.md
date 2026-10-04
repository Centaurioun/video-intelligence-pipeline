# Task14 independent adversarial review

Run/lane: `vip-ledger-task14/review`

Reviewed candidate: `dde490c9524706d30286ff7c07b5ae1c17bf72b0`

Base: `d888ddbed37eada58bfdf041295f02afdef4d9fd`

Disposition: **ACCEPT — no findings.** Review was limited to the three assigned test files, their relevant fixtures, the Task14 plan, and the implementation evidence. No product, Atlas, registry, ledger, schema, fixture, or test files were edited.

## Coverage audit

| Required case | Evidence and asserted disposition |
|---|---|
| Missing intermediate edge | `test_missing_v1_to_v2_edge_refuses_v3_edge` re-digests the edited ledger and expects `ledger_edge_missing`. |
| Wrong predecessor fingerprint | `test_edge_predecessor_must_equal_previous_result` re-digests and expects `ledger_predecessor_mismatch`. |
| Wrong producer task | `test_wrong_producer_task_or_candidate_commit_is_rejected` expects `ledger_candidate_commit_invalid`. |
| Wrong candidate commit | Same test expects `ledger_candidate_commit_invalid` after binding B02 to B01's commit. |
| Candidate/source blob mismatch | `test_edge_rejects_candidate_tree_or_source_blob_mismatch` expects `ledger_source_blob_mismatch`; re-digested V2/V3 forgery cases independently assert the same immutable blob failure. |
| Wrong dependency generation | `test_wrong_dependency_commit_or_overlay_blob_is_rejected` checks wrong dependency head and overlay blob; `test_ancestor_without_exact_dependency_pin_is_rejected` checks absence. |
| Non-ancestor successor | `test_nonancestor_successor_is_rejected_even_when_its_blob_matches` expects `ledger_candidate_ancestry_invalid`. |
| Mutable-ref-only producer | `test_edge_rejects_mutable_candidate_ref` uses `main` and expects `ledger_candidate_commit_invalid`. |
| Duplicate competing successor | `test_competing_successors_from_one_predecessor_fail_closed` expects `ledger_competing_successor`. |
| Invalid digest | `test_validator_rejects_stale_current_ledger_digest` expects `ledger_digest_mismatch`; re-hashed mutations separately show semantic checks are reached. |
| Forged V2 and V3 | Parametrized `test_rehashed_forged_result_still_must_match_immutable_candidate_blob` covers both ordinals, expects `ledger_source_blob_mismatch`, and excludes digest mismatch. |
| Registry not chain tip | `test_valid_v3_ledger_with_v1_registry_refuses_with_tip_mismatch` in contract tests and `test_valid_v3_ledger_with_current_v1_registry_fails_closed_with_tip_mismatch` in Atlas verification exercise the current V1 pointer against V3 history. |
| Historical and current controls | Preflight tests preserve B01/B02 V1 launches, reject V1/V2 downstream consumers as dirty, and accept reconciled V3; Atlas tests preserve historical producer inputs and stale-consumer refusal. |
| Coordinated ledger/registry rewrite | Atlas verification and launch preflight each begin with a passing V3 control, set ledger result, registry, Atlas pointer, and applicable consumer fingerprint to one forged value, re-hash the ledger, and assert `ledger_source_blob_mismatch` without digest mismatch. Both inspect the pinned candidate commit's actual source blob and confirm it remains the original V3 blob. |

The fixtures use real temporary Git repositories and object inspection; the reviewed attacks do not mock Git object evidence. The coordinated attacks assert the intended immutable-history failure, so unrelated digest or consumer-fingerprint failures do not mask the finding.

## Checks

Command:

```text
PYTHONPATH=src:scripts:.:/private/tmp/vip-ledger-task01-jsonschema-venv/lib/python3.14/site-packages /Users/yusuf/.venvs/video-intelligence-pipeline-gate1-pytest833/bin/python -m pytest -q tests/scripts/test_remaining_work_contracts.py tests/scripts/test_verify_remaining_work_atlas.py tests/scripts/test_preflight_remaining_work_launch.py
```

Result: **186 passed in 117.87s**. Candidate diff check: `git diff --check d888ddbed37eada58bfdf041295f02afdef4d9fd..dde490c9524706d30286ff7c07b5ae1c17bf72b0` passed.

## Findings

None.
