# Task 5 implementation analysis — REAL plan bridge

## Preflight

```text
run_id=run-20260921-real-source-fvs-implementation
lane_id=task5-analysis
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-task5-analysis/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task5-analysis/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task5-analysis
base_sha=51fb24aaa73aae46fe94ba8dc3f05d6f9787b785
head_sha=51fb24aaa73aae46fe94ba8dc3f05d6f9787b785
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/lanes/task5-analysis.md
effective_executor=gpt-5.6-luna/medium
real_media_provider_model_activity=NO
dependency_installation=NO
```

`git status --short --branch` was clean at preflight. The repository reading order,
project handoff, run ledger, implementation packet, approved Gate-3 interface map
(`e-gate3-map.md`), and the current Gate-3 constructors were inspected. The Task 5
RED-test files (`tests/vip_fvs/unit/test_real_plan.py` and
`tests/vip_fvs/adversarial/test_real_plan_authority.py`) are not present at this
frozen base; the sibling `task5-tests` branch also has no Task 5 test commit yet.
No media, provider, model, network, or real-source execution was performed.

## Contract and implementation seam

The approved packet assigns Task 5 exclusively to
`src/vip_fvs/real_plan.py`. It should expose a small bridge, preferably:

```python
to_gate3_editorial_decision(decision: HumanDecisionArtifact) -> EditorialDecision
build_real_edit_plan(
    bundle: ReviewBundle,
    decision: HumanDecisionArtifact,
    *, plan_id: str,
    plan_revision: int,
) -> RealPlanArtifacts
```

`RealPlanArtifacts` should retain the typed `EditPlanRevision`, the one typed
`TimelinePlacement`, the focused source-to-timeline mapping, the mapping and
placement digests, and the projected Gate-3 `EditorialDecision`. The bridge may
construct records in memory; persistence/CLI ownership belongs to the later Task 6/7
surface unless the integrated tests explicitly require a narrow serializer.

The bridge must accept only a freshly validated sealed `ReviewBundle` plus an
`HumanDecisionArtifact` whose class is `ACCEPT`. It must re-check, rather than trust
duplicated decision fields, exact equality of:

* decision bundle `record_digest` and `dependency_digest` to the bundle;
* decision refinement ID, refinement `evidence_digest`, source revision ID, and
  source SHA to the bundle;
* bundle `review_status == AWAITING_EDITORIAL_DECISION` and `decision is None`;
* positive requested plan revision and `plan_action == BUILD_REAL_PLAN`.

REJECT and MODIFY are planless and must fail closed before importing/calling any
plan constructor. The ReviewBundle remains immutable/awaiting-decision; Task 5 must
not write a decision into it.

## Gate-3 constructor findings and authority pitfalls

1. `gate3.editorial.EditorialDecision` accepts a human principal and all three
   decision classes, but Task 5 must project ACCEPT only. Preserve the artifact's
   decision ID, principal reference, rationale, refinement ID, target revision,
   options/manifest/sub-interval where permitted. Do not fabricate
   `principal_authority_evidence`; the live property is always `None`.

2. `EditPlanRevision` freezes mappings and calls `validate_placement_set` at
   construction. Therefore pass the complete `TimelinePlacement` object internally,
   not a placement-ID string. `to_record()` intentionally projects placement IDs
   only at the emitted A.6 record. Supplying strings internally would make FR-13
   overlap validation vacuous.

3. A REAL plan requires `is_binding_eligible(refinement)`, not merely a
   `binding_eligible` flag or the ReviewBundle's measured-looking `source_pts`
   interval. The current `real_source_service` emits a ReviewBundle refinement that
   is measured structurally but is not a complete C2 byte-bound Gate-3 refinement;
   this is an intentional prerequisite/negative path. A plan bridge must refuse
   that bundle rather than manufacture C2 validation results, named-byte authority,
   frame accuracy, or a source digest substitution. Task 5 tests should use an
   explicit byte-bound synthetic fixture/measurement artifact if they need a positive
   plan case.

4. `EditPlanRevision` REAL scope requires the refinement's non-empty
   `source_revision_id` to appear in `source_revision_ids`, an exact
   `pinned_evidence_digests={refinement_id: refinement["evidence_digest"]}` entry,
   and a projected decision naming the same refinement with revision in range.
   Missing/changed source or evidence pins must be rejected before construction.

5. The current mapping hop enum in `gate3.mapping` has no direct
   `source_pts_to_timeline` hop. Do not extend that enum or force a false multi-hop
   `MappingArtifact`. Task 5 needs a separate focused `SourceTimelineMapping` record
   with exact source/timeline timebase, source start/end PTS, offset, unit scale, and
   canonical self-digest. Its invariant is `timeline_tick = source_pts -
   source_start_pts`, `offset_ticks = -source_start_pts`, `scale_num=1`,
   `scale_den=1`, half-open bounds, and a binding refinement ID.

6. `TimeBase` uses fields `num`/`den` (not `numerator`/`denominator`), and
   `TimelineDomain` must be constructed with the exact source timebase and a stable
   plan/run-local domain ID. The one `TimelinePlacement` is `track="V1"`,
   `order_index=0`, timeline start `0`, end `source_end_pts-source_start_pts`,
   `endpoint_semantics="half_open"`, initial speed/transition, and mapping ID as
   `mapping_artifact_ref`.

7. The final REAL plan may be structurally valid and
   `real_authority_eligible == True`, but must remain `export_eligible == False`.
   `EditPlanRevision.export_eligible` requires an evidence-backed authority surface;
   a human `principal_ref`, `policy_decision_ref`, or Task 5 mapping digest is not
   that evidence. Do not set a fabricated policy reference merely to satisfy the
   property.

8. Do not use semantic seconds, presentation display values, nominal FPS, decode
   order, or a candidate's `pts` field as source-cut authority. The plan interval is
   derived only from the measured integer source-PTS interval and exact timebase;
   source frame and source PTS remain distinct domains.

## Minimal construction algorithm

1. Validate bundle type and obtain a defensive payload copy; validate decision type
   and resolve its sealed bundle pins. Refuse non-ACCEPT or mismatched pins.
2. Extract the exact refinement record. Require byte-bound
   `gate3.refinement.is_binding_eligible` and `source_pts` half-open integer bounds
   with `end > start`; do not coerce strings/floats/bools.
3. Build and canonicalize `SourceTimelineMapping`; compute its digest over the
   complete record with only `record_digest` omitted, then verify the inserted
   digest on read/validation.
4. Project the accepted decision to `gate3.editorial.EditorialDecision` with
   `principal_kind="human"`; keep `principal_authority_evidence` absent.
5. Build the exact `TimeBase`, `TimelineDomain`, one `TimelinePlacement`, and a
   placement digest over the complete placement record. Keep the typed placement
   object for plan construction.
6. Construct `EditPlanRevision(plan_scope="REAL")` with one refinement, one
   projected decision, one source revision, and the exact evidence digest pin.
   Return all artifacts and digests without rendering or exporting.

## Verification and unresolved test dependencies

Once Task 5 RED tests are integrated, minimum checks should cover:

* valid byte-bound ACCEPT creates exactly one REAL, non-exportable plan;
* REJECT/MODIFY, bundle/decision/refinement/source/evidence mismatches, semantic
  intervals, missing C2 authority, changed source digest, FPS-derived coordinates,
  and non-ACCEPT decisions are refused;
* mapping digest is canonical and tamper/readback validation fails closed;
* placement and mapping IDs cannot be used to reconstruct authority without their
  retained full records/digests;
* typed placement is retained internally and overlap/domain checks execute;
* bundle remains unchanged and no real media/provider/model activity occurs.

The exact `RealPlanArtifacts` field names and serializer/readback API remain
`NOT_OBSERVED` until the RED tests arrive. The implementation lane should follow
those tests without broadening Gate-3 core or importing the synthetic
`vip_fvs.editorial_plan` bridge.

## Verdict

`READY_FOR_TASK5_IMPLEMENTATION_AFTER_RED_TEST_INTEGRATION` — the existing
constructors support the one-clip REAL bridge without Gate-3 core changes, provided
the implementation adds the focused `SourceTimelineMapping`, revalidates all sealed
authority pins, passes typed placements into `EditPlanRevision`, and preserves the
non-exportable/NOT_OBSERVED principal-authority boundary.

candidate_files_changed=NONE
checks=read-only inspection; no pytest run because Task 5 tests are absent at frozen base
candidate_head_sha=51fb24aaa73aae46fe94ba8dc3f05d6f9787b785
memo_commit_sha=PENDING
