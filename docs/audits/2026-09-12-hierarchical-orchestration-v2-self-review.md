# Hierarchical Orchestration v2 — Spec Self-Review

**Status:** planning quality check.  
**Reviewed spec:** `docs/superpowers/specs/2026-09-12-hierarchical-orchestration-design-v2.md`  
**Branch:** `planning/superpowers-orchestration-v2`

This review applies the Superpowers brainstorming/spec self-review criteria plus project-specific authority checks.

---

## 1. Placeholder scan

### Result

**PASS for design-level requirements.**

The v2 spec contains no implementation placeholders such as `TBD`, `TODO`, “implement later,” or unnamed “appropriate tests” standing in for an executable task.

It intentionally defers exact post-Issue-12 controller packet paths/commands because those depend on a repository state that does not exist yet. That is an explicit activation dependency, not an unspecified implementation requirement.

Exact RED/GREEN commands belong in future task packets after terminal reconciliation under `docs/plans/2026-09-12-controller-task-packet-contract.md`.

---

## 2. Internal consistency

### Finding A — live main integration vs frozen-main pilot

Earlier design draft allowed a sole Portfolio Integrator to advance canonical main while controllers remained active.

**Resolved in v2:** Pilot 1 freezes `main` and uses `portfolio/integration/<run_id>` with deferred integration after controller milestones. Earlier draft remains historical only.

### Finding B — global SDD + parallel writers

Earlier prompts/plans sometimes combined `subagent-driven-development` with simultaneous candidate writers.

**Resolved in v2:** independent packet concurrency routes through `dispatching-parallel-agents` + repo lane protocol; SDD is reserved for one focused/coupled packet.

### Finding C — high agent count vs local heavy execution

Earlier plans used global child count as primary capacity concept.

**Resolved in v2:** remote threads, candidate writers, heavy tests, FFmpeg, worktree churn, and canonical integration have separate budgets.

### Finding D — branch isolation vs semantic contract conflicts

Earlier controller branches could still implement incompatible shared interfaces.

**Resolved in v2:** shared-contract one-owner epochs + explicit consumer bindings + stale revalidation/reimplementation.

### Finding E — user wants all research preserved vs clean main

**Resolved in v2:** Tier A canonical authority, Tier B planning-history branches, Tier C run evidence.

### Finding F — who owns final merge

**Resolved in v2:** controllers cannot self-merge; Portfolio Integrator prepares integration branch; user owns final promotion choice.

**Consistency verdict:** PASS after v2 consolidation.

---

## 3. Scope check

The design covers several interacting process subsystems:

- controller scheduling;
- Portfolio integration;
- task packets;
- shared contracts;
- resource characterization;
- Superpowers routing;
- optional future custom skill.

This is intentionally a project-wide architecture spec, but implementation/execution is already decomposed into separate supporting plans/protocols rather than one monolithic execution plan.

Current decomposition is sufficient:

```text
skill routing matrix
controller task packet contract
shared-contract epoch protocol
controller lifecycle/mailbox protocol
concurrency characterization protocol
Portfolio Integrator pilot protocol
custom skill candidate evaluation
rejected alternatives register
```

No additional implementation subsystem should be added before empirical inputs arrive.

**Scope verdict:** PASS; stop expanding abstract design.

---

## 4. Ambiguity check

### Question: Does “Portfolio Integrator” run continuously in Pilot 1?

**Resolved:** no. Pilot 1 uses deferred integration after two bounded controller milestones.

### Question: Can Gate controllers edit main?

**Resolved:** no.

### Question: Can controller branches be pushed remotely?

**Resolved:** yes; top-level controller branches are durable remote execution surfaces. Child branches remain local by default.

### Question: Can controllers continue after milestone publication?

**Resolved:** only when remaining work does not depend on Portfolio disposition/shared-contract update and cannot alter submitted immutable SHA.

### Question: How many agents should run?

**Resolved:** characterize actual runtime, then allocate useful capacity; no fixed quota. Pilot starts conservatively within measured limits.

### Question: Should per-session limit be increased before pilot?

**Resolved:** no. Characterize first; change one dimension at a time.

### Question: Are Gate-specific skills needed?

**Resolved:** no current justification. Project authority stays in repo docs/task packets.

### Question: Is one rolling-frontier skill approved?

**Resolved:** candidate only; requires baseline pressure-test RED under `writing-skills` before authoring.

### Question: Can Gate 1–3 implementation start now?

**Resolved:** no. Current planning creates no execution authorization.

**Ambiguity verdict:** PASS for current planning phase.

---

## 5. Authority and safety audit

The v2 design preserves:

- current Gate-0-only execution boundary while Issue #12 runs;
- no real media/provider/cloud/model download authorization;
- no automatic later-Gate promotion;
- sole integration ownership;
- no force-push requirement;
- durable evidence before cleanup;
- backup/freeze before experiment;
- explicit outcome/authorization gates;
- exact verification before success claims.

**Authority/safety verdict:** PASS.

---

## 6. Superpowers alignment audit

### `brainstorming`

Architectural task classified correctly. Design remains draft/user-review state; implementation is not started.

### `writing-plans`

Not invoked to create final executable implementation plan yet because post-Issue-12 repository state is not available and design has not been reconciled/approved as final.

### `dispatching-parallel-agents`

Used conceptually only for genuinely independent task packets.

### `subagent-driven-development`

No longer misused as the global parallel writer scheduler.

### `test-driven-development`

Required for every future behavior-changing packet.

### `systematic-debugging`

Required before fixes to unexpected failures.

### Review/verification skills

Explicitly routed at candidate/review/completion boundaries.

### `writing-skills`

Custom skill creation explicitly deferred until baseline pressure tests prove need.

**Superpowers alignment:** PASS.

---

## 7. Missing evidence that planning cannot manufacture

These are intentional empirical dependencies, not design gaps:

1. Issue #12 terminal state and actual final repository layout.
2. Effective current Codex child capacity in one session.
3. Aggregate behavior of two simultaneous top-level sessions.
4. Local heavy-test/FFmpeg concurrency envelope.
5. Actual stale-base/conflict rate under two controllers.
6. Actual wall-clock speedup after Portfolio integration/certification.
7. Baseline pressure-test failures needed to justify a custom orchestration skill.
8. Future user authorization matrix for Gate 1–3 preparatory vs outcome-gated work.

Attempting to “refine” these now would replace evidence with guesses.

---

## 8. Final self-review verdict

**DESIGN INTERNALLY CONSISTENT FOR CURRENT PLANNING PHASE.**

Further abstract brainstorming is now lower-value than waiting for Issue #12 and then running the planned empirical characterization.

Do not write final controller Goals, raise concurrency limits, merge process rules to main, or author custom skills before terminal reconciliation and user review of the reconciled design.
