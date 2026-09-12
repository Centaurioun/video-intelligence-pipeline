# Orchestration Planning Index

**Status:** navigation/index for planning history.  
**Current preferred branch:** `planning/superpowers-orchestration-v2`  
**Execution status:** no multi-controller execution authorized; Issue #12 remains the active canonical implementation task and is NON-TERMINAL/MOVING.

This index separates current preferred design from superseded/history documents so later sessions can recover the rationale without re-running the same brainstorming loops.

---

## A. Current preferred design set

Read these first, in order:

1. `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`
   - consolidated architecture draft;
   - two-controller first pilot with deferred Portfolio integration;
   - staged later scale-up;
   - Superpowers trigger routing;
   - task packets, shared contracts, resource budgets, rollout.

2. `docs/audits/2026-09-12-independent-six-cycle-orchestration-review-v3.md`
   - preserved independent architectural review;
   - identifies Pilot-1 simplifications and real gaps;
   - planning history only, not execution authorization.

3. `docs/audits/2026-09-12-v3-user-clarifications-and-consistency-pass.md`
   - current accepted interpretation of v2 + v3 before Issue #12 terminal reconciliation;
   - preserves the long-term 3–4-controller/project-wide north star;
   - makes READY priority TDD/DAG-aware;
   - requires Git-backed non-canonical bootstrap evidence;
   - localizes Pilot-1 shared-contract blocking to affected dependency cones;
   - fixes recovery SLA, Issue-vs-ledger precedence, and performance-evidence semantics;
   - concludes no remaining pre-Issue-12 architecture decision is required.

4. `docs/audits/2026-09-12-hierarchical-orchestration-v2-self-review.md`
   - consistency/ambiguity/scope/Superpowers self-review;
   - names empirical facts that must wait for Issue #12/pilot evidence.

5. `docs/plans/2026-09-12-controller-task-packet-contract.md`
   - normative future packet shape, subject to post-Issue-12 reconciliation and the v3 clarification.

6. `docs/plans/2026-09-12-superpowers-skill-routing-matrix.md`
   - lifecycle-triggered skill routing;
   - resolves SDD vs multi-writer concurrency conflict.

7. `docs/plans/2026-09-12-shared-contract-epoch-protocol.md`
   - later-phase one-owner epoch mechanism;
   - Pilot 1 instead uses immutable shared-contract SHAs per the v3 clarification.

8. `docs/plans/2026-09-12-controller-lifecycle-and-mailbox-protocol.md`
   - controller branches/issues/receipts and durable handoff lifecycle;
   - committed branch/candidate/receipt/ledger are technical authority; Issue is mailbox/index per v3 clarification.

9. `docs/plans/2026-09-12-concurrency-characterization-protocol.md`
   - characterize real child/controller/local resource capacity before changing limits.

10. `docs/plans/2026-09-12-portfolio-integrator-pilot-protocol.md`
    - deferred two-controller milestone integration/certification into a dedicated integration branch.

11. `docs/plans/2026-09-12-custom-skill-candidate-evaluation.md`
    - no custom skill yet;
    - pressure tests for a possible reusable rolling-frontier skill.

12. `docs/decisions/2026-09-12-orchestration-rejected-alternatives.md`
    - rejected ideas + reasons + reconsideration triggers.

13. `docs/research/2026-09-12-codex-multi-agent-and-agent-skills-notes.md`
    - Codex multi-agent configuration research;
    - Agent Skills specification research;
    - open empirical questions.

---

## B. Refinement/audit lineage

### First rolling-frontier refinement — history

- `docs/audits/2026-09-12-six-cycle-continuous-parallelism-refinement.md`
- `docs/plans/2026-09-12-project-wide-continuous-parallelism-roadmap.md`

Key contribution: useful saturation, rolling frontier, multi-epoch stale checks, integration backpressure, maturity states.

### First multi-controller refinement — history

- `docs/audits/2026-09-12-six-cycle-multi-controller-refinement.md`
- `docs/plans/2026-09-12-multi-controller-execution-topology.md`
- `docs/plans/2026-09-12-gate-controller-task-catalog.md`

Key contribution: controller branches, sole Portfolio Integrator, immutable milestone SHAs, adaptive global concurrency, backup/freeze, Gate task catalog.

### Superpowers-informed refinement — current lineage

- `docs/audits/2026-09-12-superpowers-brainstorming-six-cycle-refinement.md`
- `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design.md` — first consolidated draft, now superseded by v2
- `docs/audits/2026-09-12-hierarchical-orchestration-refinement-pass2.md`
- `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`
- `docs/audits/2026-09-12-independent-six-cycle-orchestration-review-v3.md`
- `docs/audits/2026-09-12-v3-user-clarifications-and-consistency-pass.md` — **current pre-Issue-12 interpretation**

Key improvements:

- trigger-based Superpowers routing;
- no Gate-specific skills;
- no global misuse of serial SDD as parallel scheduler;
- separate remote reasoning vs local execution budgets;
- non-file resource leases;
- immutable `PILOT_BASE_SHA` for the first bounded pilot;
- two-controller Pilot 1 without making two controllers the permanent topology;
- deferred integration branch;
- TDD/DAG-aware READY priority;
- immutable Pilot-1 shared-contract SHAs with dependency-cone-local blocking;
- Git-backed bootstrap evidence outside canonical main;
- explicit session/controller/host-loss recovery SLA;
- committed branch/candidate/receipt/ledger technical authority with GitHub Issue as mailbox/index;
- controlled canary + real portfolio-makespan performance evidence;
- custom skill only after baseline RED.

---

## C. What is intentionally NOT finalized yet

Do not manufacture these before Issue #12 closes:

- exact post-Issue-12 controller Goal prompts;
- exact Gate 0 residual task packets;
- exact future Gate 1/2/3 executable packet file paths and RED/GREEN commands;
- actual controller/child concurrency counts;
- changed Codex config limits;
- final Gate 1–3 execution authorization;
- custom rolling-frontier skill;
- final merge of planning process changes into canonical main;
- exact bootstrap branch/run IDs or host-loss storage destination.

These require terminal repository state, user authorization, or measured runtime evidence.

---

## D. Next meaningful event

The next high-information event is the explicit terminal result of Issue #12.

At that point:

1. independently verify actual remote/local canonical state and Issue #12 terminal evidence;
2. reconcile the v2 + v3 + clarification design against terminal repository state;
3. update only assumptions invalidated by evidence;
4. present any materially changed design point for user approval;
5. if architecture remains approved, use `superpowers:writing-plans` for the exact activation plan;
6. materialize the non-canonical Git-backed bootstrap/freeze evidence surface plus SHA/tag/bundle recovery controls;
7. run bounded concurrency characterization;
8. finalize authorization matrix and READY packet files;
9. run no-code orchestration/custom-skill pressure tests;
10. only then issue the two Pilot-1 controller Goals.

---

## E. Planning stop rule

Until Issue #12 terminal evidence arrives, additional speculative orchestration design should be added only if it resolves a concrete contradiction in the current preferred planning set.

The current consistency pass found no remaining architectural question that requires a user decision before Issue #12 finishes.

Do not add features or layers merely because planning time is available. At this point empirical evidence is the limiting input, not idea generation.
