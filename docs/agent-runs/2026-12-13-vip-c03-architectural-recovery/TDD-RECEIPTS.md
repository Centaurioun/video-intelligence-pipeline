# VIP-C03 TDD Receipts

## Initial chronological RED

- Task start: rejected candidate `5efbfefa460e84cdaa80e9ec0e2d00d416c348e2`.
- Test-only parent/base: `4474811d956457e553e180133b142d6fd6a5c8b4` (tree `cd45157d88ae8783d569fbdb1970e9512ed4e7b3`).
- Test-only commit: `bfdcbcc2bebc0c17d102867ee2aaff8ddace079b` (tree `88a3457021cf1316ca7cab84e793af3845be55e0`). Product source was unchanged before this test commit.
- Command: `xcrun swift test --package-path apps/macos/VIPDesktop --filter 'BridgeEnvelopeTests/(testLegacyOccurrenceOnlyPlaybackSucceedsWithoutQuarantiningChild|testContradictoryNominalSuccessEnvelopeIsRejectedBeforeReturningLegacyResponse)'`
- Result: exit 1; 2 tests executed, 2 assertion failures. The occurrence-only playback case failed with `invalidPayload`; the contradictory nominal success case failed because the response was returned rather than rejected as corrupt. Both failures match their intended behavioral assertions.
- Toolchain: Xcode-selected `xcrun swift` 6.4.2. The unqualified `swift` resolves to Swiftly 6.3.3 and failed during build setup (`-target-arch-variant` unsupported / `CryptoKit` unavailable); that setup failure is not counted as RED. No product code was changed to address the toolchain mismatch.
- New test surface: `BridgeEnvelopeTests.swift` and the three shared JSONL fixtures in `tests/contracts/bridge_wire/`.

The generated Swift `.build` directory is local build output and is not part of the candidate change.

## Blank-record framing RED

- Test-only commit: `63080c3f8ea63633cd9cce868f1dcece79477e0e`, parent `7a21ea0c`.
- Command: `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testPythonBridgeRejectsBlankNDJSONRecordInsteadOfSkippingIt`
- Result: exit 1; one test executed. It demonstrated the blank LF record was skipped and the following response accepted, with no child interruption. Product framing code had not yet changed for this case.
- Corrective change: `readResponse` now rejects an empty LF-delimited record as `invalidEnvelope`. The same focused command passed after the change (1 test, 0 failures).

## Coalesced trailing-record RED

- Test-only commit: `d2f6811b6f14276d485d9372372b1cfd0b1db73d`.
- Command: `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testPythonBridgeRejectsAlreadyObservedTrailingRecordBytes`
- Result: exit 1; one test executed. The first valid response was accepted although bytes for a second unsolicited frame were already in the same read buffer. No child interruption occurred.
- Corrective change: the lifecycle-owned response buffer now rejects any trailing bytes already observed after the first LF record. Four focused legacy/envelope/framing tests passed afterward.

## Empty-result outcome RED

- Test-only commit: `b734079bffb4680f7838fce5ae88f3f0446ce730`.
- Command: `xcrun swift test --package-path apps/macos/VIPDesktop --filter SharedRetrievalTests/testNoMatchAndHybridAbstainRemainCompletedEmptyOutcomes`
- Result: exit 1; one test executed with four assertion failures. Both outer `NO_MATCH` responses were presented as errors; the hybrid `ABSTAIN` response lost lexical and terminology metadata and did not produce an empty completed result.
- Corrective change: the presentation layer now accepts outer `NO_MATCH` only when the inner operation status is `NO_MATCH` or `ABSTAIN`, and applies the normal successful-empty presentation path. The focused test passed (1 test, 0 failures), retaining hybrid lexical and terminology fields.

## Lifecycle authority consolidation

- Extracted lifecycle state into `BridgeLifecycleCoordinator` in `BridgeLifecycle.swift` and moved child generation, response buffering, request ID sequence and existing transition/exchange ownership behind its `NSCondition`. The bridge no longer has a second state lock for those values. Buffer methods release the lifecycle lock before controller I/O; cleanup is fenced by the exact active generation.
- `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests` passed after the extraction (53 tests, 0 failures). Full package results are recorded in the verification receipt.

## Request-contract preflight RED

- Test-only commit: `555c0b59` (signed).
- Command: `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testBridgeRequestPreflightRejectsUnknownOperationsAndMissingRequiredArguments`
- Result: exit 1; one test executed with three assertions showing unknown operation and missing required `query` were written to the child.
- Corrective change: added `BridgeOperation` cases for the Python bridge operation registry and a `BridgeRequestContract` preflight for allowed/required keys, JSON representation and string/integer fields before encoding/writing. The focused test passed (1 test, 0 failures).

## Aggregate verification after lifecycle and contract changes

- `xcrun swift test --package-path apps/macos/VIPDesktop --skip testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`: 113 tests passed, 0 failures. This excludes the one actual-process case, run separately under the task's child-process budget.
- `PYTHONPATH=src:experiments /tmp/vip-c03-test-venv/bin/pytest -q tests/vip_fvs/unit/test_bridge.py tests/vip_fvs/unit/test_bridge_personal_local_search.py tests/vip_fvs/unit/test_bridge_wire_contract_fixtures.py`: 28 passed.
- The Python test environment is task-local at `/tmp/vip-c03-test-venv`. It used Python 3.14 and public package retrieval for `pytest==8.3.3`, `Pillow==13.0.0`, and `numpy==2.5.5`; this did not modify the shared environment. Initial collection failures for missing `Pillow` and `numpy` were environment setup failures, not behavioral RED.
- `xcrun swift test --package-path apps/macos/VIPDesktop --skip testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange`: 114 tests passed, 0 failures after moving all 18 app/discovery blocking bridge call paths through the continuation-based per-bridge serial I/O worker.
- Bounded actual-process qualification used two invocations total, four `/usr/bin/python3` child launches total, through the existing standard-library echo fixture. Both invocations passed. No descendants, network, archives, credentials or models were used. This exhausts the task's two-invocation actual-process allowance.
- All 18 app and discovery `Task.detached` bridge paths now await `performOnIOWorker`, which uses a per-bridge serial DispatchQueue and checked continuations; synchronous helper APIs remain available for tests and non-UI callers. Full synthetic Swift tests passed after this routing change.

## Post-write uncertainty RED

- Test-only commit: `00efc28663640bf94efdb037a2f737c87b3b6cd2`.
- Command: `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testPostWriteEOFQuarantinesExactGenerationAndPreventsAnotherWrite`
- Result: exit 1; one deterministic injected-child test executed with three assertion failures. The fake accepted the first request then returned `processExited`; the bridge did not throw, did not interrupt the uncertain child and wrote a second request to the same generation.

## Reviewer-driven correction generation 1

- Aggregate-buffer test-only commit: `c1db090f` (signed). Focused RED: `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testPythonBridgeBoundsAggregateCoalescedResponseBuffer`; the candidate returned `invalidEnvelope` instead of enforcing the aggregate byte bound. The lifecycle now rejects aggregate buffered data above 65,536 bytes before retaining/processing it; exact-line, aggregate-limit and trailing-byte focused cases pass.
- Common-envelope test-only commit: `7bad2b8f` (signed). Focused RED: `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeEnvelopeTests/testCommonResponseContractRejectsMissingAndContradictorySuccessResults`; missing result and outer-OK/inner-ERROR were accepted. `BridgeResponseContract` now requires an object result for normal success, validates outer/inner status mappings, and preserves outer-coded transport errors with absent/null result.
- Post-write uncertainty: the common classifier now treats EOF, not-running state and non-`BridgeError` I/O failures as terminal for the exact generation. It preserves local preflight errors, synchronized backend transport/operation responses and stale presentation results as non-quarantining outcomes. The injected partial-write/EOF regression and adjacent denial/preflight tests pass (3 tests, 0 failures).

## Generation-bound request identity

- Test-only commit: `699bae4f` (signed), `BridgeRecoveryTests/testRequestIDsAreUnpredictableLengthBoundedAndGenerationBound`.
- The initial implementation used a predictable monotonic identifier; its failure was established by the test assertion during the focused test run. The identifier generator now includes the child generation and a random UUID component, totaling at most 63 ASCII bytes under the Python `[A-Za-z0-9_-]` / 64-character request-ID contract.
- `xcrun swift test --package-path apps/macos/VIPDesktop --filter BridgeRecoveryTests`: 5 tests passed, 0 failures after the fix.
- The controlled child fixture substitutes placeholder response IDs with the live request ID while preserving exact LF-inclusive frame size, keeping the wire-boundary regression meaningful with longer generated IDs.
