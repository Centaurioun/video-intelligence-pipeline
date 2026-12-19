# CP04 Concurrent Desktop/MCP Production Implementation Plan

**Status:** proposed executable plan; production implementation is pending a binding Principal Architect release. This plan does not authorize native VIP model activation, real media processing, model downloads, production installation or canonical-main integration.

**Evidence anchor:** `docs/agent-runs/2026-12-19-codex-personal-product/CP04_FINAL_TOPOLOGY_PACKET.md` and its exact checkpoint commit/tree. The current generated candidate is Controller-side owner → Guardian → one serialized worker, with two AF_UNIX clients. User-facing fail-closed diagnostics and actual Desktop/MCP binary integration remain unqualified.

## Implementation outcomes

- One local model-resource owner serves Desktop and MCP clients; no duplicate resident model owners.
- Fair bounded request scheduling, deadlines, client cancellation/disconnect handling, queued-work disposition and release negotiation.
- Guardian directly owns and waits for its worker. The worker holds the global resource lease throughout its lifetime, including across release-specific runtime paths.
- Ordinary Controller death and worker crash recover only after prior execution ownership is confirmed ended. Guardian death while Controller survives fails closed unless a supported safe authority is established; no uncertain PID signal or replacement while the old lock remains held.
- RSS threshold actions, emergency stop and safe shutdown are independently observed. User-facing refusal/recovery state is available in Desktop without terminal/PID/manual privileged steps.

## Dependency-ordered packages

### CP04-P1 — Freeze protocol and runtime ownership contract

Inspect and extend existing contracts in `apps/macos/VIPDesktop/Sources/BridgeContracts.swift`, `src/vip_fvs/mcp_server.py` and `src/vip_fvs/personal_local_model_worker.py`. Define versioned frame bounds, handshake/release identity, owner lease, readiness sequence, typed errors, fair queue limits, deadlines, cancellation semantics and shutdown states. No application behavior changes until the contract tests first fail for the missing behavior.

**TDD / exit:** synthetic tests cover valid/malformed/partial/oversized frames, release mismatch, simultaneous owner admission, stale endpoint handling, duplicate requests, queue limits and cancellation. Exit with a frozen shared contract and no incompatible duplicate schema.

### CP04-P2 — Python Guardian and single worker lifecycle

Add the local Guardian/worker control implementation around the current Python model worker. Keep model construction behind an injected factory for tests. Guardian owns exactly one direct child, confirms `wait()` before replacement, and owns the global model lease. Controller loss is handled by Guardian independently of Python thread progress. Worker crash fails the active request without replay and allows queued work only after confirmed exit and replacement readiness.

**TDD / exit:** generated worker lifecycle tests cover startup races, native blocking, Controller death, worker crash, cancellation, queued request recovery, lock exclusion and active/queued shutdown. No real model or media.

### CP04-P3 — Resource and termination controls

Add independently sampled RSS enforcement, bounded stop behavior, emergency shutdown across constructing/inference/idle states, shutdown diagnostics and lock-release ordering. Document platform process identity and signaling limits. Guardian death while Controller survives must refuse work and expose a typed actionable diagnostic if no verified safe termination authority exists.

**TDD / exit:** synthetic threshold crossings demonstrably trigger termination; independent process observation plus `wait()` confirms exit; no replacement precedes exit; no unsafe PID action; fail-closed cases have stable UI-readable state.

### CP04-P4 — Desktop and MCP client integration

Adapt `apps/macos/VIPDesktop/Sources/BridgeTransport.swift`, `BridgeLifecycle.swift`, and the actual MCP request/session entrypoints to the shared contract. Preserve existing bridge generation fencing and recovery behavior. Search, index embeddings and client work all use the same owner. MCP path arguments cannot widen library scope.

**TDD / exit:** launch actual generated Desktop bridge/client and MCP client as separate processes against one generated owner; confirm same worker, one queue, fair service, correct release match and typed failures. A separate gate is required before enabling actual model calls.

### CP04-P5 — Cross-product qualification and review

Run integrated E01–E12 and their selected repetitions under one harness with exact process/lock identities and full raw artifacts. Run existing Python and Swift targeted regressions, then the repository's complete verifier; conduct independent feature review on exact candidate commit/tree. Product activation requires a separate Architect decision after this evidence is accepted.

**Exit:** no unexplained failures; tests and review are bound to the exact tree; actual application binary paths and user-visible fail-closed diagnostics are observed; real-model/MPS behavior remains explicitly NOT_OBSERVED until separately authorized.

## File ownership proposal (not assignments)

- Runtime protocol + worker/Guardian: `src/vip_fvs/personal_local_model_worker.py` and a new narrowly scoped runtime module, with unique tests.
- Desktop bridge: `apps/macos/VIPDesktop/Sources/BridgeContracts.swift`, `BridgeTransport.swift`, `BridgeLifecycle.swift` and focused tests.
- MCP client adapter: focused MCP transport/client module and tests, avoiding unrelated tool schemas.
- Integration evidence: new generated-only `docs/agent-runs/.../prototypes/` artifacts.

Revalidate current interfaces, exact base, exclusive paths and worktree before assigning any package. Do not overlap writers on Swift bridge or worker lifecycle paths.

## Gate boundaries

No production source changes begin until the Architect accepts the topology packet and explicitly releases CP04-P1/P2 scope. User media, model/MPS activation, installation, live app launch with actual model, external providers and canonical-main merge remain outside this plan until individually authorized.
