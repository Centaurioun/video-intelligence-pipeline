# UNI-H3-C03 — Independent Antigravity Architecture and Implementation Plan

- **Assignment:** `VIP-ANTIGRAVITY-C03-001` (UNI-H3-C03 — Typed Swift bridge and trusted aggregate startup seam)
- **Branch:** `antigravity/vip-c03-independent-implementation-20261214`
- **Accepted B02 Baseline Commit:** `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` (Tree `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca`)
- **B02 Integration Branch:** `codex/vip-unified-integration-20261213` (verified at `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2`)
- **Canonical `main`:** `8b726fdb38835b808deddf6a654b22575abb3889` (untouched)

## 1. Prior Research Reconciliation (BOOST-01..04 & EX-077)

All four Antigravity Boost research reports (`b01e7859`, `c8cbc92b`, `c0c18f96`, `d7ea27ff`), the frozen C02 convergence design (`da14c06b`), the historical C03 recovery design, and the EX-077 failure diagnosis (`ec3e4725`) were reconciled against the live B02 baseline (`src/vip_fvs/bridge.py` and `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`):

| Finding Family | B02 Status | Disposition in This Candidate |
|---|---|---|
| Split lifecycle/recovery locks & generation races (BOOST-01 V1–V3, V8–V12) | Confirmed applicable | Resolved structurally via one pure `BridgeLifecycleStateMachine` + single `NSCondition` lock in `PythonBridge` (never held across blocking I/O or process waits). |
| Darwin pipe read blocking until EOF (`FileHandle.read(upToCount:)`, EX-077) | **Empirically proved (Launches #1–#2)** | Resolved by POSIX `Darwin.poll()` + single `Darwin.read()` + per-session `wakePipe` in `ProcessBridgeSession` (`BridgeTransport.swift`). |
| Legacy occurrence-only vs aggregate exact-pair `source_identity_playback` (BOOST-02 D-02, BOOST-01 V13) | Confirmed in `src/vip_fvs/bridge.py:286,312,484-492` | Modeled as explicit `SourceIdentityPlaybackRequestVariant` (`.legacyOccurrenceOnly` vs `.aggregateExactPair`) sharing wire operation `"source_identity_playback"`. |
| Contradictory envelopes, duplicate JSON keys, framing limits (BOOST-03 D-01..D-09) | Confirmed applicable | Resolved by `StrictJSONValidator` (recursive-descent duplicate-key rejection), `BridgeLineFramer` (65,536-byte LF-inclusive cap, blank/missing-LF/trailing-byte rejection), and two-stage `BridgeWireCodec`. |
| B02 `localV2Selected` nesting defect in `makeBridgeLaunchConfiguration` | **Confirmed RED on B02** (`testLaunchConfigurationUsesSharedLocalV2StartupContractOnlyWhenSelected`) | Fixed in `BridgeContracts.swift` by un-nesting `--local-v2-*` arguments from `if usesRealEG2`. |
| `NO_MATCH` and hybrid `ABSTAIN` treated as search failures in `DiscoveryModel` | Confirmed in B02 `VIPDesktopApp.swift:684,733` | Fixed in `VIPDesktopApp.swift` to preserve `NO_MATCH` and `ABSTAIN` as completed empty-result outcomes with lexical/terminology metadata intact. |
| Python-side backend hardening proposals | Outside C03 scope | Preserved unchanged; no Python production source modified. |

## 2. Six-Cycle Cumulative Refinement Summary

1. **Cycle 1 (Source & Evidence Accuracy):** Verified exact B02 commit/tree, canonical `main`, 24 Python bridge operations (`src/vip_fvs/bridge.py:27-37,183-190,271-296`), and 6 Personal Local Library CLI flags (`bridge.py:1099-1104`). Conducted early 2-launch Darwin pipe probe before implementing transport.
2. **Cycle 2 (Behavioral Completeness):** Covered all 24 operations, both `source_identity_playback` variants, sticky stop during startup before installation, unresolved retirement blocking replacement, exact signed PTS (negative and `> 2^53`), `NO_MATCH`/`ABSTAIN`, and `PersonalLocalBridgeAdapter` over the single shared `PythonBridge`.
3. **Cycle 3 (Ownership & Concurrency):** Eliminated lock-across-I/O completely. Pure value-type `BridgeLifecycleStateMachine` owns all state transitions; `NSCondition` protects only state + session table; blocking I/O and `terminateAndWait` execute outside the lock; per-session `wakePipe` unwinds blocked reads without closing active fds.
4. **Cycle 4 (Failure Handling & Adversarial Behavior):** Enforced `F_SETNOSIGPIPE` on write fds, SIGTERM-only termination (never SIGKILL or process-group kill), atomic quarantine on protocol corruption before reopening admission, `mayHaveBeenExecutedOrDebited` classification with zero auto-retry, and transport preservation on valid backend denials or stale UI presentation.
5. **Cycle 5 (Simplicity & Testability):** Extracted bridge cleanly into 3 focused modules (`BridgeContracts.swift`, `BridgeTransport.swift`, `BridgeLifecycle.swift`), reducing `VIPDesktopApp.swift` by 292 net lines. Injected `BridgeSessionFactory` so production `PythonBridge` runs deterministically in unit tests without spawning processes.
6. **Cycle 6 (Regression & Integration Compatibility):** Preserved all existing N4/R279/C04 types and `PersonalLocalDiscoveryClient` protocol without touching C04-owned files or `Package.swift`. Shared cross-language wire fixtures verified by both Python and Swift.

## 3. Module Ownership & File Map

| File | Responsibility |
|---|---|
| `apps/macos/VIPDesktop/Sources/BridgeContracts.swift` | `PersonalLocalLibraryStartupConfig` (6 trusted fields), `BridgeStartupSettings`, `BridgeLaunchConfiguration`, `BridgeGenerationID`, `BridgeError`, 24-op `BridgeOperation`, `TypedBridgeRequest`, `StrictJSONValidator`, `BridgeWireCodec`. |
| `apps/macos/VIPDesktop/Sources/BridgeTransport.swift` | `BridgeChildSession`, `BridgeSessionFactory`, `BridgeLineFramer`, `ProcessBridgeSession` (`Process` + POSIX `poll()`/`Darwin.read()` + `wakePipe` + `F_SETNOSIGPIPE` + single `terminationHandler` + deferred handle retirement). |
| `apps/macos/VIPDesktop/Sources/BridgeLifecycle.swift` | Pure `BridgeLifecycleStateMachine`, authoritative `PythonBridge` coordinator, `@MainActor PersonalLocalBridgeAdapter: PersonalLocalDiscoveryClient`. |
| `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` | Thin `DiscoveryModel` integration (injectable `PythonBridge`, 6 Personal Local startup properties, `NO_MATCH`/`ABSTAIN` preservation, lifecycle-owned `deinit` shutdown). |
| `tests/contracts/bridge_wire/wire_contract_fixtures.json` | Shared cross-language JSON fixtures (24 ops, valid/invalid envelopes, exact signed PTS). |
| `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py` | Python-side verification of shared wire fixtures against `vip_fvs.bridge`. |
