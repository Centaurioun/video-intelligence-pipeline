# Video Intelligence Pipeline — Orchestration Design & Next Plan

**Document role:** condensed repository-level orientation to the current preferred orchestration and execution sequencing  
**Update frequency:** only after material orchestration/design changes  
**Last refreshed:** 2026-09-13  
**Execution authority:** none created by this document

---

## 1. Current Preferred Orchestration

The preferred orchestration model remains:

# Hierarchical Continuous Parallelism

The objective is minimum wall-clock time to accepted/certified milestones while preserving correctness, evidence discipline, Git recoverability, exclusive ownership, and authorization boundaries.

Core concepts:

- explicit task/Gate decomposition;
- continuous rolling-frontier scheduling;
- exclusive writer ownership;
- immutable candidate/milestone SHAs;
- durable Git-backed ledgers, receipts, and lane memos;
- multiple top-level controllers only for genuinely disjoint scopes;
- controlled integration;
- stale-base detection;
- adaptive rather than quota-driven concurrency;
- bounded remediation/certification.

Optimize accepted milestone throughput, not visible agent count.

---

## 2. Rolling-Frontier Scheduling

Preferred behavior:

`completed handoff`
→ `verify/disposition`
→ `integrate when dependency-safe`
→ `recompute READY frontier`
→ `immediately dispatch newly unblocked useful work`

Do not wait for unrelated slow work merely to preserve coarse waves.

A barrier exists only for a real dependency, shared-contract freeze, canonical-state requirement, resource conflict, or certification boundary.

READY is dependency-materialized, not merely path-nonconflicting. For behavior-changing work, required RED evidence is a hard prerequisite.

---

## 3. Superpowers Routing

Use Superpowers by trigger:

- architecture/interface design → `brainstorming`;
- approved design → `writing-plans`;
- isolated implementation → `using-git-worktrees`;
- genuinely independent work → `dispatching-parallel-agents`;
- focused/coupled plan execution → `subagent-driven-development` where appropriate;
- behavior change → `test-driven-development`;
- unexpected failure → `systematic-debugging`;
- candidate completion → `requesting-code-review`;
- incoming review feedback → `receiving-code-review`;
- completion claim → `verification-before-completion`;
- skill creation/editing → `writing-skills`.

Do not invoke skills merely because they exist.

---

## 4. Validated Controller Topology

Pilot 1 is complete.

Current orchestration topology:

`KEEP_2_CONTROLLERS`

The two-controller pilot demonstrated useful controlled parallelism; no three-/four-controller expansion is currently required.

Future expansion remains evidence-dependent. Add controllers only when measured accepted-milestone throughput justifies the additional integration/stale-base complexity.

Repository subagent work remains governed by `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, including Luna Medium child-model policy, isolated worktrees, exclusive candidate-write paths, durable lane memos, compact handoffs, explicit disposition, and bounded certification.

---

## 5. Concurrency Strategy

Do not equate reasoning-agent concurrency with heavy local execution concurrency.

Characterize separately:

- child-agent capacity;
- candidate-writer capacity;
- pytest/heavy local-process contention;
- FFmpeg/model contention;
- Git/worktree contention;
- integration throughput;
- stale/rework rate;
- host memory/thermal constraints.

Use the highest safe useful concurrency supported by the dependency graph. Do not manufacture duplicate work to occupy slots.

For real model/runtime execution, concurrency must additionally be justified by measured resource evidence rather than reasoning-agent capacity.

---

## 6. Task Packets and Authority

Substantial execution work should be defined in durable task packets/plans binding at least:

- objective and non-objectives;
- design/plan/authorization state;
- hard/soft dependencies;
- exact immutable dependency receipts/SHAs;
- exclusive write paths;
- resource leases;
- Superpowers routing;
- RED/GREEN expectations;
- review scope;
- forbidden side effects;
- evidence paths;
- terminal dispositions.

Authority order remains:

`explicit user authorization > governing specification/design > implementation plan > task packet > controller ruling > child implementation choice`

Lower layers never widen higher-layer authorization.

---

## 7. Integration and Closeout

The main/controller agent is the sole integrator for its run.

Candidate-write lane completion is not acceptance. Every lane must be verified and dispositioned as `INTEGRATED`, `REJECTED`, or `PARKED` before cleanup.

Closeout must distinguish:

- `CERTIFIED_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA`;
- `REMOTE_DURABILITY`.

A bookkeeping/documentation commit must not be described as if substantive certification ran on that later SHA.

Use parallel certification from one frozen integrated SHA where certification is actually reachable. If a hard prerequisite blocks the candidate before certification, do not dispatch ceremonial certifiers solely to produce PASS/FAIL labels.

---

## 8. Current Platform Execution Architecture

The approved execution direction is now native Apple-Silicon macOS.

Governing design:

`design/native-macos-gate0-execution-20260913@09df2c82e860dbe9f6137471fe98b523b43026c8`

Current execution profiles:

```text
Gate-0 scientific core
        |
        +-- macos_native_dev_cpu_v1
        |      Stage A only; synthetic/non-protected; unsandboxed feasibility
        |
        +-- macos_app_sandbox_v1
        |      Stage B candidate; not yet implemented/executed
        |
        +-- linux_bwrap_v1
               frozen dormant portability backend
```

The Linux/bwrap line remains preserved historical/portability evidence. It is no longer the active product execution target.

Scientific invariants remain unchanged: source-native PTS/timebase, no VFR `seconds × nominal FPS` frame identity, frozen model/runtime/config identity before scoring, deterministic ranking, provenance, evidence classes, no provider/cloud fallback, and hard separation between semantic candidates and exact edit boundaries.

---

## 9. Latest Stage-A Result

Stage-A implementation evidence:

`implementation/macos-stage-a-20260913@5cf695b47ba03f96984ac955950d57c012b9cef6`

Terminal disposition:

`STAGE_A_NATIVE_MACOS_CPU_FEASIBILITY_BLOCKED`

Primary blocker:

`BLOCKED_NATIVE_PYTHON_3119`

The blocker occurred before creation of an accepted Stage-A Python environment/dependency lock, real SigLIP load, harness, clean-process repeat, resource measurement, or certification candidate.

This is a runtime/interpreter-resolution blocker, not a negative scientific Gate-0 result.

Detailed independent reconciliation:

`docs/audits/2026-09-13-post-stage-a-blocked-reconciliation.md`

---

## 10. Current Sequencing

The immediate dependency chain is now:

`Stage-A BLOCKED on interpreter constraint`
→ `narrow interpreter-resolution design/research spike`
→ `explicit user approval of interpreter decision`
→ `bounded Stage-A continuation plan/execution`
→ `independent Stage-A evidence reconciliation`
→ `Stage-B App Sandbox planning only if Stage A becomes eligible`
→ `separate Stage-B authorization/execution`
→ `later scored/protected Gate-0 activation decision`

The next spike must first decide whether to:

- preserve exact Python 3.11.9 through an attributable non-root user-space distribution; or
- revise Stage A to a defensible native Python version such as the already-observed uv-managed CPython 3.11.15, with compatibility/provenance evidence.

Do not silently substitute interpreters, use sudo to force the old path, begin Stage B, or access protected media.

Issue #17 remains inactive.

---

## 11. Planning / Decision History

Detailed historical orchestration planning remains preserved primarily on:

`planning/superpowers-orchestration-v2`

Native-macOS design/planning lives on:

- `design/native-macos-gate0-execution-20260913`;
- `planning/native-macos-gate0-execution-20260913`.

Preservation refs:

- `archive/linux-bwrap-pre-macos-pivot-20260913`;
- `archive/macos-native-pivot-base-20260913`.

Do not rewrite or delete rejected alternatives or historical Linux evidence merely because the active direction changed.

For exact current blockers, authorizations, SHAs, and `NOT_OBSERVED` state, always read `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` first.
