# VIP V2 Portfolio Dispatch Event Contract v1

This is an append-only event contract for the single existing Portfolio. It is a durable record format, not a scheduler, task grant, mutable live state, or evidence that any worker has been dispatched. No event log is initialized by this documentary change.

## Storage and integrity

- Store one JSON object per line in `events.jsonl` only when a separately authorized controller operation has a real event to record. Never rewrite or compact prior events in place.
- Each line validates against `dispatch-events.schema.json`; evidence properties are closed and typed, and event-specific required evidence is conditional on `event_type`. Every event binds a non-empty `goal_id`; classification and lane-allocation events also bind a classification. Classification requires a non-empty DAG node ID and 40-character Git base SHA. Lane allocation requires non-empty run/lane/node/Goal IDs, an authorized non-empty grant ID/status, exact non-empty project/CWD/branch/worktree bindings, a Git base SHA, exclusive paths, permitted operations, a reviewer, and a resource lease. `dispatch_failed` requires a non-empty idempotency key. Event-specific statuses reject impossible failure and retirement states. Other `evidence.status` values use the peer lifecycle enum from `peer-state.schema.json`. `sequence` is contiguous per Portfolio, `event_id` is unique, and `previous_event_sha256` binds the exact UTF-8 bytes of the prior canonical JSON line (first event uses `null`).
- Canonical encoding is UTF-8 JSON, sorted object keys, no insignificant whitespace, newline-terminated; hash is SHA-256 of the canonical prior line excluding its terminating newline.
- Event records are sanitized. Never store credentials, protected paths/content, model/cache contents, or full prompts. Record packet SHA-256 and durable packet path instead.

## Event order and idempotency

1. `node_classified` requires a Goal ID, DAG node, classification, dependencies, explicit grant status, source/base SHA, consumed fingerprints and readiness status.
2. `lane_allocated` requires unique Goal/run/lane, classification, exact project/CWD, worktree/branch/base, exclusive paths, permitted operations, safe commands, reviewer, grant status, resource class and lease. The schema rejects incomplete bindings.
3. `thread_create_requested` records the idempotency key, task grant, exact `create_thread` target/project/CWD/branch/worktree/base, exclusive paths, permitted operations, safe commands, consumed fingerprints, requested model/reasoning, reviewer, resource lease and packet digest. It is not a created thread.
4. `thread_created` records the returned native thread ID. If an API response is ambiguous, inventory lookup by idempotency key/title/run metadata is mandatory before retry. Duplicate creations are quarantined and never both run.
5. `turn_observed` records first or follow-up turn IDs and observed lifecycle. `progress_observed` requires native thread ID, monitor cursor and lifecycle status.
6. `dispatch_failed` requires a non-empty envelope idempotency key, `BLOCKED` or `DISPATCH_FAILED` evidence status and a failure reason. `handoff_recorded` points to immutable Git base/head/tree, changed paths, verification results and compact receipt. `disposition_recorded` records parent acceptance/rejection/stale outcome, reviewer SHA and reason.
7. `frontier_refill_decision` records whether a newly READY authorized task was launched or why it was not. Only observed fresh dispatch counts as refill.
8. `terminal_inactive` requires `TERMINAL_INACTIVE` status and marks a completed/failed peer retired after durable handoff and disposition. If supported, close/archive after the record is durable; otherwise never reuse it.

## Fail-closed rules

- `FRESH_NATIVE_THREAD_REQUIRED`; ordinary forks and in-process subagents do not satisfy root creation.
- No write turn without a current task grant, exact base, accepted consumed contracts, verified project/CWD/worktree/branch and non-overlapping exclusive paths.
- Any base/contract change marks affected running descendants `STALE_IN_FLIGHT`; stale success is not integrable until rebased/reconciled under authority and reverified.
- A thread completion is not acceptance. Parent verifies exact Git state and handoff before disposition.
- Controller-driven dispatch, asynchronous monitoring/refill and persistent unattended scheduling are separate capabilities. No autonomous scheduling is implied by this event journal.
- One non-main integration owner controls convergence. Canonical-main integration requires a separate exact owner decision.
