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

3. **Lifecycle, Transport, Protocol & Presentation Adversarial Coverage:**
   - Added `BridgeRecoveryTests.swift` (pure state machine + production `PythonBridge` with deterministic `ScriptedSession`), expanded `BridgeEnvelopeTests.swift` and `SharedRetrievalTests.swift`.
   - Full model-free Swift test suite: **88 tests executed, 0 failures** (in 0.055s, 0 physical Python processes launched).

## 2. Requirement-to-Test Traceability

| Requirement (Section 8) | Verification Tests |
|---|---|
| 8.1 Authoritative lifecycle & no replacement before retirement | `BridgeRecoveryTests.testStateMachineBlocksReplacementWhenPreviousGenerationIsUnresolved`, `testWrongGenerationStopDoesNotTouchReplacementGenerationB` |
| 8.2 Startup custody, sticky stop, wrong-gen rejection | `BridgeRecoveryTests.testStateMachineStickyStopDuringStartupRefusesInstallAndRetiresExactGeneration`, `testStopDuringStartupBeforeInstallRetiresChildImmediately`, `testStateMachineFencesWrongGenerationStopDuplicateRecoveryAndLateExits` |
| 8.3 & 8.4 Physical macOS transport & prompt reads | Early 2-launch transport probe + `BridgeProcessQualificationTests` (6/6 PASS) |
| 8.5 Common envelope & 24 typed operations | `BridgeEnvelopeTests.testSharedWireContractFixturesMatchSwiftCodecAnd24Operations`, `tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py` |
| 8.6 Wire framing, boundaries, duplicate keys, trailing bytes | `BridgeEnvelopeTests.testWireFramerHandlesFragmentationBoundariesBlankAndTrailingBytes`, `testRequestEncodingRejectsOversizedRequestsBeforeWrite` |
| 8.7 Error classification, quarantine, no auto-retry | `BridgeRecoveryTests.testContradictoryNominalSuccessEnvelopeQuarantinesTransportAtomically`, `testAuthorizationDenialKeepsSynchronizedTransportHealthyAndReusable`, `testPostWriteChildExitReturnsUncertainErrorWithZeroAutoRetry` |
| 8.8 Six trusted Personal Local startup fields | `BridgeEnvelopeTests.testPersonalLocalLibraryStartupConfigRequiresAllSixFieldsAndFailsClosed` |
| 8.9 `PersonalLocalDiscoveryClient` adapter compatibility | `BridgeRecoveryTests.testPersonalLocalBridgeAdapterIntegratesWithPersonalLocalDiscoveryModel` |
| 8.10 Exact signed PTS & legacy vs aggregate playback | `BridgeEnvelopeTests.testSharedWireContractFixturesMatchSwiftCodecAnd24Operations`, `BridgeRecoveryTests.testLegacyOccurrenceOnlyAndAggregateExactPairPlaybackAreDistinct` |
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
