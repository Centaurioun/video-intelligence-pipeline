# C03 Independent Review F03 — Lifecycle and Admission

- Task: VIP-EX-033 / F03
- Review base: `0b05a9447904116b407142be100eb3bec0abfb23` (`2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5`)
- Scope: source-only review of `src/vip_fvs/local_v2_session.py` and its focused unit tests; no media, provider, model, or app activity.
- Disposition: **NEEDS REPAIR — one concrete result-publication race; otherwise lifecycle controls are substantially present.**

## Finding F03-1 — shutdown is not atomic with result publication (MEDIUM)

`LocalV2ServingSupervisor.search()` holds `_lock` while sending and receiving, but `close()` deliberately avoids waiting for that lock: it sets `_shutdown_requested`, marks `_closed`, and concurrently terminates the child (`local_v2_session.py:719-728`). After `_receive()` returns, `search()` checks `_shutdown_requested` and `_closed` at `:687-689`, then validates and returns the result at `:693-696`. There is no synchronization between that check and the return.

Counterexample interleaving:

1. Search receives a valid result; `_receive()` returns.
2. Search observes both shutdown indicators false at `:688`.
3. The search thread is descheduled before `return response["result"]`.
4. Another thread calls `close()`, sets shutdown and completes termination.
5. Search resumes and returns the result after `close()` has completed.

This refutes the absolute “late child result after shutdown is refused” statement in the R261 receipt (`docs/agent-runs/2026-12-09-r193-runtime-readiness/R261_LOCAL_V2_PRODUCT_SERVING_IMPLEMENTATION_RECEIPT.md:162-165`) if “after shutdown” includes shutdown between the current check and publication. The existing regression at `tests/vip_fvs/unit/test_local_v2_session.py:210-255` pauses `_receive()` until connection closure, so it covers shutdown before the check, not this post-check interleaving.

**Minimal recommendation:** define a result-publication linearization point synchronized with shutdown. For example, protect the final closed/shutdown check plus handoff of the result with a separate short-held lifecycle/publication lock; `close()` sets terminal state under that same lock before terminating. Do not reuse `_lock`, since `close()` must remain able to interrupt active IPC without waiting for the search lock. Add a deterministic barrier test that pauses immediately after the existing shutdown check, calls and completes `close()`, then resumes and asserts no result is returned. Also test the opposite ordering (publication wins first) to pin the intended linearization semantics.

Alternative: an atomic state/generation check combined with a second check immediately before publication narrows but does not close the race; it still needs an atomic compare/commit or shared lock. Severity is medium because it requires a narrow scheduling window and affects local result delivery after explicit close, while the child is still terminated and authority is not expanded.

## Lifecycle and drain assessment

- **Parent/child ownership:** the parent supervisor owns the pipe, process, deadline, termination, and reaping (`:573-586`, `:700-743`); the child owns runtime construction and search (`:59-137`). This is a coherent split.
- **Admission:** production startup checks the ordinary admission tuple and binds its fields to the signed serving scope before calling the one-shot reservation (`:199-227`). A malformed tuple fails closed (`:201-203`). The reservation is durably consumed before runtime construction. This means a construction failure or parent timeout can consume the grant without producing a usable session; reopening with the same grant should fail rather than silently replace the attempt. This is a conservative and coherent stop disposition, but the caller-facing recovery contract should require a newly authorized grant. No replacement path is exposed in this class.
- **Bounded timeout and stop:** parent waits use the monotonic deadline in `_receive()` (`:632-662`); child idle waits are bounded by its session deadline (`:85-97`). Termination allows three bounded joins around join/terminate/kill (`:700-712`) and reports `LOCAL_V2_CHILD_REAP_FAILED` if still alive. `_terminate()` closes IPC in `finally` (`:713-717`). Timeout marks the supervisor closed before reaping (`:645-647`), preventing reuse after terminal failure.
- **Drain/replacement:** close requests child shutdown only when it can own the supervisor lock (`:730-743`); under contention it sets the shutdown event and terminates immediately (`:719-728`). This is stop/abort, not graceful draining of the active query. The busy/abort disposition is internally consistent with avoiding a result after cancellation, subject to F03-1. There is no in-place process replacement; one-shot reservation semantics prevent accidental retry with the same admission.
- **Stale completion:** child verifies expiry after query/resource checks before sending a result (`:115-121`); parent verifies its deadline again after receive (`:654-657`) and checks shutdown before response publication (`:687-689`). These guards handle ordinary late completion, with the check-to-return race above as the residual gap.

## Timeout limitation / uncertainty

`_receive()` calls `Connection.poll(remaining)` and then `Connection.recv()` (`:637-650`). `poll()` establishes that data is readable, not necessarily that a complete framed pickle has arrived. If the child is paused after making a partial frame readable, `recv()` may wait beyond the monotonic deadline. In the intended private parent-child protocol, the child sends bounded structured responses and termination occurs on ordinary timeout, so I did not establish a practical production trigger. If “bounded timeout” is intended as a hard wall-clock guarantee under arbitrary partial IPC writes or process suspension, add a framed-read strategy with a deadline or a watchdog that can interrupt the blocking receive, and test a partial-frame peer. I leave this as a limitation to clarify, not a second confirmed finding.

## Verification and evidence limits

This was a static source review plus inspection of existing model-free tests; no tests were run. No runtime, process fault-injection, model, media, or app behavior was observed. The finding is based on a concrete thread interleaving at the source-level check/return boundary.
