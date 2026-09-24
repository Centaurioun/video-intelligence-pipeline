# Hierarchical Throughput / Mandatory Parallel Execution — Design v1

**Status:** OWNER-APPROVED DESIGN, PENDING POLICY IMPLEMENTATION  
**Date:** 2026-09-24  
**Scope:** repository-wide execution/orchestration policy for portfolio roots and root-owned subagents  
**Primary optimization objective:** minimize total project wall-clock time while preserving authority, dependency, ownership, evidence, and resource-safety constraints.

## 1. Problem

The repository already describes:

- multiple concurrent Codex/DeepSeek root sessions when the portfolio DAG permits;
- rolling-frontier scheduling;
- heavy useful subagent use;
- disjoint writer ownership;
- adaptive concurrency;
- immediate refill of READY work.

However the current policy surface is internally permissive enough that an agent can legally remain at one or two children for long periods:

- `AGENTS.md` recommends roughly 12–24 useful active children for broad milestones;
- the throughput protocol still states that there is **no mandatory child count**;
- resource-policy v4 still describes reasoning-subagent concurrency as adaptive with `fixed_quota: false`;
- portfolio-level root concurrency is described as approximately four roots but is not expressed as a mandatory work-conserving target.

The observable consequence is severe under-utilization of available agent capacity even when useful independent work exists.

The owner’s objective is not maximizing visible agent count for its own sake. The objective is to **finish the project as quickly as safely possible**.

Therefore the policy must optimize **hierarchical wall-clock throughput**:

1. multiple dependency-safe Codex root instances execute concurrently at portfolio level; and
2. each broad root itself maintains a mandatory rolling frontier of useful subagents.

## 2. Core design

The execution model becomes two-level hierarchical parallelism:

```text
PORTFOLIO CONTROLLER
│
├── CODEX ROOT A
│   └── rolling useful subagent frontier
├── CODEX ROOT B
│   └── rolling useful subagent frontier
├── CODEX ROOT C
│   └── rolling useful subagent frontier
└── CODEX ROOT D
    └── rolling useful subagent frontier

          ↓
controlled convergence
          ↓
protected canonical main
```

The repository continues to forbid duplicate work, overlapping writers, unauthorized scope widening, and unsafe heavy-resource fan-out.

Parallelism is mandatory where useful work exists.

## 3. Portfolio-level root concurrency

### 3.1 Normal target

The portfolio controller targets:

```text
TARGET_ACTIVE_SUBSTANTIVE_ROOTS = 4
```

when four dependency-safe substantive fronts exist.

This is a work-conserving target, not permission to invent roots.

### 3.2 Required active root count

At any scheduling point:

```text
required_active_roots =
    min(
        TARGET_ACTIVE_SUBSTANTIVE_ROOTS,
        proven_dependency_safe_ready_roots
    )
```

If the number of active substantive roots is below `required_active_roots`, the controller must refill the portfolio frontier promptly.

### 3.3 Root replacement

When a root:

- completes;
- becomes genuinely blocked;
- becomes dependency-parked;
- reaches a terminal state;

the controller recomputes the portfolio DAG and launches the next READY dependency-safe root without waiting for an artificial batch boundary.

This is **rolling portfolio replacement**.

### 3.4 Low-root exception

A lower active-root count is valid only when the controller can show that fewer than four dependency-safe substantive roots currently exist.

A vague statement such as “only one thing is ready” is insufficient if the portfolio can be decomposed into independent roots.

The durable scheduler state must identify the exact dependency/authority reason.

## 4. Per-root child concurrency

### 4.1 Parallelism classes

Each substantive root performs a mandatory parallelization preflight and classifies its useful parallel capacity:

- `ATOMIC_SERIAL`
- `BOUNDED_PARALLEL`
- `BROAD_PARALLEL`

#### ATOMIC_SERIAL

Only valid when no useful independent writer, read-only, verifier, test, preparation, debugging, or integration-analysis lane exists.

#### BOUNDED_PARALLEL

Useful parallel capacity exists but is fewer than ten active useful lanes.

The root must saturate all demonstrated useful capacity.

#### BROAD_PARALLEL

Ten or more distinct useful lanes exist.

The mandatory steady-state child policy applies.

### 4.2 Broad-root mandatory floor

For `BROAD_PARALLEL` roots:

```text
MIN_ACTIVE_USEFUL_CHILDREN = 10
TARGET_ACTIVE_USEFUL_CHILDREN = 16
PREFERRED_HIGH_WATER = 24
```

If harness-safe useful capacity exceeds 24, the root may use more than 24 children.

Twenty-four is a preferred high-water mark, not a hard ceiling.

### 4.3 Required active child count

At a scheduling point:

```text
required_active_children =
    min(
        MIN_ACTIVE_USEFUL_CHILDREN,
        proven_max_useful_parallelism
    )
```

Therefore:

- if useful capacity is 3, all 3 must be active;
- if useful capacity is 7, all 7 must be active;
- if useful capacity is 10 or more, at least 10 must be active;
- normal broad-root operation should target 16;
- roots may climb toward 24 or beyond when useful/safe.

This avoids manufacturing work while making under-utilization a policy violation.

## 5. ACTIVE_USEFUL definition

A child counts toward the concurrency floor only when it has a distinct useful deliverable and is actively working.

Valid useful lane classes include:

- `DISJOINT_WRITER`
- `READ_ONLY_CONTRACT_EXTRACTION`
- `VERIFIER_ORACLE`
- `TEST_ORACLE`
- `DOWNSTREAM_TASK_PREPARATION`
- `DEPENDENCY_FRONTIER_ANALYSIS`
- `INTEGRATION_COMPATIBILITY_ANALYSIS`
- `STATIC_ADVERSARIAL_ANALYSIS`
- `SYSTEMATIC_DEBUGGING`
- `ENVIRONMENT_RECOVERY`
- other distinct repository-authorized work that shortens the critical path.

The following do **not** count:

- `TERMINAL`
- `TERMINAL_INACTIVE`
- `BLOCKED`
- idle children;
- waiting children with no assigned work;
- duplicate analysis of the same question with no distinct hypothesis/deliverable;
- overlapping writer ownership;
- agents created solely to satisfy a count.

## 6. Top-level task count is not a concurrency limit

A root may not infer:

```text
one top-level READY task -> one child
```

Top-level task readiness and useful child concurrency are separate concepts.

A single READY implementation task may expose multiple useful lanes:

- disjoint writer files;
- exact contract extraction;
- verifier-law analysis;
- test-oracle preparation;
- future-task packet preparation;
- dependency-frontier mapping;
- integration compatibility analysis;
- static adversarial analysis.

Therefore:

```text
TOP_LEVEL_READY_TASK_COUNT_LIMITS_PARALLELISM = false
```

unless a specific frozen contract proves the work truly serial.

## 7. Mandatory parallelization preflight

Before substantive implementation begins, each root must perform a short scheduling preflight.

For broad Goals it should identify roughly 20–40 candidate shards when genuinely supported by the work.

The preflight records:

- candidate lane ID;
- role;
- read/write classification;
- owned paths or contract surface;
- dependencies;
- expected deliverable;
- whether it is immediately READY;
- whether it is useful but downstream-preparatory;
- resource class;
- writer conflicts.

The root then launches the maximum dependency-safe useful frontier subject to the mandatory floor/target rules.

The preflight is a scheduling artifact, not a reason to delay execution.

## 8. Continuous rolling-frontier enforcement

The root does not operate in batch waves.

Whenever a child finishes, blocks, or becomes terminal:

1. consume its handoff promptly;
2. verify/integrate/adjudicate it;
3. close/remove it from the active schedule;
4. recompute READY/useful frontier;
5. refill active capacity in the **same scheduler cycle** where practical.

The root must not wait for all current children to finish before dispatching replacements.

A small `READY_NEXT` buffer may be maintained so refill latency remains low.

## 9. Root-agent role

The root/main agent is primarily:

- scheduler;
- dispatcher;
- dependency/frontier manager;
- adjudicator;
- integrator;
- verifier;
- remote-checkpoint owner.

While below the required active-useful child count, the root must not spend substantial time doing delegable substantive work itself.

It first attempts to refill the frontier.

The root may directly execute work that is genuinely nondelegable, including:

- integration decisions requiring the complete current state;
- final cross-lane conflict resolution;
- branch/worktree administration that policy serializes;
- exact completion verification;
- authority adjudication.

## 10. Proven under-floor exception

The concurrency floor may be lower only under:

```text
UNDER_FLOOR_EXCEPTION = PROVEN_MAX_USEFUL_PARALLELISM
```

or a short:

```text
PROVEN_SERIAL_FRONTIER
```

critical section.

The record must include:

- exact serial/limited operation;
- candidate lane inventory;
- attempted decomposition;
- exact dependency constraints;
- exact writer conflicts;
- useful read-only/preparatory lanes considered;
- maximum useful parallelism;
- why additional useful lanes would be duplicate, unsafe, or non-critical-path;
- expected exception exit condition.

“Only one top-level task is READY” is not sufficient.

The burden of proof is on the scheduler that wants to operate below the floor.

## 11. Portfolio-level and root-level scheduler telemetry

Durable root scheduler state must expose at least:

```text
PARALLELISM_CLASS
CANDIDATE_LANE_COUNT
PROVEN_MAX_USEFUL_PARALLELISM
REQUIRED_ACTIVE_USEFUL_CHILDREN
TARGET_ACTIVE_USEFUL_CHILDREN
ACTIVE_USEFUL_CHILDREN
READY_NEXT_LANE_COUNT
UNDER_FLOOR
UNDER_FLOOR_EXCEPTION
UNDER_FLOOR_REASON
```

Portfolio-level state must expose at least:

```text
PROVEN_DEPENDENCY_SAFE_READY_ROOTS
REQUIRED_ACTIVE_ROOTS
TARGET_ACTIVE_ROOTS
ACTIVE_SUBSTANTIVE_ROOTS
PARKED_ROOTS
NEXT_READY_ROOTS
ROOT_UNDERUTILIZATION_REASON
```

Telemetry is compact scheduler evidence, not a high-volume event log.

## 12. Completion enforcement

A substantive root may not claim normal successful completion if it materially violated mandatory concurrency without a valid recorded exception.

The completion verifier must distinguish:

- `CONCURRENCY_POLICY_SATISFIED`;
- `CONCURRENCY_POLICY_SATISFIED_WITH_PROVEN_SERIAL_EXCEPTION`;
- `CONCURRENCY_POLICY_VIOLATION`.

A concurrency-policy violation does not automatically invalidate correct product code, but it invalidates a claim that the Goal followed the repository’s required execution process.

This prevents low-concurrency execution from being silently normalized.

## 13. Heavy-resource separation

Mandatory logical concurrency does not expand heavy-runtime authority.

Existing heavy resource rules remain separate:

- local model-heavy execution;
- FFmpeg-heavy execution;
- GPU/MPS-heavy execution;
- shared mutable environment mutation;
- canonical-main integration.

For example:

- 40 useful reasoning/coding/read-only children across four roots may be appropriate;
- 40 concurrent FFmpeg/model/GPU jobs are not implied.

Heavy work remains lease/measurement constrained.

## 14. Writer ownership

Parallelism never overrides exclusive writer ownership.

Rules remain:

- one owner per writable path/surface;
- separate isolated branches/worktrees where required;
- no concurrent overlapping writers;
- stale-base detection before integration;
- shared-contract changes have explicit ownership.

Read-only lanes may inspect common sources concurrently.

## 15. Critical-path priority

The scheduler optimizes wall-clock completion, not raw utilization.

Dispatch priority is:

1. critical-path dependency unblocks;
2. READY disjoint implementation;
3. tests / verifier / contract closure;
4. downstream task preparation;
5. useful read-only analysis.

A lower-priority lane must not consume a scarce exclusive resource needed by a critical-path lane.

## 16. Busywork prohibition

The policy must not be gamed by producing duplicate tasks merely to satisfy the minimum count.

Forbidden examples:

- ten agents independently reading the same file and answering the same question;
- duplicate implementations of the same writer path;
- multiple agents performing indistinguishable reviews of the same artifact with no separate falsification target;
- idle agents left “working” with no useful deliverable.

Allowed examples:

- separate falsification questions against the same contract;
- disjoint read-only analyses with distinct outputs;
- future-task preparation that reduces the next dependency transition latency.

## 17. Resource-policy-v5 machine model

Implementation will create `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`.

V4 remains immutable historical process evidence.

V5 must express machine-readable semantics equivalent to:

```yaml
portfolio_roots:
  policy: MANDATORY_WORK_CONSERVING_ROLLING_FRONTIER
  target_active_substantive_roots: 4
  required_active_roots_rule: MIN_TARGET_AND_PROVEN_READY
  rolling_replacement: IMMEDIATE
  manufacture_roots_to_fill_target: false

reasoning_subagents:
  policy: MANDATORY_ROLLING_FRONTIER_FLOOR
  parallelism_preflight_required: true
  top_level_ready_task_count_limits_parallelism: false
  broad_parallel_min_active_useful_children: 10
  target_active_useful_children: 16
  preferred_high_water: 24
  above_preferred_high_water_allowed_when_useful_and_safe: true
  refill_policy: IMMEDIATE_SAME_SCHEDULER_CYCLE
  root_may_do_delegable_substantive_work_below_required_floor: false
  duplicate_work_counts_toward_floor: false
  blocked_child_counts_toward_floor: false
  idle_child_counts_toward_floor: false
  overlapping_writer_counts_toward_floor: false

parallelism_classification:
  allowed:
    - ATOMIC_SERIAL
    - BOUNDED_PARALLEL
    - BROAD_PARALLEL
  broad_parallel_threshold: 10
  under_floor_requires_proof: true

under_floor_exception:
  allowed:
    - PROVEN_MAX_USEFUL_PARALLELISM
    - PROVEN_SERIAL_FRONTIER
  top_level_ready_task_count_alone_is_sufficient: false

completion_policy:
  unjustified_concurrency_floor_violation: POLICY_VIOLATION
```

Exact field names may be refined in the implementation plan, but these semantics may not be weakened.

## 18. Current policy contradictions to close

Implementation must explicitly reconcile current statements including:

- throughput protocol: “There is no mandatory child count”;
- resource-policy v4: adaptive reasoning subagents with `fixed_quota: false`;
- AGENTS broad-milestone “target roughly 12–24” wording;
- bootstrap “approximately four root Codex sessions” wording.

The replacement model is:

- portfolio root target = 4 when dependency-safe fronts exist;
- per broad root mandatory useful-child floor = 10;
- per broad root normal target = 16;
- preferred high-water = 24;
- below-floor execution requires evidence;
- no duplicate work to satisfy counts.

## 19. Required policy projections

Implementation must update current authority surfaces, including at minimum:

1. `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`;
2. `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`;
3. `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`;
4. `AGENTS.md`;
5. `docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md`;
6. `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`;
7. `docs/INDEX.md`;
8. current overlays in:
   - `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`;
   - `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
9. future Goal/task-packet minimum contract so new roots receive concurrency fields by construction.

Where a compact repository process validator already exists, extend it. If no suitable validator exists, the implementation plan may add a narrow process-policy validator that checks static/durable contract consistency without creating a new orchestration subsystem.

## 20. Historical integrity

Do not rewrite historical run records or older resource-policy versions.

- v4 remains historical evidence for the prerequisite-recovery policy epoch;
- v5 becomes current only after protected-main promotion;
- old execution records remain truthful for the policy under which they ran.

## 21. Existing safety/authority boundaries remain

This policy changes orchestration concurrency, not project scope authority.

It does not newly authorize:

- protected/archive media;
- provider/cloud calls;
- model/checkpoint downloads;
- build/sign where separately prohibited;
- profile-freeze measurement where separately prohibited;
- production render/export;
- Gate promotion;
- destructive Git;
- force push;
- uncontrolled canonical-main mutation.

Narrower Gate/task/spec/plan authority remains stronger.

## 22. Acceptance criteria

The policy promotion is complete only when a fresh root/controller can determine from canonical repository state, without chat history, that:

1. project completion wall-clock time is the optimization objective;
2. multiple dependency-safe Codex roots must run concurrently at portfolio level;
3. the normal portfolio target is four active substantive roots when four are safely READY;
4. every substantive root performs a parallelization preflight;
5. broad roots maintain at least ten ACTIVE_USEFUL children;
6. broad roots target sixteen and normally prefer up to twenty-four useful children;
7. one top-level READY task does not imply one child;
8. distinct read-only/preparatory lanes count when they shorten the critical path;
9. duplicate/idle/blocked/overlapping-writer children do not count;
10. child completion triggers same-cycle refill;
11. root completion/blockage triggers rolling portfolio replacement;
12. under-floor operation requires durable proof;
13. unjustified under-floor execution is a process-policy violation;
14. heavy FFmpeg/model/GPU work remains separately constrained;
15. exclusive writer ownership remains mandatory;
16. historical policies/runs are preserved rather than rewritten.

## 23. Success criterion

The desired steady state is not a fixed visual number of agents.

The desired steady state is:

```text
all dependency-safe portfolio fronts active
×
all useful dependency-safe child capacity saturated
×
continuous rolling replacement
×
critical-path priority
×
no duplicate/unsafe work
```

When the portfolio genuinely supports four broad roots, approximately forty or more active useful children across the portfolio is expected and desirable.

The policy exists to minimize time-to-completion, not to maximize agent count as an end in itself.
