# DeepSeek Prompt — Root G Spec/Plan Bounded Correction

## TARGET SESSION

Send this to the same existing DeepSeek Root-G session that produced:

- `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`
- `docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`

Root:
`root-real-source-editorial-contract-closure`

Branch:
`execution/execution-portfolio-20260924-v1/real-source-editorial-contract-closure`

This turn is documentation correction only.

NO PRODUCT CODE.
NO TEST IMPLEMENTATION.
NO EDIT TO `src/vip_fvs/**`.
NO EDIT TO `tests/vip_fvs/**`.
NO CLI/GATE3/HUMAN-DECISION/SCHEMA EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO REAL-MEDIA EXECUTION.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. READ THE INDEPENDENT OWNER-REVIEW ADJUDICATION

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_G_SPEC_PLAN_OWNER_REVIEW_ADJUDICATION.md`

Then independently re-verify:

- canonical main;
- Root G remote;
- bootstrap/admin;
- frozen Root D;
- current spec blob;
- current plan blob;
- target product blobs.

At coordinator review time:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`
- Root G `=743d1415c7de80c8a3e9ceff980a31f2b17a4acc`
- admin `=fc21dc587321ba73b82b3cfe3644ce4fcc7c68fe`
- Root D `=332bce40bae94a636d32e02f82b8467d8ae41645`
- spec blob `=e231d71585b4951d2c382b2ff1a99fdaf01e1c56`
- plan blob `=9be4fc647654b87dd6a168c2a1ff5c3bc880ba1f`.

Do not assume these remain unchanged.

If either product target blob changed from:

- `src/vip_fvs/real_source_service.py=7840268a5cd7775aeb7c64d09cbdd9a1cfe66058`
- `src/vip_fvs/real_plan.py=02a5798d97b4133f82b69183137fd052f9717bc6`

return:

`STATUS=ROOT_G_PLAN_CORRECTION_BLOCKED_STALE_PRODUCT_TARGET`

and STOP.

## 2. PRESERVE THE ACCEPTED DESIGN CORE

Do not reopen, broaden, or reinterpret:

- rationally exact locator/probe timebase equivalence;
- selected-stream frame-presentation-only endpoint authority;
- packet/top-level `pts_ticks` non-authority;
- ordered alias fallback;
- no nominal FPS / seconds×FPS;
- authoritative measured-timebase gate before ReviewBundle publication;
- no second parser;
- exact decision/revision equality;
- immediate same-plan prior revision;
- use of existing `gate3.plan.new_revision`;
- exact public input `prior_revision: EditPlanRevision | None`;
- load `-> .plan ->` next revision;
- unchanged CLI;
- exact two product paths;
- exact five test paths;
- no Gate-3/schema/human-decision/Root-D product writes;
- implementation remains unauthorized.

This is not a redesign.

## 3. CORRECTION A — FIX TASK 0 START-SHA SEMANTICS

Current Task 0 incorrectly expects the implementation branch HEAD to equal original `ROOT_BASE_SHA=d3b477...`.

That became false after the legitimate documentation-only spec/plan commit.

Replace the rule with a three-anchor model:

`ROOT_BASE_SHA=d3b477db97541d7cd2775e7c42381eb4875de519`

`AUTHORIZED_IMPLEMENTATION_START_SHA=<supplied by later explicit owner implementation authorization>`

`APPROVED_SPEC_PLAN_BLOBS=<supplied by later explicit owner implementation authorization>`

Task 0 must require:

1. current Root-G HEAD equals `AUTHORIZED_IMPLEMENTATION_START_SHA`;
2. `ROOT_BASE_SHA` is an ancestor of that SHA;
3. approved spec and plan blobs at current HEAD equal the exact blob SHAs named by the future owner implementation authorization;
4. the two product blobs still equal the frozen product baselines;
5. worktree clean;
6. five-path admin allocation remotely durable;
7. explicit implementation authorization present.

Do not hard-code the original base as current HEAD.

Do not invent the future start SHA now; the later owner authorization will name the final corrected remote Root-G head.

## 4. CORRECTION B — FIX SPEC PRODUCT-PATH CROSS-REFERENCE

In spec §1.3, remove the incorrect statement that the two product paths are in §9.1.

Explicitly name the only contemplated product surfaces:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`

State that even these two paths remain non-writable until separate explicit implementation authorization.

In plan Global Constraints, name the same two product paths directly.

Keep §9.1 exclusively the five test paths.

## 5. CORRECTION C — ADD D-PROV-1.C RED TESTS

The plan currently has production steps for the authoritative-refinement/probe timebase gate but no RED tests.

Add actual test skeletons to Task 1 in:

`tests/vip_fvs/unit/test_real_source_temporal_authority.py`

for at least:

### C1. missing measured timebase

A deterministic fake refinement adapter returns a binding-eligible measured refinement with no `time_base`.

Expected:

`AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`

and no `review-bundle.json` is written.

### C2. invalid measured timebase

Use at least one structurally invalid case, for example bool/non-integer/zero denominator.

Expected same refusal class and no bundle publication.

### C3. measured/probe mismatch

Probe timebase is `1/1000`; authoritative measured refinement is valid but `1/2000`.

Expected:

`AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH`

and no bundle publication.

### C4. matching measured tuple

Measured and probe tuple match exactly.

Expected preparation may proceed and both:

- bundle source timebase;
- refinement summary timebase

equal the authoritative measured tuple.

These tests must be RED against current product code for the intended reason.

Use generated/synthetic bytes and deterministic adapters only.

No protected media, no parser duplication.

## 6. CORRECTION D — ACTUALLY TEST DUPLICATE PRESENTATION MULTIPLICITY

Current test only proves that duplicates do not change interval selection.

That does not prove the normative requirement that duplicate frame observations remain preserved in the authoritative projection.

In Task 2, give the frame-presentation projection a concrete module-private helper name.

Recommended:

`_frame_presentation_pts(probe: RealSourceProbeBinding) -> tuple[int, ...]`

or another equally precise private name.

In Task 1 add a RED test that directly proves:

input selected-stream frame observations:

`40, 40, 80`

project to:

`(40, 40, 80)`

not `(40, 80)`.

Then `_source_pts_interval` may derive coordinate selection from that projection without losing evidence multiplicity.

This helper is not a public API and does not change the frozen external interface.

## 7. CORRECTION E — ADD THE TWO MISSING REVISION RED TESTS

Task 4 must add concrete failing tests for both spec-required cases.

### E1. incompatible prior plan scope

Provide a valid `EditPlanRevision` immediate predecessor whose `plan_scope` is not compatible with the REAL plan being built.

Expected:

`PRIOR_REVISION_MUST_HAVE_COMPATIBLE_PLAN_SCOPE`.

You may reuse/import existing read-only synthetic Gate-3/editorial fixture helpers; do not edit them.

The predecessor must be a real valid `EditPlanRevision`, not a fake duck-typed object, because the production contract freezes the accepted type.

### E2. forged/incoherent sealed lineage

Create a valid saved REAL revision >1, alter its sealed plan lineage into an incoherent state, recompute only the envelope integrity values needed to reach lineage validation, and verify:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

Cover at least:

- `derived_from_refs` missing the supersedes digest;
- an additional unrelated derived ref.

Do not weaken canonical envelope/digest checks merely to reach this predicate.

## 8. CORRECTION F — MAKE LOADED LINEAGE MATCH CONSTRUCTION EXACTLY

The current spec says `new_revision` produces:

`derived_from_refs == [prior.digest]`

but load/readback only requires supersedes to appear somewhere in the list.

Make the REAL-plan readback invariant exact.

Revision 1:

- `supersedes is None/absent`
- `derived_from_refs == []`

Revision N > 1:

- `supersedes` is a valid lowercase-hex digest;
- `derived_from_refs == [supersedes]` exactly.

Anything else:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

Apply this same exact rule in:

- spec §6.3;
- Task 5 implementation instructions;
- Task 4 forged-lineage RED tests.

This is a consistency correction to already-approved `new_revision` semantics, not a new feature.

## 9. SELF-REVIEW MUST BE TRUE, NOT ASPIRATIONAL

Re-run the plan self-review after edits.

Mechanically verify that:

- every spec §3 predicate has at least one Task-1 RED test or an explicitly justified invariant guard;
- every spec §4/§6 lineage predicate has a Task-4 RED test;
- D-PROV-1.C is covered;
- duplicate multiplicity is observable in a test;
- scope mismatch is covered;
- forged lineage is covered;
- no test path outside the exact five-path allocation is written;
- no implementation step touches an unauthorized product surface;
- no placeholder/TODO remains;
- Task 0 no longer expects HEAD == original root base;
- no future implementation authorization is inferred.

Do not claim complete coverage unless this check actually passes.

## 10. AUTHORIZED WRITES THIS TURN

Modify exactly the two existing documentation files:

1. `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`
2. `docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`

Nothing else.

No owner-approval mirror in this correction turn.

## 11. VERIFICATION

Before commit:

- parse/inspect every Python code block;
- verify current code names/signatures;
- verify new test skeletons are internally coherent;
- if useful, extract only the planned test skeletons to `/tmp` for syntax/RED-shape validation;
- do not write test files into the repository;
- `git diff --check`;
- changed-path audit must show only the two docs.

Then:

- commit docs only;
- non-force push Root-G branch;
- fetch/re-read remote docs;
- report exact new commit and blob SHAs.

Do not run product implementation.

## 12. REQUIRED TERMINAL OUTPUT

Return:

`STATUS=ROOT_G_SPEC_PLAN_V2_READY_FOR_OWNER_REVIEW`

and include:

- CURRENT_MAIN_SHA
- START_ROOT_G_SHA
- FINAL_REMOTE_ROOT_G_SHA
- CURRENT_ADMIN_SHA
- SPEC_PATH / SPEC_BLOB_SHA
- PLAN_PATH / PLAN_BLOB_SHA
- CORRECTION_A_TASK0_START_SHA=FIXED
- CORRECTION_B_PRODUCT_PATH_REFERENCE=FIXED
- CORRECTION_C_D_PROV_1_C_RED_TESTS=FIXED
- CORRECTION_D_DUPLICATE_MULTIPLICITY_TEST=FIXED
- CORRECTION_E_REVISION_ADVERSARIAL_TESTS=FIXED
- CORRECTION_F_EXACT_LOADED_LINEAGE=FIXED
- PLAN_SELF_REVIEW_COVERAGE
- CODE_BLOCK_PARSE_CHECK
- CHANGED_PATHS
- REMOTE_DURABILITY_VERIFIED=YES/NO
- DESIGN_CORE_CHANGED=NO
- IMPLEMENTATION_AUTHORIZED=false
- PRODUCT_OR_TEST_PATHS_MUTATED=NO
- MAIN_MUTATED=NO
- FORCE_PUSH_USED=NO
- GATE_PROMOTION=NONE
- OPEN_PROBLEMS
- NEXT_SAFE_ACTION

Expected next safe action if all corrections pass:

- owner/coordinator performs final plan review;
- only after that, a separate explicit owner implementation authorization may name the exact corrected Root-G start SHA and approved spec/plan blob SHAs.

STOP.