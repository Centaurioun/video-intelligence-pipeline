# Gate-0 V7 Task-9 Projection/Dataflow Successor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the approved additive N4A-to-N4B handoff and byte-exact local/synthetic S9 projection while preserving accepted Task-8 behavior.

**Architecture:** The N4A verifier boundary captures a complete immutable projection from the exact registered transient application, forwards the one measured primitive in an immutable handoff, and registers exact-instance metadata. N4B and the retained legacy consumer atomically compete for one capability claim; N4B reads all bytes only from the explicit handoff and creates an additive B only after validation.

**Tech Stack:** Python, `threading.Lock`, frozen dataclasses, pytest, Git object/tree operations already used by Gate-0; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md`

## Global Constraints

- Local/synthetic-only; no protected/archive media, provider/model/cloud, network egress, build/sign/codesign, profile measurement, pilot/live execution, or Gate promotion.
- No dependency install/download; use the already configured Gate-0 test environment.
- The existing accepted Task-8 behavior and five-field `N4ABoundaryPrimitive` remain unchanged.
- Preserve `_consume_n4a_primitive(capability, repository_context)` exact-object one-shot behavior; unify its claim with N4B for N4A capabilities only.
- N4B primitive source is exclusively `handoff.measured_primitive`; registry primitive-slot reads are forbidden.
- Missing/unavailable bytes refuse as `NOT_OBSERVED`; never fabricate empty/zero bytes.
- Candidate commits/evidence remain distinct. Do not integrate to canonical `main`, promote a Gate, or use rejected candidate `5ac908cf46ce19076af66f2926fd32ceccc9d291` as base or patch source.
- Use `test-driven-development` for each behavior change, `systematic-debugging` after unexpected failures, and `verification-before-completion` at the end.
- The lawful proposed base is `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2` only if separately authorized and still compatible at execution start.

## Review Focus

- Legacy consumer and N4B racing/ordering must yield at most one claim: Task 7 and Task 9 name bidirectional and barrier-controlled concurrent tests.
- Registry slot clearing/poisoning must not affect N4B bytes: Task 7 names slot-poisoning and read-instrumentation tests.
- Cross-generation/copy objects must not consume the valid original: Task 7 and Task 9 name exact falsifiers.
- Malformed retained bytes must not create partial B or permit retry after a valid claim: Task 8 names each rejection and no-B assertion.
- Canonical manifest serialization must be byte stable and privacy closed: Task 5 pins the literal fixture and tests unknown/missing/wrong types.

---

## Future write inventory

**Product:** `src/gate0/feasibility/macos_stage_b_evidence_constants.py`; `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`; `src/gate0/feasibility/macos_stage_b_evidence_projection.py`; `src/gate0/feasibility/macos_stage_b_evidence_seal.py`.

**Tests/support:** `tests/gate0/unit/evidence_dag_fixtures.py`; `tests/gate0/unit/evidence_dag_interface_manifest.py`; `tests/gate0/unit/test_evidence_boundary.py`; `tests/gate0/unit/test_evidence_projection.py`; `tests/gate0/unit/test_evidence_seal.py`.

**Future implementation evidence (each path requires inclusion in a separately owner-approved authority packet):**
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/ledger.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-01-interface-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-02-n4a-handoff-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-03-shared-claim-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-04-source-capture-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-05-projection-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-06-manifest-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-07-handoff-seal-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-08-additive-tree-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-09-adversarial-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-10-downstream-contract-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-11-acceptance-red-green.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/evidence/step-12-final-verification.json`
- `docs/agent-runs/run-20260927-g0-t9-successor-implementation/acceptance/traceability-results.json`

No other product/test/evidence paths are authorized by this proposal. Updating the frozen Tasks 10–16 inventories would require a planning/spec document path in the later owner ruling; it is not permission to modify their product/test files.

### Task 1: Freeze successor shared value types

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- Test support: `tests/gate0/unit/evidence_dag_interface_manifest.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes: exact schemas in successor spec §§4–6.
- Produces: frozen `CodeDirectoryIdentity`, `SignedImageProjection`, `VerifiedSignedImageProjectionSource`, and `N4ASealHandoff`, plus data-only manifest/type-support declarations for those shared types. `N4AProductionResult` remains its existing four-field runtime shape through Task 5.

- [ ] **Step 1: Write failing type-contract tests** `test_successor_projection_and_handoff_dataclass_fields_are_exact` and `test_successor_shared_type_manifest_matches_frozen_spec`. Assert only the four shared dataclasses' exact field names/order/types and frozen state, plus their data-only manifest declarations. Do not assert `N4AProductionResult` shape, runtime constructor behavior, weak-reference registration, boundary-module imports, or lifecycle behavior.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'successor_projection_and_handoff_dataclass_fields_are_exact or successor_shared_type_manifest_matches_frozen_spec'`. Expected: fail only because the shared successor types/manifest declarations are absent; collection/import succeeds.
- [ ] **Step 3: Implement only the frozen value types** in `macos_stage_b_evidence_constants.py` and their data-only declarations in `evidence_dag_interface_manifest.py`; do not add boundary behavior, result-shape assertions, or selectors.
- [ ] **Step 4: Run GREEN** with the same command; expected: both named shared-type tests pass immediately after Task 1 while all current four-field `N4AProductionResult` construction remains valid.
- [ ] **Step 5: Commit** only the three listed paths as `feat(gate0): define successor N4A handoff types`.

### Task 2: Replace split N4A lifecycle markers with one shared atomic claim

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes: Task 1 handoff type; the base registry, exact capability/context/generation checks, and legacy consumer.
- Produces: boundary-owned `_REGISTRY_LOCK`, `_bind_n4a_handoff(capability, handoff)`, and `_claim_n4a_lifecycle(...)`; the existing legacy consumer uses the shared one-shot claim; other handle-kind transitions stay unchanged. N4B begins consuming this claim in Task 7.

- [ ] **Step 1: Write failing helper-level tests** `test_n4a_registry_lock_is_module_level_nonreentrant_thread_lock`, `test_all_registry_access_sites_are_lock_guarded`, `test_handoff_registration_uses_exact_weakref_and_lifecycle_token`, `test_registered_handoff_copy_does_not_claim_capability`, `test_registered_value_equal_handoff_refuses_without_consuming_original`, `test_dead_registered_handoff_refuses_without_consuming_capability`, `test_stale_generation_handoff_refuses_without_consuming_new_capability`, `test_unrelated_value_equal_handoff_refuses_without_consuming_original`, `test_handoff_acceptance_is_registered_referent_identity`, `test_shared_lifecycle_helper_allows_exactly_one_direct_claim`, and `test_concurrent_direct_lifecycle_claims_allow_at_most_one`. Build a live base capability/record and Task-1 `N4ASealHandoff` values directly through existing registry fixtures/helpers; call `_bind_n4a_handoff` and `_claim_n4a_lifecycle` directly. The shared-claim tests call `claimant="legacy_consume"` and `claimant="n4b_seal"` directly; they do not call or require the future N4B consumer. Do not construct or require `N4AProductionResult`, invoke the N4A boundary constructor, or rely on Task 6 wiring. Preserve the existing exact-object legacy consume case as a GREEN regression check. Invalid copies/equal/stale inputs must leave the original record claimable.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'n4a_registry_lock or all_registry_access_sites or handoff_registration or registered_handoff_copy or registered_value_equal_handoff or dead_registered_handoff or stale_generation_handoff or unrelated_value_equal_handoff or registered_referent_identity or shared_lifecycle_helper or concurrent_direct_lifecycle_claims'`. Expected: the current subject lacks the lock and weakref-backed binding/claim behavior; tests collect and fail on intended contract assertions, not import/collection errors.
- [ ] **Step 3: Implement exactly one `threading.Lock()` named `_REGISTRY_LOCK` in `macos_stage_b_evidence_boundary.py`, created at module import and used for every `_REGISTRY` read/write across all handle kinds. The lock is non-reentrant so accidental nested acquisition cannot be hidden; each operation acquires it once and inner helpers are explicitly lock-free. For N4A seal-capability tuples, use existing slot 4 `used` as the sole claim bit, repurpose slot 6 from the N4A primitive-consumed boolean to `(weakref.ref(handoff), capability_lifecycle_token)`; never store `id(handoff)`, a strong handoff reference, or a projection reference, retain slot 7 lifecycle token, and clear slot 5 on claim. Keep every other handle kind’s tuple layout and transitions unchanged. Add `_bind_n4a_handoff(capability, handoff)` and `_claim_n4a_lifecycle(capability, repository_context, *, claimant, handoff=None)` exactly as in spec §6; N4B claim-specific behavior is tested after its consumer exists in Task 7. `_take_compatibility_primitive(record)` is called only by `claimant="legacy_consume"`; N4B claimant clears slot 5 by rebuilding from slots 0–4 and 6 without reading slot 5. Perform only validation + bit transition + slot clear under lock; projection parsing happens after release.
- [ ] **Step 4: Run GREEN** with the same focused command, then `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py`; expected: direct helper tests prove non-owning metadata and `registered_ref() is handoff`, reject copy/equal/dead/stale/unrelated handles without consuming the live original, and prove exactly one successful claim across valid legacy/N4B claimants, including a barrier-controlled race. Preserve exact one-shot legacy consumption. Both commands are achievable with Tasks 1–2 plus the base; no Task-6 production-result wiring or Task-7 N4B caller is required.
- [ ] **Step 5: Commit** the two listed paths as `fix(gate0): share N4A capability claim lifecycle`.

### Task 3: Capture verifier-owned signed-image source bytes

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`

**Interfaces:**
- Consumes: Tasks 1–2 and the exact registered transient `N4ATransientApplication` plus fixed source layout already present at proposed base.
- Produces: `capture_signed_image_projection_source(application) -> VerifiedSignedImageProjectionSource`, explicit bytes/digests and source identity/context.

- [ ] **Step 1: Write failing tests** `test_source_capture_accepts_only_exact_registered_application`, `test_source_capture_reads_fixed_members_without_following_symlinks`, `test_source_capture_missing_each_member_refuses`, and `test_source_capture_has_no_caller_path_or_parser_selector`. Parametrize each of the seven required source members independently; assert `NOT_OBSERVED`/refusal and no projection result.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'source_capture_'`. Expected: missing capture API or behavioral failures, not collection failure.
- [ ] **Step 3: Implement the fixed path table and no-follow regular-file reads** from the exact registered handle; parse source into explicit immutable members and retain no app path in the projection/source manifest.
- [ ] **Step 4: Run GREEN** with the same command; expected: exact handle accepted, altered/copy handle and every unavailable member refused.
- [ ] **Step 5: Commit** the four listed paths as `feat(gate0): capture verified signed image members`.

### Task 4: Validate complete byte-exact projection and CodeDirectory structure

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`

**Interfaces:**
- Consumes: Task 3 verified source.
- Produces: private `_parse_signed_image_projection_source(source, measured_primitive) -> _ParsedSignedImageProjection` in `macos_stage_b_evidence_projection.py`; validates Mach-O/superblob/CodeDirectory relationships and retains the parsed immutable inputs for Task 5.

- [ ] **Step 1: Write failing tests** `test_superblob_index_relationship_corruptions_refuse`, `test_code_directory_and_special_slot_relationships_refuse`, and `test_slots_minus_four_and_minus_six_are_structural_zero_state_only`. Corruption parametrization includes truncated header/index, aliased/overlapping/out-of-range offsets, invalid blob length/magic, malformed CodeDirectory relation, nonzero −4/−6, and digest mismatch.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'superblob_index or code_directory_and_special or slots_minus_four'`. Expected: named behavior failures; no default bytes accepted.
- [ ] **Step 3: Implement `_ParsedSignedImageProjection` and `_parse_signed_image_projection_source(source, measured_primitive)`; validate the closed structure and preserve exact source byte references without constructing the public projection or canonical identity bytes.
- [ ] **Step 4: Run GREEN** with the same command; expected: malformed structure refuses and valid inputs yield the private parsed value consumed by the next task.
- [ ] **Step 5: Commit** the three listed paths as `feat(gate0): enforce complete projection structure`.

### Task 5: Serialize closed canonical `identity.json`

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`

**Interfaces:**
- Consumes: Task 4 `_ParsedSignedImageProjection` and the exact `N4ABoundaryPrimitive` object.
- Produces: `project_signed_image(source, measured_primitive) -> SignedImageProjection`, including all seven byte-exact source members, validated identities, and `canonical_identity_json_bytes` satisfying spec §8 and the literal fixture SHA.

- [ ] **Step 1: Write failing tests** `test_projected_members_match_retained_source_bytes`, `test_projected_requirements_and_cms_preimages_are_elided`, `test_identity_json_literal_fixture_bytes_and_sha256`, `test_identity_json_repeat_serialization_is_identical`, `test_identity_json_rejects_missing_extra_duplicate_and_wrong_type_fields`, `test_identity_json_contains_primitive_exactly_once`, and `test_identity_json_excludes_prohibited_values_and_post_b_identity`. Fixture bytes and expected SHA are copied literally from spec §8; assert byte length `2110` and SHA-256 `44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310`.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'identity_json_ or projected_members or projected_requirements_and_cms_preimages'`. Expected: public complete projection/serialization is absent or differs from the independent byte fixture/hash.
- [ ] **Step 3: Implement `project_signed_image` using the Task 4 private parsed value, then a closed-schema validator and serializer with bytewise UTF-8 key sorting, compact JSON, exact array ordering, no BOM/no final LF; do not rely on incidental dict order or add manifest fields.
- [ ] **Step 4: Run GREEN** with the same command; expected: projection member bytes match source exactly, only approved elided digests remain, fixture bytes/hash are exact, and all privacy/closure challenges refuse.
- [ ] **Step 5: Commit** the two listed paths as `feat(gate0): pin canonical S9 identity manifest`.

### Task 6: Bind handoff at the existing N4A boundary

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`
- Test support: `tests/gate0/unit/evidence_dag_interface_manifest.py`

**Interfaces:**
- Consumes: Task 1 types; Task 2 registry binding/claim helpers; Task 3 capture API; Task 4 structural validation; Task 5 complete projection API and canonical identity serializer; unchanged fixed measurement leaf.
- Produces: the atomic runtime transition from the existing four-field `N4AProductionResult` to the required five-field successor shape, with the N4A boundary constructor updated in the same task. `measure_and_handoff_n4a(...) -> N4AProductionResult` calls the measurement leaf once, then Tasks 3–5 capture/project, constructs one complete handoff, invokes Task 2 `_bind_n4a_handoff`, and returns exact result/handoff aliases. This task also adds the five-field result-shape and interface-manifest assertions; no optional/default placeholder, fabricated handoff, or compatibility shim is allowed.

- [ ] **Step 1: Write failing tests** `test_n4a_result_legacy_fields_and_additive_handoff_are_exact`, `test_successor_interface_manifest_matches_frozen_spec`, `test_n4a_boundary_returns_exact_primitive_capability_application_aliases`, `test_n4a_measurement_leaf_runs_once_and_same_object_enters_handoff`, and `test_n4a_boundary_has_no_second_primitive_constructor_or_measurement_path`. Assert the exact five-field result names/order/types and manifest, all three `is` invariants (`result.primitive is handoff.measured_primitive`, `result.seal_capability is handoff.capability`, and `result.transient_application is handoff.source_application`), `registered_handoff_ref() is handoff`, slot-7 lifecycle-token identity, and exactly one leaf call.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'n4a_result_legacy_fields_and_additive_handoff_are_exact or successor_interface_manifest_matches_frozen_spec or n4a_boundary_returns_exact_primitive_capability_application_aliases or n4a_measurement_leaf_runs_once_and_same_object_enters_handoff or n4a_boundary_has_no_second_primitive_constructor_or_measurement_path'`. Expected: focused runtime-construction/result-shape/manifest assertions fail against the four-field base result; collection succeeds.
- [ ] **Step 3: Atomically add mandatory `n4b_handoff: N4ASealHandoff` to `N4AProductionResult`, update every existing constructor (including the N4A boundary constructor) in this same task, update the corresponding result-shape/interface-manifest assertions, then call Task-3 capture, Task-4 validation, and Task-5 projection after the single existing measurement leaf. Construct/register the complete handoff using those outputs. Do not use `None`, an Optional/default field, a fabricated handoff, a second primitive constructor/measurement path, or a compatibility shim.**
- [ ] **Step 4: Run GREEN** with the same focused command; then `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py` must pass, including all pre-existing Task-8 cases. The result/handoff `is` invariants above and one-leaf-call assertion must hold.
- [ ] **Step 5: Commit** exactly the four listed paths as `feat(gate0): attach verified N4A seal handoff`.

### Task 7: Prove explicit handoff-only N4B dataflow

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes: Task 1 handoff type, Task 2 claim, Tasks 4–5 projection/manifest, and Task 6 registered complete handoff.
- Produces: `seal_n4b(s7, handoff) -> SealResult`; explicit handoff primitive/projected bytes only.

- [ ] **Step 1: Write failing tests** `test_legacy_primitive_claim_first_blocks_n4b`, `test_n4b_claim_first_blocks_legacy_primitive_consume`, `test_concurrent_legacy_and_n4b_claims_allow_at_most_one`, `test_n4b_claim_never_calls_compatibility_primitive_reader`, `test_n4b_serializes_handoff_primitive_without_recomputation`, `test_n4b_succeeds_with_compatibility_slot_cleared`, `test_n4b_path_never_reads_compatibility_primitive_slot`, `test_wrong_primitive_or_projection_alias_refuses`, and `test_valid_handoff_claim_precedes_content_validation`. Instrument the registry-slot access seam so any N4B read fails the test.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_seal.py tests/gate0/unit/test_evidence_boundary.py -k 'legacy_primitive_claim_first_blocks_n4b or n4b_claim_first_blocks_legacy_primitive_consume or concurrent_legacy_and_n4b_claims_allow_at_most_one or n4b_claim_never_calls_compatibility_primitive_reader or handoff_primitive or compatibility_slot or n4b_path_never_reads_compatibility_primitive_slot or primitive_or_projection_alias or claim_precedes_content'`. Expected: old API cannot carry the measured primitive and complete projection.
- [ ] **Step 3: Implement N4B to use only `handoff.measured_primitive` and `handoff.projection`** after exact handoff claim; do not access compatibility slot or recompute any primitive member.
- [ ] **Step 4: Run GREEN** with the same command; expected: slot-cleared positive case seals and instrumented slot reads remain zero.
- [ ] **Step 5: Commit** the four listed paths as `feat(gate0): seal N4B from explicit immutable handoff`.

### Task 8: Create additive B with exact tree, bytes, and no self-reference

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes: Task 7 validated handoff and S7 anchor.
- Produces: one `SealResult` whose B parent/tree and committed bytes satisfy spec §7.

- [ ] **Step 1: Write failing tests** `test_b_parent_is_exact_s7`, `test_b_adds_exact_eight_fixed_projection_paths`, `test_inherited_s7_entries_are_unchanged`, `test_committed_blobs_match_handoff_projection_bytes`, `test_b_contains_no_commit_tree_or_post_b_self_reference`, and `test_refused_seal_leaves_no_partial_b`. Assert the full tree/path set and reopen each committed blob.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_seal.py -k 'b_parent or b_adds or inherited_s7 or committed_blobs or self_reference or partial_b'`. Expected: missing or incomplete seal behavior fails explicit invariant.
- [ ] **Step 3: Implement staging/commit only after all validation** and compare the committed tree to S7 plus the exact eight paths.
- [ ] **Step 4: Run GREEN** with the same command; expected: exact additive tree and no partial B on every refusal.
- [ ] **Step 5: Commit** the two listed paths as `feat(gate0): enforce additive byte-exact S9 tree`.

### Task 9: Falsify replay, copy, stale, lifetime, and concurrency paths end to end

**Files:**
- Modify: `tests/gate0/unit/test_evidence_boundary.py`
- Modify: `tests/gate0/unit/test_evidence_projection.py`
- Modify: `tests/gate0/unit/test_evidence_seal.py`
- Modify: `tests/gate0/unit/evidence_dag_fixtures.py`

**Interfaces:**
- Consumes: Tasks 1–8 interfaces.
- Produces: synthetic adversarial proof for all acceptance-matrix claim, source-binding, and refusal paths.

- [ ] **Step 1: Write failing tests** `test_copied_handoff_does_not_consume_live_original`, `test_reconstructed_value_equal_handoff_refuses`, `test_dead_registered_handoff_refuses`, `test_stale_handoff_does_not_consume_new_generation`, `test_unrelated_value_equal_handoff_refuses`, `test_handoff_acceptance_uses_registered_ref_is_handoff_not_id`, `test_registry_has_no_projection_or_primitive_byte_fallback`, `test_cross_context_application_projection_pair_refuses`, `test_handoff_from_other_n4a_invocation_refuses`, `test_legacy_then_seal_and_seal_then_legacy_each_allow_one`, `test_concurrent_claim_race_allows_at_most_one`, and `test_slot_poisoning_does_not_change_n4b_primitive_bytes`.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -k 'copied_handoff or reconstructed_value_equal or dead_registered_handoff or stale_handoff or unrelated_value_equal or registered_ref_is_handoff or no_projection_or_primitive_byte_fallback or cross_context_application or other_n4a_invocation or legacy_then_seal or concurrent_claim_race or slot_poisoning'`. Expected: the old ID-based acceptance allows at least one new lifetime/value-equal falsifier to reach or consume the claim incorrectly; the structural identity assertion exposes the absent referent check. Do not attempt to cause/rely on a reused numeric ID.
- [ ] **Step 3: Add only fixture/test instrumentation**; no product edit is permitted in this test-only task. If a behavioral defect is exposed, return it to the owning earlier implementation task for a separately committed correction and rerun dependent verification.
- [ ] **Step 4: Run GREEN** with the same command plus the complete three-file focused suite. Expected: all attacks refuse without consuming the valid original; only one racing claim succeeds.
- [ ] **Step 5: Commit** the four listed paths as `test(gate0): falsify N4A N4B replay and slot fallback`.

### Task 10: Verify direct downstream interface/inventory compatibility

**Files:**
- Modify: `tests/gate0/unit/evidence_dag_interface_manifest.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes: Tasks 1–8 successor type, fixed S9 member inventory and legacy Task-8 behavior.
- Produces: manifest assertions that Task 10 retains transient-app subject; Task 11 retains P19/P20/two digest-only keys; Tasks 12–14/16 refer to eight members; Task 15 unchanged.

- [ ] **Step 1: Write failing tests** `test_downstream_task10_subject_remains_transient_application`, `test_task11_p19_p20_and_measurement_only_keys_are_unchanged`, `test_tasks12_13_14_16_s9_inventory_is_exact`, and `test_task15_has_no_successor_behavior_delta`. Assert only these direct interface/inventory facts; do not redesign downstream behavior.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_seal.py -k 'downstream_task10 or task11_p19 or s9_inventory or task15_has_no'`. Expected: new contract inventory assertions fail until manifest is amended.
- [ ] **Step 3: Update only the existing interface manifest and named assertions**; do not modify Tasks 10–16 product code or tests outside the approved path set.
- [ ] **Step 4: Run GREEN** with the same command; expected: four inventory checks pass with P19/P20 behavior unchanged.
- [ ] **Step 5: Commit** the two listed paths as `test(gate0): pin downstream S9 interface inventory`.

### Task 11: Focused Gate-0 evidence acceptance and false-green challenges

**Files:**
- Test: `tests/gate0/unit/test_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`

**Interfaces:**
- Consumes: Tasks 1–10 final contract.
- Produces: deterministic focused acceptance covering AT01–AT10 without running providers, processes, builds, signing, or media.

- [ ] **Step 1: Add named false-green tests** `test_old_frozen_seal_signature_cannot_accept_new_handoff_contract`, `test_projection_fixture_does_not_supply_expected_values_to_verifier`, `test_manifest_expected_bytes_are_independent_literal`, and `test_missing_member_cannot_be_hidden_by_empty_fixture_default`.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -k 'old_frozen_seal_signature or fixture_does_not_supply_expected or expected_bytes_are_independent or missing_member_cannot'`. Expected: each falsifier detects the deliberately weakened test double/mutant.
- [ ] **Step 3: Make expected values independent and assert verifier refusal**; do not modify product behavior solely to accommodate an invalid fixture.
- [ ] **Step 4: Run GREEN** with the same command and full focused suite. Expected: all four false-green challenges and all AT01–AT10 applicable cases pass.
- [ ] **Step 5: Commit** only the four listed test/support paths as `test(gate0): harden successor acceptance against false greens`.

### Task 12: Focused and broad Gate-0 verification, candidate/evidence freeze, and handoff

**Files:**
- Existing allowed product/test paths only; evidence paths listed in this plan only after separate authorization.

**Interfaces:**
- Consumes: Tasks 1–11 commits on the separately authorized execution branch.
- Produces: verified local/synthetic implementation candidate, exact test evidence and explicit unresolved Problem disposition; no canonical integration or Gate promotion.

- [ ] **Step 1: Run focused successor verification** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py`; expected: every collected focused Task-8/9 case passes. Report collected/pass/fail/error/skip/xfail counts; focused success is not broad regression.
- [ ] **Step 2: Run actual interface-manifest tests** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_constants.py::test_plan_owned_interface_manifest_is_unique_and_complete tests/gate0/unit/test_evidence_boundary.py::test_successor_interface_manifest_matches_frozen_spec`; expected: two named tests collected and passed. Do not pass `evidence_dag_interface_manifest.py` as a pytest target; it is data-only.
- [ ] **Step 3: Run established broad local/synthetic Gate-0 unit regression** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q -ra tests/gate0/unit`; this exact suite and 1,341-pass historical baseline are recorded in `docs/agent-runs/run-20260927-g0r/ledger.md`, `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-g0-rev18/handoff.json`, and `.orchestration/goals/goal-20260924-g0-rev18/state.json`; expected: all collected cases pass, zero failures/errors/unexpected xpasses. The current G0 history records 1,341 passed at base `4c1e39b…`; future count is the actual collected count after these new tests and is not hard-coded. Retain the `-ra` report and enumerate every skip/xfail by node id; reconcile each to the prior accepted inventory and its explicit reason. Any new or unexplained skip/xfail blocks completion. This suite is local/unit synthetic coverage only and does not run provider/model/cloud calls, protected/archive media, build/sign/codesign, profile measurement, live Stage-B, or install dependencies.
- [ ] **Step 4: Complete all product/test behavior changes; run `git diff --check`; confirm exact changed product/test paths. Commit every final authorized source/test change before candidate freeze. If any product/test byte changes after the verification in Steps 1–3, rerun all three required verification commands before freezing.
- [ ] **Step 5: Freeze the candidate** by recording `IMPLEMENTATION_CANDIDATE_SHA=<exact source/test candidate>` after all verification passes. Product/test bytes are immutable for this candidate from this point forward.
- [ ] **Step 6: Only after candidate freeze, write/commit implementation evidence and ledger files. Before each post-candidate evidence commit, stage only the exact approved evidence paths and compare `git diff --cached --name-only` with the authorized evidence-path list; after committing, run `git diff-tree --no-commit-id --name-only -r <commit>` and require every path to be in that list and no product/test path. Its commit statement is “evidence paths only.” Record `FINAL_EVIDENCE_HEAD=<later evidence commit>` separately from the candidate SHA. Never combine product/test and evidence modifications in one post-freeze commit.
- [ ] **Step 7: If any product/test byte changes after candidate freeze, invalidate that candidate; do not patch it under the evidence head. Create and record a new candidate SHA and rerun all three required verification commands before writing further evidence. Evidence may not precede candidate freeze.


## Dependency order and executable GREEN rule

Topological order: **Task 1 → Task 2 → Task 3 → Task 4 → Task 5 → Task 6 → Task 7 → Task 8 → Tasks 9 and 10 (independent after 8) → Task 11 → Task 12**. Tasks 9 and 10 may run in either order after Task 8; Task 11 waits for both.

- Task 1 consumes only frozen spec/base types and produces the four shared value types plus data-only type-manifest declarations. It does not change the existing four-field `N4AProductionResult` or test boundary registration behavior.
- Task 2 consumes the Task-1 `N4ASealHandoff` type and base registry behavior; it produces the lock, weakref registration, and shared claim helper. Its direct helper-level GREEN covers exact lifetime/claim falsifiers and the legacy consumer only; no Task-6 result/constructor wiring or future N4B caller is required.
- Task 3 consumes Task 1 plus the pre-existing base transient-application registration/source layout; it produces the source-capture API.
- Task 4 consumes Task 3 source output and produces structural parsing/provenance validation.
- Task 5 consumes Task 4 parser output and produces complete projection and canonical serialization.
- Task 6 consumes Tasks 1–5 plus the pre-existing measurement leaf and Task 2 registration helper; it atomically adds the mandatory result field, updates the same boundary constructor and result/interface manifest assertions, and produces the complete registered handoff. No intermediate four-to-five-field inconsistency is a committed task state.
- Task 7 consumes Tasks 2, 5, and 6 and produces explicit-handoff N4B sealing.
- Task 8 consumes Task 7 and produces the exact additive B tree.
- Tasks 9 and 10 independently consume Tasks 1–8: Task 9 produces end-to-end adversarial tests and Task 10 produces downstream inventory assertions.
- Task 11 consumes Tasks 1–10 and produces false-green acceptance checks. Task 12 consumes the complete prior implementation/test tree and performs verification/freeze only.

Every task uses TDD in this order: write the named failing test, run that task's RED command and confirm an intended assertion/API failure (not collection/import failure), make only the assigned minimal change, run its GREEN command before any later task begins, then commit exactly the Files block paths. Each GREEN command is therefore executable against only its task and predecessors. In particular, Task 1 leaves every base constructor valid; Task 2 uses the Task-1 handoff type directly without Task-6 wiring; Task 6 owns the required result-field/constructor/manifest transition as one change. No task consumes a future symbol. Every `Consumes:` item is either explicitly tied to an earlier task above or is identified as a pre-existing exact base interface.
