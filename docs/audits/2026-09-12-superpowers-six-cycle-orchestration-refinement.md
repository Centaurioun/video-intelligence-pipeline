# Six-Cycle Refinement — Superpowers-Aligned Portfolio Orchestration

**Status:** planning-only; not active for Issue #12; no Gate 1–3 execution authorization.  
**Parent designs:** continuous-parallelism and multi-controller planning documents on `planning/continuous-parallelism-v1`.  
**Purpose:** re-evaluate the proposed rolling-frontier + multi-Codex topology against the actual current Superpowers skill contracts and current Codex multi-agent behavior.

## Executive verdict

**ACCEPT WITH IMPORTANT PROCESS CORRECTIONS.**

The user's core direction remains strong: maximize dependency-safe useful parallel work, use multiple top-level Codex controllers when useful, persist every meaningful result in Git-backed artifacts, and stop only at true evidence/authorization barriers. The strongest version is a **hierarchical portfolio scheduler**, but it must compose Superpowers honestly rather than instruct every worker to load every skill indiscriminately.

The central correction is:

> `dispatching-parallel-agents` owns cross-packet parallel fan-out; `subagent-driven-development` is used only where its own single-implementer task loop fits. Do not claim exact SDD compliance while running multiple implementation writers in one SDD controller.

---

## Cycle 1 — Skill semantics before orchestration syntax

### Problem

The previous Goals often listed many Superpowers skills at the top. That is easy to read as "load all of these now" even when their trigger conditions differ. It also risks invoking `brainstorming` during mechanical execution or invoking `writing-plans` when a plan is already approved.

### Refinement

Use **just-in-time skill routing** by task phase.

#### Architectural/design packet

Required sequence:

1. `using-superpowers`
2. `brainstorming`
3. user/design approval gate
4. `writing-plans`

No implementation skill before the approved design.

#### Approved implementation packet

Required sequence:

1. `using-superpowers`
2. `using-git-worktrees`
3. `test-driven-development`
4. execution topology chosen from:
   - `dispatching-parallel-agents` for multiple truly independent domains/worktrees;
   - `subagent-driven-development` for a packet/task series that fits its single-implementer loop;
   - `executing-plans` only when subagents are not the chosen execution surface.
5. `systematic-debugging` only when an actual unexpected failure occurs.
6. `requesting-code-review` at the task/milestone gates defined by the plan.
7. `receiving-code-review` when acting on reviewer findings.
8. `verification-before-completion` before any success/completion/integration claim.
9. `finishing-a-development-branch` only after the branch/milestone is actually complete and green.

### Result

Future controller Goals should not begin with a long undifferentiated skill dump. They should contain a **phase-to-skill routing table** and require skills only when their trigger becomes true.

---

## Cycle 2 — Resolve the Superpowers parallelism tension explicitly

### Problem

The repository's rolling-frontier idea encourages multiple candidate writers when write sets are disjoint. Current `subagent-driven-development` guidance explicitly says never dispatch multiple implementation subagents in parallel inside its own controller topology.

Silently combining the two would be internally contradictory.

### Refinement

Use three execution layers:

### Layer A — Portfolio/controller fan-out

Use `dispatching-parallel-agents` principles for independent controller packets or independent task domains. Each domain has isolated context/worktree/branch and explicit ownership.

### Layer B — Packet implementation loop

A packet chooses one of two modes:

- **SDD mode:** one implementer at a time, per-task review, bounded fix loop, final broad review. Use when tasks share one implementation branch or interfaces are tightly sequenced.
- **Independent-domain mode:** several isolated candidate writers may run concurrently only when each owns a genuinely independent domain/path/resource set. This mode uses `dispatching-parallel-agents` + TDD + explicit task review/verification; it is *inspired by* SDD's review discipline but is not labeled SDD.

### Layer C — Final certification

One immutable candidate SHA; independent certifiers review it in parallel; one integrator dispositions the union.

### Result

The project keeps the speed benefit while remaining honest about which Superpowers workflow is actually being used.

---

## Cycle 3 — Add non-Git resource ownership

### Problem

The previous plan focused on file/write conflicts. Multiple Codex controllers can be Git-isolated yet still collide through the machine:

- both write the same ignored output directory;
- both mutate/use the same repo-local venv/toolchain;
- both start a local service on the same port;
- several FFmpeg-heavy suites saturate CPU/IO;
- temporary/cache directories mix evidence;
- two controllers use the same run ID or fixture output root.

### Refinement

Every task/controller packet adds `resource_claims`:

```text
resource_claims:
  cpu_class: light | medium | heavy
  ffmpeg_slots: 0..N
  heavy_test_slots: 0..N
  output_roots: [...]
  temp_roots: [...]
  ports: [...]
  caches: read_only | exclusive | none
  toolchain: immutable_shared | controller_local
```

Portfolio scheduler maintains semaphores separate from child-agent count:

```text
GLOBAL_CHILD_BUDGET
GLOBAL_HEAVY_TEST_BUDGET
GLOBAL_FFMPEG_BUDGET
GLOBAL_PORT_LEASES
```

Recommended initial pilot defaults are conservative:

- many light read/review/planning lanes may run concurrently;
- heavy test/FFmpeg execution is capped independently (start with 1–2 concurrent heavy slots and measure);
- `.venv-gate0/` or any shared exact toolchain is read-only during execution; no controller may upgrade/mutate it.

### Result

Parallelism is governed by the resource actually contended, not only by Git branches or agent count.

---

## Cycle 4 — Replace Gate-specific skills with packet contracts + one reusable skill candidate

### Problem

The user proposed Gate-specific skills. They could help discovery, but `writing-skills` explicitly warns against turning project-specific conventions into skills. Gate 0/1/2/3 task details already belong to repository specs/plans and will evolve as evidence changes.

### Refinement

**Do not create `gate0-skill`, `gate1-skill`, etc.**

Instead create:

- gate specs/designs;
- exact controller task packets;
- standard packet templates;
- a skill-routing matrix;
- `AGENTS.md` / orchestration protocol rules.

One new skill may be worth exploring because it is technique-level and reusable across projects:

`orchestrating-rolling-frontiers`

Trigger concept:

> Use when several independent implementation/review domains, controllers, or long-running agent workstreams must be kept continuously saturated without violating shared-state, stale-base, or integration constraints.

This is **not yet a skill**. `writing-skills` requires process TDD first:

1. design pressure scenarios;
2. run baseline agents without the skill;
3. record exact failures/rationalizations;
4. write minimal skill guidance that fixes observed failures;
5. rerun scenarios;
6. refactor loopholes;
7. only then deploy.

### Result

The repo avoids skill proliferation and drift while leaving room for one genuinely reusable orchestration technique.

---

## Cycle 5 — Refine multi-controller scaling into a controlled experiment

### Problem

A configured per-session limit is not a promise of effective global concurrency. Current Codex/OpenAI sources support parallel agents and configurable multi-agent concurrency, but do not guarantee that `2 × 24`, `4 × 24`, or a single `50` is stable or useful on this exact account/machine/build.

### Refinement

Before changing limits, run a **capacity calibration ladder** after Issue #12 and backup freeze:

### C0 — environment verification

Record:

- Codex App/CLI build;
- active Multi-Agent mode;
- effective child model/reasoning;
- configured vs observed per-session concurrency;
- whether children inherit/fork as intended.

### C1 — two-controller pilot

- 2 top-level controllers;
- total target 16–24 useful children;
- 8–12 per controller unless frontier size differs;
- 1–2 heavy test slots globally.

### C2 — controlled expansion

Only if C1 improves accepted-milestone wall-clock time without material rework/throttling:

- 3 controllers;
- ~24–36 total useful children.

### C3 — high-concurrency trial

Only if C2 remains beneficial:

- up to 4 controllers;
- ~32–48 total useful children.

Do not jump directly to `max=50` on one session or ~96 total children. If a later measured trial justifies it, change one variable at a time and preserve the prior setting/metrics.

### Scale-up metrics

- accepted milestone wall-clock time;
- useful saturation;
- controller/subagent rework rate;
- stale-base revalidation rate;
- integration backlog high-water mark;
- heavy-test contention;
- throttling/retry rate;
- user interventions;
- token/turn efficiency where observable.

### Result

Concurrency becomes an evidence-driven tuning problem, not a number-selection exercise.

---

## Cycle 6 — Make GitHub durable memory without turning it into an unbounded dump

### Problem

The user wants GitHub to function as Scratchpad/Notepad so good ideas, failed ideas, and reasons for rejection are never lost. That is valuable, but dumping raw transcripts/logs everywhere would make future agents slower and obscure authoritative decisions.

### Refinement

Use four durable record classes:

### A. `specs/` / design docs

Accepted design intent and interfaces.

### B. `plans/` / task packets

Executable decomposition, exact ownership, tests, skills, dependencies, stop conditions.

### C. `agent-runs/` / `portfolio-runs/`

Execution ledgers, lane/controller receipts, SHAs, verification evidence, rulings.

### D. `research/` / `audits/`

Exploration, rejected ideas, alternative approaches, source research, postmortems, six-cycle refinements.

Every rejected idea gets:

```text
idea
state = REJECTED | DEFERRED | SUPERSEDED
reason
reconsideration_trigger
superseded_by (if any)
```

Do not preserve raw hidden chain-of-thought or full transcript dumps. Preserve conclusions, evidence, alternatives, commands/results, and explicit rulings.

### Result

GitHub becomes reliable institutional memory without confusing historical exploration with current authority.

---

# Cross-cycle design additions

## 1. Shared-foundation controller is a first-class option

The project should not force every shared contract into Gate 0/1/2/3 ownership. When several controllers need a cross-gate contract change, create a temporary `controller/shared-foundation/<run_id>` owner. Consumer controllers pause only the dependent nodes; unrelated work continues.

## 2. Controller branches may be remotely durable; child branches usually should not be

Top-level controller branches are legitimate portfolio handoff surfaces and may be pushed so a separate Portfolio Integrator Codex instance can inspect immutable milestone SHAs. Per-subagent branches remain local by default; accepted child work becomes durable in the controller branch.

## 3. One controller branch is not one forever-running Codex session

A fresh Codex session may resume a controller from its durable ledger/receipt and exact branch SHA. Controller identity is a repository process identity, not the lifetime of one chat/thread.

## 4. Packet files are the primary handoff, not giant prompts

Future Codex prompts should be short:

- name governing issue/controller packet;
- name required process docs;
- point to the exact packet file;
- state current authorization;
- state stop verdict contract.

Exact values, interfaces, test commands, skills-by-phase, and ownership live in the packet. This reduces prompt drift and context duplication.

## 5. Final portfolio integration is serialized intentionally

The system optimizes everything *except* the final canonical-main acceptance. That single integration point is a feature, not an inefficiency; it prevents four controllers from racing the source of truth.

# Final verdict

**READY FOR DRAFT DESIGN REVIEW; NOT READY FOR EXECUTION YET.**

The multi-controller strategy is stronger after Superpowers alignment. The next planning deliverables should be:

1. a consolidated architecture/design spec;
2. skill-routing matrix;
3. standard controller packet and milestone contracts;
4. resource-lease model;
5. capacity-calibration experiment;
6. reusable orchestration-skill pressure-test plan;
7. rejected/deferred idea register.

Only after the user reviews the consolidated design should `writing-plans` be used to create the exact implementation/process activation plan.
