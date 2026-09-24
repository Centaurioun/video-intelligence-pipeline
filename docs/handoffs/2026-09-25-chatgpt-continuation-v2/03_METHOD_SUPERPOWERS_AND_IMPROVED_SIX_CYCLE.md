# Method Handoff — Superpowers + Improved Six-Cycle Iterative Refinement

## Superpowers

For ChatGPT, Superpowers is available as a plugin/integration workflow when the session exposes it. Use it as a trigger-based methodology, not as a ritual checklist.

Repository process authority remains higher than methodology.

If the plugin is unavailable in a session, the project also has a local methodology mirror at:

/Users/yusuf/Repos/video-intelligence-pipeline/.agents/skills/

DeepSeek does NOT have the ChatGPT Superpowers plugin. DeepSeek prompts should tell it to read the relevant local SKILL.md files as read-only methodology and must explicitly prohibit tracking/committing .agents/**.

## Trigger routing

Use the relevant Superpowers skill when its trigger fires:

New architecture, behavior, subsystem, interface, portfolio structure:
brainstorming

Approved design requiring executable task breakdown:
writing-plans

Implementation requiring isolated filesystem:
using-git-worktrees

Two or more genuinely independent tasks:
dispatching-parallel-agents
subject to current repository rolling-frontier/concurrency rules

Feature, bugfix, refactor, behavior change:
test-driven-development

Unexpected failure, failed test, integration problem:
systematic-debugging BEFORE proposing/fixing

Completed work before integration:
requesting-code-review
when current repository process calls for review

Received review feedback:
receiving-code-review

Any success/completion claim:
verification-before-completion

Creating/editing project skills:
writing-skills

Do not use generic subagent-driven-development as a mandatory governing loop if current repository process authority has moved to throughput-first rolling-frontier execution.

## Current project process override

The current repository's Throughput-First Development Protocol is the governing ordinary execution process.

Important consequences:
- no fixed root quota;
- no agent-count objective;
- milestone-sized Goals;
- useful rolling-frontier concurrency;
- one product writer per owned path/domain;
- intermediate reviewer/certifier swarms are not normal execution;
- TDD and systematic debugging remain required;
- verification-before-completion remains required.

## What "Improved Six-Cycle Iterative Refinement" means in this project

This is a reusable architecture/portfolio/design reasoning protocol developed in the prior chat.

It is not six repetitions of the same answer.

Each cycle has three explicit phases:

BUILDER
Construct the best current model/options from verified evidence.

CRITIC / FALSIFIER
Actively try to disprove the Builder's claims using repository evidence, edge cases, contradictions, authority boundaries, stale-state risks, and dependency/write-domain conflicts.

REFINEMENT
Modify the candidate based on what survived. Record what changed, what was rejected, why it was rejected, and what evidence would cause reconsideration.

Each later cycle starts from the refined output of the earlier one, not from the original proposal.

The "improved" aspect is:
- falsification-directed, not merely pros/cons;
- repository/authority grounded;
- explicit assumption vs fact separation;
- rejected alternatives preserved;
- reconsideration triggers preserved;
- dependency/write-domain and convergence risk included;
- final action must be executable, scoped and authority-correct.

## Default six-cycle template

The exact labels may adapt to the problem, but the recommended generic structure is:

### Cycle 1 — Authority / Current-State Reconstruction

Builder:
Reconstruct exact current state, frozen authority, root heads, accepted frontiers, write domains, dependencies and known problems.

Critic:
Challenge stale handoffs, chat-only claims, historical vs current status, accidental evidence upgrades and hidden authorization assumptions.

Refinement:
Produce the smallest set of facts that are actually verified.

### Cycle 2 — Candidate / Option Generation

Builder:
Generate materially different solution options or root candidates.

Critic:
Reject duplicate work, micro-sharding, already-completed work, speculative scope and options not grounded in the repository.

Refinement:
Retain only genuine alternatives.

### Cycle 3 — Dependency / Contract / Write-Domain Falsification

Builder:
Map bases, consumers, write domains, shared surfaces and exact upstream dependencies.

Critic:
Try to find:
- same-file overlap;
- hidden hard dependency;
- stale base;
- shared-contract mutation;
- semantic conflict invisible to Git;
- authority widening.

Refinement:
Classify:
INDEPENDENT
SOFT_DEPENDENCY
HARD_DEPENDENCY
BLOCKED
or the task-specific equivalent.

### Cycle 4 — Behavioral / Adversarial Falsification

Builder:
State the preferred behavior/design.

Critic:
Attack it with load-bearing edge cases, forgery/fail-open cases, invalid/absent data, VFR/timebase issues, restart/recovery paths, caller misuse and test-efficacy gaps.

Refinement:
Narrow to the minimum fail-closed design that survives.

For portfolio-only work this cycle can instead be wall-clock/rework falsification.

### Cycle 5 — Authority / Safety / Convergence / Wall-Clock Value

Builder:
Estimate project-completion benefit and define execution boundaries.

Critic:
Ask whether the proposal:
- actually shortens critical path;
- creates later convergence debt;
- requires protected media/provider/model activity;
- requires main mutation;
- requires new shared authority;
- creates irreversible choices too early.

Refinement:
Remove, defer or narrow low-value/high-risk work.

### Cycle 6 — Final Composition

Builder:
Compose the best surviving design/portfolio/action.

Critic:
Try one final time to split/merge/defer it, expose contradictions and identify unresolved owner decisions.

Refinement:
Produce:
- final recommendation;
- exact status;
- exact next action;
- write domain;
- dependencies;
- acceptance evidence;
- rejected alternatives;
- reconsideration triggers;
- open owner decisions.

## Required evidence discipline inside Six-Cycle

Every cycle should distinguish:

VERIFIED FACT
directly supported by current Git/repo/test evidence.

RECORDED CLAIM
present in a handoff/report but not independently reproduced.

INFERENCE
a reasoned conclusion from verified facts.

PROPOSAL
a future design/action not yet authorized.

NOT_OBSERVED
evidence/state unavailable.

Do not silently move a statement upward in strength.

## Root G/H special use

For the next chat's G/H work:

Phase 1:
Run independent brainstorming + Six-Cycle using only current repo authority plus:
- Root G prompt/result;
- Root H prompt/result.

Write that independent assessment to GitHub.

Phase 2:
Only after Phase 1 is durable, read the prior portfolio expansion prompt/result and prior-ChatGPT notes.

Then run a second comparative Six-Cycle:
- compare independent result with prior result;
- identify agreements;
- falsify disagreements;
- preserve rejected alternatives;
- resolve real owner decisions;
- derive the final action.

Do not let the prior portfolio answer anchor the Phase-1 result.
