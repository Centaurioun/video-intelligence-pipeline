# Workstream D — Native Product, Testing, Delivery and Historical Test Exceptions

- **Audit:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`
- **Workstream:** D (`prod-audit`)
- **Audited candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Audited candidate tree:** `7ed9a9a3f78b934727be5525735d56d38fac2ebb`
- **Inspection scope:** Read-only static audit of SwiftUI product sources, Xcode/SwiftPM build script, `scripts/vip_runtime/*`, Swift and Python test suites, and `docs/agent-runs/2026-12-19-operational-delivery/STATUS.md`. No application code, tests, scripts, installed app, or RC01 assets were modified. No real media, model inference, or network commands were run.
- **Companion report:** [HISTORICAL_TEST_EXCEPTIONS.md](HISTORICAL_TEST_EXCEPTIONS.md) (all 16 CP07 residual historical test failures individually classified).
- **Evidence classification note:** Findings below are derived from **direct source inspection** at `d63a8e726` (code-level observations, not live GUI or real-media runtime observations). Runtime UI behavior on real media and installed activation remain `NOT_OBSERVED` in this audit.

## Finding Summary

| Severity | Count | IDs |
|---|---:|---|
| P0 | 0 | — |
| P1 | 4 | `VIP-AUD-D001`, `VIP-AUD-D002`, `VIP-AUD-D003`, `VIP-AUD-D004` |
| P2 | 7 | `VIP-AUD-D005`, `VIP-AUD-D006`, `VIP-AUD-D007`, `VIP-AUD-D008`, `VIP-AUD-D009`, `VIP-AUD-D010`, `VIP-AUD-D011` |
| P3 | 3 | `VIP-AUD-D012`, `VIP-AUD-D013`, `VIP-AUD-D014` |
| **Total** | **14** | |

## Domain Coverage Matrix

| Area | Assessment | Primary References |
|---|---|---|
| SwiftUI architecture | Split between full `DiscoveryView` (non-`discoveryWorkspace` path) and minimal `PersonalLibraryManagementView` (installed `personal-desktop` path). | `VIPDesktopApp.swift:5218-5229`, `VIP-AUD-D004` |
| Native folder selection | Uses `NSOpenPanel` (`canChooseDirectories=true`, `canChooseFiles=false`, single selection). Production launch refuses `VIP_CP05_FIXTURE`. | `PersonalLibraryManagement.swift:170-180`, `VIP-AUD-D014` |
| Library registration / relinking | Supported via `library_create` / `library_relink`; relink disabled during active/cancelling/`INTERRUPTED_UNCERTAIN` jobs. | `PersonalLibraryManagement.swift:80,122-124` |
| Indexing workflow / progress / cancel / error | Progress bar and state validation present; polling loop and view-wide `.disabled(busy || model.isWorking)` can block Cancel and stall polling. Error wipes `detail = nil`. | `PersonalLibraryManagement.swift:110-128,207-216`, `VIP-AUD-D004`, `VIP-AUD-D005` |
| Search interaction / results | Minimal hit rows (`occurrence_id` prefix + integer PTS/timebase only) in installed `personal-desktop` mode; no filename, score, source SHA, or approximate-navigation notice. | `PersonalLibraryManagement.swift:100-108`, `VIP-AUD-D004` |
| Original-source playback | Uses integer PTS + rational timebase to `CMTime`; lacks stale-task guard, rejects multi-segment tracks, seeks before `.readyToPlay`. | `PersonalLibraryManagement.swift:134-168`, `VIP-AUD-D001`, `VIP-AUD-D002` |
| Stale player state | In-flight `play(_:)` race in `PersonalLibraryManagementView`; `PersonalLocalDiscoveryModel.playOriginalSource` fails to pause/clear old player before async fetch. | `VIP-AUD-D001`, `VIP-AUD-D008` |
| Missing / detached source handling | Status displays `"Folder offline. Reconnect or relink it."` when `availability == "OFFLINE"`; playback errors collapse to one generic message. | `PersonalLibraryManagement.swift:51,164-166` |
| Saved results | Present in `DiscoveryView`/`PersonalLocalHitDetailPanel`, absent from installed `personal-desktop` view. | `VIPDesktopApp.swift:5220-5228`, `VIP-AUD-D004` |
| Persistent state & normal restart | Backend registry/jobs persist across restarts; client `selection`/`query`/`generation` are ephemeral `@State`; no `NSApplicationDelegate` termination hook. | `PersonalLibraryManagement.swift:66-74`, `VIPDesktopApp.swift:5206`, `VIP-AUD-D009` |
| User-visible diagnostics & recovery guidance | Bridge stderr is silently discarded; `manageLibrary` throws bare `BridgeError.invalidPayload` losing `error_code`. | `BridgeTransport.swift:249-258`, `VIPDesktopApp.swift:2677-2682`, `VIP-AUD-D004`, `VIP-AUD-D007` |
| Desktop/MCP config & runtime release assembly | Strong allowlist, git-object provenance, SHA-256 manifest, symlink rejection, offline `sandbox-exec`. | `build_release.py:16-196`, `launch.py:26-84` |
| External model/env deps | `vip04-mcp.lock` transitive pins unenforced; `ffmpeg`/`ffprobe` discovered via `PATH` despite SHA-256 pinning. | `runtime_release.py:285-286,316-345`, `VIP-AUD-D010` |
| Atomic release activation, rollback & config backups | Atomic symlink swap (`os.replace`) implemented; missing owner-exit/lock check, `delivery_pins` update, config backup/restore, and rollback compatibility check. | `runtime_release.py:414-479`, `VIP-AUD-D003` |
| Local app signing | `build_app.sh` produces an unsigned `.app` bundle (no `codesign`). | `build_app.sh:1-12`, `VIP-AUD-D006` |
| Production vs generated-fixture separation & dev fallback prevention | Strong separation in `launch.py:43` and `VIPDesktopApp.swift:183-188`; minor `NSOpenPanel` default-dir env read remains. | `VIP-AUD-D014` |
| Regression-test quality | Strong `BridgeLifecycle` / `personal_library_*` backend coverage; active installed `PersonalLibraryManagement` UI has only 5 unit tests (50 lines). High mock counts in 3 Python modules. | `PersonalLibraryManagementTests.swift:1-50`, `VIP-AUD-D011` |

---

## Detailed Findings

### VIP-AUD-D001
- **Finding ID:** `VIP-AUD-D001`
- **Concise title:** In-flight `play(_:)` lacks request/library/generation binding and can play stale video after library switch or new search
- **Workstream:** `D`
- **Severity:** `P1`
- **Confidence:** High
- **Verification disposition:** Proposed (`PLAUSIBLE_UNVERIFIED_RISK` / code defect pending independent verification)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:85-89`, `134-168`
- **Affected component:** `PersonalLibraryManagementView` (AVKit original-source playback)
- **Violated invariant/expected behavior:** Switching libraries or starting a new search must invalidate any in-flight playback resolution so an earlier library's or generation's video never begins playing after the UI state changes.
- **Actual implementation behavior:** `play(_:)` clears `player`, sets `busy = true`, and launches an unstructured `Task { @MainActor in ... }` that awaits `model.manageLibrary(.library_playback, ...)`, `asset.loadTracks(...)`, `track.load(.segments)`, and `next.seek(...)`. It never captures a monotonic playback request token or re-checks `selection == requestedLibrary && generation == requestedGeneration && !Task.isCancelled` before setting `player = next` and calling `next.play()` at lines 162–163. `onChange(of: selection)` (lines 85–89) only clears the current `player` synchronously and does not cancel an in-flight `play(_:)` task.
- **Failure prerequisites:** User clicks **Play original** on a hit, and either the view disappears/reappears, `selection` changes programmatically/via state update, or `hits`/`generation` changes while the async playback task is suspended at any `await`.
- **Reachability analysis:** Reachable in the installed `personal-desktop` UI (`discoveryWorkspace != nil`). Note `.disabled(busy || model.isWorking)` (line 128) reduces manual library switching during `busy`, **but** does not prevent `onDisappear` (line 130) or programmatic state changes from leaving an in-flight task able to start audio/video playback after the view closes.
- **Relevant safeguards:** `busy` flag disables controls while `play(_:)` runs; `onDisappear` pauses and clears the *existing* `player` only.
- **Relevant tests:** None. `PersonalLibraryManagementTests.swift` does not test `play(_:)`.
- **Minimal reproduction:** Trigger `play(_:)` on a slow `manageLibrary` response, then dismiss/hide the view or mutate `selection`/`generation` before the response resolves; when the task resumes, `player = next; next.play()` executes unconditionally.
- **Expected user/system impact:** Stale video/audio from a previous library, generation, or closed view can unexpectedly start playing, confusing source attribution.
- **Smallest proposed remediation:** Store a `@State private var playbackToken = UUID()` (and `Task<Void, Never>?`), assign a new token on every `play(_:)`, library change, search, and `onDisappear` (cancelling the prior task), and `guard playbackToken == token, selection == requestedLibrary, generation == requestedGeneration else { return }` immediately before `player = next; next.play()`.
- **Proposed regression test:** Unit test extracting playback resolution logic with a controlled async stub: start playback for library A/gen 1, switch to library B or cancel token before resolution completes, assert no `AVPlayer` is installed or played.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** `NOT_OBSERVED` live on macOS GUI with real media.

---

### VIP-AUD-D002
- **Finding ID:** `VIP-AUD-D002`
- **Concise title:** `play(_:)` rejects valid multi-segment videos and calls `AVPlayer.seek` before `.readyToPlay`
- **Workstream:** `D`
- **Severity:** `P1`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` candidate from static inspection)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:153-163`
- **Affected component:** `PersonalLibraryManagementView.play(_:)`
- **Violated invariant/expected behavior:** Original-source playback should reliably open and seek to the source-native timestamp on valid local MP4/MOV files, including files with multiple edit-list segments, and wait for player readiness before exact seeking.
- **Actual implementation behavior:**
  1. Line 154 enforces `guard segments.count == 1 else { throw BridgeError.invalidPayload }`. Real-world MOV/MP4 recordings (e.g., trimmed clips, iPhone/AVFoundation edit lists, multi-segment containers) legitimately have >1 non-empty `AVAssetTrackSegment`.
  2. Lines 158–161 construct `let next = AVPlayer(playerItem: AVPlayerItem(asset: asset))` and immediately call `await next.seek(to: target, toleranceBefore: .zero, toleranceAfter: .zero)` without waiting for `AVPlayerItem.Status.readyToPlay`. On AVFoundation, seeking an item that has not finished loading can fail (returning `false`) or misbehave on larger/remote-mounted files.
- **Failure prerequisites:** Any real video with `segments.count > 1`, or any video whose `AVPlayerItem` is not immediately seekable upon construction.
- **Reachability analysis:** Directly reachable on normal real-media folders once OP07 runs real media through `personal-desktop`.
- **Relevant safeguards:** `catch` block shows a generic message `"Could not verify or play this source. Refresh the library and search again."` (line 165) — no fabricated timestamp is displayed.
- **Relevant tests:** None. `PersonalLibraryManagementTests.swift` has no playback tests.
- **Minimal reproduction:** Supply a valid local MP4/MOV containing an edit list with 2 non-empty video segments; `segments.count == 1` throws `BridgeError.invalidPayload`.
- **Expected user/system impact:** Valid original videos fail to play with a misleading message telling the user to refresh/search again.
- **Smallest proposed remediation:** Map `offset` across ordered non-empty `segments` (matching the segment whose `source` range contains the target, or falling back explicitly with a clear diagnostic for unsupported edit lists), and await `playerItem.status == .readyToPlay` (bounded timeout, cancellable) before calling `seek(to:toleranceBefore:.zero,toleranceAfter:.zero)`.
- **Proposed regression test:** Generated fixture test with a 2-segment MP4/MOV verifying playback target mapping succeeds and a unit test verifying seek waits for `.readyToPlay` (and fails explicitly on `.failed` status).
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact AVFoundation `seek` failure rate on macOS 15+/26+ with generated vs real large MOV files is `NOT_OBSERVED`.

---

### VIP-AUD-D003
- **Finding ID:** `VIP-AUD-D003`
- **Concise title:** `activate_release` and `rollback_release` swap `runtime/current` without owner-exit/lock checks, `delivery_pins` updates, or rollback compatibility validation
- **Workstream:** `D`
- **Severity:** `P1`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` / operational delivery gap)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/runtime_release.py:430-479`, `scripts/vip_runtime/launch.py:26-33`
- **Affected component:** Runtime release activation and rollback (`scripts/vip_runtime/`)
- **Violated invariant/expected behavior:** `STATUS.md` (OP06) states *"Activation requires prior owner exit, lock release and the full RUL-434 checklist."* Activating or rolling back a release should not strand `personal-desktop`/`personal-mcp` with mismatched `delivery_pins`, nor swap releases while a prior owner/worker is active.
- **Actual implementation behavior:**
  1. `activate_release` (lines 430–462) validates the stage manifest, Python dependencies, and startup probe, renames stage to final, revalidates final, and calls `_replace_current(root, final)` (`os.replace` on `runtime/current`). It does **not** check whether a prior owner/model worker is running or holds the MPS lock.
  2. Neither `activate_release` nor `rollback_release` backs up `config/runtime.json`, updates `delivery_pins.manifest` (which `launch.py:28` strictly enforces for `personal-desktop` and `personal-mcp`), or records a rollback pointer/receipt.
  3. `rollback_release` (lines 465–479) validates the target release manifest, then flips `runtime/current` without re-validating Python/dependency compatibility (`_validate_python`) or checking prior owner exit/lock release.
- **Failure prerequisites:** Operator invokes `activate_release` or `rollback_release` in a workspace whose `config/runtime.json` contains `delivery_pins` (required for `personal-*` surfaces) or while a prior owner/worker is still alive.
- **Reachability analysis:** Directly reachable during any operational release upgrade or rollback.
- **Relevant safeguards:** `launch.py:26-33` fails closed when `delivery_pins.manifest` mismatches the active release manifest, preventing mismatched code from launching — at the cost of rendering the app unlaunchable until manual `config/runtime.json` repair.
- **Relevant tests:** `tests/vip_fvs/` runtime release fixture tests cover isolated manifest/symlink swaps; they do not test `activate_release`/`rollback_release` with active `delivery_pins` on `personal-*` surfaces.
- **Minimal reproduction:** Pin `delivery_pins.manifest` to release A in `config/runtime.json`, run `activate_release` for release B, then invoke `vip-runtime.sh personal-desktop` — `verify_delivery` raises `ValueError("Restore the pinned Discovery release and configuration before relaunching.")`.
- **Expected user/system impact:** Release activation or rollback leaves installed `personal-desktop`/`personal-mcp` broken until manual JSON editing, or risks cross-release concurrent ownership if a prior owner has not exited.
- **Smallest proposed remediation:** Add a timestamped `config/runtime.json` backup + atomic `delivery_pins` update option to activation/rollback (or a single documented activation/rollback command that performs backup, owner-exit check, pin update, and verification), and call `_validate_python` during `rollback_release`.
- **Proposed regression test:** Fixture test verifying `activate_release` refuses while an owner lock is held, backs up `config/runtime.json`, updates `delivery_pins.manifest` atomically on success, and `rollback_release` restores both `current` and pins cleanly (and fails closed if target dependencies are incompatible).
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** External operator scripts outside this repository are `NOT_OBSERVED`.

---

### VIP-AUD-D004
- **Finding ID:** `VIP-AUD-D004`
- **Concise title:** Installed `personal-desktop` mode omits rich UI/diagnostics, discards bridge `error_code`, and wipes `detail` on transient errors
- **Workstream:** `D`
- **Severity:** `P1`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` / product completeness & error-handling defect)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:2665-2683`, `5220-5228`; `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:100-108`, `214-216`
- **Affected component:** Installed `personal-desktop` SwiftUI surface and `DiscoveryModel.manageLibrary`
- **Violated invariant/expected behavior:** Users of the installed `personal-desktop` app need actionable source attribution (filename/score/approximate-navigation notice), non-destructive error handling, and accurate error/recovery guidance when an operation fails.
- **Actual implementation behavior:**
  1. When `VIPDiscoveryWorkspace` is set (`discoveryWorkspace != nil`), `VIPDesktopApp.body` (lines 5220–5228) renders **only** `PersonalLibraryManagementView`, bypassing `DiscoveryView` entirely. Saved results/collections, ordered sample previews (`PersonalLocalHitDetailPanel`), filename/SHA/score attribution, approximate-navigation disclaimers, and diagnostics views are absent from the installed product.
  2. Each search hit row (lines 100–108) displays only `hit.occurrence_id.prefix(12) · PTS X–Y · num/den` — no filename, relative path, score, or notice that timestamps are approximate navigation rather than frame-accurate edit boundaries.
  3. `DiscoveryModel.manageLibrary` (lines 2679–2682) throws bare `BridgeError.invalidPayload` whenever `envelope.status != "OK"` or `result.status != "OK"`, discarding the bridge's `error_code` and human-readable reason.
  4. `PersonalLibraryManagementView.request` (lines 214–216) sets `detail = nil` in its `catch` block, so a transient `library_search` or `library_index` failure wipes the entire library panel (search box, hits, progress, buttons) and replaces it with `"Library unavailable. Check folder access and refresh before trying again."`
- **Failure prerequisites:** Normal use of the installed `personal-desktop` bundle; any non-OK bridge response (e.g., offline folder, busy worker, cancelled retry, unsupported query).
- **Reachability analysis:** 100% reachable in the primary installed product (`VIPDiscoveryWorkspace` set in `Info.plist`).
- **Relevant safeguards:** `validateStatus` checks status payload invariants before updating `detail` (line 205).
- **Relevant tests:** None covering `manageLibrary` error propagation or `PersonalLibraryManagementView.request` error path.
- **Minimal reproduction:** Trigger any bridge `ERROR` response (e.g., `library_retry` on a non-retryable job or `library_search` while owner is busy) inside `PersonalLibraryManagementView`; the entire library detail disappears and displays only the generic `"Library unavailable..."` message.
- **Expected user/system impact:** Users cannot see which file matched, cannot distinguish approximate search windows from exact cuts, lose their active search/progress view on any error, and receive no actionable diagnostic code.
- **Smallest proposed remediation:** Preserve bridge `error_code` in a typed error thrown by `manageLibrary`; avoid clearing `detail` on `library_search`/`library_cancel`/`library_playback` errors (only clear on `library_status` failure or missing library); add filename/score/approximate-navigation text to hit rows. (Deferring full saved-collections unification is consistent with completion-first scope; document it honestly.)
- **Proposed regression test:** Unit test verifying `manageLibrary` preserves `error_code` from an `ERROR` envelope and verifying a failed `library_search` retains the last valid `detail` and `hits` while displaying a targeted error message.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact bridge JSON fields currently returned by `library_search` for display name/relative path should be checked alongside Workstream C.

---

### VIP-AUD-D005
- **Finding ID:** `VIP-AUD-D005`
- **Concise title:** View-wide `.disabled(busy || model.isWorking)` disables Cancel during polling and polling loop can stall permanently
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` candidate)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:121`, `128`, `130`, `207-213`
- **Affected component:** `PersonalLibraryManagementView` indexing progress/cancellation UX
- **Violated invariant/expected behavior:** Users should be able to reliably click **Cancel indexing** while indexing is active, and status polling should continue until a terminal state or view dismissal.
- **Actual implementation behavior:**
  1. `.disabled(busy || model.isWorking)` (line 128) wraps the entire `VStack`, including **Cancel indexing** (line 121). Every 650 ms `library_status` poll sets `busy = true`, transiently disabling Cancel (and permanently disabling it if `model.isWorking` is true).
  2. The polling task (lines 209–212) sleeps 650 ms and checks `if !busy && detail?.job_id == observed { request(.library_status) }`. If `busy` happens to be true when it wakes, polling silently stops with no reschedule.
  3. The polling task is never stored or cancelled in `onDisappear` (line 130).
- **Failure prerequisites:** Active indexing job (`PREPARING`/`RUNNING`/`QUEUED`/`CANCELLING`).
- **Reachability analysis:** Directly reachable on every indexing run lasting >650 ms.
- **Relevant safeguards:** User can manually click **Refresh libraries** to restart status inspection.
- **Relevant tests:** None.
- **Minimal reproduction:** Start an indexing job, observe Cancel toggling disabled every ~650 ms; trigger any concurrent `busy` state when the poll task wakes to stall auto-refresh.
- **Expected user/system impact:** Flaky Cancel button responsiveness and stalled progress bars until manual refresh.
- **Smallest proposed remediation:** Track a dedicated cancellable `pollTask: Task<Void, Never>?` cancelled in `onDisappear` and terminal states; loop while not cancelled and keep Cancel enabled during background status polls (using a separate `isPolling` flag rather than `busy`).
- **Proposed regression test:** State-machine test verifying background polling does not set the user-action `busy` lock and resumes automatically after a transient action finishes.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None on code structure; visual flicker rate is `NOT_OBSERVED`.

---

### VIP-AUD-D006
- **Finding ID:** `VIP-AUD-D006`
- **Concise title:** `build_app.sh` produces an unsigned `VIPDesktop.app` bundle with no code-signing or verification step
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` / delivery hardening gap)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/build_app.sh:1-12`
- **Affected component:** macOS app packaging (`VIPDesktop.app`)
- **Violated invariant/expected behavior:** Locally delivered macOS app bundles on Apple Silicon should at minimum be ad-hoc signed (`codesign --force --sign -`) and verified (`codesign --verify --deep --strict`) so macOS TCC/Gatekeeper behavior and bundle integrity are deterministic.
- **Actual implementation behavior:** `build_app.sh` runs `xcrun swift build --configuration release`, copies the binary and `Info.plist`, writes `PkgInfo`, and prints the bundle path. There is no `codesign` invocation, no `Info.plist` `VIPDiscoveryWorkspace` injection helper, and no signature verification.
- **Failure prerequisites:** Running `build_app.sh` directly to assemble a deliverable app bundle.
- **Reachability analysis:** Always occurs when using `build_app.sh`.
- **Relevant safeguards:** None in `build_app.sh`. (Separate external signing steps, if used by an operator, are outside the repo.)
- **Relevant tests:** None.
- **Minimal reproduction:** Inspect `apps/macos/VIPDesktop/build_app.sh` (12 lines total).
- **Expected user/system impact:** Unsigned Apple Silicon binaries can trigger macOS security blocks, lose TCC folder-access grants across rebuilds, or fail integrity checks.
- **Smallest proposed remediation:** Add explicit ad-hoc or caller-supplied identity signing (`codesign --force --sign "${VIP_CODESIGN_IDENTITY:--}"`) and `codesign --verify --deep --strict "$app_bundle"` to `build_app.sh`.
- **Proposed regression test:** Shell smoke check verifying built bundle passes `codesign --verify --deep --strict`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** External operator signing identity/process is `NOT_OBSERVED`.

---

### VIP-AUD-D007
- **Finding ID:** `VIP-AUD-D007`
- **Concise title:** `ProcessBridgeChildController` silently discards all Python bridge stderr output
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` candidate)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/BridgeTransport.swift:249-258`
- **Affected component:** Bridge subprocess transport (`ProcessBridgeChildController`)
- **Violated invariant/expected behavior:** Fatal startup errors from `vip-runtime.sh` / `launch.py` / `vip_fvs.bridge` (missing `config/python-executable`, manifest hash mismatch, missing `ffmpeg`, import error) written to stderr should be captured in a bounded, redacted buffer for diagnostics.
- **Actual implementation behavior:** The background utility queue reads up to 4,096 bytes per chunk from `stderrFd` and immediately drops every chunk without logging or retaining it.
- **Failure prerequisites:** Any bridge startup or runtime error emitted to stderr.
- **Reachability analysis:** Always active for every bridge child process launched by `VIPDesktop`.
- **Relevant safeguards:** Prevents pipe-buffer deadlock by continuously draining stderr.
- **Relevant tests:** None asserting stderr retention.
- **Minimal reproduction:** Launch `VIPDesktop` with an invalid `config/python-executable` or corrupted release manifest; `vip-runtime.sh` writes an actionable error to stderr (lines 23/28), which `BridgeTransport.swift:254-255` discards.
- **Expected user/system impact:** Operators and users see opaque bridge failures with no indication of whether Python, FFmpeg, a manifest pin, or a dependency is broken.
- **Smallest proposed remediation:** Retain a bounded tail buffer (e.g., last 8 KiB) of stderr on `BridgeChildSession` (with home-path redaction) and attach a summary to startup/exit errors.
- **Proposed regression test:** Unit test spawning a short subprocess that writes to stderr and exits non-zero; assert bounded tail is captured without deadlocking on >64 KiB output.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None on code behavior.

---

### VIP-AUD-D008
- **Finding ID:** `VIP-AUD-D008`
- **Concise title:** `PersonalLocalDiscoveryModel.playOriginalSource` leaves stale player active, ignores `binding_eligible`, and does not seek to `start_pts`
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` candidate)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift:169-192`
- **Affected component:** `PersonalLocalDiscoveryModel` (legacy/non-`discoveryWorkspace` discovery surface)
- **Violated invariant/expected behavior:** Playback should pause/stop prior media before switching, enforce `hit.binding_eligible` consistently with `PersonalLocalHitDetailPanel:121`, and guard against stale async completion.
- **Actual implementation behavior:**
  1. `playOriginalSource` does not pause or clear `player` before `await client.playOriginalSource(...)` or before replacing `player = AVPlayer(url: url)` (line 186).
  2. Unlike `PersonalLocalHitDetailPanel:121`, it does not check `hit.binding_eligible`.
  3. It plays from `0` rather than seeking to the hit's `start_pts` (documented honestly in status text on line 188, so timestamp accuracy is not misrepresented, though UX differs from `PersonalLibraryManagementView`).
  4. `search(...)` (lines 117–167) does not pause/clear `player` when replacing `hits`.
- **Failure prerequisites:** Using `PersonalLocalDiscoveryView` / `PersonalLocalDiscoveryModel` (non-`discoveryWorkspace` path).
- **Reachability analysis:** Secondary surface (not the installed `discoveryWorkspace != nil` root view, but reachable via `DiscoveryView` and direct tests).
- **Relevant safeguards:** `validatedPlaybackURL` verifies `status`, `availability`, `occurrence_id`, `VERIFIED`, `PRESERVED`, and `source_revision_id` (lines 103–114). Status message honestly discloses playback starts from the beginning (line 188).
- **Relevant tests:** `PersonalLocalDiscoveryTests.swift` tests `validatedPlaybackURL` and model state, not `binding_eligible` enforcement or stale player cleanup.
- **Minimal reproduction:** Play hit A, trigger `search(...)` or play a non-`binding_eligible` hit B; hit A keeps playing during lookup and hit B is requested despite `binding_eligible == false`.
- **Expected user/system impact:** Stale audio/video playback continues across searches and ineligible hits bypass the model-level guard.
- **Smallest proposed remediation:** Pause/clear `player` on `search(...)` and before async playback request; check `hit.binding_eligible` before calling `client.playOriginalSource`.
- **Proposed regression test:** Unit test verifying `playOriginalSource` refuses `binding_eligible == false` without calling the client and clears/pauses any prior player on new search.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None on code behavior.

---

### VIP-AUD-D009
- **Finding ID:** `VIP-AUD-D009`
- **Concise title:** `personal-desktop` launch config omits `TMPDIR` and hardcodes `PATH`; `VIPDesktopApp` has no `NSApplicationDelegate` shutdown hook
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_LIMITATION` / robustness defect)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:186-193`, `5206-5231`
- **Affected component:** `makeBridgeLaunchConfiguration` and `VIPDesktopApp` lifecycle
- **Violated invariant/expected behavior:** Installed `personal-desktop` should forward safe temporary-directory context (consistent with `STATUS.md` short Unix socket warning and lines 305–307) and invoke clean bridge shutdown on normal macOS app quit (`Cmd+Q` / terminate).
- **Actual implementation behavior:**
  1. Lines 190–192 pass only `VIP_WORKSPACE`, `HOME`, hardcoded `PATH: "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"`, and `LANG: "en_US.UTF-8"`. Unlike the non-`discoveryWorkspace` branch (lines 305–307), `TMPDIR` and `LC_ALL` are omitted.
  2. `grep` across all of `apps/macos/VIPDesktop/Sources/` finds zero occurrences of `applicationWillTerminate`, `NSApplicationDelegate`, `windowWillClose`, or `scenePhase`. Bridge shutdown relies solely on `DiscoveryModel.deinit { _ = bridge.stop() }` (line 5206), which SwiftUI/AppKit is not guaranteed to run on `NSApplication.terminate(_:)`.
- **Failure prerequisites:** Normal app launch where a short `TMPDIR` is needed or non-`/opt/homebrew/bin` FFmpeg is configured; normal app quit (`Cmd+Q`).
- **Reachability analysis:** Always active in `personal-desktop` mode.
- **Relevant safeguards:** `vip-runtime.sh` and the Python model worker/guardian implement independent ownership/exit handling (analyzed in Workstream B).
- **Relevant tests:** None verifying `discoveryWorkspace != nil` launch environment or quit-time `bridge.stop()`.
- **Minimal reproduction:** Launch `VIPDesktop` with `TMPDIR=/tmp/vip_short` and `VIPDiscoveryWorkspace` set; `makeBridgeLaunchConfiguration` strips `TMPDIR`. Quit with `Cmd+Q`; no `applicationWillTerminate` delegate exists to guarantee synchronous `bridge.stop()`.
- **Expected user/system impact:** Potential Unix socket path-length failures if macOS default `TMPDIR` is long, or abrupt child exit relying on guardian cleanup instead of graceful stop.
- **Smallest proposed remediation:** Forward `TMPDIR` (only if short/valid and user-owned) in `discoveryWorkspace` launch env, and wire a minimal `NSApplicationDelegateAdaptor` calling `bridge.stop()` in `applicationWillTerminate`.
- **Proposed regression test:** Unit test for `makeBridgeLaunchConfiguration` with `discoveryWorkspace` verifying expected env keys and `VIP_CP05_FIXTURE` refusal.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact frequency of skipped `deinit` during `Cmd+Q` on current macOS is `NOT_OBSERVED`.

---

### VIP-AUD-D010
- **Finding ID:** `VIP-AUD-D010`
- **Concise title:** Unenforced `vip04-mcp.lock` transitive pins and dynamic `PATH`-based `ffmpeg`/`ffprobe` lookup
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_LIMITATION` / reproducibility & fragility risk)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/runtime_release.py:285-286`, `316-345`
- **Affected component:** Runtime dependency validation (`_locked_dependencies` and `resolve_current`)
- **Violated invariant/expected behavior:** Installed runtime dependency validation should be reproducible and resilient against incidental system upgrades while detecting true tampering.
- **Actual implementation behavior:**
  1. `_locked_dependencies` explicitly documents: *"Their separately resolved transitive locks disagree on three versions."* Consequently, `vip04-mcp.lock` is loaded with `enforce_version=False` (line 326), checking only package presence except for `mcp` and `mcp-types`.
  2. `ffmpeg` and `ffprobe` are resolved via `shutil.which(..., path=env.get("PATH"))` (lines 285–286) instead of pinned absolute paths in `config/runtime.json`. Combined with SHA-256 verification in `launch.py:30-33`, any routine Homebrew upgrade of `ffmpeg`/`ffprobe` breaks launch.
- **Failure prerequisites:** Transitive MCP dependency drift in the shared venv, or a Homebrew `ffmpeg` upgrade.
- **Reachability analysis:** Reachable in normal macOS workstation maintenance.
- **Relevant safeguards:** `vip-eg2-mps-py313-darwin-arm64-v2.lock` is exact-pinned; `launch.py:30-33` fails closed on `ffmpeg`/`ffprobe` hash change rather than running an unverified binary.
- **Relevant tests:** Runtime release fixture tests pass with mocked/current tool binaries; no drift test for the three disagreeing transitive versions.
- **Minimal reproduction:** Upgrade `ffmpeg` via Homebrew while `delivery_pins.ffmpeg` holds the previous SHA-256; `personal-desktop` and `personal-mcp` refuse to launch.
- **Expected user/system impact:** Unplanned breakage after Homebrew updates; silent transitive version drift for non-direct MCP dependencies.
- **Smallest proposed remediation:** Allow optional absolute `ffmpeg_path` / `ffprobe_path` in `config/runtime.json` (pointing to versioned/pinned tool copies) and document the three disagreeing transitive versions for eventual lock reconciliation.
- **Proposed regression test:** Unit test verifying pinned tool path takes precedence over `PATH` and rejects mismatched SHA-256.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Which exact three transitive packages currently disagree is not enumerated in the comment (`NOT_OBSERVED` without parsing both lockfiles in this slice).

---

### VIP-AUD-D011
- **Finding ID:** `VIP-AUD-D011`
- **Concise title:** Thin regression-test coverage on active installed `PersonalLibraryManagement` surface and heavy mocking in core Python unit modules
- **Workstream:** `D`
- **Severity:** `P2`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_LIMITATION` / test-assurance gap)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLibraryManagementTests.swift:1-50`; `tests/vip_fvs/unit/test_personal_*.py`
- **Affected component:** Regression test suite (Swift + Python)
- **Violated invariant/expected behavior:** The active production surface (`personal-desktop`, `PersonalLibraryManagementView`, `BridgeTransport` stderr, `runtime_release` pin lifecycle) should have strong positive and negative regression coverage proportional to risk.
- **Actual implementation behavior:**
  1. `PersonalLibraryManagementTests.swift` contains only **5 tests (50 lines)** total — covering JSON decoding of `ManagedLibraryReply`, `validateStatus` for 2 cases (mismatched `library_id` and `completed > total`), `VIP_CP05_FIXTURE` dev-mode check, native PTS decoding, and `PREPARING` state. Zero tests cover `play(_:)`, polling, error paths, `manageLibrary` error propagation, `discoveryWorkspace != nil`, or `validateStatus` edge cases (negative `completed`, `COMPLETE` with `completed != total`, `PARTIAL` with `excluded == 0`, `IDLE` with non-nil `job_id`).
  2. Across `tests/vip_fvs/unit/test_personal_*.py` (8,703 lines total), mocking density is concentrated in `test_personal_local_retrieval_capability.py` (43 mock/monkeypatch hits), `test_personal_local_search_session.py` (38), `test_personal_local_mcp.py` (23), `test_personal_local_library_artifacts.py` (19), and `test_personal_production.py` (18). Conversely, `test_personal_library_management.py` (65 lines) and `test_personal_model_resources.py` (65 lines) are clean, direct generated-fixture tests with minimal mocking — though `test_personal_library_management.py` covers only 2 tests (`desktop` happy-path + basic denials, `mcp` scope/schema).
- **Failure prerequisites:** N/A (coverage gap).
- **Reachability analysis:** Directly affects confidence in all findings `VIP-AUD-D001` through `VIP-AUD-D010`.
- **Relevant safeguards:** `tests/vip_fvs/` and `VIPDesktopTests/` pass broadly on generated fixtures (`CP07_AUDIT.md`, `STATUS.md`).
- **Relevant tests:** Listed above.
- **Minimal reproduction:** `wc -l apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLibraryManagementTests.swift` (50 lines).
- **Expected user/system impact:** UI/playback/delivery regressions (such as `D001`–`D005`) can ship undetected despite green test runs.
- **Smallest proposed remediation:** Add focused unit tests for `PersonalLibraryManagement` state/playback/error/polling logic and `runtime_release` `delivery_pins` activation/rollback without broadening scope.
- **Proposed regression test:** See per-finding proposed tests in `D001`–`D009`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Exact line-coverage percentage was not measured (`NOT_OBSERVED`).

---

### VIP-AUD-D012
- **Finding ID:** `VIP-AUD-D012`
- **Concise title:** `PersonalLibraryManagementView` does not clear cached `generation` on library switch
- **Workstream:** `D`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_DEFECT` candidate)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:73`, `85-89`, `198`
- **Affected component:** `PersonalLibraryManagementView`
- **Violated invariant/expected behavior:** Switching libraries should clear all search-scoped state (`player`, `hits`, `detail`, and `generation`).
- **Actual implementation behavior:** `onChange(of: selection)` (lines 85–89) clears `player`, `hits`, and `detail`, but leaves `generation` untouched. Line 198 assigns `generation = result.generation` unconditionally, so if a future/malformed reply returns hits with `generation == nil`, `generation` is cleared; however, clearing it explicitly on library switch ensures invariant hygiene.
- **Failure prerequisites:** Library switch followed by any path reusing `generation` before a new search.
- **Reachability analysis:** Low (requires `hits` to be populated without updating `generation`).
- **Relevant safeguards:** `hits` is cleared on library switch, preventing **Play original** clicks until a new search populates `hits`.
- **Relevant tests:** None.
- **Minimal reproduction:** Static inspection of lines 85–89.
- **Expected user/system impact:** Minimal today; latent stale-state hazard.
- **Smallest proposed remediation:** Add `generation = nil` in `onChange(of: selection)`.
- **Proposed regression test:** State transition test verifying `generation == nil` immediately after switching `selection`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None.

---

### VIP-AUD-D013
- **Finding ID:** `VIP-AUD-D013`
- **Concise title:** `verify_release_startup` uses `-s` instead of `-I` and omits `vip_fvs.bridge` / `vip_fvs.mcp_server` from `required_roots`
- **Workstream:** `D`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_LIMITATION` / defense-in-depth gap)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `scripts/vip_runtime/runtime_release.py:368-370`, `387`, `398-403`
- **Affected component:** `verify_release_startup`
- **Violated invariant/expected behavior:** Module-origin verification should match the isolated execution flags used by `_validate_python` (`-I`, line 219) and verify origins for every module imported in `names`.
- **Actual implementation behavior:** Line 387 invokes `[str(python), "-s", "-c", probe]` instead of `"-I"`, and `required_roots` (lines 398–403) omits `'vip_fvs.bridge'` and `'vip_fvs.mcp_server'` even though line 368 imports both.
- **Failure prerequisites:** Environment manipulation via `PYTHON*` variables not in `_SANITIZED_VARIABLES`, or namespace/shadowing trick for `bridge`/`mcp_server`.
- **Reachability analysis:** Low (same `vip_fvs` package root is verified and `_SANITIZED_VARIABLES` strips `PYTHONPATH` etc.).
- **Relevant safeguards:** `vip_fvs` origin is verified; `PYTHONNOUSERSITE=1` and `_SANITIZED_VARIABLES` are set.
- **Relevant tests:** Runtime release fixture tests.
- **Minimal reproduction:** Static inspection of lines 368–403.
- **Expected user/system impact:** Minor defense-in-depth inconsistency.
- **Smallest proposed remediation:** Add `'vip_fvs.bridge': application / 'src' / 'vip_fvs'` and `'vip_fvs.mcp_server': application / 'src' / 'vip_fvs'` to `required_roots`, and evaluate switching `-s` to `-I` (keeping `PYTHONPATH` explicitly inserted inside `probe` if `-I` ignores `PYTHONPATH`).
- **Proposed regression test:** Probe test asserting origin checks include `vip_fvs.bridge` and `vip_fvs.mcp_server`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** Note `-I` ignores `PYTHONPATH` in Python, so switching `-s` to `-I` requires passing release roots via `sys.argv` / `sys.path[:0]`.

---

### VIP-AUD-D014
- **Finding ID:** `VIP-AUD-D014`
- **Concise title:** `NSOpenPanel` still reads `VIP_CP05_FIXTURE` directly to seed `directoryURL`
- **Workstream:** `D`
- **Severity:** `P3`
- **Confidence:** High
- **Verification disposition:** Proposed (`VERIFIED_LIMITATION` / dev-hook hygiene)
- **Exact candidate SHA:** `d63a8e726186c6ef757916504238bc42a481596e`
- **Exact source file and line range:** `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:172-174`
- **Affected component:** `PersonalLibraryManagementView.choose(_:)`
- **Violated invariant/expected behavior:** Production UI code should avoid consulting test/fixture environment variables directly; when `personal-desktop` refuses `VIP_CP05_FIXTURE`, the folder picker should behave consistently.
- **Actual implementation behavior:** `choose(_:)` sets `panel.directoryURL = URL(fileURLWithPath: fixture)` whenever `VIP_CP05_FIXTURE` is present in `ProcessInfo.processInfo.environment`.
- **Failure prerequisites:** `VIP_CP05_FIXTURE` set in the app's environment.
- **Reachability analysis:** Low risk — `makeBridgeLaunchConfiguration` (`VIPDesktopApp.swift:183-188`) and `scripts/vip_runtime/launch.py:43` both **refuse** to launch `personal-desktop` if `VIP_CP05_FIXTURE` is set, so production launch cannot fall back to a generated fixture.
- **Relevant safeguards:** Strong dual refusal in Swift (`VIPDesktopApp.swift:183-188`) and Python (`launch.py:43`).
- **Relevant tests:** `PersonalLibraryManagementTests.swift:22-32`.
- **Minimal reproduction:** Static inspection of line 172.
- **Expected user/system impact:** Cosmetic test-hook leakage only; no dev-fallback bypass.
- **Smallest proposed remediation:** Gate line 172 on `model.startupSettings.developmentRuntimeOverride` (matching `LibraryWorkspaceViews.swift:29`).
- **Proposed regression test:** None required beyond existing `testFixtureBindingRequiresExplicitDevelopmentAndNoFallback`.
- **Independent verifier disposition:** `PENDING`
- **Remaining uncertainty:** None.
