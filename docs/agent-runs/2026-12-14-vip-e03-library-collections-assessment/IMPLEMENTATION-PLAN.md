# VIP-EX-111 — E03 bounded implementation plan

**Base:** `4584d1900abd6cbc773adf8eddf872d070e44725` / `0f3a59ae1938783e556a57c1a39c06b9053c50ff`

1. Capture behavioral RED for F01 through `PythonBridge`'s shared exchange validator and the mounted `DiscoveryModel.loadCollections()` using `ControlledBridgeChild`; cover production-shaped populated list, empty list and malformed entries.
2. Capture behavioral RED for F02 through `LibraryPagePresentation`: accepted recognized scope, missing legacy metadata disclosure, contradictory total/count rejection retaining the prior page/scope, and context invalidation.
3. Make the smallest production changes in `BridgeContracts.swift`, `VIPDesktopApp.swift`, `LibraryPageState.swift` and `LibraryWorkspaceViews.swift` only. Preserve existing assertions and no backend changes.
4. Run only focused model-free Swift tests covering those paths and compile the package. Record actual chronology and outputs in the final receipt.
5. Obtain independent review of the exact candidate and both writer-to-native-consumer traces, then sign/publish the bounded successor on the E03 branch.

No process, app, media, model, provider or archive operations are in scope. D01 remains on frozen C05; only E03 collection-contract and Library-scope presentation coverage is potentially affected.
