# R243 — R240 Review Remediation Receipt

## Disposition

R243 performed bounded, model-free remediation of the four findings from the exact-candidate R242 independent review. R240 remains a composition/readiness exercise. This receipt does not qualify a model, establish operational issuer authority, admit actual-pilot output, or authorize media access.

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Task: `VIP07-R240-OPERATIONAL-COMPOSITION-CLOSURE`
- Binding directive: `R243_BOUNDED_REMEDIATION_AUTHORIZED`
- Exclusive writer: Lead Controller
- R242 candidate: `a8b2736dcaa3b9113a61586178b7d071de60423f`, tree `fa84d77cc04e29cf537415626755f51d317d3a53`
- R243 implementation candidate before evidence-only commits: `aa0969eaa3ccad23bf862bf763a4fe33139c8136`, tree `01ea84afc231f4c514fb0ca69a6adb2cb945264d`
- Frozen R243 evidence candidate: `4e2caba7257598e5993857868198b04ee3cb319a`, tree `67bd396cab52f2a1a11c47a181e191e807d0c353`
- Branch: `codex/vip07-r193-runtime-readiness-20261209`
- Canonical main observed: `8b726fdb38835b808deddf6a654b22575abb3889`
- Initial origin tracking discrepancy: local `origin/codex/vip07-r193-runtime-readiness-20261209` was stale at `409fdfa5d5627cb4c612320c9c437cc25c86b678`; direct `git ls-remote origin` reported `3f8098f1f766dd02ca4799add2cf719e909a6d3b`, matching the R242 local branch tip. An explicit fetch reconciled the tracking ref to `3f8098f1f766dd02ca4799add2cf719e909a6d3b`. Live `origin/main` remained `8b726fdb38835b808deddf6a654b22575abb3889`.

## Finding dispositions

### F01 — Execution identity is independently observed

The parent test harness records the live checkout HEAD and tree, the four R223-qualified implementation-file digests, the lexical interpreter path and executable digest, Python version, prefix and platform, canonical configuration digest, and independently reconstructed synthetic inventory and ordered-window fingerprints before it creates the test-only release. The supervised child checks the complete `sys.orig_argv`, independently observes those checkout/runtime/file values again, reconstructs the synthetic windows, and rejects contradictions before the fixed fake-loader harness can consume the reservation or construct a fake runtime.

Eight end-to-end cases cover the valid synthetic path and signed contradictions in source commit, source tree, implementation digest, interpreter digest, pinned Python runtime, configuration digest, and ordered-window evidence. The interpreter and Python contradictions are refused earlier by the frozen pinned-runtime validator. The successful branch makes exactly one test-only fake construction and reports `qualifying=false`.

No model weights were loaded; no real model, MPS execution, or model inference was observed or claimed.

### F02 — One canonical output commitment

Authenticated snapshot reconciliation now calls `observed_pilot_artifact_identities()` for the R240 `VIP07:EG2-EXECUTION-OUTPUT-EVIDENCE:v1` commitment. The authenticated snapshot retains its parsed seal under the snapshot integrity digest. The output identity contains the four canonical artifact commitments (`manifest`, `database`, `vectors`, `seal`); it excludes the admission receipt to avoid circularity. Existing BUILD-to-authenticated-snapshot relationship checks remain in place. No R239 digest or historical qualification canonicalization changed.

The regression independently calculates the index, coverage, and domain-separated output digests from the authenticated snapshot and checks the reconciled output against that value.

### F03 — Exact absolute evidence namespace

New operational release payloads and operational bindings require the evidence namespace to be a canonical absolute path. Operational runner and reservation-consumption checks require that exact path, reject traversal and same-suffix/different-root substitutions, and reject symlink redirection through existing path components. Ordinary synthetic reservation behavior and historical qualification parsing retain their prior suffix semantics.

Regressions cover the exact path, relative suffix, different root with the same suffix, relocated reservation, symlink redirection, replay in the original namespace, and changed attempt identity for a consumed workload. This is cooperative persistent local execution protection; it does not claim resilience against an administrator or compromised process able to rewrite the entire local store.

### F04 — Test authority terminology

The R243 documentation explicitly states that test-only signed envelopes use the fixture-provided `AcceptOperationalTestSignature` verifier. This demonstrates the closed test envelope/projection path only; it does not demonstrate production cryptographic verification, an independently established issuer registry, or operational issuer authority. Independent operational issuer authority remains `NOT_ESTABLISHED`.

No cryptographic dependency or trust root was introduced.

## Verification evidence

Runtime: existing persistent V2 Python 3.13 runtime with the already-existing R215 test package path. Runtime bootstrap reported `READY_MODEL_FREE`; it reported `model_load=NOT_PERFORMED` and `inference=NOT_PERFORMED`. No environment was rebuilt and no model was loaded.

- Exact affected selection at frozen R243 evidence candidate: 184 R242 node IDs plus R243 regressions; `197 passed in 6.07s`.
- Focused changed-area verification: R240 operational composition, candidate identity, pilot execution, pilot authority, and pilot index; `114 passed in 4.92s`.
- Full `tests/vip_fvs/unit` + `tests/vip_fvs/integration` at frozen R243 evidence candidate: `2660 passed, 10 failed in 44.36s`, exit 1. The ten failures are the previously established R242 baseline failures; the run did not establish a global suite pass.
- Baseline comparison evidence: immutable R241 baseline `409fdfa5d5627cb4c612320c9c437cc25c86b678`, tree `19eb71a198b157c9f7b21ed09abe734cca1a4e8e`; immutable R242 candidate `a8b2736dcaa3b9113a61586178b7d071de60423f`. Exact R241/R242 comparison logs had SHA-256 `fdb836a1753a4bda1f6a1d6befb59832ed4b29e21af40f633d083529c7ba35d2` and `1bfe086c4b492f058b306bf0e1d9f497c7d0e8af8b0cf2407eb05bd7e427bdcf` respectively. Local raw logs remain private under `/tmp`.
- The ten unchanged full-suite failure IDs are:
  - `tests/vip_fvs/integration/test_cli_acceptance.py::test_cli_run_emits_success_summary_and_artifacts[cfr_4s_shape]`
  - `tests/vip_fvs/integration/test_cli_acceptance.py::test_cli_run_emits_success_summary_and_artifacts[vfr_nonuniform]`
  - `tests/vip_fvs/integration/test_desktop_shared_retrieval.py::test_d_t05_t06_three_interface_parity_desktop_cli_mcp`
  - `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py::test_ordinary_startup_is_disabled_and_injected_stdio_searches`
  - `tests/vip_fvs/integration/test_real_eg2_product_activation.py::test_native_three_interface_real_mode_parity_and_stage_c_accounting`
  - `tests/vip_fvs/integration/test_real_eg2_product_activation.py::test_stage_c_executable_campaign_model_free_sc_t01_to_sc_t12`
  - `tests/vip_fvs/integration/test_real_eg2_product_activation.py::test_stage_c_execution_boundaries_f09_to_f11_050`
  - `tests/vip_fvs/integration/test_real_eg2_product_activation.py::test_stage_c_final_supervision_guard_051`
  - `tests/vip_fvs/integration/test_real_eg2_product_activation.py::test_stage_c_symlinked_parent_canonicalization_057`
  - `tests/vip_fvs/integration/test_w2_w3_native_closure.py::test_n_t08_to_n_t13_native_mcp_stdio_startup_and_parity`
- Plain pytest collection initially stopped with two duplicate module-name import mismatches (`test_hybrid_retrieval.py`, `test_video_serving.py`); rerunning with `--import-mode=importlib` collected and ran the suite.
- A first affected-selection invocation collected zero tests because the R242 supervised-child node name had been renamed. The original node name was restored to preserve the 184-node baseline identity; the corrected selection then passed.
- Immutable R242 Git-object probe: suffix-only `_evidence_namespace_matches()` accepted `same-suffix` for `/synthetic/root/same-suffix`; the R243 exact operational matcher rejected that suffix and accepted only `/synthetic/root/same-suffix`.
- R242 independent review findings are the source-level RED evidence for F01–F04. R243 adds the executable negative/positive regressions and independent output digest assertion described above.
- Final workspace verifier: PASS at documentation checkpoint `fc7a3f5f10039ea2290bfbe0d9b0ce15ef4af8e5`, with one `SKIPPED / NOT_OBSERVED` reference-pack source/map integrity check because external reference sources are unavailable in the isolated worktree. Development source authorization reported `DISABLED_BY_OWNER`.
- Protected R223 implementation hashes remained identical to `R233_LIVE_IDENTITY_PREFLIGHT.json`: `local_semantic=68e2d64b59531d231ae1b0ea5003577289449717181a3ee582bcaf7be6b2f095`, `model_loader=2f6f7be6243199f95d55f22181fa25cdcd58d4d4d060342e2f9241666a6c82b3`, `qualification=fe01145a2f52b92fb9a747e0b7ac89ca5f2a2cdd966bb0216406244e025d18c3`, `observer=117f2b0a60a74ddc032cf3d3ddfe1cf6a37ef404320cf3aa10383793e92f0995`. No diffs were found in those four files or `src/vip_fvs/pilot_runtime.py`.
- Gitleaks 8.30.1 reported 14 historical generic-api-key-pattern findings in the 320-commit `origin/main..HEAD` scan, all in older December 6–7 evidence commits. Workspace high-confidence secret scan found no tracked-file matches. The R243 range from the R242 substantive candidate through the documentation checkpoint scanned 7 commits and had zero findings.

The exact 184-node R242 affected selection is preserved below. The source collection file was 186 lines including the collection summary; its SHA-256 was `b5ac943c4dde0f7073c7e7fe9ee6be2e6aa4a2c243eae3b5f769675174618046`.

## R242 affected node IDs

```text
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_canonical_digest_is_stable_and_closed
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_pilot_binding_is_closed_and_domain_separated
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_resource_ceilings_are_independent_strict_and_closed
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_scope_projection_has_exact_release_exclusions_and_domain
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_scope_tampering_refuses_before_load
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_r239_identity_claim_digests_use_exact_domains_and_projections
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_r239_release_claim_mismatch_refuses_before_consumption_or_constructor[execution_identity_sha256]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_r239_release_claim_mismatch_refuses_before_consumption_or_constructor[runtime_representation_identity_sha256]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_r239_release_claim_mismatch_refuses_before_consumption_or_constructor[source_window_authorization_sha256]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_r239_release_claim_mismatch_refuses_before_consumption_or_constructor[build_authority_sha256]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_r239_release_claim_mismatch_refuses_before_consumption_or_constructor[resource_ceilings]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_status_comes_only_from_signed_test_proof_and_is_immutable
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_binding_requires_current_independent_release_before_loader[expired]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_binding_requires_current_independent_release_before_loader[revoked]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_binding_requires_current_independent_release_before_loader[inactive-issuer]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_binding_requires_current_independent_release_before_loader[release-mismatch]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_binding_requires_current_independent_release_before_loader[binding-mismatch]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_operational_binding_requires_current_independent_release_before_loader[validator-source-mismatch]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_test_only_operational_scope_without_harness_token_fails_before_constructor
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_fixed_runtime_harness_uses_one_nonqualifying_fake_constructor
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_live_authority_change_after_scope_entry_refuses_before_constructor[expiry]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_live_authority_change_after_scope_entry_refuses_before_constructor[revocation]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_test_only_scope_is_atomic_across_copied_contexts_and_cleanup
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_test_only_scope_nesting_and_constructor_failure_do_not_refund
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_historical_r221_binding_identity_remains_readable
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_consumed_r223_attempt_007_remains_readable_but_is_not_executable
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_execution_mode_is_bound_across_command_and_release
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_rejects_malformed_or_unrecognized_identity[unknown-key]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_rejects_malformed_or_unrecognized_identity[bad-digest]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_rejects_malformed_or_unrecognized_identity[missing-key]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_rejects_malformed_or_unrecognized_identity[profile-swap]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_rejects_malformed_or_unrecognized_identity[source-digest-set]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_mismatch_refuses_before_loader[source_commit]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_mismatch_refuses_before_loader[runtime_lock_sha256]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_mismatch_refuses_before_loader[processor_digest]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_mismatch_refuses_before_loader[tokenizer_inventory_sha256]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_mismatch_refuses_before_loader[point_generation_id]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_mismatch_refuses_before_loader[video_generation_id]
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_requires_independently_supplied_expected_digest
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_json_rejects_duplicate_keys
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_precall_binding_file_refuses_symlink
tests/vip_fvs/unit/test_eg2_candidate_identity.py::test_direct_modality_factory_shares_one_physical_model_after_exact_binding
tests/vip_fvs/unit/test_eg2_qualification.py::test_direct_modality_preflight_binds_sys_for_runtime_identity_checks
tests/vip_fvs/unit/test_eg2_qualification.py::test_r221_execution_logs_are_binding_digest_scoped
tests/vip_fvs/unit/test_eg2_qualification.py::test_direct_modality_subprocess_propagates_mode_and_fails_closed
tests/vip_fvs/unit/test_eg2_qualification.py::test_model_entry_capture_serializes_scalar_and_nested_tensors_before_mutation
tests/vip_fvs/unit/test_eg2_qualification.py::test_video_entry_observer_rejects_reordered_pixel_rows
tests/vip_fvs/unit/test_eg2_qualification.py::test_video_processor_expected_tensors_are_cloned_before_model_processing
tests/vip_fvs/unit/test_eg2_qualification.py::test_complete_model_free_campaign_with_fake_sentence_transformer
tests/vip_fvs/unit/test_eg2_qualification.py::test_direct_modality_v2_full_path_is_model_free_and_nonqualifying
tests/vip_fvs/unit/test_eg2_qualification.py::test_terminal_failure_writes_attributable_failure_receipt
tests/vip_fvs/unit/test_eg2_qualification.py::test_processor_retention_mapping_and_refusal_on_missing_evidence
tests/vip_fvs/unit/test_eg2_qualification.py::test_existing_work_root_refuses_and_watchdog_terminates_stalled_process
tests/vip_fvs/unit/test_eg2_qualification.py::test_executable_main_pathway_model_free_produces_nonqualifying_receipt
tests/vip_fvs/unit/test_eg2_qualification.py::test_retention_validation_accepts_torch_tensor_and_rejects_malformed_counts
tests/vip_fvs/unit/test_eg2_qualification.py::test_main_uses_supervised_watchdog_and_retrieval_checks_resources
tests/vip_fvs/unit/test_eg2_qualification.py::test_direct_modality_loader_requires_trusted_binding_before_model_constructor
tests/vip_fvs/unit/test_eg2_qualification.py::test_model_entry_capture_commits_positional_tensor_before_model_mutation
tests/vip_fvs/unit/test_pilot_authorization.py::test_authorization_schema_rejects_partial_v2_extension
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[authorization_id-7-AUTHORIZATION_ID_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[source_revision_id-value1-SOURCE_REVISION_ID_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[model_identity-value2-MODEL_IDENTITY_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[semantic_space_id-False-SEMANTIC_SPACE_ID_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[selected_stream_index-1.5-STREAM_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[source_revision_id- -SOURCE_REVISION_ID_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[expires_at-not-a-date-EXPIRY_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_prepare_authorization_parser_rejects_schema_invalid_field_types[expires_at-2099-01-01T00:00+00:00-EXPIRY_INVALID]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_authorization_stops_before_processing
tests/vip_fvs/unit/test_pilot_authorization.py::test_mismatched_exact_authorization_field_stops_before_processing[source_sha256-0000000000000000000000000000000000000000000000000000000000000000]
tests/vip_fvs/unit/test_pilot_authorization.py::test_mismatched_exact_authorization_field_stops_before_processing[model_root-/different/absolute/model-root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_mismatched_exact_authorization_field_stops_before_processing[model_revision-different-frozen-revision]
tests/vip_fvs/unit/test_pilot_authorization.py::test_mismatched_exact_authorization_field_stops_before_processing[weights_sha256-1111111111111111111111111111111111111111111111111111111111111111]
tests/vip_fvs/unit/test_pilot_authorization.py::test_mismatched_exact_authorization_field_stops_before_processing[index_root-/different/absolute/index-root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_mismatched_exact_authorization_field_stops_before_processing[output_root-/different/absolute/output-root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_valid_but_mismatched_source_path_reaches_requirement_check
tests/vip_fvs/unit/test_pilot_authorization.py::test_non_source_scope_failure_happens_before_source_content_hash
tests/vip_fvs/unit/test_pilot_authorization.py::test_revoked_or_expired_authorization_fails_before_source_content_hash[changes0-PILOT_AUTHORIZATION_REVOKED]
tests/vip_fvs/unit/test_pilot_authorization.py::test_revoked_or_expired_authorization_fails_before_source_content_hash[changes1-PILOT_AUTHORIZATION_EXPIRED]
tests/vip_fvs/unit/test_pilot_authorization.py::test_index_local_snapshot_binding_is_checked_before_source_content_hash
tests/vip_fvs/unit/test_pilot_authorization.py::test_extended_authorization_rejects_coerced_revocation_flag_at_load
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[source_path]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[source_sha256]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[purpose]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[model_root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[model_revision]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[weights_sha256]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[runtime_root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[index_root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[output_root]
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_exact_authorization_field_is_rejected[allowed_stages]
tests/vip_fvs/unit/test_pilot_authorization.py::test_relative_source_path_is_rejected_at_load_before_processing
tests/vip_fvs/unit/test_pilot_authorization.py::test_missing_required_stage_is_rejected_at_load_before_processing
tests/vip_fvs/unit/test_pilot_authorization.py::test_directory_source_artifact_is_rejected_at_load_before_processing
tests/vip_fvs/unit/test_pilot_authorization.py::test_opt_in_corpus_separation_reference_is_validated_and_legacy_omission_remains_valid
tests/vip_fvs/unit/test_pilot_authorization.py::test_pilot_authorization_duplicate_json_key_refuses
tests/vip_fvs/unit/test_pilot_authority.py::test_valid_authority_is_immutable_and_digest_pinned
tests/vip_fvs/unit/test_pilot_authority.py::test_phase_build_authority_excludes_future_artifact_commitments
tests/vip_fvs/unit/test_pilot_authority.py::test_phase_retrieval_authority_binds_build_and_cannot_widen_scope
tests/vip_fvs/unit/test_pilot_authority.py::test_request_or_self_generated_digest_cannot_replace_independent_expected_digest
tests/vip_fvs/unit/test_pilot_authority.py::test_exact_scope_mismatch_is_rejected
tests/vip_fvs/unit/test_pilot_authority.py::test_corpus_allowlist_larger_than_signed_asset_ceiling_is_rejected
tests/vip_fvs/unit/test_pilot_authority.py::test_asset_ceiling_counts_canonical_source_revision_pairs
tests/vip_fvs/unit/test_pilot_authority.py::test_signed_operational_release_requires_exact_digest_scope_and_active_status
tests/vip_fvs/unit/test_pilot_authority.py::test_operational_release_refresh_reverifies_signature_and_uses_current_status
tests/vip_fvs/unit/test_pilot_authority.py::test_verified_test_release_consumes_only_its_durable_attempt_reservation
tests/vip_fvs/unit/test_pilot_authority.py::test_signed_operational_release_fails_when_issuer_is_not_active
tests/vip_fvs/unit/test_pilot_authority.py::test_verified_authority_owns_one_nonresettable_run_budget
tests/vip_fvs/unit/test_pilot_authority.py::test_budget_atomically_reserves_only_one_final_query_unit
tests/vip_fvs/unit/test_pilot_authority.py::test_inactive_or_missing_issuer_status_fails_closed
tests/vip_fvs/unit/test_pilot_authority.py::test_missing_production_verifier_is_unavailable
tests/vip_fvs/unit/test_pilot_authority.py::test_expired_authority_is_rejected
tests/vip_fvs/unit/test_pilot_authority.py::test_unknown_fields_and_duplicate_keys_are_rejected
tests/vip_fvs/unit/test_pilot_runtime.py::test_r223_technical_identity_reconciles_receipt_binding_and_frozen_preflight
tests/vip_fvs/unit/test_pilot_runtime.py::test_receipt_first_loader_control_flow_shares_one_model_and_two_wrappers
tests/vip_fvs/unit/test_pilot_runtime.py::test_receipt_raw_digest_refuses_before_authority_or_loader
tests/vip_fvs/unit/test_pilot_runtime.py::test_authority_verifier_must_return_opaque_handle_before_loader
tests/vip_fvs/unit/test_pilot_runtime.py::test_verified_authority_handle_cannot_be_caller_constructed_or_mutated
tests/vip_fvs/unit/test_pilot_runtime.py::test_pilot_runtime_is_verifier_issued
tests/vip_fvs/unit/test_pilot_runtime.py::test_expired_authority_run_budget_refuses_before_preconstruction_and_loader
tests/vip_fvs/unit/test_pilot_runtime.py::test_actual_pilot_mode_without_operational_release_never_enters_loader
tests/vip_fvs/unit/test_pilot_runtime.py::test_actual_pilot_mode_remains_held_even_with_unimplemented_release
tests/vip_fvs/unit/test_pilot_runtime.py::test_model_free_mode_rejects_arbitrary_preconstruction_result_before_factory
tests/vip_fvs/unit/test_pilot_retrieval.py::test_pilot_retrieval_uses_exact_query_scope_and_shared_scorer_attribution
tests/vip_fvs/unit/test_pilot_retrieval.py::test_pilot_retrieval_refuses_query_and_substituted_authority_before_encoding
tests/vip_fvs/unit/test_pilot_retrieval.py::test_pilot_retrieval_rejects_unchecked_runtime_before_embedding
tests/vip_fvs/unit/test_pilot_retrieval.py::test_pilot_retrieval_revalidates_authority_before_query_encoding
tests/vip_fvs/unit/test_pilot_retrieval.py::test_query_budget_reserves_before_encoding_and_never_refunds_failed_encoding
tests/vip_fvs/unit/test_pilot_retrieval.py::test_runtime_expiry_during_encoding_latches_without_ranking_or_result
tests/vip_fvs/unit/test_pilot_retrieval.py::test_pilot_retrieval_does_not_reopen_persistence_after_reader_capture
tests/vip_fvs/unit/test_pilot_index.py::test_pilot_only_receipt_is_not_ordinary_admission
tests/vip_fvs/unit/test_pilot_index.py::test_actual_pilot_admission_rejects_model_free_and_test_double_paths
tests/vip_fvs/unit/test_pilot_index.py::test_actual_pilot_authority_verification_fails_closed
tests/vip_fvs/unit/test_pilot_index.py::test_actual_pilot_reader_requires_its_distinct_trust_type
tests/vip_fvs/unit/test_pilot_index.py::test_tampered_pilot_artifact_fails_authentication
tests/vip_fvs/unit/test_pilot_index.py::test_model_free_lifecycle_uses_shared_ranker_and_keeps_pts
tests/vip_fvs/unit/test_pilot_index.py::test_reconstructing_reader_does_not_reset_query_budget
tests/vip_fvs/unit/test_pilot_index.py::test_new_retrieval_authority_digest_cannot_reset_build_run_budget
tests/vip_fvs/unit/test_pilot_index.py::test_snapshot_compatibility_is_checked_before_encoder_or_query_reservation
tests/vip_fvs/unit/test_pilot_index.py::test_build_operation_revalidation_refuses_revoked_or_expired_authority[REVOKED-2026-12-10T12:00:00Z]
tests/vip_fvs/unit/test_pilot_index.py::test_build_operation_revalidation_refuses_revoked_or_expired_authority[ACTIVE-2026-12-10T14:00:00Z]
tests/vip_fvs/unit/test_pilot_index.py::test_build_refuses_if_authority_is_revoked_after_initial_verification
tests/vip_fvs/unit/test_pilot_index.py::test_same_build_authority_cannot_repeat_signed_window_workload
tests/vip_fvs/unit/test_pilot_index.py::test_retrieval_refuses_when_authority_is_revoked_after_build
tests/vip_fvs/unit/test_pilot_index.py::test_retrieval_revalidates_current_status_after_index_seal[expired]
tests/vip_fvs/unit/test_pilot_index.py::test_retrieval_revalidates_current_status_after_index_seal[issuer-status-unavailable]
tests/vip_fvs/unit/test_pilot_index.py::test_run_clock_begins_at_build_authorization_and_stops_expired_bootstrap
tests/vip_fvs/unit/test_pilot_index.py::test_runtime_expiring_during_shared_ranking_cannot_publish_result
tests/vip_fvs/unit/test_pilot_index.py::test_authenticated_snapshot_handle_rejects_ordinary_attribute_substitution
tests/vip_fvs/unit/test_pilot_index.py::test_retrieval_rejects_runtime_with_matching_descriptive_attributes
tests/vip_fvs/unit/test_pilot_execution.py::test_success_is_durably_recorded_and_cannot_be_replayed_after_reconstruction
tests/vip_fvs/unit/test_pilot_execution.py::test_same_authorized_workload_cannot_be_replayed_with_changed_attempt_id
tests/vip_fvs/unit/test_pilot_execution.py::test_reused_attempt_id_does_not_consume_a_different_workload
tests/vip_fvs/unit/test_pilot_execution.py::test_nonzero_exit_preserves_partial_stdout_and_stderr
tests/vip_fvs/unit/test_pilot_execution.py::test_timeout_terminates_child_and_preserves_output_emitted_before_timeout
tests/vip_fvs/unit/test_pilot_execution.py::test_timeout_escalates_to_kill_when_child_ignores_termination
tests/vip_fvs/unit/test_pilot_execution.py::test_interrupted_running_reservation_is_never_reused
tests/vip_fvs/unit/test_pilot_execution.py::test_invalid_commitment_is_rejected_before_reserving[input_sha256-bad]
tests/vip_fvs/unit/test_pilot_execution.py::test_invalid_commitment_is_rejected_before_reserving[config_sha256-bad]
tests/vip_fvs/unit/test_pilot_execution.py::test_invalid_commitment_is_rejected_before_reserving[policy_sha256-bad]
tests/vip_fvs/unit/test_pilot_execution.py::test_spawn_failure_is_terminal_and_does_not_release_reservation
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_reservation_is_atomically_consumed_once_without_refund
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_reservation_rejects_identity_substitution
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_runner_rejects_execution_substitution_before_spawn[command]
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_runner_rejects_execution_substitution_before_spawn[configuration]
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_runner_rejects_execution_substitution_before_spawn[workload]
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_runner_rejects_execution_substitution_before_spawn[namespace]
tests/vip_fvs/unit/test_pilot_execution.py::test_operational_runner_supervises_exact_signed_child_command
tests/vip_fvs/integration/test_eg2_runtime_persistence.py::test_profile_bound_ordered_windows_append_recover_and_finalize
tests/vip_fvs/integration/test_r228_pilot_readiness.py::test_r228_model_free_startup_authenticated_snapshot_and_shared_retrieval
tests/vip_fvs/integration/test_r231_pilot_lifecycle.py::test_r231_signed_model_free_pilot_index_lifecycle
tests/vip_fvs/integration/test_r231_pilot_lifecycle.py::test_supervisor_runs_the_model_free_index_lifecycle_in_the_reserved_child
tests/vip_fvs/integration/test_r231_pilot_lifecycle.py::test_supervised_lifecycle_timeout_preserves_partial_evidence_without_result
tests/vip_fvs/integration/test_r233_qualified_pilot_lifecycle.py::test_r233_supervised_child_consumes_parent_frozen_qualified_lifecycle
tests/vip_fvs/integration/test_r233_qualified_pilot_lifecycle.py::test_r233_workload_replay_with_changed_attempt_identity_is_refused
tests/vip_fvs/integration/test_r240_operational_composition.py::test_observed_artifact_identities_are_separate_and_output_bound
tests/vip_fvs/integration/test_r240_operational_composition.py::test_actual_pilot_commitment_reconciliation_keeps_authorization_and_output_distinct
tests/vip_fvs/integration/test_r240_operational_composition.py::test_actual_pilot_reader_accepts_writer_schema_then_rejects_signed_test_only_authority
tests/vip_fvs/integration/test_r240_operational_composition.py::test_r242_supervised_child_reverifies_both_envelopes_then_runs_fixed_fake_loader
tests/vip_fvs/unit/test_pilot_report.py::test_report_has_versioned_synthetic_label_and_explicit_scope
tests/vip_fvs/unit/test_pilot_report.py::test_denominator_is_observed_query_count_and_raw_observations_are_retained
tests/vip_fvs/unit/test_pilot_report.py::test_report_preserves_source_and_generation_identity
tests/vip_fvs/unit/test_pilot_report.py::test_report_does_not_emit_classification_or_ranking_quality_metrics
tests/vip_fvs/unit/test_pilot_report.py::test_missing_measurements_are_not_observed_and_never_zero_as_evidence
tests/vip_fvs/unit/test_pilot_report.py::test_non_synthetic_report_requires_explicit_real_pilot_authorization
```

## R244 final adoption

R244 (`R240_MODEL_FREE_READINESS_ACCEPTED = TRUE`) accepts the R243 implementation and exact-successor review within the frozen R240 software-contract scope. It authorizes no further implementation or architecture-refinement cycle and no additional independent review for this documentary adoption.

- Final dispositions: A accepted; B accepted as nonqualifying; C accepted; D accepted as model-free; E accepted but not activated; F01–F04 resolved; exact-successor review accepted.
- Accepted implementation candidate/tree: `4e2caba7257598e5993857868198b04ee3cb319a` / `67bd396cab52f2a1a11c47a181e191e807d0c353`.
- Published pre-adoption checkpoint/tree: `1a2563feba51ff5678151ece887366586492719c` / `6b6d20d586473a46712efbd0bd2c31a167ee3328`.
- R244 permits documentary changes only to this receipt and `R243_R240_INDEPENDENT_REVIEW.md`, plus one new `R244_R240_FINAL_ADOPTION_RECEIPT.md`.
- The reviewer found no material regression. It performed source review and `git diff --check`, but did not independently run pytest, the workspace verifier, or Gitleaks.

### Verification-count reconciliation

This R243 receipt records the Controller's full-suite run at the frozen candidate as `2660 passed, 10 failed` (exit 1). The R244 Architect ruling reports `2670 passed, 10 baseline failures` while retaining the same full-suite disposition `FAIL / BASELINE_FAILURES_ONLY`. The raw test log is private under `/tmp`; the count discrepancy is not independently reconciled here. Preserve both attributions and do not present either count as independently verified by the reviewer. The focused `114/114` and affected `197/197` results remain Controller-reported.

### Accepted limitations and operational holds

- Full suite remains failing with ten baseline-attributed failures; scoped R240 acceptance does not erase them.
- Fourteen historical Gitleaks pattern findings remain disclosed; repository history is not characterized as secret-free, and no destructive historical cleanup is authorized.
- External reference-pack integrity was `SKIPPED / NOT_OBSERVED` because its sources were unavailable in the isolated worktree.
- Development source authorization is `DISABLED_BY_OWNER`.
- A separate historical R234 implementation report/receipt is missing.
- The exact R241 357-node selection is unrecoverable.
- F03 is accepted only for cooperative persistent local storage, not against an administrator or compromised process able to rewrite it.
- Operational issuer trust is not established. Source-specific rights/preparation and actual bounded pilot execution remain held. Real-world retrieval evaluation remains not observed.
- No actual model loading, inference, media access, operational trust activation, actual-pilot admission, provider call, download, canonical-main integration, production activation, or Gate promotion is authorized by R244.
