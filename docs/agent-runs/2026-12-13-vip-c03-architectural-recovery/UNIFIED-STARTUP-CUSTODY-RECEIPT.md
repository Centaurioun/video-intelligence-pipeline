# UNI-C03 Unified Startup Custody Receipt

## Candidate identity

- Task: `VIP-EX-070 / UNI-C03-UNIFIED-STARTUP-CUSTODY-001`.
- Branch: `codex/vip-c03-unified-startup-custody-20261214`.
- Base: `686fe85407b7e0d93c61c4c2bc364548a526cccc`, tree `7490427c8a5b69e3e8dc0c48a4bb2cbdb6a80112`.
- Scope: the five authorized Swift source/test files and this receipt plus the independent review record. The proof commit and `STARTUP-CUSTODY-PROOF.md` remain unchanged.
- Execution used synthetic in-memory child controllers only. No product process, media, model, provider, GUI, or archive was launched or accessed.

## Unified ownership transaction

`BridgeLifecycleCoordinator` now reserves a pending generation and its immutable launch configuration under the current transition before calling the child controller. Installation requires the exact transition, generation, and configuration, and transfers that pending lease to active ownership atomically. Admission remains closed while a start is pending.

For a configuration change, the transaction keeps A as active while B is reserved. It interrupts and cleans up A by exact generation, confirms retirement, then clears A custody before asking the controller to create B. If A retirement is uncertain, the reserved B start is cancelled and B is never launched. If B creation or installation fails, the transaction interrupts and cleans up the exact pending B; failed cleanup leaves B pending and admission unresolved. Stop intent fences activation, and recovery accepts only one token owner for the exact active or pending generation.

`ProcessBridgeChildController` now accepts the reserved generation, refuses to start over an owned session, and installs its session record before `Process.run`. Nil, unknown, or mismatched generations cannot prove retirement. A previously retired exact generation remains confirmable after the controller has cleared its session slot. Physical process termination and pipe retirement remain required before confirmation.

## Synthetic coverage

- The two preserved proof reproductions now pass: initial configuration-bound startup stopped after fake-child creation, and A→B replacement stopped after B creation.
- A stop barrier before fake-child creation verifies the reserved transition exists before the side effect and that stop closes admission.
- Failed retirement of installed A blocks launching B; failed retirement of pending B retains B custody and blocks C until exact external exit is reconciled.
- Existing cases cover standalone startup cancellation, same-configuration reuse, confirmed-retirement restart, exclusive recovery ownership, rejection of mismatched generation identifiers, stale A exit notification after B activation, and pending B custody surviving A's terminal-exit notification.
- Targeted guard-falsification runs deliberately weakened the activation generation guard and exact-interruption guard. The corresponding adversarial tests failed as expected. The original guards were restored, and the synthetic suite passed afterward.
- `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-unified-custody-build --filter 'BridgeEnvelopeTests|BridgeRecoveryTests' --skip 'testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange'` — **PASS**, 87 tests, 0 failures. The excluded test is the existing actual-process test.
- `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-unified-custody-build` — **PASS**.

## Qualification evidence

- `bash scripts/verify-workspace.sh --feature-worktree --expected-head <candidate HEAD>` — **PASS**, with one `SKIPPED / NOT_OBSERVED` reference-pack source/map integrity check because external reference sources are unavailable in this isolated worktree. Development source-authorization enforcement reports `DISABLED_BY_OWNER`.
- Per-file `gitleaks dir --redact` scans of all five modified source/test files and this receipt — **PASS**, no leaks found.
- `gitleaks git --log-opts='686fe85407b7e0d93c61c4c2bc364548a526cccc..HEAD' --redact` — **PASS**, one implementation commit scanned, no leaks found.
- `git verify-commit HEAD` — **PASS**, signed commit verified.
- Independent review: pending exact-candidate review.
- Signature, commit, branch publication, and Draft PR: pending.
- The original proof's two chronological behavioral RED results remain recorded in `STARTUP-CUSTODY-PROOF.md`; this receipt does not rewrite or replace that evidence.
- These synthetic results do not establish actual process readiness, GUI behavior, archive operation, product acceptance, integration, or release qualification.

## VIP-EX-071 bounded correction

- Task: `VIP-EX-071 / UNI-C03-UNIFIED-STARTUP-CUSTODY-001` correction generation, on the same assigned branch. Exact base: `5481836a64f690f7dd2be519e94c984805a6cab7`, tree `5d0e39cc986e46dc46628c6f4f804d950667784f`.
- Write scope used: `BridgeLifecycle.swift`, `VIPDesktopApp.swift`, `BridgeRecoveryTests.swift`, `BridgeEnvelopeTests.swift`, and this receipt. `BridgeTransport.swift`, the proof, and the reviewer-owned review record were not changed. No PR was created or modified.
- Recovery now owns active retirement through a matching token; pending startup retirement remains with its transition until that transition releases. Stop cannot take over pending work during startup, and startup reconciliation requires the exact transition. Pending recovery and active recovery reconciliation require the exact recovery token. Configuration-bound quarantine may take active recovery ownership only when no pending replacement or stop transition owns retirement. Rejected installation now enters its cleanup path once.
- Pre-correction RED: the new lifecycle regressions failed because recovery entered while a startup transition owned pending custody, and a fabricated recovery token cleared pending custody. Exact failed assertions are retained in the run output. Guard falsification removed the `recoveryOwner == token` predicate; `BridgeRecoveryTests.testPendingReconciliationRequiresMatchingRecoveryToken` then failed with custody cleared (3 assertions). The predicate was restored before qualification.
- Focused post-restoration command: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-unified-custody-build --filter 'BridgeRecoveryTests|BridgeEnvelopeTests.testConcurrentStopsAgainstPendingStartupHaveOneRetirementOwner|BridgeEnvelopeTests.testStartupCleanupAndConcurrentRecoveryNeverOverlap|BridgeEnvelopeTests.testActiveQuarantineOwnsRetirementBeforeConcurrentStop|BridgeEnvelopeTests.testTimedOutStopHandsRetirementToRecoveryForReconciliation'` — **PASS**, 21 tests, 0 failures. This includes bounded semaphore/expectation waits for two stops against pending B, startup cleanup versus concurrent recovery, active quarantine versus stop, incorrect reconciliation token, and timeout-to-recovery handoff.
- `gtimeout 900 xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-unified-custody-build --skip testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` — **PASS**, full unfiltered synthetic suite, 154 tests, 0 failures. The specified existing actual-process test was excluded.
- `gtimeout 900 xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-unified-custody-build` — **PASS**.
- `bash scripts/verify-workspace.sh --feature-worktree --expected-head 5481836a64f690f7dd2be519e94c984805a6cab7` — **PASS**, with one explicit `SKIPPED / NOT_OBSERVED` reference-pack source/map integrity check because external sources are unavailable in this isolated worktree. Development source-authorization enforcement reported `DISABLED_BY_OWNER`.
- `gitleaks dir --redact --no-banner <each of the four changed Swift files and this receipt>` — **PASS** on all five files, no leaks found.
- Signed implementation commit: `406ff5482d5a3f429c0beb392c91aac055bdf2a2`, tree `8c4fc2b0c6d812a75edb3c97ef17841eb7bd488d`; `git verify-commit HEAD` — **PASS**.
- `gitleaks git --log-opts='5481836a64f690f7dd2be519e94c984805a6cab7..HEAD' --redact` — **PASS**, one implementation commit scanned, no leaks found.
- `bash scripts/verify-workspace.sh --feature-worktree --expected-head 406ff5482d5a3f429c0beb392c91aac055bdf2a2` — **PASS**, with the same one external reference-pack integrity check skipped as `NOT_OBSERVED`; development source-authorization enforcement reported `DISABLED_BY_OWNER`.
- Pre-push `git fetch --prune origin` confirmed the assigned branch remote was exactly at the base (`5481836a64f690f7dd2be519e94c984805a6cab7`), with no divergence. The code and initial receipt commits were pushed non-force to the assigned branch; GitHub advanced it from `5481836a` to `cbf24e79`.
- After explicit fetch of `refs/heads/codex/vip-c03-unified-startup-custody-20261214` into its remote-tracking ref, local and remote both resolved to `cbf24e79cca242ec87174e279bafcc0d4d0cfb35` and `git rev-list --left-right --count HEAD...origin/codex/vip-c03-unified-startup-custody-20261214` returned `0 0`. Canonical `main` and `origin/main` both remained `8b726fdb38835b808deddf6a654b22575abb3889` (`0 0`).
- This receipt-only follow-up records those facts; final branch synchronization includes this follow-up after its verifier and secret scan.
- All evidence remains synthetic and local. No app/process launch, GUI, media, model, provider, archive, C05, PR, canonical-main integration, or product/release qualification was performed.
