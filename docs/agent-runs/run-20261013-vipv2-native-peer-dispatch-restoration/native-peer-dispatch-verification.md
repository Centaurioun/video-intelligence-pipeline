# Native peer dispatch verification

Date: 2026-10-13. Scope: at most two read-only native Codex diagnostic peers; no subagent substitution, source/test edits, tests, environment/model/media/device/provider work, Gate promotion, or main mutation.

## Observed dispatch

The saved local Git project is `Video Intelligence Pipeline`, project ID `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`. The Coordinator is thread `01a132db-804e-7e32-b430-8c2756c7c425` and its app metadata has no project attachment. Project-targeted `create_thread` attempts returned `create_thread received invalid arguments`, with no created IDs. This is an observed argument-path failure; its cause is unknown.

Two calls to native Codex App `fork_thread` from the Coordinator succeeded. The peers were then assigned with `send_message_to_thread` and titled. App inventory showed both as `kind=codex`, `status=active`, and attached to the saved VIP project. Both turns had `startedAt=1791858493` and distinct turn IDs, proving an overlapping in-flight interval.

| Peer | Native thread ID | Turn ID | Assignment | Outcome |
|---|---|---|---|---|
| A | `01a13316-a3a4-7320-a484-b776ba21fbd3` | `01a13316-c6aa-7d40-ab1d-6b73526df175` | Reconstruct V1 B-AUX/C05 peer creation, execution lifecycle and durable handoff from already available evidence. | Completed; result independently retrieved using `read_thread`. |
| B | `01a13316-a7cc-74a0-bbcd-0e4cb19463b7` | `01a13316-c786-74e1-b1c4-f6679e84cfcc` | Inspect live V2 Coordinator/Goal and repository contracts; diagnose minimum restoration and classifications. | At last observation still `active/inProgress`; no terminal result observed. No further peer was created. |

Peer A’s result identifies V1’s app `create_thread` → `send_message_to_thread` → `wait_threads` → `read_thread` pattern, distinct archived thread IDs, isolated worktree use, and missing thread-ID binding in some receipts. A C05-related root thread exists, but its observed record says dependencies were unmet and does not prove that it dispatched a worker. Peer A also records an earlier `create_thread` failure followed by `collaboration.spawn_agent` fallback; that fallback is an in-process subagent and is not native peer success.

## Acceptance disposition

| Criterion | Result | Evidence / limitation |
|---|---|---|
| `PEER_CREATION_SUPPORTED` | **VERIFIED** | Two real native thread IDs returned by `fork_thread`. |
| `PARALLEL_DISPATCH_SUPPORTED` | **VERIFIED** | Both independent turns observed active with the same start timestamp. |
| `INDEPENDENT_LIFECYCLE_SUPPORTED` | **PARTIAL** | A completed and B independently remained active; separate status and turn IDs observed. B terminal disposition not observed. |
| `HANDOFF_SUPPORTED` | **PARTIAL** | Peer A result retrieved from its own thread with `read_thread`; no Git-backed peer result receipt was created for this read-only diagnostic. |
| `ROLLING_REFILL_SUPPORTED` | **NOT_OBSERVED** | No third task/peer was authorized; do not manufacture work. |
| `PERSISTENCE_DESIGNED` | **VERIFIED** | Five documents specify exact proposal and acceptance criteria. |
| `PERSISTENCE_IMPLEMENTED` | **NO** | Existing governing files/app settings were not changed under this documentary-only grant. |
| `MULTI_INSTANCE_V2_READY` | **NO** | Missing accepted persistent configuration/registry and scheduler, model attestation, terminal B evidence, durable Git handoff contract adoption, authorization for actual tasks, and refill observation. |

## Tool and safety notes

- `fork_thread`, `send_message_to_thread`, `list_threads`, `wait_threads`, and `read_thread` were available and used. `set_thread_title` succeeded.
- `send_message_to_thread` accepts model and reasoning overrides; an explicit Luna/medium continuation was sent. The app’s effective first-turn model/reasoning was not independently observable. Do not report model compliance as verified.
- No termination control was observed. Archiving is available, but peers should only be archived after their outcome has been recorded and owner intent is clear.
- No automatic scheduler, persistent wake, cross-session dispatch or automatic refill was observed.
- Threads were project-attached in current inventory; do not assume this will repair the projectless CWD hazard of every `create_thread` launch.
- No branch/worktree isolation was exercised for these read-only peers. Future write-capable dispatch must bind each peer to an isolated branch/worktree and exact base before granting writes.
