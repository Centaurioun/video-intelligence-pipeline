# Root G Spec/Plan Owner-Review Adjudication — Continuation Coordinator

**Date:** 2026-09-25  
**Reviewed Root-G remote head:** `743d1415c7de80c8a3e9ceff980a31f2b17a4acc`  
**Disposition:** documentation review only; implementation remains unauthorized

```
STATUS=ROOT_G_SPEC_PLAN_NEEDS_BOUNDED_CORRECTION
ARCHITECTURE_CLASSIFICATION=BOUNDED

ROOT_G_DESIGN_CORE=ACCEPTED
ROOT_G_SPEC=MINOR_CORRECTION_REQUIRED
ROOT_G_IMPLEMENTATION_PLAN=CORRECTION_REQUIRED

PLAN_OWNER_APPROVAL=NO
IMPLEMENTATION_AUTHORIZED=false
```

## 1. Fresh repository verification

Independently verified after receiving the Root-G terminal report:

- canonical `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G remote `=743d1415c7de80c8a3e9ceff980a31f2b17a4acc`;
- bootstrap/admin `=fc21dc587321ba73b82b3cfe3644ce4fcc7c68fe`;
- frozen Root D `=332bce40bae94a636d32e02f82b8467d8ae41645`.

The Root-G commit has parent `d3b477db...` and adds exactly two documentation files:

- `docs/superpowers/specs/2026-09-25-root-g-real-source-temporal-revision-closure-design.md`
- `docs/superpowers/plans/2026-09-25-root-g-real-source-temporal-revision-closure-implementation-plan.md`

No product or test file changed in that commit.

Verified document blobs:

- spec `e231d71585b4951d2c382b2ff1a99fdaf01e1c56`;
- plan `9be4fc647654b87dd6a168c2a1ff5c3bc880ba1f`.

The five-path Root-G admin amendment remains remotely durable at bootstrap/admin `fc21dc58...`.

## 2. Accepted design/spec core

The following are accepted and must not be reopened without new higher evidence:

1. exact locator/probe rational timebase equivalence before locator PTS interpretation;
2. frame-presentation-only exact endpoint authority;
3. packet PTS corroborative only;
4. top-level `pts_ticks` never exact REAL endpoint authority;
5. ordered frame alias fallback `best_effort_timestamp -> pts -> pkt_pts`;
6. malformed earlier alias does not mask a valid later alias;
7. no nominal-FPS / seconds×FPS inference;
8. authoritative Gate-3 measured timebase checked before ReviewBundle publication;
9. no second container parser;
10. exact new-decision revision binding;
11. revision N>1 requires immediate same-plan N-1 predecessor;
12. N>1 routes through existing `gate3.plan.new_revision`;
13. `prior_revision: EditPlanRevision | None` is the only new public input;
14. load `-> .plan ->` next revision is valid;
15. CLI remains unchanged and fails closed for unsupported N>1 requests;
16. exact five-test-path scope;
17. no Gate-3/human-decision/schema/Root-D product mutation;
18. no implementation authority is created by spec or plan.

## 3. G-P3-1 — Task 0 has a stale/impossible HEAD predicate

The committed plan says Task 0 must confirm Root-G HEAD equals the original root base:

`d3b477db97541d7cd2775e7c42381eb4875de519`.

That became false as soon as the authorized documentation-only spec/plan commit was pushed. Current Root-G HEAD is legitimately:

`743d1415c7de80c8a3e9ceff980a31f2b17a4acc`.

Therefore a correct future implementation run would stop before TDD for the wrong reason.

### Required correction

Distinguish:

- immutable `ROOT_BASE_SHA=d3b477...`;
- later owner-reviewed documentation head;
- exact implementation start SHA supplied by the later explicit implementation-authorization prompt.

Task 0 must require:

1. HEAD equals the exact `AUTHORIZED_IMPLEMENTATION_START_SHA` named by the future owner implementation authorization;
2. `d3b477...` is an ancestor of that start SHA;
3. approved spec/plan blobs at that SHA equal the owner-reviewed blobs named by that future authorization;
4. product target blobs still equal:
   - `real_source_service.py=7840268a5cd7775aeb7c64d09cbdd9a1cfe66058`;
   - `real_plan.py=02a5798d97b4133f82b69183137fd052f9717bc6`;
5. worktree is clean.

Do not require HEAD to equal the original base after documentation commits exist.

## 4. G-P3-2 — spec/product-path cross-reference is mechanically wrong

Spec §1.3 says product code is unauthorized except “exactly the two paths in §9.1”.

But §9.1 is the **five test-path set**, not the two product paths.

The plan then says:

> Writable paths are exactly five (spec §9.1), plus the two product paths (spec §1.3).

Spec §1.3 does not actually enumerate those product paths.

### Required correction

Spec §1.3 must explicitly name the only contemplated product surfaces:

- `src/vip_fvs/real_source_service.py`
- `src/vip_fvs/real_plan.py`

and state that they are still non-writable until separate explicit implementation authorization.

Plan Global Constraints must cite these exact paths directly rather than rely on the broken cross-reference.

## 5. G-P3-3 — D-PROV-1.C has implementation steps but no RED test

The frozen spec requires:

- missing/invalid authoritative measured `time_base` -> fail closed;
- measured refinement/probe tuple mismatch -> fail closed;
- refusal occurs before ReviewBundle publication;
- successful publication uses the authoritative measured timebase.

Task 2 plans the production change, but Task 1's test skeleton exercises only locator/frame/packet endpoint selection. It has no RED test for the pre-publication authoritative-refinement/probe timebase gate.

That violates the plan's own self-review statement that every spec §3 predicate maps to Task 1 tests.

### Required correction

Add explicit RED tests in the authorized new temporal test file for at least:

1. authoritative refinement missing `time_base` -> `AUTHORITATIVE_REFINEMENT_TIMEBASE_NOT_MEASURED`;
2. invalid measured timebase -> same refusal class;
3. authoritative measured tuple differs from probe tuple -> `AUTHORITATIVE_REFINEMENT_TIMEBASE_MISMATCH`;
4. on either refusal, `review-bundle.json` is not published;
5. matching measured/probe tuple proceeds and bundle/refinement summary carry the authoritative measured tuple.

Use generated/synthetic fixtures only; no protected media and no second parser.

## 6. G-P3-4 — duplicate-frame multiplicity is normative but not actually pinned by the test

The spec says duplicate presentation ticks are preserved as evidence.

The current Task-1 test:

`test_duplicate_presentation_ticks_do_not_change_endpoint_selection`

only proves the selected interval remains `40 -> 80`. A set-collapsing implementation would also pass it, so it does not test the preservation requirement.

### Required correction

The plan must expose/test the module-internal frame-presentation projection sufficiently to assert that input frame ticks:

`(40, 40, 80)`

produce authoritative projection:

`(40, 40, 80)`

before interval-coordinate selection.

The helper name is an implementation-plan detail, not a spec-level public interface.

## 7. G-P3-5 — two spec-required revision adversarial tests are absent

Spec §9.4 requires:

- prior scope mismatch refuses;
- hand-forged incoherent lineage record refuses.

The Task-4 skeleton contains neither test.

Task 5 contains implementation guards, but TDD requires RED coverage before production change.

### Required correction

Add explicit RED tests to `tests/vip_fvs/unit/test_real_plan_revision_binding.py` for:

1. valid `EditPlanRevision` predecessor with incompatible `plan_scope` -> `PRIOR_REVISION_MUST_HAVE_COMPATIBLE_PLAN_SCOPE`;
2. sealed lineage record with incoherent lineage -> `REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

Use existing read-only Gate-3/fixture helpers as needed; do not edit other tests.

## 8. G-P3-6 — load-lineage coherence is weaker than construction semantics

Spec §4.2 states N>1 construction through `new_revision` yields:

`derived_from_refs == [P.digest]`.

But spec §6.3 / Task 5 only require that `supersedes` is *present somewhere* in `derived_from_refs`.

That would accept a hand-forged REAL plan record such as:

`derived_from_refs=[supersedes, unrelated_digest]`

even though Root-G construction can never produce it.

### Required correction

For this REAL-plan envelope, freeze loaded N>1 lineage coherence to:

- `supersedes` is a valid lowercase hex digest;
- `derived_from_refs == [supersedes]` exactly.

Revision 1 still requires no supersedes and an empty derived list.

Update both spec and plan, and make the forged-lineage RED test cover at least an extra unrelated derived ref and a missing supersedes-derived link.

This is a consistency clarification of the already-approved `new_revision` semantics, not a new capability.

## 9. Methodology observation

The plan is detailed and substantially follows the requested writing-plans spirit, but its self-review currently claims complete spec-to-test coverage when the gaps above remain. The correction must re-run that self-review honestly.

No architectural restart, new portfolio, new test allocation, or product change is required.

## 10. Final disposition

```
ROOT_G_REMOTE_DOCS_ONLY_COMMIT=VERIFIED
ROOT_G_DESIGN_CORE=ACCEPTED
ROOT_G_ADMIN_FIVE_PATH_SCOPE=VERIFIED_DURABLE

BLOCKER_1=STALE_TASK0_HEAD_EXPECTATION
BLOCKER_2=SPEC_PRODUCT_PATH_CROSS_REFERENCE
BLOCKER_3=MISSING_D_PROV_1_C_RED_TESTS
BLOCKER_4=DUPLICATE_MULTIPLICITY_NOT_TESTED
BLOCKER_5=MISSING_SCOPE_MISMATCH_AND_FORGED_LINEAGE_RED_TESTS
BLOCKER_6=LOAD_LINEAGE_COHERENCE_WEAKER_THAN_NEW_REVISION_CONSTRUCTION

PLAN_OWNER_APPROVAL=NO
IMPLEMENTATION_AUTHORIZED=false

NEXT_ACTION=CORRECT_THE_EXISTING_SPEC_AND_PLAN_IN_THE_SAME_ROOT_G_SESSION
```
