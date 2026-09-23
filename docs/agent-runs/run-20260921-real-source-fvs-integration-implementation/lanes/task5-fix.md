# Task 5 fix lane

- Run/lane: `run-20260921-real-source-fvs-integration-implementation/task5-fix`
- Base SHA: `8c2055f5636a7220cc74b0d7e02581fea7194a82`
- Scope: diagnose and correct the focused REAL-plan failures in the Task 5
  unit/adversarial tests.

## Diagnosis

The focused suite initially reported six failures (7 passed):

1. Canonical plan readback reconstructed `EditPlanRevision` directly. Gate-3's
   plan module retains a direct import of its binding predicate, so the
   synthetic injected predicate used during construction was no longer visible
   during load. The valid synthetic seam record was therefore rejected as if it
   lacked FR-01 byte-bound evidence.
2. The mismatched-bundle test created two byte-for-byte identical bundles (the
   helper fixed `bundle_id`, `run_id`, and creation time), so both sealed
   objects legitimately had the same record identity. The test could not
   represent a mismatch.
3. The decision-substitution adversarial test mutated a payload without
   recomputing the sealed record digest, so `HumanDecisionArtifact.from_record`
   correctly rejected the record before plan construction. The test's original
   expectation incorrectly required a later plan-level rejection and would have
   encouraged weakening the envelope digest check.

## Changes

- Added `_construct_real_plan`, a single construction helper used by both build
  and canonical load. It temporarily mirrors the refinement-module predicate
  into Gate-3's direct-import compatibility seam and restores it in `finally`.
  In production both references are the same predicate; under the explicitly
  injected synthetic test seam, build and readback now use the same authority
  boundary.
- Corrected the mismatched-bundle test to use a distinct `bundle_id` while
  retaining the otherwise identical fixture dependencies.
- Corrected the substitution test to assert the expected fail-closed
  `record digest mismatch` at `HumanDecisionArtifact.from_record`.

## Verification

Using the repository's pinned Python runtime:

- `git diff --check` — PASS
- `pytest tests/vip_fvs/unit/test_real_plan.py tests/vip_fvs/adversarial/test_real_plan_authority.py -q` — **13 passed**
- `pytest tests/vip_fvs -q` — **166 passed**

No real media, provider, model, network, or dependency-install operation was
performed. The lane remains synthetic/injected-fixture only.

## Disposition

Candidate implementation and test corrections are ready for parent review and
integration. Commit contains only `src/vip_fvs/real_plan.py`, the focused
adversarial test correction, and this memo.
