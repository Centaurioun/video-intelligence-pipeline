# UNI-C03 Startup Custody Proof

## Identity and scope

- Task: `UNI-C03-STARTUP-CUSTODY-PROOF-001` / `VIP-EX-069`.
- Frozen base: `474622606e6f3d518f05f5933951a9285379dee1`, tree `5e8d544e671ce33c9cad865d2013a6465690b852`.
- This proof changes only the two named Swift test files and this receipt. Production-source changes are held. No PR #365 contents were changed.
- Tests use injected in-memory child controllers only. No product process, media, model, provider, GUI, or archive was started or accessed.

## Startup, replacement, stop, and recovery entry-point inventory

Observed in the frozen source:

1. `PythonBridge.start(settings:)` resolves `BridgeLaunchConfiguration` and delegates to `start(configuration:)` (`VIPDesktopApp.swift`).
2. `PythonBridge.start(configuration:)` owns a transition, calls `BridgeChildController.start`, installs the returned generation into `BridgeLifecycleCoordinator`, and on rejected installation tries to record, interrupt, retire, and reconcile an uninstalled child.
3. Configuration-bound creation or replacement enters through `PythonBridge.run(settings:operation:arguments:)`, `searchPersonalLocalLibrary(query:topK:settings:)`, and `sourceIdentityPlayback(occurrenceID:sourceRevisionID:settings:)`; all route through `withConfigurationBoundExchange`. App search, detail, playback, preview, similarity, library, collection, index-manager, and identity-playback actions call `run(settings:...)`; Personal Local discovery calls its dedicated configuration-bound method.
4. `ProcessBridgeChildController.start(configuration:)` reuses a running same-configuration session; otherwise it interrupts/retires its current session, creates a `Process` and pipes, installs a termination handler, runs the child, publishes the session, and returns its generation (`BridgeTransport.swift`). The transition installation in `PythonBridge` therefore happens after controller start returns.
5. `PythonBridge.stop()` sets stop intent through `beginStop`, waits for active transition/exchange/recovery ownership, then interrupts and cleans the currently installed or recorded uninstalled generation. `recoverAfterDrainTimeout()` retries exact-generation interruption, cleanup, and reconciliation after a drain timeout. `beginTransition()` uses that recovery path when unresolved ownership is reported.
6. `ProcessBridgeChildController.interruptAndWait(generation:)` and `cleanupAfterExit(generation:)` are the physical stop/retirement boundaries. `DiscoveryModel.deinit` also calls `bridge.stop()`.

The inventory is source-level only; this task did not exercise a real `Process` or Darwin pipe behavior.

## Required generation ownership invariant

From the moment child creation can have side effects until retirement is confirmed, exactly one durable lifecycle owner must retain that child’s immutable, non-optional generation and configuration. Ownership must cover both states:

- **pending installation:** child creation has begun or returned, but lifecycle admission has not committed that child as active;
- **installed:** the child is the active generation eligible for exchanges.

Installation transfers pending ownership to active ownership atomically. A rejected, cancelled, or failed installation keeps the pending generation owned until the same generation’s exit and physical I/O/resource retirement are confirmed. Stop intent remains sticky across startup/replacement. Stop, cleanup, and reconciliation must name the exact generation; nil, stale, or unrelated confirmation cannot release custody or admit a replacement. During A→B replacement, A and candidate B must not become an untracked gap: the controller cannot overwrite A’s only ownership record with B before lifecycle ownership has accepted B or retained B as pending.

## Chronological behavioral RED on unchanged production source

Both focused runs used `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-startup-proof-build --filter <test>` inside a Python `subprocess.run(..., timeout=180)` wrapper. The test rendezvous and expectation waits are independently bounded at one second. Production files remained at the frozen base throughout.

1. `BridgeEnvelopeTests/testStopDuringInitialConfigurationBoundStartupRetiresUninstalledChild` — **RED**, exit 1, one test, 3 assertion failures. The second stop returned `childExitTimedOut` instead of `stopped`; the fake child remained running; the following B start threw `lifecycleUnresolved`. The failure is after the configuration-bound A child was created while stop intent prevented lifecycle installation.
2. `BridgeEnvelopeTests/testStopDuringConfigurationReplacementRetiresNewChildGeneration` — **RED**, exit 1, one test, 3 assertion failures. After installed A and configuration-bound B creation overlapped stop, the second stop returned `childExitTimedOut` instead of `stopped`; the child remained running; the following C start threw `childExitTimedOut`. The failure demonstrates that stop/recovery targeted stale installed A custody after the controller had created B.

Both runs completed in under one second after build and showed assertion failures rather than compiler, collection, or timeout errors. No hang occurred in these two new cases.

## Test-efficacy checks

`xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-startup-proof-build --filter BridgeRecoveryTests` — **PASS**, 12 tests, 0 failures; subprocess timeout 180 seconds. This includes:

- `testWrongGenerationCannotConfirmUninstalledChildRetirement`: supplies a wrong generation, asserts rejection and that unresolved pending custody/admission closure remain, then confirms only the owned generation.
- `testStaleChildExitCannotReconcileReplacementGeneration`: sends old A’s exit after replacement and asserts B remains active and exchange-admissible.
- `testUninstalledChildCustodyStaysClosedUntilExactGenerationIsReconciled`: wrong-generation reconciliation fails while uninstalled custody remains unresolved; only the exact generation releases it.

These are adversarial-value checks through the production lifecycle coordinator, not source mutation testing. Mutation-test efficacy is `NOT_ESTABLISHED`.

## Prior independent-reviewer hang analysis

**NOT_ESTABLISHED.** The repository records the prior independent review disposition and a synchronous `PythonBridge.deinit { stop() }` concern, but the inspected review/verification receipts do not identify a specific independent-reviewer `BridgeEnvelopeTests` hang, its command, raw output, or timeout. Reproducing an unidentified hang would require guessing the case and could run the actual-process test whose historical allowance is exhausted. This proof therefore does not claim a cause. The two new tests use injected fakes, one-second internal waits, and the external 180-second subprocess bound; both completed promptly.

## Minimal startup ownership design for Architect adjudication

Use a two-phase child-start lease. Before `Process.run` or another side effect, the lifecycle owner records a unique generation, configuration, transition token, and pending-start state. The controller constructs an immutable `ChildSession` around that same generation and returns the session/receipt without replacing any still-owned generation. Lifecycle commit atomically converts that pending lease to active only if the transition still owns admission and stop has not won. If stop wins, the lease remains pending and a cleanup effect targets that exact session; confirmed process exit plus physical I/O unwind retires it, after which lifecycle reconciliation releases custody. During A→B replacement, keep A’s session and B’s pending lease separately owned until A retirement and B commit/cleanup are explicit. A generation-keyed owned-session set or equivalent state is needed where both can coexist; a single mutable controller slot is insufficient for the transition interval. Effects execute outside lifecycle locks, then report exact-generation results for reconciliation. Timeouts leave ownership unresolved and admission closed.

This is a design proposal for Architect adjudication only. **No production fix or proposed production changes have been applied.**

## Verification boundaries

- Behavioral RED was observed on the frozen production source for the two named stop/start interleavings.
- The 12-test recovery suite passed on the exact source base plus test-only changes.
- `git diff --check` passed. The pre-commit `bash scripts/verify-workspace.sh --feature-worktree --expected-head 474622606e6f3d518f05f5933951a9285379dee1` passed with one `SKIPPED / NOT_OBSERVED` reference-pack source/map integrity check because external reference sources are unavailable; development source-authorization enforcement reported `DISABLED_BY_OWNER`.
- `gitleaks dir --redact` on each of the two modified test files and this receipt found no leaks.
- The previous independent reviewer hang is `NOT_ESTABLISHED`.
- No full suite was run, because it includes the held actual-process test. No production, real-process, Darwin resource-retirement, UI, archive, provider, model, or release qualification is claimed.
- Workspace verifier, secret scan, signature, commit, and remote publication are recorded in the handoff after those exact-head checks.
