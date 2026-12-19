# RUL-398 Wave E — Integrated Generated Trace

`wave_e.py` combines AF_UNIX release negotiation, concurrent Desktop-like/MCP-like generated clients, owner death, and resource-lock exclusion. No production application, model, media, or persistent service is used.

Observed in one run:

- A release-mismatched client was refused.
- Two compatible clients connected and both requests received a `QUEUED` response before owner termination.
- Owner termination caused both clients to receive `IncompleteReadError`. Work was not replayed; the fixture does not recover the client sessions.
- A generated worker then acquired the global resource lock. A competing replacement was denied while that lock was held; after worker termination, the lock could be reacquired.

This is a narrow combined trace, not complete integrated qualification. The two queued handlers execute independently, so this script does not establish a single serialized model worker, fairness under native inference, or real Guardian supervision. R2 and R7 separately characterize competing recovery and recovery-process failure; P03–P08 characterize request cancellation/disconnect semantics. Emergency-stop child fixtures are in the Wave B/C/D packet. Repeated integrated stress, broad G08 races, production identity, and actual Desktop/MCP clients remain open.

## Concurrent teardown extension

The same fixture now runs 20 generated G08 races with two independent signal-request processes targeting one direct child after a shared start gate. All 20 children reached a terminal state and released their worker-held lock; both senders exited normally in every iteration. This qualifies only concurrent SIGTERM request idempotence for a generated direct child. It does not model two complete Controller/Guardian lifecycles or production identity/signal authority.
