# Goal-Oriented Codex Orchestration Pilot — Six-Cycle Design Self-Review

**Date:** 2026-10-05  
**Status:** READY_FOR_USER_REVIEW  
**Reviewed artifacts:**
- `docs/decisions/2026-10-05-goal-oriented-codex-orchestration-direction.md`
- `docs/superpowers/specs/2026-10-05-goal-oriented-codex-orchestration-pilot-design.md`

## Cycle 1 — Intent fidelity

The design directly targets the user's actual pain: manual routing between ChatGPT and Codex, repeated prompt boilerplate, waiting, and receipt copy/paste. It does not optimize for agent count.

Result: PASS.

## Cycle 2 — Capability separation

The first draft conflated isolated subagents with persistent peer Codex threads/tasks.

Correction:
- added an explicit capability census;
- peer/top-level worker creation and subagent spawning are recorded separately;
- subagent-only orchestration can no longer receive full PASS.

Result: PASS after amendment.

## Cycle 3 — Context and token hygiene

The design keeps long worker reports out of the controller transcript:
- workers write focused report files;
- conversational returns stay compact;
- the controller reads full artifacts only when needed.

Permanent role definitions are deferred until the execution primitive is proven.

Result: PASS.

## Cycle 4 — Write safety and concurrency

The spike contains no product/shared-controller writers.

Workers do not push independently.
The controller is the only writer for final pilot evidence on the planning branch.

This avoids testing orchestration and Git multi-writer integration simultaneously.

Result: PASS.

## Cycle 5 — Failure and recovery

The pilot includes one deliberate:
`NEEDS_CONTEXT -> same-worker follow-up/resume -> DONE`
probe.

If the harness lacks that exact primitive, it must report `NOT_SUPPORTED`; no behavior may be invented.

Result: PASS.

## Cycle 6 — Decision usefulness

Outcomes are decision-bearing:
- PASS -> design permanent Goal-Oriented Codex Orchestration v1;
- PARTIAL -> preserve working pieces and address only the missing execution primitive, including a minimal app-server/MCP bridge if peer workers are unavailable;
- FAIL -> do not build the permanent design on the failed assumption.

Result: PASS.

## Superpowers architectural self-review

### Placeholder scan
No unresolved TODO/TBD placeholders in the pilot design.

### Internal consistency
The decision and pilot agree on:
- controller is not the ordinary product writer;
- Git/file-backed state beats transcript transport;
- nested writers are deferred;
- owner gates remain explicit;
- B-Minimal+ P0a is a separate blocked architecture lane.

### Scope
The pilot is intentionally narrower than the permanent architecture.

It tests orchestration capability only and does not prematurely implement:
- custom role files;
- task-packet schemas;
- production worker orchestration;
- Atlas/controller mutation;
- E implementation.

### Ambiguity
The material ambiguity in the first draft—peer threads vs subagents—was corrected before this review.

## Current recommendation

The written pilot design is ready for owner/user review.

Do not write an implementation plan and do not run the Codex spike until the user explicitly approves the written design.
