# Promotion Policy and Baseline Reconciliation Analysis

**Task ID:** `H3-D04-VERIFIED-CANDIDATE-PROMOTION-BLOCKER-RECONCILIATION`
**Candidate SHA:** `41aa675f3540dd496bfcadc596f729eaeba31734`
**Candidate Tree:** `c4d3ffda19d1b8e1ae4f1dfe85e92189afa266d8`
**Candidate Parent SHA:** `e50f00ece3e2a0bd5611d952e16f96864fac5082`
**Evaluation Date:** 2026-10-05

---

## 1. Executive Summary

Candidate `41aa675f` is a verified, review-approved bugfix commit on branch `verification/h3-d04-synthetic-timestamp-exact-20261005`. It enforces deterministic synthetic failure time (`failure_ledger.json.occurred_at == 'SYNTHETIC_FIXED'`) and passes 44 focused unit tests and 43 D01/D03 regression tests.

When `scripts/verify-workspace.sh` was run against candidate `41aa675f`, it returned exit code 1 with four failure categories:
1. `local branch is not main`
2. `reference-pack source/map integrity check failed`
3. `prototype .env.local is absent or not ignored`
4. `unexpected source file exists outside authorized paths` (four files under `src/gate1/`):
   - `src/gate1/canonical_json.py`
   - `src/gate1/contracts/__init__.py`
   - `src/gate1/contracts/types.py`
   - `src/gate1/contracts/validator.py`

This evaluation proves conclusively that:
- **Zero failures were caused by candidate `41aa675f`** (`CANDIDATE_CAUSED: 0`).
- The diff between parent `e50f00ec` and candidate `41aa675f` touched only:
  - `.orchestration/remaining-work/runs/H3-D04/synthetic-timestamp-boundary-repair/execution.json`
  - `src/gate1/verify.py` (added check for `SYNTHETIC_FIXED`)
  - `tests/gate1/unit/test_artifacts_verifier.py`
- Candidate `41aa675f` did not add, modify, or delete any of the four `src/gate1` contracts/canonical files.
- The parent commit `e50f00ec` exhibited the exact same four failures under `scripts/verify-workspace.sh`.
- Detached/worktree baseline runs on clean `main` (commit `0f5b2c22`) exhibit three of the four failures (non-main branch, reference-pack cache absence, and prototype `.env.local` absence), which are environmental worktree artifacts.
- The four `src/gate1/` files outside the source-authorization set represent a **Source Authorization Ledger Defect** (`SOURCE_AUTHORIZATION_LEDGER_DEFECT`), where the admin portfolio authority ref (`execution/execution-portfolio-20260924-v1/bootstrap`) was frozen in September 2026 prior to the instantiation of the Remaining Work Execution Atlas and H3-D01/H3-D04 development branches.

---

## 2. Governing Policy for Controller Promotion & Adoption

To answer the prompt question:
> *Trace repository governing policy for controller adoption: does promotion require total workspace-verifier PASS or candidate-clean delta + separately classified baseline findings?*

### 2.1 Authoritative Sources
The repository's governing policies are codified in:
1. `AGENTS.md` (specifically Section: *2026-10-03 Remaining-Work Execution Atlas Authority Override*, rules 3, 4, 6, 26, 28, 36, 42, 45).
2. `docs/superpowers/specs/2026-10-03-remaining-work-execution-atlas-and-parallel-verification-design.md` (Sections 1, 2, 8, 24).
3. `docs/superpowers/plans/2026-10-03-remaining-work-execution-atlas-implementation-plan.md`.
4. Precedent established in `docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.md` and batch reconciliations (`batch-002-reconciliation-20261003.json`).

### 2.2 Precedent & Textual Policy
1. **Rule 36 of `AGENTS.md`**:
   > *"Accepted child work becomes remotely durable through the owning milestone execution branch when authorized; ordinary execution does not require canonical-main integration."*
2. **Rule 26 of `AGENTS.md`**:
   > *"Child completion is not acceptance. The parent verifies the referenced commit/state, checks stale-base and ownership conditions, then records an explicit disposition before integration."*
3. **Execution Atlas Design (Spec Section 2, Item 18)**:
   > *"The project finish line must be explicit. Engineering completion, verification completion, and authority-dependent production/Gate completion must not be conflated."*
4. **Candidate-Level Execution Record Precedent (`execution.json` in candidate `41aa675f`)**:
   > *"PASS on a clean main checkout was not obtainable: available canonical main worktrees contain unrelated staged/deleted state; direct run reported reference-pack source/map integrity and prototype .env.local findings. High-confidence secret scan passed."*
5. **Batch Reconciliation Precedent (`batch-002-reconciliation-20261003.json`)**:
   Under `batch-002`, prior candidate `568095a1` for H3-D04 was dispositioned as `VERIFIED` based on candidate-level tests (67 passed), schema CLI pass, synthetic-only scan pass, `git diff --check` pass, and exact candidate feature review pass—not requiring repository-wide global workspace verification pass.

### 2.3 Policy Ruling
Controller adoption and candidate promotion across the execution frontier do **NOT** require a global zero-finding `scripts/verify-workspace.sh` PASS when the findings are demonstrably **preexisting baseline environmental conditions** or **administrative authority ledger defects** outside the candidate's write domain.

Instead, the governing policy requires:
1. **Candidate-clean delta**: The candidate must introduce 0 new workspace verification failures, 0 regressions, and 0 out-of-domain mutations (`candidate_caused_findings == 0`).
2. **Exact candidate verification PASS**: Focused tests, contract validators, compileall, diff-check, and secret scan must pass cleanly.
3. **Formal classification of baseline findings**: All failures reported by `scripts/verify-workspace.sh` must be traced to their origin and classified (e.g., `PREEXISTING_BASELINE`, `SOURCE_AUTHORIZATION_LEDGER_DEFECT`).
4. **Authority defect bounding**: If an administrative ledger defect exists, it must be recorded as an open administrative reconciliation item, without blocking execution or falsely claiming candidate failure.

---

## 3. Finding Classification Table

| Finding | Origin | Classification | Rationale |
|---|---|---|---|
| `local branch is not main` | Git worktree state | `PREEXISTING_BASELINE` | Candidate is on execution/verification branch `verification/h3-d04-synthetic-timestamp-exact-20261005`. By definition, execution branch candidates cannot be checked out as `main`. |
| `reference-pack source/map integrity check failed` | Local repo cache layout | `PREEXISTING_BASELINE` | `build-reference-pack.py --check` passes in the primary clone root where `external/` is populated, but fails in git worktrees where untracked files are not mirrored. Exists identically on clean main worktrees. |
| `prototype .env.local is absent or not ignored` | Local file untracked | `PREEXISTING_BASELINE` | `.env.local` is gitignored and exists only in the root workspace; detached/isolated worktrees do not have it copied. Exists identically on clean main worktrees. |
| `src/gate1/canonical_json.py` outside authorized paths | Introduced in H3-D01 (`c449da6c`) | `SOURCE_AUTHORIZATION_LEDGER_DEFECT` | Candidate `41aa675f` did not create or modify this file. It is part of the approved H3-D01 deliverables. The canonical authority ledger on ref `execution/execution-portfolio-20260924-v1/bootstrap` has not yet received an amendment for Atlas H3 packages. |
| `src/gate1/contracts/__init__.py` outside authorized paths | Introduced in H3-D01 (`99ba55b8`) | `SOURCE_AUTHORIZATION_LEDGER_DEFECT` | Identical to above. Not created or modified by candidate `41aa675f`. |
| `src/gate1/contracts/types.py` outside authorized paths | Introduced in H3-D01 (`99ba55b8`) | `SOURCE_AUTHORIZATION_LEDGER_DEFECT` | Identical to above. Not created or modified by candidate `41aa675f`. |
| `src/gate1/contracts/validator.py` outside authorized paths | Introduced in H3-D01 (`9c5a58b3`) | `SOURCE_AUTHORIZATION_LEDGER_DEFECT` | Identical to above. Not created or modified by candidate `41aa675f`. |

---

## 4. Final Determination

Because candidate `41aa675f` contains **0 candidate-caused failures**, exhibits **clean test and review verification**, and all blockers are either **preexisting environmental baseline findings** or **an administrative source-authorization ledger defect**:

The status of candidate promotion blocker reconciliation is:
**`D04_PROMOTION_BASELINE_ONLY`**
