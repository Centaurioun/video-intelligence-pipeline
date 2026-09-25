# Root G Spec/Plan V2 Final Owner-Review Adjudication

**Date:** 2026-09-25  
**Reviewed Root-G head:** `71d4027bc32a6afdc039ead1247240ba6ea16626`  
**Spec blob:** `899a40a5fbf4d8195e883bf9b686fab596e80d4e`  
**Plan blob:** `2eed35a17b40f01bad071583c9ea8dcb26b8c883`

```
STATUS=ROOT_G_PLAN_V2_NEEDS_ONE_FINAL_BOUNDED_CORRECTION
DESIGN_CORE=ACCEPTED
SPEC=ACCEPTED
PLAN_OWNER_APPROVAL=NO
IMPLEMENTATION_AUTHORIZED=false
```

## 1. Fresh verification

Independently verified:

- `main=d3b477db97541d7cd2775e7c42381eb4875de519`;
- Root G `=71d4027bc32a6afdc039ead1247240ba6ea16626`;
- admin `=41b5db6e677787ec88e0355dd70ea8fff10177db`;
- Root-G correction commit parent is `743d1415...`;
- correction commit modifies exactly the approved spec and plan docs;
- product/test files remain unchanged;
- target product blobs remain frozen.

The previous six review findings are substantively closed.

## 2. Accepted corrections

Accepted without reopening:

1. Task-0 three-anchor start-SHA model;
2. exact two product-path declaration;
3. D-PROV-1.C missing/invalid/mismatch refusal tests;
4. observable duplicate-presentation multiplicity;
5. incompatible-prior-scope and forged-lineage tests;
6. exact `derived_from_refs == [supersedes]` load invariant.

## 3. G-P4-1 — raw lineage must be validated before EditPlanRevision construction

The plan currently instructs:

1. read `supersedes` / `derived_from_refs`;
2. pass them into `_construct_real_plan`;
3. then perform Root-G lineage-coherence checks.

That order cannot guarantee the frozen Root-G refusal taxonomy.

`gate3.plan.EditPlanRevision.__post_init__` already rejects malformed `supersedes` values. Therefore a sealed record carrying, for example, a non-lowercase-hex or otherwise malformed `supersedes` can fail inside Gate-3 construction with:

`supersedes must name a prior revision digest`

before Root G can emit the intended:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

### Required correction

In `load_real_plan`, after envelope/canonical/record-digest checks and after obtaining raw `pr = record["plan"]`, but **before** calling `_construct_real_plan`:

1. read raw `plan_revision`, `supersedes`, and `derived_from_refs`;
2. validate the Root-G raw lineage invariant:
   - revision 1 -> supersedes absent/None and derived exactly `[]`;
   - revision >1 -> supersedes is lowercase-hex and derived exactly `[supersedes]`;
3. any failure -> `REAL_PLAN_LINEAGE_READBACK_MISMATCH`;
4. only then construct the `EditPlanRevision`;
5. then retain `plan.to_record() == record["plan"]`;
6. then retain `plan_digest == plan.digest`.

This preserves Gate-3 validation while ensuring malformed sealed lineage is classified at the Root-G readback boundary before constructor-side generic errors can mask it.

## 4. G-P4-2 — add RED coverage for malformed/missing supersedes

The current forged-lineage tests mutate only `derived_from_refs`.

Add at least one parameterized/raw forged-lineage RED test covering:

- revision >1 with `supersedes` absent;
- revision >1 with malformed/non-lowercase-hex `supersedes`.

Expected in both:

`REAL_PLAN_LINEAGE_READBACK_MISMATCH`.

Do not recompute `plan_digest`; recompute only the outer `record_digest` needed to reach raw lineage validation. This proves that raw-lineage validation precedes the plan-digest check and Gate-3 constructor.

## 5. G-P4-3 — new prior_revision runtime type guard lacks a RED test

Task 5 adds a new behavior:

`prior_revision is not None and not EditPlanRevision -> PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION`.

Task 4 currently has no test for it.

Add a RED test, preferably on revision 2:

```
build_real_edit_plan(..., plan_revision=2, prior_revision=object())
```

Expected:

`PRIOR_REVISION_MUST_BE_AN_EDIT_PLAN_REVISION`.

This is a new public-input validation path and should be pinned before GREEN.

## 6. G-P4-4 — measured positive case is a guard, not a RED case

The test:

`test_matching_measured_timebase_is_published_as_authority`

does not fail against the current implementation when measured and probe tuples are equal, because the current code publishes the probe tuple with the same value.

Keep the test; it is useful as a positive publication guard.

But correct the plan/self-review language:

- classify it as a **positive guard**, not RED;
- the actual D-PROV-1.C RED evidence is missing/invalid/mismatch + no-publication;
- code review verifies that GREEN assigns the published `tb` from the authoritative measured record after equality is proven.

No spec change is required for this clarification.

## 7. Final disposition

```
PREVIOUS_SIX_BLOCKERS=CLOSED

BLOCKER_1=RAW_LINEAGE_VALIDATION_ORDER_BEFORE_GATE3_CONSTRUCTION
BLOCKER_2=MALFORMED_OR_MISSING_SUPERSEDES_RED_COVERAGE
BLOCKER_3=INVALID_PRIOR_REVISION_TYPE_RED_COVERAGE
HONESTY_FIX=MATCHING_MEASURED_TIMEBASE_IS_GUARD_NOT_RED

SPEC_CHANGE_REQUIRED=NO
PLAN_CHANGE_REQUIRED=YES
PRODUCT_OR_TEST_CHANGE_AUTHORIZED=NO
IMPLEMENTATION_AUTHORIZED=false

NEXT_ACTION=ONE_FINAL_PLAN_ONLY_DOCUMENTATION_CORRECTION
```

No architecture restart, admin action, portfolio change, additional path allocation, or spec rewrite is required.
