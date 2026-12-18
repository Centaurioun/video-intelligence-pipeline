# BOOST-02 — Canonical Real Discovery Journey: Architecture & Engineering Decision

**Status:** OWNER-REQUESTED STATIC ANALYSIS ONLY; proposal, not operational release.  
**Date:** 2026-12-18  
**Repository:** `Centaurioun/video-intelligence-pipeline`  
**Mission:** `BOOST-02-CANONICAL-SEARCH-JOURNEY.md` (under `BOOST-CAMPAIGN.md`)

## Pinned Reference Points & Evidence Legend

| Reference | Exact SHA | Scope / Role |
|---|---|---|
| Brief commit | `a1842f78408c8858454b9d707caf5174b7f62c07` | `BOOST-CAMPAIGN.md` & `BOOST-02-CANONICAL-SEARCH-JOURNEY.md` |
| Canonical `main` | `4dda87bdc4e90d2b30cfb23280e91827d7b2ae50` | Preserved root `main` (includes `docs/superpowers/plans/2026-12-17-vip-discovery-finish.md`) |
| Swarm PR #383 head | `2c724b8ff031b154d626f8ad6e7c3015c1661a06` | Swarm audit reports (`F-01`/`F-02`/`F-04`, `R1`/`R3`/`R4`) |
| F23 product ref | `50589cf5bd56f240ad3303724a958ee94f9c6858` | Underlying product composition (local-only) |
| F23 accepted successor | `78246b60a6dfa66eeadee02918872b866e5f2568` | F23 docs-only delta over `50589cf5`; identical product/test blobs (local-only) |
| Remote engineering ref | `f0f2238a063a93f9da214907b0abcf28aef00896` | On `origin`; contains `src/vip_fvs/mcp_server.py` (`d9b391da`) & 6 MCP tests |
| Local E11 ref | `33cd0c270d1a0aa05ad8fd586675e0eadfd1263d` | `codex/vipfin26-e11-20261217` (local-only) |
| Local E12 ref | `0d7f19c0bb899ee4a38ee8d11277b425bf3208e7` | `codex/vipfin26-e12-20261217` (local-only) |

**Evidence States:**
- `VERIFIED_SOURCE`: Directly inspected in pinned Git blobs.
- `VERIFIED_RECEIPT_SCOPE`: Directly inspected in pinned planning/acceptance documents.
- `REPORTED_ONLY`: Previously reported by Owner/campaign brief; not independently executed here.
- `NOT_OBSERVED`: Runtime behavior, hardware/MPS execution, or real-media output not observed in this static mission.
- `INFERENCE`: Analytical deduction from verified source.

---

## 1. Executive Decision, Alternatives & Rejection/Reconsideration Triggers

**Selected Architecture:** **Standardize First Usable Slice on Stack B (`search_personal_local_library` / `PersonalLocalLibrarySearchExecutor`) with one shared Python transport opener and hit-DTO serializer (extending existing `src/vip_fvs/personal_local_search_transport.py`) consumed by both Desktop Bridge (`src/vip_fvs/bridge.py`) and independent MCP (`src/vip_fvs/mcp_server.py`), while isolating/deferring Stack A (`discovery_service.py` search routes) and keeping `media_presentation` optional/off by default.**

| Dimension | **Selected: Stack B (`search_personal_local_library`) + Thin Shared Adapter** | Alt 1: Adapt Stack A (`discovery_service.py` / Workspace) to Real EG2 | Alt 2: Keep Both Dual Stacks Active | Alt 3: Rewrite Unified Core |
|---|---|---|---|---|
| **Real EG2 support today** | **Already wired end-to-end** in Bridge (`50589cf5:src/vip_fvs/bridge.py:1124-1180`), MCP (`f0f2238a0:src/vip_fvs/mcp_server.py:366-427`), and Swift (`50589cf5:apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:48-65,173-175,1839`). | `cli_multi_source.py:24-25` hard-refuses real embedders (`MULTI_SOURCE_REAL_AUTHORIZATION_NOT_SUPPORTED`); `VIPDesktopApp.swift:1821-1841` omits `realEG2*`. | Doubles UX, settings, auth, and test surface; causes operator confusion (reported F12 attempt-02). | Discards 14 verified packets. |
| **Source-native timing & identity** | Returns exact `occurrence_id`, `source_revision_id`, `source_sha256`, `stream_index`, `start_pts`, `end_pts_exclusive`, `timebase_num`, `timebase_den`, `evidence_class="MATCHED"`, `binding_eligible`. | Workspace `source_playback` uses session-scoped `candidate_ref`, not `source_identity_playback(occurrence_id, source_revision_id)`. | Split result shapes (`candidates` vs `hits`) and split playback endpoints. | Must re-prove D21/D22/A12/B22 invariants. |
| **Data migration & manifest boundary** | **Zero index migration** (`cli_personal_local_library.py:20-29` produces the exact snapshot consumed by `personal_local_library_search.py`). *Caveat:* Desktop `D24` seek/playback requires Bridge `--manifest` + `--source-playback-policy` to carry C11's verified `(occurrence_id, revision_id, source_sha256, selected_stream_index)` entries. | High — requires bridging A12/A22 snapshots into legacy `multi_source_index`. | Forces maintaining two index formats. | High. |
| **API, Auth & Lifecycle** | Preserves `PersonalLocalLibrarySearchImplementationSHA256` commitment (`personal_local_library_search.py:267-269`) and TOCTOU checks (`:301,375,382`). | Must re-authorize `cli_multi_source.py` and reconcile `candidate_ref` custody. | Two separate auth/startup paths. | Full re-authorization. |
| **Engineering delta to First Usable Slice** | **Smallest:** restore `mcp_server.py` + 6 MCP tests (fixing 2 stale unit-test assertions), extend `personal_local_search_transport.py` + shared DTO, decouple `collection_add_window` hit-ack from `_media_presentation` + update `bridge.py:767-771` keyset, wire Swift `collection_add_window` + exact rational `CMTime` `AVPlayer.seek` + settings persistence + `willTerminate`. | Large: unlock real EG2 in `cli_multi_source.py`, wire `realEG2*`, reconcile `candidate_ref` vs `occurrence_id/revision_id` custody. | Highest ongoing maintenance and test cost. | Very high. |

**Rejection / Reconsideration Triggers:**
1. If `B12` Phase 1 fails with an unresolvable MPS crash in `PersonalLocalLibrarySearchExecutor`'s direct-modality loader (`DirectModalityEG2Identity`), pause real-EG2 delivery (never substitute `--fake-embedder`).
2. If `D24` cannot align Bridge `--manifest` / `--source-playback-policy` with C11's verified `(occurrence_id, source_revision_id, source_sha256, selected_stream_index)` entries, resolve manifest provisioning before opening `D24` (headless `E21` remains unaffected because MCP does not perform local playback).
3. Do **not** delete Stack A modules in First Usable Slice; isolate them behind an explicit legacy/deferred boundary so existing unit tests stay green and `terminology_catalog.py` / `multi_query.py` remain reusable.

---

## 2. Exact Call Graphs Today vs Target First-Slice Call Graph

### Call Graph 1 Today: Desktop Workspace Route (Legacy / Fake-Defaulting)
1. **UI Entry:** `VIPDesktopApp.swift:4134-4140` (`@main VIPDesktopApp` -> `DiscoveryModel(launcherArguments: CommandLine.arguments, workspacePreferenceDefaults: .standard)`). Default `discoverSearchMode = .workspace` (`:1442`).
2. **Startup Config:** `DiscoveryModel.startupSettings` (`:1821-1841`) omits `realEG2ModelRoot`, `realEG2ReceiptPath`, `expectedRealEG2ReceiptSHA256` -> `buildBridgeLaunchConfiguration` (`:145-160`) sees `usesRealEG2 == false` -> emits `--fake-embedder` (`VERIFIED_SOURCE`). Also emits `--media-presentation-config` if CLI args supplied (`:168-172`).
3. **Bridge Dispatch:** `bridge.py:1425` (`_build_server(args)`, `media_presentation_authority=None`). If `--media-presentation-config` was passed, `_load_media_presentation_startup` (`:1191-1192`) raises `MEDIA_AUTHORITY_UNVERIFIED` (exit 2). Without it, Bridge starts in `--fake-embedder` mode.
4. **Search:** `search` / `search_hybrid` / `search_video` (`bridge.py:28-40,318-325`) -> `discovery_service.py` (fake embedder; `cli_multi_source.py:24-25` refuses non-fake).
5. **Save / Seek / Playback:** `collection_add_candidate` saves `POINT`. `collection_seek_request` (`desktop_workspace.py:279-351`) resolves native timing with `source_locator == nil`. `source_playback` / `source_identity_playback` (`VIPDesktopApp.swift:2841,3727`) constructs `AVPlayer(url:)` with **0 `AVPlayer.seek`/`CMTime` calls** in `Sources/`. `LibraryWorkspaceViews.swift:161,182` (`sourcePresentation`, `sourceSampleOverview`) have **0 callers**.

### Call Graph 2 Today: Desktop Personal Local Route (Real-Capable, Incomplete Wiring)
1. **UI Entry:** Operator switches `Picker("Discover mode", selection: $model.discoverSearchMode)` (`VIPDesktopApp.swift:4265`) from `.workspace` to `.personalLocal`.
2. **Startup Config:** `PersonalLocalLibrarySearchStartupConfiguration.parse(arguments:)` (`:48-96`) parses the 6 canonical CLI flags. `DiscoveryModel.startupSettings` (`:1839`) passes `personalLocalLibrarySearchConfiguration` -> `buildBridgeLaunchConfiguration` (`:173-175`) emits all 6 flags (while simultaneously emitting `--fake-embedder` for the legacy Workspace context).
3. **Bridge Startup & Auth:** `bridge.py:1124-1180` (`_open_personal_local_library_search_from_transport_args`) validates canonical authorization record + SHA-256 + `DirectModalityEG2Identity` SHA-256 -> opens `PersonalLocalLibrarySearchSession` + `PersonalLocalLibrarySearchExecutor` (real EG2 direct-modality loader). `bridge.py:1385-1400` still requires `--manifest`, `--index-root`, `--collections-db`.
4. **Search:** `DiscoveryModel.searchPersonalLocal` (`VIPDesktopApp.swift:1948-1989`) -> Bridge `search_personal_local_library` (`bridge.py:499-508,988-1037`) -> `session.execute_authorized_query` -> `PersonalLocalLibrarySearchExecutor._execute` (`personal_local_library_search.py:254-409`):
   - Verifies implementation SHA-256 commitments (`:267-269`).
   - `_read_all(lease)` (`:301`) loads & verifies snapshot + member vectors.
   - `self._runtime_loader(**request)` (`:316`) constructs fresh real EG2 runtime (`constructor_entries = 1`).
   - `video_runtime.embed_texts((lease.query,))` (`:322`) encodes raw query only.
   - `_read_all(lease)` (`:375`) intentional TOCTOU revalidation before scoring.
   - `score_video_window_vectors` (`video_retrieval.py:80-113`) cosine inner-product; takes `ranked[:lease.top_k]` (`:398`, no threshold).
   - `_read_all(lease)` (`:382`) intentional TOCTOU revalidation before publication.
   - Bridge stages response in `self._accepted_media_hits.stage_response(...)` (`bridge.py:310-313`), which checks exact hit keyset (`:767-771`).
5. **Save / Seek / Playback (Verified Gaps):**
   - **Save WINDOW:** `bridge.py:34,585-587` implements `collection_add_window`, **BUT** (a) `BridgeContracts.swift:3-15` omits `collection_add_window` (while already including `collection_list_references` and `collection_remove_window` at `:10`), (b) `PersonalLocalDiscoveryViews.swift:61-120` has **no Save button**, and (c) **hidden Python coupling:** `bridge.py:587` calls `_accepted_media_hits.resolve_window_reference` (`:826-846`), which requires `_acknowledged` state populated ONLY by `media_accept_snapshot` (`:664-668`), which fails with `MEDIA_PRESENTATION_UNCONFIGURED` when `self._media_presentation is None` (`:660-661`).
   - **Playback:** `PersonalLocalDiscoveryModel.playOriginalSource` (`:169-193`) / `DiscoveryModel` calls `source_identity_playback(occurrence_id, source_revision_id)` -> `bridge.py:1040-1060` -> `discovery_service.py:459-467,507-535` (checks `self._context.manifest.entries`, re-reads playback policy, full-file SHA-256 hashes video) -> fail-closed Swift `validatedPlaybackURL` (`:103-114`) -> `AVPlayer(url:)` starting from `t=0` (`:186-188`).

### Call Graph 3 Today: Independent MCP (`mcp_server.py`)
- `mcp_server.py` (`d9b391da74002b227a0c07bc4b61b65ca4cff998`, **byte-identical** across remote `f0f2238a0`, local E11 `33cd0c270`, and local E12 `0d7f19c0`) is **absent from F23 (`50589cf5` / `78246b60`)**.
- It duplicates `_open_personal_local_library_search_from_transport_args` (`:366-427`; `:406` lacks `object_pairs_hook=_unique_object` present in `bridge.py:1158`), passes session+executor to `mcp_tools.build_product_handlers`, and registers read-only tool `search_personal_local_library` (`:67-69`).
- **DTO Drift:** `50589cf5:src/vip_fvs/mcp_tools.py:635-639` (from E12) emits `"source_availability": "UNKNOWN"` and `"source_availability_evidence": "NOT_OBSERVED"` on every Personal Local hit; `bridge.py:1013-1026` omits those two fields.

### Target First-Slice Call Graph
```text
[Desktop UI: Discover (.personalLocal default when configured)]
   │  Startup: persisted non-secret workspace paths (UserDefaults) + 6 canonical Personal Local flags
   │           + Bridge --manifest / --source-manifest-json aligned to C11 verified occurrences + --source-playback-policy
   │  Shutdown: NSApplication.willTerminateNotification -> synchronous bridge.stop() (replaces deinit-only)
   ▼
[Python Bridge (stdio JSONL)] ◄──shared──► [Independent MCP (stdio, GUI closed)]
   │                                              │
   └──────────► extended personal_local_search_transport.py
                   ├─► open_personal_local_library_search_from_transport_args (with _unique_object)
                   ├─► PersonalLocalLibrarySearchSession + PersonalLocalLibrarySearchExecutor (real EG2 only; never fake)
                   └─► shared canonical response serializer (search_personal_local_library DTO)
                         (bridge.py:767-771 _AcceptedMediaHits.stage_response updated to accept exact shared keyset)
   │
   ├─► Save WINDOW (Desktop only):
   │     accept_search_snapshot (decoupled from _media_presentation) -> collection_add_window(collection_id, hit)
   │     -> collections.py (SQLite) -> survives restart -> collection_list_references / collection_remove_window
   │
   └─► Two-Step Native-PTS Seek & Preview (Desktop only):
         Step 1: collection_seek_request(collection_id, selection_id)
                 -> AUTHORIZED_AT_RESOLUTION_TIME + integer (target_pts, end_pts_exclusive, timebase_num, timebase_den)
                 -> source_locator == nil (no player created on denial)
         Step 2: source_identity_playback(occurrence_id, source_revision_id) [re-reads playback policy each call]
                 -> VERIFIED + PRESERVED + AVAILABLE + source_locator
                 -> AVPlayer(url:) -> seek(to: exact rational CMTime, toleranceBefore: .zero, toleranceAfter: .zero)
                 -> observe currentTime() vs permitted [start_pts, end_pts_exclusive) interval
                 (Note: Steps 1 & 2 each invoke _resolve_source_entry_playback full-file SHA-256 hash; measure in D24/F22)
```

### Shared Interface, Contract & Routing Matrix

| Operation / Surface | Callers | Slice | Required Fields / Semantics | Response / Error / Refusal States |
|---|---|---|---|---|
| `search_personal_local_library` | Desktop Bridge & MCP | **First Usable Slice** | `query`, `top_k`; returns `query_id`, `snapshot_sha256`, `query_sha256`, `compatibility_sha256`, `hits[{rank, score, generation_id, revision_id, row_id, expected_ordinal, window_fingerprint, occurrence_id, source_revision_id, source_sha256, stream_index, start_pts, end_pts_exclusive, timebase_num, timebase_den, processor_receipt, policy, evidence_class="MATCHED", binding_eligible, source_availability, source_availability_evidence}]` | `OK`, `NO_MATCH`, `UNAVAILABLE`, `ERROR`; never substitutes fake ranking; refuses missing/tampered auth |
| `collection_create` / `collection_list` / `collection_add_window` / `collection_list_references` / `collection_remove_window` | Desktop Bridge | **First Usable Slice** | `collection_id`, `hit` (`WINDOW` with native integer PTS/timebase & `occurrence_id`/`source_revision_id`) | `COLLECTION_WINDOW_HIT_UNACKNOWLEDGED` on un-staged/tampered hit; persists across app restart |
| `collection_seek_request` | Desktop Bridge | **First Usable Slice** | `collection_id`, `selection_id` -> `AUTHORIZED_AT_RESOLUTION_TIME` + integer `(target_pts, end_pts_exclusive, timebase_num, timebase_den)` | `source_locator == nil`; `SOURCE_SEEK_UNAVAILABLE` if manifest entry missing/revoked |
| `source_identity_playback` | Desktop Bridge | **First Usable Slice** | `occurrence_id`, `source_revision_id` -> re-reads `--source-playback-policy` + full-file SHA-256 | `VERIFIED` + `PRESERVED` + `AVAILABLE` + `source_locator`; `SOURCE_PLAYBACK_UNAVAILABLE` on denial (no player created) |
| `media_status` / `media_manifest` / `media_image` | Desktop Bridge | **Deferred** (Useful Pilot) | `media_status` returns `MEDIA_PRESENTATION_UNCONFIGURED` when `--media-presentation-config` omitted | `--media-presentation-config` without authority continues to fail closed (`MEDIA_AUTHORITY_UNVERIFIED`) |
| `search` / `search_hybrid` / `search_video` / `search_video_v2` | Legacy Workspace | **Isolated / Deferred** | Marked legacy/synthetic-only in UI | Never presented as real Personal Local discovery |

### First-Slice Vertical Journeys
- **Headless MCP (`E21`, GUI closed):** Conditional on `P1 + B12 + A22 + B23`. Launch `vip-fvs-mcp` over stdio -> call `search_personal_local_library` with real query -> witness `OK` + `MATCHED` hits with native PTS/timebase + `source_availability` -> witness `NO_MATCH` / invalid-arg / stale-handle / bad-startup-flag refusals -> clean stdio exit.
- **Desktop (`D24`):** Conditional on `P1 + P2 + P3 + B12 + A22 + B23` + C11 Bridge `--manifest` alignment + Owner ruling superseding `F12` for single-owner `D24`. Launch `VIPDesktop` -> `.personalLocal` default -> `search_personal_local_library` -> Save `WINDOW` -> `Cmd+Q` (0 orphan Bridge processes) -> relaunch -> `collection_list_references` -> `collection_seek_request` -> `source_identity_playback` -> `AVPlayer.seek(to: CMTime)` -> witness `currentTime()` in `[start_pts, end_pts_exclusive)` -> witness refusal on revoked playback policy (no player created).

---

## 3. Claim / Evidence Table & Capability Gap vs Regression Table

### Claim / Evidence Table (with Corrections to Swarm)

| Claim / Topic | Evidence Ref (`ref:path:line/symbol`) | Evidence State | Assessment & Correction |
|---|---|---|---|
| `mcp_server.py` missing from F23 | `50589cf5:src/vip_fvs/` (absent) | `VERIFIED_SOURCE` | **Confirmed.** |
| Omitted MCP tests in F23 | `50589cf5:tests/vip_fvs/` vs `f0f2238a0` / `33cd0c270` / `0d7f19c0` | `VERIFIED_SOURCE` | **Swarm undercounted:** F23 omitted **6** MCP test files (`mcp_video_reference_stdio_bootstrap.py`, `test_mcp_server.py`, `test_mcp_video_reference_stdio.py`, `integration/test_personal_local_mcp.py`, `unit/test_personal_local_mcp.py`, `unit/test_mcp_tools.py`), not 2. |
| Remote vs local E11/E12 provenance | `f0f2238a0` (`origin`), `33cd0c270` (E11), `0d7f19c0` (E12) | `VERIFIED_SOURCE` | `mcp_server.py` (`d9b391da`) is **byte-identical** across all 3 refs. `test_mcp_server.py` adds 4 lines in E11 (`b51df6dcc`), and `integration/test_personal_local_mcp.py` adds 2 lines in E12 (`a6fbbdaf3`). **Unit tests `unit/test_personal_local_mcp.py:295-309` and `unit/test_mcp_tools.py:120-133` fail verbatim against `50589cf5:mcp_tools.py` (`3ee0732f`)** and must be updated in P1. |
| `mcp` SDK missing from lockfile | `50589cf5:requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` | `VERIFIED_SOURCE` | **Confirmed:** lockfile has `anyio==4.16.0`, `pydantic==2.14.4`, **no `mcp`**. Explains silent skip at `test_desktop_shared_retrieval.py:281`. |
| Desktop "always passes `--fake-embedder`" (Defect D) | `50589cf5:apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:145-175,1821-1841` | `VERIFIED_SOURCE` | **Swarm overbroad — corrected:** Workspace launch omits `realEG2*` and emits `--fake-embedder`, **but** `startupSettings:1839` passes `personalLocalLibrarySearchConfiguration` (6 flags), enabling real EG2 on `search_personal_local_library`. |
| `bridge.py:1425` `MEDIA_AUTHORITY_UNVERIFIED` (Defect A) | `50589cf5:src/vip_fvs/bridge.py:1183-1192,1425` | `VERIFIED_SOURCE` | **Nuanced:** Fail-closed only when `--media-presentation-config` is supplied; ordinary launch without that flag succeeds. Do **not** weaken the guard. |
| Hidden `collection_add_window` <-> `_media_presentation` coupling & `stage_response` keyset | `50589cf5:src/vip_fvs/bridge.py:310-313,585-587,660-668,767-771,826-846` | `VERIFIED_SOURCE` | **Missed by Swarm:** `collection_add_window` requires `_acknowledged` state populated only via `media_accept_snapshot` (blocked when `_media_presentation is None`), AND `stage_response:767-771` enforces an exact hit keyset that must be updated when adding `source_availability` / `source_availability_evidence`. |
| `source_identity_playback` & `collection_seek_request` manifest coupling + double full-file hash | `50589cf5:src/vip_fvs/bridge.py:1040-1060`, `desktop_workspace.py:325-339`, `discovery_service.py:459-467,528-533` | `VERIFIED_SOURCE` | Both operations require Bridge `--manifest` entries matching Personal Local `(occurrence_id, revision_id, source_sha256, selected_stream_index)` + `--source-playback-policy`, and each invokes `_stream_source_sha256_nofollow` on the full video file. |
| `sourcePresentation` / `sourceSampleOverview` dead code (Defect B) | `50589cf5:apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift:161,182` | `VERIFIED_SOURCE` | **Confirmed (0 callers);** defer to Media Presentation slice. |
| Missing `AVPlayer.seek` / `CMTime` & `collection_add_window` (Defect C) | `50589cf5:apps/macos/VIPDesktop/Sources/BridgeContracts.swift:3-15`, `PersonalLocalDiscoveryModel.swift:186-188`, `PersonalLocalDiscoveryViews.swift:61-120` | `VERIFIED_SOURCE` | **Deliberate D21/D22 scope exclusion, now First Usable Slice gap** (not a regression). `BridgeContracts.swift:10` already has `collection_list_references` and `collection_remove_window`; only `collection_add_window` is missing. |
| Settings persistence & shutdown (Defect E) | `50589cf5:apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:1081,4130,4138-4139,4225` | `VERIFIED_SOURCE` | **Confirmed:** `workspacePreferenceDefaults: .standard` persists UI layout prefs only (not `settingsForm` paths); 0 `willTerminate` / `NSApplicationDelegateAdaptor` hooks (relies on `deinit:4130`). `bridge.stop()` (`:1081`) is already synchronous. |
| Stack B re-reads disk 3x per query & pins implementation SHA-256 | `50589cf5:src/vip_fvs/personal_local_library_search.py:267-269,301,316-317,375,382` | `VERIFIED_SOURCE` | **Swarm misclassified:** Lines 375 and 382 are **intentional TOCTOU integrity checks**, and line 267-269 pins the file's SHA-256 against authorization records. **Drop** Swarm R4's single-read cache. |
| Stack B no-match threshold | `50589cf5:src/vip_fvs/video_retrieval.py:80-113`, `personal_local_library_search.py:398`, `4dda87bd:docs/superpowers/plans/2026-12-17-vip-discovery-finish.md:95` | `VERIFIED_SOURCE` / `VERIFIED_RECEIPT_SCOPE` | `ranked[:top_k]` has no threshold, **but** adding an arbitrary threshold violates C12 (`finish.md:95`). **Drop** arbitrary threshold from R4. |
| `preview_cache.py:148` `resolve()` before `O_NOFOLLOW` | `50589cf5:src/vip_fvs/preview_cache.py:148,156` | `VERIFIED_SOURCE` | **Confirmed security bug** — keep fix in P3. |
| `personal_local_video.py:1924` rejects negative PTS | `50589cf5:src/vip_fvs/personal_local_video.py:1924` | `VERIFIED_SOURCE` | **Confirmed media bug** (`coords["start_pts"] < 0`); downstream `HitKey`, `collections.py`, and `collection_seek_request` already allow negative PTS — keep fix in P3. |
| `A22` snapshot producer vs search consumer | `50589cf5:src/vip_fvs/cli_personal_local_library.py:20-29` | `VERIFIED_SOURCE` | Directly imports `personal_local_library_artifacts`, `personal_local_library_search`, `personal_local_library_session` — statically contract-compatible. |
| `E21` decoupled from `F12` | `50589cf5:docs/superpowers/plans/2026-12-17-vip-discovery-packets.md:92`, `4dda87bd:docs/superpowers/plans/2026-12-17-vip-discovery-finish.md:45` | `VERIFIED_RECEIPT_SCOPE` | **Confirmed:** `E21` (`Needs: VE12, VB23`) has zero dependency on `F11`, `F12`, `D22`, `D23`, or `D24`. |
| C11 8-video admission / C12 freeze / F12 attempts | `BOOST-CAMPAIGN.md`, `BOOST-02-CANONICAL-SEARCH-JOURNEY.md` | `REPORTED_ONLY` / `NOT_OBSERVED` in Git | Preserve as prior owner-reported state; do not reopen C11/C12 or inspect media. |

### Capability Gap vs Regression Classification

| Item | Classification | Basis |
|---|---|---|
| Missing `mcp_server.py` & 6 MCP tests in F23 | **Integration / Convergence Omission** | Present at `f0f2238a0` / `33cd0c270` / `0d7f19c0`, omitted in `50589cf5` |
| `mcp` SDK absent from lockfile (`test_desktop_shared_retrieval.py:281` skip) | **Environment / Lockfile Gap** | `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` |
| `collection_add_window` & `AVPlayer.seek(to: CMTime)` absent in Swift | **Deliberate D21/D22 Scope Exclusion -> First Usable Slice Gap** | D21/D22 scoped timing resolution only; now required for First Usable Slice |
| `collection_add_window` blocked when `_media_presentation is None` (`bridge.py:660-661`) | **Defect (Hidden Coupling)** | Prevents saving `WINDOW` without Media Presentation |
| `settingsForm` non-persistence & missing `willTerminate` `bridge.stop()` | **Defect (Lifecycle / UX)** | `VIPDesktopApp.swift:4130,4138-4139` |
| `preview_cache.py:148` `resolve()` before `O_NOFOLLOW` | **Security Defect** | Symlink traversal before `O_NOFOLLOW` check |
| `personal_local_video.py:1924` `start_pts < 0` rejection | **Media Compatibility Defect** | Rejects valid negative-PTS edit-list windows |
| `sourcePresentation` / `sourceSampleOverview` 0 callers | **Deferred Capability** | Belongs to Useful Pilot / Media Presentation slice |

---

## 4. Defects A–E Resolution & Native-PTS Save/Seek Design

- **Defect A (`media_presentation` authority):** Keep `--media-presentation-config` omitted for First Usable Slice so Bridge starts cleanly without weakening `_load_media_presentation_startup`'s fail-closed `MEDIA_AUTHORITY_UNVERIFIED` guard. Keep `media_status` returning `MEDIA_PRESENTATION_UNCONFIGURED`. **Crucially:** decouple hit-snapshot acknowledgment (for `collection_add_window`) from `self._media_presentation is not None` in `bridge.py` AND update `_AcceptedMediaHits.stage_response` (`bridge.py:767-771`) to accept and validate the exact shared hit keyset (including `source_availability` and `source_availability_evidence`).
- **Defect B (`sourcePresentation` / `sourceSampleOverview`):** **Defer** to Useful Pilot / Media Presentation slice.
- **Defect C (Save `WINDOW` + Native-PTS `AVPlayer.seek`):**
  - *Save:* Add `collection_add_window` to `BridgeContracts.swift`, expose "Save moment" action in `PersonalLocalDiscoveryViews.swift` / `DiscoveryModel` (calling hit-ack + `collection_add_window`), and verify `collection_list_references` reload after app restart.
  - *Seek & Preview:* Preserve D21/D22's two-step boundary: (1) `collection_seek_request` supplies integer `(target_pts, end_pts_exclusive, timebase_num, timebase_den, stream_index)` with `source_locator == nil`; (2) fresh `source_identity_playback(occurrence_id, source_revision_id)` validates `OK`/`AVAILABLE`/`VERIFIED`/`PRESERVED` (no player/locator created on denial/revocation); (3) construct exact rational `CMTime` from integer PTS/timebase without VFR nominal-FPS float conversion — reduce `(target_pts * timebase_num, timebase_den)` by `gcd` with `Int64` overflow-checked arithmetic into `CMTime(value: CMTimeValue, timescale: CMTimeScale)` (fail-closed if `timescale > Int32.max`), call `player.seek(to: targetTime, toleranceBefore: .zero, toleranceAfter: .zero)`, and display observed `player.currentTime()` alongside the permitted `[start_pts, end_pts_exclusive)` interval (separating timing resolution from observed playback readiness/position). Ensure Bridge `--manifest` / `--source-manifest-json` + `--source-playback-policy` are populated with C11's verified occurrences for `D24`.
- **Defect D (`realEG2*` / `--fake-embedder`):** Do **not** expand legacy Workspace `realEG2*` settings for First Usable Slice. When `PersonalLocalLibrarySearchStartupConfiguration` is present, default `discoverSearchMode` to `.personalLocal` and clearly mark Workspace mode as legacy/synthetic-only (never allowing fake ranking on Personal Local).
- **Defect E (Settings persistence & Bridge child shutdown):** Persist non-secret startup workspace paths in `UserDefaults` (never persist secrets or silently override verified CLI startup flags; invalidate `startupContextID` and stop/restart Bridge on settings change). Add an `NSApplicationDelegateAdaptor` (or `NSApplication.willTerminateNotification` observer) in `VIPDesktopApp` that calls synchronous `bridge.stop()` (`VIPDesktopApp.swift:1081`) before process exit, ensuring 0 orphan Bridge processes on `Cmd+Q`.

---

## 5. Narrow Retrieval Assessment

1. **Repeated `_read_all(lease)` calls (`personal_local_library_search.py:301,375,382`):** Intentional TOCTOU integrity checks, and editing `personal_local_library_search.py` invalidates `current_personal_local_library_search_implementation_sha256()` (`:267-269`). Keep intact; measure latency (alongside per-query model load at `:316`) in `F22`.
2. **No-match behavior (`video_retrieval.py:80-113`, `personal_local_library_search.py:398`):** Do **not** add an arbitrary cosine threshold, tune on held corpus, or alter frozen `C12` (`finish.md:95`). Preserve `MATCHED` evidence class, honest empty/unavailable/denied states, and negative-control observation in `B23`.
3. **Terminology / multi-query (`terminology_catalog.py`, `multi_query.py:198`):** Keep raw `lease.query` path untouched for `B23`/`C22`/`E21` direct parity; defer opt-in multilingual terminology expansion to post-First-Usable-Slice as a representation-compatible wrapper recording direct vs expanded traces separately.
4. **Non-skipped parity & negative tests:** Pin `mcp` SDK in the single `RUL-202` lockfile and remove/fail-on-missing the `@pytest.mark.skipif(find_spec("mcp") is None)` seam in `test_desktop_shared_retrieval.py:281`. Add a parity test asserting identical ordered hit keys, native PTS/timebase, and `source_availability` / `source_availability_evidence` fields across Bridge and MCP `search_personal_local_library`.

---

## 6. Converge-First E11 Restore Path

- **Provenance reconciliation:** Remote `f0f2238a0` (`origin`) contains byte-identical `src/vip_fvs/mcp_server.py` (`d9b391da`) and 5/6 omitted MCP test files to local E11 (`33cd0c270`). Local E11 adds 4 lines to `tests/vip_fvs/integration/test_mcp_server.py` (`b51df6dcc`) and local E12 (`0d7f19c0`) adds 2 lines to `tests/vip_fvs/integration/test_personal_local_mcp.py` (`a6fbbdaf3`). No guesswork or reconstruction is needed.
- **Convergence procedure (single isolated integrator, later authorized Teamwork/Codex):**
  1. Anchor F23 (`78246b60`) on one clean pushed convergence branch.
  2. Restore `src/vip_fvs/mcp_server.py` (`d9b391da`) + all 6 omitted MCP test files (from `f0f2238a0`, plus the 4-line E11 `test_mcp_server.py` and 2-line E12 `integration/test_personal_local_mcp.py` assertions).
  3. Update the 2 stale exact-equality unit tests (`tests/vip_fvs/unit/test_personal_local_mcp.py:295-309` and `tests/vip_fvs/unit/test_mcp_tools.py:120-133`) for E12's `source_availability` / `source_availability_evidence` fields in `50589cf5:mcp_tools.py` (`3ee0732f`).
  4. Extend existing `src/vip_fvs/personal_local_search_transport.py` with shared `add_personal_local_library_search_startup_arguments`, `open_personal_local_library_search_from_transport_args` (with `_unique_object`), and shared `search_personal_local_library` hit serializer.
  5. Pin `mcp` SDK in the single `RUL-202` lockfile (`requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock` or v3 successor) and forbid silent MCP skips.
  6. Verify with non-skipped stdio smoke + negative tests (unknown tool, invalid args, incomplete startup flags, stale handle denial, GUI-closed startup, clean exit).

---

## 7. Proof-Policy Supersession Challenge & Revised Dependency DAG

- **Hard Technical / Authority Edges:**
  1. `P1` (Convergence + E11 + shared transport/DTO + `mcp` lock) -> required for `E21` and unified tests.
  2. `B12` (Release M: real EG2 bounded forward) || `C11` (Owner-admitted 5–10 videos; `REPORTED_ONLY` accepted) -> required for `A22`.
  3. `A22` (Build/admit 1 library generation) -> `B23` (Smoke + negative control) -> required for `E21` and `D24`.
  4. `P2` (Bridge hit-ack/`stage_response` + Desktop Defects C/D/E) + `P3` (Media safety: `O_NOFOLLOW` + negative PTS) + C11 Bridge `--manifest` alignment -> required for `D24`.
- **Policy Edge (Changeable Only by Explicit Owner Ruling):**
  - `F11 -> F12 -> D23`: `packets.md:101` explicitly allows supersession by recorded decision (*"An alternative demonstrably adequate route may supersede the experiment by recorded decision"*). Do not conflate `F11`/Stage-2 with `F12` Route B, and do not treat supersession as already approved.
- **Options Compared:**
  1. **Headless-First (`E21` immediately after `B23`, Desktop held on `F12`):** Zero policy change needed (`E21` already has no `F12` edge in `packets.md:92`). Fastest path to first real discovery.
  2. **Proportionate Local Qualification Superseding `F12` for single-owner `D24`:** Requires explicit Owner ruling recording `F12` supersession for local `D24` ONLY, conditioned on non-negotiable negative-path checks: (a) clean `Cmd+Q` / `willTerminate` exit with 0 orphan Bridge processes, (b) refusal on missing/tampered startup authorization or revoked playback policy (no player/locator created), (c) `preview_cache.py` `O_NOFOLLOW` symlink refusal fixed, (d) `MEDIA_AUTHORITY_UNVERIFIED` guard preserved.
  3. **Retain full `F11 -> F12 -> D23`:** Slowest; justified only if Owner requires sandboxed host isolation before any local Desktop launch.
- **Recommendation:** Execute **Headless-First (`E21`)** on existing authority once `P1 + B12 + A22 + B23` pass, and request **one explicit Owner ruling** authorizing proportionate local startup/refusal/clean-exit qualification to supersede `F12` for single-owner `D24` (leaving `F11` historical receipts intact and `C12–C24` / `F22` outside First Usable Slice).

### Revised Dependency DAG & Critical Path
```text
[78246b60 + f0f2238a0 + 33cd0c270 + 0d7f19c0]
        │
        ▼
      [P1] (Convergence + E11 + shared transport/DTO + mcp lock)
        ├──────────────────┬──────────────────┐
        ▼                  ▼                  ▼
      [P2]               [P3]               [B12] (Release M, parallel)
   (Bridge+Swift)     (Media safety)          │  (C11 REPORTED_ONLY accepted)
        │                  │                  ▼
        │                  │                [A22] (Release R: 1 library gen)
        │                  │                  │
        │                  │                  ▼
        │                  │                [B23] (Smoke + negative control)
        │                  │                  ├─────────────────────────┐
        │                  │                  ▼                         │
        │                  │                [E21] (Headless MCP)        │
        │                  │                                            ▼
        └──────────────────┴──► (+ C11 Bridge --manifest + Owner F12 ruling) ──► [D24] (Desktop)
```
- **Critical Path (Headless `E21`):** `B12 -> A22 -> B23 -> E21` (with `P1` in parallel with `B12`).
- **Critical Path (Desktop `D24`):** `P1 -> P2 -> D24` (gated by `B12 -> A22 -> B23`, C11 Bridge `--manifest` alignment, and Owner `F12` supersession ruling).
- **Parallelizable Non-Overlapping Work:** After `P1`, `P2` (Bridge+Swift), `P3` (Media safety), and `B12` (Release M) have zero overlapping write paths.

---

## 8. Minimal Proposed Engineering Work Packets & Swarm R3/R4 Disposition

| Packet | Exclusive Path Ownership | Predecessor | Changes | Acceptance / Negative Tests | Stop / Rollback | Effort Band |
|---|---|---|---|---|---|---|
| **P1: Convergence & E11 Restore** | `src/vip_fvs/mcp_server.py`, `src/vip_fvs/personal_local_search_transport.py`, `src/vip_fvs/mcp_tools.py`, `requirements/*.lock`, `tests/vip_fvs/{integration,unit}/*mcp*.py`, `tests/vip_fvs/integration/test_desktop_shared_retrieval.py` | `78246b60`, `f0f2238a0`, `33cd0c270`, `0d7f19c0` | Restore `mcp_server.py` + 6 MCP tests (folding E11/E12 additions & updating 2 stale unit-test assertions); extend `personal_local_search_transport.py` with shared Personal Local Library opener (`_unique_object`) & hit DTO; pin `mcp` in lockfile; remove silent MCP skip. | Non-skipped `test_mcp_server.py`, `test_personal_local_mcp.py` (unit+int), `test_mcp_tools.py`, `test_mcp_shared_parity.py`, `test_desktop_shared_retrieval.py`; *Neg:* unknown tool, bad flags, stale handle, GUI-closed clean exit. | Revert convergence branch; no `main` merge. | Small |
| **P2: Bridge Hit-Ack Decoupling & Desktop Slice (Defects C, D, E)** | `src/vip_fvs/bridge.py`, `apps/macos/VIPDesktop/Sources/{BridgeContracts,VIPDesktopApp,PersonalLocalDiscoveryModel,PersonalLocalDiscoveryViews}.swift`, `apps/macos/VIPDesktop/Tests/...` | `P1` (shared DTO) | Decouple `collection_add_window` hit-ack from `_media_presentation`; wire shared hit DTO + update `bridge.py:767-771` `expected_fields`; add `collection_add_window` & Save UI in Swift; implement exact rational `CMTime` `AVPlayer.seek`; default `.personalLocal` when configured; persist non-secret settings; add `willTerminate` -> synchronous `bridge.stop()`. | Live Bridge + Swift smoke: search -> save `WINDOW` -> restart -> reopen -> `collection_seek_request` -> `source_identity_playback` -> `AVPlayer.seek` PTS check -> `Cmd+Q` 0 orphans; *Neg:* revoked playback creates no player; `--media-presentation-config` without authority still fails closed; tampered hit key rejected by `stage_response`. | Revert commit; headless `E21` unaffected. | Medium |
| **P3: Targeted Media Safety Fixes (Narrowed R4)** | `src/vip_fvs/preview_cache.py`, `src/vip_fvs/personal_local_video.py`, unit tests | `P1` (parallel with `P2`) | Fix `preview_cache.py:148` `O_NOFOLLOW` before `resolve()`; allow negative `start_pts` in `personal_local_video.py:1924`. | Unit tests: symlinked `cache_root` raises `PREVIEW_CACHE_ROOT_SYMLINK_REFUSED`; negative-PTS window admitted with valid `end_pts_exclusive > start_pts`. | Revert commit. | Small |

**Explicit Disposition of Swarm R1/R3/R4 Items:**
- **PRESERVE:** `R1` (E11 restore + single `mcp`-pinned env), `R3` Defects C/E (`collection_add_window`, `AVPlayer.seek(to: CMTime)`, settings persistence, `willTerminate`), `R4` `preview_cache.py` `O_NOFOLLOW` + `personal_local_video.py` negative-PTS fixes.
- **NARROW:** `R3` Defect A (keep `MEDIA_AUTHORITY_UNVERIFIED` fail-closed; omit `--media-presentation-config` for First Usable Slice; decouple `collection_add_window` hit-ack and update `bridge.py:767-771` keyset); `R3` Defect D (default `.personalLocal` when configured rather than expanding legacy Workspace `realEG2*` flags).
- **DROP / DEFER:** `R3` Defect B (`sourcePresentation`/`sourceSampleOverview` — **DEFER** to Media Presentation slice); `R4` Stack B single-read cache (**DROP** — weakens intentional TOCTOU checks and invalidates implementation SHA-256 commitment); `R4` Stack B hardcoded no-match threshold (**DROP** — violates C12); `R4` `real_source_probe.py` / `discovery_service.py` full-file hash optimization (**DEFER** to `BOOST-03` / `F22` measurement); `R4` terminology wiring into Stack B (**DEFER** to opt-in/post-First-Usable-Slice).

**Owner Approval Requests:**
1. **Bounded Engineering Release:** Authorize `P1 + P2 + P3` (static/synthetic verification only; no real media or MPS).
2. **Sequential Operational Releases:** `B12` (Release M, per `BOOST-01`) -> `A22`/`B23` (Release R on admitted C11 videos) -> `E21` (Headless MCP) -> **Owner ruling** authorizing proportionate local startup/refusal/clean-exit qualification to supersede `F12` for single-owner `D24`.

---

## 9. Six-Cycle Refinement Summary & Independent Challenge Disposition

1. **Product Scope:** Separated First Usable Slice (`E21 + D24`) from Useful Pilot (`C12–C24`), `F22`, and deferred Media Presentation (Defect B).
2. **Repository Evidence:** Verified `f0f2238a0` (`origin`) has byte-identical `mcp_server.py` (`d9b391da`), reconciled local E11/E12 test deltas (`b51df6dcc`, `a6fbbdaf3`), caught the 2 stale unit-test assertions that fail verbatim against `50589cf5:mcp_tools.py`, and caught `bridge.py:767-771`'s exact-keyset staging trap.
3. **Dependencies:** Confirmed `E21` has zero `F12` dependency (`packets.md:92`), confirmed `A22`/`cli_personal_local_library.py` matches `personal_local_library_search.py`, and surfaced the Bridge `--manifest` alignment requirement for `D24` seek/playback.
4. **Parallelism:** Partitioned `P1` (shared contracts/E11, extending existing `personal_local_search_transport.py`) first, then disjoint parallel `P2`, `P3`, and `B12`.
5. **Failure / Safety:** Preserved `personal_local_library_search.py` TOCTOU checks & implementation SHA-256 commitment, preserved C12 no-threshold rule, preserved `MEDIA_AUTHORITY_UNVERIFIED`, mandated exact rational `CMTime` seek + synchronous `willTerminate` `bridge.stop()`, and documented the double full-file SHA-256 hash on seek+play.
6. **Execution Simulation:** Traced every edge of both Desktop and MCP journeys from startup flags through search, staging/ack, save, restart, seek, playback, revocation, and `Cmd+Q` exit.

**Independent Challenge Disposition:** Re-verification against pinned Git blobs confirmed the Stack B + thin shared adapter selection and uncovered 4 material catches incorporated into `P1`/`P2`/`D24`: (1) `bridge.py:767-771` exact-keyset staging trap, (2) `source_identity_playback`/`collection_seek_request` Bridge `--manifest` coupling + 2x synchronous full-file SHA-256 hash, (3) 2 stale unit-test assertions failing against E12 `mcp_tools.py`, and (4) existing `personal_local_search_transport.py` + `personal_local_library_search.py:267-269` implementation SHA-256 commitment.

---

## 10. Limits & Remaining Missing Evidence

1. **`B12` runtime recovery outcome (owned by `BOOST-01`):** Whether `DirectModalityEG2Identity` loader succeeds on host MPS is `NOT_OBSERVED` statically; if `B12` fails, `A22`/`B23`/`E21`/`D24` remain blocked regardless of `P1–P3`.
2. **Real `A22` execution & C11 Bridge `--manifest` provisioning:** Static contract alignment between `cli_personal_local_library.py` and `personal_local_library_search.py` is verified, but actual `A22` admission on C11's 8 videos and the operational procedure to generate the matching Bridge `--manifest` + `--source-playback-policy` for `D24` remain `NOT_OBSERVED`.
3. **macOS `AVPlayer.seek(to: CMTime, toleranceBefore: .zero, toleranceAfter: .zero)` on VFR/edit-list footage:** Exact frame/PTS landing accuracy on real VFR MP4/MOV files with negative PTS is `NOT_OBSERVED` statically and must be empirically witnessed in `D24` against `[start_pts, end_pts_exclusive)`.
4. **Latency impact of per-query model load (`personal_local_library_search.py:316`) & double full-file SHA-256 hash (`discovery_service.py:530`):** Both mechanisms are `VERIFIED_SOURCE`, but their wall-clock impact on real C11 file sizes is `NOT_OBSERVED`; `BOOST-03` / `F22` should evaluate whether safe custody caching is needed after initial measurement.
