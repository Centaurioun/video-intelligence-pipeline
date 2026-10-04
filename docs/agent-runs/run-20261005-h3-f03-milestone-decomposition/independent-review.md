# H3-F03 Split Plan Review

**Review subject:** `docs/superpowers/plans/2026-10-05-h3-f03-split-implementation-plan.md` and the associated map, API contract, and shard DAG.
**Review mode:** Main-agent planning self-review; no separate reviewer lane was dispatched in this planning-only task.
**Disposition:** `PLAN_READY_WITH_ENTRY_GATE_AND_EXECUTION_REVIEW_REQUIRED`.

## Review findings

1. **F02 readiness is not implied by prebuild status.** The authoritative audit at `f559a401c5967f9b69fc3e5c1f5f1855501ba447` records no F02 `BUILD_GREEN` head/receipt and says C04/E05 were unbound in its referenced F02 prebuild artifact. The plan therefore blocks every implementation milestone until F02's exact current receipt and dependencies are reconciled. No F03 work is represented as authorized to run now.
2. **The monolith risk is split at code and ownership boundaries.** M1 owns decision/schema/tests, M2 owns verifier/tests, and M3 owns CLI plus end-to-end integration tests. Exclusive path sets prevent concurrent writers from touching the same source/test files.
3. **The inter-milestone contract is explicit.** M1's exact enums, frozen dataclasses, function signature, result shape, and digest semantics are recorded in `api-contract.md`. M2 and M3 consume its digest; changes invalidate descendants. M3 fixture preparation is the only planned overlap with M2 and is read-only against product/test paths. M3 CLI/integration execution waits for M2 API freeze.
4. **The audit's adversarial oracles remain assigned.** The verifier shard includes all 15 mutation rows from the prebuild matrix, including evidence class, output flags, `NOT_OBSERVED`, mechanism eligibility/adoption, and historical Attempt-4 contamination.
5. **One execution detail requires confirmation against the reconciled F02 API.** The proposed `MetricObservation` and `MetricBound` fields are a new consumer contract, not a claim that current F02 already exports these exact Python types. The M1 entry gate must map these fields to F02's accepted frozen representation and record any adapter/contract delta before implementation.
6. **No code-level independent review was performed.** This artifact does not claim an independent peer ACCEPT. During future F03 execution, queue the required candidate-bound feature-level review on VERIFY after `BUILD_GREEN`, without blocking unrelated BUILD.

## Preserved invariants checked

- BR-1..BR-9 values and precedence match the prebuild matrix.
- `NOT_OBSERVED` remains status-only and cannot satisfy BR-1.
- Every mechanism row uses `adoption: false`; BR-8 grants no execution/adoption authority.
- No request or CLI surface chooses infrastructure.
- Attempt-4 remains historical and is only used as a rejection fixture/oracle.
- Output flags remain `generated_synthetic`, `production_eligible=false`, `gate_promotion=false`, `mechanism_adopted=false`.
- Planning did not modify product source, schemas, or tests.

## Review boundary

This is a planning quality check against the user's requested split and the cited prebuild audit. It does not satisfy F02, establish a current F03 workload result, authorize implementation before the entry gate, certify the future candidate, or promote a Gate.
