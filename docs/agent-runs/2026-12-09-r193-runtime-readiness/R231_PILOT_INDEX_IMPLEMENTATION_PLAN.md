# R231 Pilot Index Lifecycle Implementation Plan

> **For agentic workers:** Execute sequentially in the verified R193 worktree. Use TDD; do not delegate writes unless a fresh isolated lane is created and verified against the exact current base.

**Goal:** Build and verify an isolated model-free pilot first-index lifecycle and one-shot execution-control boundary.

**Architecture:** Phase-separated signed authority avoids a pre/post-build digest cycle. A pilot-specific immutable admission receipt and authenticated reader reuse the existing persistence writer, seal validation and shared scorer, while refusing ordinary/provisional promotion. Explicit model-free runtime mode cannot reach the real loader.

**Tech Stack:** Python 3.13, existing canonical JSON/signature verification, existing SQLite/file-backed VIDEO_WINDOW persistence, pytest and subprocess.

**Spec:** `docs/agent-runs/2026-12-09-r193-runtime-readiness/R231_PILOT_INDEX_LIFECYCLE_DESIGN.md`

## Global Constraints

- Base SHA `21751b34c9fe9f4188f80b693f7184b33559441c`; tree `990e524457a101bf69330c0e3de3c6300396fab2`; branch `codex/vip07-r193-runtime-readiness-20261209`.
- Actual model loads = 0; actual inference = 0; real/protected media access = 0; provider calls/downloads = 0.
- Preserve `src/vip_fvs/eg2_model_loader.py`, `src/vip_fvs/local_semantic.py`, `src/vip_fvs/eg2_candidate_identity.py`, `src/vip_fvs/eg2_qualification.py`, and `src/vip_fvs/representation_admission.py` byte-for-byte.
- Do not repurpose ordinary/provisional admission or alter their existing behavior.
- Use existing VideoBuildSpec and persistence writer/seal; keep source-native PTS/timebase identities intact.
- No real execution release, archive authority, production operation or Gate promotion is created.
- Use the existing Python 3.13 test runtime; no model/network/download or new system dependency.

## Review Focus

- Build authority accidentally depends on future seal/artifact hashes — test closed BUILD shape and phase-specific schema.
- Pilot receipt can satisfy ordinary or provisional reader — test cross-path refusal.
- Runtime can reach real constructor in model-free or absent-release mode — test call count remains zero.
- Preconstruction accepts bool/string/arbitrary callback values or cross-authority token — assert failure before loader.
- Missing/extra/duplicate source, revision or expected windows reach sealing/admission — assert refusal before publish.
- Modified seal/index bytes or mismatched receipt identity reach scoring — assert refusal and zero ranker calls.
- Restarted attempt, timeout or partial child output permits replay or loses evidence — assert durable refusal and preservation.
- Returned coordinates lose actual PTS/timebase — assert exact synthetic stored values survive unchanged.

## Files and ownership

- `src/vip_fvs/pilot_authority.py`: versioned BUILD/RETRIEVAL schemas, strict phase verification and immutable scope projection.
- `src/vip_fvs/pilot_runtime.py`: explicit MODEL_FREE mode, independently derived live runtime verification, sealed authority-bound preconstruction result, actual-constructor refusal.
- `src/vip_fvs/pilot_retrieval.py`: accept authenticated pilot snapshot handle only, same authority and budget binding, shared ranker result.
- `src/vip_fvs/pilot_index.py` (create): first-index builder, pilot receipt creation and pilot-only authenticated reader facade.
- `src/vip_fvs/pilot_execution.py` (create): exclusive durable one-shot reservation and supervised child-process execution.
- `experiments/persistent_local_index/video_persistence.py`: only if required, additive pilot receipt reader/publisher factoring; ordinary/provisional paths unchanged.
- Unit tests: `tests/vip_fvs/unit/test_pilot_authority.py`, `test_pilot_runtime.py`, `test_pilot_retrieval.py`, new `test_pilot_index.py`, new `test_pilot_execution.py`.
- Integration: preserve `tests/vip_fvs/integration/test_r228_pilot_readiness.py`; create `tests/vip_fvs/integration/test_r231_pilot_lifecycle.py`.
- Durable outputs: this design, this plan, implementation report and receipt under the R193 evidence directory.

## Task 1: Version phase-separated pilot authority

**Interfaces:** add a closed schema version for `BUILD` and `RETRIEVAL`; build authority commits to plan/source/query/runtime/resource identity only, retrieval authority additionally commits to the completed pilot admission digest and exact sealed index identity. Retrieval may narrow but never widen build commitments.

- [ ] Add tests `test_build_authority_has_no_future_artifact_digest`, `test_retrieval_authority_must_reference_verified_build_authority`, `test_retrieval_scope_cannot_widen_build_scope`, and `test_unknown_phase_fields_are_rejected`.
- [ ] Run focused tests and record the expected RED for missing phase support.
- [ ] Implement closed phase parsing, authority digest binding, and immutable typed projections.
- [ ] Rerun tests and current authority regressions; verify no asset/query/runtime ceiling regression.
- [ ] Commit signed task checkpoint.

## Task 2: Enforce model-free runtime and verified preconstruction

**Interfaces:** `VerifiedPilotPreconstruction` is privately issued by verification of phase, digest, complete source/window commitments and exact runtime identity. `load_receipt_first_pilot_runtime(..., execution_mode="MODEL_FREE", runtime_factory=...)` requires this token and an explicit injected nonqualifying factory. No actual path without a separately verified operational release may enter the loader.

- [ ] Add tests `test_model_free_mode_never_calls_real_constructor`, `test_invalid_preconstruction_values_refuse_before_factory`, `test_preconstruction_from_other_authority_refused`, `test_partial_live_runtime_identity_refused`, and `test_actual_mode_without_release_refuses_before_constructor`.
- [ ] Run focused tests to confirm expected RED.
- [ ] Implement mode boundary and independently reconstructed live identity from pinned runtime/config/artifact identity available without loading model weights.
- [ ] Keep protected source file digests unchanged; rerun startup tests.
- [ ] Commit signed task checkpoint.

## Task 3: Add pilot-only index admission and authenticated snapshot

**Interfaces:** `build_pilot_index(prebuild_authority, source_windows, encoder, index_root)` writes via existing VIDEO_WINDOW persistence; `publish_pilot_admission(...)` binds completed seal/artifacts; `authenticate_pilot_snapshot(index_root, retrieval_authority)` returns an opaque handle only after payload, seal, pilot receipt and exact phase commitments verify.

- [ ] Add tests for exact complete coverage, no ordinary admission receipt, pilot receipt contents, tampered vector/seal/receipt, missing/extra source, cross-authority substitution, and refusal before ranker.
- [ ] Run these tests and verify RED.
- [ ] Implement pilot-specific receipt schema/domain and minimal authenticated persistence factoring only if needed; ordinary/provisional compatibility tests remain unchanged.
- [ ] Run focused index tests plus persistence admission/reader suites.
- [ ] Commit signed task checkpoint.

## Task 4: Compose full model-free lifecycle and preserve timing evidence

- [ ] Create an integration test that generates deterministic synthetic source/window inputs, runs MODEL_FREE startup, builds and seals first index, publishes pilot admission, authenticates the retrieval snapshot, and invokes the shared scorer.
- [ ] Assert returned result is explicitly nonqualifying, records evidence class/status as appropriate, retains exact integer PTS/timebase and cannot be promoted to ordinary admission.
- [ ] Add adversarial source/revision/query/runtime/snapshot substitution call counters; confirm invalid cases make zero factory/encoder/ranker calls at their relevant boundary.
- [ ] Run integration test RED, implement only necessary composition adapter, then rerun GREEN.
- [ ] Run R228 compatibility test and all pilot unit tests.
- [ ] Commit signed task checkpoint.

## Task 5: Implement one-shot supervised execution boundary

**Interfaces:** `reserve_attempt(root, run_id, attempt_id, authority_digest)` uses exclusive creation to durably consume an attempt; `run_supervised_once(reservation, command, timeout_seconds, grace_seconds=...)` uses a child process without shell interpolation, enforces timeout/termination, records an immutable outcome and preserves partial output. Duplicate reservation and reconstructed runner refuse.

- [ ] Add tests for exclusive reservation race, restart/adapter reconstruction refusal, timeout and kill escalation, normal exit, child error, and partial-output preservation.
- [ ] Run focused tests and observe RED.
- [ ] Implement local filesystem one-shot adapter with bounded durable records and no scheduler/service.
- [ ] Run tests repeatedly for deterministic behavior and verify permissions/partial failure handling.
- [ ] Commit signed task checkpoint.

## Task 6: Adversarial integration, evidence and review

- [ ] Run all affected tests: both existing R228 files, all pilot unit tests, persistence reader/admission tests and R231 lifecycle integration.
- [ ] Run `git diff --check`, workspace verifier and Gitleaks.
- [ ] Request fresh exact-candidate independent source review after tests are green; preserve review memo and disposition.
- [ ] Write implementation report/receipt with exact candidate SHAs, test commands/results, review evidence, skipped checks, mode boundaries and all NOT_IMPLEMENTED/NOT_AUTHORIZED/NOT_OBSERVED states.
- [ ] Sign commits, fetch/verify remote ancestry, push execution branch non-force and verify remote HEAD.

## Six-Cycle Execution Reconciliation

1. Evidence/scope: see design §Six-Cycle; base and live remote confirmed.
2. Authority/dependency: build-phase digest split resolves pre/post artifact circularity; A/B precede lifecycle composition; E owns disjoint paths.
3. Minimal alternatives: pilot receipt and reader adapter reusing existing writer/seal/ranker; ordinary/provisional and duplicate engine rejected.
4. Executable plan: tasks 1–6 above with test-first RED/GREEN checkpoints.
5. Adversarial proof: tests named in Review Focus; no actual model or real media.
6. Integration/next frontier: signed, pushed receipt and explicit limitations; real source/run authorization stays pending.
