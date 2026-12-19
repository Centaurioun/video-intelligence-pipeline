# CP04-E shared-owner integration receipt

Status: implementation candidate staged for independent review. This receipt records generated-only evidence and its limits. CP04-E is not provisionally accepted until the independent review and PA disposition.

## Implemented integration

- `PersonalModelExecutionClient` binds each AF_UNIX request to a typed client identity, request deadline, pinned `ReleaseIdentity`, and client-generated 256-bit cancellation capability; it checks correlated response and release identity, validates returned finite vectors, and exposes exact-request cancellation.
- Controller disconnect cleanup is scoped by both logical client ID and accepted socket connection ID. A dropped request cannot cancel another concurrent request that shares the same logical client ID.
- Cancellation authority is separately bound to the exact request/client/release tuple using constant-time comparison of a Controller-retained SHA-256 digest. Duplicate submission cannot replace a request's capability; terminal, repeated, unknown, malformed, and wrong-capability cancellation attempts fail closed. Capability text is omitted from request representations and never included in ordinary response payloads.
- CP04-A's AF_UNIX request schema is version 2. Older request schemas are rejected rather than receiving weaker cancellation semantics; the Guardian worker's distinct internal message contract remains unchanged.
- `controller_backed_library_runtime_loader` adapts that client through the existing library executor's runtime-loader seam. It validates the existing DirectModality profile commitments and has no local model fallback.
- The existing search transport, Swift Desktop startup configuration, and MCP injected-executor seam accept the pinned shared-owner endpoint/release binding without replacing the bridge or retrieval core.
- Client close closes only that client's in-flight sockets. The Controller observes disconnect and suppresses the disconnected result; the other client remains connected to the same Guardian/Worker.
- The generated bridge/MCP integration test invokes both existing request paths concurrently against two clients and one Controller/Guardian/Worker, then disconnects a running bridge-side client and verifies the MCP-side client still succeeds on the same worker.
- A separate AF_UNIX regression closes one socket while a same-client sibling request is queued and confirms the sibling completes.

## Verification

- Python generated CP04 IPC, Controller, Guardian, resource, client, bridge, MCP, and transport suite: **74 passed** after capability remediation.
- The capability-schema TDD red was observed before implementation: 7 selected cases failed because `Request` had no capability field. The post-fix targeted IPC/Controller/client/concurrent-route suite passed **42 tests**.
- A real AF_UNIX test uses two sockets with the same logical client ID: an incorrect capability is refused without affecting active work, then the correct request-scoped capability cancels across the fresh socket.
- Swift `BridgeEnvelopeTests/testAggregateStartupCanPinSharedOwnerWithoutRelyingOnAmbientEnvironment`: **1 passed**.
- Swift `BridgeEnvelopeTests/testAggregateStartupParserDistinguishesAbsentPartialAndMalformedBindings`: **1 passed**.
- The generated concurrent route test preserves query IDs, generation/revision IDs, occurrence and source-revision provenance, and integer source PTS plus rational timebase fields.
- The pre-remediation candidate tree `09217bdae1ac8c2a4b5a5c27af6f228be64a6d68` is preserved at `/Users/yusuf/.codex/vip-rul405-preservation-20261219-15`; all 17 SHA-256 entries and independent copied-file tree reconstruction matched its manifest. Its successor must be recorded separately.
- Capability-bound successor tree `6ac7decc459ce6c341dbce03da19ce96d6fd96c0` has an exact independent static PASS: all 17 checkpoint hashes verify; the reviewer confirmed capability generation/reuse, request/client/release binding, constant-time digest checks, protocol-v2 rejection of legacy shape, invalid/duplicate/terminal refusal, race serialization, and cross-socket tests. The focused **74-test** suite passed after this remediation. This candidate is preserved at `/Users/yusuf/.codex/vip-rul405-preservation-20261219-19`.
- Existing CP04-D evidence remains the prior independently reviewed candidate tree `95f9d34796fa4e8e63e0819aa798af7482c52082`; D tests and full-feature review were recorded separately. This E candidate extends that candidate with the files shown in its preservation manifest.

## Limitations and review state

- No actual model/MPS execution, installed Desktop launch, user media, archive indexing, publication, signing, or installation occurred.
- Independent static CP04-E review found and reported the original cancellation ownership defect, which VIP-RUL-409 authorized us to repair. Its successor now passes exact-tree static review and focused tests. Review remains static: no live Desktop/MCP owner deployment, actual model/MPS execution, source media, installation, or production cancellation/preemption behavior was observed.
- CP04-R06 and production resource behavior remain open / NOT_OBSERVED. Deployment of a durable single Controller process is not established here; Desktop and MCP are wired as independent clients to a configured owner endpoint.
- No commit or push was made. Canonical main and the protected backup branch were not changed.
