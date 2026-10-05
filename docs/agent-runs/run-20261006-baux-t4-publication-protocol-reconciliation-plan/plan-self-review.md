# B-AUX T4 Publication Protocol Reconciliation Plan — Self-Review

**Date:** 2026-10-06  
**Plan:** `docs/superpowers/plans/2026-10-06-baux-manifest-v2-t4-publication-protocol-reconciliation-plan.md`  
**Spec:** `docs/superpowers/specs/2026-10-06-baux-manifest-v2-t4-publication-protocol-reconciliation-design.md`  
**Status:** READY_FOR_OWNER_REVIEW

## 1. Spec coverage

PASS.

The plan maps every load-bearing requirement from the approved reconciliation spec:

- exact F3 execution base;
- failed T4 candidates diagnostic-only;
- private verification before visibility;
- atomic no-replace rename as commit point;
- no post-commit rollback requirement;
- explicit post-commit diagnostic failure semantics;
- preserved historical oracle plus superseding oracle;
- unchanged four-path T4 write domain;
- CLI digest outputs;
- T5 locked behind new exact-reviewed/exact-verified F4R;
- no product/Gate/provider/protected-media/Atlas/main action during reconciliation.

## 2. Step scan

PASS.

Four bounded tasks:

1. authority freeze;
2. test-oracle/state-machine amendment;
3. task-DAG + T4R execution packet;
4. reconciliation receipt + B-AUX resume handoff.

Every step has a checkable artifact or validation result.

## 3. Interface consistency

PASS.

Task 1 produces exact authority refs consumed by Tasks 2–4.
Task 2 produces the publication state machine/test oracle consumed by Task 3.
Task 3 produces T4R/F4R execution authority consumed by Task 4.
Task 4 emits the final reviewed handoff.

Naming is consistent:
- reconciled node: `T4R`
- candidate freeze: `F4R`
- future task ID: `B-AUX-MANIFEST-V2-T4R`

## 4. Review Focus coverage

PASS.

The plan explicitly validates:

- historical candidate laundering;
- commit-point ambiguity;
- race safety;
- visibility-versus-admission separation;
- write-domain expansion.

## 5. Proportion

PASS.

The plan is authority/control-plane only.
It does not embed product implementation bodies or create a fourth repair generation.
Future product implementation remains a separate execution stage after this reconciliation package is approved and finalized.

## Six-Cycle refinement disposition

### Cycle 1 — Root cause
PASS: architecture/contract contradiction is amended rather than patched locally.

### Cycle 2 — Historical preservation
PASS: old design/plan/oracle stay immutable; amendment is additive.

### Cycle 3 — Base discipline
PASS: exact F3 is the sole future base.

### Cycle 4 — Commit semantics
PASS: all fallible content verification is pre-commit.

### Cycle 5 — Downstream lock
PASS: T5 remains locked behind F4R review + exact verification.

### Cycle 6 — Scope
PASS: docs/authority package only.

## Correction made during self-review

Removed an unnecessary mention of the invalid path `scripts/verify-protected-model_release.py`.
The plan now names only the exact correct four-path future write domain.

## Recommendation

Approve this plan for execution as a docs/control-plane reconciliation package.

Execution should produce the T4R authority packet and B-AUX resume handoff, but should not yet implement T4R product code.
