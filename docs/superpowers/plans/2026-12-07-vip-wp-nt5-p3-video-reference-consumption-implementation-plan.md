# P3 Video Reference Consumption Implementation Plan

> **For agentic workers:** Use `superpowers:executing-plans` after the Principal Architect accepts this plan. Work through the tasks in order except for the explicitly permitted P3-B/P3-C overlap. Checkboxes track execution; creating this plan does not activate implementation.

**Goal:** Add a synthetic/model-free core operation that consumes one server-registered VIDEO_REFERENCE through P1 and ranks it against one authenticated, admitted VIDEO_WINDOW snapshot while preserving text-search behavior.

**Architecture:** `video_serving.py` owns coherent request validation, target snapshot capture, P1 reference consumption, provenance reconciliation, and result projection. `video_retrieval.py` owns one private deterministic scorer shared by existing text retrieval and the new reference route. The initial qualification accepts only `CheckedSyntheticEG2Runtime`; CLI/MCP/Bridge adapters remain in the later P4-VIDEO work package.

**Tech Stack:** Existing VIP Python core, NumPy float32 vectors with float64 score accumulation, existing reference-admission and VIDEO_WINDOW persistence APIs, pytest, existing synthetic runtime and PIL fixtures.

**Spec:** `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p3-video-reference-consumption-design.md`, accepted at commit `238767f0479340d0fd559b539374897fbf3c9b28` (blob `2578171c78d8b7ee440c33951aa71de4978ca21e`). Planning reference for existing engineering code: accepted engineering branch `antigravity/vip07-shared-product-retrieval-recovery-20261206` at `68a3ce9e83acf92f0414b6e5f939663c43a7e224`. Future implementation must start from that engineering SHA, not from this plan branch or the design branch.

## Acceptance Traceability

| Design obligation | Planned implementation and evidence |
|---|---|
| D103-P3-01: one registered reference consumed through P1 | P3-A persisted composition fixture; P3-C one-call assertion |
| D103-P3-02: startup-bound identity and capability | P3-C trust-order and distinct identity tests; zero encoder calls on refusal |
| D103-P3-03: one captured admitted target revision | P3-A/P3-C reader spy; exactly one read and no reopen |
| D103-P3-04: independently reconcile profile/runtime commitments | P3-C identity test binds `profile_id`, `runtime_identity`, `profile_fingerprint`, and P1 expectation separately |
| D103-P3-05: validate P1 prepared vector and receipt | P3-C result validation; P3-D malformed/missing receipt and vector cases |
| D103-P3-06: exact deterministic shared scoring | P3-B float64 score, exact tie ordering, and text/reference parity tests |
| D103-P3-07: preserve text-query behavior | P3-B text regression and P3-D `test_text_video_query_contract_is_unchanged` |
| D103-P3-08: preserve candidate source-native attribution | P3-A/P3-D persisted source, occurrence, stream, PTS/timebase assertions |
| D103-P3-09: path-free canonical reference result | P3-A/P3-D projection assertions for reference ID, media digest, modality, null original query/RRF, and no path/vector leakage |
| D103-P3-10: fail closed and distinguish valid empty | P3-C/P3-D refusal, no-partial-hit, storage-error, and successful-empty cases |

Implementation is complete only when every row is supported by the named tests and the final exact-HEAD verification in P3-E.

## Global Constraints

- Implement only the P3 VIDEO_REFERENCE → VIDEO_WINDOW core; keep CLI, MCP, Bridge, WP-NT3 visual inspection, P4-VIDEO and P5-VIDEO outside this plan's production changes.
- Initial qualification is `SYNTHETIC / MODEL-FREE` with `CheckedSyntheticEG2Runtime` only. Do not invoke `CheckedRealEG2Runtime`, real model inference/download, protected/archive media, provider/cloud access, training or production operation.
- Preserve P1 unchanged unless a concrete contract incompatibility is demonstrated and separately adjudicated. P1's VIDEO_REFERENCE branch compares `TrustedServerStartupContext.expected_runtime_implementation_id` with `runtime.profile.profile_id`; the prepared result reports `runtime.profile.runtime_identity`. Treat those as distinct values, also bind `profile_fingerprint`, and independently compare each to its correct startup/target authority. Do not relabel or weaken P1 fields.
- P1 verifies a singleton float32 encoder output and returns `tuple[float, ...]`. Do not claim that the tuple has a dtype. Reconstruct a private float32 scoring array and independently check dimension, finiteness, nonzero norm and the matched profile's normalization tolerance.
- Read the admitted target revision exactly once per reference request. Use only its authenticated immutable records and vector bytes for compatibility checks, scoring and candidate attribution. Do not reopen persisted state after capture or hold the store lock across P1 encoding.
- Keep persisted revision admission, persisted candidate processor receipts and query preflight receipt separate. `preflight` is not model-forward evidence.
- Preserve source-native candidate PTS, rational timebase, occurrence binding and source revision. Never infer temporal identity from similarity or fabricate sub-second precision.
- Preserve existing text `search_video` / `query-video` fields, errors, validation limits, ordering and scores. The new video-reference request alone uses `top_k` 1–100, default 10; do not narrow the existing text API to that range merely to share scoring.
- The approved private scorer supersedes R68-04's historical proposal for a separately callable `rank_admitted_video_windows_by_vector` surface. Preserve that historical plan unchanged; this plan adds no public or independently authorized vector-query API. Rejected standalone-ranking alternatives are rejected here because they detach P1 consumption from target trust; do not imply that every standalone function would necessarily have been public.
- Use the authorized cached Python 3.13.18 qualification environment identified in Ruling 103. Do not resolve/install dependencies, access a package registry, or change project dependency files.
- Invoke pytest with the exact cached interpreter `/Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13` and dependency directory `/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages`. From the worktree root, use this command form (the final arguments are the selected test node IDs): `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages:$PWD/src:$PWD/experiments:$PWD" /Users/yusuf/.local/share/uv/python/cpython-3.13.18-macos-aarch64-none/bin/python3.13 -c 'import os,sys; repo=os.getcwd(); site="/Users/yusuf/.cache/uv/archive-v0/9gryDrLbYTS5UoNj/lib/python3.13/site-packages"; paths=[site,repo+"/src",repo+"/experiments",repo]; sys.path[:0]=paths; os.environ["PYTHONPATH"]=os.pathsep.join(paths); import pytest; raise SystemExit(pytest.main(["-q","-p","no:cacheprovider",*sys.argv[1:]]))' <test-node-ids>`. This adds repository paths both to the runner and to spawned subprocesses without package resolution.
- Keep the design-reference base frozen at `793a4230200e22fb747782174044974b319f515c`; start any later code implementation from the exact accepted engineering base `68a3ce9e83acf92f0414b6e5f939663c43a7e224` after fresh synchronization. Preserve `.build/`, existing worktrees and unrelated state.
- Do not integrate canonical `main`, promote a Gate, or implement later product adapters. Any failed assumption about P1 identity, snapshot trust or source attribution stops the affected task for Architect adjudication.

## Review Focus

- **Untrusted or stale reference registration:** disabled, unknown, wrong-modality, inactive, changed-registry, unsafe-path, manifest or frame-digest input must refuse before image decoding/encoding. Pin zero encoder calls in P3-C tests.
- **Target revision or profile mismatch:** stale/corrupt admission, seal, manifest, row/vector, build spec, generation, revision, video space or any distinct profile/runtime identity must refuse before the query encoder. Pin zero calls and zero partial hits in P3-C/P3-D tests.
- **Invalid query/candidate vectors or receipts:** wrong singleton shape, wrong source dtype, wrong dimension, non-finite/zero/non-unit values, missing or wrong-scope preflight receipt, malformed persisted vector, or non-finite score must fail closed. Pin no partial result in P3-B/P3-D tests.
- **Ties, duplicate ordinals and text compatibility:** exact score and ordering must remain descending score, expected ordinal, then vector row ID; ranks are assigned only after deterministic ordering. Pin equal-vector parity and unchanged text `top_k` behavior in P3-B tests.
- **Candidate attribution and empty state:** preserve the captured candidate's source/revision/occurrence/stream/native PTS/timebase and distinguish a valid empty result from trust/integrity failure. Pin native provenance, ambiguous attribution and successful-empty projection in P3-C/P3-D tests.

---

## Implementation Work Packages

### P3-A: Freeze core acceptance contracts and persisted synthetic fixture

**Files:**
- Create: `tests/vip_fvs/integration/test_video_reference_retrieval.py`
- Read/reference only: `tests/vip_fvs/integration/test_video_retrieval_persistence.py`, `tests/vip_fvs/integration/test_reference_consumption_integration.py`, `tests/vip_fvs/unit/test_reference_admission.py`

**Interfaces:**
- Consumes: accepted P3 design and existing `VideoBuildSpec`, `open_video_revision`, `append_video_window`, `begin_video_finalization`, `resume_video_finalization`, `publish_video_admission`, `ServerReferenceRegistry`, `TrustedServerStartupContext`, `ReferenceCapabilityGate`, and `prepare_and_consume_reference_query` contracts.
- Produces: a deterministic on-disk synthetic VIDEO_WINDOW revision and registered synthetic VIDEO_REFERENCE fixture used by later acceptance tests. Keep all media beneath pytest `tmp_path`; do not mock P1 consumption or the admitted snapshot reader in the composition acceptance path.

- [ ] **Step 1: Add failing test for valid composition contract**

  Add `test_admitted_video_reference_uses_one_consumption_and_one_captured_revision`. Build a real synthetic admitted revision and registered multi-frame reference in temporary storage, call `search_admitted_video_reference(context, reference_id, top_k=10)`, and assert one P1 video-encoder call, exactly one target reader call, exact target revision, candidate ordering/attribution, `original_query is None`, `query_modality == "VIDEO_REFERENCE"`, canonical `reference_id`, `query_media_sha256`, `rrf_score is None`, and no path/vector leakage.

- [ ] **Step 2: Run the new test and preserve the genuine RED result**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/integration/test_video_reference_retrieval.py::test_admitted_video_reference_uses_one_consumption_and_one_captured_revision` as its final argument.

  Expected before implementation: FAIL because the serving operation does not exist. Record exact interpreter, command, output and exit status. Do not manufacture a failure if environment/import setup fails; recover only within the authorized cached environment and classify chronology accurately.

- [ ] **Step 3: Freeze fixture invariants in test helpers**

  Build the candidate store with the production persistence writer/finalizer/admission APIs; derive the `VideoIdentity` from the runtime-bound canonical `VideoBuildSpec`; create reference PNG frames and manifest under `tmp_path`; compute the expected registry commitment separately before invoking the service. Use an encoder spy that returns deterministic singleton float32 vectors and valid ordered-frame `preflight` receipt. Ensure the reference and candidate have distinct source identities/timebases so tests catch accidental query/candidate substitution.

- [ ] **Step 4: Run the P3-A test module**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/integration/test_video_reference_retrieval.py` as its final argument.

  Expected at this checkpoint: fixture contract tests collect and the main composition test remains RED only for the missing service/scorer; no environment failures.

- [ ] **Step 5: Commit the frozen test-only checkpoint**

  Stage only `tests/vip_fvs/integration/test_video_reference_retrieval.py`. Create a signed test-only checkpoint and record its exact test output; do not publish it as a qualified product candidate.

### P3-B: Extract private exact scorer and retain text behavior

**Files:**
- Modify: `src/vip_fvs/video_retrieval.py`
- Modify: `tests/vip_fvs/unit/test_video_retrieval.py`

**Interfaces:**
- Consumes: `AdmittedVideoRevisionSnapshot`, validated float32 query vector, checked runtime profile, and positive `top_k`.
- Produces: private `_score_video_window_snapshot(snapshot, query_vector, profile, top_k) -> tuple[VideoWindowSearchHit, ...]`. It performs no I/O, admission, normalization repair, text encoding or trust lookup. Keep it private; do not add a public rank-by-vector entry point.

- [ ] **Step 1: Add scorer parity and tie-order tests**

  Add `test_private_video_window_scorer_uses_exact_score_and_stable_ties` and `test_private_video_window_scorer_rejects_invalid_vectors`. Assert exact float64-accumulated inner-product results, descending score / expected ordinal / vector-row tie order, dense-only scoring, candidate metadata preservation, invalid dimension/nonfinite/zero/non-unit refusals, and identical hit scores for equal text/reference vectors. Include duplicate ordinals with different row IDs.

- [ ] **Step 2: Run focused scorer tests to establish RED**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/unit/test_video_retrieval.py` as its final argument.

  Expected: new scorer contract fails before the helper exists; existing tests continue to identify their own failures separately.

- [ ] **Step 3: Implement the private snapshot scorer**

  Validate snapshot row/vector count; parse persisted `<f4` bytes; reject wrong dimension, non-finite, zero-norm or out-of-tolerance vectors; validate the already reconstructed float32 query vector equivalently; accumulate in float64; reject non-finite score; order exactly by `(-score, expected_ordinal, vector_row_id)`; return immutable attributed hits.

- [ ] **Step 4: Route existing text retrieval through the helper**

  Leave query validation, runtime-mode checks, snapshot read timing, text embedding validation, public result fields and existing positive-integer `top_k` policy unchanged. Pass its validated float32 text vector to the helper. Do not add the video-reference 100-result cap to text retrieval.

- [ ] **Step 5: Verify scorer and text regressions**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/unit/test_video_retrieval.py` and `tests/vip_fvs/integration/test_video_retrieval_persistence.py` as its final arguments.

  Expected: PASS with prior text ranking output, deterministic order and persisted attribution unchanged.

- [ ] **Step 6: Commit the scorer/text compatibility checkpoint**

  Stage only `src/vip_fvs/video_retrieval.py` and `tests/vip_fvs/unit/test_video_retrieval.py`. Create a signed commit after the focused regression is green.

### P3-C: Add startup-bound serving orchestration

**Files:**
- Modify: `src/vip_fvs/video_serving.py`
- Modify: `src/vip_fvs/video_retrieval.py` only for the private compatibility/scorer helpers required by P3-B
- Modify: `tests/vip_fvs/unit/test_video_serving.py`
- Modify: `tests/vip_fvs/integration/test_video_reference_retrieval.py`

**Interfaces:**
- Consumes: trusted server-owned reference registry and commitment, `TrustedServerStartupContext`, `CheckedSyntheticEG2Runtime`, canonical non-null `VideoBuildSpec`, index root, exact generation/revision/space and expected admission receipt digest.
- Produces: immutable `VideoReferenceServingContext` and `search_admitted_video_reference(*, context, reference_id: str, top_k: int = 10) -> Mapping[str, object]`. This is an internal core operation; transport adapters are not added here.

- [ ] **Step 1: Add failing trust-order and identity tests**

  Add parametrized `test_video_reference_refuses_untrusted_request_before_encoder` and `test_video_reference_reconciles_distinct_p1_runtime_identity_fields`. Cover disabled/unknown/wrong-modality/inactive reference, invalid `top_k` (including bool, zero, >100 and non-int), registry commitment mismatch, missing/noncanonical `VideoBuildSpec`, and mismatches among `profile_id`, `runtime_identity`, `profile_fingerprint`, P1 `expected_runtime_implementation_id`, target generation/revision/space and persisted snapshot. Every upstream refusal must assert zero video-encoder calls.

- [ ] **Step 2: Run focused serving tests for RED**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/unit/test_video_serving.py` and `tests/vip_fvs/integration/test_video_reference_retrieval.py` as its final arguments.

  Expected: reference-serving contract cases fail because the operation/context do not exist; existing text-serving tests remain unchanged.

- [ ] **Step 3: Implement the immutable serving context and preflight**

  Validate client shape and the reference's registered metadata without reading media. Require VIDEO_REFERENCE enablement, one active synthetic registry entry, and `1 <= top_k <= 100` (default 10). For P1's existing video branch set `expected_runtime_implementation_id` to the startup profile's `profile_id`; separately compare P1's returned `runtime_implementation_id` with the checked `runtime.profile.runtime_identity`, and compare `profile_fingerprint` independently. Never treat those fields as aliases.

- [ ] **Step 4: Capture and reconcile the target before query media work**

  Require a canonical non-null `VideoBuildSpec`, bind it through the checked synthetic runtime, recompute `VideoIdentity`, and match expected generation/revision/space. Construct ordinary synthetic `AdmissionTrustExpectation` from the independently held expected admission digest; reject provisional qualification. Call `read_admitted_video_revision` exactly once, then validate snapshot generation/revision, profile fingerprint, VIDEO_WINDOW space and construction/sampling/preprocessing/stream/time policy. Retain this immutable captured snapshot for the remainder of the call.

- [ ] **Step 5: Compose P1 and validate its prepared result**

  Construct `ReferenceQuery` only from the server-owned registry entry's opaque ID, provenance reference and source-revision ID. Activate it through a server-owned `ReferenceCapabilityGate` whose `runtime_identity` is the independently expected profile fingerprint; never copy a client value into the gate. Invoke `prepare_and_consume_reference_query` exactly once using the immutable registry, expected commitment, startup context and `CheckedSyntheticEG2Runtime`. Validate modality, target representation, registry digest, reference ID/media digest, source revision, frame digest/PTS, video manifest, generation/revision/space, returned `runtime_implementation_id` against `profile.runtime_identity`, profile fingerprint and matching `preflight` receipt. Reconstruct a private `np.float32` row from P1's validated tuple and re-check dimension, finiteness, nonzero norm and profile-specific tolerance before scoring.

- [ ] **Step 6: Project path-free result and canonical provenance**

  Score only the captured snapshot with P3-B's private helper. Return `operation="search_by_video"`, `query_modality="VIDEO_REFERENCE"`, canonical `reference_id`, `query_media_sha256`, `original_query=None`, `rrf_score=None`, target identities/profile fingerprint and candidate hits. Obtain supplemental source/provenance only from the independently committed registry entry/manifest when it is not returned by P1; never infer it from a candidate. Keep query and candidate identity separate, and expose no raw vectors, registry paths, filesystem roots, startup secrets or partial hits.

- [ ] **Step 7: Add failure and no-reopen tests**

  Add `test_video_reference_uses_single_snapshot_and_single_encoder_call`, `test_video_reference_rejects_invalid_p1_result_without_partial_hits`, and `test_video_reference_distinguishes_empty_result_from_integrity_failure`. Assert one call to `read_admitted_video_revision`, one call to P1's video encoder for a valid request, zero calls after every earlier trust refusal, and no second persistence read after scoring. Test wrong/missing receipt, invalid reconstructed vector, corrupt target snapshot, storage failure, valid empty result and public path-free error projection.

- [ ] **Step 8: Run focused serving tests**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/unit/test_video_serving.py` and `tests/vip_fvs/integration/test_video_reference_retrieval.py` as its final arguments.

  Expected: PASS; no test may substitute a fabricated successful P1 result or bypass the persisted admission reader in the composed acceptance path.

- [ ] **Step 9: Commit the serving-boundary checkpoint**

  Stage only the listed serving/retrieval source, serving unit tests, and P3 reference integration tests. Create a signed commit after focused tests are green.

### P3-D: Complete composed persistence qualification and independent review

**Files:**
- Modify: `tests/vip_fvs/integration/test_video_reference_retrieval.py`
- Modify only as required by a demonstrated test failure: `src/vip_fvs/video_serving.py`, `src/vip_fvs/video_retrieval.py`

**Interfaces:**
- Consumes: P3-A persisted synthetic fixture, P3-B private scorer and P3-C serving boundary.
- Produces: frozen integration evidence for all D103-P3-01–10 obligations and a candidate ready for separate review.

- [ ] **Step 1: Add persistence mutation, resource-release and refusal cases**

  Exercise stale/corrupt seal, admission receipt, manifest, database/vector mismatch, incompatible profile/policy, provisional REAL_EG2 receipt refusal, occurrence ambiguity and source-native PTS preservation. Assert lock/descriptors are released on success and read/validation errors using existing persistence observability; do not add a new persistence locking mechanism.

- [ ] **Step 2: Add trust/projection and text compatibility matrix**

  Add `test_video_reference_projects_canonical_path_free_provenance` and `test_text_video_query_contract_is_unchanged`. Check query/candidate provenance names and separation, valid empty versus failed/unavailable states, deterministic equal-score order, no text substitution, no RRF, no cross-representation path, and unchanged text-serving response/error/order behavior.

- [ ] **Step 3: Run exact P3 focused regression command**

  Run the Global Constraints cached-interpreter command form with `tests/vip_fvs/unit/test_video_retrieval.py`, `tests/vip_fvs/unit/test_video_serving.py`, `tests/vip_fvs/integration/test_video_retrieval_persistence.py`, `tests/vip_fvs/integration/test_video_serving.py`, and `tests/vip_fvs/integration/test_video_reference_retrieval.py` as its final arguments.

  Expected: PASS in the authorized cached environment; report exact count, command, interpreter, environment and exit status. No model/provider/archive operation is part of this test run.

- [ ] **Step 4: Request one independent feature-level review**

  Review exact candidate SHA/tree and the P3 spec; focus on trust order, single snapshot, P1 field meanings, no public arbitrary-vector entry, exact text compatibility, path-free projection and source-native attribution. Remediate only concrete findings and rerun affected focused tests. The review is not formal certification.

- [ ] **Step 5: Commit the composed qualification checkpoint**

  Stage only the P3 integration test changes and any source remediation directly required by those tests. Create a signed checkpoint with the independent review disposition attached to the task evidence.

### P3-E: Final verification, evidence receipt and controlled engineering-branch publication

**Files:**
- Modify only the authorized P3 source/tests and compact P3 execution receipt if the implementation grant requires one.
- No CLI/MCP/Bridge or P4/P5 files.

**Interfaces:**
- Consumes: reviewed P3 candidate, frozen design SHA, focused regression results, independent review disposition.
- Produces: signed immutable P3 implementation candidate, exact verification evidence and Architect adjudication receipt.

- [ ] **Step 1: Run final targeted tests, verifier and secret audit**

  Repeat the P3-D regression command against exact final HEAD. Run `bash scripts/verify-workspace.sh --feature-worktree --expected-head "$(git rev-parse HEAD)"`, `trail check`, and `gitleaks git --log-opts="68a3ce9e83acf92f0414b6e5f939663c43a7e224..HEAD"`. Require successful results, recording any explicit `SKIPPED / NOT_OBSERVED` scope separately. Do not disable hooks, relax verifier behavior or stage unrelated files.

- [ ] **Step 2: Inspect candidate scope and sign the immutable commit**

  Confirm only assigned P3 core files, tests and authorized compact evidence are changed; run whitespace and signature checks. Commit with signing enabled, record commit/tree/parent and `git verify-commit` output.

- [ ] **Step 3: Publish only after the separate implementation grant and Architect acceptance criteria are met**

  Fetch the established engineering branch again, verify its expected tip/ancestry and the candidate's fast-forward relationship, then push normally (no force) to `antigravity/vip07-shared-product-retrieval-recovery-20261206`. Verify the exact remote SHA by post-push fetch and `ls-remote`. Do not modify `main`; if the engineering remote advanced incompatibly, stop for adjudication.

- [ ] **Step 4: Submit `READY_FOR_P3_IMPLEMENTATION_CANDIDATE_ADJUDICATION`**

  Include exact commit/tree/parent/signature, changed paths, test commands/counts/exits, verifier and secret-audit result, review disposition, remote branch verification and limitations. Do not begin P4-VIDEO or P5-VIDEO until Architect adjudication.

## Dependency and Dispatch Order

```text
P3-A frozen contracts + persisted fixture
  └─ P3-B private scorer / text compatibility ─┐
  └─ P3-C serving composition after A; may overlap B only after its private scorer interface is frozen
                                               └─ P3-D composed qualification + independent review
                                                    └─ P3-E final verification + authorized candidate publication
```

P3-A may proceed before P3-B/P3-C code. P3-B and P3-C overlap only if the scorer signature above is frozen and their path ownership is exclusive. P3-D depends on both. P3-E depends on P3-D and the separate implementation activation/Architect acceptance required at that time. Downstream CLI/MCP/Bridge/P4 and P5 remain separate work packages.

## Reconsideration and Stop Conditions

- Stop and request Architect adjudication if the P1 identity comparisons cannot be satisfied without changing P1 semantics; the returned tuple cannot be independently validated against the captured profile; the admitted snapshot reader cannot bind every scored row/vector byte to the expected immutable revision; or query/candidate provenance cannot be kept distinct.
- Stop before P1 encoder invocation on any invalid capability, request, registry, reference manifest/frame, build identity, runtime/profile, admission receipt, snapshot, or persisted-vector condition.
- Return to architectural review before enabling a real runtime, cross-representation retrieval, RRF, reranking, text fallback, public rank-by-vector API, new locking scheme or transport surface within P3.
- This plan grants no implementation authority before Architect plan adjudication. P3 production implementation, canonical-main integration, Gate promotion and all real-media/model/provider operations remain held.

## Rejected Implementation Shapes

- Do not add an externally callable `rank_by_vector` function accepting a client-supplied embedding or detached prepared receipt. The single serving operation owns P1 consumption and target-snapshot trust; the scorer stays private.
- Do not duplicate the video score arithmetic for reference queries or alter text-result semantics to make the new operation fit an existing text schema.
- Do not copy POINT persistence locking into VIDEO_WINDOW, reopen persisted state after capture, or claim that the reader creates an atomic filesystem snapshot.
- Do not implement CLI/MCP/Bridge adapters or visual inspection in P3. They consume this core boundary in later P4-VIDEO work.
