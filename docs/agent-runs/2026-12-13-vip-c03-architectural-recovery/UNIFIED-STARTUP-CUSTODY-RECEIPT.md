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
