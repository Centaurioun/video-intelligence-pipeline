# Superpowers Compatibility Notes — Planning Research

**Status:** planning/research only. No runtime or Gate 1–3 execution authorization is created here.

## Why this note exists

The future multi-controller plan is intended to use Superpowers deliberately rather than merely name-checking skills in prompts. This note records the parts of the current Superpowers guidance that materially affect the orchestration design, including tensions that must be resolved before activation.

## Relevant Superpowers skills and their real role

### `using-superpowers`

- Skills are checked before action.
- Process skills come before implementation skills.
- `brainstorming` is mandatory before creative/architectural work.
- User/repository instructions outrank skills.
- Codex-specific guidance should be read rather than assumed from memory.

### `brainstorming`

- This project-level orchestration change is **architectural**, not a bounded edit.
- Architecture work must separate context discovery, alternatives, design, written specification, review, and only then implementation planning.
- Large multi-subsystem proposals should be decomposed into sub-project specs rather than forced into one monolithic implementation plan.
- Hard approval remains between design and implementation.

### `writing-plans`

- A plan follows an approved spec; it is not a substitute for one.
- Each task should be small enough to own a test cycle and a meaningful review gate.
- Tasks require exact files, interfaces, RED/GREEN commands, and no placeholders.
- Multiple independent subsystems should receive separate plans.

### `dispatching-parallel-agents`

- Parallelism is correct only across independent domains that do not share mutable state.
- One agent per independent problem domain is preferred over arbitrary fan-out.
- The parent must review results, check conflicts, and verify integrated behavior.

### `subagent-driven-development`

- Excellent fit for sequential execution of a well-defined task plan with a fresh implementer, task review, bounded fix loop, and final whole-branch review.
- Important incompatibility with the current rolling-frontier proposal: the current skill explicitly says **never dispatch multiple implementation subagents in parallel** inside one SDD controller, because it assumes a single shared implementation branch.
- Therefore the project must not claim to be using SDD while silently violating that rule. Instead:
  1. use `dispatching-parallel-agents` at the portfolio/controller frontier for truly disjoint task packets/worktrees;
  2. use SDD *inside* a packet/controller where implementation is sequential or where one implementer owns the packet at a time;
  3. preserve SDD's task review, bounded fix-loop, ledger, and final review principles in the project-specific controller protocol without pretending the exact upstream topology supports parallel writers.

### `using-git-worktrees`

- Isolation must be detected rather than assumed.
- Native worktree support is preferred when available.
- Baseline tests are required before implementation.
- Worktree cleanup must never destroy uncommitted/untracked work.

### `test-driven-development`

- Behavior-changing code requires observed RED before production code, then minimal GREEN and regression/refactor.
- This remains mandatory inside every implementation packet/controller lane.

### `systematic-debugging`

- No speculative fix stacking.
- Root-cause investigation precedes changes.
- Three failed fix attempts are an architectural warning, not a reason for a fourth blind fix.

### `requesting-code-review` + `receiving-code-review`

- Review is required after meaningful tasks/major features/before integration.
- Review input should be precise, not session-history dumps.
- External review findings are verified against the actual code/spec before implementation; neither blind acceptance nor reflexive rejection is allowed.

### `verification-before-completion`

- No completion/passing claim without fresh command evidence for the exact tree being claimed.
- Controller/subagent self-reports are evidence pointers, not proof.

### `finishing-a-development-branch`

- Final integration is a separate decision after fresh verification.
- Force push/delete/discard are never implicit cleanup actions.

### `writing-skills`

- New skills themselves require RED→GREEN pressure testing before deployment.
- Project-specific conventions generally belong in `AGENTS.md` / process docs rather than a proliferating skill catalog.
- A new skill is justified when it captures a reusable technique/pattern; not when it merely restates one Gate's task list.

## Codex-specific Superpowers guidance that changes this design

Current Codex guidance says:

- prefer isolated children with `fork_turns="none"` for context hygiene;
- V2 children are evicted automatically when slots are needed, so explicit child close is not a universal assumption;
- model + reasoning effort should be set/verified deliberately on spawns;
- waiting should be event-oriented/bounded, not short-poll loops;
- the actual tool surface is authoritative over stale documentation.

This means the project's old `close every child immediately` language should be rewritten as **dispose and mark terminal immediately; invoke explicit close only when the active harness exposes it**.

## Current OpenAI/Codex research boundary

Official OpenAI materials support multi-agent parallel work and built-in worktrees in Codex. The current open-source Codex configuration schema exposes `max_concurrent_threads_per_session`; Multi-Agent V2 configuration and exact effective counting/precedence have changed over time. Therefore the future plan must never assume `24`, `48`, or `50` is a guaranteed runtime capacity solely because a config file accepts it.

The correct policy is:

1. configure a proposed ceiling;
2. start a fresh Codex task/session;
3. verify the *effective* multi-agent mode and concurrency behavior;
4. run a bounded saturation probe;
5. scale only after measured capacity/throughput evidence.

## Key decision

**Do not create Gate-specific Superpowers skills.** Gate-specific requirements, task packets, stop conditions, and exact commands belong in specs/plans/controller briefs. A Gate-specific skill would duplicate project contracts, drift, and violate `writing-skills` guidance about project-specific conventions.

Potentially useful future skill candidate:

`orchestrating-rolling-frontiers`

This would be a reusable cross-project technique for multi-controller DAG scheduling, stale-base validation, integration backpressure, and portfolio milestone handoff. It must remain a **draft candidate** until pressure-tested according to `writing-skills`.

## Preserved rejected ideas

- **Rejected:** one gigantic "Gate-0 skill", "Gate-1 skill", etc.  
  **Reason:** task/spec content is project-specific and should remain in repository contracts/plans.
- **Rejected:** claim exact SDD compliance while running multiple implementation writers from one controller.  
  **Reason:** upstream SDD explicitly prohibits concurrent implementers in its own topology.
- **Rejected:** hard-code a global 50/96-agent promise before runtime verification.  
  **Reason:** configured ceilings are not the same thing as effective useful capacity.
- **Rejected:** duplicate reviewer agents solely to occupy slots.  
  **Reason:** parallel-agent guidance requires distinct independent problem domains.
- **Rejected:** let controller branches merge themselves into canonical `main`.  
  **Reason:** portfolio integration must remain single-writer and independently verified.
