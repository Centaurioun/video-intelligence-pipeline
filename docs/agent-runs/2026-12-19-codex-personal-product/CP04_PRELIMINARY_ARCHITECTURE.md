# CP04 Preliminary Architecture Investigation

**Authority:** read-only CP04 investigation under `VIP-RUL-393` and continuation under `VIP-RUL-394`. No shared service, model or MPS activity was performed.

## Source observations

- Desktop starts its own Python bridge process. MCP starts a separate `vip_fvs.mcp_server` process. The two processes currently have separate runtime/session ownership.
- Personal retrieval now places model construction and text embedding in one spawned, non-daemon worker per retrieval session. The owning client session holds the global MPS lock until its worker is confirmed stopped. Each worker currently reports RSS and MPS driver allocation after construction and inference; it does not enforce continuous limits during blocked native work.
- The global lock prevents concurrent personal/MPS constructors, but it is an exclusive gate rather than a request broker. With one client holding a resident model, another client can be refused/blocked from model admission; simultaneous Desktop/MCP query availability is not established by the current model-free evidence.
- Normal session close reaps its child. Abrupt client death may release the parent's lock while a non-daemon worker remains alive. This is an architectural risk, not an observed orphan. CP01 has transferred it as F02-R01.
- The emergency stop marker is checked by the retrieval session independently of historic policy. Its model-free tests cover pre-start, construction/inference/idle revocation, and fresh-session behavior; no live native MPS stop behavior was tested.

## Candidate designs

| Candidate | Benefits | Main risks/costs | Disposition |
|---|---|---|---|
| Keep one worker per Desktop/MCP session behind the existing global lock | Smallest source change; current ownership and cancellation semantics remain | One client can own the only MPS lane while idle; second client cannot reliably query; crash ownership race persists; separate models/process memory if serialization changes | Insufficient to establish the approved simultaneous-use objective |
| One local model owner with Desktop/MCP clients over a user-owned Unix-domain socket | One model/runtime and one lock owner; independent clients can submit bounded requests; explicit queue/cancellation and owner lifecycle; no external database/server dependency | IPC schema, stale socket/startup races, owner crash recovery, queue deadlines, stop propagation and platform resource monitoring require design and tests | **Preferred for CP04 detailed design**, conditional on a minimal local-process prototype showing robust owner discovery and death recovery |
| Desktop acts as model owner and MCP connects to Desktop | Avoids another service process | Desktop must stay running for MCP; app exit/restart owns model lifecycle; headless MCP startup is fragile; coupling reverses independent-client requirement | Reject |
| MCP acts as model owner and Desktop connects to MCP | Reuses an existing process surface | Desktop fails if MCP is not configured/running; protocol/server lifetime and GUI launches become coupled | Reject |

## Recommended CP04 direction

Design one per-user model-owner process that owns the local model, MPS lane and the only model resource lock. Desktop and MCP remain clients. The owner serializes model operations under a bounded, fair queue; it returns embeddings to the existing client retrieval path so each surface retains its established query validation, admitted-index checks, scoring and provenance behavior. Requests carry a runtime release identity; no client-supplied model path or arbitrary code path is accepted.

Use a Unix-domain socket under a private (`0700`) runtime directory, a private socket (`0600`), same-user peer credential checks, strict framed messages and request size limits. The protocol needs only owner status, request/cancel, stop and bounded shutdown messages. Owner discovery/startup must use one atomic owner lock/ready handshake. The first client may start an owner, but the client process must not become the owner. A stale socket is removed only after checking that no live owner owns its lock; never unlink a live socket.

Model ownership stays in one process so abrupt client death cannot release the owner lock while a worker child remains. Unexpected owner death fails outstanding requests, releases the OS process and MPS ownership, and lets one new client attempt recovery. A live but blocked owner keeps exclusive admission, which is safer than starting a second copy. The supervisor must bound startup and request waits, propagate cancellation before queued work starts, and report when an already-running native call cannot be interrupted promptly. Emergency stop blocks new work and requests owner termination; instant abort of a blocked native call remains unproven.

The runtime release resolver supplies the immutable release ID and source identities before owner start. Owner/client version mismatch fails closed and requires a fresh owner for the selected release. Compatible Python/model assets remain external references; the owner verifies identity and lock ownership before loading. No Redis, database, container, network listener or sudo-managed service is justified by current evidence.

## Required next CP04 design/test work

1. Model-free lifecycle prototype with generated fake owner: concurrent first-client startup, one owner identity, two clients, queue fairness, disconnect before/after dispatch, owner crash, blocked owner, stale socket and recovery without duplicate ownership.
2. Verify macOS Unix-socket peer UID APIs and owner cleanup semantics using supported APIs; keep same-UID malicious-process resistance out of scope under the accepted threat model.
3. Add resource-monitor design: continuous worker RSS sampling and platform MPS pressure evidence must not depend on the blocked inference thread. Determine whether launchd supervision or a small owner supervisor is necessary; avoid adding it before proving a process-lifecycle failure.
4. Generated cancellation/stop/deadline tests and exact lock acquire/release evidence; preserve query/index authority inside current retrieval clients.
5. Integrated Desktop + MCP installed-runtime test with model doubles. Real EG2/MPS load, pressure and throughput remain separately authorized and NOT_OBSERVED.

## Evidence and limitations

This is static source-based preliminary architecture analysis, not an accepted CP04 design. No owner process, socket, MPS operation, native runtime load, or simultaneous real-client test was run. Runtime owner crash recovery, MPS driver monitoring under pressure, launchd containment and live memory limits remain NOT_OBSERVED. RUL-393 requires a fuller CP04 design before implementation; this recommendation does not itself authorize a service implementation.

The CP02 source-release candidate is consistent with this boundary: its resolver provides one immutable release identity to each process, but it does not create a shared model owner or relax the current exclusive MPS gate. The existing combined Python environment completed model-free MCP stdio initialization/tool discovery and its EG2 descriptor/lock identity check passed; this establishes only launch/dependency compatibility evidence, not simultaneous model access or CP04 closure. CP04 must still decide owner supervision, orphan prevention, continuous resource observation, and compatibility during release changes before implementation.
