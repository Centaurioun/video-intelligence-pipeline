# Proposed Goal and Controller patch (not applied)

This is an exact proposed patch for approval. The current user-provided Coordinator/Goal prompt is an attachment, not a checked-in file. Apply its Goal insertion after the paragraph that defines the execution model. Repository changes require separate approval; historical issue-specific Goal files are not to be rewritten.

## Proposed Goal insertion

```text
### Native Portfolio root dispatch (mandatory)

The logical Portfolio is `vip-v2-execution-portfolio-20261009-v1`; use its adopted Atlas/DAG and current durable state. A native Codex peer means a separately addressable top-level Codex thread. An in-process `collaboration.spawn_agent` subagent is not a peer and must never be reported or counted as one.

Before execution, bind current `origin/main`, execution/source branch and SHA, Portfolio manifest/DAG, exact task grant, accepted input/interface fingerprints, exclusive path ownership, isolated branch/worktree, resource lease, requested/effective model evidence and durable handoff path. Compute READY nodes from dependencies and grants. Do not dispatch blocked or merely planned tasks.

For every independent READY node, create a separate native Codex thread using the currently verified app mechanism (`fork_thread` from the Portfolio Controller, then `send_message_to_thread`; use `create_thread` only after its project/argument contract has been successfully verified). Dispatch all dependency-safe roots without waiting for another root to complete. Each initial peer packet MUST contain Portfolio/DAG node, run/lane IDs, exact base SHA, absolute repo/worktree path, branch, exclusive writable paths, allowed operations and exact safe verification commands, consumed fingerprints, resource lease, forbidden operations, assigned reviewer, stale-base rule, stop conditions and required durable state path. Record returned thread ID and turn ID before continuing.

Monitor with `wait_threads` cursors; retrieve independent results with `read_thread`. Verify each peer's durable Git/state handoff, exact base, ownership, fingerprints and checks before disposition. On every terminal disposition recompute DAG READY state and refill released capacity immediately if authorized work exists. Do not claim automatic scheduling, rolling refill, effective model compliance or lifecycle completion unless directly observed. Preserve failed/ambiguous dispatch evidence and inspect app inventory before retrying. If native creation is unavailable, stop and report BLOCKED; `spawn_agent` is not an equivalent fallback. A separately authorized human-launched top-level instance may be used as a clearly labeled manual fallback.

No source write begins without a lane-specific source/test grant and all dependency/interface acceptance conditions. Completion of a thread is not task acceptance. Use one non-main integration owner; canonical main integration needs separate authority.
```

## Proposed insertion for `AGENTS.md`

Insert after the current authority item 4 (top-level Codex sessions / PARALLEL_PORTFOLIO):

```text
Native Codex roots are separate top-level Codex threads, not `spawn_agent` subagents. Before an execution Goal starts, the Controller MUST verify an available native creation-and-continuation sequence and record each returned thread/turn ID in durable Portfolio state. Use the app's observed native thread tool; a successful in-process subagent call does not satisfy peer dispatch. Dispatch every independent READY authorized node concurrently, then monitor asynchronously and refill after each disposition. No persistent scheduler, model setting, project inheritance, worktree isolation, or background continuation may be assumed without live evidence. If native dispatch fails or returns an ambiguous result, inspect app thread inventory before retry; never silently switch execution mode.
```

## Proposed insertion for `.orchestration/remaining-work/CONTROLLER_START_HERE.md`

Insert under its Goal-start preflight, before dispatch:

```text
Native peer preflight is required for PARALLEL_PORTFOLIO: (1) resolve existing Portfolio, Atlas/DAG and durable state; (2) verify current canonical/source SHAs, grants, input fingerprints and READY nodes; (3) resolve requested Luna/medium model and capture the supported effective-model evidence; (4) allocate exclusive branch/worktree, path set and resource lease per peer; (5) use native Codex thread creation plus continuation, recording threadId/turnId before another dispatch; (6) prove distinct peers are in flight; (7) monitor with wait_threads and retrieve with read_thread; (8) disposition/verify handoffs and refill the rolling frontier. A `spawn_agent` child is not a native peer. If no native thread sequence works, mark dispatch BLOCKED and surface the exact error. Do not run serial preflights instead of dispatching READY work, and do not infer persistent or cross-session scheduling from a live wait call.
```

## Proposed new checked-in artifacts

- New versioned template: `docs/goals/vipv2-portfolio-controller-goal-template.md` containing the Goal insertion above plus a version/change record.
- New Portfolio manifest and append-only scheduler state: `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json` and lane event records. The schema and fields are in `permanent-dispatch-restoration-spec.md`; initialize from the existing H0/DAG rather than copying or restarting it.
- Protocol extension to `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md` covering tool sequence, lifecycle, persistence and manual-vs-automatic boundary.
- Codex app/harness configuration repair for project-bound `create_thread` arguments/effective model evidence only if product owners want those features. The verified `fork_thread` path currently permits native threads but does not prove durable scheduling.

Acceptance test after approval: launch two genuinely independent authorized READY top-level roots; verify separate native thread and turn IDs plus simultaneous `active/inProgress`; verify separate terminal state and Git-backed handoff; disposition one and launch a genuinely newly READY node in the freed capacity; verify append-only Portfolio receipt and stale-base refusal. Do not manufacture a task. Any criterion without observed evidence remains `NOT_OBSERVED`.
