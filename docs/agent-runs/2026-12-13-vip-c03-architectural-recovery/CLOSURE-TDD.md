# Closure TDD and Change Receipts

Candidate base: `df0c5ce906b107e3419a2f65b4b8f7f5e6270f84` / tree `f3c87c2bb61c6653399572c7d8f48c0b63b9cce2`.

## New chronological behavioral RED and GREEN

1. **A03 / AR-02, AR-03 inner status validation.** Added `BridgeEnvelopeTests/testCommonResponseContractRequiresStringInnerStatusForEveryOutcome`. On unchanged source, `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testCommonResponseContractRequiresStringInnerStatusForEveryOutcome` exited 1: two assertions failed because missing and numeric inner status were accepted. This was behavioral RED, not a collection/build failure. `BridgeResponseContract` now rejects a missing/non-string inner status and rejects top-level coded errors carrying object results. Focused reruns: the new test, `testCommonResponseContractRejectsMissingAndContradictorySuccessResults`, and `testPlaybackTransportFailureDoesNotRequireNestedResult` each passed.
2. **A01 / AR-01 stale exit fencing.** Added `BridgeRecoveryTests/testStaleChildExitCannotReconcileReplacementGeneration`. First run before adding the stronger assertion was non-probative and passed. With replacement admission asserted, unchanged lifecycle source exited 1 because a generationless exit reconciliation closed replacement admission. `reconcileChildExit(generation:)` now checks and consumes only the matching generation; callers use that fenced operation. `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeRecoveryTests` passed all six tests after the fix.
3. **A06 / AR-03 pre-retention bound.** Added `BridgeRecoveryTests/testOversizedChunkIsRejectedBeforeItChangesBufferedBytes`. On unchanged source, the oversized append was rejected only after mutation, and the existing valid line could no longer be read (one assertion failure). The append path now checks aggregate size before retaining bytes. The focused test and `BridgeEnvelopeTests/testPythonBridgeBoundsAggregateCoalescedResponseBuffer` passed.

## Test seam and deterministic assertion corrections

- Replaced the fake transport's lossy UTF-8 decode, global `vip-0`…`vip-99` rewriting, and padding normalization with an explicit `__VIP_REQUEST_ID__` marker, byte-level replacement, and ASCII-space boundary adjustment. Wrong IDs and arbitrary byte sequences are no longer rewritten.
- Replaced the random-ID `hasSuffix("1")` assertion with the contract regex `^vip-[0-9a-f]{32}-[0-9a-f]{26}$`, retained the ≤64-byte and generation-binding assertions.
- The legacy playback response fixture now uses the explicit request-ID marker consumed by the injected Swift fake. It remains a syntactically valid request-ID token; Python fixture consumer coverage is recorded in verification.

## Closure-introduced full-suite regression and repair

The first complete synthetic suite after these closure edits failed in three tests (seven assertions). This is attributed to this closure's edits, not to the base candidate:

- `BridgeEnvelopeTests/testBridgeWireLimitCountsTerminatingNewline`: the fake frame used an empty object result, so the new required inner-status rule returned `invalidPayload` at the valid boundary; the next boundary assertion then saw `notRunning` after quarantine instead of `responseTooLarge`.
- `BridgeEnvelopeTests/testMismatchedEnvelopeQuarantinesItsGenerationAndTypedDenialDoesNot`: the coded denial still used literal `vip-2`, which the corrected fake appropriately no longer rewrote; the bridge rejected its ID and quarantined the child. Follow-on assertions observed `notRunning` and interruption count 2 instead of 1.
- `BridgeEnvelopeTests/testPythonBridgeAcceptsExactResponseLineLimit`: the default fake result was `{}`, which the new common contract correctly rejected as `invalidPayload` and quarantined (interruption count 1 instead of 0).

Corrections: valid fake success frames now carry `{"status":"OK"}`, the exact-wire test's payload is contract-valid, and the denial frame uses the explicit request-ID marker. The subsequent full synthetic Swift suite passed 125 tests. After the later lifecycle and shared-fixture additions, the fresh complete synthetic suite passed 127 tests.

## Historical evidence preserved

- Architect A08 and the historical `699bae4f…` RED claim remain `NOT_ESTABLISHED`: the old test references APIs only present in later commit `df0c5ce…`. No historical receipt or memo was rewritten.
- Prior two C03 remediation generations remain exhausted. This packet authorizes one closure candidate; it does not create a third remediation generation or refresh actual-process budget.
- Prior raw failing output hashes were not preserved by historical receipts. This closure records observed outcomes but does not claim those prior raw logs were reconstructed.
