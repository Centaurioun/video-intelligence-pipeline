# Orchestration Planning Index

**Status:** navigation/index for planning history.  
**Current preferred branch:** `planning/superpowers-orchestration-v2`  
**Execution status:** no multi-controller execution authorized; Issue #12 remains the active canonical implementation task.

This index separates current preferred design from superseded/history documents so later sessions can recover the rationale without re-running the same brainstorming loops.

---

## A. Current preferred design set

Read these first, in order:

1. `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`
   - current consolidated architecture draft;
   - frozen-main two-controller pilot;
   - deferred Portfolio integration;
   - Superpowers trigger routing;
   - task packets, shared contracts, resource budgets, rollout.

2. `docs/audits/2026-09-12-hierarchical-orchestration-v2-self-review.md`
   - consistency/ambiguity/scope/Superpowers self-review;
   - names empirical facts that must wait for Issue #12/pilot evidence.

3. `docs/plans/2026-09-12-controller-task-packet-contract.md`
   - normative future packet shape.

4. `docs/plans/2026-09-12-superpowers-skill-routing-matrix.md`
   - lifecycle-triggered skill routing;
   - resolves SDD vs multi-writer concurrency conflict.

5. `docs/plans/2026-09-12-shared-contract-epoch-protocol.md`
   - one semantic contract owner per epoch;
   - consumer stale revalidation/reimplementation.

6. `docs/plans/2026-09-12-controller-lifecycle-and-mailbox-protocol.md`
   - controller branches/issues/receipts and durable handoff lifecycle.

7. `docs/plans/2026-09-12-concurrency-characterization-protocol.md`
   - characterize real child/controller/local resource capacity before changing limits.

8. `docs/plans/2026-09-12-portfolio-integrator-pilot-protocol.md`
   - deferred two-controller milestone integration/certification into a dedicated integration branch.

9. `docs/plans/2026-09-12-custom-skill-candidate-evaluation.md`
   - no custom skill yet;
   - pressure tests for a possible reusable rolling-frontier skill.

10. `docs/decisions/2026-09-12-orchestration-rejected-alternatives.md`
    - rejected ideas + reasons + reconsideration triggers.

11. `docs/research/2026-09-12-codex-multi-agent-and-agent-skills-notes.md`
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
- `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md` — **current preferred draft**

Key improvements:

- trigger-based Superpowers routing;
- no Gate-specific skills;
- no global misuse of serial SDD as parallel scheduler;
- separate remote reasoning vs local execution budgets;
- non-file resource leases;
- frozen-main two-controller pilot;
- deferred integration branch;
- mailbox-style GitHub ownership;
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
- final merge of planning process changes into canonical main.

These require terminal repository state, user authorization, or measured runtime evidence.

---

## D. Next meaningful event

The next high-information event is the terminal result of Issue #12.

At that point:

1. verify actual remote/local canonical state;
2. reconcile v2 design to terminal repository;
3. update only assumptions invalidated by evidence;
4. present reconciled design for user approval;
5. use `superpowers:writing-plans` for the exact activation plan;
6. create SHA/tag/bundle freeze;
7. run concurrency characterization;
8. finalize authorization matrix and READY packet files;
9. run no-code orchestration pressure tests;
10. only then issue the two Pilot-1 controller Goals.

---

## E. Planning stop rule

Until Issue #12 terminal evidence arrives, additional speculative design work should be added only if it resolves a concrete contradiction in the current v2 documents.

Do not add features or layers merely because planning time is available. At this point empirical evidence is the limiting input, not idea generation.
