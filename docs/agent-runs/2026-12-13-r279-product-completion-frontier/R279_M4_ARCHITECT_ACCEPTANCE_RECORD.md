# R279 M4 Architect Acceptance Record

**Disposition:** `ACCEPTED_FOR_CONTROLLED_ASSEMBLY`

**Controlled integration:** `AUTHORIZED`

The Principal Architect accepted the exact M4 successor for controlled assembly in the authoritative R279 Architect conversation on 2026-12-13. This record captures the accepted source candidate and the bounded qualification reconciliation performed during assembly.

## Exact accepted candidate

- Accepted SHA: `72c45845ee05832172012cf66033deb8a6c50dd8`
- Accepted tree: `b143bcaa908d77963b155b63aabef6835e9439d2`
- Accepted base: `be1e81fb94470cb27c0f22c711a8963fca83905a`
- Candidate branch: `codex/vip-r279-m4-trusted-cli-20261213`
- M4 paths: `src/vip_fvs/cli_personal_local_library.py`, its two integration test files, and `docs/INDEX.md` only.
- Feature review: `APPROVE`, static review of the exact candidate; reviewer did not run tests. Earlier c7 `NEEDS_WORK` history and the Architect's reachability ruling are preserved in the execution record.

## Original combined qualification evidence and reconciliation

The existing Controller terminal record attributes **260 passed in 8.28s** to the exact accepted candidate using the registered CPython 3.13.18 runtime and candidate-worktree imports. The original pytest command, selected file list, and collected identities could not be recovered from the available terminal record or repository receipts. The original result is therefore recorded as `CONTROLLER_REPORTED — EXACT_SELECTION_NOT_RECOVERED`; no coverage is inferred from its test count, and the 260-test run was not repeated.

The Architect directed bounded mandatory-coverage reconciliation. The following supplementary selections were executed on the exact accepted candidate tree `b143bcaa908d77963b155b63aabef6835e9439d2`, with project modules resolving from that candidate worktree:

| Purpose | Selected files | Result |
| --- | --- | --- |
| M4 CLI/library behavior, M3 loader/session/search regressions, BUILD persistence, and Strict Authority boundary | `tests/vip_fvs/integration/test_personal_local_library_cli.py`; `tests/vip_fvs/integration/test_personal_local_library_search.py`; `tests/vip_fvs/unit/test_personal_local_library_search.py`; `tests/vip_fvs/unit/test_personal_local_library_session.py`; `tests/vip_fvs/unit/test_personal_local_library_loader.py`; `tests/vip_fvs/integration/test_personal_local_workflow.py`; `tests/vip_fvs/integration/test_video_retrieval_persistence.py` | **44 passed** |
| P1/S1 regression selection, covering the accepted single-revision search/session/transport surface after the shared-loader successor | `tests/vip_fvs/integration/test_personal_local_search.py`; `tests/vip_fvs/unit/test_personal_local_search.py`; `tests/vip_fvs/unit/test_personal_local_search_session.py`; `tests/vip_fvs/unit/test_personal_local_search_transport.py` | **57 passed** |

The seven-file supplementary selection was collected on the same candidate and yielded these exact identities:

```text
tests/vip_fvs/integration/test_personal_local_library_cli.py::test_cli_preview_reopens_exact_snapshot_and_displays_identity_and_retention
tests/vip_fvs/integration/test_personal_local_library_cli.py::test_cli_preview_refuses_changed_snapshot_before_showing_members
tests/vip_fvs/integration/test_personal_local_library_cli.py::test_cli_publish_verifies_member_artifact_before_write_once_publication
tests/vip_fvs/integration/test_personal_local_library_cli.py::test_cli_query_requires_digest_bound_existing_authorization
tests/vip_fvs/integration/test_personal_local_library_search.py::test_cli_composes_two_sealed_members_and_reopens_one_durable_search_session
tests/vip_fvs/unit/test_personal_local_library_search.py::test_library_search_implementation_digest_is_stable_sha256
tests/vip_fvs/unit/test_personal_local_library_search.py::test_global_tie_key_uses_occurrence_then_exact_source_native_coordinates
tests/vip_fvs/unit/test_personal_local_library_search.py::test_library_snapshot_compatibility_is_checked_against_one_video_profile
tests/vip_fvs/unit/test_personal_local_library_search.py::test_historical_session_query_commitments_fail_at_real_reopen_boundary[2060a2f6b004dfd679f36e38fc056cda5655a40ef04dda213088c193f55c1833]
tests/vip_fvs/unit/test_personal_local_library_search.py::test_historical_session_query_commitments_fail_at_real_reopen_boundary[5b8119b7da79b8abf961bcb2d201bb4fd1802472681e7e6006c5a0e9b2cc0517]
tests/vip_fvs/unit/test_personal_local_library_search.py::test_obsolete_aggregate_library_commitment_fails_before_model_loader
tests/vip_fvs/unit/test_personal_local_library_search.py::test_library_executor_consumes_one_authorized_lease_and_ranks_members_globally
tests/vip_fvs/unit/test_personal_local_library_session.py::test_library_session_authorization_is_closed_canonical_and_digest_bound
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[revision]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[identifier]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[timestamp]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[startup_extra]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[startup_missing]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[completion_extra]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[completion_missing]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_member_authorization_uses_m1_closed_canonical_contract[member_aggregate]
tests/vip_fvs/unit/test_personal_local_library_session.py::test_invalid_member_refuses_before_session_initialization
tests/vip_fvs/unit/test_personal_local_library_session.py::test_constructor_completion_without_query_success_cannot_return_result
tests/vip_fvs/unit/test_personal_local_library_session.py::test_explicit_failed_outcome_cannot_return_executor_result
tests/vip_fvs/unit/test_personal_local_library_session.py::test_completed_outcome_rejects_contradictory_query_observations
tests/vip_fvs/unit/test_personal_local_library_session.py::test_library_session_reserves_query_and_constructor_atomically_and_never_redebits_claim
tests/vip_fvs/unit/test_personal_local_library_session.py::test_concurrent_queries_cannot_overspend_either_budget
tests/vip_fvs/unit/test_personal_local_library_session.py::test_crash_after_reservation_reopens_as_unknown_and_keeps_budget_consumed
tests/vip_fvs/unit/test_personal_local_library_session.py::test_lease_carries_exact_snapshot_and_both_implementation_pins_and_claim_is_one_shot
tests/vip_fvs/unit/test_personal_local_library_session.py::test_monotonic_deadline_blocks_late_constructor_claim_and_records_failure
tests/vip_fvs/unit/test_personal_local_library_session.py::test_completed_outcome_requires_constructor_claim_and_completion
tests/vip_fvs/unit/test_personal_local_library_session.py::test_reopen_requires_existing_state_and_never_initializes
tests/vip_fvs/unit/test_personal_local_library_session.py::test_reopen_rejects_tampered_ledger_chain
tests/vip_fvs/unit/test_personal_local_library_session.py::test_reopen_rejects_canonical_ledger_record_with_broken_hash_chain
tests/vip_fvs/unit/test_personal_local_library_session.py::test_expired_absolute_grant_cannot_create_session_state
tests/vip_fvs/unit/test_personal_local_library_session.py::test_preview_and_state_root_identity_mismatch_refuse_before_session_creation
tests/vip_fvs/unit/test_personal_local_library_session.py::test_authorization_effective_budget_cannot_exceed_durable_ledger_capacity
tests/vip_fvs/unit/test_personal_local_library_session.py::test_ledger_append_refuses_over_capacity_before_writing
tests/vip_fvs/unit/test_personal_local_library_session.py::test_failed_after_constructor_preserves_partial_and_unknown_observations
tests/vip_fvs/unit/test_personal_local_library_loader.py::test_aggregate_library_gate_requires_exact_session_issued_type_before_runtime_setup
tests/vip_fvs/unit/test_personal_local_library_loader.py::test_aggregate_library_gate_cannot_be_combined_with_single_revision_or_precall_authority
tests/vip_fvs/unit/test_personal_local_library_loader.py::test_m2_issued_aggregate_gate_claims_existing_debit_before_physical_constructor
tests/vip_fvs/integration/test_personal_local_workflow.py::test_personal_local_workflow_constructs_once_persists_reopens_queries_and_publishes
tests/vip_fvs/integration/test_video_retrieval_persistence.py::test_video_retrieval_reads_real_trusted_admitted_synthetic_revision
```

These targeted runs supplement, and do not replace or purport to reproduce, the unrecovered 260-test result. The P1/S1, P2, P3 Python, and P3 Swift accepted portfolio selections remain separately evidenced in `R279_PORTFOLIO_ACCEPTANCE_RECEIPT.md` (29, 56, 34, and 8 passing executions, respectively). M3's accepted exact-candidate regressions remain separately recorded in `R279_M3_ARCHITECT_ACCEPTANCE_RECORD.md`. M4 changed no P2/P3 adapter source or contracts. The accepted source-native DTOs and adapter ownership remain unchanged.

## Runtime and authority boundary

The supplementary candidate-tree selections used the existing registered EG2 CPython 3.13.18 interpreter at `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`, existing pytest 8.3.3 from the registered `vip07-r215-test-py313` site-packages, and `PYTHONPATH=src:experiments:tests/vip_fvs/unit` with `--import-mode=importlib`. No environment mutation occurred. These are synthetic/model-free tests; no actual model construction, inference, real/protected media access, provider access, production operation, Gate promotion, or canonical-main mutation occurred.

The Architect independently verified candidate ancestry, signatures, exact four-path scope, remote parity, and 12/12 prior M1–M3 blobs. M4 final shared-core acceptance remains pending verified controlled assembly. M5 remains held until the assembly receipt is remotely durable and the Architect completes shared-core verification.

Authoritative Architect conversation: <https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b1e4920-edf8-83eb-bc4c-3f56bb7d3b17>
