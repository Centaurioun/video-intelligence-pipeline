# Portfolio Orchestration Design Self-Review and Rulings

**Status:** planning-only self-review under the Superpowers brainstorming/design discipline. This does not activate the design.

## 1. Placeholder scan

The central design and planning templates intentionally contain placeholder tokens such as `<sha>`, `<run_id>`, and `<path>` because they are not executable controller packets yet.

**Ruling:** placeholders are permitted in DRAFT templates/spec examples, but **forbidden in any activated controller packet/Goal/implementation plan**. Final packet generation after Issue #12 must replace every required placeholder with literal values or fail preflight.

## 2. Internal consistency findings

### Finding SR-01 — candidate skill naming drift

Planning notes used both `rolling-frontier-controller` and `orchestrating-rolling-frontiers`.

**Ruling:** standardize the candidate reusable skill name to **`orchestrating-rolling-frontiers`**, matching the existing pressure-test plan and active-verb naming guidance. The custom-skill strategy has been updated. No skill exists yet.

### Finding SR-02 — controller isolation wording

Earlier design text often says controller `branch/worktree`; the second-pass gap audit finds separate controller **clones** safer for the first multi-controller pilot because they isolate Git administrative state.

**Ruling:** first pilot default is **one independent local clone per top-level controller**, with controller-local child worktrees. Worktree-only controller roots remain an alternative for later measurement, not the P0 default.

### Finding SR-03 — `finishing-a-development-branch` scope

Some draft packet language could imply every controller milestone invokes `finishing-a-development-branch`, whose workflow includes a human integration choice.

**Ruling:** routine controller milestones do **not** invoke final branch integration. They publish verified milestone SHAs/receipts. `finishing-a-development-branch` applies when a branch actually reaches a human integration/disposition boundary, primarily final Portfolio Integrator/PR work or an explicitly human-managed controller branch.

### Finding SR-04 — project skill dependency

Earlier Goals depended on a local `$video-intel-orchestrator`, but `.agents/` has been intentionally untracked and independent clones will not automatically contain it.

**Ruling:** multi-controller P0 must be operable from tracked repository authority + installed Superpowers without requiring the untracked project skill. The live skill is evaluated after Issue #12. If later made mandatory, its source/version/digest/distribution must be explicit for every controller.

### Finding SR-05 — exact toolchain portability

An ignored repo-local `.venv-gate0/` is not a portable controller artifact.

**Ruling:** controller clones create their own venvs offline from the verified exact Python 3.11.9 executable + verified local wheelhouse + `requirements/gate0.lock`; do not copy/move the existing venv as the default.

### Finding SR-06 — one-controller-per-gate oversimplification

Gate labels can hide shared write surfaces.

**Ruling:** controller partitioning is chosen by low write/shared-contract coupling. Gate-oriented controllers are preferred only when that partition is actually disjoint. Shared-contract work may receive a dedicated short-lived controller.

### Finding SR-07 — child lifecycle language

Repository history has used “close every child”; current Codex V2 guidance may expose no close operation and evict completed children automatically.

**Ruling:** durable rule is **terminalize/disposition immediately; explicitly close only when the verified harness exposes a close tool; never reuse a logically completed child for unrelated work when fresh-context policy applies.**

## 3. Scope check

The design is intentionally project-wide and spans multiple independent future subsystems. Therefore it must not become one monolithic implementation plan.

**Ruling:** after user approves the architectural design, `writing-plans` produces separate activation/controller plans, not one giant project implementation plan. At minimum separate:

1. portfolio/freeze/shared-contract activation plan;
2. controller P0 pilot plan;
3. each authorized Gate controller packet plan;
4. optional skill-evaluation plan if skill RED tests justify it.

## 4. Ambiguity check

### A. Aggregate concurrency

No fixed 48/50 guarantee exists.

**Resolution:** staged pilot budgets are targets/caps; actual usable capacity is measured. Per-session config acceptance is not sufficient proof of aggregate account/runtime throughput.

### B. Gate overlap

“Prepare later gates early” must not mean outcome-dependent execution.

**Resolution:** maturity model M0–M5 and task-level `AUTHORIZATION_GATED`/`OUTCOME_GATED` states remain authoritative.

### C. Controller branch durability

Subagent branches are local by default, but Portfolio Integrator in another clone must access controller milestones.

**Resolution:** controller milestone branches are a deliberate exception and may be pushed; child lane branches remain local unless separately needed for recovery.

### D. GitHub as scratchpad

“Save everything” must not mean raw transcript/log dumping.

**Resolution:** preserve decisions, alternatives, commands/results, concise evidence, receipts, and rejected ideas. Do not commit hidden reasoning, raw conversational transcripts, large test logs, model outputs, caches, binaries, media, or secrets.

## 5. Design still needing actual post-Issue-12 data

These cannot be finalized without guessing and therefore remain intentionally open until the running task ends:

- actual residual Gate-0 tasks/paths;
- exact shared-contract implementation paths after T02–T11;
- which later-gate preparations can reuse current Python/tooling without new dependency authorization;
- final two-controller pilot scope;
- current local `video-intel-orchestrator` contents and quality;
- measured baseline test durations/resource contention;
- exact active Codex build/backend and effective concurrency behavior at activation time.

## 6. Self-review verdict

**DESIGN COHERENT ENOUGH FOR USER REVIEW, NOT YET EXECUTION-READY.**

No new Codex Goal should be issued from these planning documents yet. The correct next transition is user review/approval of the architectural design. Even after approval, executable plans should wait for Issue #12 terminal reconciliation before exact task packets are generated.
