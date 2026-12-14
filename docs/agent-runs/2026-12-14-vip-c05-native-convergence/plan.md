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
- Worker BridgeEnvelope command used a mismatched `--skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` selector; result **79 passed, 0 failed**. That selector matched no current test name.
- Root follow-up: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter BridgeEnvelopeTests` — **79 passed, 0 failed**.
- Configuration-restart contract: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests --filter BridgeEnvelopeTests/testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange` — **1 passed, 0 failed** in Root follow-up verification. The test injects `ControlledBridgeChild`, an in-memory `BridgeChildController`, and does not launch Python or a fixture.
- Worker package command used the same mismatched `--skip` selector; result **178 passed, 0 failed, 7 skipped**. The configuration-restart test was included.
- Root follow-up: `xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests` — **178 passed, 0 failed, 7 skipped**. All seven skipped tests are physical process qualification tests requiring absent one-use fixture reservations. No application or Python process was launched by this task.
- Build: `xcrun swift build --package-path apps/macos/VIPDesktop --scratch-path /tmp/vip-ex099-c05-tests` — **PASS**.
- `git diff --check` passed. No runtime, GUI, model, provider, media, or archive qualification was performed.

## Review and publication

- Reviewed source/test commit: `682a7f33150a20c5b62827bbef0babbde7eb7c78`, tree `195e60818c2e3e713057fd3a369307055710f941`, exact base `a0a4d391a32307dfccc645b4543f6765e3713ffa`.
- Independent static review PASS: native thread `01a2751e-2fa7-7a61-b97d-b34a6f582be4`, GPT-6 Luna/medium. It did not run tests/build or observe UI, media, or playback.
- Draft PR #375 is open against `codex/vip-c03-c04-integration-20261214` at the exact accepted base. C05 remains pending Architect acceptance.
- Root follow-up clarified that the original `--skip BridgeEnvelopeTests/testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` selector matched no current test. The current method is `testPythonBridgeReusesChildForUnchangedConfigurationAndRestartsOnChange`, which uses the in-memory `ControlledBridgeChild`; the exact test was rerun (1 passed, 0 failed). Thus it was included in the reported 79/178 passes, not excluded. The seven skips remain separate one-use-reservation guarded physical process tests.

## EX-102 correction result

- Added tests first and observed behavioral RED on the current candidate: **5 tests, 16 assertion failures** for missing query echo, Workspace mode-transition invalidation, and same-presentation-ID hit forgery. Original EX-099 `BEHAVIORAL_RED_NOT_OBSERVED` remains the historical status; this is a separate later regression-efficacy result.
- Actual contract trace confirmed Python `src/vip_fvs/bridge.py::_search_personal_local_library` omits `query`, while returning query ID and snapshot/query/compatibility digests. C03 typed decoding already treats the echo as optional and rejects a mismatched present echo.
- Applied F01–F03 minimal corrections in the mounted Discover model. Focused regressions: **5 passed, 0 failed**. Full Swift package suite: **183 passed, 0 failed, 7 guarded physical-process skips**. Swift build passed.
- Workspace verifier passed in feature-worktree mode with one external reference-map integrity check `SKIPPED / NOT_OBSERVED`; its development source authorization control reports `DISABLED_BY_OWNER`. Tracked-file secret scan was clean; changed-file high-confidence scan to be recorded at final handoff.
