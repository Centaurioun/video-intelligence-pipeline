# Goal-Oriented Codex Orchestration — Capability Pilot Design

**Date:** 2026-10-05  
**Status:** PROPOSED SPIKE DESIGN — NO PRODUCT IMPLEMENTATION  
**Decision:** `docs/decisions/2026-10-05-goal-oriented-codex-orchestration-direction.md`

## 1. Purpose

Test the smallest useful claim underlying the proposed new execution model:

> Can one pinned Codex controller coordinate multiple isolated child workers, keep its own context focused on orchestration, receive compact file-backed handoffs, reconcile worker results, and stop only at explicit controller/owner boundaries — without Yusuf manually relaying intermediate prompts and receipts?

The pilot is intentionally read-only with respect to product code.

It is a capability experiment, not the permanent orchestration implementation.

## 2. Non-goals

The pilot does not:
- modify product source or tests;
- modify Atlas/controller/contract registry/progress;
- create B-Minimal+ authority refs;
- implement E02/E03/E04/E05;
- create permanent project custom-agent role files;
- prove archive-scale unattended operation;
- permit protected/archive media;
- permit model download/provider activity;
- permit production render/export;
- promote any Gate.

## 3. Capability census before dispatch

Before creating any worker, the controller must inventory the actual orchestration primitives exposed in its current Codex harness.

It must distinguish at least:

- **isolated subagent spawn** such as `spawn_agent`;
- **peer/top-level Codex thread or task creation**, if exposed;
- same-child follow-up/resume;
- child/thread status listing;
- bounded wait/event mechanisms;
- any app-server or bridge primitive actually callable from the controller.

Do not infer peer-thread support merely because subagents exist.

Record each capability as:

`SUPPORTED`, `NOT_SUPPORTED`, or `NOT_OBSERVED`.

The target architecture prefers persistent peer worker threads for bounded work. Native subagents remain a fallback and specialist mechanism.

## 4. Model / reasoning routing

The pilot controller itself is launched by the user as:

- model family: **Luna**
- reasoning effort: **High**

Every worker created by the controller should be requested/configured as:

- model family: **Luna**
- reasoning effort: **Medium**

This applies to:
- peer/top-level worker threads/tasks;
- native subagents used as fallback;
- optional nested read-only helper agents.

The capability census must record separately:

- whether worker model can be selected explicitly;
- whether worker reasoning effort can be selected explicitly;
- whether workers inherit the parent model/reasoning when no override is provided;
- the actual observed model/reasoning of each worker where the harness exposes it.

Do not invent a model identifier. Use the actual Luna identifier exposed by the harness/configuration.

If explicit Luna Medium routing is unavailable:
- use the safest supported worker mode without silently changing the requested model;
- record the mismatch accurately;
- preserve the orchestration-capability result separately from the model-routing result.

## 5. Pilot controller

Use one pinned Codex session as:

`VIP ORCHESTRATION PILOT CONTROLLER`

Controller rules:
- does not write product code;
- does not edit shared controller state;
- dispatches exactly three independent read-only child investigations;
- prefers isolated child context (`fork_turns: none` where supported);
- records child identity/status;
- continues orchestration work while children run;
- does not short-poll;
- receives compact child summaries;
- reads full handoffs from files/Git only when needed;
- produces one final pilot receipt.

The controller may use its own read-only helper agents if needed, but must not create hidden product writers.

## 6. Three worker probes

All three are read-only and intentionally independent.

### Worker A — E02 current-state probe

Goal:
- independently read current E02 core, dependencies, state, and known B-Minimal+ E02-vNext findings;
- return a compact statement of what is READY, what is blocked, and what evidence is authoritative.

No design changes.

### Worker B — E03 dependency-impact probe

Goal:
- independently read E03 current dirtiness and the planned E02 successor impacts;
- classify what is already known versus what cannot be known until an E02 successor exists.

No E03 design or implementation.

### Worker C — E-chain DAG probe

Goal:
- independently derive the current E-chain:
  `E02 -> E03 -> E04 -> E05`
- identify serial constraints and currently preparable read-only work;
- identify owner/authority gates without proposing implementation.

## 7. Handoff contract

Each child writes a small report file under a controller-owned pilot-local ignored workspace.

Workers do **not** commit or push independently during this spike.

After all workers finish, the controller alone may write the final pilot receipt and bounded pilot evidence under:

`docs/agent-runs/run-20261005-goal-oriented-codex-orchestration-pilot/**`

on the planning branch.

This preserves one-writer semantics while still proving file-backed handoff.

Required machine-readable summary:

```json
{
  "worker_id": "...",
  "task": "...",
  "status": "DONE|BLOCKED|NEEDS_CONTEXT",
  "authoritative_refs": ["..."],
  "findings": ["..."],
  "blockers": ["..."],
  "concerns": ["..."]
}
```

The child returns conversationally only:
- status;
- report path;
- one-line finding count;
- blocker count.

The controller must not request the full report to be pasted into the conversation.

## 8. Controller reconciliation output

The controller produces one final pilot receipt containing:

- controller identity;
- observed multi-agent tool/version capability;
- whether isolated child spawning worked;
- whether child follow-up/resume worked;
- whether children ran concurrently;
- whether a child could use an allowed read-only helper child if tested;
- requested versus observed model/reasoning for each worker;
- report paths;
- worker outcomes;
- disagreements between workers;
- how disagreements were reconciled;
- approximate controller-context impact where observable;
- any user interaction required;
- failure/recovery behavior;
- recommendation: `PASS`, `PARTIAL`, or `FAIL`.

## 9. Failure injection

One bounded failure/recovery probe is required.

Preferred method:
- give one child an intentionally incomplete but non-destructive context pointer;
- child must return `NEEDS_CONTEXT`;
- controller supplies the missing pointer through the supported follow-up/resume mechanism;
- the same child completes without being replaced solely because it asked for context.

This tests controller-to-child continuation without risking repository changes.

If the harness cannot safely perform this exact probe, record `NOT_SUPPORTED` rather than inventing behavior.

## 10. Success criteria

### PASS

All must hold:
1. controller demonstrates a supported mechanism for creating/controlling **peer or top-level worker threads/tasks** without Yusuf relaying their prompts;
2. controller also records native isolated-subagent capability separately rather than conflating it with peer workers;
3. controller creates/coordinates three isolated workers without Yusuf relaying their prompts;
4. at least two workers demonstrably overlap in execution time or are dispatched as a parallel batch;
5. workers return compact summaries while full results remain file-backed;
6. controller correctly reconciles the three reports;
7. failure/recovery follow-up works on the same worker, or the harness clearly provides an equivalent documented mechanism;
8. no product/shared-controller mutation occurs;
9. controller alone durably records the final pilot evidence;
10. no intermediate owner intervention is required.

### PARTIAL

Core dispatch/reconciliation works but the preferred architecture cannot yet be proven in full.

Examples:
- only native subagents are exposed and peer/top-level thread creation is not callable from the controller;
- exact nested read-only helper test is unavailable;
- observable timing evidence is unavailable;
- same-worker resume is unavailable but an equivalent bounded recovery primitive exists.

If only subagents are available, the pilot is **PARTIAL**, not PASS.

### FAIL

Any load-bearing failure:
- controller cannot dispatch isolated workers at all;
- results require Yusuf to manually relay messages;
- workers cannot return durable/file-backed handoffs;
- controller loses child identity/state;
- shared/product files are mutated;
- failures cannot be recovered without restarting the entire controller Goal.

## 11. Six-cycle refinement applied to pilot

### Cycle 1 — Strip product risk
No product code or Atlas/controller mutation.

### Cycle 2 — Separate unknowns
Test orchestration primitives before permanent custom roles.

### Cycle 3 — Minimize context
Children receive focused briefs and write full reports to files.

### Cycle 4 — Test concurrency safely
Three independent read-only probes avoid write conflicts.

### Cycle 5 — Test recovery
One controlled `NEEDS_CONTEXT -> follow-up -> DONE` path.

### Cycle 6 — Make the result decision-bearing
PASS/PARTIAL/FAIL directly determines the next architecture step.

## 12. Post-pilot routing

If PASS:
1. use pilot evidence to draft permanent Goal-Oriented Codex Orchestration v1 architecture;
2. define repository-versioned custom roles:
   orchestrator, explorer, implementer, verifier, reviewer, reconciler;
3. define task-packet and receipt schemas;
4. obtain owner review;
5. write implementation plan;
6. first real Goal pilot: E chain.

If PARTIAL:
- retain the proven mechanisms;
- if peer/top-level worker creation is the missing piece, evaluate the smallest app-server/MCP orchestration bridge rather than pretending subagents are equivalent;
- redesign only missing pieces;
- rerun the narrow failed probe.

If FAIL:
- do not build the permanent system on the failed assumption;
- choose either native subagent-only orchestration or a small app-server/MCP bridge architecture and re-brainstorm that subsystem.

## 13. Role architecture deferred from this spike

Target roles remain:

- **orchestrator:** scheduler/reconciler, no ordinary product writes;
- **explorer:** read-only repository/evidence discovery;
- **implementer:** exclusive bounded writer;
- **verifier:** exact-candidate verify-only;
- **reviewer:** diff/spec review;
- **reconciler:** controller/Git state comparison, initially read-only.

Permanent `.codex/agents/*.toml` files are deliberately not created until the pilot confirms the execution model.

## 14. Existing project state preserved

At this design baseline:
- current-scope progress is 54% BUILD_GREEN / 52% VERIFIED;
- B05 primary is VERIFIED and adopted;
- repaired Manifest-v2 F3 is exact VERIFIED_PASS;
- C03 Task3+Task4 conform to governing v1.0.2, but full C03 remains incomplete;
- E02 is the sole READY H3 in the current progress file;
- B-Minimal+ P0a is blocked on controller-authority semantics and accepted-root uniqueness, not on an active shared writer.

The pilot must not change any of these dispositions.