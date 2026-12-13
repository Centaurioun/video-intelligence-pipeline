# VIP Unified Native Convergence Implementation Plan (C02)

Status: **Draft; implementation held pending binding Architect approval and A04 leases**
Design: [2026-12-13-vip-unified-native-convergence-design.md](../specs/2026-12-13-vip-unified-native-convergence-design.md)
Required implementation base: accepted B02 `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`, tree `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca`.

## Global constraints

- Exact base and path ceilings must be reverified from a fresh isolated native worker before any source write.
- No tests/builds/runtime launched during C02. Later work is limited to model-free Swift/Xcode tests under A04.
- No Python source changes, model loads, provider calls, protected/archive media, production use, or Gate promotion.
- Keep one permanent Discover shell, query/operation owner, Python bridge/process, and player.
- Preserve accepted N4 presentation behaviors, R279 typed evidence and source resolution, all standalone tests, immutable sources, integer PTS/rational timebase, and assertion-level evidence.
- Do not add a temporary default, compatibility shim, or test stub that grants capability or masks a compile dependency.

## Ordered implementation packets (all unreleased)

### C03 — bridge adapter and operation lifecycle

**Candidate files, pending A04 exact lease:** `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`, one specifically named adapter/operation-state file if the target uses explicit membership, and focused tests. Only the A04 allocator may freeze actual ownership.

1. Verify the B02 commit/tree, clean isolated worktree, target membership, and current bridge API.
2. Preserve the common `BridgeEnvelope`; add/retain an operation-specific Personal Local payload decoder with exact request ID and operation discriminator checks.
3. Implement the accepted `PersonalLocalDiscoveryClient` seam by forwarding through the existing `PythonBridge`; do not create another process or transport.
4. Bind admission to the six exact trusted startup fields and existing Python preflight. No fallback or authorization creation.
5. Implement request/context identity, stale response rejection, serialized drain acknowledgement, and finite process-replacement/shutdown behavior.
6. Add focused decoder, capability, identity, stale-result and drain assertions.
7. Run only A04-authorized model-free Swift tests and report exact commands/results and unobserved runtime scope.

### C04 — passive typed result and view seam

**Candidate files, pending A04 exact lease:** `PersonalLocalDiscoveryModel.swift`, `PersonalLocalDiscoveryViews.swift`, and their named tests. This packet may start only after C03 signatures are frozen and path disjointness is verified.

1. Preserve the accepted DTO including source/generation/revision/window identity, full integer PTS/rational timebase, evidence class, policy and processor receipt.
2. Keep the view passive; it emits typed selection/playback intents and cannot invoke bridge, own process/player, or mint authority.
3. Render unsupported capability and ambiguous identity honestly; no fallback or inferred authorization.
4. Add exact-field preservation and action availability tests; rerun the existing standalone suite.

### C05 — one-shell Discover integration

**Candidate files, pending A04 exact lease:** `VIPDesktopApp.swift`, shared Discover composition, and assigned integration tests. Serialize with C03 on shared shell paths.

1. Place accepted Personal Local mode and results within N4 Discover; preserve navigation, layouts, focus, inspector, library, collections, index and settings routes.
2. Route all query, result, source-resolution, preview and player ownership through the single `DiscoveryModel`/approved collaborator.
3. Remove duplicate permanent R279 model/player ownership only after shared-path tests exercise the replacement; preserve standalone contracts/tests.
4. Test one model/bridge/player owner, route behavior, stale response rejection, exact source intent, and N4 invariants.
5. Build/test the exact target under A04; review before any integration checkpoint.

## Integration and completion evidence

Each packet returns candidate SHA/tree, exact changed paths, tests and commands, interface deltas, open problems, and durable state pointer. The Orchestrator independently verifies base, path ceiling, diff, and evidence. Do not integrate until its lease's review and acceptance conditions pass. Architect approval of this design is not itself an A04 or implementation grant. Combined compilation, semantic compatibility, UI behavior, real media, actual inference, and production readiness remain separate claims and must be marked `NOT_OBSERVED` unless directly verified under later authority.

## Prospective A04 succession record (not active until Architect release)

**Record ID:** `UNI-A04-20261213-C02-DESIGN-PENDING`
**Proposed successor/custodian:** Sole VIP Orchestrator, sequential direct implementation custodian, subject to the binding C02 exact-document acceptance and Architect activation. The previous R279/UI03 controllers remain closed/suspended; this record does not reactivate either or transfer a historical lease implicitly.
**Frozen base:** B02 `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`, tree `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca`.
**Current state:** PREPARED / NOT ACTIVE. No source lease is granted by this draft.

| Packet | Exclusive prospective ceiling (all paths under `apps/macos/VIPDesktop/`) | Order/condition |
|---|---|---|
| C03 | `Sources/VIPDesktopApp.swift`; `Tests/VIPDesktopTests/BridgeEnvelopeTests.swift` | First. If actual compile requires C04-owned files or a third path, stop and request a specific lease amendment with compiler evidence. |
| C04 | `Sources/PersonalLocalDiscoveryModel.swift`; `Sources/PersonalLocalDiscoveryViews.swift`; `Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift` | Second, only after C03 candidate acceptance and frozen signatures; preserve standalone accepted behavior. |
| C05 | Only the demonstrably necessary subset of the five paths above | Third, after C03 and C04 acceptance; Architect must name the exact subset before this packet starts. |

**Exclusive writer:** Orchestrator only, prospective. No concurrent writer or native implementation worker is currently verified available. The one authorized native thread-creation attempt was rejected by the API; attaching the prepared worktree did not change native CWD. No worker substitute is used. Each sequential packet still requires an isolated exact-base worktree and a fresh lease binding before any source write.

**Retained lease reconciliation required before activation:** preserve historical UI03 five-file lease/path protection as closed-controller evidence until the Architect explicitly records supersession; reconcile R279 suspension and stopped-writer evidence; retain B02 closed lease; leave the other adopted N4 paths frozen. No ownership transfer is inferred from an idle Controller thread or accepted handoff alone.

**Verification and close conditions:** each packet uses behavioral RED/GREEN evidence where applicable, focused regression tests, exact path/base checks, signed candidate checkpoint, independent review, and explicit closeout before the next packet. Model-free Swift/Xcode tests only. No app launch, Python runtime, model/provider, media, archive, production, or Gate operation. Final C05 completion requires the single-shell assertions in the design and a separate Architect disposition; it does not establish real-media or production qualification.

**Activation gate:** Architect accepts the exact published C02 documents, reconciles retained lease/stopped-writer evidence, signs or records the durable A04 succession and assigns the exact active packet. Until then `C03/C04/C05_SOURCE_WRITES=HELD`.
