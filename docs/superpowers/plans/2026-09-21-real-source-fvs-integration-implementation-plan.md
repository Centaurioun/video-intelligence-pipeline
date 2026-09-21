# Real-Source FVS Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the existing local/synthetic functional vertical slice to one explicitly authorized developer-local source while preserving measured PTS authority, durable editorial pause/resume, and a separately authorized non-production preview.

**Architecture:** Add a sibling RealSourceVerticalSliceServices composition boundary. Phase 1 measures and hashes the source, performs frozen local retrieval, refines the ranked MATCHED locator against source-native presentation PTS, seals an immutable ReviewBundle, and stops at AWAITING_EDITORIAL_DECISION. Phase 2 consumes a separately persisted human ACCEPT artifact to build one non-exportable REAL plan; an independently authorized LocalPreviewAdapter may produce a local preview, followed by independent verifier/QC/receipt checks.

**Tech Stack:** Python 3.14-compatible standard library, existing gate0 identity/policy contracts, existing experiments/persistent_local_index local retrieval APIs, existing Gate-3 PtsTable/refinement/plan/placement/mapping/verifier/QC/receipt contracts, JSON Schema, pytest, and argv-only local ffprobe/ffmpeg. No dependency installation or provider/cloud access is part of this milestone.

**Spec:** docs/superpowers/specs/2026-09-21-real-source-fvs-integration-design.md at approved commit 20e7630b67901783a299b6f0168b3ac494caa0f6

## Global Constraints

- Future implementation starts from experiment/local-semantic-real-pilot-v1@b1784038e3f5a3e648ce5c8d5470c41fd286e2a9, preserving pilot fix 0a1c1a0218643b05d6c3652d1d08ac6d201d7094 in src/gate3/container.py and experiments/persistent_local_index/local_model.py.
- Real mode is explicit and never falls back to SyntheticVerticalSliceServices; real evidence never calls vip_fvs.source_adapter._synthetic_probe().
- MATCHED semantic hits are non-binding. Exact boundaries use integer source-native presentation PTS, measured timebase, and PtsTable.first_strictly_after() or the measured stream-tail rule; nominal FPS, seconds-to-ticks arithmetic, and decode-order timestamps are prohibited.
- Canonical record shape is exactly record_id, record_type, record_schema_version, record_digest, payload; it is distinct from Gate-0 ArtifactEnvelope.
- record_digest hashes the complete canonical record. dependency_digest hashes only source revision/SHA/byte count, selected stream/timebase/probe digest, authorization/policy identity, query, model/processor/semantic-space/generation/index identity, candidate assertion, and refinement evidence; display/path/creation/host metadata are excluded.
- Review status is exactly AWAITING_EDITORIAL_DECISION after prepare. No model or retrieval path creates HumanDecisionArtifact.
- Gate-3 decision classes are exactly ACCEPT, REJECT, and MODIFY; there is no DEFER. Only ACCEPT may create a REAL plan. REJECT is durable and creates no plan. MODIFY records non-empty requested_modification, creates no plan, and requires a newly refined/reviewable bundle before a later acceptance.
- A REAL plan has one accepted clip, one TimelinePlacement on track V1, order 0, a half-open interval, explicit timeline domain/timebase, digest-bound mapping, source revision, decision ref, and refinement evidence; export_eligible is always false. Do not manufacture principal_authority_evidence.
- LocalPreviewAdapter is distinct from and cannot reuse SyntheticRenderAdapter. Preview is NON_PRODUCTION_PREVIEW, production_eligible=false, export_eligible=false, and requires a separate current authorization. Production export, protected/archive media, provider/cloud calls, model downloads, and Gate promotion remain unauthorized.
- Preserve source bytes and retain raw/canonical probe evidence, artifact provenance, source/run/attempt identity, model/tool/configuration identity, evidence class, and policy identity for every derived claim.
- Use /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python for verification where available; do not install packages.

## Verified file map

The future implementation base was inspected at b1784038e3f5a3e648ce5c8d5470c41fd286e2a9. Existing seams to reuse or minimally adapt are src/vip_fvs/coordinator.py, src/vip_fvs/source_adapter.py, src/vip_fvs/retrieval_adapter.py, src/vip_fvs/refinement_adapter.py, src/vip_fvs/editorial_plan.py, src/vip_fvs/cli.py, src/gate3/container.py, src/gate3/pts.py, src/gate3/refinement.py, src/gate3/mapping.py, src/gate3/placement.py, src/gate3/plan.py, src/gate3/render_adapter.py, src/gate3/verify.py, src/gate3/qc.py, src/gate3/receipt.py, and experiments/persistent_local_index/{indexer,search,media,model_space,storage}.py.

Planned new files are:

- src/vip_fvs/real_source_probe.py: measured local ffprobe invocation, source binding, probe artifact, and mutation checks.
- src/vip_fvs/real_source_service.py: explicit real prepare orchestration and durable phase-1 persistence.
- src/vip_fvs/review_bundle.py: closed canonical record, digest projections, persistence, idempotent lookup, and stale-state checks.
- src/vip_fvs/human_decision.py: closed decision record, ACCEPT/REJECT/MODIFY validator, and supersession rules.
- src/vip_fvs/real_plan.py: accepted-decision bridge to Gate-3 REAL plan, mapping, and one placement.
- src/vip_fvs/local_preview.py: separately authorized argv-only non-production preview adapter and output attribution.
- src/vip_fvs/real_receipt.py: truthful non-production real-preview receipt profile composed from measured verifier/QC/preview evidence; it does not reuse Gate-3 synthetic-suite claimability fields.
- schemas/vip_fvs/review_bundle.json and schemas/vip_fvs/human_decision.json: closed JSON Schemas.

Planned minimal modifications are src/vip_fvs/coordinator.py, src/vip_fvs/cli.py, and only the existing Gate-3 receipt/verifier integration points proven necessary by tests. New focused tests live under tests/vip_fvs/unit/, tests/vip_fvs/integration/, and tests/vip_fvs/adversarial/; generated media stays in pytest temporary directories.

## Review Focus

1. Source bytes change between probe, review, or resume: tests/vip_fvs/unit/test_real_source_probe.py::test_source_mutation_quarantines_binding and tests/vip_fvs/integration/test_real_source_resume.py::test_resume_rejects_changed_source (Tasks 1 and 7).
2. A ReviewBundle becomes stale after model/generation/refinement dependencies change: tests/vip_fvs/unit/test_review_bundle.py::test_dependency_change_never_reuses_sealed_bundle (Task 2).
3. REJECT or MODIFY accidentally creates an edit plan: tests/vip_fvs/unit/test_human_decision.py::test_reject_and_modify_are_planless (Task 4).
4. Preview is requested without exact authorization or with production scope: tests/vip_fvs/unit/test_local_preview.py::test_preview_requires_current_non_production_authorization and ::test_production_scope_is_refused (Task 6).
5. VFR/B-frame refinement regresses to nominal-FPS or decode-order authority: tests/vip_fvs/unit/test_real_source_service.py::test_vfr_bframe_uses_first_measured_presentation_pts_after_hit (Task 3).

## Dependency DAG and execution shards

    Task 1 measured probe ───────────────┐
                                          ├──> Task 3 real prepare ───────────────┐
    Task 2 ReviewBundle ──┬───────────────┘                                      │
                           └──> Task 4 human decision ──> Task 5 REAL plan ──> Task 6 preview
                                                                                   │
    pilot base/fix verification ───────────────────────────────────────────────────┤
                                                                                   └──> Task 7 verifier/QC/CLI

Tasks 1 and 2 plus read-only Gate-3 interface mapping can proceed independently from the frozen base. Task 4 depends only on Task 2's sealed ReviewBundle contract and can proceed while Task 3 integration is underway. Task 3 waits for Tasks 1 and 2. Task 5 waits for Task 4 and consumes the same ReviewBundle types from Task 2. Task 6 waits for Task 5's resolved plan/placement/mapping artifact set. Task 7 waits for all public interfaces. Each implementation task owns only its listed paths; the main agent integrates and checkpoints the execution branch.

### Task 1: Measured real probe and inventory adapter

**Files:**
- Create: src/vip_fvs/real_source_probe.py
- Test: tests/vip_fvs/unit/test_real_source_probe.py
- Test: tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py
- Read-only integration point: src/vip_fvs/source_adapter.py (do not call _synthetic_probe from real mode)

**Interfaces:**
- Consumes: probe_real_source(source_path: Path, *, executable: Path, timeout_seconds: float, selected_stream_index: int | None, source_revision_id: str, policy_identity: str, run_dir: Path) -> MeasuredSourceBinding; MeasuredSourceBinding fields source_path, source_revision_id, source_sha256, source_byte_count, selected_stream_index, timebase_num, timebase_den, probe_payload, probe_digest, probe_artifact_ref, policy_identity.
- Produces: MeasuredSourceBinding; assert_source_unchanged(binding: MeasuredSourceBinding) -> None; MeasuredProbeRefusal(ValueError) with stable fail-closed reason codes.

- [ ] Step 1: Write the failing test. Patch subprocess.run and assert probe_real_source passes an argv list containing the explicit executable and exact local path, rejects URL-like paths, rejects non-zero exit/invalid JSON/no video or ambiguous selected streams, writes raw and canonical probe evidence, records SHA-256 and byte count, and returns the measured rational timebase. Add a mutation test that changes bytes after probing and expects SOURCE_DIGEST_MISMATCH from assert_source_unchanged.
- [ ] Step 2: Run the focused tests to verify RED. Run /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py -q; expect collection failure because the new module and types do not exist.
- [ ] Step 3: Write the minimal implementation. Implement subprocess.run([str(executable), "-v", "error", "-select_streams", "v", "-show_entries", "stream=index,codec_type,time_base,width,height", "-of", "json", str(source_path)], capture_output=True, text=True, timeout=timeout_seconds, check=False). Reject shell strings, non-local protocols, missing files, non-zero return, malformed JSON, zero or multiple video streams when no explicit selection exists, and invalid positive integer timebases. Hash before and after artifact creation, persist raw stdout plus sorted canonical JSON and digests, and never copy or mutate the source.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify all probe, stream, digest, and refusal tests pass.
- [ ] Step 5: Run focused regressions. Run the same interpreter with -m pytest experiments/persistent_local_index/tests/test_media_pts.py tests/vip_fvs/unit/test_source_adapter.py -q and confirm existing synthetic probe behavior is unchanged.
- [ ] Step 6: Commit. git add src/vip_fvs/real_source_probe.py tests/vip_fvs/unit/test_real_source_probe.py tests/vip_fvs/adversarial/test_real_source_probe_boundaries.py && git commit -m "feat: add measured real source probe seam".

### Task 2: ReviewBundle schema, persistence, and staleness

**Files:**
- Create: src/vip_fvs/review_bundle.py
- Create: schemas/vip_fvs/review_bundle.json
- Test: tests/vip_fvs/unit/test_review_bundle.py
- Test: tests/vip_fvs/integration/test_review_bundle_persistence.py

**Interfaces:**
- Consumes: ReviewBundle.create(payload: Mapping[str, Any], *, run_id: str, bundle_id: str, created_at: str) -> ReviewBundle; ReviewBundle.to_record() -> dict[str, Any]; ReviewBundle.record_digest -> str; ReviewBundle.dependency_digest -> str; save_review_bundle(bundle: ReviewBundle, path: Path) -> Path; load_review_bundle(path: Path) -> ReviewBundle; bundle.is_stale(current_dependencies: Mapping[str, Any]) -> bool.
- Produces: immutable ReviewBundle with review_status == AWAITING_EDITORIAL_DECISION, decision is None, canonical five-field record, complete record digest, load-bearing dependency digest, and idempotent find_sealed_bundle(run_dir: Path, dependency_digest: str) -> ReviewBundle | None.

- [ ] Step 1: Write the failing test. Assert the closed schema rejects extra fields and envelope-shaped records, record_digest changes when any retained payload field changes, dependency_digest remains unchanged for path/display/creation/host metadata changes, and changes for source, probe/timebase, policy, query, model/processor/semantic-space, generation/index, candidate, or refinement evidence changes. Assert repeated identical dependencies return the same sealed bundle and a changed dependency creates a new bundle. Assert a fresh-process load preserves the digest and status.
- [ ] Step 2: Run the focused tests to verify RED. Run the same interpreter with -m pytest tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py -q; expect missing module/schema failures.
- [ ] Step 3: Write the minimal implementation. Define explicit dataclasses and canonical JSON serialization with sorted keys and no implicit default=str; compute dependency_digest from an allowlisted projection; compute record_digest over the complete record with its digest field excluded during canonicalization then inserted; reject mismatched digests, stale source/policy/model/index/candidate/refinement, and non-AWAITING_EDITORIAL_DECISION prepare states. Store sealed records atomically and scan by dependency digest before minting a new record.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify schema closure, digest projections, fresh-process readback, idempotency, and stale rejection.
- [ ] Step 5: Run focused regressions. Run the same interpreter with -m pytest tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_identity.py tests/vip_fvs/unit/test_coordinator.py -q and ensure Gate-0 ArtifactEnvelope behavior is unchanged.
- [ ] Step 6: Commit. git add src/vip_fvs/review_bundle.py schemas/vip_fvs/review_bundle.json tests/vip_fvs/unit/test_review_bundle.py tests/vip_fvs/integration/test_review_bundle_persistence.py && git commit -m "feat: persist digest-bound review bundles".

### Task 3: Real-source prepare service

**Files:**
- Create: src/vip_fvs/real_source_service.py
- Test: tests/vip_fvs/unit/test_real_source_service.py
- Test: tests/vip_fvs/integration/test_real_source_prepare.py
- Modify minimally: src/vip_fvs/coordinator.py

**Interfaces:**
- Consumes: RealSourceVerticalSliceServices.prepare(source: Path, query: str, *, index_root: Path, model_root: Path, semantic_runtime: LocalSemanticRuntime, authorization: RealSourceAuthorization, run_dir: Path, probe_executable: Path, probe_timeout_seconds: float) -> ReviewBundle; retrieve(source_binding: MeasuredSourceBinding, query: str, index_root: Path, *, top_k: int, fake_embedder: bool, image_embedder: Callable, text_embedder: Callable, semantic_space: SemanticSpace, invocation_ref: str) -> RetrievalResult; refine_retrieval_candidate(hit: SearchHit, *, source_path: Path, source_revision_id: str, requested_pts: tuple[int, int], stream_index: int, attempt_id: str, tool_identity: Mapping[str, Any], selected_stream_index: int) -> RefinementResult; PtsTable.first_strictly_after(tick: int) -> int | None.
- Produces: RealSourceAuthorization (discovery/refinement policy, exact source revision and digest, query/model/index scope); RealSourcePrepareResult(bundle: ReviewBundle, status: Literal["AWAITING_EDITORIAL_DECISION"]); RealSourceVerticalSliceServices with no synthetic fallback. Consumes Task 2 save/find/seal ReviewBundle APIs rather than defining a second persistence format.

- [ ] Step 1: Write the failing test. Inject a measured probe, local fake semantic runtime, deterministic SearchHit, and parser timing payload containing nonuniform presentation PTS and B-frame/DTS metadata. Assert prepare hashes the named source, calls retrieval with the supplied real semantic identity, keeps the hit MATCHED/non-binding, selects first_strictly_after(hit.pts), emits MEASURED source-PTS refinement, persists no decision, and returns exactly AWAITING_EDITORIAL_DECISION. Add a test that monkeypatches _synthetic_probe to raise and proves real prepare never calls it.
- [ ] Step 2: Run the focused tests to verify RED. Run the same interpreter with -m pytest tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/integration/test_real_source_prepare.py -q; expect missing-module/signature failures.
- [ ] Step 3: Write the minimal implementation. Compose probe_real_source, retrieve with explicit image/text embedders and SemanticSpace, and refine_retrieval_candidate against the original named path. Verify authorization scope and source digest before retrieval and before refinement; construct PtsTable(TimeBase(timebase_num, timebase_den), measured_pts); require the hit PTS as a member and use first_strictly_after for the half-open end, applying only the measured stream-tail rule when no later PTS exists. Persist candidate/refinement evidence and delegate sealing to Task 2. Do not construct a human decision or edit plan.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify VFR/B-frame, no-synthetic-probe, no-decision, and authorization tests pass.
- [ ] Step 5: Run focused regressions. Run the same interpreter with -m pytest tests/vip_fvs/integration/test_vertical_slice.py tests/vip_fvs/unit/test_refinement_adapter.py experiments/persistent_local_index/tests/test_search.py experiments/persistent_local_index/tests/test_media_pts.py -q.
- [ ] Step 6: Commit. git add src/vip_fvs/real_source_service.py src/vip_fvs/coordinator.py tests/vip_fvs/unit/test_real_source_service.py tests/vip_fvs/integration/test_real_source_prepare.py && git commit -m "feat: compose real source prepare service".

### Task 4: HumanDecisionArtifact and editorial resume

**Files:**
- Create: src/vip_fvs/human_decision.py
- Create: schemas/vip_fvs/human_decision.json
- Test: tests/vip_fvs/unit/test_human_decision.py
- Test: tests/vip_fvs/integration/test_editorial_resume.py

**Interfaces:**
- Consumes: load_human_decision(path: Path) -> HumanDecisionArtifact; validate_human_decision(decision: HumanDecisionArtifact, bundle: ReviewBundle) -> HumanDecisionArtifact; HumanDecisionArtifact.create(decision_id: str, bundle: ReviewBundle, *, decision_class: Literal["ACCEPT", "REJECT", "MODIFY"], rationale: str, principal_ref: str, target_plan_revision: int, requested_modification: str | None = None, accepted_sub_interval_ref: str | None = None) -> HumanDecisionArtifact.
- Produces: HumanDecisionArtifact with own digest, bundle record_digest/dependency_digest, candidate/refinement/evidence/source/plan pins, EDITORIAL_INFERENCE class, and EditorialDisposition(decision: HumanDecisionArtifact, terminal_state: Literal["ACCEPTED_FOR_PLAN", "REJECTED", "MODIFICATION_REQUESTED"], plan_action: Literal["BUILD_REAL_PLAN", "NONE"]). This task never imports or invokes Task 5's plan builder.

- [ ] Step 1: Write the failing test. Test closed-schema rejection, empty rationale, non-human/model principal, missing requested_modification for MODIFY, bundle/refinement/source/evidence/plan-revision mismatches, and changed-decision supersession. Assert ACCEPT yields plan_action="BUILD_REAL_PLAN"; REJECT and MODIFY yield plan_action="NONE"; no Task-5 plan function is imported or called. Assert no decision leaves the bundle unchanged at AWAITING_EDITORIAL_DECISION. In v1 accepted_sub_interval_ref, when present, may only reference the already reviewed binding refinement in the sealed bundle; raw tick sub-intervals or a different refinement require MODIFY and a newly sealed review bundle.
- [ ] Step 2: Run the focused tests to verify RED. Run the same interpreter with -m pytest tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py -q; expect missing schema/module failures.
- [ ] Step 3: Write the minimal implementation. Enforce exact three-class enum, non-empty rationale, stable human principal_ref that is not a model or SYNTHETIC_HUMAN, exact bundle and evidence digest cross-links, optional accepted_sub_interval_ref restricted to the bundle's reviewed refinement, and immutable JSON persistence. Persist ACCEPTED_FOR_PLAN, REJECTED, or MODIFICATION_REQUESTED dispositions only; plan construction belongs exclusively to Task 5. Preserve the original sealed bundle and make superseding decisions explicit.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify ACCEPT/REJECT/MODIFY behavior and model non-creation.
- [ ] Step 5: Run focused regressions. Run the same interpreter with -m pytest tests/vip_fvs/unit/test_editorial_plan.py tests/vip_fvs/adversarial/test_editorial_authority.py tests/gate3/test_fvs_synthetic.py -q.
- [ ] Step 6: Commit. git add src/vip_fvs/human_decision.py schemas/vip_fvs/human_decision.json tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/integration/test_editorial_resume.py && git commit -m "feat: add explicit human decision artifacts".

### Task 5: REAL plan, mapping, and one-clip placement

**Files:**
- Create: src/vip_fvs/real_plan.py
- Test: tests/vip_fvs/unit/test_real_plan.py
- Test: tests/vip_fvs/adversarial/test_real_plan_authority.py
- Read-only/reuse: src/gate3/plan.py, src/gate3/placement.py, src/gate3/mapping.py, src/gate3/timeline.py

**Interfaces:**
- Consumes: build_real_edit_plan(bundle: ReviewBundle, decision: HumanDecisionArtifact, *, plan_id: str, plan_revision: int) -> RealPlanArtifacts; to_gate3_editorial_decision(decision: HumanDecisionArtifact) -> gate3.editorial.EditorialDecision; Gate-3 TimelinePlacement, TimelineDomain, TimeBase, and EditPlanRevision constructors.
- Produces: SourceTimelineMapping(mapping_id: str, source_refinement_id: str, source_timebase_num: int, source_timebase_den: int, source_start_pts: int, source_end_pts: int, timeline_domain: TimelineDomain, offset_ticks: int, scale_num: int, scale_den: int, record_digest: str); RealPlanArtifacts(plan: EditPlanRevision, placement: TimelinePlacement, placement_digest: str, mapping: SourceTimelineMapping, mapping_digest: str, editorial_decision: gate3.editorial.EditorialDecision). The v1 mapping is exact and direct: timeline timebase equals the source timebase and timeline_tick = source_pts - source_start_pts (scale 1/1). This FVS record is intentionally distinct from gate3.mapping.MappingArtifact because the current Gate-3 hop enum has no direct source_pts_to_timeline hop.
- The emitted EditPlanRevision has plan_scope="REAL", exactly one TimelinePlacement(track="V1", order_index=0, endpoint_semantics="half_open"), export_plan_structurally_valid=True when shape is valid, and export_eligible=False.

- [ ] Step 1: Write the failing test. Build a binding-eligible measured refinement and validated ACCEPT decision fixture. Assert to_gate3_editorial_decision produces a real gate3.editorial.EditorialDecision bound to the exact refinement and target revision. Assert RealPlanArtifacts pins exact source revision/SHA, refinement evidence digest, decision ID, direct source-to-timeline mapping digest, timeline domain whose timebase equals the source timebase, one placement at timeline start 0 with end_ticks == source_end_pts - source_start_pts, and persisted placement/mapping digests. Assert missing pin, REJECT/MODIFY, semantic interval, non-1/1 v1 mapping, extra tracks, overlap, or fabricated principal_authority_evidence is refused; assert export_eligible is false.
- [ ] Step 2: Run the focused tests to verify RED. Run the same interpreter with -m pytest tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_real_plan_authority.py -q; expect missing module/factory failures.
- [ ] Step 3: Write the minimal implementation. Project only a validated ACCEPT artifact into gate3.editorial.EditorialDecision(principal_kind="human", fixture_scope=None) and preserve its rationale/refs without inventing principal_authority_evidence. Build SourceTimelineMapping as an exact offset-only 1/1 mapping in the same rational timebase as the measured source interval; canonical-hash its complete record. Construct exactly one TimelinePlacement with source_interval_ref=refinement_id, editorial_decision_ref=decision_id, mapping_artifact_ref=mapping_id, track="V1", order_index=0, timeline_start_ticks=0, timeline_end_ticks=source_end_pts-source_start_pts. Canonical-hash the placement record, then construct EditPlanRevision with plan_scope="REAL", exact source revision list, pinned Gate-3 decision/refinement/evidence maps, and no authority evidence. Reject semantic seconds, non-half-open endpoints, multiple clips/tracks, and source digest substitutions before construction.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify plan pins, placement shape, mapping digest, and non-exportability.
- [ ] Step 5: Run focused regressions. Run the same interpreter with -m pytest tests/gate3/test_fvs_synthetic.py tests/vip_fvs/unit/test_editorial_plan.py tests/vip_fvs/adversarial/test_temporal_authority.py -q.
- [ ] Step 6: Commit. git add src/vip_fvs/real_plan.py tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_real_plan_authority.py && git commit -m "feat: build non-exportable real edit plans".

### Task 6: LocalPreviewAdapter

**Files:**
- Create: src/vip_fvs/local_preview.py
- Test: tests/vip_fvs/unit/test_local_preview.py
- Test: tests/vip_fvs/integration/test_local_preview.py
- Read-only/reuse: src/gate3/render_adapter.py (SyntheticRenderAdapter remains synthetic-only)

**Interfaces:**
- Consumes: LocalPreviewAdapter.render_preview(artifacts: RealPlanArtifacts, *, authorization: PreviewAuthorization, source_path: Path, output_root: Path, ffprobe_executable: Path, ffmpeg_executable: Path, timeout_seconds: float) -> PreviewArtifact; PreviewAuthorization exact plan digest, source SHA/revision, placement_digest, mapping_digest, scope NON_PRODUCTION_PREVIEW, expiry/revocation state. Preview resolves the exact placement/mapping from RealPlanArtifacts rather than attempting to infer them from EditPlanRevision.to_record(), whose placements field contains IDs only.
- Produces: PreviewArtifact with output path, byte count, SHA-256, source-before/source-after digests, argv/config digest, plan/placement refs, tool identity, production_eligible=False, export_eligible=False, and no visual/audio evidence claim.

- [ ] Step 1: Write the failing test. Use generated local fixture media and patch subprocess calls. Assert missing/stale authorization, PRODUCTION_EXPORT scope, path escape, URL/network source, source digest mismatch, ambiguous stream, arbitrary filters, non-source-PTS placement, and export_eligible=True all fail before tool invocation. Assert valid authorization uses explicit argv-only ffprobe/ffmpeg, checks source SHA before and after, writes atomically inside output root, and records output size/SHA.
- [ ] Step 2: Run the focused tests to verify RED. Run the same interpreter with -m pytest tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/integration/test_local_preview.py -q; expect missing module/class failures.
- [ ] Step 3: Write the minimal implementation. Define closed PreviewAuthorization, validate exact current plan/placement/mapping/source refs and local path containment, run measured stream preflight, and build a fixed allowlisted ffmpeg argv from the measured source-PTS interval and selected stream. The command must derive timing only from integer source PTS + exact timebase (for example an allowlisted trim path using PTS values), never nominal FPS; caller-supplied filters/options are prohibited. Write to a temporary sibling then atomically rename, and rehash source/output. Refuse production/export scope and never call SyntheticRenderAdapter.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify all fail-closed boundaries plus output attribution.
- [ ] Step 5: Run focused regressions. Run the same interpreter with -m pytest tests/vip_fvs/integration/test_vertical_slice.py tests/gate3/test_fvs_synthetic.py tests/vip_fvs/adversarial/test_closure_blockers.py -q.
- [ ] Step 6: Commit. git add src/vip_fvs/local_preview.py tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/integration/test_local_preview.py && git commit -m "feat: add separately authorized local preview".

### Task 7: Verifier, QC, receipt, CLI, and resume integration

**Files:**
- Modify: src/vip_fvs/cli.py
- Modify minimally: src/vip_fvs/coordinator.py
- Create: src/vip_fvs/real_receipt.py
- Create: tests/vip_fvs/integration/test_real_cli_acceptance.py
- Create: tests/vip_fvs/integration/test_real_receipt_resume.py
- Create: tests/vip_fvs/adversarial/test_real_verifier_qc.py
- Modify only if required by failing tests: src/gate3/verify.py, src/gate3/qc.py, src/gate3/receipt.py

**Interfaces:**
- Consumes: vip-fvs real prepare --source PATH --query TEXT --index-root DIR --model-root DIR --model-identity ID --model-revision REV --weights-sha256 HEX --run-dir DIR; vip-fvs real decide --review PATH --decision-file PATH --output PATH; vip-fvs real preview --plan PATH --preview-authorization PATH --output DIR; run_verification(evidence_dir: Path, subjects: Sequence[Mapping[str, Any]], container_path: Path, config_digest: str, attempt_id: str); QCReport; gate3.receipt.verify_verifier_report and measurement_record as reusable verification primitives; load_review_bundle(path: Path); load_human_decision(path: Path); LocalPreviewAdapter.render_preview(artifacts: RealPlanArtifacts, *, authorization: PreviewAuthorization, source_path: Path, output_root: Path, ffprobe_executable: Path, ffmpeg_executable: Path, timeout_seconds: float) -> PreviewArtifact.
- Produces: build_real_preview_receipt(*, review_bundle: ReviewBundle, decision: HumanDecisionArtifact, plan_artifacts: RealPlanArtifacts, preview: PreviewArtifact, verifier_report: Mapping[str, Any], technical_qc: Mapping[str, Any], run_id: str, attempt_id: str) -> Mapping[str, Any]; compact CLI JSON summaries with durable artifact refs; fresh-process resume outcomes; idempotent repeated prepare/decide/preview behavior; fail-closed STALE/QUARANTINED errors. The real receipt scope is LOCAL_REAL_NON_PRODUCTION_PREVIEW, export_eligible=false, production_eligible=false, and it has no Gate-3 M3 claimability fields.
- The current gate3.receipt.build_receipt() is a Gate-3 suite/maturity receipt with discriminating-VFR, suite-completeness, resource-evidence, and M3 claimability semantics; do not call or broaden it for this real-preview product receipt.

- [ ] Step 1: Write the failing test. Exercise CLI parsing/dispatch in-process through vip_fvs.cli.main(argv) with monkeypatched/defaultable real-service and preview factories; use separate fresh Python subprocesses only to reload persisted ReviewBundle/decision/plan artifacts and prove resume/readback, not to smuggle callable test doubles across process boundaries. Assert prepare reports AWAITING_EDITORIAL_DECISION; decide ACCEPT emits a persisted RealPlanArtifacts set with a REAL non-exportable plan; REJECT/MODIFY emit durable outcomes and no plan artifacts; preview without authorization and production scope refuse; stale bundle/decision/plan refuses; verifier re-derives source/PTS/evidence, QC rejects contradictions, and build_real_preview_receipt records actual preview execution without visual/audio observation or M3/synthetic-suite claims.
- [ ] Step 2: Run the focused tests to verify RED. Run the same interpreter with -m pytest tests/vip_fvs/integration/test_real_cli_acceptance.py tests/vip_fvs/integration/test_real_receipt_resume.py tests/vip_fvs/adversarial/test_real_verifier_qc.py -q; expect missing CLI subcommands, receipt profile, and integration failures.
- [ ] Step 3: Write the minimal implementation. Add an explicit real parser branch with the three commands and required arguments; keep dependency construction in small default factory functions that tests can monkeypatch in-process without adding an environment-controlled production bypass. Route summaries to stdout and durable details to run-dir. Persist and resolve the plan, placement, and mapping records together so preview never reconstructs authority from a bare placement ID. Compose build_real_preview_receipt from the independently persisted verifier/QC/preview evidence and exact digest cross-links; retain NOT_OBSERVED only for unresolved visual/audio/provider/archive/production/OS-egress claims and do not copy Gate-3 synthetic-suite/M3 fields. Make repeated commands read existing terminal artifacts when dependency/decision digests match and reject stale inputs without repair.
- [ ] Step 4: Run the focused tests to verify GREEN. Re-run the exact command and verify all command, receipt, stale, idempotency, and contradiction cases.
- [ ] Step 5: Run focused regressions. Run the full end-of-milestone matrix below and confirm synthetic FVS behavior remains unchanged.
- [ ] Step 6: Commit. git add src/vip_fvs/cli.py src/vip_fvs/coordinator.py src/vip_fvs/real_receipt.py tests/vip_fvs/integration/test_real_cli_acceptance.py tests/vip_fvs/integration/test_real_receipt_resume.py tests/vip_fvs/adversarial/test_real_verifier_qc.py && git commit -m "feat: wire real FVS CLI verification and receipts" (include Gate-3 files only if a focused failing test required a minimal compatible change).

## End-of-milestone verification

Run these commands from the future implementation base checkout, using the compatible interpreter and no network/provider/model operations:

    PY=/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python
    $PY -m pytest tests/vip_fvs -q
    $PY -m pytest experiments/persistent_local_index/tests/test_media_pts.py experiments/persistent_local_index/tests/test_search.py experiments/persistent_local_index/tests/test_source_lifecycle.py -q
    $PY -m pytest tests/gate0/integration/test_inventory_policy.py tests/gate0/integration/test_preflight_egress.py tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py -q
    $PY -m pytest tests/gate3/test_fvs_synthetic.py tests/vip_fvs/unit/test_refinement_adapter.py tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_temporal_authority.py tests/vip_fvs/adversarial/test_real_verifier_qc.py -q
    $PY -m pytest tests/vip_fvs/integration/test_vertical_slice.py tests/vip_fvs/integration/test_real_source_prepare.py tests/vip_fvs/integration/test_real_cli_acceptance.py -q
    $PY -m pytest tests/vip_fvs/unit/test_human_decision.py tests/vip_fvs/unit/test_local_preview.py tests/vip_fvs/integration/test_editorial_resume.py tests/vip_fvs/integration/test_local_preview.py -q
    $PY -m pytest tests/vip_fvs/integration/test_review_bundle_persistence.py tests/vip_fvs/integration/test_real_receipt_resume.py -q
    git diff --check

The end-of-milestone review must explicitly confirm synthetic CFR/VFR acceptance, injected real-source prepare acceptance, ACCEPT/REJECT/MODIFY behavior, preview no-authorization refusal, production-scope refusal, stale bundle/decision/plan rejection, exact approved spec/base/fix lineage, no synthetic probe on real paths, no model-created decision, export_eligible=false, distinct preview adapter, persisted plan+placement+mapping readback, no direct reuse of gate3.receipt.build_receipt for the real-preview receipt profile, and no provider/model-download/Gate-promotion scope leakage. Before commit, run the writing-plans self-review: spec coverage, unfinished-content scan, type/signature consistency, and exactly five Review Focus items mapped to owning tests. Commit only this plan on planning/real-source-fvs-integration-implementation-plan-v1; do not merge or write canonical main.