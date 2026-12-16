# VIP-RUL-131 — Permanent Continuous Architect–Orchestrator Coordination

**Status:** CURRENT ORCHESTRATOR LIFECYCLE POLICY
**Effective:** 2026-12-16
**Authority:** explicit Owner instruction conveyed in Principal Architect ruling
**Controller:** successor Codex Orchestrator `01a27cae-eb8f-72b1-901f-f27eb53a39a7`
**Coordination channel:** [Principal Architect conversation](https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b21f464-c070-83ed-af92-bf1aa22e5c2e)

## Decision and supersession

The Orchestrator assignment persists across task and milestone checkpoints.
The Orchestrator must maintain direct coordination with the Principal
Architect whenever the supported in-app browser mechanism is available. A
completed implementation, verification campaign, review, receipt, or milestone
is not authority to voluntarily terminate the Orchestrator turn. An instruction
to stop implementation applies to that task only unless it explicitly ends the
Orchestrator assignment.

This ruling supersedes earlier lifecycle wording only to the extent that it
directed or implied ending the Orchestrator turn after a completed milestone,
at an Architect decision boundary, or because no next directive had arrived.
Historical directives retain their original text and provenance. All task,
product, evidence, operational, resource, and security authority boundaries
remain unchanged.

The standard termination instruction is exactly:

```text
ARCHITECT_DIRECTIVE: TERMINATE_ORCHESTRATOR_TURN
```

An equivalent unambiguous Principal Architect instruction or a higher-authority
Owner instruction also authorizes termination. Platform-enforced limits,
coordination unavailability, mandatory safety stops, or technical failures can
interrupt the turn; they are recorded as `PLATFORM_INTERRUPTED` with an exact
resumable checkpoint, never represented as voluntary project completion.

## Operational cycle

1. Receive and validate the bounded directive against Owner authority and
   repository contracts.
2. Verify Git state, custody, dependencies, and permitted worktree before
   acting.
3. Execute only authorized work, with dependency-safe rolling-frontier
   scheduling and exclusive write ownership.
4. Independently verify the candidate and freeze immutable identities.
5. Persist an attributable, evidence-backed receipt.
6. Submit the receipt or blocker to the designated Architect conversation and
   request the next bounded directive.
7. Inspect the complete response, validate its authority and constraints, then
   continue authorized work.

Do not repeatedly submit identical receipts or assume that an unanswered
message authorizes more work. Do not manufacture activity while waiting. Release
completed task leases, retain only controller custody, preserve repository and
worker state, and wait using a supported mechanism. Do not claim uninterrupted
background execution when the host cannot keep the turn active.

## Controller states

- `ACTIVE_EXECUTION`
- `ACTIVE_VERIFICATION`
- `ACTIVE_CONSOLIDATION`
- `AWAITING_ARCHITECT_RESPONSE`
- `AWAITING_OWNER_AUTHORIZATION`
- `BLOCKED_PENDING_ADJUDICATION`
- `PLATFORM_INTERRUPTED`
- `ARCHITECT_AUTHORIZED_TERMINATION`

Task or milestone completion transitions to an appropriate active state or
`AWAITING_ARCHITECT_RESPONSE`; it does not imply
`ARCHITECT_AUTHORIZED_TERMINATION`. A blocked task enters
`BLOCKED_PENDING_ADJUDICATION`; continue useful independent work only where it
is already authorized and safe.

## Scope and safety

This policy changes Orchestrator lifecycle behavior only. It grants no
authorization for protected/archive media, model acquisition or inference,
provider/cloud activity, unauthorized egress, mounted app/Bridge qualification,
sandbox experiments, VM/user provisioning, security setting changes,
canonical-main mutation, product or Gate promotion, product acceptance,
destructive cleanup, or implementation outside a bounded directive.

Task packets, worker instructions, handoff records, and successor bootstrap
documents must distinguish task completion, milestone completion, waiting for an
Architect decision, and Orchestrator turn termination. They must carry forward
the exact authorization and safety boundaries relevant to the assigned work.

## Six-cycle policy refinement

1. **Purpose:** preserve a continuous Architect adjudication loop without
   confusing administrative checkpoints with authorization to end the role.
2. **Authority:** only explicit Principal Architect termination or higher Owner
   authority ends the turn; no task directive expands product authority.
3. **State:** enumerated waiting, blocked, active, interrupted, and terminated
   states make handoffs recoverable and unambiguous.
4. **Safety:** waiting never authorizes crossing a media, model, provider,
   native isolation, canonical-main, or Gate boundary.
5. **Resources:** completed task leases and unnecessary workers are released;
   no busy polling or invented tasks are allowed.
6. **Failure/recovery:** unavailable coordination or platform interruption is
   reported with the exact resumable checkpoint; no response is fabricated and
   no uninterrupted service is promised.

**Supersession record:** additive policy record created under VIP-RUL-131;
earlier directive wording remains preserved in its original historical
artifacts. The protocol application is in
[`THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`](THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md#341-rul-131--continuous-architectorchestrator-coordination-2026-12-16).
