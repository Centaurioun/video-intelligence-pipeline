# UNI-H3-C05 Implementation Plan

Run: `VIP-EX-099`
Base: `a0a4d391a32307dfccc645b4543f6765e3713ffa` (`4eebde26b80642708b6a20c5e3de86b4ad28d4e9`)
Branch: `codex/vip-c05-native-discovery-convergence-20261214`

## Scope

Integrate the accepted Personal Local typed search into the N4 Discover workspace. Preserve N4 navigation, adaptive layout, focus, inspector, all existing modes, and standalone Personal Local contracts. Keep search/result state, bridge operations, and original playback in the shared `DiscoveryModel` and its one `PythonBridge` / `AVPlayer` owner. Do not alter Python or other source paths.

## TDD order

1. Add model-level acceptance tests for Personal Local search through the shared Discover owner, stale completion rejection after mode/context changes, and source playback through the shared player owner using the exact occurrence/revision pair.
2. Run the focused tests before implementation. The first compile failed because the proposed Discover mode/state APIs did not exist; this is a compile-level RED, not a behavioral runtime RED.
3. Add Personal Local Discover mode and state transitions to `VIPDesktopApp.swift`; use the existing typed client and shared bridge/player.
4. Adapt `PersonalLocalDiscoveryViews.swift` with passive hit/row/detail presentations used inside existing `WorkspaceItems` and inspector composition. Keep the standalone view/model behavior and tests intact.
5. Run focused and package Swift tests, inspect only the authorized path delta, and record results and limitations in the C05 receipt.

## Acceptance invariants

- Personal Local is a mode inside `.search` / Discover; all five existing top-level routes remain.
- Existing Dense, Hybrid, and Video modes retain their current controls and results.
- One `DiscoveryModel`, `PythonBridge`, and shared `AVPlayer` owns accepted query, result, source-resolution, and playback state.
- Only current request/context results are shown; unsupported/mismatched states fail closed.
- Exact PTS integers, rational timebase, source revision, and evidence fields are preserved.
- No app launch, Python fixture execution, model/provider activity, media access, or protected archive access.

## Implementation state

- Added `DiscoverSearchMode` inside the existing `.search` route; the N4 layout, focus controls, inspector, and five top-level sections remain in place.
- `DiscoveryModel` now owns Personal Local query text, result list, accepted backend identity fields, selection, stale-result fences, and the shared-player playback intent. Query/mode/context changes invalidate visible identity while `isWorking` remains occupied until the outstanding typed client call returns.
- Playback is rejected unless `binding_eligible` and a unique occurrence/revision pair are present. Accepted requests forward that exact pair and use the existing shared `AVPlayer` slot. The hit remains selectable as evidence when it is not playback eligible.
- Added passive card/row and detail presentations in the existing adaptive Discover split. The previous standalone Personal Local view/model remain available for their existing tests but are no longer instantiated by `DiscoveryView`.
- Tests added in `PersonalLocalDiscoveryTests.swift` cover query/snapshot identity retention, stale success and failure, A→B→A invalidation, admission while a request is suspended, partial capability, exact source identity dispatch, shared-player ownership, and ineligible/ambiguous evidence display.

## Verification

- First pre-implementation attempt: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter PersonalLocalDiscoveryTests`; compile failed on the not-yet-added `DiscoveryModel` Personal Local APIs.
- Focused: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter 'PersonalLocalDiscoveryTests|WorkspacePresentationTests'` — **45 passed, 0 failed**.
- Bridge contracts: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter BridgeEnvelopeTests --skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` — **79 passed, 0 failed**.
- Package suite: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` — **178 passed, 0 failed, 7 skipped**. All seven skipped tests are physical process qualification tests requiring absent one-use fixture reservations. The named existing actual-process restart test was explicitly excluded. No application or Python process was launched by this task.
- Build: `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests` — **PASS**.
- `git diff --check` passed. No runtime, GUI, model, provider, media, or archive qualification was performed.
