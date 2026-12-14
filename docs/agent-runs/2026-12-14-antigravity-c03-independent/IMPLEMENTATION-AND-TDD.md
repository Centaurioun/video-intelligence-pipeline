# UNI-H3-C03 — Implementation and TDD Record

## 1. Chronological RED-GREEN-REFACTOR Receipts

1. **B02 Baseline Behavioral RED (`localV2Selected` startup contract):**
   - Executed `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-c03-antigravity-build --skip testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`.
   - Observed **RED**: `testLaunchConfigurationUsesSharedLocalV2StartupContractOnlyWhenSelected` failed with 5 `XCTAssertTrue` failures because B02 nested `--local-v2-*` flags inside `if usesRealEG2`.
   - **GREEN**: Extracted `BridgeContracts.swift`, fixed nesting, verified 69/69 Swift tests passing in 0.023s.

2. **Cross-Language Wire Contract Fixtures (RED -> GREEN):**
   - Created `tests/contracts/bridge_wire/wire_contract_fixtures.json` and `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py`.
   - First pytest run caught a fixture `query_sha256` digest mismatch (**RED**, 1 failed, 29 passed).
   - Corrected digest to `sha256("ballet leap")`; re-ran pytest -> **GREEN** (30 passed, 3 subtests passed in 0.15s).
   - Added Swift consumer test `testSharedWireContractFixturesMatchSwiftCodecAnd24Operations` -> **GREEN** (verified exact 24 operations, valid envelopes including negative/`> 2^53` signed PTS, and all 6 invalid envelope classes).

3. **Lifecycle, Transport, Protocol & Presentation Adversarial Coverage (Initial Signed Commit `2ff3a7d6`):**
   - Added `BridgeRecoveryTests.swift` (pure state machine + production `PythonBridge` with deterministic `ScriptedSession`), expanded `BridgeEnvelopeTests.swift` and `SharedRetrievalTests.swift`.
   - Initial model-free Swift test suite on `2ff3a7d6`: **94 tests executed, 88 passed, 6 skipped** (opt-in qualification), **0 failures** (in 0.063s, 0 physical Python processes launched).

4. **Post-Review Remediation Round (Signed Commit `814bc77c`):**
   - Resolved 7 review defects across `BridgeContracts.swift`, `BridgeTransport.swift`, and `BridgeLifecycle.swift`:
     1. Captured exact top-level `"result"` JSON byte range in `StrictJSONValidator` so `BridgeWireCodec` preserves unmutated wire bytes (avoiding `JSONSerialization` round-trip precision loss), and rejected floating-point PTS values via `!CFNumberIsFloatType`.
     2. Enforced the strict outer-envelope key allowlist (`allowedOuterKeys`) and `operation == "personal-local-library-search"` discriminator on nominal Personal Local search responses.
     3. Transferred exclusive `stderrPipe.fileHandleForReading` close ownership to the background stderr drainer on EOF to eliminate close-while-reading FD races.
     4. Removed `interruptIO()` from child-exit paths (`handleTermination` and `observeChildExit` -> `.deferToInFlightUnwind`) so buffered stdout drains before clean EOF maps to `BridgeError.processExited`, mapped zero-byte closed-stdin writes to `BridgeError.processExited`, and handled `POLLNVAL` explicitly in `Darwin.poll`.
     5. Added `CompleteRetirementResult` (`stopWasRequested`) and `.starting`/`.retiring` `stopRequested` rejection so a stop arriving during configuration replacement aborts replacement (`BridgeError.stopped`) and never launches Gen B.
     6. Tracked `matchedTargetGeneration` across `stop(expectedGeneration:)` waits so matching-generation retirement from `.starting`, in-flight, or `.retiring` accurately returns `true`.
     7. Made `PersonalLocalBridgeAdapter.searchPersonalLocalLibrary` fail closed on missing/invalid 6 trusted startup fields before launch, and propagated parent `Task` cancellation via `runCancellableBridgeWork` before spawning a child process.
   - Added 6 regression tests:
     - `BridgeEnvelopeTests.swift` (+2): `testValidateExactPTSRejectsFloatingPointAndPreservesUnmutatedResultSlice`, `testValidateCommonEnvelopeRejectsUnexpectedOuterKeysAndWrongOperationDiscriminator`.
     - `BridgeRecoveryTests.swift` (+4): `testStopWithExpectedGenerationReturnsTrueWhenMatchingGenerationRetiresFromInFlight`, `testStopDuringConfigurationReplacementAbortsReplacementAndNeverLaunchesGenB`, `testPersonalLocalBridgeAdapterFailsClosedWhenSixStartupFieldsMissing`, `testPersonalLocalBridgeAdapterRespectsTaskCancellationBeforeLaunch`.
   - Post-remediation model-free Swift test suite (`xcrun swift test` on `814bc77c`): **100 tests executed, 94 passed, 6 skipped** (opt-in qualification), **0 failures** (0.089s, 0 physical Python processes launched).
   - Post-remediation targeted actual-process verification (`Launch #10/11` on `814bc77c`): Case 3 (`testCase3_ChildExitAfterRequestSubmissionTypedUncertaintyAndRetirement`) **PASS** (`VERIFIED`).

## 2. Requirement-to-Test Traceability

| Requirement (Section 8) | Verification Tests |
|---|---|
| 8.1 Authoritative lifecycle & no replacement before retirement | `BridgeRecoveryTests.testStateMachineBlocksReplacementWhenPreviousGenerationIsUnresolved`, `testWrongGenerationStopDoesNotTouchReplacementGenerationB`, `testStopDuringConfigurationReplacementAbortsReplacementAndNeverLaunchesGenB` |
| 8.2 Startup custody, sticky stop, wrong-gen rejection | `BridgeRecoveryTests.testStateMachineStickyStopDuringStartupRefusesInstallAndRetiresExactGeneration`, `testStopDuringStartupBeforeInstallRetiresChildImmediately`, `testStateMachineFencesWrongGenerationStopDuplicateRecoveryAndLateExits`, `testStopWithExpectedGenerationReturnsTrueWhenMatchingGenerationRetiresFromInFlight` |
| 8.3 & 8.4 Physical macOS transport & prompt reads | Early 2-launch transport probe + `BridgeProcessQualificationTests` (6/6 PASS on `2ff3a7d6`; Case 3 re-verified PASS on `814bc77c`) |
| 8.5 Common envelope & 24 typed operations | `BridgeEnvelopeTests.testSharedWireContractFixturesMatchSwiftCodecAnd24Operations`, `testValidateCommonEnvelopeRejectsUnexpectedOuterKeysAndWrongOperationDiscriminator`, `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py` |
| 8.6 Wire framing, boundaries, duplicate keys, trailing bytes | `BridgeEnvelopeTests.testWireFramerHandlesFragmentationBoundariesBlankAndTrailingBytes`, `testRequestEncodingRejectsOversizedRequestsBeforeWrite` |
| 8.7 Error classification, quarantine, no auto-retry | `BridgeRecoveryTests.testContradictoryNominalSuccessEnvelopeQuarantinesTransportAtomically`, `testAuthorizationDenialKeepsSynchronizedTransportHealthyAndReusable`, `testPostWriteChildExitReturnsUncertainErrorWithZeroAutoRetry` |
| 8.8 Six trusted Personal Local startup fields | `BridgeEnvelopeTests.testPersonalLocalLibraryStartupConfigRequiresAllSixFieldsAndFailsClosed`, `BridgeRecoveryTests.testPersonalLocalBridgeAdapterFailsClosedWhenSixStartupFieldsMissing` |
| 8.9 `PersonalLocalDiscoveryClient` adapter compatibility | `BridgeRecoveryTests.testPersonalLocalBridgeAdapterIntegratesWithPersonalLocalDiscoveryModel`, `testPersonalLocalBridgeAdapterRespectsTaskCancellationBeforeLaunch` |
| 8.10 Exact signed PTS & legacy vs aggregate playback | `BridgeEnvelopeTests.testSharedWireContractFixturesMatchSwiftCodecAnd24Operations`, `testValidateExactPTSRejectsFloatingPointAndPreservesUnmutatedResultSlice`, `BridgeRecoveryTests.testLegacyOccurrenceOnlyAndAggregateExactPairPlaybackAreDistinct` |
| 8.11 Query/presentation identity, A->B->A, `NO_MATCH`/`ABSTAIN` | `SharedRetrievalTests.testHybridAbstainAndNoMatchArePreservedAsCompletedEmptyOutcomes`, `testPersonalLocalStartupSettingsTransitionABAChangesContextIdentity`, `testPresentationInvalidationDoesNotPoisonHealthyBridgeTransport` |

## 3. Focused Guard-Falsification (Mutation) Checks

Each critical guard was deliberately mutated one at a time, its targeted test was executed to confirm behavioral RED (KILLED), and exact source bytes were restored before full suite re-verification:

| Mutation ID | Guard Falsified | Targeted Test | Result |
|---|---|---|---|
| `M1_generation_fencing_running` | `requestStop` `.running` `expectedGeneration != gen` check | `BridgeRecoveryTests/testWrongGenerationStopDoesNotTouchReplacementGenerationB` | **KILLED** (exit 1) |
| `M2_duplicate_key_detection` | `StrictJSONValidator` `seenKeys.insert(key).inserted` check | `BridgeEnvelopeTests/testSharedWireContractFixturesMatchSwiftCodecAnd24Operations` | **KILLED** (exit 1) |
| `M3_exact_pair_identity` | `BridgeWireCodec` `decoded.source_revision_id == expectedRev` check | `BridgeRecoveryTests/testLegacyOccurrenceOnlyAndAggregateExactPairPlaybackAreDistinct` | **KILLED** (exit 1) |
| `M4_byte_limit_enforcement` | `BridgeLineFramer` `frameLengthInclusive > maxLineBytes` check | `BridgeEnvelopeTests/testWireFramerHandlesFragmentationBoundariesBlankAndTrailingBytes` | **KILLED** (exit 1) |
| Restore Verification | All 4 mutations reverted | Full Swift suite (`xcrun swift test`) | **GREEN** (exit 0) |
