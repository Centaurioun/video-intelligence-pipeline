# M4 Native macOS Client & W06 Isolation Completion Evidence (`VIP-ANTIGRAVITY-PRODUCT-COMPLETION-03`)

**Milestone:** `M4` (`m4-macos`) — W06 Host Isolation, Release Workspace Mode, `build_app.sh` Scratch Support, and `R11-B` Swift Priority Fixes  
**Worktree:** `/Users/yusuf/.gemini/antigravity/worktrees/video-intelligence-pipeline/antigravity_vip_completion_03`  
**Branch:** `antigravity/vip-teamwork-completion-03` (branched from `61c4593377614018dbfa9a78562aff350d402460`)  
**Toolchain:** `Xcode 27.3` (`27C47`), `Apple Swift 6.4.4` (`xcrun swift`), macOS `27.0.1` (`26A434`, `arm64`)  
**Scope:** Local-only SwiftPM build/tests in `/private/tmp/vip_m4_swift_scratch` + ephemeral generated FFmpeg fixtures in `/private/tmp/vip_m4_fixtures`; zero writes to `apps/macos/VIPDesktop/.build/`, zero real media, zero host `~/VIP-Workspace` or `UserDefaults.standard` mutation.

---

## 1. Summary of M4 Changes Verified

### 1.1 W06 Host Isolation & Release Workspace Mode
- **`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`:**
  - Added `resolveWorkspacePreferenceDefaults(arguments:environment:)` supporting `--ephemeral-preferences`, `VIP_EPHEMERAL_PREFERENCES`, `--isolated-preferences-suite <name>`, and `VIP_ISOLATED_PREFERENCES_SUITE` with fail-safe fallback to `nil` (ephemeral in-memory) on empty/missing/forbidden (`NSGlobalDomain`, bundle ID, `org.centaurioun.vip.local-discovery`) suite names — preventing `UserDefaults.standard` (`cfprefsd`) mutations during isolated runs.
  - Added `VIPWorkspaceRoot` (`Info.plist`), `--workspace-root <abs-path>`, and `VIP_WORKSPACE` precedence in `makeBridgeLaunchConfiguration(...)` so Release and Debug builds launch `<workspace>/runtime/current/launchers/vip-runtime.sh desktop` cleanly without falling back to `~/VIP-Workspace`.
  - Removed implicit `#if DEBUG` `~/VIP-Workspace` fallback unless explicitly opted in via `--allow-host-workspace-fallback` or `VIP_ALLOW_HOST_WORKSPACE_FALLBACK=1`; fail-closed `BridgeError.invalidArguments` otherwise.
  - Added `--synthetic-recovery-config <abs-path>` parsing (rejecting relative/`..` traversal/duplicates) and forwarding to `vip-runtime.sh desktop`, gated behind `indexReconciliationAuthorizedAtStartup`.
- **`apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift`:**
  - Added `PersonalLibraryManagementView.shouldEagerlyLoadPersonalLibraries(...)` so `onAppear` skips eager `personal-desktop` `library_list` requests whenever `VIPDiscoveryWorkspace` is absent or `--development-runtime` / `--workspace-root` / `VIP_CP05_FIXTURE` is active.
- **`apps/macos/VIPDesktop/build_app.sh`:**
  - Added `--scratch-path <path>` (forwarded to `xcrun swift build --configuration release --scratch-path ...`) and `--workspace-root <path>` (mutually exclusive with `--workspace`; injects `:VIPWorkspaceRoot` into `Info.plist`) so Release app builds never write into `apps/macos/VIPDesktop/.build/`.

### 1.2 `R11-B` Swift Priority 1–5 Fixes + Live Hybrid Bridge Contract Fix
- **Priority 1 — 5-Class `AssertionEvidenceClass` Allowlist (`BridgeContracts.swift`, `SharedRetrievalViews.swift`, `PersonalLibraryManagement.swift`, `VIPDesktopApp.swift`):**
  - Enforces exact 5-class allowlist (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) on `BridgeCandidate`, `BridgeVideoHit`, `ManagedLibraryReply.Hit`, and collection save inputs; `NOT_OBSERVED` and unknown values fail closed at decode/validation time.
- **Priority 2 — Honest `PersonalLibraryManagementView.savePersonalHitToCollection(...)` Provenance (`PersonalLibraryManagement.swift`, `VIPDesktopApp.swift`):**
  - Propagates real `query`, 1-based `rank`, and validated `evidence_class` (instead of synthetic placeholders) and refreshes `savedWindowReferences` after save.
- **Priority 3 — `BridgeCandidate` Identity-Keyed Actions & `POINT` Playback Seek (`VIPDesktopApp.swift`):**
  - Supports `cached_preview_identity`, `source_identity_playback`, and `BridgeCandidate` native `AVPlayer` seek (`source_sample_pts`, `source_timebase_num/den`, `AVAssetTrack.segments`) for both hybrid hits (with or without `candidate_ref`) and dense `POINT` hits, failing closed on unmapped/out-of-range segments without playing at `t = 0`.
- **Priority 4 — Workspace Actions Without `pythonPath`/`projectRoot` (`VIPDesktopApp.swift`):**
  - Removed `developmentRuntimeOverride`-only guards blocking `select(_:)`, `similar(mode:)`, and `loadVideoHitPreview(...)` in `--workspace-root` / `VIP_WORKSPACE` mode.
- **Priority 5 — Test & Concurrency Hygiene (`W06IsolationAndWorkspaceTests.swift`, `BridgeEnvelopeTests.swift`, `MediaWorkspaceIntegrationTests.swift`, `ActualPilotRetrievalTests.swift`, `BridgeProcessQualificationTests.swift`, `SharedRetrievalTests.swift`):**
  - Added 8 initial tests + 2 TDD regression tests (`testBridgeResponseContractAcceptsCanonicalPythonResultOperationNames` and `testTemporalValidationAndNegativePTSPreservationAcrossBridgeDecoders`, 10 tests total) in `W06IsolationAndWorkspaceTests.swift` covering preference isolation, `VIP_WORKSPACE`/`--workspace-root` containment, `onAppear` gating, `--synthetic-recovery-config` forwarding, workspace interactions, provenance propagation + 5-class allowlist, hybrid identity playback/seek, dense `POINT` seek/fail-closed behavior, canonical Python `result.operation` acceptance, reduced-rational temporal validation, negative signed PTS preservation, and `saveToCollection` missing-`evidence_class` refusal.
  - **Live M5-surfaced fix (`BridgeContracts.swift`):** During live GUI `Hybrid` testing, `vip_fvs.bridge` returned `"operation": "query-point-hybrid"`, which `BridgeResponseContract.validate` previously rejected (`expectedOperation == operation.rawValue`) as `BridgeError.invalidPayload`. Added `BridgeOperation.expectedResultOperations` mapping canonical Python operation strings (`query-point-hybrid`, `query-video`, `search-by-image`, `personal-local-search`, `personal-local-library-search`, `similar-multi`, `query-multi`, `terminology-search`) while continuing to reject mismatched operations.
  - **Challenger Probe 1 Temporal & `evidence_class` Repair (`BridgeContracts.swift`, `SharedRetrievalViews.swift`, `VIPDesktopApp.swift`, `PersonalLibraryManagement.swift`):**
    - Added `TemporalContract.isValidReducedTimebase(_:_:)` (`num > 0 && den > 0 && gcd(num, den) == 1`) in `BridgeContracts.swift`.
    - Enforced `stream_index >= 0`, `end_pts_exclusive > start_pts` (preserving valid signed negative PTS values), and reduced positive rational timebases in `BridgeVideoHit.init(from:)` (`SharedRetrievalViews.swift`), `BridgeCandidate.init(from:)` & `hasVerifiedNativeSeekTiming` (`VIPDesktopApp.swift`), and `ManagedLibraryReply.Hit.init(from:)` (`PersonalLibraryManagement.swift`).
    - Removed the silent `hit.evidence_class ?? "MATCHED"` fallback in `PersonalLibraryManagementView.saveToCollection(_:)` via `validatePersonalHitSaveProvenance(query:hits:hit:)`, failing closed when `evidence_class` is absent or invalid while keeping `ManagedLibraryReply.Hit.evidence_class` optional for preview hits.
  - Zero `@Sendable` or Swift compiler warnings.

---

## 2. Verification Results

### 2.1 Default Full `swift test` Run (No Generated Temporal Env Overrides)
- **Initial M4 Baseline Command:**
  ```sh
  xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip_m4_swift_scratch
  ```
  **Outcome:** `418` tests executed, `11` skipped, `0` failures, `0` compiler warnings.
- **Post-`BridgeContracts` Fix Command:**
  ```sh
  xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip_m5_scratch/spm_final
  ```
  **Outcome:** `419` tests executed, `11` skipped, `0` failures, `0` compiler warnings.
- **Final Post-Challenger Probe 1 Repair Command:**
  ```sh
  xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip_m4_repair_scratch
  ```
  **Outcome:** `PASSED`
  - **Executed:** `420` tests (`10` in `W06IsolationAndWorkspaceTests`)
  - **Skipped:** `11` tests (`7` `PhysicalFixtureAdmission` single-use lease tests in `BridgeProcessQualificationTests`; `4` `VIP_RC03_*` fixture-guarded tests)
  - **Failures:** `0` (`0 unexpected`)
  - **Compiler warnings:** `0` (`grep -i "warning:"` empty)
  - **Repo `.build/` hygiene:** Verified `test ! -e apps/macos/VIPDesktop/.build` (zero writes inside repo `.build/`); `/private/tmp/vip_m4_repair_scratch` cleaned up after verification.

### 2.2 Ephemeral Generated `VIP_RC03_*` Temporal Fixture Verification
Generated three ephemeral synthetic H.264 fixtures in `/private/tmp/vip_m4_fixtures/` via `ffmpeg 9.0.2`:
- `edit_list.mp4` (`12288` timescale, B-frame edit list `-bf 2`)
- `nonzero_stream.mp4` (`16384` timescale, `start_pts=81920`, red/green/blue/yellow frames at PTS `81920`, `98304`, `114688`, `131072`)
- `vfr.mp4` (`16384` timescale, variable frame presentation intervals via `-fps_mode vfr`)

Verified with `ffprobe` and ran both targeted and full suites:
- **Targeted command:**
  ```sh
  VIP_RC03_EDIT_LIST_FIXTURE_PATH=/private/tmp/vip_m4_fixtures/edit_list.mp4 \
  VIP_RC03_NONZERO_STREAM_FIXTURE_PATH=/private/tmp/vip_m4_fixtures/nonzero_stream.mp4 \
  VIP_RC03_VFR_FIXTURE_PATH=/private/tmp/vip_m4_fixtures/vfr.mp4 \
  xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path /private/tmp/vip_m4_swift_scratch \
    --filter "testSavedWindowSeekResolvesRealEditListSegmentsAndFailsClosedOutOfRange|testPlaybackControllerMapsObservedEditListFixtureFromFFmpegPTS|testPlaybackControllerCorrelatesDistinguishableGeneratedFramesWithNonzeroStreamOrigin|testPlaybackControllerSeeksObservedVFRPresentationTimestamps"
  ```
  **Outcome:** `Executed 4 tests, with 0 failures (0 unexpected) in 0.126 seconds` (`PASSED`).
- **Full suite with `VIP_RC03_*` supplied:**
  **Outcome:** `Executed 418 tests, with 7 tests skipped and 0 failures (0 unexpected) in 5.744 seconds` (`PASSED`; only the 7 `PhysicalFixtureAdmission` single-use lease tests skipped).
- **Cleanup:** Removed `/private/tmp/vip_m4_fixtures` and `/private/tmp/vip_m4_swift_scratch` after verification; verified `apps/macos/VIPDesktop/.build` remains absent.
