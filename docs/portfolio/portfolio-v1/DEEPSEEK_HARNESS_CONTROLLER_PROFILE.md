# Portfolio-v1 DeepSeek Harness Controller Profile

**Status:** ACTIVE PREFERRED EXECUTOR PROFILE

This file defines the runtime/controller behavior expected when a Gate is driven by DeepSeek Harness. It supplements, but never overrides, canonical project authority, Gate-local coordinator state, shared contracts, or resource limits.

## Required preflight

A Gate root session must verify before substantive work:

- correct Gate worktree path and controller branch;
- current `origin/main` and Gate branch heads;
- Gate-local `COORDINATOR_STATE.md`;
- current canonical handoff and state-maintenance protocol;
- exact shared-contract bindings and cross-Gate dependency SHAs;
- availability of durable Goal controls;
- availability of goal-round continuation if autonomous continuation is intended;
- availability of at least one subagent delegation backend/tool if subagent execution is intended.

If capability verification fails, stop with `GOAL_BLOCKED_TECHNICAL` or a more specific Gate-local capability blocker.

## Root agent role

The root agent is controller/scheduler/integrator/verifier. Keep its live context deliberately bounded and prefer repository evidence over conversation history.

Continuously maintain a rolling READY frontier:

`verify authority -> discover READY work -> bind exact dependencies -> allocate ownership -> delegate -> collect -> verify -> integrate -> persist -> refill`

Never manufacture duplicate work to keep children busy.

## Durable Goal template

Use one durable Goal per Gate root session with semantics equivalent to:

> Advance this Gate to the highest scientifically defensible and currently authorized dependency-safe maturity state. Execute all genuine READY reversible work, using independent subagents where useful. Preserve exact authority/dependency SHAs and evidence classes. When no READY work remains, terminate as current-frontier complete or park/block on the exact dependency, authorization, architecture, or technical condition rather than inventing work or weakening the Gate.

Allowed frontier outcomes:

- `GOAL_COMPLETE_CURRENT_FRONTIER`
- `GOAL_PARKED_UPSTREAM_DEPENDENCY`
- `GOAL_BLOCKED_AUTHORIZATION`
- `GOAL_BLOCKED_TECHNICAL`
- `GOAL_NEEDS_ARCHITECTURE_REVIEW`

## Subagent operating rules

- Use separate-context children for genuine independent work.
- Child prompts must be complete and self-contained.
- Prefer one-shot children for bounded work; use continuable children only when later adjacent follow-up is genuinely needed.
- Read-only children may share the Gate worktree.
- Writer children require exclusive path ownership or isolated temporary child branch/worktree.
- Parent/controller integrates accepted child work.
- Completed child sessions should not remain active merely for context retention; durable repository artifacts are the memory.
- Temporary writer worktrees must be safely removed after integration and remote durability verification.

## Executor exclusivity

One active writer controller per Gate branch.

Preferred active executor: `DEEPSEEK_HARNESS`.

Codex is allowed for admin synchronization, fallback/recovery, or separately authorized verification. Codex must not write a Gate controller branch while a Harness writer controller is active on that branch, and Harness must not take over while Codex has an active writer task without an explicit handoff.

## Resource limits

DeepSeek Harness subagent availability does not expand portfolio-v1 heavy-resource authority.

- max candidate-writer Gate controllers: 2
- heavy local model/FFmpeg/runtime lease: 1
- canonical integration lanes: 1
- Git worktree administration: serialized

Research/review subagents may scale adaptively when genuinely independent and resource-light.

## Evidence discipline

Subagent reports are candidate evidence until independently verified against repository/runtime artifacts. Never promote child assertions merely because multiple children agree.

The canonical evidence classes remain `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE`. `NOT_OBSERVED` remains an availability/state marker.
