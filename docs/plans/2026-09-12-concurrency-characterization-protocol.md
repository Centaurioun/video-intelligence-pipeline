# Concurrency Characterization Protocol — Before Raising Agent Limits

**Status:** planning-only protocol. Do not execute while Issue #12 is running.  
**Branch:** `planning/superpowers-orchestration-v2`

Purpose: determine the **actual useful and safe concurrency envelope** of the current Codex + local repository environment before changing child limits or launching 3–4 controllers.

This protocol measures separate bottlenecks instead of assuming that a configured thread count equals useful end-to-end throughput.

---

## 1. Preconditions

Run only after:

1. Issue #12 is terminal;
2. canonical `main == origin/main` is independently verified;
3. pre-multicontroller freeze/backup exists;
4. planning branch is reconciled to terminal main;
5. no production/gate execution is piggybacked onto this measurement;
6. user has authorized the multi-controller pilot process.

This characterization itself is read-only/planning except for controller-specific temporary Git branches/worktrees and durable measurement receipts.

---

## 2. Questions to answer

1. What is the observed effective child-thread capacity of one current Codex session?
2. What happens when two top-level Codex sessions are active simultaneously?
3. Is there an aggregate harness/account ceiling below the sum of per-session settings?
4. What throttle/failure behavior appears near the limit?
5. How much local CPU/RAM/IO contention comes from concurrent tests/FFmpeg rather than reasoning agents?
6. How much integration latency appears as candidate production increases?
7. At what point does added concurrency stop reducing accepted-milestone wall-clock time?

---

## 3. No-code canary class

The first capacity tests must not modify production code.

Canary tasks should be bounded, read-only, distinct questions with tiny durable memos, for example:

- inspect one documentation section and return one checksum/fact;
- verify one existing path exists;
- classify one independent test file's scope without editing it;
- inspect one isolated contract and record a one-line result.

Do not create duplicate meaningless agents merely to fill slots; the characterization can create distinct micro-canaries specifically for capacity measurement, clearly labeled as such.

Each canary records:

```text
controller_id
lane_id
spawn_time
observed_start_time
completion_time
effective_model
effective_reasoning
terminal_status
throttle_or_error
```

---

## 4. Stage A — effective configuration readback

Record sanitized current values for:

```text
[agents].enabled
[agents].default_subagent_model
[agents].default_subagent_reasoning_effort
[agents].max_concurrent_threads_per_session
[features.multi_agent_v2].enabled
[features.multi_agent_v2].max_concurrent_threads_per_session (if set)
[features.multi_agent_v2].expose_spawn_agent_model_overrides
[features.multi_agent_v2].wait_agent_enabled
```

Never record secrets/tokens.

Configuration is evidence of intended settings, not observed capacity.

---

## 5. Stage B — single-controller capacity ladder

Starting from the currently known stable setting, run read-only canary batches at increasing requested active counts.

Suggested sequence, adjusted to current verified config:

```text
4 → 8 → 12 → 16 → 20 → current configured ceiling
```

If the current ceiling is below a rung, stop at the ceiling. Do not modify configuration yet.

At each rung record:

- requested lanes;
- successfully active lanes;
- spawn failures;
- start latency;
- completion latency;
- observed model/reasoning metadata;
- lost/unreported children;
- need for manual intervention.

A rung is not “pass” merely because all agents eventually finish; note whether latency or error rate increases sharply.

---

## 6. Stage C — two-controller aggregate canary

Run two top-level Codex controller sessions concurrently, each with isolated controller worktree/branch and distinct read-only canary scopes.

Start conservatively:

```text
Controller A: 4 children
Controller B: 4 children
```

Then increase aggregate demand in steps while remaining under currently configured per-session ceilings:

```text
8 total → 16 total → 24 total → observed stable ceiling
```

Record whether:

- both sessions reach requested capacity;
- one starves/throttles the other;
- spawn failures are deterministic or transient;
- account/harness errors appear;
- effective model/reasoning changes unexpectedly.

Do not infer aggregate capacity from one session.

---

## 7. Stage D — local execution resource ladder

Remote reasoning capacity and local command capacity are separate.

Use synthetic/local-only commands representative of future work and run independent jobs at controlled concurrency.

Measure at least:

### Light Python/test class

Small focused pytest commands with unique worktrees/cache/temp roots.

### Heavy test class

Representative full relevant test suites.

### FFmpeg synthetic class

Only generated/synthetic fixture processing; no protected/real media.

For each class test concurrency levels such as:

```text
1 → 2 → 4 → 6 → 8
```

Stop increasing a class when p95 runtime, memory pressure, failures, or system responsiveness materially degrades.

Do not choose a universal number in advance; record the host-specific stable budget.

---

## 8. Stage E — Git/worktree mutation pressure

Measure the orchestration operations themselves:

- concurrent read-only Git commands;
- controller branch commits;
- isolated child worktree creation/removal;
- controller remote pushes;
- Portfolio Integrator fetch/verification.

Canonical main mutation remains serialized and is not load-tested with competing writers.

Record any lock/ref/worktree failures and their conditions.

If concurrent worktree churn is unstable, lower controller/child creation burst size even when agent capacity is higher.

---

## 9. Stage F — integration backpressure simulation

Before real multi-controller production execution, simulate a controller producing small candidate milestones faster than a Portfolio Integrator can verify them.

Measure:

```text
candidate_arrival_rate
candidate_disposition_rate
backlog_high_water
handoff_to_disposition_p50/p95
```

Validate that writer backpressure engages at the configured threshold and that spare capacity moves to review/planning rather than spawning more candidate writers.

---

## 10. Derived budgets

After characterization, write one portfolio capacity record:

```yaml
controller_budget: <observed safe count>
agent_thread_budget_global: <observed useful count>
agent_thread_budget_per_controller: <allocation rules>
candidate_writer_budget: <count>
heavy_local_exec_budget: <count>
ffmpeg_exec_budget: <count>
git_worktree_creation_burst: <count>
canonical_integration_budget: 1
network_budget: 0 unless separately authorized
```

These are runtime process settings, not permanent architecture invariants.

---

## 11. Promotion decision

Do not increase configured child limits merely because canaries spawn successfully.

Increase only if:

- useful ready work regularly exceeds current capacity;
- spawn/error/throttle behavior is acceptable;
- local heavy-exec budget can support expected workload;
- integration backlog remains bounded;
- pilot wall-clock time is expected to improve after rework/integration costs.

If a second controller already supplies enough aggregate concurrency, leave per-session child limits unchanged.

---

## 12. Capacity expansion sequence

Preferred expansion order:

1. keep existing per-session ceiling;
2. run 2-controller pilot;
3. allocate only 8–12 useful child lanes per controller initially;
4. measure accepted-milestone throughput;
5. if controller frontiers regularly saturate and the system is healthy, increase allocations within the existing ceiling;
6. only then consider increasing the configured per-session ceiling;
7. repeat characterization at the changed setting before 3–4 controller expansion.

This sequence avoids changing controller count and per-session limit at the same time, which would make failures difficult to attribute.

---

## 13. Stop conditions

Stop characterization and preserve evidence on:

- repeated lost child handoffs;
- effective child model/reasoning cannot be verified;
- account/harness throttling dominates runs;
- local host enters sustained memory/IO pressure;
- worktree/Git lock failures threaten state safety;
- any security/network behavior outside the authorized measurement scope;
- canonical branch divergence;
- measurement requires changing product code.

---

## 14. Receipt

Persist results under:

```text
docs/portfolio-runs/<portfolio_run_id>/concurrency-characterization.md
```

Include raw-count summaries and links to lane memos, but do not dump credentials or unnecessary full logs.

Final verdict:

```text
CONCURRENCY_CHARACTERIZED_READY_FOR_PILOT
```

or

```text
CONCURRENCY_CHARACTERIZATION_NEEDS_WORK
```

The verdict must name the recommended initial controller/child/local-exec budgets and the evidence supporting them.
