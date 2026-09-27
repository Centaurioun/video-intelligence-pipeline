# Gate-0 V7 Task-9 Projection/Dataflow Successor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the approved additive N4A-to-N4B handoff and byte-exact local/synthetic S9 projection while preserving accepted Task-8 behavior.

**Architecture:** The N4A verifier boundary captures a complete immutable projection from the exact registered transient application, forwards the one measured primitive in an immutable handoff, and registers exact-instance metadata. N4B and the retained legacy consumer atomically compete for one capability claim; N4B reads all bytes only from the explicit handoff and creates an additive B only after validation.

**Tech Stack:** Python, `threading.Lock`, frozen dataclasses, pytest, Git object/tree operations already used by Gate-0; no new dependencies.

**Spec:** `docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md`

## Global Constraints

- Local/synthetic-only; no protected/archive media, provider/model/cloud, network egress, build/sign/codesign, profile measurement, pilot/live execution, or Gate promotion.
- No dependency install/download; use the already configured Gate-0 test environment.
- Tasks 1–7 and the five-field `N4ABoundaryPrimitive` remain unchanged.
- Preserve `_consume_n4a_primitive(capability, repository_context)` exact-object one-shot behavior; unify its claim with N4B for N4A capabilities only.
- N4B primitive source is exclusively `handoff.measured_primitive`; registry primitive-slot reads are forbidden.
- Missing/unavailable bytes refuse as `NOT_OBSERVED`; never fabricate empty/zero bytes.
- Candidate commits/evidence remain distinct. Do not integrate to canonical `main`, promote a Gate, or use rejected candidate `5ac908cf46ce19076af66f2926fd32ceccc9d291` as base or patch source.
- Use `test-driven-development` for each behavior change, `systematic-debugging` after unexpected failures, and `verification-before-completion` at the end.
- The lawful proposed base is `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2` only if separately authorized and still compatible at execution start.

## Review Focus

- Legacy consumer and N4B racing/ordering must yield at most one claim: Task 3 names bidirectional and barrier-controlled concurrent tests.
- Registry slot clearing/poisoning must not affect N4B bytes: Task 7 names slot-poisoning and read-instrumentation tests.
- Cross-generation/copy objects must not consume the valid original: Task 3 and Task 9 name exact falsifiers.
- Malformed retained bytes must not create partial B or permit retry after a valid claim: Task 8 names each rejection and no-B assertion.
- Canonical manifest serialization must be byte stable and privacy closed: Task 6 pins the literal fixture and tests unknown/missing/wrong types.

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

### Task 1: Freeze successor shared types and interface manifest

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- Test support: `tests/gate0/unit/evidence_dag_interface_manifest.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes: exact schemas in successor spec §§4–6.
- Produces: frozen `CodeDirectoryIdentity`, `SignedImageProjection`, `VerifiedSignedImageProjectionSource`, `N4ASealHandoff`, and additive `N4AProductionResult.n4b_handoff`; exact API signature manifest.

- [ ] **Step 1: Write failing interface tests** `test_successor_projection_and_handoff_dataclass_fields_are_exact`, `test_n4a_result_legacy_fields_and_additive_handoff_are_exact`, and `test_successor_interface_manifest_matches_frozen_spec`. Assert exact `generation_identity: str`, `repository_context: VerifiedRepositoryContext`, `_consume_n4a_primitive(capability: N4ASealCapability, repository_context: VerifiedRepositoryContext) -> N4ABoundaryPrimitive`, all new exact signatures, field names/order/types and frozen state.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'successor_projection_and_handoff_dataclass_fields_are_exact or n4a_result_legacy_fields_and_additive_handoff_are_exact or successor_interface_manifest_matches_frozen_spec'`. Expected: fail on missing successor symbols/field/signatures, not collection/import failure.
- [ ] **Step 3: Implement only the frozen types and manifest inventory** in `macos_stage_b_evidence_constants.py`; do not add behavior or selectors.
- [ ] **Step 4: Run GREEN** with the same command; expected: all three named tests pass.
- [ ] **Step 5: Commit** only the two listed paths as `feat(gate0): define successor N4A handoff types`.

### Task 2: Bind handoff at the existing N4A boundary

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`

**Interfaces:**
- Consumes: Task 1 types; unchanged fixed measurement leaf; `capture_signed_image_projection_source(application)` and `project_signed_image(source, measured_primitive)`.
- Produces: `measure_and_handoff_n4a(...) -> N4AProductionResult` with one `n4b_handoff` and exact result/handoff aliases.

- [ ] **Step 1: Write failing tests** `test_n4a_boundary_returns_exact_primitive_capability_application_aliases`, `test_n4a_measurement_leaf_runs_once_and_same_object_enters_handoff`, and `test_n4a_boundary_has_no_second_primitive_constructor_or_measurement_path`. Assert all three `is` invariants plus registry-slot identity while live and exactly one leaf call.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'n4a_boundary_returns_exact_primitive_capability_application_aliases or n4a_measurement_leaf_runs_once_and_same_object_enters_handoff or n4a_boundary_has_no_second_primitive_constructor_or_measurement_path'`. Expected: focused behavioral assertions fail against old result shape.
- [ ] **Step 3: Add boundary-owned source capture/projection calls after the existing leaf and construct exactly one handoff** using the leaf-returned primitive object, existing capability, projection, and exact application.
- [ ] **Step 4: Run GREEN** with the same command; then `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py` must pass, including all pre-existing Task-8 cases.
- [ ] **Step 5: Commit** only the three listed paths as `feat(gate0): attach verified N4A seal handoff`.

### Task 3: Replace split N4A lifecycle markers with one shared atomic claim

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes: Task 1 `N4ASealHandoff`; current exact-instance registry/context/generation validation.
- Produces: shared claim protected by boundary module `_REGISTRY_LOCK` and used by `_consume_n4a_primitive(capability, repository_context: VerifiedRepositoryContext)` plus the private N4B claim path; other handle-kind transitions stay unchanged.

- [ ] **Step 1: Write failing tests** `test_n4a_registry_lock_is_module_level_nonreentrant_thread_lock`, `test_all_registry_access_sites_are_lock_guarded`, `test_legacy_primitive_claim_first_blocks_n4b`, `test_n4b_claim_first_blocks_legacy_primitive_consume`, `test_concurrent_legacy_and_n4b_claims_allow_at_most_one`, `test_invalid_handoff_does_not_consume_live_original`, `test_valid_claim_clears_compatibility_slot_once`, and `test_n4b_claim_never_calls_compatibility_primitive_reader`. Concurrency test starts both valid claimants behind a `threading.Barrier` and asserts exactly one succeeds (there are two valid claim attempts, with no other refusal condition); it does not require a predetermined winner.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k 'n4a_registry_lock or all_registry_access_sites or legacy_primitive_claim_first_blocks_n4b or n4b_claim_first_blocks_legacy_primitive_consume or concurrent_legacy_and_n4b_claims_allow_at_most_one or invalid_handoff_does_not_consume_live_original or valid_claim_clears_compatibility_slot_once or n4b_claim_never_calls_compatibility_primitive_reader'`. Expected: current subject has no module-level lock and legacy/N4B shared claim API is absent.
- [ ] **Step 3: Implement exactly one `threading.Lock()` named `_REGISTRY_LOCK` in `macos_stage_b_evidence_boundary.py`, created at module import and used for every `_REGISTRY` read/write across all handle kinds. The lock is non-reentrant so accidental nested acquisition cannot be hidden; each operation acquires it once and inner helpers are explicitly lock-free. For N4A seal-capability tuples, use existing slot 4 `used` as the sole claim bit, repurpose slot 6 from the N4A primitive-consumed boolean to `(id(handoff), capability_registration_token)`, retain slot 7 lifecycle token, and clear slot 5 on claim. Keep every other handle kind’s tuple layout and transitions unchanged. Add `_claim_n4a_lifecycle(capability, repository_context, *, claimant, handoff=None)` exactly as in spec §6. `_take_compatibility_primitive(record)` is called only by `claimant="legacy_consume"`; N4B claimant clears slot 5 by rebuilding from slots 0–4 and 6 without reading slot 5. Perform only validation + bit transition + slot clear under lock; projection parsing happens after release.
- [ ] **Step 4: Run GREEN** with the same command, then the full `test_evidence_boundary.py`; expected: each valid identity can claim once and old accepted tests remain green.
- [ ] **Step 5: Commit** the two listed paths as `fix(gate0): share N4A capability claim lifecycle`.

### Task 4: Capture verifier-owned signed-image source bytes

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`

**Interfaces:**
- Consumes: exact registered transient `N4ATransientApplication` from Task 2.
- Produces: `capture_signed_image_projection_source(application) -> VerifiedSignedImageProjectionSource`, explicit bytes/digests and source identity/context.

- [ ] **Step 1: Write failing tests** `test_source_capture_accepts_only_exact_registered_application`, `test_source_capture_reads_fixed_members_without_following_symlinks`, `test_source_capture_missing_each_member_refuses`, and `test_source_capture_has_no_caller_path_or_parser_selector`. Parametrize each of the seven required source members independently; assert `NOT_OBSERVED`/refusal and no projection result.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'source_capture_'`. Expected: missing capture API or behavioral failures, not collection failure.
- [ ] **Step 3: Implement the fixed path table and no-follow regular-file reads** from the exact registered handle; parse source into explicit immutable members and retain no app path in the projection/source manifest.
- [ ] **Step 4: Run GREEN** with the same command; expected: exact handle accepted, altered/copy handle and every unavailable member refused.
- [ ] **Step 5: Commit** the four listed paths as `feat(gate0): capture verified signed image members`.

### Task 5: Validate complete byte-exact projection and CodeDirectory structure

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Test support: `tests/gate0/unit/evidence_dag_fixtures.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`

**Interfaces:**
- Consumes: Task 4 verified source.
- Produces: `project_signed_image(source, measured_primitive) -> SignedImageProjection`, seven exact source byte fields, two approved digests, slot state and parsed identity.

- [ ] **Step 1: Write failing tests** `test_all_seven_retained_members_are_byte_exact`, `test_each_missing_projection_member_refuses_independently`, `test_superblob_index_relationship_corruptions_refuse`, `test_code_directory_and_special_slot_relationships_refuse`, `test_requirements_and_cms_preimages_are_elided`, and `test_slots_minus_four_and_minus_six_are_structural_zero_state_only`. Corruption parametrization includes truncated header/index, aliased/overlapping/out-of-range offsets, invalid blob length/magic, malformed CodeDirectory relation, nonzero −4/−6, and digest mismatch.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'byte_exact or missing_projection or superblob_index or code_directory_and_special or preimages_are_elided or slots_minus_four'`. Expected: named behavior failures; no default bytes accepted.
- [ ] **Step 3: Implement closed structure parsing and explicit projection construction**; copy source bytes unchanged and compute only the two permitted elided digests and required CodeDirectory identities.
- [ ] **Step 4: Run GREEN** with the same command; expected: retained byte equality and all malformed cases refuse before a `SignedImageProjection` is returned.
- [ ] **Step 5: Commit** the three listed paths as `feat(gate0): enforce complete projection structure`.

### Task 6: Serialize closed canonical `identity.json`

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Test: `tests/gate0/unit/test_evidence_projection.py`

**Interfaces:**
- Consumes: Task 5 projection and the exact `N4ABoundaryPrimitive` object.
- Produces: `SignedImageProjection.canonical_identity_json_bytes` satisfying spec §8 and the literal fixture SHA.

- [ ] **Step 1: Write failing tests** `test_identity_json_literal_fixture_bytes_and_sha256`, `test_identity_json_repeat_serialization_is_identical`, `test_identity_json_rejects_missing_extra_duplicate_and_wrong_type_fields`, `test_identity_json_contains_primitive_exactly_once`, and `test_identity_json_excludes_prohibited_values_and_post_b_identity`. Fixture bytes and expected SHA are copied literally from spec §8; assert byte length `2110` and SHA-256 `44391c8f9e0bde48dd2a5738526428f993056e7bf1a3a211f2f9def8b78ec310`.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_projection.py -k 'identity_json_'`. Expected: serialization absent or differs from literal bytes/hash.
- [ ] **Step 3: Implement a closed-schema validator and serializer** with bytewise UTF-8 key sorting, compact JSON, exact array ordering, no BOM/no final LF; do not rely on incidental dict order or add manifest fields.
- [ ] **Step 4: Run GREEN** with the same command; expected: fixture bytes/hash exact and all privacy/closure challenges refuse.
- [ ] **Step 5: Commit** the two listed paths as `feat(gate0): pin canonical S9 identity manifest`.

### Task 7: Prove explicit handoff-only N4B dataflow

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes: Task 1 handoff, Task 3 claim, Task 5 projection, Task 6 manifest.
- Produces: `seal_n4b(s7, handoff) -> SealResult`; explicit handoff primitive/projected bytes only.

- [ ] **Step 1: Write failing tests** `test_n4b_serializes_handoff_primitive_without_recomputation`, `test_n4b_succeeds_with_compatibility_slot_cleared`, `test_n4b_path_never_reads_compatibility_primitive_slot`, `test_wrong_primitive_or_projection_alias_refuses`, and `test_valid_handoff_claim_precedes_content_validation`. Instrument the registry-slot access seam so any N4B read fails the test.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_seal.py tests/gate0/unit/test_evidence_boundary.py -k 'handoff_primitive or compatibility_slot or primitive_or_projection_alias or claim_precedes_content'`. Expected: old API cannot carry the measured primitive and complete projection.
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

### Task 9: Falsify replay, copy, stale, and concurrency paths end to end

**Files:**
- Modify: `tests/gate0/unit/test_evidence_boundary.py`
- Modify: `tests/gate0/unit/test_evidence_projection.py`
- Modify: `tests/gate0/unit/test_evidence_seal.py`
- Modify: `tests/gate0/unit/evidence_dag_fixtures.py`

**Interfaces:**
- Consumes: Tasks 1–8 interfaces.
- Produces: synthetic adversarial proof for all acceptance-matrix claim, source-binding, and refusal paths.

- [ ] **Step 1: Write failing tests** `test_copied_handoff_does_not_consume_live_original`, `test_stale_handoff_does_not_consume_new_generation`, `test_cross_context_application_projection_pair_refuses`, `test_handoff_from_other_n4a_invocation_refuses`, `test_legacy_then_seal_and_seal_then_legacy_each_allow_one`, `test_concurrent_claim_race_allows_at_most_one`, and `test_slot_poisoning_does_not_change_n4b_primitive_bytes`.
- [ ] **Step 2: Run RED** `PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_projection.py tests/gate0/unit/test_evidence_seal.py -k 'copied_handoff or stale_handoff or cross_context_application or other_n4a_invocation or legacy_then_seal or concurrent_claim_race or slot_poisoning'`. Expected: copied/stale/cross-boundary attempts expose a focused refusal/claim discrepancy.
- [ ] **Step 3: Add only fixture/test instrumentation and minimal fixes within existing assigned product paths**; no new path and no weakened identity check.
- [ ] **Step 4: Run GREEN** with the same command plus the complete three-file focused suite. Expected: all attacks refuse without consuming the valid original; only one racing claim succeeds.
- [ ] **Step 5: Commit** the four listed paths as `test(gate0): falsify N4A N4B replay and slot fallback`.

### Task 10: Verify direct downstream interface/inventory compatibility

**Files:**
- Modify: `tests/gate0/unit/evidence_dag_interface_manifest.py`
- Test: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes: Tasks 1–9 successor type, fixed S9 member inventory and legacy Task-8 behavior.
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
- [ ] **Step 4: Run `git diff --check` and compare exact changed paths** against separately authorized product/test/evidence paths; expected: no whitespace errors and no out-of-domain path.
- [ ] **Step 5: Record candidate head, focused and broad commands/results, skip/xfail reconciliation, changed paths, exact evidence identities, remaining Problem state, and no-promotion/no-main-integration disposition** in the separately authorized implementation evidence packet.
- [ ] **Step 6: Commit** only authorized implementation evidence and source/test changes with step-specific messages; do not merge to main.

## Dependency order

Tasks 1 → 2 → 3; Task 4 follows 2; Task 5 follows 4; Task 6 follows 5; Task 7 follows 3 and 6; Task 8 follows 7; Task 9 follows 8; Task 10 follows 8; Task 11 follows 9 and 10; Task 12 follows 11. Task 10 can proceed once Task 8 completes; no dependent work is to be manufactured to fill capacity.
