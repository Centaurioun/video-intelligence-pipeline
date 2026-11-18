# ReviewBundle v4 POINT Provenance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use the native execution method selected for this Goal. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Connect a generated retrieval POINT to the existing synthetic editorial and preview path while preserving independent measured-region authority.

**Architecture:** Add a closed ReviewBundle v4 contract that carries digest-bound retrieval POINT provenance separately from the E01 measured interval. Keep ReviewBundle v1–v3 validation, bytes, and digest semantics unchanged; route v4 through the existing refinement, `SYNTHETIC_HUMAN` fixture decision, plan, generated preview, and QC boundaries.

**Tech Stack:** Python, JSON Schema, pytest, existing FFmpeg/FFprobe generated-fixture adapters.

**Spec:** `docs/superpowers/specs/2026-11-18-reviewbundle-v4-point-provenance-design.md`

## Global Constraints

- A retrieval candidate remains `MATCHED` and `binding_eligible: false`.
- A candidate POINT never supplies or implies the requested or measured edit interval.
- Source timing uses integer source PTS and a positive rational timebase; do not convert nominal FPS to source-frame coordinates.
- E01 independently measures the explicitly requested source region against the named source bytes and selected stream.
- E02 requires an explicit `SYNTHETIC_HUMAN` fixture decision; it never represents actual reviewer identity or Owner consent.
- Keep `schemas/vip_fvs/review_bundle.json`, `review_bundle.v2.json`, and `review_bundle.v3.json` unchanged.
- Use generated media in disposable temporary directories only; no protected media, model/provider operation, real export, or Gate promotion.

## Review Focus

- A POINT-shaped candidate must not be accepted as a semantic interval or edit boundary; test v4 creation and refinement refusal.
- An omitted region request must not be inferred from the candidate PTS; test that v4 integration refuses before E01 measurement.
- Any change to source revision, digest, stream, query, generation, model, or index identity must invalidate candidate provenance; parameterize the cross-binding mismatch tests.
- A change to candidate provenance must alter both record and dependency digests; test save/reopen and sealed-bundle reuse.
- A v1–v3 payload must retain its previous validation and digest behavior; run the existing historical and persistence suites unchanged.

---

### Task 1: Define and validate the closed ReviewBundle v4 POINT contract

**Files:**
- Create: `schemas/vip_fvs/review_bundle.v4.json`
- Modify: `src/vip_fvs/review_bundle.py`
- Test: `tests/vip_fvs/unit/test_review_bundle.py`
- Test: `tests/vip_fvs/integration/test_review_bundle_persistence.py`

**Interfaces:**
- Extend `ReviewBundle.create(payload, *, run_id, bundle_id, created_at)` and `ReviewBundle.from_record(record)` to recognize schema version `4` while retaining the existing `ReviewBundle` API.
- Add the closed `candidate_provenance` object with `schema_id`, `location_kind: "POINT"`, `location: {domain: "source_pts", pts, timebase: {numerator, denominator}}`, `candidate_assertion_ref`, `candidate_digest`, `source_revision_id`, `source_sha256`, `stream_index`, `query_digest`, `generation_id`, `model_id`, and `index_generation_id`.
- For v4, require `candidate.semantic_interval` to be null and require candidate evidence class `MATCHED` with `binding_eligible: false`.
- Validate candidate provenance against the matching source, query, generation, model, index, and candidate identity already present in the bundle payload. Reject unknown keys, negative or boolean PTS, invalid rational timebases, missing identities, and cross-section mismatches.

- [ ] Add a v4 positive test with a source-native POINT and matching existing payload identities; assert `ReviewBundle.create` and `from_record` preserve the complete point provenance.
- [ ] Add parameterized refusal cases for point-to-interval coercion, non-`MATCHED` or binding-eligible evidence, boolean/negative PTS, invalid timebase, missing keys, extra keys, and every cross-section identity mismatch.
- [ ] Run `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest -q tests/vip_fvs/unit/test_review_bundle.py -k 'v4'` and confirm the new tests fail for the missing v4 behavior.
- [ ] Implement only the v4 schema selection and validation branches in `review_bundle.py`; do not change v1–v3 branches.
- [ ] Rerun the v4 tests and the complete `tests/vip_fvs/unit/test_review_bundle.py` module.

### Task 2: Bind POINT provenance into v4 digests and persistence

**Files:**
- Modify: `src/vip_fvs/review_bundle.py`
- Test: `tests/vip_fvs/unit/test_review_bundle.py`
- Test: `tests/vip_fvs/integration/test_review_bundle_persistence.py`

**Interfaces:**
- Extend `_dependency_projection(payload)` only for v4 to include `candidate_provenance` and its source/generation identity.
- Continue to use `dependency_digest(payload)`, `record_digest(record)`, `save_review_bundle(bundle, path)`, and `load_review_bundle(path)` as the persistence surface.
- Permit saving newly created v4 bundles while preserving the existing prohibition on republishing historical v1 bundles.

- [ ] Add a test that mutating each v4 provenance field changes both dependency and record digests.
- [ ] Add a test that an unchanged v4 record atomically saves and loads in a fresh process with identical record/dependency digests and exact POINT fields.
- [ ] Add a test that a tampered candidate digest, provenance field, or dependency digest refuses on load and that sealed-bundle lookup does not reuse a changed POINT.
- [ ] Run `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest -q tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py`.

### Task 3: Carry the retrieval POINT without deriving an E01 interval

**Files:**
- Modify only if required: `src/vip_fvs/refinement_adapter.py`
- Test: `tests/vip_fvs/unit/test_refinement_adapter.py`
- Test: `tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py`

**Interfaces:**
- Preserve `RefinementRequest` as the caller-supplied source, stream, requested integer PTS interval, and rational-timebase contract.
- Preserve the current adapter requirement that E01 measurement revalidates the source digest and stream identity.
- Reuse `refine_requested_candidate` and its `RefinementRequest`; add the v4 POINT only at ReviewBundle assembly after E01 returns. Do not change `prepare_real_source` or any path that reads caller-selected real media.
- Build the generated integration fixture from the existing generated source and bundle helpers in `tests/vip_fvs/integration/test_fixture_editorial_handoff.py`; use the current production refinement, ReviewBundle, fixture-plan, and preview APIs.

- [ ] Add a generated-fixture test proving an explicitly supplied request interval is passed unchanged into E01 while the unrelated candidate POINT remains unchanged in `candidate_provenance`.
- [ ] Add refusal tests for absent request, candidate/request source or generation mismatch, stale source digest, and changed selected stream.
- [ ] Run `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest -q tests/vip_fvs/unit/test_refinement_adapter.py tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py` and confirm the new tests fail before implementation.
- [ ] Implement the smallest fixture-compatible assembly change needed to pass the request and POINT separately; retain the existing `MATCHED` nonbinding ingress behavior.
- [ ] Rerun both test modules and confirm measured E01 source PTS, timebase, and byte digest are the sole plan timing input.

### Task 4: Prove the generated editorial-to-QC journey and refusal boundaries

**Files:**
- Create: `tests/vip_fvs/integration/test_generated_full_editorial_qc.py`
- Modify only if required: `src/vip_fvs/editorial_plan.py`
- Modify only if required: existing `src/gate3/` adapters called by the generated preview path

**Interfaces:**
- Reuse `build_fixture_plan_from_review_bundle(bundle_path, *, fixture_provenance_path, decision, plan_id, plan_revision, prior_revision=None)`.
- Reuse existing generated source creation, E01 evidence parsing, explicit fixture decision, versioned plan persistence, preview, QC, and receipt APIs. Do not add a parallel renderer or product API.

- [ ] Add one integration test that creates generated media, performs retrieval and v4 save/reopen, supplies an unrelated explicit PTS interval, validates E01, applies an explicit `SYNTHETIC_HUMAN` fixture decision, builds/reopens a versioned plan, renders with generated FFmpeg/FFprobe, and verifies QC and receipt identity.
- [ ] Assert the resulting plan timing equals E01 measured source PTS and never the candidate POINT; assert the candidate remains `MATCHED` and nonbinding throughout.
- [ ] Add negative integration cases for missing request, rejected fixture decision, stale source or bundle, altered plan/bundle lineage, output/QC tampering, and export-authority escalation.
- [ ] Run `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest -q tests/vip_fvs/integration/test_generated_full_editorial_qc.py` and confirm the intended positive and negative cases fail for the missing connection.
- [ ] Implement only the smallest connection in the existing path; rerun the integration test and ensure generated FFmpeg/FFprobe is exercised rather than mocked.

### Task 5: Preserve v1–v3 compatibility and run the complete focused regression set

**Files:**
- Modify only if required: `tests/vip_fvs/unit/test_review_bundle.py`
- Modify only if required: `tests/vip_fvs/integration/test_review_bundle_persistence.py`
- Modify only if required: `tests/vip_fvs/integration/test_editorial_resume.py`

**Interfaces:**
- Keep existing v1, v2, and v3 schemas and digest projections byte-for-byte unchanged.
- Keep current editorial resume and plan callers valid for their existing versions.

- [ ] Run `PYTHONPATH=.:src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest -q tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/unit/test_refinement_adapter.py tests/vip_fvs/integration/test_review_bundle_persistence.py tests/vip_fvs/integration/test_editorial_resume.py tests/vip_fvs/integration/test_local_preview_real_tools_generated.py tests/vip_fvs/integration/test_source_snapshot_temporal_authority_successor.py tests/vip_fvs/integration/test_generated_full_editorial_qc.py`.
- [ ] Verify the existing historical v1 digest test and all v1–v3 persistence/editorial tests pass without changed expected bytes.
- [ ] Run `git diff --check` and the repository’s applicable source verifier and secret audit before candidate review.
- [ ] Request a fresh independent exact-SHA review of the complete v4 candidate; address any correctness finding before integration.

## Scope decisions

- No new dependencies, CLI surface, model/provider, real-source path, human-review simulation, or export permission is needed.
- If the current API cannot supply source/generation/model/index identity without reading protected data or changing v1–v3 semantics, stop P40 and record the exact missing field/consumer as `BLOCKED_CONTRACT`; do not infer identity.
- P40 may proceed only after this plan receives written Owner review. Product code remains paused until then.
