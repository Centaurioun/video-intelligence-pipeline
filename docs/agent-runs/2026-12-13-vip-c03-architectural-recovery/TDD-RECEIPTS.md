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
