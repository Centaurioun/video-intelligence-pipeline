# UNI-C03 Unified Startup Custody Review

## Review identity

- Task: `VIP-EX-070 / UNI-C03-UNIFIED-STARTUP-CUSTODY-001`.
- Candidate: `5481836a64f690f7dd2be519e94c984805a6cab7`, tree `5d0e39cc986e46dc46628c6f4f804d950667784f`.
- Frozen proof baseline: `686fe85407b7e0d93c61c4c2bc364548a526cccc`.
- Candidate base: `5481836a64f690f7dd2be519e94c984805a6cab7`, tree `5d0e39cc986e46dc46628c6f4f804d950667784f`.
- Review branch: `codex/vip-c03-unified-startup-custody-review-20261214`.
- Scope read: proof receipt, implementation receipt, and all five changed Swift source/test paths.
- Review disposition: **NEEDS WORK** pending resolution of Finding 1.

## Finding 1 — Pending-generation recovery lacks exclusive ownership token

- Severity: **P2 — recovery ownership contract gap**.
- Location: [`VIPDesktopApp.swift`](../../../apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L1081) lines 1081–1087; [`BridgeLifecycle.swift`](../../../apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift#L271) lines 271–279.
- `recoverAfterDrainTimeout()` obtains a recovery token only when `activeGeneration` is non-nil. When custody is pending/uninstalled, it selects the exact pending generation but leaves `recoveryOwner` nil, then performs `interruptAndWait` and cleanup anyway. `BridgeLifecycleCoordinator.beginRecovery(generation:)` accepts pending generations and provides the exclusive token, but this caller does not use it.
- Once startup/replacement has settled unresolved, two concurrent `stop()` calls can both enter `recoverAfterDrainTimeout()` for the same pending generation and execute physical interrupt/cleanup concurrently. Exact-generation checks prevent either call from targeting another child, but they do not provide the required exclusive recovery owner. The lifecycle's unit test `testPendingRecoveryHasExclusiveExactGenerationOwnership` proves the coordinator primitive in isolation; it does not exercise this PythonBridge recovery path.
- Required disposition: acquire and retain the exclusive recovery token for pending generations as well as active generations before any physical recovery effect, and ensure only its owner may reconcile/release custody.

## Reviewed controls and coverage

- Lifecycle reserves generation, configuration, and transition before child-controller start; installation checks those values and transfers pending to active under the condition lock.
- Replacement retires the exact active generation and confirms cleanup before calling child start for the reserved replacement. Failed A retirement cancels the not-yet-created pending start and closes admission.
- Startup/install rejection performs exact-generation interrupt, cleanup, and reconciliation; uncertain retirement retains pending custody. Stop and recovery reject nil/mismatched process generations in the production controller.
- Physical `Process`/pipe operations occur outside the lifecycle condition lock. Same-configuration reuse returns the installed active generation without replacing it.
- Synthetic tests add barriers before fake-child creation and after fake-child creation but before start returns/install, and cover failed A/B retirement, stale exit, mismatch, and same-configuration reuse. The fake controller marks the child running before signaling its post-creation barrier, so that barrier does test the intended post-creation/pre-install state.
- No test command was run for this independent review. The implementation receipt reports 87 targeted synthetic tests and a build passing, excluding the named actual-process test; those are reported evidence, not independently reproduced here.

## Limitations

- No actual application/process, GUI, media, model, provider, or archive was started or accessed.
- Darwin process termination and pipe retirement, hosted behavior, and runtime qualification remain unverified.
- This review is static and does not certify the implementation.
