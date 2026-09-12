# Brainstorming Record — Superpowers + Multi-Controller Project Execution

**Status:** architectural brainstorming record only; not an implementation authorization and not active for the currently running Issue #12.  
**Planning branch:** `planning/continuous-parallelism-v1`  
**Classification:** **ARCHITECTURAL** under `superpowers:brainstorming` because this changes project execution topology, controller boundaries, skill routing, shared contracts, and future Gate 1–3 preparation.  
**User objective:** minimize wall-clock time by combining multiple Codex controller instances with each controller's own useful Luna Medium subagent pool, while keeping all durable work in Git and avoiding repeated rediscovery.

## 1. Inputs reviewed

This brainstorming pass considers:

- the existing continuous-parallelism and multi-controller planning documents on this branch;
- current repository process contracts (`AGENTS.md`, `SUBAGENT_LANE_PROTOCOL.md`, Gate-0 plans and architecture decisions);
- current Superpowers skills: `using-superpowers`, `brainstorming`, `writing-plans`, `dispatching-parallel-agents`, `subagent-driven-development`, `using-git-worktrees`, `test-driven-development`, `systematic-debugging`, `requesting-code-review`, `receiving-code-review`, `verification-before-completion`, `executing-plans`, and `finishing-a-development-branch`;
- `superpowers:writing-skills` and plugin-eval guidance for any future Codex skill creation/evaluation;
- Codex's current multi-agent configuration surface, where concurrency is configured per session and actual usable aggregate capacity must be measured rather than assumed.

## 2. Non-negotiable interpretation of the user's intent

The intended system is not “always run 50 agents.” It is:

> **Run multiple isolated Codex controllers concurrently; within each controller keep the authorized, dependency-safe frontier continuously saturated; persist every child/controller result to Git; let one portfolio integrator own canonical acceptance; expand concurrency only when measured throughput improves and rework remains controlled.**

The user explicitly prefers planning now while the current Codex task continues, then activation only after that task reaches a terminal state and the new plan is reviewed.

## 3. Three approaches considered

### Approach A — One Codex controller, larger child pool

One Codex owns the entire remaining project and may spawn a larger number of children.

**Advantages**
- simplest canonical state;
- lowest cross-controller coordination cost;
- one ledger and one integration queue.

**Weaknesses**
- controller itself becomes the bottleneck;
- a single context/session owns every gate;
- a high per-session thread count can create more integration debt without increasing useful throughput;
- less fault containment if the controller stalls.

**Disposition:** retain as fallback, not preferred for project-wide throughput.

### Approach B — Gate-oriented controllers + one portfolio integrator (**recommended**)

Separate Codex instances own bounded controller branches (Gate 0, Gate 1 preparation, Gate 2 preparation, Gate 3 preparation, or another non-overlapping controller partition). Each controller uses its own Luna Medium child pool and rolling frontier. One portfolio integrator alone promotes accepted milestone SHAs into canonical `main`.

**Advantages**
- parallelism exists at two levels: controller and child;
- failure in one controller does not stop unrelated work;
- each controller keeps a smaller, clearer context;
- branches and milestone SHAs provide natural rollback and provenance;
- aggregate useful concurrency can exceed one session's limit without forcing one controller to coordinate every child.

**Weaknesses**
- shared contract ownership must be explicit;
- controllers can become stale relative to canonical main;
- integration can become the global bottleneck;
- authorization and outcome gates must be represented centrally.

**Disposition:** recommended topology, subject to a two-controller pilot first.

### Approach C — Multiple controllers all integrate directly into `main`

Every controller independently rebases/merges/pushes canonical state.

**Advantages**
- superficially simple;
- potentially fast when changes never overlap.

**Weaknesses**
- race conditions and remote advancement become routine;
- semantic conflicts can pass Git's textual merge checks;
- canonical SHA changes under active controllers unpredictably;
- testing evidence becomes hard to bind to the exact integrated tree;
- contradicts the repository's sole-main-integrator discipline.

**Disposition:** **REJECTED**.

## 4. Recommended design

### 4.1 Portfolio Integrator

One controller role is the sole canonical integrator. It owns:

- canonical `main` synchronization;
- global authorization matrix;
- shared-contract ownership registry;
- controller milestone intake;
- stale-base/intersection checks;
- cross-controller integration ordering;
- whole-project verification snapshots;
- final backup/freeze receipts.

It does **not** implement arbitrary gate code merely because it can; its primary job is coordination, verification, and acceptance.

### 4.2 Gate/Domain Controllers

Each controller owns a dedicated branch and durable run directory. A controller may run many child lanes, but it never writes directly to canonical `main`.

Each controller must publish immutable milestone receipts containing at least:

```text
controller_id
controller_branch
base_main_sha
milestone_sha
scope/gate
maturity_state
authorization_state
shared_contract_epoch
changed_paths
dependency_paths
test/verification evidence
open blockers
child-lane ledger path
```

The portfolio integrator evaluates the exact milestone SHA, not “whatever is currently at branch head.” The controller can continue working after publishing a milestone.

### 4.3 Shared Contract Registry

Cross-gate interfaces (identity, evidence classes, time domains, policy, artifact/provenance envelopes, source-preservation invariants) are shared contract surfaces. Exactly one owner/epoch exists for each surface.

A gate controller may consume a shared contract but may not silently redefine it. A proposed shared-contract change becomes a separate controller task and forces affected candidate milestones to revalidate.

### 4.4 Rolling Frontier Within Each Controller

Each controller uses continuous refill rather than coarse global waves:

```text
ready frontier → spawn useful independent children
child finishes → verify memo/commit → disposition → close/inactivate
candidate becomes safe → integrate to controller branch
recompute DAG → immediately fill newly ready slots
```

A barrier is used only for a true `ALL_OF` dependency, a shared-contract epoch change, or a certification snapshot.

## 5. Superpowers integration — important compatibility findings

### 5.1 `brainstorming`

Use for genuinely architectural/new-behavior decisions before design or contract changes. Do **not** invoke it before every mechanical implementation task after an approved spec/plan exists; that would reopen settled design and destroy throughput.

### 5.2 `writing-plans`

Use after an approved design/spec to generate task-sized plans with exact files, interfaces, tests, and TDD steps. The plan must be decomposed until each task has its own reviewable/testable deliverable.

### 5.3 `dispatching-parallel-agents`

This is the correct Superpowers primitive for controller-level independent lanes. One agent per independent problem/ownership domain; dispatch all independent work concurrently; never create duplicate work to fill seats.

### 5.4 `subagent-driven-development`

**Conflict discovered:** the current skill explicitly says never dispatch multiple implementation subagents in parallel. That rule conflicts with the repository's explicit parallel-writer design when writers have disjoint ownership.

Resolution:

- do **not** use `subagent-driven-development` as the top-level controller scheduler for the multi-controller architecture;
- preserve useful SDD patterns: fresh task context, task briefs, report files, durable ledgers, task review packages, bounded fix loops, and final broad review;
- use SDD directly only for a task whose implementation is intentionally single-writer/serial;
- at controller level, the user-approved repository process plus `dispatching-parallel-agents` controls independent concurrent writers.

This avoids an instruction conflict that could silently collapse concurrency back to one implementer at a time.

### 5.5 `test-driven-development`

Mandatory for every behavior change. Tests and implementation may be different parallel lanes only when the target interface and expected behavior are already frozen; otherwise test writers would speculate against unstable contracts.

### 5.6 `systematic-debugging`

Triggered by any unexpected test/build/runtime/integration failure before fixes. Controller prompts must route failures through root-cause evidence rather than speculative patching.

### 5.7 Review skills

- `requesting-code-review`: fresh review after a task/milestone becomes reviewable and before portfolio acceptance.
- `receiving-code-review`: evaluate reviewer findings against the actual code/spec before blindly implementing them.
- rolling review is allowed, but final cross-controller certification remains one frozen-state barrier.

### 5.8 `verification-before-completion`

Mandatory before any controller claims a task/milestone/gate state, and again before portfolio integration. Agent reports alone are never completion evidence.

### 5.9 Worktree and branch skills

`using-git-worktrees` applies before controller/lane implementation when isolation is not already supplied by the harness. Never create nested/phantom worktrees when the host already owns isolation.

`finishing-a-development-branch` is not the normal gate-controller handoff mechanism because controllers are not authorized to choose canonical integration. Controllers finish with a verified candidate milestone receipt; the portfolio integrator/user owns the final merge/push decision.

## 6. Skill creation strategy

`superpowers:writing-skills` says project-specific conventions normally belong in project instructions rather than a proliferation of skills. It also requires RED→GREEN→REFACTOR pressure testing for every new or edited skill.

Therefore:

1. **Do not create one skill per Gate by default.** Gate-specific facts belong in versioned gate playbooks/specs/task files.
2. Prefer one repository orchestration skill only if observed controller failures show a reusable behavioral gap not cleanly enforced by `AGENTS.md`/protocols/scripts.
3. Before editing the existing local `video-intel-orchestrator` skill, inspect/evaluate its live contents after Issue #12 ends. Its currently untracked local state must not be guessed from memory.
4. If a skill change is justified, run baseline pressure scenarios **without** the change, document failure, write the minimal skill update, rerun pressure scenarios, then evaluate with plugin-eval.
5. Mechanical invariants (ownership overlap, stale-base intersection, ledger shape, artifact count, authorization matrix) should be scripts/verifiers where possible, not prose skills.

Candidate future skill, only if RED evidence justifies it:

`rolling-frontier-controller` — a reusable process technique for continuously saturated independent-task scheduling with integration backpressure and stale-base checks.

Gate-specific controller instructions remain documents/prompts, not separate skills.

## 7. Concurrency model

Codex exposes per-session multi-agent concurrency configuration, but this does not prove an account-wide aggregate capacity or useful throughput level. Therefore aggregate concurrency is an empirical control variable.

Recommended progression:

```text
Pilot:       2 controllers × ~8–12 useful children = ~16–24
Expansion 1: 3 controllers × ~8–12             = ~24–36
Expansion 2: 4 controllers × ~10–12            = ~40–48
```

Do not immediately configure 50 children per controller. Increase per-session caps only after telemetry shows that child scarcity, rather than integration/test/resource contention, is the actual bottleneck.

## 8. Backup/freeze before activation

Immediately before the first multi-controller pilot (not during the currently running task), create a recovery boundary containing:

1. exact canonical SHA;
2. immutable-policy annotated freeze tag;
3. off-repo `git bundle --all`;
4. bundle verification output;
5. SHA-256 of the bundle;
6. manifest committed to the repository after the backup exists;
7. list of preserved untracked/local-only surfaces that are intentionally outside the bundle.

No experiment begins until recovery from that bundle is demonstrably possible in principle and the canonical SHA is recorded.

## 9. Pilot success/failure criteria

The pilot is successful only if multi-controller execution improves wall-clock progress without materially increasing rework or integration failure.

Track:

- useful saturation;
- controller and child active counts;
- ready frontier size;
- candidate integration backlog;
- child/controller completion→disposition latency;
- stale-base revalidation rate;
- merge/rework/rejection rate;
- full-suite/test contention;
- critical-path elapsed time;
- controller crash/recovery events;
- authorization/outcome-gated idle time.

Abort or scale down when any of the following persists:

- integration backlog grows monotonically across two measurement windows;
- stale/rework rate exceeds the agreed pilot threshold;
- shared-contract collisions become frequent;
- resource contention makes tests slower enough to erase parallelism gains;
- controller state recovery from Git becomes unreliable;
- authorization boundaries become ambiguous.

## 10. Brainstorming outcome

**Recommended:** proceed toward Approach B, but remain in planning mode until Issue #12 is terminal and the user approves the reconciled design.

**Do not yet:** raise concurrency limits, modify live Superpowers/project skills, authorize Gate 1–3 execution, start controllers, merge this planning branch, or alter the running Issue #12.

The next planning pass should convert this brainstorming record into a reviewed controller task standard, Superpowers skill-routing matrix, pilot protocol, and explicit rejected/deferred decision ledger. Only after the user approves that design should `superpowers:writing-plans` be used for executable implementation/orchestration plans.
