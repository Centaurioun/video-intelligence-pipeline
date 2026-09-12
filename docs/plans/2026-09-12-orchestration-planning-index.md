# Orchestration Planning Index

**Status:** navigation/index for planning history.  
**Current preferred branch:** `planning/superpowers-orchestration-v2`  
**Repository-backed living handoff:** canonical `main` under `docs/project/`; Project-uploaded files are bootstrap/orientation only.  
**Current canonical planning-read anchor:** `main@b8a05cc2fce21a4c7c48d68d54f1deff0c341c75`.  
**Execution status:** no Issue #13 execution Goal has been issued; no multi-controller Pilot 1 execution is authorized. Pilot 1 is explicitly blocked until Gate-0 receives a fresh synthetic COMPLETE certification.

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

## B. Current immediate planning artifact — Issue #13 residual closure

The user chose to close the three known Gate-0 residual blockers **before** Pilot 1 so the first multi-controller experiment measures orchestration rather than known implementation remediation.

Supporting repository/code audit:

- `docs/audits/2026-09-12-issue13-residual-closure-planning-audit.md`

Exact `superpowers:writing-plans` artifact:

- `docs/superpowers/plans/2026-09-12-gate0-residual-synthetic-certification-closure.md`

Current plan status:

`DRAFT FOR USER APPROVAL — no implementation authorization; no Codex execution Goal yet.`

The plan closes only:

- `G0-R1` — launcher/process-boundary attestation production, propagation, persistence, and run-manifest binding;
- `G0-R2` — durable CLI predecessor/state-order enforcement;
- `G0-R3` — semantic cross-artifact/dependency verifier closure.

The plan found shared contract corrections directly inside those dependency cones and therefore serializes one small contract-freeze packet before parallel residual writers.

One explicit contract interpretation still requires user approval before an execution Goal is issued: the canonical preimage semantics for config-bound `argv_digest` / `mount_policy_digest`. The plan proposes deterministic logical launcher/mount-policy templates and records their exact expected SHA-256 values.

---

## C. Issue #13 intended execution topology after approval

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

---

## D. Current empirical/authorization boundaries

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

## E. Durable state ownership

Current repository protocol controls:

- execution controllers own task-local code, tests, lane memos, ledgers, receipts, candidate SHAs, and verification evidence;
- execution controllers do **not** normally update global `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as part of their own success claim;
- after a material terminal execution/review/benchmark result, an independent ChatGPT/reconciliation agent verifies canonical evidence and updates `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` if global state materially changes;
- `02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` changes only when the preferred architecture/orchestration materially changes;
- `00_PROJECT_CHARTER.md` changes only when durable mission/invariants change;
- the user is not asked to manually synchronize ChatGPT Project files.

---

## F. Supporting protocols and history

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

## G. Next meaningful event

The next event is **user review of the exact Issue #13 residual-closure plan**, specifically including its launcher-digest normalization rule.

If approved:

1. create a separate exact Codex execution Goal for Issue #13 from fresh canonical main evidence;
2. do not start Pilot 1;
3. execute only the bounded residual synthetic closure under the plan;
4. obtain fresh whole-branch COMPLETE/NEEDS_WORK certification;
5. after terminal execution, independently reconcile repository evidence and update canonical `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` as required by `STATE_MAINTENANCE_PROTOCOL.md`;
6. only a reconciled fresh COMPLETE result permits returning to Pilot-1 activation planning.

No planning document by itself authorizes real media/archive execution, model downloads, provider/cloud calls, Gate 1–3 outcomes, destructive actions, or Pilot 1.
