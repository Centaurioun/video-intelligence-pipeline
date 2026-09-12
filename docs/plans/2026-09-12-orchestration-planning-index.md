# Orchestration Planning Index

**Status:** navigation/index for planning history.  
**Current preferred branch:** `planning/superpowers-orchestration-v2`  
**Repository-backed living handoff:** canonical `main` under `docs/project/`; Project-uploaded files are bootstrap/orientation only.  
**Current canonical planning-read anchor:** `main@b8a05cc2fce21a4c7c48d68d54f1deff0c341c75`.  
**Execution status:** Issue #13 residual-closure plan is approved and an exact Codex execution Goal has been prepared, but the Goal is **not activated/executed**. No multi-controller Pilot 1 execution is authorized. Pilot 1 remains explicitly blocked until Gate-0 receives a fresh synthetic COMPLETE certification and independent reconciliation.

This index preserves orchestration planning history. For **current project state**, always read canonical `main` first:

1. `AGENTS.md`
2. `docs/INDEX.md`
3. `docs/project/00_PROJECT_CHARTER.md`
4. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
5. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
6. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`

The repository handoff wins over stale planning-history assumptions.

---

## A. Current architecture lineage

Read these planning-history documents in order when architecture rationale is needed:

1. `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`
   - consolidated hierarchical-continuous-parallelism architecture;
   - first two-controller pilot, deferred Portfolio integration, staged later scaling.

2. `docs/audits/2026-09-12-independent-six-cycle-orchestration-review-v3.md`
   - preserved independent architectural critique and simplification pass.

3. `docs/audits/2026-09-12-v3-user-clarifications-and-consistency-pass.md`
   - accepted clarifications: long-term 3–4-controller north star, TDD/DAG-aware READY priority, Git-backed bootstrap evidence, localized contract blocking, recovery SLA, Issue-vs-ledger authority, and performance-evidence model.

4. `docs/audits/2026-09-12-post-issue12-terminal-reconciliation.md`
   - **APPROVED by user**;
   - preserves the existing topology after Issue #12;
   - adds the two approved evidence-discipline refinements:
     1. READY/ledger statements bind exact dependency evidence;
     2. closeout distinguishes `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`, and external `REMOTE_DURABILITY` observation.

The architecture north star remains:

`Gate-0 synthetic closure -> 2-controller Pilot 1 -> measured disposition -> possible 3–4-controller / broader separately authorized cross-Gate expansion`.

---

## B. Approved immediate plan — Issue #13 residual closure

The user chose to close the three known Gate-0 residual blockers **before** Pilot 1 so the first multi-controller experiment measures orchestration rather than known implementation remediation.

Supporting repository/code audit remains preserved unchanged:

- `docs/audits/2026-09-12-issue13-residual-closure-planning-audit.md`

Base `superpowers:writing-plans` artifact remains preserved as planning history:

- `docs/superpowers/plans/2026-09-12-gate0-residual-synthetic-certification-closure.md`
- base-plan blob SHA: `7db42f3cad4cf48c8ae957641e3769f556d95021`

Normative approved evidence-binding amendment:

- `docs/superpowers/plans/2026-09-12-gate0-residual-closure-amendment-1-launcher-evidence-binding.md`
- amendment blob SHA: `0e8db8d78aaaa05f1843753ee893a42032c7a921`
- approved plan-set commit: `43b88062056a9f4df3d7b12103e7c37b34ac219c`

Current plan state:

`ISSUE13_RESIDUAL_CLOSURE_PLAN_APPROVED_FOR_GOAL_PREPARATION`

The amendment accepts these exact normalized launcher-policy digests:

```text
argv_digest = 5034e67ec47676b9dcb85dfa9595cc91a2687a1bdea0f8a4d776f77a80e0fa8e
mount_policy_digest = 63640c6d0ca8685a3ddbcb059e493db50f90fa4da1f686756f98008b28bbd739
```

and tightens evidence binding so they must be computed from the normalized **actual final argv / actual derived mount sequence** that is validated and then executed, not returned as free-floating accepted constants.

Only these run-specific values may be normalized:

`REPO_ROOT`, `INPUT_ROOT`, `OUTPUT_ROOT`, `RUN_DIR`, `RUN_ID`, `STAGE`, `ATTESTATION_JSON`.

The amendment adds mandatory RED drift tests for meaningful bwrap flags, mount mode/order, environment binding, interpreter invocation, CLI argument shape, config-digest mismatch, and same-final-argv exec binding.

No new architecture mechanism, result artifact, Gate, dependency, or serialization barrier was added.

The plan still closes only:

- `G0-R1` — launcher/process-boundary attestation production, propagation, persistence, actual-command evidence binding, and run-manifest binding;
- `G0-R2` — durable CLI predecessor/state-order enforcement;
- `G0-R3` — semantic cross-artifact/dependency verifier closure.

---

## C. Issue #13 intended execution topology after activation

```text
fresh main
  -> P0 shared residual-contract freeze
       -> immutable CONTRACT_FREEZE_SHA
            -> R1 attestation primitives  --+
            -> R2 predecessor state       --+ parallel Wave 1
            -> R3 semantic verifier       --+
                 |
        R1 + R2 -> serialized CLI integration
                 |
          deterministic full regression
                 |
          CERTIFICATION_BASE_SHA
                 |
      3 fresh whole-branch certifiers
                 |
      PASS or one bounded remediation
                 |
      fresh recertification if needed
                 |
      COMPLETE / NEEDS_WORK
```

R1/R2/R3 are parallel only after the exact shared schema/interface freeze. `src/gate0/cli.py` is intentionally reserved for the later serialized integration packet because it consumes both R1 and R2.

Amendment 1 remains inside the existing R1 write cone and does not alter this DAG.

---

## D. Prepared Codex execution Goal

Exact prepared Goal:

- `docs/goals/issue-13-close-gate0-residual-synthetic-certification-blockers-goal.md`

Goal preparation commit:

`93abfa3aa3fa035e556fd1654f032168bb9205d0`

Status:

`PREPARED — DO NOT EXECUTE UNTIL THE USER EXPLICITLY ACTIVATES THIS GOAL`

The Goal binds execution to the approved plan-set commit/blob SHAs rather than to a floating planning branch interpretation.

A GitHub tracker Issue #13 is not assumed to exist. The prepared Goal does not itself create or execute one.

---

## E. Current empirical/authorization boundaries

Do not manufacture or infer:

- actual Linux bwrap/Python host enforcement if unavailable — remains `NOT_OBSERVED`;
- real archive/media execution;
- local-model feasibility/inference;
- provider/cloud behavior;
- Gate-0 real-corpus outcome;
- Gate 1–3 execution authorization;
- two-controller capacity/speedup;
- host CPU/RAM/IO/FFmpeg safe envelope;
- Pilot-1 `PILOT_BASE_SHA`;
- final 3–4-controller scale decision.

Issue #13 may close the synthetic/static R1 implementation/evidence-binding gap without upgrading unavailable host execution to PASS.

---

## F. Durable state ownership

Current repository protocol controls:

- execution controllers own task-local code, tests, lane memos, ledgers, receipts, candidate SHAs, and verification evidence;
- execution controllers do **not** normally update global `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of their own success claim;
- after a material terminal execution/review/benchmark result, an independent ChatGPT/reconciliation agent verifies canonical evidence and updates `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` if global state materially changes;
- `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` changes only when the preferred architecture/orchestration materially changes;
- `00_PROJECT_CHARTER.md` changes only when durable mission/invariants change;
- the user is not asked to manually synchronize ChatGPT Project files.

---

## G. Supporting protocols and history

Current supporting planning set remains:

- `docs/plans/2026-09-12-controller-task-packet-contract.md`
- `docs/plans/2026-09-12-superpowers-skill-routing-matrix.md`
- `docs/plans/2026-09-12-shared-contract-epoch-protocol.md` — later-phase mechanism; Pilot 1 uses immutable shared-contract SHAs
- `docs/plans/2026-09-12-controller-lifecycle-and-mailbox-protocol.md`
- `docs/plans/2026-09-12-concurrency-characterization-protocol.md`
- `docs/plans/2026-09-12-portfolio-integrator-pilot-protocol.md`
- `docs/plans/2026-09-12-custom-skill-candidate-evaluation.md`
- `docs/decisions/2026-09-12-orchestration-rejected-alternatives.md`
- `docs/research/2026-09-12-codex-multi-agent-and-agent-skills-notes.md`

Historical refinement lineage remains preserved under `docs/audits/` and older `docs/plans/` documents; do not rewrite it to make history look cleaner.

---

## H. Next meaningful event

The next meaningful event is **explicit user activation of the prepared Issue #13 Codex execution Goal**.

Until that happens:

- do not implement R1/R2/R3;
- do not create execution worktrees/lanes;
- do not mutate canonical implementation code;
- do not start Pilot 1;
- do not infer Gate 1–3 authorization.

When explicitly activated, the execution agent must:

1. freshly synchronize canonical `main` and verify plan applicability;
2. bind the exact approved plan-set commit/blob SHAs;
3. create the task-local run ledger;
4. execute P0 -> parallel R1/R2/R3 -> I1 -> deterministic verification -> three-lane certification exactly as governed;
5. permit at most one bounded whole-branch remediation/recertification generation;
6. return COMPLETE or NEEDS_WORK with separate `CERTIFIED_CANDIDATE_SHA`, `CLOSEOUT_HEAD_SHA`, and `REMOTE_DURABILITY` evidence;
7. leave global handoff updates to the later independent reconciliation agent;
8. keep Pilot 1 blocked until that reconciliation verifies fresh COMPLETE synthetic certification.

No planning document or prepared Goal by itself authorizes real media/archive execution, model downloads, provider/cloud calls, Gate 1–3 outcomes, destructive actions, or Pilot 1.
