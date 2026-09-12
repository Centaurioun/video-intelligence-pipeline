# Portfolio Orchestration Design

**Status:** DRAFT FOR USER REVIEW — planning only, not activated.  
**Date:** 2026-09-12  
**Design basis:** current repository architecture + continuous-parallelism planning + multi-controller refinement + current Superpowers skill contracts + current Codex/OpenAI multi-agent documentation.

## 1. Problem

The project has two distinct throughput layers:

1. work *inside* one gate/task can often be decomposed into independent implementation, test, fixture, review, and research domains;
2. work *across* Gate 0/1/2/3 can sometimes proceed concurrently when it is reversible/preparatory, while outcome-dependent work must wait for prior evidence.

The existing process is already parallel-first but can still lose wall-clock time through coarse barriers, one-controller saturation limits, serial gate thinking, integration bottlenecks, and under-decomposition.

The design goal is to reduce end-to-end elapsed time without weakening:

- user authorization;
- evidence/gate semantics;
- branch/worktree isolation;
- TDD;
- review/verification;
- source/policy/security boundaries;
- canonical-main integrity;
- durable recovery.

## 2. Design alternatives

### Approach A — one controller, rolling frontier only

One Codex instance owns all scheduling and uses as many useful subagents as the dependency graph permits.

**Pros**

- simplest mental model;
- one integration point;
- lowest stale-base risk;
- easiest global context.

**Cons**

- one session/controller becomes a coordination bottleneck;
- per-session child capacity and context management limit throughput;
- long-running controller can accumulate integration backlog.

**Use when:** the ready frontier is small or shared interfaces dominate.

### Approach B — hierarchical multi-controller portfolio (**recommended**)

One Portfolio Integrator owns canonical `main`; 2–4 isolated controller branches own disjoint gates/subsystems; each controller runs its own rolling-frontier subagent pool.

**Pros**

- highest useful concurrency without competing canonical writers;
- each controller has a smaller context and durable scope;
- Gate 0/1/2/3 preparatory work can overlap when authorized;
- controller milestones are independently testable and recoverable.

**Cons**

- requires shared-contract ownership and stale-base checks;
- needs resource leases beyond Git paths;
- portfolio integration becomes a measurable serialized bottleneck;
- more process artifacts.

**Use when:** at least two disjoint controller frontiers have enough ready work to justify the coordination overhead.

### Approach C — independent Codex instances all merge/push canonical `main`

**Rejected.**

Although easy to start manually, it creates competing canonical integrators, branch divergence, shared-contract races, stale verification, and difficult provenance. It violates the repository's single-source-of-truth integration model.

## 3. Recommended architecture

```text
                                CANONICAL MAIN
                                     ▲
                                     │
                           PORTFOLIO INTEGRATOR
                  (sole canonical writer + portfolio verifier)
                ┌────────────────────┼────────────────────┐
                │                    │                    │
         Controller A         Controller B         Controller C/D
         isolated branch      isolated branch      isolated branch
                │                    │                    │
        rolling frontier       rolling frontier       rolling frontier
                │                    │                    │
        independent lanes      independent lanes      independent lanes
                │                    │                    │
         milestone SHA          milestone SHA          milestone SHA
                └────────────────────┴────────────────────┘
                                     │
                              accept / reject / park
```

### Portfolio Integrator

Owns:

- canonical `main`;
- portfolio manifest;
- global authorization state;
- shared-contract ownership map;
- global resource budgets;
- controller milestone disposition;
- cross-controller stale-base validation;
- repository-wide verification and final sync.

Does **not** perform broad feature implementation that belongs in controller packets.

### Controller

Owns:

- one explicit gate/subsystem scope;
- one controller branch/worktree;
- its child-lane ledger;
- rolling-frontier scheduling inside that scope;
- local integration into its controller branch;
- immutable milestone SHAs and receipts.

A controller never writes canonical `main`.

### Child lane

Owns one independent domain with:

- exact base SHA;
- exact role;
- exact write paths or review-only scope;
- dependency paths;
- resource claims;
- test/review expectations;
- durable memo/report.

## 4. Gate/maturity model

Percent-complete is not an execution contract. Use maturity states:

- `M0_NOT_STARTED`
- `M1_CONTRACTED`
- `M2_SCAFFOLDED`
- `M3_SYNTHETIC_READY`
- `M4_OUTCOME_GATED_READY`
- `M5_GATE_EVIDENCE_COMPLETE`

Portfolio strategy:

> Advance every authorized, reversible surface toward M4 as early as possible; never cross into M5 without the exact prerequisite evidence and authorization.

### Gate 0

Current synthetic implementation task remains sovereign until Issue #12 is terminal. Afterward, residual synthetic closure and real-run-readiness preparation may be scheduled according to actual terminal evidence.

### Gate 1

Before a valid Gate-0 result, separately authorized preparation may reach M4: preregistration, provider-neutral benchmark interfaces, synthetic fixtures, policy matrix, evaluation harness. Actual benchmark/promotion remains outcome-gated.

### Gate 2

Before a measured capacity/recovery deficit, preparation may reach M4: capacity/fault protocol, fault-injection harness, measurement instrumentation, evidence-to-mechanism matrix. Actual scale mechanism adoption remains outcome-gated.

### Gate 3

Synthetic editing/QC preparation is architecturally independent of archive scale and may proceed to M3/M4 after separate authorization once shared timing/evidence contracts are stable. Protected-media editing/export remains separately gated.

## 5. Superpowers composition

Superpowers skills are routed by trigger, not loaded as a ceremonial list.

### Architecture/design work

`using-superpowers → brainstorming → user approval → writing-plans`

### Approved implementation packet

`using-superpowers → using-git-worktrees → test-driven-development`

Then select execution mode:

- `dispatching-parallel-agents` for independent domains/worktrees;
- `subagent-driven-development` for a task series that fits its single-implementer task loop;
- `executing-plans` only when subagent execution is not the chosen path.

Conditional skills:

- unexpected failure → `systematic-debugging`;
- review request → `requesting-code-review`;
- review feedback → `receiving-code-review`;
- success/integration claim → `verification-before-completion`;
- completed branch integration decision → `finishing-a-development-branch`.

### Important SDD boundary

Do not dispatch several implementation writers in parallel and call that exact workflow `subagent-driven-development`. Current SDD guidance assumes one implementer at a time. Parallel independent writers use the parallel-agent path with TDD/review/verification disciplines applied explicitly.

## 6. Controller packet contract

Every executable packet eventually contains:

```text
packet_id
gate_or_subsystem
objective
maturity_target
authorization_state
outcome_gate
base_sha
shared_contracts_consumed
shared_contract_owner
dependency_paths
exclusive_write_paths
resource_claims
required_skills_by_phase
RED commands
GREEN commands
review gates
verification commands
milestone receipt path
stop verdicts
```

No placeholders remain when a packet is activated.

## 7. Shared-contract ownership

Git branch separation is insufficient for semantic compatibility. Every cross-controller contract has one owner in each portfolio epoch.

Possible shared contracts include:

- occurrence/revision/artifact identity;
- evidence/assertion envelopes;
- typed intervals/time domains;
- policy/authorization records;
- provider-neutral capability interfaces;
- common fixture/test schemas.

Rules:

1. one owner per shared contract per epoch;
2. consumers treat owner paths as read-only;
3. consumers record exact consumed owner SHA;
4. owner changes trigger `STALE_REVALIDATION_REQUIRED` for dependent nodes;
5. if two controllers need the same redesign, create/activate a temporary shared-foundation controller instead of racing.

## 8. Multi-epoch stale-base safety

A controller/child may continue from an older base while unrelated canonical work advances.

Before candidate acceptance, compare `base_sha..current_main` against:

- candidate write paths;
- declared dependency paths;
- consumed shared-contract paths.

Disposition:

- no relevant intersection → normal integration verification;
- intersection → rebase/retest/respawn affected nodes;
- missing/ambiguous dependency declaration → stale by default.

No blind cherry-pick of a stale candidate.

## 9. Non-Git resource leases

Every packet declares resource claims in addition to file ownership.

Minimum categories:

```text
cpu_class
heavy_test_slots
ffmpeg_slots
output_roots
temp_roots
ports
cache_mode
toolchain_mode
```

Portfolio scheduler owns global semaphores. Child-count capacity does not imply unlimited heavy-test or FFmpeg capacity.

Initial policy:

- shared exact toolchains/venvs are immutable/read-only;
- unique run/output/temp roots per controller/packet;
- fixed ports require explicit lease;
- heavy tests/FFmpeg start with small global concurrency and scale from measurements.

## 10. Rolling frontier

Each controller repeatedly:

1. consumes completed handoffs;
2. verifies durable evidence and ownership;
3. dispositions completed lanes;
4. integrates dependency-safe candidates;
5. runs focused checks;
6. launches review when a slice becomes reviewable;
7. recomputes its ready frontier;
8. applies local integration backpressure;
9. fills useful free slots immediately;
10. continues while unrelated older lanes run.

Barriers exist only for real all-of dependencies, shared-contract freeze, certification snapshots, or outcome/authorization gates.

## 11. Backpressure

### Controller level

Throttle new writers when completed candidate handoffs exceed the controller's integration capacity. Use remaining slots for review, deterministic checks, test/oracle work, and future packet preparation.

### Portfolio level

Throttle controller milestone production when portfolio candidate backlog exceeds integration capacity, especially for shared-interface changes.

Backpressure is adaptive and measured; it is not a fixed architectural constant.

## 12. Capacity calibration

Do not activate a one-session `50` limit or a four-controller `96` target by assumption.

Staged trial:

- **C1:** 2 controllers, 16–24 total useful children;
- **C2:** 3 controllers, ~24–36 total;
- **C3:** up to 4 controllers, ~32–48 total.

Advance only if accepted-milestone wall-clock time improves without unacceptable stale-base rework, throttling, integration backlog, test contention, or governance failures.

The user's original 50-ish target remains a plausible *later observed operating point*, not a predeclared requirement.

## 13. Backup/freeze before activation

Immediately after Issue #12 terminal closeout and verification:

1. record exact canonical SHA;
2. create policy-immutable annotated `freeze/*` tag;
3. create off-repo `git bundle --all`;
4. verify bundle;
5. hash bundle;
6. record backup manifest;
7. preserve relevant recovery refs until disposition.

Do not start multi-controller execution before the freeze is verified.

## 14. GitHub as durable memory

Use clear authority layers:

- `docs/superpowers/specs/` — approved/draft design intent;
- `docs/plans/` — executable task/controller plans;
- `docs/portfolio-runs/` / `docs/agent-runs/` — run evidence, ledgers, receipts;
- `docs/audits/` / `docs/research/` — alternatives, rejected/deferred ideas, source research, refinements.

Historical/rejected material remains searchable but must not masquerade as current authority.

## 15. Skill creation decision

### Gate-specific skills

**Do not create.** Gate requirements are project-specific and belong in specs/plans/packets.

### Reusable orchestration skill candidate

Potential skill: `orchestrating-rolling-frontiers`.

Do not deploy until `writing-skills` process TDD is complete:

- baseline pressure scenarios without skill;
- observed failures/rationalizations;
- minimal skill body;
- repeated scenarios with skill;
- loophole/refactor cycle;
- token/description audit.

If pressure tests show existing Superpowers + project docs already produce correct behavior, do not create the new skill (YAGNI).

## 16. Pilot

Start only after current task termination, reconciliation, freeze, and new authorization.

Preferred first trial:

- one Gate-0 residual/readiness controller;
- one maximally disjoint preparatory controller (Gate 3 preferred when timing contracts are stable and authorized; otherwise Gate 1 preparation);
- global 16–24 useful children;
- conservative heavy-test/FFmpeg resource limits;
- one bounded milestone each.

Pilot decides:

- keep single controller;
- keep two controllers;
- expand to three;
- expand to four.

## 17. Stop conditions

Stop spawning new writers and preserve all state on:

- competing canonical-main writers;
- shared-contract ownership conflict;
- unclear authorization;
- security/no-egress breach;
- persistent stale-base rework erasing speed gains;
- uncontrolled integration backlog;
- machine/resource exhaustion;
- inability to persist durable controller/lane evidence;
- plan/spec contradiction leaving every path forward a guess.

## 18. Success metrics

Primary optimization target:

**accepted work per wall-clock hour**, not number of active agents.

Track:

- accepted milestone elapsed time;
- useful saturation;
- idle capacity by reason;
- handoff→disposition latency;
- stale-base/rework rate;
- integration backlog;
- resource-contention delay;
- review/fix generations;
- blocked/failed lane rate;
- user interventions.

## 19. Design decision

Adopt **hierarchical rolling-frontier portfolio orchestration** as the preferred future topology, but only after user review of this design, post-Issue-12 reconciliation, backup freeze, and explicit authorization of the future gate-preparation scope.

The next formal step after user approval is to use `superpowers:writing-plans` to turn this design into the activation plan and exact controller packet plans. No Codex execution prompt should be issued before that step is complete.
