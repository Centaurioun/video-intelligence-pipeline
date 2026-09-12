# Superpowers Brainstorming + Six-Cycle Refinement — Hierarchical Agent Orchestration

**Status:** planning-only architecture/process review; not active for the currently running Issue #12 and not an authorization for Gate 1–3 execution.  
**Branch:** `planning/superpowers-orchestration-v2`  
**Parent planning history:** `planning/continuous-parallelism-v1`  
**Scope:** re-evaluate the rolling-frontier + multi-controller proposal against the current Superpowers workflows, current Codex multi-agent configuration surface, Agent Skills conventions, repository gate semantics, and the user's objective of minimizing wall-clock time without losing auditability or correctness.

## Executive conclusion

**ACCEPT, BUT USE A HYBRID PROCESS RATHER THAN EMBEDDING EVERY SUPERPOWERS SKILL EVERYWHERE.**

The refined operating model is:

1. use Superpowers process skills at the phase where their trigger actually applies;
2. keep project-specific gate semantics, controller topology, branch ownership, evidence boundaries, and maturity rules in repository instructions/task packets rather than duplicating them into gate-specific skills;
3. use `dispatching-parallel-agents` as the primary concurrency engine for multiple truly independent task packets;
4. use `subagent-driven-development` only for a packet or controller segment that benefits from its serial fresh-implementer/reviewer loop and does not need multiple concurrent candidate writers;
5. preserve strict `test-driven-development`, `systematic-debugging`, `requesting-code-review`, `receiving-code-review`, and `verification-before-completion` at their applicable boundaries;
6. delay creation of a new reusable orchestration skill until pressure testing proves that repository instructions plus existing Superpowers still leave a repeatable failure mode;
7. do not create Gate-0/Gate-1/Gate-2/Gate-3-specific skills merely to package project conventions; use task packets, specs, plans, and controller instructions instead;
8. characterize real multi-controller concurrency empirically before increasing limits.

This is a stronger version of the prior plan because it separates **reusable process technique** from **project-specific authority**, and it resolves a hidden conflict between the default serial implementation loop in `subagent-driven-development` and the user's explicit requirement for continuous independent writer parallelism.

---

# Superpowers source rules that materially change the plan

The current Superpowers skill set introduces several non-negotiable design implications.

## Brainstorming

`superpowers:brainstorming` classifies restructuring and new orchestration subsystems as **architectural**. Its default path is:

`context → questions → approaches → sectioned design → human approval → design doc → self-review → human review → writing-plans`.

The user has explicitly authorized broad planning and asked that planning artifacts be persisted without repeated clarification, so this branch records **draft designs only**. No new execution authorization is inferred.

## Writing plans

`superpowers:writing-plans` expects implementation plans to define exact files, interfaces, RED/GREEN commands, tests, and bite-sized independent deliverables. This supports the controller task-packet idea, but future executable packets must be reconciled against the actual post-Issue-12 repository before they become Goals.

## Dispatching parallel agents

`superpowers:dispatching-parallel-agents` is the correct primitive when there are multiple independent problem domains with no shared mutable state or sequential dependency. This maps directly to the rolling-frontier scheduler.

## Subagent-driven development

`superpowers:subagent-driven-development` provides excellent patterns for fresh contexts, durable task briefs/reports, task review, ledger recovery, bounded fix loops, and broad final review. However, its current workflow explicitly says not to dispatch multiple implementation subagents in parallel because its own default integration model assumes one task writer at a time.

Therefore it must **not** be used as the global scheduler for our rolling multi-writer controller. Instead:

- use `dispatching-parallel-agents` + repository lane ownership for multiple disjoint candidate writers;
- optionally use `subagent-driven-development` inside one packet when the packet's implementation path is effectively serial or one-writer;
- borrow its durable brief/report/review discipline into the repository protocol without pretending the entire controller run is one SDD serial loop.

## Writing skills

`superpowers:writing-skills` changes the custom-skill strategy materially:

- a skill should encode a reusable technique/pattern/reference, not a one-off project narrative;
- project-specific conventions belong in project instructions, not automatically in skills;
- every new skill must be developed with RED/GREEN/REFACTOR pressure testing;
- no skill should be deployed merely because it sounds useful;
- multiple skills must not be created in an untested batch.

This is the main reason to reject immediate Gate-specific skill creation.

---

# Approach exploration

## Approach A — Existing Superpowers + repository process contracts only

Use current Superpowers skills by trigger and encode rolling-frontier, controller branches, shared-contract ownership, gate maturity, authorization, and portfolio integration in `AGENTS.md`, `SUBAGENT_LANE_PROTOCOL.md`, controller task packets, and portfolio manifests.

**Advantages**

- minimal moving parts;
- no custom skill maintenance;
- obeys `writing-skills` guidance that project-specific conventions belong in project instructions;
- easiest to audit after Issue #12;
- avoids prematurely inventing a skill whose failures have not been observed.

**Disadvantages**

- the repository protocol must explicitly reconcile the SDD serial-writer default with our independent-writer rolling frontier;
- controller prompts remain somewhat longer.

## Approach B — Create one reusable rolling-frontier orchestration skill immediately

Create a skill such as `rolling-frontier-orchestration` and make every controller invoke it.

**Advantages**

- compact future prompts;
- reusable if other projects need the same process;
- can centralize multi-epoch stale checks, backpressure, resource classes, and controller handoffs.

**Disadvantages**

- violates the spirit of `writing-skills` if authored before baseline pressure tests;
- may duplicate repository rules;
- could become a hidden second authority;
- skill behavior itself becomes another thing to debug during the first multi-controller experiment.

## Approach C — Create one skill per gate/controller

Examples: `gate0-controller`, `gate1-benchmark`, `gate2-reliability`, `gate3-editing`.

**Advantages**

- very concise controller prompts;
- high local specialization.

**Disadvantages**

- mostly project-specific convention, which `writing-skills` says belongs in instructions/specs instead;
- gate rules change with evidence and authorization, so skills become stale authorities;
- multiplies activation ambiguity and testing burden;
- encourages copying architecture into multiple places.

## Recommended approach

**Start with Approach A.** Preserve one candidate reusable orchestration skill as an experiment, but do not author/deploy it until a two-controller pilot produces baseline failures that the existing protocol does not prevent. Reject Gate-specific skills for now.

---

# Cycle 1 — Process correctness before more concurrency

## Gap found

The earlier multi-controller proposal optimized scheduling but did not sufficiently separate **design approval**, **implementation planning**, and **execution authorization**.

A controller could receive a large Goal containing both unresolved interface design and code work, causing it to brainstorm and implement in the same run without a clean approval boundary.

## Refinement

Every future task packet carries:

```text
design_state = APPROVED | NEEDS_BRAINSTORMING
plan_state   = READY | NEEDS_WRITING_PLAN
authorization_state = AUTHORIZED | PLANNING_ONLY | OUTCOME_GATED | FORBIDDEN
```

Routing:

- `NEEDS_BRAINSTORMING` → use `brainstorming`, produce design only, stop before code;
- `APPROVED + NEEDS_WRITING_PLAN` → use `writing-plans`, produce executable plan only;
- `APPROVED + READY + AUTHORIZED` → execution skills may run;
- `PLANNING_ONLY` or `OUTCOME_GATED` → no behavior-changing execution.

## Result

The user can authorize broad preparatory planning across gates without accidentally authorizing outcome-dependent implementation.

---

# Cycle 2 — Resolve the SDD vs parallel-writer contradiction

## Gap found

The previous plan often said to combine `subagent-driven-development` with `dispatching-parallel-agents`. Read literally, that is contradictory: SDD's current implementation loop explicitly forbids multiple simultaneous implementers, while rolling frontier depends on exactly that when write sets are disjoint.

## Refinement

Adopt a deterministic routing rule:

```text
IF 2+ ready task packets are independent AND write/resource ownership is disjoint:
    use dispatching-parallel-agents + repo lane protocol
ELSE IF one task packet needs fresh implementer/reviewer iterations in the same controller session:
    use subagent-driven-development
ELSE IF no subagents are available or work must run in one separate execution session:
    use executing-plans
```

Do not invoke SDD merely as a decorative prefix in a parallel writer prompt. Use the skill whose process matches the actual topology.

Still retain SDD-derived quality contracts in repository instructions:

- fresh task context;
- task brief as source of requirements;
- durable report file;
- compact handoff;
- task-scoped review;
- bounded remediation;
- ledger-based recovery after compaction.

## Result

Superpowers becomes a routing framework rather than a pile of simultaneously conflicting instructions.

---

# Cycle 3 — Make task packets executable, not merely descriptive

## Gap found

The existing Gate controller catalog is logically useful but not yet sufficient for a fresh Codex controller to execute without rediscovering design decisions.

## Refinement

Every executable packet will use the controller task-packet contract defined separately in this branch. It must specify at minimum:

- exact authority/spec/design references;
- design/plan/authorization state;
- maturity target;
- hard dependencies and soft dependencies;
- shared-contract version/owner dependencies;
- exact `dependency_paths` and exclusive `write_paths`;
- resource leases beyond files (temp roots, ports, caches, output roots, heavy test slots);
- Superpowers skill routing by lifecycle phase;
- exact RED command and expected failure;
- exact GREEN/regression commands;
- review scopes;
- verification-before-completion evidence;
- durable memo/receipt paths;
- stop verdicts;
- immutable candidate handoff contract;
- rollback/reversibility notes.

Packets are sized by independent reviewability, not by percentage of the project.

## Result

The GitHub packet becomes a reproducible execution unit instead of an informal Goal description.

---

# Cycle 4 — Split cognition concurrency from local machine concurrency

## Gap found

The earlier plan treated “number of subagents” as the main concurrency budget. Multiple Codex agents may be remote reasoning threads, but their shell/test/FFmpeg/Git processes contend for one local host.

Forty reasoning lanes do not imply forty heavy local test runners are safe.

## Refinement

Track separate resource budgets:

```text
controller_budget
agent_thread_budget
candidate_writer_budget
heavy_local_exec_budget
ffmpeg_exec_budget
git_ref_mutation_budget
canonical_integration_budget = 1
network_budget = scope-specific, default 0
```

Each task packet declares a `resource_class`:

- `READ_ONLY_COGNITIVE`
- `LIGHT_LOCAL`
- `HEAVY_TEST`
- `FFMPEG_MEDIA_SYNTHETIC`
- `GIT_INTEGRATION`
- `NETWORK_SCOPED`

The portfolio scheduler may run many read-only/review agents while throttling heavy local executions separately.

Every controller also receives isolated mutable resource roots:

- unique temp directory;
- unique output/result root;
- unique test cache root where applicable;
- no shared writable model/cache directory unless explicitly leased;
- no shared local port without a lease.

## Result

Increasing from 24 toward 32–48 useful child threads no longer implies uncontrolled local process oversubscription.

---

# Cycle 5 — Decide what should become a custom skill

## Gap found

The user proposed project-specific or Gate-specific skills. Without a decision rule, we could move every instruction into skills and create a second, harder-to-audit architecture layer.

## Refinement

Use this decision test:

```text
Is it reusable across projects?
    no  → repo instruction/spec/task packet
    yes → continue
Is it a non-obvious technique/pattern/reference rather than mechanical validation?
    no  → script/checker/template
    yes → continue
Has a baseline agent failure been observed without the skill?
    no  → do not create yet; design pressure tests
    yes → use writing-skills RED/GREEN/REFACTOR
```

Current dispositions:

- Gate-specific skills → **REJECT FOR NOW**; project-specific.
- Backup/freeze skill → **REJECT FOR NOW**; mostly mechanical, better as script/checklist.
- Task-packet format skill → **REJECT FOR NOW**; repo-specific template/validator.
- `rolling-frontier-orchestration` reusable pattern → **CANDIDATE**, but only after baseline pressure tests.
- `multi-controller-portfolio-orchestration` → likely merge into the same reusable candidate rather than create a second overlapping skill.

## Result

We avoid skill proliferation while preserving the option to package a genuinely reusable orchestration technique later.

---

# Cycle 6 — Verification, observability, and scale-up criteria

## Gap found

A plan can say “use 2 controllers, then 4” without proving that concurrency actually helped. There was also a risk of changing Codex concurrency settings based only on configuration syntax rather than observed effective behavior.

## Refinement

Before any limit increase, run a **concurrency characterization** task that does not modify project code:

1. record effective Codex configuration;
2. verify actual per-session child capacity with read-only canaries;
3. verify whether two simultaneous controller sessions can each reach their expected capacity without throttling;
4. record rate-limit/harness errors and effective model/reasoning metadata;
5. measure local resource contention separately from remote agent capacity;
6. choose pilot budgets from observed capacity, not guessed values.

Current public Codex configuration schema exposes per-session multi-agent thread limits and default subagent model/reasoning settings. The public documentation around Multi-Agent V2 counting/precedence is not sufficiently clear to use as the sole source for an off-by-one-sensitive configuration change, so runtime verification is mandatory.

Every pilot compares:

- accepted milestone wall-clock latency;
- useful saturation;
- stale-base revalidation rate;
- candidate rejection/rework;
- integration latency/backlog;
- heavy local test contention;
- throttled/failed agent rate;
- number of manual user interventions.

Scale controller/child budgets only when the previous level produces a net wall-clock gain without safety/governance degradation.

## Result

Concurrency becomes an empirically tuned parameter rather than a belief.

---

# Refined skill lifecycle for future controller tasks

```text
NEW/CHANGED ARCHITECTURE
    using-superpowers
        ↓
    brainstorming
        ↓ user-approved design
    writing-plans
        ↓ executable plan

EXECUTION SETUP
    using-git-worktrees
        ↓
    choose scheduler:
       dispatching-parallel-agents  ← independent packets
       subagent-driven-development ← one serial/focused packet
       executing-plans             ← no subagent execution path
        ↓

BEHAVIOR CHANGE
    test-driven-development
        ↓
 unexpected failure?
    systematic-debugging
        ↓
 candidate integrated slice
    requesting-code-review
        ↓
 review findings
    receiving-code-review
        ↓
 fresh verification
    verification-before-completion
        ↓
 controller milestone receipt

PORTFOLIO INTEGRATION
    portfolio-specific immutable-SHA acceptance protocol
        ↓
 final user-directed branch/PR integration only when applicable
    finishing-a-development-branch
```

`finishing-a-development-branch` is not automatically run by every controller, because controllers do not own the decision to merge their branches into canonical `main`; the Portfolio Integrator/user owns that decision.

---

# Final verdict for this refinement pass

**READY FOR FURTHER DESIGN REFINEMENT, NOT YET READY FOR CODEX EXECUTION.**

The orchestration idea is stronger after applying Superpowers, but this pass deliberately stops before generating executable controller Goals. The next planning pass should finalize:

1. the exact task-packet schema/template;
2. the Superpowers skill-routing matrix;
3. the shared-contract ownership/epoch protocol;
4. the controller GitHub issue/branch/reporting protocol;
5. the concurrency characterization protocol;
6. custom-skill pressure-test scenarios;
7. the post-Issue-12 reconciliation and backup activation sequence.

Only after those are internally consistent and reconciled with the actual Issue #12 terminal state should controller Goals be generated.