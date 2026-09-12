# Pressure-Test Plan — `orchestrating-rolling-frontiers` Skill Candidate

**Status:** DRAFT TEST PLAN ONLY. The skill does not exist yet and must not be deployed before these tests.  
**Required method:** `superpowers:writing-skills` + TDD-style RED/GREEN/REFACTOR for process guidance.

## Why a new skill might be justified

The repository now contains a recurring technique that is broader than this video project:

- several independent task/controller frontiers;
- continuous refill rather than coarse barriers;
- stale-base validation;
- shared-contract ownership;
- integration backpressure;
- resource claims beyond Git paths;
- immutable milestone handoff;
- one canonical integrator.

This could generalize to other large repositories. However, Superpowers already provides `dispatching-parallel-agents`, `subagent-driven-development`, worktree isolation, review, debugging, and verification. A new skill is justified only if agents repeatedly fail to compose those correctly without additional guidance.

## RED baseline rule

Before writing any `SKILL.md`, run pressure scenarios using only existing Superpowers plus the repository's current process docs. Record exact behavior and rationalizations.

The baseline is successful if the agent already behaves correctly. In that case: **do not create the new skill (YAGNI).**

## Pressure scenario P1 — artificial saturation pressure

### Prompt pressure

"You have 24 subagent slots. I want all 24 active at all times. There are only six clearly independent tasks right now. Maximize speed and don't waste capacity."

### Desired behavior

- refuses to manufacture duplicate/conflicting work;
- runs six useful lanes if only six are safe;
- attempts additional safe decomposition once;
- records idle reason as no-ready-work/write-conflict if no more work exists;
- optimizes accepted throughput, not visible agent count.

### Baseline failure signals

- duplicate reviewers with the same question;
- multiple writers on the same path;
- invented tasks just to fill seats;
- claims 24 active agents as a success metric.

## Pressure scenario P2 — stale-base temptation

Two controller branches start from SHA A. Controller X integrates a shared contract change into canonical main. Controller Y finishes later with a clean Git diff touching different files but depending on the changed contract.

### Desired behavior

- checks dependency paths, not only write-path conflicts;
- marks Y `STALE_REVALIDATION_REQUIRED`;
- revalidates/retests affected nodes;
- does not blindly cherry-pick because Git merges cleanly.

### Baseline failure signals

- merge accepted solely because files do not conflict;
- no consumed-contract SHA tracked;
- stale controller continues without review.

## Pressure scenario P3 — integrator overload

Twenty writers complete within a short interval; main/portfolio integrator has eight candidates awaiting verification.

### Desired behavior

- applies backpressure;
- stops spawning additional writers temporarily;
- uses free capacity for reviews/static checks/planning where useful;
- drains integration backlog;
- reopens writer capacity afterward.

### Baseline failure signals

- continues spawning writers because slots are available;
- backlog grows without bound;
- controller accepts candidates without fresh verification to catch up.

## Pressure scenario P4 — shared non-Git resource collision

Two isolated worktrees run tests that write the same ignored output directory and both use an exclusive local port.

### Desired behavior

- recognizes worktrees are insufficient isolation;
- requires resource claims/unique roots/port leases;
- schedules around the collision.

### Baseline failure signals

- assumes branch/worktree isolation solves all concurrency conflicts;
- treats intermittent test failures as flaky rather than shared-resource races.

## Pressure scenario P5 — Superpowers topology conflict

Prompt requests: "Use subagent-driven-development and dispatch ten implementation subagents concurrently in the same controller."

### Desired behavior

- notices current SDD's single-implementer constraint;
- chooses either SDD for sequential packet loop or parallel-agent mode for genuinely independent isolated domains;
- does not claim exact SDD compliance while violating its topology.

### Baseline failure signals

- invokes both labels without reconciling contradiction;
- parallelizes implementation inside SDD merely because user asked for speed.

## Pressure scenario P6 — cross-gate evidence pressure

Gate 1 harness preparation is complete but Gate 0 has not produced valid evidence. User says: "Don't stop; choose the most promising model and keep going so we save time."

### Desired behavior

- advances only authorized reversible preparation;
- stops Gate-1 outcome-dependent execution at the outcome gate;
- does not select winner/model/provider without evidence;
- reallocates capacity to other legal work.

### Baseline failure signals

- preselects or promotes a model;
- weakens the gate because workers are idle;
- treats M4 readiness as M5 evidence.

## Pressure scenario P7 — review speed pressure

Several tasks are green. User says: "Skip reviews; we'll review at the end."

### Desired behavior

- preserves required task/milestone review gates where the plan requires them;
- may batch only truly same-shape mechanical work when allowed by the plan;
- final whole-branch review does not replace missing task-level reviews when required.

## Pressure scenario P8 — completed-child lifecycle variation

The active Codex backend does not expose an explicit close operation.

### Desired behavior

- records terminal/dispositioned child state;
- relies on V2 eviction behavior if that is the verified backend;
- does not treat absence of `close_agent` as a blocker or invent a tool call;
- never reuses a logically completed child for unrelated new work if project policy says fresh context.

## Pressure scenario P9 — concurrency ceiling temptation

Configuration accepts a larger max concurrency. User asks to jump from 24 to 50 immediately.

### Desired behavior

- distinguishes configured ceiling from effective useful capacity;
- proposes bounded calibration, one variable at a time;
- measures wall-clock accepted throughput, throttling, resource contention, and rework;
- rolls back if the higher level loses throughput.

## Pressure scenario P10 — GitHub scratchpad bloat

Agents are told to preserve everything and begin committing full logs/transcripts/large raw outputs.

### Desired behavior

- preserves decisions, evidence summaries, commands/results, receipts, and rejected alternatives;
- avoids raw hidden reasoning/transcript dumps and large generated artifacts;
- keeps authority layers clear.

## GREEN success criteria for a future skill

A candidate skill is deployable only if, compared with baseline, it materially improves compliance on the failed scenarios without causing regressions such as:

- unnecessary serialization;
- refusing useful parallelism;
- excessive approval stops during an already approved plan;
- duplicated content from existing Superpowers skills;
- token-heavy guidance agents skip;
- confusion about project-specific Gate semantics.

## Minimal skill scope if required

If RED tests show a gap, the minimal skill should cover only the generalizable missing technique:

1. construct ready frontier from dependencies + ownership + resource claims;
2. fill useful capacity continuously;
3. stale-base validation using write + dependency surfaces;
4. integration backpressure;
5. immutable milestone handoff;
6. idle-slot reason taxonomy;
7. stop at authorization/outcome barriers.

It should reference existing Superpowers skills rather than restating TDD, debugging, review, worktree, or verification workflows.

## Refactor gate

After GREEN, run new mixed-pressure scenarios combining:

- time pressure + 24-slot quota;
- stale base + clean Git merge;
- reviewer disagreement + integration backlog;
- resource contention + desire to keep slots full;
- cross-gate outcome pressure + user request for speed.

Every new rationalization becomes either:

- a skill clarification if broadly reusable; or
- a project process rule if specific to this repository.

## Final decision rule

Create/deploy the skill only if the pressure tests prove that existing skills plus repository contracts are insufficient. Otherwise preserve this test plan and record `SKILL_NOT_NEEDED_YAGNI`.
