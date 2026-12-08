# VIP Desktop VIDEO_WINDOW Playback Closure Plan

> **For agentic workers:** Use superpowers:executing-plans only after separate implementation and native-execution releases. This plan does not authorize either.

**Goal:** Let users inspect and play/seek original sources from VIDEO_WINDOW search results when source identity continuity and timing are verified.

**Architecture:** Reuse the existing shared retrieval detail panel, Bridge result contracts and AVKit player. Enable only justified VIDEO_WINDOW inspection/playback actions. Never equate admission-time verification with continuous byte identity; exact source seek requires a verified stream/PTS/timebase mapping. If either proof is unavailable, keep a safe unavailable state.

**Tech Stack:** SwiftUI, AVKit, existing Bridge JSON contracts and synthetic XCTest/Python integration fixtures.

**Spec:** R164 completion decision at canonical main `988d89d8ba31d5cc87e393b1a13d04699c51bc81`; approved product outcome in `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md`; source contract anchor `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`.

## Global Constraints

- VIDEO_WINDOW detail currently disables playback, preview, similarity and collection actions.
- Source media are immutable; locators alone do not prove current bytes match indexed identity.
- Seek claims must use native integer PTS and rational timebase for the verified stream; nominal-FPS arithmetic is prohibited.
- Keep similarity, collections and unrelated disabled actions out of this scope.
- W06 safe native path is a hard prerequisite; no GUI launch/media access until separate release.

## Review Focus

- Source changes after admission: refuse playback or revalidate digest/identity at the playback boundary.
- Same path now refers to a different occurrence or revision: refuse cross-occurrence playback.
- VFR, non-zero start or multiple streams: seek by verified stream/PTS/timebase or report exact seek unavailable.
- Missing/invalid binding: keep actions disabled; do not infer from a candidate reference.
- Playback UI text overstates evidence: expose verified state and limitations in clear copy.

---

### Task 1: Add Bridge contract tests for verified source playback

**Files:**
- Modify only if needed: `src/vip_fvs/bridge.py`
- Test: `tests/vip_fvs/integration/test_video_reference_bridge.py`
- Test/reference: `tests/vip_fvs/integration/test_video_reference_compatibility.py`

**Interfaces:** Consume existing candidate reference and VIDEO_WINDOW identity fields. Produce explicit result states separating admission verification, playback-time byte identity, source occurrence, stream and timing map.

- [ ] Add tests for exact same occurrence/revision/digest permitted, changed digest refused, stale or missing history `NOT_OBSERVED`, duplicate identity `AMBIGUOUS`, and serialization failure refusal.
- [ ] Assert source locator alone and session history alone never authorize disclosure or playback.
- [ ] Preserve current route envelopes and unrelated POINT behavior.
- [ ] Run `pytest -q tests/vip_fvs/integration/test_video_reference_bridge.py tests/vip_fvs/integration/test_video_reference_compatibility.py`.

### Task 2: Add a verified native PTS seek contract

**Files:**
- Modify only if required: `src/vip_fvs/bridge.py` and its existing video playback contract owner
- Test: `tests/vip_fvs/integration/test_video_reference_compatibility.py`
- Test: exact owning parser/contract tests discovered before execution

**Interfaces:** Input includes verified source identity, occurrence, stream index, integer PTS and rational timebase. Output exposes exact seek eligibility with the same identity and timing binding or typed unavailable reason.

- [ ] Add VFR/non-zero-start/multi-stream synthetic cases proving exact seek uses the correct stream and PTS/timebase.
- [ ] Assert nominal-frame-rate-derived positions are never accepted as exact source coordinates.
- [ ] Assert an unverified mapping leaves playback available only as untimed inspection if existing policy allows, with explicit UI status.
- [ ] Run the exact owning contract and integration tests; no real media required.

### Task 3: Enable only the required desktop action

**Files:**
- Modify: `apps/macos/VIPDesktop/Sources/SharedRetrievalViews.swift`
- Modify: `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`
- Modify: `apps/macos/VIPDesktop/Tests/VIPDesktopTests/SharedRetrievalTests.swift`
- Test target: `apps/macos/VIPDesktop/Package.swift` target `VIPDesktopTests`

**Interfaces:** Consume typed Bridge eligibility/identity/timing states. Produce accessible VIDEO_WINDOW inspection and original-source playback/seek controls, disabled when proof is absent.

- [ ] Add `testVideoWindowPlaybackActionsRequireVerifiedIdentityAndTiming` to `SharedRetrievalTests.swift`; assert verified identity+PTS binding enables exact seek, verified identity without PTS mapping permits only untimed inspection, identity mismatch and unavailable source disable playback, and similarity/collection remain disabled.
- [ ] Keep similarity and collection actions disabled.
- [ ] Update user-visible status so admission verification is not described as continuous byte verification and exact seek is claimed only under verified PTS mapping.
- [ ] Run `cd apps/macos/VIPDesktop && swift test --filter SharedRetrievalTests.testVideoWindowPlaybackActionsRequireVerifiedIdentityAndTiming` after a separate safe GUI lane is released; do not launch against host defaults.

**Dependencies:** B2 W06 diagnosis plus later separate implementation/native-execution releases. Uses synthetic fixtures only until separately authorized.

**Acceptance:** required VIDEO_WINDOW inspection/playback works only with verified current identity; exact seek maps to correct stream/native PTS/timebase; all mismatches fail closed; unrelated actions remain deferred; native test evidence uses isolated roots.

**Stop condition:** identity continuity or PTS mapping cannot be proven safely. Keep unavailable controls and report the unresolved prerequisite.
