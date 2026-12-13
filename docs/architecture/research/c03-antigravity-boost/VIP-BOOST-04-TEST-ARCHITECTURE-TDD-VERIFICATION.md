# VIP-ANTIGRAVITY-BOOST-04: Independent Test Architecture, TDD Integrity, and Verification Adequacy Research

- **Document ID:** `VIP-BOOST-04-TEST-ARCHITECTURE-TDD-VERIFICATION`
- **Role:** Independent Principal Software Quality Architect & Adversarial Verification Specialist
- **Target Baseline (Rejected Candidate):** `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (tree `40926d236c09ec751d6f327bc38078c7ce319cb1`)
- **Research Branch:** `research/vip-antigravity-boost-04`
- **Target Base Branch:** `codex/vip-uni-c03-impl-033-20261213`
- **Investigation Mode:** Read-only static/source/git/PR investigation with documentation-only publication exception (no product code or tests modified; no builds, tests, or child processes executed; no other Boost reports inspected)

---

## 1. Executive Diagnosis

Across three remediation generations on C03 (`VIPDesktop` Personal Local Library Bridge), reported passing macOS desktop test counts rose monotonically from **86 → 97 → 108** (including **48** focused `BridgeEnvelopeTests` in Generation 3), yet the final candidate (`5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`) was rejected for integration under `VIP-EX-049` with unresolved concurrency (`C03_R3`), protocol-integrity (`C03_R4`), and backward-compatibility (`C03_LEGACY_COMPATIBILITY`) defects.

The root cause is **structural verification inadequacy**, not insufficient test count. Source-level adversarial auditing of `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (2,673 LOC) and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift` (1,173 LOC) across all five C03 commits establishes seven mutually reinforcing failure mechanisms:

1. **Helper-only and double-only tests substituted for production-owner tests:** Critical invariants (cross-generation cleanup isolation, admission gating during quarantine, exact-pair playback validation) were tested against `ControlledBridgeChild`, `BridgeOperationOwnership`, or pure decoders in isolation—never through `PythonBridge` or `DiscoveryModel`.
2. **Severe test-double fidelity divergence:** `ControlledBridgeChild` (`BridgeEnvelopeTests.swift:22-169`) diverges from `ProcessBridgeChildController` (`VIPDesktopApp.swift:18-105`) in **eight** distinct ways, behaving more safely on concurrency and differently on error classification, lock release, semaphore custody, and pipe lifecycle.
3. **Zero legacy production-path or cross-language wire-contract tests:** No Swift test exercises `DiscoveryModel.playLibrarySource` (`VIPDesktopApp.swift:2210-2213`) or `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`VIPDesktopApp.swift:898-900`), and no shared golden wire fixtures exist between Python `src/vip_fvs/bridge.py` and Swift `VIPDesktopApp.swift`. Generation 3 unilaterally broke occurrence-only playback without failing a single test.
4. **Multi-defect false-green fixtures and weak error assertions:** Multiple protocol and lifecycle tests use bare `XCTAssertThrowsError` or empty `catch {}` blocks on fixtures containing **two or more independent defects** (e.g., `BridgeEnvelopeTests.swift:740-749` combines a duplicate JSON key with an outer `"OK"` / inner `"NO_MATCH"` status mismatch). These tests pass even when the targeted guard is deleted. Additionally, `BridgeJSONValidationError` (`VIPDesktopApp.swift:320-323`) is `private`, preventing exact error-case assertions from `VIPDesktopTests`.
5. **Uncontrolled concurrency and timing races:** Async and competing-operation tests rely on `DispatchQueue.global().async`, `0..<10 { await Task.yield() }` (`BridgeEnvelopeTests.swift:848`), `0.02s` drain timeouts, and uncoordinated `@MainActor` handoffs (`:851-855`), making cross-generation recovery and competing-transition races unreachable or nondeterministic.
6. **Rising test counts masked a scope regression and deleted assertions:** Static test-method enumeration proves Generation 1's reported 86 passing tests included the sole real-Python child-process test (`testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`), whereas Generations 2 and 3 explicitly skipped it (real-process coverage fell from **1 → 0** while reported counts rose from 86 → 108). Generation 3 also silently deleted duplicate-completion assertions in `testStaleAggregateCompletionCannotPromoteAndDuplicateCompletionIsIgnored` (`BridgeEnvelopeTests.swift:826-862`) after making two `DiscoveryModel` methods `private`.
7. **Split-lock architecture combined with missing chronological RED evidence:** Splitting ownership across `PythonBridge.stateLock` (`NSLock`) and `BridgeOperationOwnership.condition` (`NSCondition`) turned every incremental patch into a source of new cross-lock TOCTOU races. Without chronological RED receipts (`GEN2_CHRONOLOGICAL_RED=NOT_OBSERVED`; Generation 3 RED established for only 3 of 11 new tests: T20, T23, T29), tests were written to validate the patched code rather than falsify invariants.

---

## 2. Verified Repository Baseline

All repository facts below were independently verified against exact immutable Git objects and GitHub metadata without substituting `main` or any newer candidate.

- **Repository:** `https://github.com/Centaurioun/video-intelligence-pipeline.git`
- **Target Branch (`origin/codex/vip-uni-c03-impl-033-20261213`):** `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2` (exact match)
- **Implementation PR:** `https://github.com/Centaurioun/video-intelligence-pipeline/pull/354` (Open Draft PR, head `codex/vip-uni-c03-impl-033-20261213` → base `codex/vip-uni-c03-20261213`, recording `C03_GENERATION_3=REJECTED_FOR_INTEGRATION` and `C03_INCREMENTAL_REMEDIATION_BUDGET=EXHAUSTED`)

| Role | Commit SHA | Tree SHA | Subject | Ancestry Verified |
|---|---|---|---|---|
| Accepted unified portfolio baseline | `a25fca9bac54bb41f1e9c49a4b8f6b371f6781d2` | `3fd4c95316a3b6a72ca6ac048c5bdceca0765cca` | `feat: adopt accepted native presentation checkpoint` | Ancestor of all C03 commits |
| Initial C03 candidate | `0b05a9447904116b407142be100eb3bec0abfb23` | `2dd2d4fbd2843248cf6c08c601d79dd0d86f2db5` | `feat(vip): bind personal local library search bridge` | Parent: `a25fca9b` |
| Generation 1 candidate | `4e3a21543f158d992fc753a06d672075444eaab7` | `295895653962af22527fe6f81a8be7bb29984661` | `fix(vipdesktop): bind discovery capability to accepted searches` | Parent: `0b05a944` |
| Generation 2 candidate | `46c43274a01526a862cd77721b0e4daae13135e2` | `c0d0c640ac5d4852234ca62a6857830fdab74b3d` | `fix: bind desktop bridge lifecycle and capability` | Parent: `4e3a2154` |
| **Generation 3 (Exact Rejected Candidate)** | **`5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`** | **`40926d236c09ec751d6f327bc38078c7ce319cb1`** | **`fix: bind desktop bridge operations to session custody`** | **Parent: `46c43274`** |
| Accepted governance checkpoint | `00e3bd739760930a7342639f94c6fa014de3cb61` | `742d5bb71961919bb1a727ad131db6e78fd07145` | `docs: finalize operative status under EX-043` | Separate governance branch |

**Write-Scope Observation:** Across `a25fca9b..5efbfefa`, every single C03 commit modified **only** two files:
- `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`
- `apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeEnvelopeTests.swift`

Governing architecture and planning documents verified at baseline:
- `AGENTS.md` (R164 completion-first priority, R279 product scope, testing/verification/evidence boundaries)
- `docs/superpowers/specs/2026-12-13-vip-r279-multi-source-personal-local-library-design.md`
- `docs/superpowers/plans/2026-12-13-vip-r279-multi-source-library-search-implementation-plan.md`
- `docs/agent-runs/2026-12-13-r279-product-completion-frontier/R279_REGRESSION_EXECUTION_INSTRUCTIONS.md`
- Original C03 independent investigation records (`C03-INV-F01` through `C03-INV-F04`) and PR #354 verification disclosures.

---

## 3. Existing Test Architecture

### 3.1 macOS Swift Package (`apps/macos/VIPDesktop`)

`apps/macos/VIPDesktop/Package.swift` targets **macOS 14**, **Swift 6.0**, and **zero external dependencies**, using `XCTest` exclusively. There are 7 test files under `apps/macos/VIPDesktop/Tests/VIPDesktopTests/`:

| Test File | Test Methods at `5efbfefa` | Role & Transport Coupling |
|---|---:|---|
| `BridgeEnvelopeTests.swift` | 49 (48 synthetic + 1 skipped real-Python) | Wire decoders, JSON scanner, `BridgeOperationOwnership` unit tests, `ControlledBridgeChild` double tests, `PythonBridge` tests, 4 `DiscoveryModel` async tests |
| `WorkspacePresentationTests.swift` | 26 | UI/workspace presentation state (unchanged across C03) |
| `LibraryPageStateTests.swift` | 11 | Library page state machine (unchanged across C03) |
| `PersonalLocalDiscoveryTests.swift` | 9 | Discovery UI state using `StubClient`—bypasses `PythonBridge` completely (unchanged across C03) |
| `DiscoveryQueryPresentationTests.swift` | 7 | Query formatting/presentation (unchanged across C03) |
| `ResearchFocusPresentationTests.swift` | 4 | Research focus UI state (unchanged across C03) |
| `SharedRetrievalTests.swift` | 3 | Shared retrieval helpers (unchanged across C03) |
| **Total Swift Tests** | **109** | **108 non-process + 1 real-Python test (`:1139-1171`)** |

Inside `BridgeEnvelopeTests.swift` (1,173 LOC at `5efbfefa`), tests partition into five distinct layers:
1. **Pure decoder / JSON-scanner / launch-config tests (~20 tests):** Direct calls to `decodePersonalLocalSearchResponse`, `decodePersonalLocalPlaybackResponse`, `BridgeJSONScanner`, and launch argument builders.
2. **Isolated `BridgeOperationOwnership` unit tests (5 tests, `:719-726`, `:1035-1137`):** Direct lock/condition unit tests that never instantiate `PythonBridge`.
3. **Isolated `ControlledBridgeChild` test (1 test, `:570-579`):** Calls `ControlledBridgeChild.cleanupAfterExit` directly without `PythonBridge`.
4. **`PythonBridge` + `ControlledBridgeChild` tests (~18 tests):** Exercise `PythonBridge` with an injected test double whose lifecycle diverges substantially from `ProcessBridgeChildController`.
5. **`DiscoveryModel` + `PythonBridge` + `ControlledBridgeChild` async tests (4 tests, `:691-717`, `:796-888`):** Exercise `@MainActor DiscoveryModel` capability state with unstructured concurrency and `Task.yield()` loops.
6. **Skipped real-process test (1 test, `:1139-1171`):** `testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` invokes `/usr/bin/python3` and was explicitly excluded (`--skip`) in Generations 2 and 3.

### 3.2 Python Bridge & Personal Local Tests (`tests/vip_fvs/`)

| Test File | Test Count | Scope |
|---|---:|---|
| `tests/vip_fvs/unit/test_bridge.py` | 15 | `BridgeServer` JSONL framing, `MAX_LINE_BYTES = 65_536` (LF-inclusive at `src/vip_fvs/bridge.py:555`), duplicate keys, unknown ops/fields, startup store binding |
| `tests/vip_fvs/unit/test_bridge_personal_local_search.py` | 10 | Aggregate search startup args, session injection, `source_identity_playback` resolver attestation |
| `tests/vip_fvs/integration/test_personal_local_bridge.py` | 2 | Personal Local bridge integration |
| `tests/vip_fvs/integration/test_bridge_discovery.py` | 1 | Persistent-process bridge discovery |
| `tests/vip_fvs/integration/test_video_reference_bridge.py` | 3 | Video reference bridge integration |

### 3.3 Cross-Language Boundary Gap

Python and Swift share **zero** wire-contract fixtures or schema assertions. As a direct consequence, Python `src/vip_fvs/bridge.py:286,312` defines `source_identity_playback` with `required_fields = {"occurrence_id"}` and `allowed = {"occurrence_id", "source_revision_id"}`, while Swift `VIPDesktopApp.swift:1026-1028` unilaterally mandated both `occurrence_id` and `source_revision_id`, breaking legacy callers without triggering a single failure in either language's test suite.

---

## 4. Test Coverage Map

| Subsystem / Capability | Production Entrypoint(s) | Existing Test Coverage at `5efbfefa` | Effective Falsification Strength |
|---|---|---|---|
| Aggregate JSONL response decoding | `decodePersonalLocalSearchResponse` (`:435-474`), `decodePersonalLocalPlaybackResponse` (`:476-520`) | ~20 pure unit tests in `BridgeEnvelopeTests.swift` | **Weak-to-Moderate:** Multiple multi-defect fixtures; bare `XCTAssertThrowsError`; misses contradictory `OK`+`error_code` and missing-`result` `OK` playback |
| Legacy bridge operations (`search`, `search_hybrid`, `library`, `source_playback`, legacy `source_identity_playback`) | `PythonBridge.run` (`:825-895`), `sourceIdentityPlayback(occurrenceID:)` (`:898-900`), `DiscoveryModel.playLibrarySource` (`:2210-2213`) | **None** for occurrence-only playback; minimal happy-path routing for `run` | **Absent / Broken:** Active regression in `playLibrarySource` goes completely undetected |
| `PythonBridge` lifecycle, restart, drain-timeout recovery, quarantine | `start`, `stop`, `recoverAfterDrainTimeout` (`:1037-1048`), `quarantineIfCorrupt` (`:1065-1077`), `withConfigurationBoundExchange` (`:963-1002`) | ~18 `ControlledBridgeChild` tests + 1 double-only test | **Weak:** Zero competing-recovery or competing-transition interleavings; double masks production controller semantics |
| `BridgeOperationOwnership` admission & custody | `beginTransition`, `finishTransition`, `beginExchange`, `finishExchange`, `reconcileChildExit` (`:1245-1370`) | 5 direct unit tests (`:719-726`, `:1035-1137`) | **Incomplete:** Never tests 2 competing transitions (`start`/`run` + `stop`) with a waiting exchange; decoupled from `PythonBridge.stateLock` |
| `DiscoveryModel` capability evidence publication | `recordPersonalLocalLibrarySearch*` (`:1488-1524`), `handleRetrievalModeChange` (`:1576-1581`) | 4 async tests (`:691-717`, `:796-888`) | **Flaky / Regressed:** Yield-loop and MainActor races; duplicate-completion assertions silently deleted in Gen 3; stale-failure overwrite untested |
| `ProcessBridgeChildController` OS process/pipe behavior | `ProcessBridgeChildController` (`:18-105`) | 1 real-Python test (`:1139-1171`), **skipped** in Gen 2 & Gen 3 | **Zero (`NOT_OBSERVED`):** No contract tests against real `Foundation.Process`/`Pipe` |

---

## 5. Verified Test Blind Spots (Mandatory Adversarial Challenges A–J & Additional Gaps)

### Challenge A — Delayed Recovery for Generation A Clearing State of Replacement Generation B
- **Would existing suite detect it?** **NO.**
- **Production Defect:** `PythonBridge.recoverAfterDrainTimeout()` (`VIPDesktopApp.swift:1037-1048`) has **two** distinct cross-generation defects:
  1. It unconditionally executes `clearActiveConfiguration()` (`:1045`) and `operationOwnership.reconcileChildExit()` (`:1046`) whenever `controller.interruptAndWait(timeout: childExitTimeout, generation: generation)` returns `true`—even when `interruptAndWait` returned `true` *only* because `expectedGeneration != currentGeneration` (`ProcessBridgeChildController:85`)! A delayed recovery from Generation A therefore wipes Generation B's `activeConfiguration`, `responseBuffer`, and ownership state.
  2. `let generation = currentChildGeneration()` (`:1038`) returns `UUID?`. In `ProcessBridgeChildController.interruptAndWait` (`:85`), the guard is `if let expectedGeneration, expectedGeneration != currentGeneration { return true }`. If `currentChildGeneration()` is `nil` (for example, after Generation A cleared `activeChildGeneration`, or in the window where `controller.start(B)` at `:790`/`:966` has spawned process B but `stateLock` has not yet recorded `activeChildGeneration` at `:794`/`:970`), `expectedGeneration` is `nil`, **bypassing the generation guard entirely and physically terminating replacement process B**.
  3. The same TOCTOU pattern exists in `quarantineIfCorrupt` (`VIPDesktopApp.swift:1065-1077`), which reads/uses `generation` without atomic custody over `stateLock` and `operationOwnership`.
- **Existing Test & Failure to Falsify:** `testStaleCleanupCannotAffectReplacementChildGeneration` (`BridgeEnvelopeTests.swift:570-579`) invokes `ControlledBridgeChild.cleanupAfterExit` directly and **never instantiates `PythonBridge`**.

### Challenge B — Valid Legacy Occurrence-Only Playback Request Rejected by Exact-Pair Validation
- **Would existing suite detect it?** **NO.**
- **Production Defect:** `exchangeOnController` (`VIPDesktopApp.swift:1026-1033`) mandates both `occurrence_id` and `source_revision_id` for `source_identity_playback`, throwing `BridgeError.invalidPayload` *after* the Python bridge returns a valid response, which in turn triggers `quarantineIfCorrupt` and kills the healthy child process. This directly breaks both `DiscoveryModel.playLibrarySource` (`VIPDesktopApp.swift:2210-2213`) and `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`VIPDesktopApp.swift:898-900`), and contradicts Python's own contract (`src/vip_fvs/bridge.py:286,312`: `required_fields = {"occurrence_id"}`).
- **Existing Test & Failure to Falsify:** `testAggregatePlaybackRequiresTheExactOccurrenceRevisionPair` (`BridgeEnvelopeTests.swift:946-959`) tests only `decodePersonalLocalPlaybackResponse`. Zero tests call `playLibrarySource` or occurrence-only `sourceIdentityPlayback`.

### Challenge C — Contradictory Nominal-Success Envelope Containing an Outer `error_code` Leaving Transport Reusable
- **Would existing suite detect it?** **NO.**
- **Production Defect (three distinct paths):**
  1. `decodePersonalLocalSearchResponse` (`VIPDesktopApp.swift:442`) and `decodePersonalLocalPlaybackResponse` (`VIPDesktopApp.swift:488`) check `envelope.error_code` *before* checking `status == "OK"` / `"NO_MATCH"`, throwing `BridgeError.transportFailure`. Because `isNonCorruptOperationError` (`:1097`) classifies `.transportFailure` as non-corrupt, `quarantineIfCorrupt` is skipped and transport admission reopens.
  2. In `decodePersonalLocalPlaybackResponse` (`VIPDesktopApp.swift:489`), `guard let resultSpan else { throw BridgeError.transportFailure(envelope.status) }`: when `status == "OK"` and `result` is missing (`resultSpan == nil`), it throws `BridgeError.transportFailure("OK")`, which is likewise misclassified as non-corrupt (`:1097`), leaving the transport reusable.
  3. For **all legacy operations** (`search`, `search_hybrid`, `library`, `source_playback`, etc.), `exchangeOnController` (`VIPDesktopApp.swift:1017-1021`) checks only `protocol_version == 1`, `request_id == requestID`, and `status` membership—it **never inspects `envelope.error_code` at all**, returning a contradictory `{"status":"OK","error_code":"X","result":{...}}` payload as a **success** and keeping the transport reusable.
- **Existing Test & Failure to Falsify:** `BridgeEnvelopeTests.swift:405-414` tests only nested `result.error_code`; `:416-425` and `:890-907` test outer `error_code` only with `status: "ERROR"`.

### Challenge D — Competing Transition Requests Reopening Admission While Shutdown Remains Pending
- **Would existing suite detect it?** **NO.**
- **Production Defect:** `BridgeOperationOwnership` (`VIPDesktopApp.swift:1251-1298`) tracks only a single `activeTransition` and has **no pending-transition or pending-shutdown counter**. `finishTransition` (`:1280, :1296`) unconditionally sets `admissionOpen = true` and broadcasts on `condition`; a waiting `beginExchange` (`:1321`) can wake and acquire `activeExchange` before a queued `stop()` acquires `activeTransition`. Furthermore:
  - `VIPDesktopApp.swift:1254` (`if activeTransition == nil { presentationGeneration &+= 1 }`) skips bumping `presentationGeneration` when a competing `stop()` enters `beginTransition` while another transition is active.
  - Because `withConfigurationBoundExchange` (`:963`) itself acquires a transition, every `bridge.run(...)`, `searchPersonalLocalLibrary(...)`, and `sourceIdentityPlayback(..., settings:)` competes as a transition against `stop()`, widening the race far beyond `start()` vs `stop()`.
- **Existing Test & Failure to Falsify:** `BridgeEnvelopeTests.swift:1099-1122` tests only a single transition plus a single waiting exchange—never two competing transitions (`start`/`run` + `stop`) with a waiting exchange.

### Challenge E — Stale Successful or Failed Responses Overwriting Current Capability Evidence
- **Would existing suite detect it?** **PARTIAL / NO.**
- **Production Defect:** `DiscoveryModel.handleRetrievalModeChange()` (`VIPDesktopApp.swift:1576-1581`) calls `bridge.invalidatePresentation()` without clearing `activePersonalLocalSearchID`. When the invalidated in-flight search fails with `.staleOperation`, the `onSearchUnavailable` callback (`:556`) invokes `recordPersonalLocalLibrarySearchUnavailable` (`:1511-1524`), overwriting `.operationallyAccepted` with `.unavailableOrError("staleOperation", config)`.
- **Existing Test & Failure to Falsify:**
  - `testStaleAggregateCompletionCannotPromoteAndDuplicateCompletionIsIgnored` (`BridgeEnvelopeTests.swift:826-862`) tests only stale *success*, not stale *failure*.
  - Generation 3 silently **deleted** the duplicate-completion assertion block (`46c43274:681-693`) because Generation 3 changed `recordPersonalLocalLibrarySearchStarted` and `recordPersonalLocalLibrarySearchAccepted` to `private` (`VIPDesktopApp.swift:1488, 1496`), without replacing coverage through the production path or renaming the test.
  - The test contains **two** nondeterministic scheduling races: `for _ in 0..<10 { await Task.yield() }` (`:848`) and a MainActor race between `first` and `second` after `child.releaseBlockedExchange()` (`:851-855`, where Gen 2 asserted `.operationallyAccepted` and Gen 3 flipped it to `.configured(config)`—both assertions are scheduler-dependent).
  - `BridgeEnvelopeTests.swift:691-717` asserts only `!= .operationallyAccepted` rather than exact state preservation.

### Challenge F — Child Exit Observed Before an Outstanding Physical Operation Has Unwound
- **Would existing suite detect it?** **PARTIAL / BROKEN ON RETRY.**
- **Production Defect:** When a physical read is still blocked after `stop()` times out (`terminalChildExited == true`), a subsequent `start(B)` enters `beginTransition` (`VIPDesktopApp.swift:1050-1059`), re-invokes `recoverAfterDrainTimeout()` (`:1055`) with `generation: nil`, increments `interruptionCount` to 2, and throws `.drainTimedOut` instead of `.lifecycleUnresolved`. Additionally, legacy `exchangeWithRequestID` is never tested with `holdReadAfterInterruptUntilReleased()`.
- **Existing Test & Failure to Falsify:** `BridgeEnvelopeTests.swift:581-601` and `:603-623` use bare `XCTAssertThrowsError(try bridge.start(...))` without asserting the specific `BridgeError` case or verifying `interruptionCount == 1` after the rejected retry.

### Challenge G — Malformed Responses Rejected for an Unrelated Reason (False-Green Tests)
- **Would existing suite detect it?** **NO — Confirmed False-Green Tests Exist in the Current Suite.**
- **Verified False-Green Tests in `BridgeEnvelopeTests.swift`:**
  1. **`:740-749` (`testDuplicateKeyAggregatePayloadQuarantinesItsGeneration`):** Constructs the duplicate-key fixture with **outer `"status":"OK"` and inner `"status":"NO_MATCH"`** (`:743`). Even if duplicate-key rejection were completely deleted, `VIPDesktopApp.swift:463` (`response.status == envelope.status`) would still throw `BridgeError.invalidPayload` and still quarantine the child (`child.interruptionCount == 1`).
  2. **`:386-392` and `:394-403`:** Combine `status: "OK"` + `hits: []` (violating the non-empty hits invariant) with a wrong operation name or mismatched `request_id`, asserting only bare `XCTAssertThrowsError`.
  3. **`:427-433`:** Tests excessive nesting depth using an array `result` (invalid schema for `result` regardless of depth). While `:435-463` (`testAggregateScannerAcceptsMaximumContainerDepthAndRejectsOneMore`) partially mitigates this using a valid 1-hit object at depth 60 vs 61, `:460-462` still uses bare `XCTAssertThrowsError`.
  4. **`:865-888`:** Uses an empty `catch {}` block, accepting *any* thrown error (including test-setup errors).
  5. **Structural blocker:** `BridgeJSONValidationError` (`VIPDesktopApp.swift:320-323`, cases `.duplicateKey`, `.malformed`) is declared `private`, making it impossible for `VIPDesktopTests` to assert exact scanner error cases even with `@testable import VIPDesktop`.

### Challenge H — Test Double Behaving More Safely Than Production Process Controller
- **Would existing suite detect it?** **NO.**
- Eight verified behavioral divergences between `ControlledBridgeChild` and `ProcessBridgeChildController` are cataloged in Section 6. No shared `BridgeChildController` contract test suite exists.

### Challenge I — Configuration or Response-Buffer Ownership Lost Under Concurrent Replacement
- **Would existing suite detect it?** **NO.**
- **Production Defect:** Triggered directly by Challenge A (`recoverAfterDrainTimeout` at `:1045` and `quarantineIfCorrupt` at `:1076` calling unconditional `clearActiveConfiguration()`, which clears both `activeConfiguration` and `responseBuffer`), plus `withConfigurationBoundExchange`'s `catch` block (`:988`) passing `currentChildGeneration()` (re-read under race) instead of the exchange's captured local `generation`.
- **Existing Test & Failure to Falsify:** `BridgeEnvelopeTests.swift:625-688` test only happy-path serialization with zero drain-timeout or recovery interleaving.

### Challenge J — Corruption Classification or Cleanup Occurring After Admission Is Reopened
- **Would existing suite detect it?** **PARTIAL / NO ON PRODUCTION PATH.**
- **Production Defect:** `withConfigurationBoundExchange` (`VIPDesktopApp.swift:987-994`) discards the `Bool` return of `finishExchange`, passes `currentChildGeneration()` to `quarantineIfCorrupt`, and calls `finishExchange(success: true)` (reopening admission) for any error classified as non-corrupt by `isNonCorruptOperationError` (`:1097`)—including Challenge C's contradictory envelopes and missing-result `OK` playback responses.
- **Existing Test & Failure to Falsify:** `BridgeEnvelopeTests.swift:719-726` tests `BridgeOperationOwnership` in isolation with no concurrent waiter and no `PythonBridge`.

---

## 6. Test-Double Fidelity Analysis

Direct side-by-side audit of `ProcessBridgeChildController` (`VIPDesktopApp.swift:18-105`) vs `ControlledBridgeChild` (`BridgeEnvelopeTests.swift:22-169`) establishes **8 concrete fidelity divergences**:

| # | Method / Behavior | `ProcessBridgeChildController` (`VIPDesktopApp.swift:18-105`) | `ControlledBridgeChild` (`BridgeEnvelopeTests.swift:22-169`) | Verification Blind Spot Created |
|---|---|---|---|---|
| 1 | `start()` on existing child | Calls `interruptAndWait(timeout: 5)` (throws `.childExitTimedOut` on failure) and `cleanupAfterExit` (`:39-40`); creates fresh `Pipe()` instances | Skips `interruptAndWait` and `cleanupAfterExit` (`:48-56`); retains stale `responseChunks` | `childExitTimedOut` on restart (`:800, :990`) is unreachable; stale buffered chunks can bleed across generations |
| 2 | `writeRequest()` generation mismatch | Checks `currentGeneration == expectedGeneration` first → throws `.staleOperation` (`:69`) | Parses JSON first, then checks `running && generation == expectedGeneration` → throws `.notRunning` (`:92`) | Masks `.staleOperation` vs `.notRunning` classification and error-handling branches |
| 3 | `readChunk()` on dead child | Checks `child?.isRunning == true` → throws `.notRunning` (`:77`) | Never checks `running`; returns remaining buffered chunks (`:146-149`) | Masks dead-child read failure paths |
| 4 | `readChunk()` blocking semantics | Blocks on `FileHandle.availableData` until bytes arrive or EOF (no built-in timeout) | Hardcoded 2-second semaphore timeout (`:142, :144`) | Silently unblocks hung tests after 2s instead of deterministically failing on deadlock |
| 5 | `interruptAndWait()` lock discipline | Releases `lock` before `terminate()`/wait, then re-acquires and calls `cleanupAfterExit` (`:87, :93`) | Holds `lock` synchronously; never calls `cleanupAfterExit` | Eliminates the real preemption window during child termination; leaves stale `generation` set |
| 6 | `interruptAndWait()` when `!running` | Returns `true` early without calling `child.terminate()` (`:87`) | Unconditionally increments `interruptions += 1` even when `!running` (`:155`) | Produces false interruption accounting that diverges from OS process behavior |
| 7 | Semaphore lifecycle | Per-call local `DispatchSemaphore(value: 0)` (`:88`) | Single shared cross-generation `exchangeRelease` semaphore; signaled by `interruptAndWait` (`:159`) AND manually by tests (`:596, :619`) | Surplus permit leaks across exchanges and generations, silently breaking blocking invariants |
| 8 | Response generation | Real Python `BridgeServer` JSONL wire contract | Synthesizes hardcoded, non-schema-compliant responses inside `writeRequest` (`:104-130`), including for `source_identity_playback` | Masks cross-language wire-schema drift (Challenge B) |

---

## 7. Analysis of the Three Remediation Generations & TDD Integrity

### 7.1 Quantitative Progression & Hidden Scope Regression

| Generation | Commit | `BridgeEnvelopeTests` | Other 6 Files | Total Swift Tests | Reported Passing | Real-Process Tests Executed | Observed Defects & TDD Status |
|---|---|---:|---:|---:|---:|---:|---|
| Baseline | `a25fca9b` | 10 | 60 | 70 | — | — | Pre-C03 accepted baseline |
| Initial C03 | `0b05a944` | 21 | 60 | 81 | — | — | 0 `PythonBridge` injected-transport tests; C03-INV-F01..F04 opened |
| **Gen 1** | `4e3a2154` | 26 | 60 | 86 | **86** | **1** | Still 0 `PythonBridge` injected-transport tests; all 86 tests in target ran |
| **Gen 2** | `46c43274` | 38 | 60 | 98 | **97** | **0** (skipped) | `GEN2_CHRONOLOGICAL_RED=NOT_OBSERVED`; wire-limit test asserted the 65,537-byte bug; legacy callers unbound |
| **Gen 3** | `5efbfefa` | 49 | 60 | 109 | **108** (48 focused) | **0** (skipped) | Chronological RED for only 3/11 new tests (T20 sequential, T23, T29); silently deleted duplicate-completion test; broke `playLibrarySource`; left Challenges A/C/D/E/F/G/I open |

### 7.2 Why Rising Test Counts Masked Failure
1. **Scope Shrinkage:** Exact test-method enumeration proves that Generation 1's reported 86 passing tests covered all 86 methods in `VIPDesktopTests` (including `testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`). Generations 2 (98 total, 97 reported) and 3 (109 total, 108 reported) explicitly skipped that test. Real-process coverage dropped from **1 → 0** while headline pass counts rose by +22.
2. **Retrospective / Post-Hoc Test Authoring:** Generation 2 has `GEN2_CHRONOLOGICAL_RED=NOT_OBSERVED`. Generation 3 established chronological RED for only three tests (T20 legacy config misrouting, T23 hung aggregate exchange cleanup, T29 LF-inclusive response-wire size)—and even T20 tested only sequential routing, not concurrent replacement. The remaining 8 Generation-3 tests had no chronological RED receipt, allowing false-green fixtures (`:740-749`) and silent assertion deletions (`:826-862`) to pass unchallenged.
3. **Architectural Thrashing Under Patch-Oriented Remediation:** Each generation added new flags/guards across the split `PythonBridge.stateLock` and `BridgeOperationOwnership.condition` locks (`terminalChildExited`, `presentationGeneration`, `activeChildGeneration`, `isNonCorruptOperationError`), fixing a local symptom while opening a new cross-lock interleaving or backward-compatibility regression.

---

## 8. Invariant-to-Test Traceability Matrix

| Invariant ID | Critical Project Invariant | Current Coverage at `5efbfefa` | Observable Production Assertion Required | Target Verification Layer(s) |
|---|---|---|---|---|
| **INV-01** | Delayed recovery or quarantine for generation A can never clear `activeConfiguration`, `responseBuffer`, ownership, or terminate replacement generation B (including when `currentChildGeneration()` is `nil`) | **UNCOVERED** (`:570-579` tests double only) | Generation B remains running, `interruptionCount(genB) == 0`, `activeConfiguration == B`, `genB` buffer intact, subsequent exchange succeeds | Layer 1, Layer 2, Layer 4, Layer 7 |
| **INV-02** | Legacy occurrence-only `source_identity_playback` (`playLibrarySource`, `sourceIdentityPlayback(occurrenceID:)`) succeeds without quarantine; aggregate exact-pair playback enforces `(occurrence_id, source_revision_id)` | **BROKEN / UNCOVERED** (`:946-959` tests decoder only) | Legacy occurrence-only returns playback result with `interruptionCount == 0`; mismatched revision throws `.invalidPayload` | Layer 3, Layer 5, Layer 7 |
| **INV-03** | Any contradictory nominal-success envelope (`OK`/`NO_MATCH` with non-nil `error_code`, or `OK` playback with missing `result`) across legacy or aggregate ops is classified as protocol corruption and atomically quarantines transport before admission can reopen | **BROKEN / UNCOVERED** | Throws exact `.invalidEnvelope` (never `.transportFailure` or success), `interruptionCount == 1`, queued waiter fails `.notRunning`, subsequent calls fail until explicit `start()` | Layer 2, Layer 3, Layer 4 |
| **INV-04** | Competing transition (`stop()` behind `start(A)`/`run(A)`) prevents admission from reopening to waiting exchanges and advances presentation generation | **UNCOVERED** (`:1099-1122` tests 1 transition only) | Queued `stop()` acquires transition strictly before waiting `beginExchange`; waiting exchange fails `.notRunning`; zero exchanges execute on `genA` after `stop()` entry | Layer 1, Layer 4 |
| **INV-05** | Stale successes, stale failures (`.staleOperation` after mode change), and duplicate completions can never overwrite or demote current accepted capability evidence | **FLAKY / REGRESSED** (`:826-862` racy, deleted duplicate check) | Capability remains exact `.operationallyAccepted(config, req1, ctx, digest1)` across mode change, stale error, stale success, and duplicate completion without `Task.yield()` | Layer 2, Layer 4 |
| **INV-06** | If a child exits while a physical read/write is still unwound (`terminalChildExited`), retry `start(B)` fails with exact `.lifecycleUnresolved` without re-invoking recovery or double-interrupting | **PARTIAL / BROKEN ON RETRY** (`:581-623` bare throws) | Retry throws exact `BridgeError.lifecycleUnresolved`, `interruptionCount == 1`, `launchConfigurations` unchanged; succeeds only after physical operation unwinds | Layer 2, Layer 4, Layer 7 |
| **INV-07** | Every protocol guard (duplicate key, depth limit 60/61, 65,536-byte LF-inclusive framing, `request_id`, operation name) fails for its **own** single-defect reason | **FALSE-GREEN PRESENT** (`:386-403, :427-433, :740-749`) | Valid 1-hit baseline passes; single-field mutation fails with exact typed error case (`BridgeJSONValidationError` internal or typed `BridgeError`) | Layer 3, Layer 6 |
| **INV-08** | Test double matches `ProcessBridgeChildController` contract on replacement, error classification, lock release, EOF/dead-child reads, and semaphore custody | **VIOLATED** (8 divergences) | Both `ScriptedBridgeChild` and `ProcessBridgeChildController` pass identical `BridgeChildControllerContractTests` | Layer 2, Layer 7 |

---

## 9. Deterministic Adversarial Scenarios

Every scenario below eliminates `Task.yield()` loops, `DispatchQueue.global()` races, and wall-clock sleeps by using named rendezvous barriers and an injectable `ManualClock`.

### S-A / S-I: Generation-Fenced Recovery & Buffer Custody Under Replacement (Non-Nil & Nil-Generation Windows)
- **Exact Scenario:** Generation A's search hangs in `readChunk`; `stop()` times out on drain and enters `recoverAfterDrainTimeout`; Generation A unwinds and Generation B launches with a pre-buffered response chunk; Generation A's delayed recovery resumes (tested in two sub-cases: (1) `generation == genA`, (2) `generation == nil` during `start(B)`'s pre-store window).
- **Controlled Execution Interleaving:**
  1. T1 calls `searchPersonalLocalLibrary(configA)` → pauses at `enterRead(genA)`.
  2. T2 calls `stop()` → `ManualClock.advance(by: drainTimeout)` → enters `recoverAfterDrainTimeout` → pauses at `enterRecoverBeforeInterrupt(genA)`.
  3. Release `allowReadReturn(genA)` → T1 unwinds cleanly.
  4. T3 calls `start(configB)` → launches `genB` (Sub-case 2 pauses T3 between `controller.start(B)` and storing `activeChildGeneration` so `currentChildGeneration() == nil`, then releases after T2).
  5. Release `enterRecoverBeforeInterrupt(genA)` → T2 finishes.
  6. T4 calls `searchPersonalLocalLibrary(configB)` with `genB`'s pre-buffered valid response.
- **Fixture Requirements:** `ScriptedBridgeChild` with per-generation barriers (`enterRead`, `allowReadReturn`, `enterInterrupt`, `allowInterruptReturn`) and `ManualClock`. Valid golden JSONL response for `genB`.
- **Production Path Exercised:** `PythonBridge.stop()` → `recoverAfterDrainTimeout()` vs `PythonBridge.start(configuration:)` → `searchPersonalLocalLibrary(...)`.
- **Expected Behavioral Failure on `5efbfefa`:** Sub-case 1 wipes `genB`'s `activeConfiguration`/`responseBuffer`/ownership, causing T4 to fail with `.notRunning`; Sub-case 2 physically terminates `genB` (`interruptionCount(genB) == 1`).
- **Expected Success on Correct Successor:** `genB` remains alive (`interruptionCount(genB) == 0`), `activeConfiguration == configB`, `genB`'s buffer is intact, and T4 returns valid results.
- **Necessary Negative Assertions:** `XCTAssertEqual(child.interruptionCount(for: genB), 0)`; `XCTAssertEqual(child.activeGeneration, genB)`; T4 does not throw `.notRunning`.
- **Possible False-Green Mechanisms:** Testing `ControlledBridgeChild.cleanupAfterExit` directly instead of `PythonBridge`; failing to pre-populate `genB`'s response buffer.
- **Actual Process Required Eventually?** Yes (Layer 7).
- **Evidence Classification:** `MEASURED` (synthetic); operational behavior `NOT_OBSERVED` until Layer 7.

### S-B: Legacy Occurrence-Only Playback vs Aggregate Exact-Pair Playback
- **Exact Scenario:** Execute (1) `DiscoveryModel.playLibrarySource(verifiedSource)` and `PythonBridge.sourceIdentityPlayback(occurrenceID: "occ-1")` against a golden Python `source_identity_playback` response (no `source_revision_id` in request), and (2) aggregate `playOriginalSource(occurrenceID: "occ-1", sourceRevisionID: "rev-1")` with both matching and mismatched response revisions.
- **Controlled Execution Interleaving:** Sequential deterministic exchange; verify bridge remains reusable on a follow-up request immediately after occurrence-only playback.
- **Fixture Requirements:** Golden JSONL fixtures generated/validated against `src/vip_fvs/bridge.py:286,312` (`source_identity_playback` request and response).
- **Production Path Exercised:** `DiscoveryModel.playLibrarySource` (`:2210-2213`) → `PythonBridge.sourceIdentityPlayback(occurrenceID:)` (`:898-900`) → `exchangeOnController` (`:1026-1033`).
- **Expected Behavioral Failure on `5efbfefa`:** Throws `BridgeError.invalidPayload` and increments `child.interruptionCount` to 1, killing the healthy child.
- **Expected Success on Correct Successor:** Legacy occurrence-only returns resolved playback path with `interruptionCount == 0` and follow-up request succeeds; aggregate exact-pair succeeds on matching pair and throws exact `.invalidPayload` on mismatched `source_revision_id`.
- **Necessary Negative Assertions:** `XCTAssertEqual(child.interruptionCount, 0)` after legacy playback; `XCTAssertEqual(child.launchCount, 1)` across legacy playback + follow-up search.
- **Possible False-Green Mechanisms:** Calling `decodePersonalLocalPlaybackResponse` directly or using `ControlledBridgeChild`'s hardcoded response synthesizer.
- **Actual Process Required Eventually?** Yes (Layer 7).
- **Evidence Classification:** `MEASURED` (synthetic/contract); operational `NOT_OBSERVED` until Layer 7.

### S-C / S-J: Contradictory Nominal-Success Envelopes & Atomic Pre-Admission Quarantine
- **Exact Scenario:** Inject three single-defect contradictory responses while a second caller is queued in `beginExchange`: (1) aggregate search `status: "OK", error_code: "ERR"` with valid 1-hit `result`, (2) aggregate playback `status: "OK"` with missing `result`, (3) legacy `search` `status: "OK", error_code: "ERR"` with valid `result`.
- **Controlled Execution Interleaving:**
  1. T1 begins exchange on `genA` → pauses at `enterRead(genA)`.
  2. T2 calls `search` on `genA` → pauses at `enterBeginExchangeWait`.
  3. Inject contradictory JSONL line and release `allowReadReturn(genA)`.
  4. Wait for both T1 and T2 to complete.
  5. Issue T3 follow-up request without calling `start()`.
- **Fixture Requirements:** Valid 1-hit baseline JSONL mutated with a single contradictory field per variant.
- **Production Path Exercised:** `PythonBridge.withConfigurationBoundExchange` → `exchangeOnController` → `decodePersonalLocalSearchResponse` / `decodePersonalLocalPlaybackResponse` → `quarantineIfCorrupt` → `BridgeOperationOwnership.finishExchange`.
- **Expected Behavioral Failure on `5efbfefa`:** Variants 1 & 2 throw `.transportFailure` with `interruptionCount == 0` and T2 executes on the corrupted transport; Variant 3 returns **success**!
- **Expected Success on Correct Successor:** All three variants throw exact `BridgeError.invalidEnvelope`, `interruptionCount == 1`, T2 fails immediately with `.notRunning` (zero writes from T2), and T3 fails with `.notRunning`.
- **Necessary Negative Assertions:** `XCTAssertEqual(child.writeCount, 1)` (T2 never writes to the pipe); `XCTAssertNotEqual(thrownError, .transportFailure)`.
- **Possible False-Green Mechanisms:** Testing `BridgeOperationOwnership` directly without `PythonBridge`, or testing `status: "ERROR"` instead of `status: "OK"`/`"NO_MATCH"`.
- **Actual Process Required Eventually?** No for protocol classification (Layer 2–4 sufficient); optional smoke in Layer 7.
- **Evidence Classification:** `MEASURED` (synthetic).

### S-D: Competing `stop()` Behind Active Transition (`start` / `run`) vs Queued Exchange
- **Exact Scenario:** T1 holds `activeTransition` (`start(A)` or `run(A)`), T2 calls `stop()`, and T3 calls `searchPersonalLocalLibrary(A)` while T1 is active.
- **Controlled Execution Interleaving:**
  1. T1 enters `start(A)` (or `withConfigurationBoundExchange`) → pauses at barrier inside active transition before `finishTransition`.
  2. T2 calls `stop()` → enters `beginTransition` and registers pending shutdown (verified via barrier `enterPendingTransitionWait`).
  3. T3 calls `searchPersonalLocalLibrary(A)` → enters `beginExchange` and blocks at `enterBeginExchangeWait`.
  4. Release T1's barrier; record execution order of T2 and T3.
- **Fixture Requirements:** Barrier-instrumented single-owner state machine + `ScriptedBridgeChild`.
- **Production Path Exercised:** `PythonBridge.start` / `run` + `PythonBridge.stop` + `PythonBridge.searchPersonalLocalLibrary` + ownership admission gate.
- **Expected Behavioral Failure on `5efbfefa`:** `finishTransition` sets `admissionOpen = true`, allowing T3 to acquire `activeExchange` and write to `genA` before T2 executes `stop()`.
- **Expected Success on Correct Successor:** Pending shutdown blocks admission; T2 executes `stop()` strictly before T3 wakes; T3 fails with `.notRunning` (or `.staleOperation`) with `writeCount == 0` for T3; `presentationGeneration` advances monotonically.
- **Necessary Negative Assertions:** `XCTAssertEqual(t3Writes, 0)`; `XCTAssertLessThan(stopStartSeq, t3WakeSeq)`.
- **Possible False-Green Mechanisms:** Running only 1 transition + 1 exchange, or relying on OS thread scheduling without forcing T2 and T3 to both be queued before releasing T1.
- **Actual Process Required Eventually?** No (concurrency state machine is deterministic in Layer 1/4).
- **Evidence Classification:** `MEASURED` (synthetic).

### S-E: Stale Failure & Mode-Change Capability Protection (Zero Yield Loops)
- **Exact Scenario:** Establish `.operationallyAccepted(config, req1, ctx, digest1)`. Start `req2` paused in `readChunk`. Trigger (Variant 1) `model.handleRetrievalModeChange()` followed by `req2` failing with `.staleOperation`, and (Variant 2) start `req3` (succeeding) followed by `req2` failing with `.operationFailure` and a duplicate completion of `req1`.
- **Controlled Execution Interleaving:** Use explicit barriers on `onSearchStarted` and `enterRead(req2)`—**zero** `Task.yield()` loops and **zero** sleeps. Await deterministic completion of `req2` after mode change / `req3` acceptance.
- **Fixture Requirements:** Valid golden 1-hit search responses for `req1` and `req3`; deterministic failure injection for `req2`.
- **Production Path Exercised:** `DiscoveryModel.searchPersonalLocalLibrary` → `handleRetrievalModeChange` (`:1576-1581`) → `onSearchUnavailable` (`:556`) → `recordPersonalLocalLibrarySearchUnavailable` (`:1511-1524`).
- **Expected Behavioral Failure on `5efbfefa`:** Variant 1 overwrites `.operationallyAccepted` with `.unavailableOrError("staleOperation", config)` because `activePersonalLocalSearchID` was not cleared.
- **Expected Success on Correct Successor:** Capability remains exact `.operationallyAccepted(config, req1, ctx, digest1)` in Variant 1 and `.operationallyAccepted(config, req3, ctx, digest3)` in Variant 2; duplicate completion is a verified no-op.
- **Necessary Negative Assertions:** Assert exact enum case and associated `(requestID, digest)`—never weak `!= .operationallyAccepted`.
- **Possible False-Green Mechanisms:** Using `for _ in 0..<10 { await Task.yield() }` or asserting state before `req2` finishes settling on `@MainActor`.
- **Actual Process Required Eventually?** No.
- **Evidence Classification:** `MEASURED` (synthetic).

### S-F: Unwound Physical Operation Custody on Retry (Legacy & Aggregate)
- **Exact Scenario:** Block both legacy `run("search")` and aggregate `searchPersonalLocalLibrary` in `readChunk` with `holdReadAfterInterrupt`. Call `stop()` → `.drainTimedOut`. While the read is still held, call `start(configB)`. Then release the held read and call `start(configB)` again.
- **Controlled Execution Interleaving:** Barrier `enterRead` → `stop()` + `ManualClock.advance(drainTimeout)` → `start(configB)` while read still held → release `allowReadReturn` → second `start(configB)`.
- **Fixture Requirements:** `ScriptedBridgeChild` supporting `holdReadAfterInterrupt` without a 2-second timeout.
- **Production Path Exercised:** `PythonBridge.stop()` → `PythonBridge.start(configuration:)` (`:1050-1059`) → `exchangeWithRequestID` (legacy) and `withConfigurationBoundExchange` (aggregate).
- **Expected Behavioral Failure on `5efbfefa`:** First `start(configB)` re-invokes `recoverAfterDrainTimeout()`, bumps `interruptionCount` from 1 to 2, and throws `.drainTimedOut` instead of `.lifecycleUnresolved`.
- **Expected Success on Correct Successor:** First `start(configB)` throws exact `BridgeError.lifecycleUnresolved` with `interruptionCount == 1` and `launchConfigurations == [configA]`; after read unwinds, second `start(configB)` succeeds and launches `configB`.
- **Necessary Negative Assertions:** `XCTAssertEqual(child.interruptionCount, 1)` after failed retry; `XCTAssertNotEqual(thrownError, .drainTimedOut)`.
- **Possible False-Green Mechanisms:** Bare `XCTAssertThrowsError(try bridge.start(...))` (the exact defect in `BridgeEnvelopeTests.swift:593, 618`).
- **Actual Process Required Eventually?** Yes (Layer 7).
- **Evidence Classification:** `MEASURED` (synthetic); operational `NOT_OBSERVED` until Layer 7.

### S-G: Single-Defect Protocol & Scanner Mutation-Resistant Fixtures
- **Exact Scenario:** Start from a single verified 1-hit `status: "OK"` golden response that passes unmutated. Create one test per guard by mutating **exactly one property**: (1) duplicate JSON key (same `"OK"` status, valid 1-hit body), (2) container depth 61 on valid 1-hit object, (3) 65,537-byte LF-inclusive line vs 65,536-byte valid line, (4) mismatched `request_id` on valid 1-hit body, (5) wrong `operation` on valid 1-hit body.
- **Controlled Execution Interleaving:** Deterministic synchronous/single-exchange execution through `PythonBridge`.
- **Fixture Requirements:** Baseline valid 1-hit fixture + single-mutation builders. Promote `BridgeJSONValidationError` (`VIPDesktopApp.swift:320`) to `internal` or map each failure mode to a distinct `BridgeError` case.
- **Production Path Exercised:** `PythonBridge` wire framing + `BridgeJSONScanner` + response decoders + quarantine.
- **Expected Behavioral Failure on `5efbfefa`:** Cannot assert exact `.duplicateKey` (private type); existing `:740-749`, `:386-403`, `:427-433` pass even when targeted guards are disabled.
- **Expected Success on Correct Successor:** Baseline passes; each single-defect fixture fails with its exact expected error case and triggers `interruptionCount == 1`.
- **Necessary Negative Assertions:** Assert unmutated baseline succeeds inside the same test fixture factory; assert exact error case (no bare `XCTAssertThrowsError`, no empty `catch {}`).
- **Possible False-Green Mechanisms:** Combining two schema violations in one JSON string; asserting only `throws` or `interruptionCount == 1`.
- **Actual Process Required Eventually?** No (Layer 3 + Layer 6).
- **Evidence Classification:** `MEASURED` (synthetic/contract).

---

## 10. Recommended Layered Verification Architecture

A nine-layer verification architecture separates deterministic design-invariant proof from operational qualification while keeping `VIPDesktop` dependency-free on Swift 6.0:

1. **Layer 1 — Pure State-Transition & Reference-Model Tests:** Refactor `PythonBridge` + `BridgeOperationOwnership` into a **single-owner** state machine owning `(generation, configuration, responseBuffer, admission, activeTransition, pendingShutdown, activeExchange, physicalCustody)`. Verify every transition against a pure functional reference model over seeded randomized action sequences (Herlihy & Wing linearizability).
2. **Layer 2 — Production-Owner Behavioral Tests via Faithful Injected Transport (`ScriptedBridgeChild`):** Replace `ControlledBridgeChild` with `ScriptedBridgeChild` that obeys the exact `BridgeChildController` contract (interrupt+cleanup on replacement, `.staleOperation` on gen mismatch, dead-child read failure, per-generation barriers, no 2s timeout, no synthetic non-schema responses). Every behavioral test must invoke `PythonBridge` or `DiscoveryModel`—never doubles alone.
3. **Layer 3 — Cross-Language Protocol & Contract Tests:** Maintain a shared golden JSONL directory (`tests/contracts/bridge_wire/`) consumed by both Python `pytest` and Swift `swift test`, covering legacy ops (including occurrence-only `source_identity_playback`), aggregate search/playback, exact 65,536-byte LF-inclusive wire framing, contradictory envelopes, duplicate keys, and nesting depth 60/61.
4. **Layer 4 — Deterministic Competing-Operation Interleaving Tests:** Drive all competing transitions (`start`/`run`/`stop`/`exchange`/`recoverAfterDrainTimeout`/`quarantine`) using named rendezvous barriers and an injectable `ManualClock` (`Swift.Clock` / custom clock protocol). Ban `Task.yield()` loops, `Thread.sleep`, and wall-clock timeouts in unit tests.
5. **Layer 5 — Legacy & Aggregate Compatibility Regression Tests:** Explicitly cover every production caller surface (`DiscoveryModel.playLibrarySource`, `PythonBridge.sourceIdentityPlayback(occurrenceID:)`, `BridgeStartupSettings` legacy ops, aggregate search/playback).
6. **Layer 6 — Targeted Fault-Injection / Mutant-Kill Verification:** For each high-risk guard (generation check, `nil`-generation guard, duplicate-key check, contradictory `error_code` check, pending-shutdown gate, `lifecycleUnresolved` retry guard), verify a single-line mutant is killed by a named test failing with the exact expected error case.
7. **Layer 7 — Separately Authorized Actual-Process Qualification:** Run a shared `BridgeChildControllerContractTests` suite against both `ScriptedBridgeChild` and `ProcessBridgeChildController` + real `/usr/bin/python3` under explicit operational authorization, covering `SIGTERM`, exit/EOF races, 64KB macOS pipe behavior, 65,536-byte framing, and restart custody.
8. **Layer 8 — Independent Adversarial Review:** Static audit of concurrency seams, assertion specificity (zero bare `XCTAssertThrowsError`, zero empty `catch {}`), single-defect fixture hygiene, and test-deletion diff checks.
9. **Layer 9 — Integration Acceptance Evidence:** Immutable evidence bundle linking exact base/head commit & tree SHAs, chronological RED receipt, GREEN receipt, invariant-to-test matrix, and explicit `NOT_OBSERVED` operational boundaries.

---

## 11. TDD Receipt Requirements

To prevent future false-green cycles and preserve auditability:

1. **Mandatory Chronological RED Receipt (Before First Product Edit):**
   - Record exact unmodified base commit SHA and tree SHA.
   - Commit or hash the **test-only diff** before touching `VIPDesktopApp.swift` (or any product file).
   - Capture the exact test command and raw failure output proving each new/modified test **compiles cleanly and fails on its intended behavioral assertion** (not a compile error, missing symbol, or secondary fixture defect).
   - For tests requiring visibility of an internal error type (e.g., `BridgeJSONValidationError`), separate the visibility/contract seam commit from the behavior-fix commit so RED remains purely behavioral.
2. **Retrospective Defect Detection vs Chronological TDD Compliance:**
   - A test added *after* an implementation fix—or verified only via code inspection—is **retrospective defect coverage**, not chronological TDD compliance.
   - Never fabricate or backfill missing historical RED receipts. Permanent baseline records must remain:
     - `GEN2_CHRONOLOGICAL_RED = NOT_OBSERVED`
     - `GEN3_TDD_COMPLIANCE = NOT_ESTABLISHED` (chronological RED verified only for T20, T23, T29).
3. **Assertion-Preservation Diff Gate:** Any commit that deletes, skips, or weakens an existing test assertion (such as Gen 3 deleting duplicate-completion assertions at `BridgeEnvelopeTests.swift:826-862` or skipping the real-Python test) must include an explicit supersession note mapping the old assertion to a stronger replacement.

---

## 12. Integration Acceptance and Rejection Criteria

### 12.1 Explicit Acceptance Criteria

1. **Architecture Acceptance:** Single-owner concurrency state machine for `(generation, configuration, buffer, admission, transition, pendingShutdown, exchange, custody)`. Any split-lock design (`stateLock` + `condition`) is an automatic rejection.
2. **Behavioral Regression Acceptance:** 100% of invariants `INV-01` through `INV-08` mapped to Layer 2–5 production-path tests with exact error-case assertions, negative post-condition assertions, and zero `Task.yield()` or wall-clock timing assumptions.
3. **Source-Code Acceptance:** Zero unguarded `nil`-generation termination paths, zero unconditional `clearActiveConfiguration()`/`reconcileChildExit()` in recovery/quarantine, explicit legacy vs aggregate playback contract handling, and internal/typed error surfacing for exact assertions.
4. **Synthetic Qualification:** All Layer 1–6 tests pass deterministically across repeated runs (e.g., 10x repeat with zero flakiness), and `ScriptedBridgeChild` passes `BridgeChildControllerContractTests`.
5. **Actual-Process Qualification (Separately Authorized):** Layer 7 `ProcessBridgeChildController` + real Python bridge tests pass under explicit operational authority; until executed, operational qualification must be recorded strictly as `NOT_OBSERVED`.
6. **Integration Readiness:** Cross-language golden fixtures (`tests/contracts/bridge_wire/`) pass in both Python `pytest` and Swift `swift test` on the exact candidate commit.
7. **Evidence Completeness:** Immutable receipt bundle containing base/head SHAs, tree SHAs, chronological RED receipt, GREEN receipt, mutant-kill verification for critical guards, and explicit scope disclosures.
8. **Independent Reviewer Acceptance:** Adversarial reviewer confirms no bare `XCTAssertThrowsError` on defect tests, no multi-defect fixtures, no silent assertion deletions, and no test-double fidelity drift.
9. **Failure Escalation:** Any defect that crosses lock/ownership boundaries or reveals a test-double fidelity mismatch escalates immediately from patch remediation to architecture review.
10. **Stopping Unsuccessful Remediation Cycles:** Hard cap of **2 incremental remediation generations** on the same architectural seam. If a Generation-2 candidate still exhibits any cross-invariant regression, unresolved concurrency race, or missing chronological RED receipt, incremental patching is **halted** and an architectural redesign is required before further code is written.

### 12.2 Evaluation of the Previous Remediation Policy

The previous policy failed to detect architectural failure early enough because it used **monotonically increasing test counts** (86 → 97 → 108) and a **2-file write ceiling** as proxy health indicators while lacking:
- a single-owner concurrency requirement (allowing split-lock patching through three generations),
- a test-double fidelity contract (allowing `ControlledBridgeChild` to mask 8 production behaviors),
- cross-language golden contract fixtures (allowing Swift to silently break Python's occurrence-only playback contract), and
- a hard chronological-RED gate before Generation 2 and Generation 3 edits.

Enforcing the 2-generation stop rule + single-owner architecture gate + chronological RED receipt eliminates the patch-and-test-count spiral.

---

## 13. Cost and Complexity Assessment

| Verification Layer | New External Dependencies | Estimated Test Code Footprint | Runtime Cost | Maintenance Burden |
|---|---:|---:|---:|---|
| Layer 1 (Pure State-Machine + Reference Model) | 0 | ~180 LOC Swift | < 50 ms | Low; directly documents concurrency contract |
| Layer 2 (`ScriptedBridgeChild` + Contract Suite) | 0 | ~220 LOC Swift (replaces 148 LOC `ControlledBridgeChild`) | < 100 ms | Low; eliminates double drift |
| Layer 3 (Shared Golden JSONL Fixtures) | 0 | ~15 small `.jsonl` files + ~80 LOC loader in Python & Swift | < 50 ms | Very Low; single source of truth |
| Layer 4–5 (Deterministic Interleaving & Legacy Tests) | 0 | ~250 LOC Swift | < 200 ms | Low; zero flakiness |
| Layer 6 (Targeted Mutant-Kill Checklist) | 0 | Procedural / PR checklist (0 runtime deps) | ~1–2 min manual/scripted | Very Low |
| Layer 7 (Real-Process Qualification) | 0 | Reuses `BridgeChildControllerContractTests` + `/usr/bin/python3` | ~2–5 s (authorized runs only) | Low |

**Total Net Footprint:** ~400–600 net LOC of dependency-free Swift 6.0 / Python test code, running Layers 1–5 in **< 1 second** with zero SwiftPM dependency additions.

---

## 14. Rejected Alternatives and Reconsideration Triggers

| Rejected Alternative | Reason Rejected | Reconsideration Trigger |
|---|---|---|
| Automated full-suite Swift mutation testing (`muter`) in ordinary CI | High macOS build/test latency and tooling fragility relative to targeted single-line mutant-kill verification on the ~8 critical bridge guards | Reconsider if the bridge core is extracted into a standalone sub-second Swift package with dedicated CI runners |
| Full deterministic simulation hypervisors (e.g., FoundationDB-style simulation / Antithesis / Rust Loom) | Disproportionate engineering overhead for a single local stdio child-process bridge | Reconsider if VIP evolves into a multi-worker, distributed, or networked bridge pool |
| Running live Python child processes and real media archives in ordinary unit CI | Violates VIP's operational/media authorization boundaries (`AGENTS.md`) and introduces OS timing flakiness into unit feedback loops | Keep strictly in separately authorized Layer 7 qualification |
| Migrating all existing `XCTest` files to `Swift Testing` immediately | Adds churn unrelated to closing the verified invariants; `XCTest` already supports deterministic barriers, typed error assertions, and `@MainActor` isolation | Reconsider only for newly authored standalone test targets after C03 invariants are closed |

---

## 15. Evidence Limitations

1. **Reported Execution Counts Are Not Independently Re-Executed:** Per read-only investigation rules, no `swift test`, `pytest`, or child processes were executed. Reported test pass counts (Gen 1: 86, Gen 2: 97, Gen 3: 108 total / 48 focused) are treated strictly as **reported evidence** from PR #354 and repository records, cross-checked statically against exact test-method counts in Git trees.
2. **Generation 1 Raw Execution Log:** Static method counts confirm `4e3a2154` contained exactly 86 test methods (including the 1 real-Python test), strongly indicating Generation 1 ran it while Generations 2 and 3 skipped it; however, a raw Generation-1 command transcript was not independently verified.
3. **Permanent Historical TDD Gaps:** `GEN2_CHRONOLOGICAL_RED=NOT_OBSERVED` and `GEN3_TDD_COMPLIANCE=NOT_ESTABLISHED` (RED verified only for T20, T23, T29) are permanent facts of the rejected candidate history.
4. **Operational Runtime Behavior (`NOT_OBSERVED`):** Actual macOS `Foundation.Process`, `Pipe` (64KB kernel buffer), `FileHandle.availableData` EOF semantics, and `SIGTERM` / `terminationHandler` vs `child.isRunning` races (`VIPDesktopApp.swift:88-91`) cannot be verified statically and remain `NOT_OBSERVED` until Layer 7 separately authorized qualification.
5. **Unresolved Contract Question:** Whether `handleStartupSettingsChange` vs `handleRetrievalModeChange` should clear or preserve `personalLocalLibrarySearchCapability` on unrelated legacy retrieval setting changes (previously flagged in `C03-INV-F02`) requires explicit C02/R279 product-contract confirmation before implementation.

---

## 16. External References

1. **Will Wilson**, *"Testing Distributed Systems with Deterministic Simulation,"* Strange Loop 2014 (FoundationDB deterministic scheduling, fault injection, and simulated clocks).
2. **Maurice P. Herlihy & Jeannette M. Wing**, *"Linearizability: A Correctness Condition for Concurrent Objects,"* ACM Transactions on Programming Languages and Systems (TOPLAS), Vol. 12, No. 3, pp. 463–492, July 1990.
3. **Gerard Meszaros**, *xUnit Test Patterns: Refactoring Test Code,* Addison-Wesley, 2007 (Test-Double Fidelity, Fragile Tests, Assertion Roulette, and Verification Adequacy).
4. **Martin Fowler**, *"ContractTest,"* martinfowler.com, and **Ian Robinson**, *"Consumer-Driven Contracts: A Service Evolution Pattern,"* martinfowler.com (Cross-boundary wire-contract verification).
5. **Yue Jia & Mark Harman**, *"An Analysis and Survey of the Development of Mutation Testing,"* IEEE Transactions on Software Engineering (TSE), Vol. 37, No. 5, pp. 649–678, 2011.
6. **Kent Beck**, *Test-Driven Development: By Example,* Addison-Wesley, 2002 (Chronological behavioral RED-GREEN-REFACTOR falsification discipline).
7. **Swift Evolution SE-0329** (*Clock, Instant, and Duration*) & **Swift 6.0 Concurrency / Actor Isolation Documentation** (Apple / swift.org — injectable `Clock` abstractions and deterministic async test isolation).
8. **Swift Evolution SE-0417** (*Swift Testing Framework*) & **XCTest Documentation** (Apple Developer Documentation — typed error assertions and test isolation on macOS 14 / Swift 6.0).
