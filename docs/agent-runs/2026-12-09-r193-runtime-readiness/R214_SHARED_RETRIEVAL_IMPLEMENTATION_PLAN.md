# R214 Shared Retrieval Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` to implement this plan. The R214 implementation release will specify writer ownership and whether any independent native execution roots are authorized. Do not create subagents or overlapping writers under this planning packet.

**Goal:** Add a separately versioned EmbeddingGemma 2 direct-modality POINT and VIDEO_WINDOW representation to the existing shared retrieval runtime, preserving P1.3 compatibility and allowing a bounded synthetic qualification from an exact trusted pre-call binding.

**Architecture:** Extend the current profile, controlled loader, qualification and serving paths with explicit v2 dispatch. Use a distinct pre-call binding for provisional synthetic qualification so the attempt can load once and produce its own qualification receipt without bypassing receipt-gated normal serving. Reuse existing typed index, provisional persistence, retrieval and admission contracts.

**Tech Stack:** Python dataclasses and canonical JSON/SHA-256 identities; existing Sentence Transformers/PyTorch local MPS runtime; current `EG2QualificationSession`; existing POINT and VIDEO_WINDOW persistence and serving.

**Spec:** `docs/agent-runs/2026-12-09-r193-runtime-readiness/R214_SHARED_RETRIEVAL_INTEGRATION_DESIGN.md`

## Global Constraints

- Keep P1.3 profile IDs, serialized fingerprint payloads, receipts and stored generations readable and unchanged.
- New profile IDs are `vip07-real-eg2-point-direct-modality-v2` and `vip07-real-eg2-video-direct-modality-v2`, after collision and pair-family tests.
- Preserve V2 pinned checkpoint, exact 49-package lock, offline-only loading, local MPS and configured bfloat16.
- Use one physical model load for both POINT and VIDEO_WINDOW runtime capabilities in a qualification campaign.
- New runtime vectors must meet the existing 768D float32 L2 norm tolerance of `1e-6`.
- Pre-call binding, profile fingerprints, receipts, index-generation identities and query capability must match exactly; mismatches refuse before load or persistence as applicable.
- Test doubles cannot produce a real qualification receipt or enter real-model admission/serving.
- Provisional synthetic qualification remains isolated; it does not grant normal admission or real-media evaluation.
- Preserve source-native integer PTS, rational timebase, immutable sources and existing evidence classifications.
- No R191 real-media, provider, archive, production or Gate authority is granted by this plan.

## Review Focus

- Legacy-to-v2 profile or receipt mixing: prove both cross-version directions refuse while historical matching behavior remains valid.
- Pre-call binding substitution or staleness: prove model, processor/tokenizer, runtime, source-code and POINT/VIDEO_WINDOW generation mismatches refuse before loading.
- Model-entry mutation after call: prove entry-time tensor digests are immutable and are not mislabeled as internal consumption.
- Test-double promotion: prove it cannot create an actual-model qualification receipt or normal admission.
- Synthetic qualification escape: prove an unqualified or synthetic-only result cannot trigger real-media admission/serving or production profile activation.

---

## Future Implementation Path and Ownership Map

The R214 implementation writer owns the profile, binding, loader and qualification contract serially. Those paths share fingerprints and must not be written concurrently. The compatibility matrix has independent test seams after those contracts are frozen. The actual model run is last and remains in a separate execution/evidence identity.

| Area | Exact path | Responsibility |
|---|---|---|
| Candidate identity | Create `src/vip_fvs/eg2_candidate_identity.py` | Canonical binding schema, deterministic serialization, digest validation and pre-load candidate binding validation. |
| Profile contracts | `src/vip_fvs/local_semantic.py` | Optional versioned representation identity, legacy-compatible fingerprinting, v2 profile validation and strict shared vector checks. |
| Runtime admission | `src/vip_fvs/representation_admission.py` | Exact legacy/v2 profile-receipt binding, candidate binding reference checks and no cross-version reuse. |
| One-load runtime factory | `src/vip_fvs/eg2_model_loader.py` | Explicit profile-version dispatch; v2 candidate qualification load and receipt-first v2 serving bundle; retain one shared physical model. |
| Qualification and receipts | `src/vip_fvs/eg2_qualification.py`, `src/vip_fvs/eg2_runtime.py` | Bind candidate execution and expected index identities; preserve one-load counters/evidence; require 1e-6 vectors; generate qualifying or failure receipt with exact binding. |
| Startup trust/cache | `src/vip_fvs/trusted_discovery_context.py` | Validate explicit v2 binding inputs before loading and include binding/profile digest in process-local bundle cache identity. |
| CLI route | `src/vip_fvs/cli.py` | Add explicit v2 VIDEO_WINDOW profile selection; never silently substitute or reuse the P1.3 profile flag. |
| Serving | `src/vip_fvs/video_serving.py` | Preserve real controlled-runtime path; ensure Text→VIDEO_WINDOW uses the v2 video runtime and admitted matching generation. Change only if tests show the existing seam lacks the required explicit binding. |
| Persistence | `experiments/persistent_local_index/video_persistence.py` | Modify only if required to persist and validate the v2 qualification-binding digest and generation commitments; retain legacy schema readers and fail closed on unsupported v2 data. |
| Profile tests | `tests/vip_fvs/unit/test_local_semantic.py`, `tests/vip_fvs/adversarial/test_local_semantic_identity.py` | Legacy fingerprint identity, v2 contract construction and strict vector tolerance. |
| Admission tests | `tests/vip_fvs/unit/test_representation_admission.py`, `tests/vip_fvs/integration/test_real_eg2_product_activation.py` | Compatibility matrix, matching v2 receipt/binding and preserved legacy admission. |
| Loader/startup tests | `tests/vip_fvs/integration/test_eg2_runtime_persistence.py`, `tests/vip_fvs/unit/test_trusted_discovery_context.py`, `tests/vip_fvs/adversarial/test_real_cli_isolation.py` | Pre-load refusal, exact V2 binding, one-load bundle and unchanged trust boundary. |
| Qualification tests | `tests/vip_fvs/unit/test_eg2_qualification.py`, `tests/vip_fvs/unit/test_eg2_runtime.py` | Candidate qualification receipt, model-load/input accounting and strict output contract. |
| Serving tests | `tests/vip_fvs/unit/test_video_serving.py`, `tests/vip_fvs/integration/test_video_serving.py`, `tests/vip_fvs/integration/test_video_reference_cli.py` | Explicit v2 text-to-video query and profile/generation refusal. |
| Persistence tests | `experiments/persistent_local_index/tests/test_video_persistence.py` | Binding digest and generation commitment consistency if persistence schema changes. |

## Task 1: Freeze versioned profile identities without changing P1.3

**Files:** `src/vip_fvs/local_semantic.py`; `tests/vip_fvs/unit/test_local_semantic.py`; `tests/vip_fvs/adversarial/test_local_semantic_identity.py`.

**Interfaces:** Add `DirectModalityEG2Identity` as a frozen value object. Its canonical method returns a stable mapping containing representation ID/version, model inventory, processor/tokenizer commitments, effective modality-config digest, runtime lock/environment identity, source implementation identity, prompt, route contract and preprocessing policy. Add optional `representation_identity: DirectModalityEG2Identity | None = None` to `RealEG2Profile`. If absent, the existing profile fingerprint payload must remain exactly byte-compatible; if present, append the canonical versioned identity record. Dispatch validation to the existing P1.3 validator when absent and to a v2 validator when present.

- [ ] Add `test_p13_profile_fingerprints_remain_exact` using the frozen current POINT and VIDEO_WINDOW profile fingerprints from the R214 base.
- [ ] Run the focused legacy identity test and verify the new test fails if a legacy key, value or serialization order changes.
- [ ] Add `test_direct_modality_identity_requires_complete_committed_fields` for malformed or missing processor, tokenizer, lock, environment, source-code and route digests.
- [ ] Add `test_direct_modality_point_and_video_profiles_are_distinct` for the proposed pair IDs and different profile fingerprints while sharing the same model/runtime commitments.
- [ ] Implement the optional canonical identity block and explicit v1/v2 validator dispatch in `local_semantic.py`; retain default v1 behavior.
- [ ] Add `test_v2_real_vectors_use_one_e_minus_six_norm_tolerance`; assert the 1e-5-only sample is refused and the 1e-6-valid vector is accepted.
- [ ] Run `pytest tests/vip_fvs/unit/test_local_semantic.py tests/vip_fvs/adversarial/test_local_semantic_identity.py -q`.

## Task 2: Add a canonical pre-call candidate binding

**Files:** create `src/vip_fvs/eg2_candidate_identity.py`; tests in `tests/vip_fvs/unit/test_eg2_candidate_identity.py`.

**Interfaces:** `EG2CandidatePrecallBinding.from_mapping(value) -> EG2CandidatePrecallBinding`, `.canonical_record() -> dict[str, object]`, `.sha256 -> str`, and `validate_candidate_precall_binding(binding, *, expected_source_commit, observed_runtime, model_inventory, point_profile, video_profile, point_generation, video_generation, campaign_id) -> None`.

The closed schema must bind the R214 campaign/authorization reference, synthetic-only mode, candidate source commit/tree and relevant source digests, immutable model revision/inventory and weight identity, processor and tokenizer digests, effective modality-config digest, V2 lock and package/interpreter identity, both v2 profile fingerprints, exact POINT and VIDEO_WINDOW spaces/generation/revision IDs plus config digests, prompt/preprocessing policy and resource ceilings. Reject duplicate/unknown keys, symlinked binding files, noncanonical or invalid hashes, missing fields and mutable or ambient overrides.

- [ ] Add tests for canonical stable digest, duplicate and unknown keys, malformed/missing digest, changed source commit, changed V2 lock/package set, changed tokenizer/processor digest, profile swap and either expected index-generation mismatch.
- [ ] Verify every invalid binding refuses before any loader callback is invoked.
- [ ] Implement the closed-schema dataclass and validation function without reading user/environment-selected model roots or URLs.
- [ ] Run `pytest tests/vip_fvs/unit/test_eg2_candidate_identity.py -q`.

## Task 3: Dispatch versioned profiles through the existing one-load factory

**Files:** `src/vip_fvs/eg2_model_loader.py`; tests in `tests/vip_fvs/integration/test_eg2_runtime_persistence.py`.

**Interfaces:** Retain `_build_real_eg2_profiles(...)` default output unchanged. Add `_build_direct_modality_eg2_profiles(identity: DirectModalityEG2Identity, ...) -> tuple[RealEG2Profile, RealEG2Profile]`. Add an explicit keyword `representation_version: Literal["p13-v1", "direct-modality-v2"] = "p13-v1"` to controlled/bundle construction; require a validated binding for v2. The v2 qualification factory returns the same POINT and VIDEO_WINDOW wrappers over one loaded model.

- [ ] Add `test_legacy_factory_default_profiles_and_fingerprints_unchanged`.
- [ ] Add `test_v2_factory_rejects_missing_or_mismatched_precall_binding_before_load` with a load spy that must remain at zero calls.
- [ ] Add `test_v2_point_and_video_runtime_share_one_physical_model` using a deterministic model-free loader seam; assert distinct profiles and one constructor invocation.
- [ ] Add `test_receipt_first_v2_serving_bundle_requires_matching_qualified_receipt` and keep the pre-load admission check before the model constructor.
- [ ] Implement explicit builder/factory dispatch and propagate exact profile identities to both runtime wrappers. Keep `_build_real_eg2_profiles()` unchanged for default/legacy callers.
- [ ] Run `pytest tests/vip_fvs/integration/test_eg2_runtime_persistence.py -q`.

## Task 4: Bind provisional qualification and prevent cross-version admission

**Files:** `src/vip_fvs/representation_admission.py`; `src/vip_fvs/eg2_qualification.py`; `src/vip_fvs/eg2_runtime.py`; tests in `tests/vip_fvs/unit/test_representation_admission.py`, `tests/vip_fvs/unit/test_eg2_qualification.py`, and `tests/vip_fvs/unit/test_eg2_runtime.py`.

**Interfaces:** Add the candidate-binding digest and exact expected POINT/VIDEO_WINDOW generation identities to the v2 qualification receipt. The controlled v2 qualification path validates the binding before `EG2QualificationSession.execute_model_load()`, then performs its existing synthetic provisional persistence/retrieval using both v2 profiles. Admission checks the receipt's pair of v2 fingerprints and binding digest against the expected trusted binding. Historical v1 receipt schema and profile checks continue to use their existing canonical values.

- [ ] Add the complete matrix tests: v1 profile+v1 receipt accepted as before; v2 profile+v1 receipt refused; v1 profile+v2 receipt refused; v2 pair+matching binding eligible; processor/lock/source/index commitment mismatch refused; point/video profile swap refused; test double refused for real qualification; unqualified R213 experiment refused for normal admission; synthetic-only receipt refused for real-media authority.
- [ ] Add `test_v2_qualification_is_provisional_before_admission_and_binds_expected_generations`: the candidate runtime can execute only the bounded qualification path under its trusted binding; an absent final receipt cannot enter normal serving/admission.
- [ ] Add `test_failure_receipt_retains_binding_and_load_or_input_budget_state`.
- [ ] Implement version-aware receipt validation without weakening `is_controlled_real_runtime`, pre-load validation or `AdmissionDisposition` requirements.
- [ ] Run `pytest tests/vip_fvs/unit/test_representation_admission.py tests/vip_fvs/unit/test_eg2_qualification.py tests/vip_fvs/unit/test_eg2_runtime.py -q`.

## Task 5: Connect startup and Text→VIDEO_WINDOW serving

**Files:** `src/vip_fvs/trusted_discovery_context.py`; `src/vip_fvs/cli.py`; `src/vip_fvs/video_serving.py` only where a source test proves a binding check is missing. Tests: `tests/vip_fvs/unit/test_trusted_discovery_context.py`, `tests/vip_fvs/adversarial/test_real_cli_isolation.py`, `tests/vip_fvs/unit/test_video_serving.py`, `tests/vip_fvs/integration/test_video_serving.py`, `tests/vip_fvs/integration/test_video_reference_cli.py`.

**Interfaces:** Extend the real startup config with an explicit profile version and trusted binding path/digest. Extend process cache identity to include the binding digest and representation pair. Add a separate CLI value for `vip07-real-eg2-video-direct-modality-v2`; select the matching receipt-first v2 bundle. Keep the existing historical profile flag mapped only to the historical profile. `search_admitted_video()` must query the VIDEO_WINDOW runtime's text encoder and require exact VIDEO_WINDOW profile and admitted generation identity.

- [ ] Add CLI/startup tests: legacy flag with legacy receipt remains accepted; v2 flag with legacy receipt refuses; missing v2 binding refuses; altered binding, request-supplied override or wrong generation refuses; v2 text query to matching v2 video generation succeeds under controlled test plumbing.
- [ ] Add a process-cache test that changing only the binding digest invalidates and reloads the cached bundle, while identical binding/profile inputs reuse one bundle.
- [ ] Add query-serving tests proving v2 text embedding uses the video profile fingerprint and vectors from POINT or P1.3 video profiles cannot be queried against the v2 video index.
- [ ] Implement only the explicit versioned startup and CLI branches. Retain reference-route synthetic-only restrictions and normal real admission checks.
- [ ] Run `pytest tests/vip_fvs/unit/test_trusted_discovery_context.py tests/vip_fvs/adversarial/test_real_cli_isolation.py tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/integration/test_video_serving.py tests/vip_fvs/integration/test_video_reference_cli.py -q`.

## Task 6: Capture immutable entry evidence and finalize model-free release gates

**Files:** `scripts/vip-eg2-direct-modality-qualification.py`; `tests/scripts/test_vip_eg2_direct_modality_qualification.py`; implementation-path evidence binding in `src/vip_fvs/eg2_candidate_identity.py` and `src/vip_fvs/eg2_qualification.py`.

- [ ] Add a weight-free direct-forward test whose stand-in mutates a tensor after entry; assert R214 stores the pre-mutation digest and retains argument scope `model_entry_arguments` only.
- [ ] Add v2 source-code/runtime identity tests that change one loader digest or dependency-lock digest and refuse before a model-load spy is called.
- [ ] Update the observer to clone/detach entry tensors to immutable CPU buffers or compute their row commitments immediately at entry; do not retain mutable tensor references as the authoritative commitment.
- [ ] Bind the final candidate source commit/tree and immutable entry-observer implementation digest into the pre-call identity and qualification receipt.
- [ ] Run all focused suites from Tasks 1–6 and `./scripts/verify-workspace.sh --feature-worktree --expected-head <exact-candidate-sha>`; run the repository's required secret scan. No model load during this task.

## Task 7: One conditional end-to-end synthetic POINT/VIDEO_WINDOW qualification

**Gate:** This is not performed during the R214 documentation task. It may run only when the next Architect implementation release supplies the exact candidate SHA/tree, binding digest, campaign, identity paths, one-load authorization, resource ceilings, offline V2 environment and evidence destination. Complete Tasks 1–6, verify a clean signed candidate and pass all pre-load identity checks first. A failed pre-load gate consumes zero model loads; a model-load/inference failure is terminal for this campaign and cannot be retried under the same release.

**Files:** No source edits during execution. Runtime outputs and raw receipts remain outside Git under the separately assigned evidence root. The signed completion receipt/report paths must be issued in the implementation release.

- [ ] Verify the v2 pre-call binding against the exact execution commit, model inventory, processor/tokenizer, runtime/package/code identity and precomputed POINT/VIDEO_WINDOW generation identities before entering the model loader.
- [ ] Run one offline campaign using the pinned local checkpoint. One physical model load creates both runtime wrappers; execute synthetic text query, image POINT indexing, ordered four-frame VIDEO_WINDOW indexing and shared text→VIDEO_WINDOW retrieval within the Architect-issued ceilings.
- [ ] Preserve provisional index/read evidence, source-native synthetic PTS/timebase, exact receipt/profile/binding digests, input ledger, resource samples and failure evidence. Mark internal model-layer consumption `NOT_OBSERVED` unless separately measured.
- [ ] Require matching v2 POINT and VIDEO_WINDOW receipt fingerprints, expected target generation/revision/space, all executed operation rows, nonempty controlled retrieval evidence and refusal of legacy, mismatched and unauthorized modes.
- [ ] Return `READY_FOR_R214_SYNTHETIC_RETRIEVAL_REVIEW` only if all checks pass. Otherwise return a task-specific blocked disposition and preserve the terminal attempt. No second load under this campaign.

## Task 8: Publish the implementation receipt and handoff

**Files:** The exact implementation report/receipt paths will be set in the next Architect execution release; do not add them under the R214 plan-only writable scope.

- [ ] Record profile IDs/fingerprints and prove legacy fingerprints unchanged; list compatibility matrix outcomes and pre-call binding digest.
- [ ] Separate model-free test results, synthetic model execution, indexing/retrieval observations and non-observed real-world claims.
- [ ] Verify signed candidate and evidence commit, fast-forward-safe execution-branch push and direct remote readback; observe canonical `main` separately and leave it unchanged.
- [ ] Report exact next frontier: synthetic route review may proceed after accepted evidence; real-media evaluation remains blocked until every R191 source, pool, schema, reviewer and authority requirement has independent closure.

## Dependency order and independent work

```text
Task 1 profile contract ─┐
Task 2 pre-call binding ─┴─> Task 3 loader dispatch
                                 │
                                 v
                       Task 4 qualification/admission
                                 │
                                 v
                       Task 5 startup/CLI/serving
                                 │
Task 6 immutable entry evidence + model-free release gates
                                 │
                                 v
                       Task 7 conditional one-load synthetic qualification
                                 │
                                 v
                       Task 8 signed evidence handoff
```

Tasks 1 and 2 have independent unit-test seams and can be investigated in parallel, but their production changes must converge on a single frozen identity contract before Task 3. After that contract is fixed, compatibility matrix tests and entry-observer tests are independent verification work. Production writers for `local_semantic.py`, `eg2_model_loader.py`, `eg2_runtime.py`, `eg2_qualification.py`, `representation_admission.py`, `trusted_discovery_context.py` and the shared candidate-binding schema remain serialized under one owner to avoid stale shared-contract bases. No worker is created merely to fill concurrency.

## R214 six-cycle self-review

1. **Spec coverage:** profile versioning, one-load dispatch, provisional qualification, shared admission/serving, R191 pre-call identity, strict vectors, test matrix and conditional synthetic integration all map to Tasks 1–8.
2. **Step clarity:** each task names exact paths, test cases, behavior and command; model execution is gated by an external exact Architect release.
3. **Type/identity consistency:** one candidate identity pair feeds both profiles; profile fingerprints feed precomputed generation identities; the separate binding digest feeds receipts and admission, avoiding a cycle.
4. **Review focus:** all five risks above have explicit tests and refusing behavior.
5. **Proportion:** plan records file ownership and decision points rather than reproducing implementation code; persistence and serving changes are conditional on a demonstrated gap.
6. **Operational boundary:** no R214 source code, dependency change, model load, inference or media access is authorized. The next model campaign remains one synthetic-only attempt under a new exact release.
