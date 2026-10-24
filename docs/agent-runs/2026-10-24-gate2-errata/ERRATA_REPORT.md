# Gate 2 Final-Review Errata — Documentation-Only Correction Report

GOAL_ID: `VIP-CLOSURE-20261024-GATE2-ERRATA`
INSTANCE_NAME: `VIP-FINAL-Gate2-Errata`
Role: DeepSeek Root Orchestrator (DeepSeek v4.1 Flash, LOW reasoning)
Branch: `documentation/deepseek-pr-closure-20261024-gate2-errata`
Base candidate (PR #137 head): `af617c2c7679deca67b1a26b3bc549ef7585458b`
Review head consumed: `7a07289a618aac4cf8e40450b7d65ae53f223da8`
Canonical main at run start: `17edacbe64983ae284f09a8386377200bf538ec3`
Date: 2026-10-24

This report records a **documentation-only errata** applied to the Gate 2
convergence candidate in response to the independent Gate 2 final review
(`docs/agent-runs/2026-10-24-gate2-final-review/FINAL_REPORT.md`). It is not a
Gate 2 promotion, a production-readiness claim, or an Owner acceptance record.

## 1. Authorization and scope

Authorized scope (from the Goal instruction):

* correct the §7 combined-suite count in
  `docs/agent-runs/2026-10-24-deepseek-pr-convergence/GATE2_CONVERGENCE_REPORT.md`
  (candidate Gate 0 + Gate 2 = 1292 passed; pristine base Gate 0 + Gate 2 = 576
  passed) and remove the incorrect "1281 passed on both" claim;
* address the documented R-1, R-2, R-3, R-4, R-5, R-6, R-10, R-11, R-12, R-14
  report/limitation wording (R-7/R-8/R-9/R-13 are disclosed in the same
  register for completeness);
* preserve D2 exclusion, the forward-only/non-canonical D2 Owner acceptance
  status, the Owner-reserved declared-`MEASURED`/observed-`NOT_OBSERVED` policy,
  the false safety flags, and the absence of Gate 2 promotion.

Out of scope and not performed: product code, tests, schemas, evidence bytes,
shared Root-H security files (`scripts/verify-workspace.sh`,
`tests/scripts/test_verify_workspace_source_authorization.py`), and any merge of
`main`.

## 2. Writer-ownership check and successor publication decision

PR #137's head branch `implementation/deepseek-pr-closure-20261024-gate2`
declares its owning Goal inside its own generated documents:
`ROOT_H_INTERFACE_REQUIREMENTS.md` header states
`GOAL_ID: VIP-IMPL-20261024-D` / `Branch: implementation/deepseek-pr-closure-20261024-gate2`.
That is a different Goal from `VIP-CLOSURE-20261024-GATE2-ERRATA`, and no
reassignment record exists in `.orchestration/` or the PR metadata. The
condition "the branch is exclusively and currently assigned to this Goal" is
therefore **not met**.

Consequence: no commit was appended to PR #137's branch. This errata is
published as a **separately reviewable successor branch stacked on
`af617c2c7`**, with the PR base set to
`implementation/deepseek-pr-closure-20261024-gate2`. The successor diff is
documentation-only (two files amended, four new errata records), so PR #137
remains unmodified and the Owner can sequence acceptance without a redundant
candidate PR. No `main` merge was performed.

## 3. Corrections performed

All corrections are in `docs/`:

1. `docs/agent-runs/2026-10-24-deepseek-pr-convergence/GATE2_CONVERGENCE_REPORT.md`
   * header errata banner (authorization, scope, non-promotion restated);
   * §3 — D2 wording corrected: the forward-only Owner limited acceptance
     (`f50c4b05e77ca8b30b931949d6760cb1e6d2c966`, `FORWARD_ONLY_OWNER_DECISION` /
     `OWNER_APPROVED_D2_AB_WITH_LIMITS`) is recorded while D2 remains
     not adopted / excluded; §3 fail-closed-hardening claim narrowed (R-6: a
     complete 101-repetition within-bound run is reclassified `BR-1` → `BR-3`);
   * §5 — rebuild is HEAD-coupled; committed bundle identity fields are
     reproducible only with the candidate tree checked out while
     `git rev-parse HEAD` is `17edacbe6` (R-5);
   * §6/§7 — test entrypoint wording corrected (`experiments` is needed for
     `persistent_local_index`, not an F02 fixture package; broad suite needs
     `PYTHONPATH=src:scripts:experiments`) (R-12);
   * §7 — combined-suite count corrected to **1292 candidate / 576 pristine
     base** and the non-reproducible 1281 claim removed (R-1); the
     compile-failure bullet is attributed to the inherited environment-level
     Apple-framework-`python3` pycache `PermissionError` (R-11);
   * §10 — accepted-object/fetch prerequisite documented: none of the accepted
     generation commits is an ancestor of `main`, the required objects and
     carrying refs are listed, and the bundle is not self-contained (R-14);
   * new §11 — known limitations and errata register covering R-2/R-3/R-4/R-7/
     R-8/R-9/R-10/R-13/R-14, plus the corrected R-1/R-5/R-6/R-11/R-12 rows,
     with the preservation statement.
2. `docs/agent-runs/2026-10-24-deepseek-pr-convergence/ROOT_H_INTERFACE_REQUIREMENTS.md`
   * header errata banner;
   * §3 — inherited compile-failure attribution made environment-level (R-11);
   * §4 — test-entrypoint wording corrected and the broad canonical
     `PYTHONPATH=src:scripts:experiments` entrypoint recorded (R-12).
3. `docs/agent-runs/2026-10-24-gate2-errata/ERRATA_REPORT.md` (this file),
   `ERRATA_MATRIX.json`, `SIX_CYCLE_REFINEMENT.md`, `VALIDATION_LOG.md`.

No product code, test, schema, evidence-envelope byte, or shared Root-H file
was modified. No Gate 2 promotion is claimed.

## 4. Validation

* `PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/gate0 tests/gate2 -q`
  — candidate `af617c2c7` (read-only worktree): **1292 passed** in 209.35 s,
  exit 0; pristine base `17edacbe6`: **576 passed** in 196.20 s, exit 0. This is
  the primary R-1 correction evidence and matches the review's measured result.
* `PYTHONPATH=src:experiments .venv/bin/python -m pytest tests/gate2 -q` —
  candidate/base Gate-2 subsets 815 / 99 tests; the errata changes no test file.
* `bash scripts/verify-workspace.sh` on the errata worktree — see
  `VALIDATION_LOG.md`; the inherited five-failure set is unchanged and
  `SOURCE-AUTH unauthorized-count=0`.
* `git diff --name-status af617c2c7` — exactly four `docs/` paths (two modified,
  two added); no `src/`, `schemas/`, `tests/`, `.orchestration/`, or `scripts/`
  delta.
* Remote identity read-back after non-force push: exact commit/tree/blob
  identity recorded in the final Goal handoff.

## 5. Preserved decisions (unchanged by this errata)

* **D2** remains excluded from PR #137. The forward-only Owner limited
  acceptance exists (`f50c4b05e…`) but is **not** canonical adoption; PR #122
  remains unmerged.
* The declared-`MEASURED` / observed-`NOT_OBSERVED` admissibility policy
  remains an **Owner-reserved decision** (options A/B1/B2/C/D undecided);
  current behaviour is admit + disclose + `BR-7`, fail-closed.
* Safety flags remain `production_eligible=false`, `gate_promotion=false`,
  `mechanism_adopted=false`.
* No Gate 2 promotion, no `main` merge, no shared Root-H verifier change.

## 6. Owner decisions remaining

1. D2 repair: accept/reject the PR #122 F03-GAP-A/GAP-B repair; the forward-only
   record is not canonical adoption.
2. Declared-`MEASURED`/observed-`NOT_OBSERVED` admissibility (BR-7) policy.
3. Historical evidence disposition (`metrics-001`/PR #122 `metrics-002` kept as
   historical only; `metrics-003` supersedes).
4. Root-H shared-verifier routing for the Gate-2 convergence write domain.
5. Gate 2 promotion (explicitly out of scope here).
6. Acceptance/merge sequencing of this successor branch against PR #137.

## 7. Merge-readiness determination

**DOCUMENTATION-READY; OWNER MERGE DECISION REMAINS.**

The Gate 2 final review verdict `RETAIN_WITH_REPAIR_FOR_OWNER_MERGE` required the
documentation corrections above; they are applied, validated, and restated
without changing executable or evidence content. The successor branch is
docs-only, non-force pushed, and remote-identity verified. Merge readiness is
therefore bounded by Owner decisions (D2 adoption, declared-`MEASURED` policy,
evidence disposition, Root-H routing, promotion), not by any remaining
documentation defect known to this errata.

## 8. Independence, NOT_OBSERVED, and limits

* The two independent read-only verification lanes (`verify-findings-a`,
  `verify-findings-b`) confirmed every addressed finding against code/objects in
  isolated `/tmp` copies; the root re-ran the count measurement itself.
* The errata addresses **wording only**. R-2/R-3/R-4/R-7/R-8/R-9/R-10/R-13 remain
  real limitations of the candidate and are disclosed, not repaired, because a
  repair would change product code/tests/schemas, which this Goal may not do.
* `NOT_OBSERVED`: full remote CI result set for the successor branch was not
  observed at report time; verification is the local deterministic evidence in
  `VALIDATION_LOG.md`.
* No claim of Gate 2 promotion, production readiness, or external certification
  is made or implied.
