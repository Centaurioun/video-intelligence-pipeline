# VIP-FIN-26 D22 delegated acceptance

- **Disposition:** D22 `COMPONENT_VERIFIED`; VD22 `SATISFIED` under VIP-RUL-214/RUL-215/RUL-216 delegated acceptance.
- **Accepted implementation candidate:** `7e3d59fd001966842cc12d5ada2afc0a391c0235` (tree `9cf5efcb0ab6bfcc12112a317564c0f1988e9adc`), signed; predecessor `41673dd1f1f86a70c1c82ecf343aadfc952d6058`.
- **Execution branch:** `codex/vipfin26-d22-20261217`.
- **Inputs:** A21 implementation `92782d8d1d4ca57a4aedb106da282d59c8c54a44`, acceptance `0746f00887bace676626c219fad8a5f1c4693253`; D21 implementation `874a5b815ca75a14bc853cc3787f4cffdaf37bbf`, tree `84c928121ec87a8926bf221e1c4111c584f22a54`; D21 acceptance and corrected consumer contract `bd08fb060c6b69bfb5c55868665fd51f334a0f19`, contract 1.1.0, Bridge protocol 1.
- **Independent reviewer:** native Codex thread `01a28533-60ab-75e2-acda-15a825f9c15d`; exact successor worktree `/Users/yusuf/.codex/worktrees/9529/video-intelligence-pipeline`, detached clean at the accepted candidate. Signature and tree were checked; production source diff from the predecessor was empty.

## Acceptance evidence

- **Generated broad macOS regression:** coordinator and independent reviewer both ran the command below from `apps/macos/VIPDesktop` on predecessor `41673dd1f1f86a70c1c82ecf343aadfc952d6058`: 325 executed, 7 skipped, 0 failures; `TEST SUCCEEDED`. Coordinator used `.xcode-derived`; reviewer used `/tmp/vip-d22-review-derived`.

  ```sh
  xcodebuild -scheme VIPDesktop -destination 'platform=macOS' -derivedDataPath .xcode-derived test
  ```
- **Skip disposition:** seven skips are physical-fixture process qualification cases in `BridgeProcessQualificationTests.swift`, gated by one-use fixture reservations or a fixture lease. They are not D22 generated saved-seek, context, save, or refresh acceptance tests. No D22 acceptance criterion is counted from a skipped test.
- **RUL-216 save refresh correction:** independent review found the predecessor save test asserted refresh request order but not application of refreshed state. Successor `7e3d59f` changes only `BridgeEnvelopeTests.swift` and this receipt/acceptance documentation; production sources are byte-identical to the predecessor. The strengthened `testSaveCurrentCandidateAllowsOnlyExplicitLegacyPointProvenance` distinguishes the immediate save response from the following collection detail and references responses, then asserts adoption of the changed collection title, saved and preexisting POINTs, and existing WINDOW evidence.
- **Independent successor reproduction:** all `BridgeEnvelopeTests` plus six named saved-seek/stale-context/D13 `MediaWorkspaceIntegrationTests` cases: 141 executed, 0 skipped, 0 failures; `TEST SUCCEEDED`. Command run from `apps/macos/VIPDesktop`:

  ```sh
  xcodebuild -scheme VIPDesktop -destination 'platform=macOS' -derivedDataPath .xcode-derived \
    -only-testing:VIPDesktopTests/BridgeEnvelopeTests \
    -only-testing:VIPDesktopTests/MediaWorkspaceIntegrationTests/testSavedSeekResponsesPreservePointAndWindowTimingAndRefuseUnavailable \
    -only-testing:VIPDesktopTests/MediaWorkspaceIntegrationTests/testSavedPointSeekButtonActionSendsExactIDsAndPublishesResolution \
    -only-testing:VIPDesktopTests/MediaWorkspaceIntegrationTests/testSavedWindowSeekActionDisplaysExactHalfOpenTiming \
    -only-testing:VIPDesktopTests/MediaWorkspaceIntegrationTests/testSavedSeekUnavailableResponseFailsClosed \
    -only-testing:VIPDesktopTests/MediaWorkspaceIntegrationTests/testSavedSeekResponseIsDiscardedWhenStartupContextChanges \
    -only-testing:VIPDesktopTests/MediaWorkspaceIntegrationTests/testRemovingPointRefreshesSavedPointAndWindowEvidence \
    test
  ```
- **POINT/WINDOW resolution:** `testSavedPointSeekButtonActionSendsExactIDsAndPublishesResolution` and `testSavedWindowSeekActionDisplaysExactHalfOpenTiming` exercise the reachable button actions and exact selection IDs. WINDOW retains `start_pts..<end_pts_exclusive` and rational timebase. UI accessibility identifiers are selection-specific.
- **Fail-closed and stale response:** `testSavedSeekUnavailableResponseFailsClosed` and `testSavedSeekResponseIsDiscardedWhenStartupContextChanges` establish refusal without selecting a source and rejection of a delayed response after context switch. Source guards also check operation/context/settings ownership and selected evidence membership.
- **D13 refresh:** post-save refreshed title/POINT/WINDOW state is asserted by the strengthened Bridge test. `testRemovingPointRefreshesSavedPointAndWindowEvidence` asserts post-removal POINT and retained WINDOW evidence refresh. Bridge envelope cases cover WINDOW removal refresh failure and stale-context protection.
- **No playback/locator exposure:** exact response tests and handlers validate the saved identity and timing, require resolution authorization state, reject a non-null locator, and only display timing with an explicit statement that playback has not started. No playback is initiated.
- **Integrity:** both implementation commits have valid signatures; exact candidate worktrees passed `git diff --check`. Staged candidate files had no secret-pattern matches. The two workspace verifier failures are recorded as checkout context: assigned branch is not `main`; absent external reference sources mean their integrity is `NOT_OBSERVED`. No external repositories were fetched. Development source-authorization enforcement reported `DISABLED_BY_OWNER`.

## Evidence boundary and downstream state

This is generated, model-free component evidence. It does not establish real-media behavior, actual seek or playback, production availability, operational qualification, protected EG2 runtime qualification, or Gate promotion. Existing B12/F11 holds remain unchanged. D23 remains gated by F12/native qualification; F23 retains its other frozen dependencies, so neither is released by this acceptance alone. No canonical-main integration is claimed or authorized.
