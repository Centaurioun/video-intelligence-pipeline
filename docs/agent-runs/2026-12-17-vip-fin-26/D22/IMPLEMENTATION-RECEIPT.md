# VIP-FIN-26 D22 implementation receipt

- **State:** `COMPONENT_VERIFIED` under delegated VIP-RUL-214/RUL-216 acceptance; see [ACCEPTANCE.md](ACCEPTANCE.md).
- **Candidate:** `7e3d59fd001966842cc12d5ada2afc0a391c0235` (tree `9cf5efcb0ab6bfcc12112a317564c0f1988e9adc`), signed successor to `41673dd1f1f86a70c1c82ecf343aadfc952d6058`.
- **Authority:** VIP-RUL-214/RUL-216; coordinator accepted the sole-writer transfer in the existing isolated D22 worktree. No protected EG2 runtime, real media, provider/model, production, Gate, or canonical-main work was performed.
- **Base:** D22 handoff commit `d42d9548041c002fe5611e25b08ec6fd0727d410`; D21 accepted implementation `874a5b815ca75a14bc853cc3787f4cffdaf37bbf`; D21 contract/acceptance `bd08fb060c6b69bfb5c55868665fd51f334a0f19`.

## Delivered

- Added the typed `collection_seek_request` Bridge operation to the macOS client contract and wrapper.
- Added reachable saved POINT and WINDOW resolution buttons with accessibility identifiers. The client validates the returned occurrence, source revision/digest, stream, PTS, rational timebase, and WINDOW end-exclusive PTS against saved evidence. It surfaces typed timing only; it does not expose a source locator or start playback.
- Clears displayed seek status when startup context changes and discards a delayed response whose context or collection ownership is stale.
- Added generated coverage for POINT/WINDOW timing, exact action arguments, unavailable fail-closed behavior, stale context, and D13 post-removal refresh of POINT and retained WINDOW evidence.
- Diagnosed the prior WINDOW fixture failure: both synthetic saved-window fixtures used an incorrect SHA-256 for original query `q`, while the saved-reference decoder correctly checks query provenance. The correct digest is `8e35c2cd3bf6641bdb0e2050b76932cbb2e6034a0ddacc1d9bea82a6ba57f7cf`. Correcting the fixture restored its declared provenance; no timing or product behavior was weakened.

## Verification

- Original focused saved-seek/D13 suite: 5 passed, 0 failed.
- Final broad generated macOS suite: 325 tests executed, 7 skipped, 0 failures; Xcode reported `TEST SUCCEEDED` on 2026-12-17. This is local synthetic development evidence only.
- Earlier D22 receipt-level broad run was 319 passed/7 skipped; the final run above includes the transferred additions and context-clear behavior.
- The test-only RUL-216 successor passed the affected verification command: all `BridgeEnvelopeTests` plus the six named saved-seek/stale-context/D13 `MediaWorkspaceIntegrationTests` cases; 141 executed, 0 skipped, 0 failures. Xcode reported `TEST SUCCEEDED`.
- Independent exact-successor review verified the signed commit, its exact HEAD/tree, the two-path test/documentation-only delta, unchanged production source blobs, and independently reproduced the 141 selected tests with identical results.
- `git diff --check`, staged secret-pattern scan, signed commit verification and fast-forward publication checks passed for both candidate commits. The workspace verifier reported two contextual failures: the assigned execution checkout is not on `main`, and absent external reference sources prevent reference-pack integrity verification. Secret scan had no matches in the D22 staged files; source-authorization enforcement reports `DISABLED_BY_OWNER`.
- Xcode emitted environment warnings about the installed CoreSimulator version and unavailable simulator support; the `platform=macOS` tests nevertheless completed successfully. Some macOS services also logged sandbox communication warnings during tests.

## RUL-216 post-save refresh evidence repair

- Independent review of predecessor `41673dd1f1f86a70c1c82ecf343aadfc952d6058` found that the existing save test asserted only the `collection_add_candidate` → `collection_detail` → `collection_list_references` request order. It did not prove the model adopted distinguishable refreshed state.
- Under VIP-RUL-216, the test now returns one POINT in the immediate save response, then a distinguishable refreshed collection title, the saved POINT plus another existing POINT, and an existing WINDOW reference. Assertions verify that the model adopts the refreshed title and both refreshed evidence sets. Production source files remain unchanged.
- The affected verification command selected all `BridgeEnvelopeTests` plus the six saved-seek/stale-context/D13 `MediaWorkspaceIntegrationTests` cases. Result: 141 tests executed, 0 skipped, 0 failures; `TEST SUCCEEDED` on 2026-12-17.
- The earlier coordinator and independent broad runs apply to this test-only successor because no production Swift or Bridge source changed. A third broad run was not required under RUL-216.

## Limits and next gate

- No real-source resolution, actual seek/playback, production Bridge behavior, or operational qualification was performed or established. “Resolved” UI text refers only to the generated authorization response at resolution time; any future playback must independently revalidate authorization.
- D22 component evidence is generated and model-free only. Real-media behavior, actual seek/playback, production availability, operational qualification and Gate promotion remain unestablished. No canonical-main integration is authorized.
