# Six-Cycle Refinement — Continuous Parallelism / Rolling Frontier

**Status:** planning-only process proposal; **NOT ACTIVE for Issue #12** and not an authorization for Gate 1–3 implementation.  
**Planning branch:** `planning/continuous-parallelism-v1`  
**Planning base:** `0c557d38723d953c6ef6091d1b141d18ab669d89`  
**User intent:** after the current Gate-0 task reaches a terminal state, minimize wall-clock time by keeping as many genuinely useful Luna Medium subagents active as the dependency graph safely permits, rather than waiting for coarse serial waves or finishing every gate to 100% before doing any reversible preparation for later work.

## Source constraints used in this refinement

This refinement is grounded in the current repository contracts rather than treating concurrency as unconstrained:

- `AGENTS.md` already requires parallel-first orchestration, up to 24 useful lanes when genuinely independent work exists, exclusive writer ownership, durable handoffs, aggressive closure, and bounded convergence.
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` currently describes wave-oriented frozen-SHA orchestration and sole-main-agent canonical integration.
- `docs/plans/2026-09-12-gate0-implementation.md` contains real dependency edges inside Gate 0; several T-cards cannot be made simultaneously writable merely by adding agents.
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md` defines four gates. Gate 1 actual benchmark promotion requires a valid Gate 0 and preregistration; Gate 2 actual scale mechanisms require a measured capacity/recovery deficit; Gate 3 is an independent editing/QC branch and is not dependent on archive scale.
- Current user authorization remains Gate-0 local/synthetic only. This document may plan later overlap but does not authorize it.

---

## Cycle 1 — Intent fidelity and feasibility

### Problem in the raw idea

The raw formulation can be misread as "always run 20–24 agents" or "split one file among 20 writers." That would optimize visible agent count rather than elapsed time and would increase merge conflict, stale assumptions, and main-agent integration load.

### Refinement

Replace the numerical target with a stronger objective:

> **Continuously saturate all dependency-safe useful work up to the configured concurrency ceiling. Never manufacture duplicate work just to fill slots.**

The target metric is therefore not active-agent count. It is whether a ready, non-conflicting, authorized work item existed while a slot remained idle.

### Result

The user's idea is feasible and desirable, but "24 agents" becomes a capacity ceiling, not a quota. A task with only five genuinely independent surfaces should run five; a task with twenty should run twenty.

---

## Cycle 2 — Dependency correctness: replace coarse waves with a rolling frontier

### Problem in the current process

The existing repository process is parallel-first, but it is still written primarily in coarse waves:

`freeze SHA → spawn wave → wait → integrate → review → next wave`.

This introduces avoidable barrier time. If one child is slow, unrelated completed work can sit idle even when its integration would unlock new work.

### Refinement

Adopt an event-driven **rolling-frontier scheduler**:

1. Maintain an explicit DAG of tasks/subtasks and exclusive write ownership.
2. Compute the current ready frontier.
3. Fill available slots with the highest-value ready work.
4. When any child finishes, immediately verify/persist/close it.
5. Integrate it as soon as dependency-safe instead of waiting for unrelated siblings.
6. Recompute the frontier immediately.
7. Spawn newly unblocked work while older unrelated lanes continue.

A barrier is allowed only for a true `ALL_OF` dependency, a shared canonical write boundary, or a certification snapshot.

### Multi-epoch rule

Rolling execution means active lanes may belong to different **epochs** rather than one global wave. Each lane still has an exact immutable `base_sha`. New work may start from a newer canonical SHA while unrelated older lanes continue from an earlier SHA.

To preserve correctness, every candidate-write lane must also declare:

- `dependency_paths` / read-contract surface;
- exclusive `write_paths`;
- exact `base_sha`.

Before accepting a stale-base candidate, the main agent checks whether canonical changes since `base_sha` intersect either its dependency paths or write paths. If yes, the candidate is not blindly integrated; it must be revalidated/rebased/respawned. If no relevant intersection exists, the lane can remain valid despite unrelated main advancement.

### Result

The process becomes continuously parallel without discarding frozen-SHA evidence or single-writer canonical integration.

---

## Cycle 3 — Decomposition quality: parallelize one task without corrupting ownership

### Problem

A large T-card can appear serial because its production implementation is concentrated in a few files. Splitting those same files among many writers is unsafe, but leaving the remaining capacity idle is also wasteful.

### Refinement

Decompose by **independent ownership/evidence surface**, not arbitrary line ranges. A large task can often expose concurrent lanes such as:

- core implementation writer(s) with disjoint files;
- synthetic fixture families;
- negative/error-case fixtures;
- golden oracles;
- property/determinism tests;
- security/policy tests;
- static/schema consistency checks;
- independent review scopes;
- documentation/receipt preparation;
- next-frontier planning/research that does not depend on unfinished behavior.

Rules:

- no two active candidate writers own the same path;
- tests may be written in parallel only when their paths and expected interfaces are already frozen;
- review-only lanes may inspect overlapping code but must ask distinct questions;
- speculative code against an unfrozen interface is prohibited;
- the main agent remains the sole canonical integrator.

### Result

Even when only 2–4 production writers are safe, total useful concurrency can often be much higher by using the remaining slots for fixtures, oracles, negative cases, reviews, and next-ready preparation.

---

## Cycle 4 — Cross-gate overlap: coarse-to-fine progress without violating promotion gates

### Problem in the raw idea

The user correctly wants to avoid the pattern `Gate 0 = 100% → Gate 1 = 100% → Gate 2 = 100% → Gate 3`. But the gates do not all have the same dependency semantics. Starting outcome-dependent work early would pre-decide evidence that does not yet exist.

### Refinement

Classify later-gate work into two categories:

### A. Reversible preparatory work

Potentially overlap-able after separate explicit authorization:

- protocol/spec drafting;
- interface contracts;
- synthetic fixture design;
- fake/provider-neutral seams;
- benchmark harness scaffolding;
- failure-injection harnesses;
- static validators;
- test/oracle preparation;
- documentation and acceptance matrices.

This work may move a later gate substantially toward implementation readiness without claiming its outcome.

### B. Outcome-gated work

Must wait for prerequisite evidence:

- **Gate 1 actual benchmark execution / winner or capability choice:** waits for a valid Gate-0 result plus preregistration.
- **Gate 2 actual scale/resume infrastructure adoption:** waits for a measured capacity/recovery deficit proving a mechanism is needed.
- any provider/model winner selection, production promotion, real-archive run, or policy decision requiring prior evidence.

### Gate 3 special case

The architecture explicitly treats Gate 3 editing/QC as an independent branch not dependent on archive scale. Therefore, after separate authorization and once its timing/evidence interfaces are stable, substantial **synthetic Gate-3 preparation** can overlap with Gate-1/2 work. Actual source-native editing/render/QC execution remains separately gated.

### Result

The project may use a **coarse-to-fine portfolio strategy**: push several independent future surfaces to high preparatory maturity (for example 60–85%) while preserving hard evidence gates for the final outcome-dependent portion.

Current Issue #12 is excluded from this overlap: Gate 1–3 remain unauthorized until a later explicit user approval.

---

## Cycle 5 — Throughput bottlenecks, backpressure, and failure containment

### Problem

Twenty fast children can make the **main integrator** the bottleneck. If candidate handoffs accumulate faster than the main agent can verify, integrate, run tests, and close lanes, more writers can increase wall-clock time rather than reduce it.

### Refinement

Add adaptive backpressure.

Define:

- `active_lanes`: currently running children;
- `ready_frontier`: authorized dependency-safe work;
- `integration_backlog`: completed candidate handoffs awaiting canonical disposition;
- `review_backlog`: integrated slices awaiting required review;
- `max_concurrency`: current harness limit.

Default writer backpressure threshold:

`integration_backlog_limit = min(6, ceil(max_concurrency / 4))`

For a 24-slot pool this is six pending candidate handoffs. This number is a process default, not an architecture invariant, and should be tuned from observed throughput.

When the integration backlog reaches the limit:

- stop spawning additional candidate writers temporarily;
- continue using free slots for review-only, tests/oracles that cannot conflict, deterministic checks, and next-frontier planning;
- drain canonical integration and reopen writer capacity as soon as backlog falls.

Prioritize ready work by critical-path value, not FIFO alone:

1. tasks that unlock the largest number/longest chain of descendants;
2. blockers on the current critical path;
3. independent high-value implementation;
4. tests/reviews/oracles supporting imminent integration;
5. reversible future preparation.

### Result

The scheduler optimizes total elapsed time while preventing a 24-agent fan-out from overwhelming the single canonical integrator.

---

## Cycle 6 — Verification, observability, and an executable operating policy

### Problem

"Use maximum parallelism" is too vague to audit. Without observability, the process can silently revert to one-or-two-at-a-time behavior or, conversely, create unsafe duplicate work.

### Refinement

Every substantial multi-agent run should persist scheduler state in the run ledger:

- configured concurrency ceiling;
- active lane count by role (`writer`, `test/oracle`, `review`, `planning`, `certification`);
- ready frontier size;
- integration backlog;
- each lane's base epoch/SHA, dependency paths, and write paths;
- every idle slot reason.

Idle-slot reason must be one of:

- `NO_READY_WORK` — DAG genuinely provides no additional safe work;
- `WRITE_CONFLICT` — candidate ownership prevents another writer;
- `AUTHORIZATION_GATED` — useful work exists but current user/gate authorization forbids it;
- `INTEGRATION_BACKPRESSURE` — new writers intentionally throttled while integration drains;
- `UNDER_DECOMPOSED` — useful work exists but has not yet been partitioned enough.

`UNDER_DECOMPOSED` requires the main agent to attempt a further decomposition before accepting idle capacity.

Primary process metric:

> **Useful saturation = active useful lanes / min(max_concurrency, ready authorized non-conflicting work).**

Secondary metrics:

- critical-path elapsed time;
- median child handoff-to-disposition latency;
- integration backlog high-water mark;
- percentage of idle capacity by reason;
- rework caused by stale-base dependency intersection;
- reviewer/remediation generations per integrated slice.

### Final refined policy

1. Continuous rolling frontier is the default after the current Issue #12 reaches a terminal state and the policy is explicitly activated.
2. Barrier-based waves become the exception, not the default.
3. Up to 24 Luna Medium children may be used whenever 24 genuinely useful independent lanes exist.
4. Completed lanes are persisted, dispositioned, closed, and replaced immediately when new ready work exists.
5. Same-file concurrent writing remains prohibited.
6. Multi-epoch active lanes are allowed only with exact base/dependency/write metadata and stale-base intersection checks.
7. Main-agent integration backpressure prevents uncontrolled writer fan-out.
8. Later gates may overlap only in reversible/preparatory work after separate explicit authorization; outcome-gated decisions still wait for required evidence.
9. Gate 1 actual benchmark remains gated on valid Gate 0 + preregistration; Gate 2 actual infrastructure remains gated on measured deficit; Gate 3 preparatory work can be independently overlapped when separately authorized.
10. TDD, no-egress/security, evidence provenance, bounded convergence, durable lane memory, and final certification remain unchanged.

## Six-cycle verdict

**ACCEPT WITH REFINEMENTS.**

The user's core idea is technically sound and should become the default project execution strategy after the current task. The strongest version is not "always launch 24 agents" but **continuous, measured saturation of the authorized dependency-safe frontier**, combined with multi-epoch stale-base checks, exclusive writer ownership, integration backpressure, and cross-gate preparatory overlap that never bypasses evidence gates.
