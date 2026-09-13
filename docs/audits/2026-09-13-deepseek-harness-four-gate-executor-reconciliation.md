# DeepSeek Harness Four-Gate Executor Reconciliation

**Date:** 2026-09-13  
**Disposition:** `FOUR_GATE_EXECUTOR_PROFILE_DEEPSEEK_HARNESS_ACTIVE`

## Verified starting state

The four-Gate portfolio topology was already bootstrap-certified and reconciled before this amendment. The persistent topology remains one admin worktree plus four Gate worktrees. Scientific Gate definitions, evidence classes, protected-media boundaries, shared-contract rules, and maturity states are unchanged.

## User-authorized change

The user explicitly chose DeepSeek Harness as the preferred Gate execution/controller runtime because it can provide durable Goals and separate-context subagent delegation. Codex remains available for admin synchronization, fallback/recovery, or separately authorized verification.

The governance layer is now executor-agnostic: repository authority and exact Gate SHAs control behavior, not a specific agent product.

## DeepSeek Harness capability facts checked against current official documentation

- DeepSeek Harness is an open-source plugin-based agent harness.
- The Goal package supports one durable completion objective per session across restart/resume/fork.
- A Goal records completion state and does not itself schedule repeated work; automatic continuation requires the goal-round driver/equivalent continuation capability.
- Subagent delegation is separately enabled through a subagent service/provider/tool composition.
- Subagents run in separate context and require complete self-contained prompts; one-shot and continuable child modes are available when the selected provider supports them.

Therefore every Gate controller must positively verify Goal/continuation/subagent capabilities before relying on them.

## New authority surfaces

Canonical main now contains:

- `docs/superpowers/specs/2026-09-13-deepseek-harness-four-gate-executor-amendment.md`
- `docs/portfolio/portfolio-v1/DEEPSEEK_HARNESS_CONTROLLER_PROFILE.md`
- `docs/portfolio/portfolio-v1/resource-policy-v2.yaml`
- `docs/superpowers/plans/2026-09-13-deepseek-harness-four-gate-activation.md`

Each Gate controller branch now carries an updated `COORDINATOR_STATE.md` declaring DeepSeek Harness the preferred active executor, Codex a non-co-writer fallback/admin executor, and the current-frontier durable Goal semantics.

## Goal/frontier semantics

A Gate Goal means: advance only that Gate to the highest currently authorized, dependency-safe, scientifically defensible frontier. It must stop/park rather than invent work when blocked by upstream evidence, authorization, architecture review, or technical capability.

Allowed portfolio Goal outcomes:

- `GOAL_COMPLETE_CURRENT_FRONTIER`
- `GOAL_PARKED_UPSTREAM_DEPENDENCY`
- `GOAL_BLOCKED_AUTHORIZATION`
- `GOAL_BLOCKED_TECHNICAL`
- `GOAL_NEEDS_ARCHITECTURE_REVIEW`

## Subagent policy

The root Harness agent is controller/scheduler/integrator/verifier. Independent bounded work should be delegated to self-contained children where useful. Read-only children may share a worktree. Writer children require exclusive path ownership or an isolated temporary child branch/worktree. Temporary child worktrees are not permanent topology and must be safely removed after integration/durability checks.

## Resource-policy preservation

Executor replacement does not widen portfolio resource authority:

- four logical Gate controllers;
- max two simultaneous candidate-writer Gate controllers;
- max one heavy local model/FFmpeg/runtime execution lease without new measured authority;
- canonical integration budget one;
- shared contracts remain immutable for the current epoch unless separately reconciled.

## Gate maturity preservation

- Gate 0 remains `M3_SYNTHETIC_READY`; its immediate frontier is the Stage-B architecture/evidence-semantics review.
- Gates 1, 2, and 3 remain `M1_CONTRACTED` with no outcome evidence silently created by the executor transition.

## Immediate activation sequence

1. Run one bounded Codex admin synchronization task to fetch/fast-forward the existing admin and Gate worktrees to the new remote authority without starting Gate work.
2. Open four fresh ChatGPT Gate-coordinator conversations.
3. Each coordinator verifies current authority and produces a Gate-specific DeepSeek Harness Goal/root-controller prompt.
4. Harness capability preflight must pass before a Goal/subagent workflow is claimed active.

No new permanent worktrees are required.
