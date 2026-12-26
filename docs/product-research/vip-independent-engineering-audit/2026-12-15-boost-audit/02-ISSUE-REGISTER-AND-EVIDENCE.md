# VIP-INDEPENDENT-ENGINEERING-AUDIT-01: Deduplicated Issue Register & Immutable Evidence Map

**Audit ID:** `VIP-INDEPENDENT-ENGINEERING-AUDIT-01`
**Date:** 2026-12-15
**Immutable Commit Pins:**
- `main`: `8b726fdb38835b808deddf6a654b22575abb3889`
- D6 Integration (`codex/vip-ui-04-native-visual-media-20261215`): `dc7583533c5f258a9bf98bb52590a00da189ea43`
- T6 Candidate (`codex/vip-ui04-d6-t6-native-visual-20261215`): `59de7885fadcdb4474267c8ed920289ad856c031`
- Frozen D6 Plan: `b2288d3190894082438e85f2d9122828a0ad1894`
- RUL-058 Handoff: `ab4da9e236e602448581d2cc21fb244d338b634a`

---

## 1. Exact Issue Counts by Category

| Category | Count | Issue IDs |
|---|---:|---|
| `CONFIRMED_SOFTWARE_DEFECT` | **5** | `ISS-001`, `ISS-002`, `ISS-003`, `ISS-004`, `ISS-005` |
| `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP` | **4** | `ISS-006`, `ISS-007`, `ISS-008`, `ISS-009` |
| `CONFIRMED_INTEGRATION_DEFECT` | **1** | `ISS-010` |
| `TEST_OR_EVIDENCE_GAP` | **4** | `ISS-011`, `ISS-012`, `ISS-013`, `ISS-014` |
| `ENVIRONMENT_OR_TOOLING_BLOCKER` | **2** | `ISS-015`, `ISS-016` |
| `GOVERNANCE_OR_PROCESS_BLOCKER` | **2** | `ISS-017`, `ISS-018` |
| **Total Distinct Open Issues (Audited Scope)** | **18** | **`ISS-001` – `ISS-018`** |
| `DEFERRED_PRODUCT_CAPABILITY` | **2** | `ISS-019`, `ISS-020` |
| `UNVERIFIED_RISK_OR_HYPOTHESIS` | **1** | `ISS-021` |
| `RESOLVED_HISTORICAL_ISSUE` | **3** | `ISS-022`, `ISS-023`, `ISS-024` |

*(Combined Confirmed Architectural + Integration Gap count = **5**; Infrastructure/Environment Blocker count = **2**. This register covers all distinct open issues substantiated within the audited scope and is not claimed to be an exhaustive count of every latent defect in the entire repository.)*

---

## 2. Active Open Issues (`ISS-001` – `ISS-018`)

### `ISS-001` — `selectPersonalLocalSample` omits live-acceptance guard, mutates selection before async fetch without rollback, and collides `CARD`/`SELECTED` image slots
- **Primary Classification:** `CONFIRMED_SOFTWARE_DEFECT`
- **Secondary Classifications:** None
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [VIPDesktopApp.swift#L1824-L1830](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L1824-L1830)
  - [VIPDesktopApp.swift#L1411](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L1411), [L1905-L1921](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L1905-L1921)
  - [PersonalLocalDiscoveryViews.swift#L91](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift#L91)
- **Blob Identity:** `VIPDesktopApp.swift` = `35a8b101f3854b952fac9a748df1ccb036f64992`; `PersonalLocalDiscoveryViews.swift` = `ae5cb007bd2bda16db1f5d071b726eacaac98b31`
- **Relevant Interface:** `DiscoveryModel.selectPersonalLocalSample(_:for:)`
- **Verified Facts:** Line 1827 checks `let acceptance = personalLocalAcceptance` instead of `livePersonalLocalMediaAcceptance`. Line 1828 sets `personalLocalMediaSelectionIndex[hit.id] = index` before `Task { await requestSelectedMedia(...) }`, with no rollback if `media_manifest` or `media_image` fails. Both `CARD` and `SELECTED` profiles store decoded images in `personalLocalMediaImages[hit.id]`.
- **Root Cause:** RUL-065 added live-eligibility guards to `selectPersonalLocalHit` but missed the sibling sample-selection entrypoint; card and inspector image caches share one key space.
- **Alternative Explanations:** None; code paths are unambiguous.
- **Known Uncertainty:** Runtime frequency not observed (read-only audit).
- **User-Facing Impact:** Clicking a different sample on a hit can display Sample N's PTS caption over Sample 0's image on fetch failure, trigger invalid requests on historical hits, or overwrite card thumbnails with selected frames.
- **Affected Subsystems:** macOS Native Discover UI (`DiscoveryModel`).
- **Dependencies:** Independent of Bridge startup; should be fixed before A17-W qualification.
- **Blocks First Usable App:** Yes (visual/PTS attribution integrity).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Guard on `livePersonalLocalMediaAcceptance`, update `personalLocalMediaSelectionIndex[hit.id]` only upon successful image admission (or clear/rollback on failure), and key `personalLocalMediaImages` by `(hit.id, profile)` or separate card vs selected dictionaries.
- **Proposed Verification Method:** Swift unit test with 2-sample `CARD` + `SELECTED` mock covering (a) historical hit rejection, (b) failed Sample 1 fetch preserving/clearing PTS-image consistency, (c) `CARD` thumbnail surviving `SELECTED` navigation.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Fix on D6 execution branch immediately after T6 code integration.

---

### `ISS-002` — `selectSourceMediaSample` lacks request-generation increment and emits `"Loading…"` status mismatched with `"Requesting"` UI check
- **Primary Classification:** `CONFIRMED_SOFTWARE_DEFECT`
- **Secondary Classifications:** None
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [VIPDesktopApp.swift#L2779-L2790](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L2779-L2790)
  - [LibraryWorkspaceViews.swift#L86](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift#L86)
- **Blob Identity:** `VIPDesktopApp.swift` = `35a8b101f3854b952fac9a748df1ccb036f64992`; `LibraryWorkspaceViews.swift` = `a403239de309cd6c992eb1a6983ab40914cfbd82`
- **Relevant Interface:** `DiscoveryModel.selectSourceMediaSample(_:for:)`
- **Verified Facts:** Unlike `selectLibrarySource` (`line 2765`), `selectSourceMediaSample` does not increment `sourceMediaRequestGeneration`, passing the same generation token to concurrent `loadSourceMediaImage` tasks. Line 2784 sets `sourceMediaStatus = "Loading source sample at PTS …"`, while `LibraryWorkspaceViews.swift:86` checks `hasPrefix("Requesting")`.
- **Root Cause:** Omitted generation increment and string-based loading state coupling.
- **Alternative Explanations:** None.
- **Known Uncertainty:** None on code path; visual spinner behavior unexecuted.
- **User-Facing Impact:** Rapid source-sample navigation can render an out-of-order stale frame under the newer PTS label, and the loading indicator fails to activate.
- **Affected Subsystems:** macOS Native Library UI (`DiscoveryModel`, `LibraryWorkspaceViews`).
- **Dependencies:** None.
- **Blocks First Usable App:** Yes (source PTS/frame accuracy).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Increment `sourceMediaRequestGeneration &+= 1` at the start of `selectSourceMediaSample` and replace string-prefix checks with an explicit `Bool`/enum loading state (or align prefix).
- **Proposed Verification Method:** Swift unit test issuing two out-of-order `selectSourceMediaSample` responses and asserting the older response is discarded and loading state toggles cleanly.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Fix alongside `ISS-001`.

---

### `ISS-003` — Unbounded `CGImage` retention in `sourceMediaImages` and `BridgeSource.id` missing `stream_index`
- **Primary Classification:** `CONFIRMED_SOFTWARE_DEFECT`
- **Secondary Classifications:** None
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [VIPDesktopApp.swift#L725](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L725), [L1415](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L1415), [L2770](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L2770)
  - [MediaImageCache.swift#L123](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/MediaImageCache.swift#L123), [L247-L252](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/MediaImageCache.swift#L247-L252)
- **Blob Identity:** `VIPDesktopApp.swift` = `35a8b101f3854b952fac9a748df1ccb036f64992`; `MediaImageCache.swift` = `3b14dc64f119b722351ccd2457abcdba8d75b925`
- **Relevant Interface:** `DiscoveryModel.sourceMediaImages`, `BridgeSource.id`, `MediaImageCache`
- **Verified Facts:** `selectLibrarySource` (`line 2770`) clears only `sourceMediaImages[source.id] = nil`, never evicting prior sources from the dictionary. Decoded `CGImage` instances therefore remain strongly referenced outside `MediaImageCache`'s 32 MiB accounting. `BridgeSource.id` (`line 725`) is `occurrence_id ?? revision_id`, omitting `stream_index`.
- **Root Cause:** Duplicated image retention in `DiscoveryModel` dictionaries outside `MediaImageCache`, and incomplete source identity key.
- **Alternative Explanations:** None.
- **Known Uncertainty:** Exact memory growth depends on library size (unmeasured at runtime).
- **User-Facing Impact:** Unbounded RAM growth while browsing a large personal library; image/sample collisions on multi-stream files.
- **Affected Subsystems:** macOS Native Library UI, `MediaImageCache`.
- **Dependencies:** None.
- **Blocks First Usable App:** Yes (memory stability on real libraries).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Store only the currently selected source image (or read directly from `MediaImageCache` by cache key) instead of an unbounded `[String: CGImage]` dictionary, and key source media maps by `source.presentationIdentity` (including `stream_index`).
- **Proposed Verification Method:** Unit test selecting N sources sequentially and asserting retained `CGImage` count stays bounded (≤ 1 selected or within cache budget) and two streams on one revision do not collide.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Fix alongside `ISS-001` and `ISS-002`.

---

### `ISS-004` — Empty-state `B->C->B` ABA status freeze (`T6-P3-EMPTY-ABA-STATUS`)
- **Primary Classification:** `CONFIRMED_SOFTWARE_DEFECT`
- **Secondary Classifications:** None
- **Severity:** Low
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [VIPDesktopApp.swift#L286-L288](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L286-L288), [L1620-L1634](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L1620-L1634)
- **Blob Identity:** `35a8b101f3854b952fac9a748df1ccb036f64992`
- **Relevant Interface:** `DiscoveryModel` query-context state transitions
- **Verified Facts:** Returning to a previously visited query identity after an empty-state transition does not always reset derived status text.
- **Root Cause:** State equality check ignores monotonic search generation on empty results.
- **Alternative Explanations:** None.
- **Known Uncertainty:** Minor UI polish impact.
- **User-Facing Impact:** Confusing stale status text after back-and-forth empty searches.
- **Affected Subsystems:** macOS Native Discover UI.
- **Dependencies:** None.
- **Blocks First Usable App:** No (cosmetic).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Tie status updates to a monotonic search-generation counter rather than query string equality alone.
- **Proposed Verification Method:** Swift unit test performing `B -> C (empty) -> B` and verifying status resets cleanly.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Fix in the same T6 cleanup commit.

---

### `ISS-005` — `O(N)` `media_catalog` scan per source selection and discarded `geometry`
- **Primary Classification:** `CONFIRMED_SOFTWARE_DEFECT`
- **Secondary Classifications:** `CONFIRMED_INTEGRATION_DEFECT`
- **Severity:** Low
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [VIPDesktopApp.swift#L2803-L2821](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L2803-L2821)
- **Blob Identity:** `35a8b101f3854b952fac9a748df1ccb036f64992`
- **Relevant Interface:** `DiscoveryModel.requestSourceMedia(for:)`
- **Verified Facts:** Each source selection requests/scans `media_catalog` linearly to find the matching source entry and discards `geometry` metadata.
- **Root Cause:** Missing catalog lookup index or direct source-scoped query.
- **Alternative Explanations:** Acceptable for small synthetic fixtures, degrades on large personal libraries.
- **Known Uncertainty:** Exact latency on large libraries unmeasured.
- **User-Facing Impact:** Slower source preview switching as library grows; source dimensions unavailable in UI.
- **Affected Subsystems:** macOS Native Library UI, Bridge `media_catalog`.
- **Dependencies:** None.
- **Blocks First Usable App:** No (performance/polish).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Cache catalog entries by `SourceKey` for the active catalog revision and retain `geometry` on the selected source state.
- **Proposed Verification Method:** Unit test verifying single catalog lookup and preserved `geometry` display.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Fix after `ISS-001`–`ISS-004` or during T9 polish.

---

### `ISS-006` — Ordinary Bridge CLI cannot start media presentation (only 300s 1-source/1-window synthetic test issuer exists)
- **Primary Classification:** `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP`
- **Secondary Classifications:** `GOVERNANCE_OR_PROCESS_BLOCKER`
- **Severity:** Critical
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [bridge.py#L1090-L1106](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/bridge.py#L1090-L1106), [L1332](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/bridge.py#L1332)
  - [media_presentation.py#L25-L27](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/media_presentation.py#L25-L27), [L70-L163](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/media_presentation.py#L70-L163)
- **Blob Identity:** `bridge.py` = `60ad959ee1843243fb58318c8abdd640166cedd3`; `media_presentation.py` = `730ac633c48d5947180989489058262c11b4bc22`
- **Relevant Interface:** `vip_fvs.bridge.main()`, `_load_media_presentation_startup()`, `_issue_synthetic_fixture_authority_for_test()`
- **Verified Facts:** `bridge.main()` calls `_build_server(args)` without `media_presentation_authority`. `_load_media_presentation_startup` raises `MEDIA_AUTHORITY_UNVERIFIED` whenever `authority is None`. The sole issuer in the codebase is `_issue_synthetic_fixture_authority_for_test`, hard-coded to `qualification_mode == "SYNTHETIC"`, 1 inventory entry, 1 window, 1 catalog entry, and `expires_at <= time.time() + 300`.
- **Root Cause:** Production/local-library startup authority was deferred while test-only process-local authority (`_AUTHORITY_SEAL`) was enforced unconditionally on the CLI path.
- **Alternative Explanations:** Intentionally held pending Gate/authority design—but this directly prevents the app from displaying media in ordinary use.
- **Known Uncertainty:** Exact Owner policy for local personal-library root declaration (config file vs CLI args).
- **User-Facing Impact:** **Complete inability** for the real macOS app to launch the Bridge with visual media enabled.
- **Affected Subsystems:** Python Bridge, Media Presentation, macOS Desktop App.
- **Dependencies:** Blocks usable app and A17-F; does NOT block T6 Swift bugfixes (`ISS-001`–`ISS-005`) or synthetic qualification via `pythonPath` wrapper (`ISS-009`).
- **Blocks First Usable App:** **Yes (Primary Technical Blocker).**
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Add an explicit local-library media-presentation configuration loader in `bridge.py` / `media_presentation.py` validated via `O_NOFOLLOW` + `(st_dev, st_ino)` root pinning, SHA-256 config/artifact digests, and read-only source checks—without requiring a 300s test-only process-local `_AUTHORITY_SEAL`. Keep synthetic test mode separate.
- **Proposed Verification Method:** Python unit + subprocess stdio tests starting `python -m vip_fvs.bridge` against a validated local fixture config, serving `media_catalog`, `media_manifest`, and `media_image`, and rejecting symlinked/mismatched-SHA configs.
- **Estimated Relative Effort:** Medium (M).
- **Recommended Disposition:** Authorize and implement in parallel with T6 Swift fixes.

---

### `ISS-007` — T7 cached source overview lacks live frame-preparation / derivative admission authority
- **Primary Classification:** `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP`
- **Secondary Classifications:** None
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [bridge.py#L588-L604](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/bridge.py#L588-L604)
  - [2026-12-15-D6-NATIVE-VISUAL-MEDIA-IMPLEMENTATION-PLAN.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/b2288d3190894082438e85f2d9122828a0ad1894/docs/product-research/vip-ui-04/2026-12-15-D6-NATIVE-VISUAL-MEDIA-IMPLEMENTATION-PLAN.md)
- **Blob Identity:** `bridge.py` = `60ad959ee1843243fb58318c8abdd640166cedd3`; Plan = `b42675e9e0b06d3aa6c09166fe8f810444e6159b`
- **Relevant Interface:** `media_prepare`, T7 source overview preparation
- **Verified Facts:** T7 (`281062bd5`) supports reading pre-existing cached overviews but cannot invoke FFmpeg on-demand to prepare uncached source thumbnails/frames inside the Bridge.
- **Root Cause:** On-demand FFmpeg derivative generation was intentionally separated from read-only presentation.
- **Alternative Explanations:** Offline pre-preparation via CLI before opening the app is a viable first-version workflow.
- **Known Uncertainty:** Whether the Owner needs on-demand in-app thumbnail generation for v1 or accepts pre-prepared local indexes.
- **User-Facing Impact:** Unprepared sources show placeholder/unavailable state until pre-indexed offline.
- **Affected Subsystems:** Python Bridge, T7 Source Overview.
- **Dependencies:** Depends on `ISS-006` for media presentation startup; independent of T6 Swift fixes.
- **Blocks First Usable App:** **No** (deferrable if offline preparation runs during indexing).
- **Blocks Protected/Optional Only:** Optional for v1 if offline index preparation produces overview derivatives.
- **Simplest Credible Remediation:** Defer in-app on-demand `media_prepare` to post-v1; ensure the offline indexing step generates overview derivatives.
- **Proposed Verification Method:** Confirm pre-prepared fixture renders in Library view without `media_prepare`.
- **Estimated Relative Effort:** Medium-Large (M-L) if built; Zero if deferred to post-v1.
- **Recommended Disposition:** Defer for first usable version.

---

### `ISS-008` — T9 Bridge RPC methods (`media_status`, `collection_*_window`, `RETAINED_WINDOW`) not yet wired in `bridge.py`
- **Primary Classification:** `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP`
- **Secondary Classifications:** None
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [bridge.py#L55](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/bridge.py#L55), [L588-L604](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/bridge.py#L588-L604)
  - [collections.py#L17](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/collections.py#L17), [L109-L154](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/collections.py#L109-L154)
- **Blob Identity:** `bridge.py` = `60ad959ee1843243fb58318c8abdd640166cedd3`; `collections.py` = `976eb66b9c7bb4419ba869356236a21b6e36b895`
- **Relevant Interface:** `BridgeServer` RPC dispatcher, `CollectionStore`
- **Verified Facts:** T8 SQLite v2 `CollectionStore` (`window_references` table and methods) is already implemented and tested on D6 (`dc758353`), but `bridge.py` does not yet expose `collection_add_window`, `collection_list_references`, `collection_remove_window`, `media_status`, or `RETAINED_WINDOW` resolution.
- **Root Cause:** T9 was artificially serialized behind T6 GUI operational qualification (`ISS-017`).
- **Alternative Explanations:** None.
- **Known Uncertainty:** `desktop_workspace.py` interaction should be checked before wiring.
- **User-Facing Impact:** Users cannot save or revisit discovered moments/windows in collections from the native app.
- **Affected Subsystems:** Python Bridge, Collections, Native UI.
- **Dependencies:** T8 `CollectionStore` is already complete on `dc758353`. **No dependency on T6 GUI screenshots.**
- **Blocks First Usable App:** Yes (if saving moments is in v1 scope; optional if read-only discovery is v0.9).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Wire thin JSON-RPC handlers in `bridge.py` delegating to existing `CollectionStore` methods, plus Python unit tests.
- **Proposed Verification Method:** Python unit + stdio RPC round-trip tests for add/list/remove window references and `media_status`.
- **Estimated Relative Effort:** Small-Medium (S-M).
- **Recommended Disposition:** Start in parallel immediately once authorized.

---

### `ISS-009` — No external `pythonPath` child-local synthetic qualification launcher exists yet
- **Primary Classification:** `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP`
- **Secondary Classifications:** `TEST_OR_EVIDENCE_GAP`
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [VIPDesktopApp.swift#L138-L209](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L138-L209)
  - [BridgeTransport.swift#L217-L220](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/BridgeTransport.swift#L217-L220)
- **Blob Identity:** `VIPDesktopApp.swift` = `35a8b101f3854b952fac9a748df1ccb036f64992`; `BridgeTransport.swift` = `ab4b5758c0731c7e2f1415cdd15b81bcb2d53fcf`
- **Relevant Interface:** `BridgeStartupSettings.pythonPath`, `BridgeProcessController`
- **Verified Facts:** `BridgeTransport.swift:217-220` spawns `settings.pythonPath` directly with `["-m", "vip_fvs.bridge", ...]`. No test-only wrapper script currently leverages this seam to issue child-local synthetic authority and invoke `_build_server` + `run_stdio`.
- **Root Cause:** Earlier A17-W attempts passed external files (failing in-process authority checks, RUL-059) instead of using the existing `pythonPath` seam.
- **Alternative Explanations:** Once `ISS-006` provides ordinary local startup, synthetic qualification can use either the `pythonPath` wrapper (zero prod changes) or the new local startup path.
- **Known Uncertainty:** Needs one runtime execution to verify macOS executable permissions and `sys.argv` forwarding.
- **User-Facing Impact:** None directly; unblocks local-native A17-W qualification without Parallels.
- **Affected Subsystems:** Qualification harness / test tooling.
- **Dependencies:** Unblocks `ISS-011`.
- **Blocks First Usable App:** No (qualification tooling only).
- **Blocks Protected/Optional Only:** Qualification only.
- **Simplest Credible Remediation:** Write a ~40-line test-only Python executable wrapper under `tests/` or temp harness that issues `_issue_synthetic_fixture_authority_for_test` inside the child process and calls `_build_server` + `run_stdio`.
- **Proposed Verification Method:** One isolated local-native run with `mktemp -d` `HOME`/`TMPDIR` and `-ApplePersistenceIgnoreState YES`.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Build immediately after Owner lifts VM hold.

---

### `ISS-010` — Two unmounted dead SwiftUI presentation stacks remain in `apps/macos/VIPDesktop/Sources/`
- **Primary Classification:** `CONFIRMED_INTEGRATION_DEFECT`
- **Secondary Classifications:** None
- **Severity:** Low
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [MediaPresentationState.swift](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/MediaPresentationState.swift)
  - [MediaPresentationViews.swift](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/MediaPresentationViews.swift)
  - [PersonalLocalDiscoveryModel.swift](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift)
  - [VIPDesktopApp.swift#L2017](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift#L2017)
- **Blob Identity:** `MediaPresentationState.swift` = `126ef8d4e580f215fecfce95343f25414a2b6fe8`; `MediaPresentationViews.swift` = `d1e0a21d03f61dadbb11c93710478f02d371707a`
- **Relevant Interface:** `MediaPresentationState`, `MediaPresentationViews`, `PersonalLocalDiscoveryView`, `PersonalLocalDiscoveryModel`
- **Verified Facts:** Static grep across `apps/macos/VIPDesktop/Sources/` shows neither `MediaPresentationState`/`MediaPresentationViews` nor `PersonalLocalDiscoveryView`/`PersonalLocalDiscoveryModel` is mounted by `VIPDesktopApp` (only static helper `validatedPlaybackURL` is called at `VIPDesktopApp.swift:2017`). Yet dedicated test suites still test these unmounted types, inflating perceived coverage.
- **Root Cause:** Incremental prototype layering without deleting superseded view/model layers when `DiscoveryModel` became the mounted root.
- **Alternative Explanations:** Retained as reference components, but undocumented as inactive.
- **Known Uncertainty:** None.
- **User-Facing Impact:** None directly; causes developer/reviewer confusion and inflated test-count illusions.
- **Affected Subsystems:** macOS Native UI target & test suite.
- **Dependencies:** None.
- **Blocks First Usable App:** No.
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Extract `validatedPlaybackURL` into a small utility and delete/archive the unmounted view/model files and their dead tests.
- **Proposed Verification Method:** `swift build` + `swift test` after removal.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Clean up after T6 integration + `ISS-001`–`ISS-004` fixes.

---

### `ISS-011` — Missing compliant runtime qualification evidence for A17-S (current build), A17-W, and A17-F
- **Primary Classification:** `TEST_OR_EVIDENCE_GAP`
- **Secondary Classifications:** None
- **Severity:** High
- **Evidence Strength:** High (`HISTORICAL_EXECUTOR_RECEIPT` + `DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [PROGRESS.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/.orchestration/goals/VIP-UI04-D6-20261215/PROGRESS.md)
- **Blob Identity:** `1c7dbffa1ba2bc0972d3684beff12754daf6cbe3`
- **Relevant Interface:** A17-S (source visual), A17-W (window visual), A17-F (full local media startup)
- **Verified Facts:** A17-S was reported on an earlier build predating RUL-061/063/065 without durable screenshot/binary provenance. A17-W has zero compliant runs (RUL-059 failed). A17-F is blocked by `ISS-006`.
- **Root Cause:** `ISS-006`, `ISS-009`, and `ISS-017`.
- **Alternative Explanations:** None.
- **Known Uncertainty:** Actual mounted SwiftUI runtime behavior is `NOT_OBSERVED` on `59de7885`.
- **User-Facing Impact:** Unverified end-to-end visual rendering.
- **Affected Subsystems:** Qualification / Acceptance.
- **Dependencies:** Depends on `ISS-009` (for A17-S/W) and `ISS-006` (for A17-F).
- **Blocks First Usable App:** Blocks acceptance sign-off, not code integration.
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Execute one local-native synthetic A17-S + A17-W pass via `pythonPath` wrapper (`ISS-009`), then A17-F after `ISS-006`.
- **Proposed Verification Method:** Durable receipt bundle (PID lineage, JSON-RPC logs, manifest SHA-256, screenshots).
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Run immediately after `ISS-001`–`ISS-004` + `ISS-009`.

---

### `ISS-012` — Passing Swift test suite is 100% mocked, omits sample-selection tests, and contains an async false-confidence race
- **Primary Classification:** `TEST_OR_EVIDENCE_GAP`
- **Secondary Classifications:** None
- **Severity:** Medium
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [BridgeProcessQualificationTests.swift#L446](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Tests/VIPDesktopTests/BridgeProcessQualificationTests.swift#L446) (and lines 483, 525, 575, 601, 632, 701)
  - [MediaWorkspaceIntegrationTests.swift#L168-L182](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift#L168-L182), [L580-L600](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift#L580-L600)
- **Blob Identity:** `BridgeProcessQualificationTests.swift` = `66e895412346e532be78e1d285e112af54504d63`; `MediaWorkspaceIntegrationTests.swift` = `303ca6fa34e6e9c8c7c619370a4bdaf5abea8a6b`
- **Relevant Interface:** `BridgeProcessQualificationTests`, `MediaWorkspaceIntegrationTests`, `AcknowledgementBarrierChild`
- **Verified Facts:** All 7 real-subprocess tests skip when `PhysicalFixtureAdmission.isAdmitted(...)` is false. `AcknowledgementBarrierChild` returns only 1 sample (`sample-1`), never both `CARD` and `SELECTED`, and `geometry: NSNull()`. Zero tests invoke `selectPersonalLocalSample` or `selectSourceMediaSample`. `testSourceImageWithDifferentManifestCommitmentIsNotAdmitted` (`line 593`) polls only until `media_image` enters `writeRequest`, before async decode/rejection finishes—allowing `XCTAssertNil` (`line 598`) to pass vacuously.
- **Root Cause:** Test harness optimized for fast mocked assertions without deterministic completion barriers or multi-sample fixtures.
- **Alternative Explanations:** None.
- **Known Uncertainty:** None.
- **User-Facing Impact:** False confidence that allowed `ISS-001` and `ISS-002` to ship undetected.
- **Affected Subsystems:** Swift Test Suite.
- **Dependencies:** Should be updated alongside `ISS-001`–`ISS-004`.
- **Blocks First Usable App:** No.
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Add deterministic completion awaiting in `testSourceImageWithDifferentManifestCommitmentIsNotAdmitted`, expand `AcknowledgementBarrierChild` to 2+ samples (`CARD` + `SELECTED`), and add RED→GREEN tests for `ISS-001`–`ISS-004`.
- **Proposed Verification Method:** Run `swift test` after fixes.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Fix with `ISS-001`–`ISS-004`.

---

### `ISS-013` — Historical Swift test-count reporting discrepancy (`250 passed, 7 skipped` vs 250 total / 243 passed)
- **Primary Classification:** `TEST_OR_EVIDENCE_GAP`
- **Secondary Classifications:** None
- **Severity:** Low
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION` vs `HISTORICAL_EXECUTOR_RECEIPT`)
- **Commit & Source Location:**
  - [PROGRESS.md#L296](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/.orchestration/goals/VIP-UI04-D6-20261215/PROGRESS.md#L296)
  - `apps/macos/VIPDesktop/Tests/` at `59de7885`
- **Blob Identity:** `PROGRESS.md` = `1c7dbffa1ba2bc0972d3684beff12754daf6cbe3`
- **Relevant Interface:** Test reporting in goal ledger
- **Verified Facts:** `grep -rnE "^\s*func test[A-Za-z0-9_]+\(" apps/macos/VIPDesktop/Tests/ | wc -l` = **250** (0 `@Test` macros), with 7 `XCTSkip`s in `BridgeProcessQualificationTests.swift`. Therefore 250 executed = **243 passed + 7 skipped**, not 250 passed + 7 skipped.
- **Root Cause:** XCTest reports "Executed 250 tests, with 7 tests skipped and 0 failures", which was misread as 250 passed + 7 skipped.
- **Alternative Explanations:** None.
- **Known Uncertainty:** None.
- **User-Facing Impact:** None; documentation accuracy only.
- **Affected Subsystems:** Orchestration receipts.
- **Dependencies:** None.
- **Blocks First Usable App:** No.
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Record raw XCTest summary lines verbatim in future receipts.
- **Proposed Verification Method:** Next `swift test` output.
- **Estimated Relative Effort:** Trivial.
- **Recommended Disposition:** Document correction; no code change needed.

---

### `ISS-014` — Manifest page identity tests check `offset` mismatch but omit `limit` mismatch
- **Primary Classification:** `TEST_OR_EVIDENCE_GAP`
- **Secondary Classifications:** None
- **Severity:** Low
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [MediaWorkspaceIntegrationTests.swift#L553](https://github.com/Centaurioun/video-intelligence-pipeline/blob/59de7885fadcdb4474267c8ed920289ad856c031/apps/macos/VIPDesktop/Tests/VIPDesktopTests/MediaWorkspaceIntegrationTests.swift#L553)
- **Blob Identity:** `303ca6fa34e6e9c8c7c619370a4bdaf5abea8a6b`
- **Relevant Interface:** `DiscoveryModel` manifest page identity verification
- **Verified Facts:** Production code checks both `limit` and `offset` (`VIPDesktopApp.swift:1934-1965, 2832-2877`), but test coverage exercises only `offset` mismatch.
- **Root Cause:** Incomplete negative-test matrix.
- **Alternative Explanations:** None.
- **Known Uncertainty:** None.
- **User-Facing Impact:** None currently (production check exists).
- **Affected Subsystems:** Swift Test Suite.
- **Dependencies:** None.
- **Blocks First Usable App:** No.
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Add a 10-line negative test for `limit` mismatch.
- **Proposed Verification Method:** `swift test`.
- **Estimated Relative Effort:** Trivial.
- **Recommended Disposition:** Add during `ISS-012` test cleanup.

---

### `ISS-015` — Host disk/Parallels incompatibility blocks the proposed macOS 27 VM path
- **Primary Classification:** `ENVIRONMENT_OR_TOOLING_BLOCKER`
- **Secondary Classifications:** `GOVERNANCE_OR_PROCESS_BLOCKER`
- **Severity:** High *(only if VM path is kept; **Obsolete** once VM hold is lifted)*
- **Evidence Strength:** High (`HISTORICAL_EXECUTOR_RECEIPT`)
- **Commit & Source Location:**
  - [PROGRESS.md#L364-L375](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/.orchestration/goals/VIP-UI04-D6-20261215/PROGRESS.md#L364-L375)
- **Blob Identity:** `1c7dbffa1ba2bc0972d3684beff12754daf6cbe3`
- **Relevant Interface:** Host macOS `27.0.1`, Parallels `26.4.0`, 39 GiB free SSD, 24 GiB RAM
- **Verified Facts:** Parallels 26 requires upgrade to 27 for macOS 27 guest, and default 60 GB virtual disk exceeds the 39 GiB free space on the host SSD with no external drive attached.
- **Root Cause:** Selecting a hypervisor VM for synthetic-only UI tests.
- **Alternative Explanations:** None.
- **Known Uncertainty:** None.
- **User-Facing Impact:** Halts all D6 progress while VM path remains mandated.
- **Affected Subsystems:** Qualification environment.
- **Dependencies:** Rendered irrelevant by adopting `ISS-009` local-native isolation.
- **Blocks First Usable App:** Only while VM path is required (`ISS-017`).
- **Blocks Protected/Optional Only:** Qualification only.
- **Simplest Credible Remediation:** Cancel the Parallels VM path and use local-native isolation (`ISS-009`).
- **Proposed Verification Method:** Owner decision + local-native qualification run.
- **Estimated Relative Effort:** Zero (policy cancellation).
- **Recommended Disposition:** Close as obsolete upon Owner approval of local-native qualification.

---

### `ISS-016` — Restricted `remote.origin.fetch` refspec and 381 accumulated local git worktrees
- **Primary Classification:** `ENVIRONMENT_OR_TOOLING_BLOCKER`
- **Secondary Classifications:** `GOVERNANCE_OR_PROCESS_BLOCKER`
- **Severity:** Low
- **Evidence Strength:** High (`VERIFIED_GIT_IDENTITY`)
- **Commit & Source Location:** Local repo `.git/config` (`remote.origin.fetch = +refs/heads/codex/vip07-evidence-first-discovery:refs/remotes/origin/codex/vip07-evidence-first-discovery`) and `git worktree list` (381 entries).
- **Blob Identity:** N/A (local git configuration).
- **Relevant Interface:** Git fetch / worktree management.
- **Verified Facts:** `git fetch origin` silently skips all branches except `codex/vip07-evidence-first-discovery`, causing stale `origin/*` refs and repeated verification overhead. 381 local worktrees clutter disk and branch namespace.
- **Root Cause:** Historical single-branch fetch restriction and unpruned agent worktrees.
- **Alternative Explanations:** None.
- **Known Uncertainty:** Which of the 381 worktrees contain uncommitted historical evidence (must check before pruning).
- **User-Facing Impact:** None directly; slows engineering and causes stale-ref confusion.
- **Affected Subsystems:** Developer / Orchestrator tooling.
- **Dependencies:** None.
- **Blocks First Usable App:** No.
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Restore standard refspec `+refs/heads/*:refs/remotes/origin/*` (after Owner/admin approval) and prune verified-clean obsolete worktrees.
- **Proposed Verification Method:** `git fetch --prune origin` and `git worktree list | wc -l`.
- **Estimated Relative Effort:** Small (S).
- **Recommended Disposition:** Schedule as low-priority housekeeping; do not block critical path.

---

### `ISS-017` — Disproportionate governance hold: Parallels VM mandate, blocked zero-conflict T6 integration, and artificial T9 serialization
- **Primary Classification:** `GOVERNANCE_OR_PROCESS_BLOCKER`
- **Secondary Classifications:** None
- **Severity:** Critical
- **Evidence Strength:** High (`VERIFIED_GIT_IDENTITY` + `HISTORICAL_EXECUTOR_RECEIPT` + `DOCUMENTED_REQUIREMENT`)
- **Commit & Source Location:**
  - [PROGRESS.md#L196-L205](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/.orchestration/goals/VIP-UI04-D6-20261215/PROGRESS.md#L196-L205), [L364-L375](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/.orchestration/goals/VIP-UI04-D6-20261215/PROGRESS.md#L364-L375)
  - [2026-12-15-D6-NATIVE-VISUAL-MEDIA-IMPLEMENTATION-PLAN.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/b2288d3190894082438e85f2d9122828a0ad1894/docs/product-research/vip-ui-04/2026-12-15-D6-NATIVE-VISUAL-MEDIA-IMPLEMENTATION-PLAN.md)
- **Blob Identity:** `PROGRESS.md` = `1c7dbffa1ba2bc0972d3684beff12754daf6cbe3`
- **Relevant Interface:** D6 Orchestration & Acceptance Policy (`RUL-059`–`RUL-073`)
- **Verified Facts:** T6 (`59de7885`) and D6 (`dc758353`) have 0 overlapping files. T8 (`collections.py`) is already on D6. Yet code integration of T6 and Python T9 work (`ISS-008`) are frozen pending a Parallels macOS 27 VM (`ISS-015`) triggered by AppKit `NSPersistentUIManager` logs (`ISS-021`).
- **Root Cause:** Conflation of (a) reversible code integration with operational acceptance, (b) synthetic UI testing with protected real-media security, and (c) AppKit boilerplate with VIP state contamination.
- **Alternative Explanations:** High-caution governance intended to protect real media—but applied to synthetic-only code lanes.
- **Known Uncertainty:** Requires explicit Owner decision to lift.
- **User-Facing Impact:** Complete project stall; zero forward progress on usable application.
- **Affected Subsystems:** Entire D6–T10 delivery pipeline.
- **Dependencies:** Blocks all downstream recovery work until Owner decision.
- **Blocks First Usable App:** **Yes (Primary Process Blocker).**
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Owner cancels VM mandate, authorizes local-native synthetic qualification (`ISS-009`), separates `CODE_INTEGRATED_OPERATIONAL_QUALIFICATION_PENDING` from operational acceptance, and unblocks parallel T6 fixes + `ISS-006` + T9 Bridge wiring (`ISS-008`).
- **Proposed Verification Method:** Owner decision record.
- **Estimated Relative Effort:** Immediate (Owner decision).
- **Recommended Disposition:** **First action required.**

---

### `ISS-018` — Overengineered process-local Python authority seal (`_AUTHORITY_SEAL` / `_ISSUED_AUTHORITIES`) provides no OS boundary while obstructing local operation
- **Primary Classification:** `GOVERNANCE_OR_PROCESS_BLOCKER`
- **Secondary Classifications:** `CONFIRMED_ARCHITECTURAL_CAPABILITY_GAP`
- **Severity:** High
- **Evidence Strength:** High (`DIRECT_SOURCE_INSPECTION`)
- **Commit & Source Location:**
  - [media_presentation.py#L25-L27](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/media_presentation.py#L25-L27), [L125-L129](https://github.com/Centaurioun/video-intelligence-pipeline/blob/dc7583533c5f258a9bf98bb52590a00da189ea43/src/vip_fvs/media_presentation.py#L125-L129)
- **Blob Identity:** `730ac633c48d5947180989489058262c11b4bc22`
- **Relevant Interface:** `_AUTHORITY_SEAL`, `_ISSUED_AUTHORITIES`, `VerifiedMediaPresentationAuthority`
- **Verified Facts:** `_AUTHORITY_SEAL = object()` and `_ISSUED_AUTHORITIES` weakref dict live inside Python process memory alongside the code they purport to gate. Any code executing in the Bridge process can import or bypass process-local objects; meanwhile, legitimate CLI/app invocations cannot pass an in-memory Python object across `execve`.
- **Root Cause:** Attempting to enforce an authorization boundary using a Python in-process singleton across a subprocess (`execve`) boundary.
- **Alternative Explanations:** Useful only as a unit-test anti-forgery guard inside a single Python test runner, not as an IPC or OS security boundary.
- **Known Uncertainty:** None.
- **User-Facing Impact:** Directly causes `ISS-006` and forced RUL-059's failed external-file launch.
- **Affected Subsystems:** Python Bridge, Media Presentation.
- **Dependencies:** Resolved together with `ISS-006`.
- **Blocks First Usable App:** Yes (via `ISS-006`).
- **Blocks Protected/Optional Only:** No.
- **Simplest Credible Remediation:** Replace the process-local seal for ordinary local library startup with validated local config + `O_NOFOLLOW` + `(st_dev, st_ino)` root pinning + SHA-256 integrity checks.
- **Proposed Verification Method:** Subprocess Bridge startup tests (positive + negative symlink/digest tampering controls).
- **Estimated Relative Effort:** Included in `ISS-006` (Medium).
- **Recommended Disposition:** Simplify during `ISS-006`.

---

## 3. Non-Active Classifications (Deferred, Unverified Risk, Resolved Historical)

### Deferred Product Capabilities (`2`)
- **`ISS-019` (`DEFERRED_PRODUCT_CAPABILITY`, Low):** Post-UI-04 MCP server parity for visual media/collections. Explicitly out of D6 scope (`PRODUCT.md`, `R164`). Does not block first usable desktop app.
- **`ISS-020` (`DEFERRED_PRODUCT_CAPABILITY`, Low):** Parked automated cutting, montage, Reels generation, NLE timeline, rendering, media export, and output QC (`AGENTS.md` 2026-12-01 Owner override). Preserved, not active.

### Unverified Risk or Hypothesis (`1`)
- **`ISS-021` (`UNVERIFIED_RISK_OR_HYPOTHESIS`, Low):** Residual unknowns from historical RUL-059/060 invalid launches (`PID 56066`, `PID 56730`, `PROGRESS.md:196-205, 309`). Zero evidence of protected archive access, model execution, DB mutation, credential exposure, or continuing processes. `NSPersistentUIManager` logs are explained by standard AppKit window restoration (zero VIP persistence APIs in `VIPDesktop/Sources/`). **Disposition:** Document as unresolved historical execution error; do not block prospective isolated local testing.

### Resolved Historical Issues (`3`)
- **`ISS-022` (`RESOLVED_HISTORICAL_ISSUE`):** RUL-061 (`A15` source geometry `1920x1080` / `3840x2160` / `null` vs 1M-pixel derivative cap) — verified fixed in `BridgeContracts.swift` at `59de7885` (`15331a936a4d33f13f3ab11960ae25262c763157`).
- **`ISS-023` (`RESOLVED_HISTORICAL_ISSUE`):** RUL-063 (P2 stale ACK / search context invalidation) — verified fixed in `VIPDesktopApp.swift:1610-1618` at `59de7885`.
- **`ISS-024` (`RESOLVED_HISTORICAL_ISSUE`):** RUL-065 (live-eligibility separation on `selectPersonalLocalHit` + manifest-to-image commitment correlation) — verified fixed in `VIPDesktopApp.swift:1722, 1748-1749, 1934-1965, 2832-2877` at `59de7885` (adjacent unpatched entrypoints tracked separately as `ISS-001` and `ISS-002`).
