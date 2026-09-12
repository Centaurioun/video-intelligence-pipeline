# Orchestration Planning Index

**Status:** navigation/index for planning history.  
**Current preferred branch:** `planning/superpowers-orchestration-v2`  
**Execution status:** no multi-controller execution authorized. A terminal Issue #12 run response has been received and reconciled against canonical `main@b96efd86e0e3d0999d753e00495607dba68c62a4`; GitHub Issue #12 itself remains OPEN, so run terminality and tracker state are intentionally distinguished.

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
   - accepted pre-terminal interpretation of v2 + v3;
   - preserves the long-term 3–4-controller/project-wide north star;
   - makes READY priority TDD/DAG-aware;
   - requires Git-backed non-canonical bootstrap evidence;
   - localizes Pilot-1 shared-contract blocking to affected dependency cones;
   - fixes recovery SLA, Issue-vs-ledger precedence, and performance-evidence semantics.

4. `docs/audits/2026-09-12-post-issue12-terminal-reconciliation.md`
   - **current post-Issue-12 reconciliation draft for user approval**;
   - binds planning to canonical `main@b96efd86e0e3d0999d753e00495607dba68c62a4`;
   - preserves Gate-0 final synthetic `NEEDS_WORK` rather than upgrading it to COMPLETE;
   - records the three verified residual implementation-contract blocker classes;
   - confirms that the current orchestration topology still stands;
   - adds only two narrow evidence-discipline refinements: dependency-consistent READY ledger records, and certified-candidate SHA vs closeout-head semantics.

5. `docs/audits/2026-09-12-hierarchical-orchestration-v2-self-review.md`
   - consistency/ambiguity/scope/Superpowers self-review;
   - names empirical facts that require pilot evidence.

6. `docs/plans/2026-09-12-controller-task-packet-contract.md`
   - normative future packet shape, subject to approved post-Issue-12 reconciliation.

7. `docs/plans/2026-09-12-superpowers-skill-routing-matrix.md`
   - lifecycle-triggered skill routing;
   - resolves SDD vs multi-writer concurrency conflict.

8. `docs/plans/2026-09-12-shared-contract-epoch-protocol.md`
   - later-phase one-owner epoch mechanism;
   - Pilot 1 instead uses immutable shared-contract SHAs per the v3 clarification.

9. `docs/plans/2026-09-12-controller-lifecycle-and-mailbox-protocol.md`
   - controller branches/issues/receipts and durable handoff lifecycle;
   - committed branch/candidate/receipt/ledger are technical authority; Issue is mailbox/index;
   - next approved update should distinguish certified candidate SHA from later closeout head.

10. `docs/plans/2026-09-12-concurrency-characterization-protocol.md`
    - characterize real child/controller/local resource capacity before changing limits.

11. `docs/plans/2026-09-12-portfolio-integrator-pilot-protocol.md`
    - deferred two-controller milestone integration/certification into a dedicated integration branch.

12. `docs/plans/2026-09-12-custom-skill-candidate-evaluation.md`
    - no custom skill yet;
    - pressure tests for a possible reusable rolling-frontier skill.

13. `docs/decisions/2026-09-12-orchestration-rejected-alternatives.md`
    - rejected ideas + reasons + reconsideration triggers.

14. `docs/research/2026-09-12-codex-multi-agent-and-agent-skills-notes.md`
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
- `docs/audits/2026-09-12-v3-user-clarifications-and-consistency-pass.md`
- `docs/audits/2026-09-12-post-issue12-terminal-reconciliation.md` — **current reconciliation draft awaiting user approval**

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
- custom skill only after baseline RED;
- post-run evidence semantics that distinguish substantive certified candidate SHA from later documentation/closeout head;
- READY/ledger statements bound to actual immutable dependency evidence rather than path independence alone.

---

## C. Terminal Issue #12 facts now available

Canonical reconciliation evidence establishes:

- final remote `main`: `b96efd86e0e3d0999d753e00495607dba68c62a4`;
- final bounded synthetic disposition: `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_NEEDS_WORK` / `SYNCED`;
- committed synthetic evidence records `143 passed` and all requested synthetic verifier checks PASS;
- policy/security recertification PASS;
- remaining blocker classes: launcher process-boundary attestation binding, ordered CLI stage progression, and full verifier semantic/dependency closure;
- actual required host process-boundary execution remains `NOT_OBSERVED`;
- real media/archive/model/provider/Gate-outcome evidence remains `NOT_OBSERVED`;
- final main is documentation-only ahead of the substantive code-verification base, so receipt/ledger SHA semantics require the reconciliation clarification.

The GitHub Issue object remains OPEN; this does not reopen the terminal run response or convert it to implementation COMPLETE.

---

## D. What is intentionally NOT finalized yet

Do not manufacture these before reconciliation approval and the required empirical/authorization steps:

- exact Gate-0 residual remediation task packets;
- whether Gate-0 residual remediation occurs before Pilot 1 or becomes one authorized Pilot-1 controller scope;
- exact second Pilot-1 controller scope;
- exact Gate 1/2/3 executable packet paths and RED/GREEN commands;
- actual controller/child concurrency counts;
- changed Codex config limits;
- final Gate 0/1/2/3 authorization matrix for the pilot;
- `PILOT_BASE_SHA` (the current `b96efd86...` state is a reconciliation anchor only);
- custom rolling-frontier skill;
- final merge of planning process changes into canonical main;
- exact bootstrap branch/run IDs or independent host-loss storage destination.

These require user approval, explicit authorization, fresh canonical evidence, or measured runtime evidence.

---

## E. Next meaningful event

The next event is **user review/approval of `docs/audits/2026-09-12-post-issue12-terminal-reconciliation.md`**.

If approved:

1. invoke `superpowers:writing-plans` for the exact Pilot-1 activation plan;
2. re-read fresh canonical `main` before binding any base SHA;
3. update the consolidated lifecycle/task-packet semantics only where the approved reconciliation requires it;
4. define the bounded pre-pilot/bootstrap sequence and Git-backed `portfolio/bootstrap/<run_id>` evidence surface;
5. characterize one-controller/two-controller and local resource capacity without inferring production/Gate authorization;
6. establish the explicit authorization matrix and select two genuinely disjoint controller scopes;
7. materialize exact immutable dependency/contract bindings and READY packets;
8. run no-code orchestration/custom-skill pressure tests;
9. freeze/tag/bundle the approved `PILOT_BASE_SHA` at the correct activation boundary;
10. only then issue the two Pilot-1 controller Goals.

No step above itself authorizes real media/archive execution, model downloads, provider/cloud calls, later-Gate outcomes, or destructive actions.

---

## F. Planning stop rule

Until the terminal reconciliation is approved, do not transition to `writing-plans` and do not create an execution Goal.

Do not add new orchestration mechanisms unless a concrete contradiction in the current planning set requires one. The Issue #12 evidence changed two evidence-discipline details, not the topology.
