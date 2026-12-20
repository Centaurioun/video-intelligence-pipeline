# RC02 Functional Regression Audit — Capability Matrix

- **Audit ID:** `VIP-UI-REGRESSION-AUDIT-01`
- **Agent:** AGENT C (`rc02-regression`)
- **Working RC02 Baseline Commit:** `c02f53297f5e1d4714932e3d21eeccaeb795659b`
- **Codex UI Candidate Worktree:** `~/.codex/vip-native-ui-figma-parity` (`codex/vip-native-ui-figma-parity`, HEAD `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc` plus uncommitted working-tree edits)
- **Scope:** Strictly read-only inspection of source files and git diffs. No runtime execution, no operational data touched, no model inference, no media files inspected.

> **Epistemic Note (per Challenger #21):** All `preserved` classifications below mean **source-level contract preserved** (`runtime NOT_OBSERVED` in this read-only audit), not verified working in the installed or running app. Because `VIPDesktopApp.body` now unconditionally routes to `DiscoveryView` (see capability #1), runtime execution of capabilities 2–13 against `~/VIP-Discovery` depends on the startup/bridge routing findings in `02_STARTUP_BRIDGE_RCA.md` (which documents the hardcoded `~/VIP-Workspace/runtime/current` path in non-DEBUG `BridgeLaunchConfiguration`).

## Executive Summary

Across all 13 RC02 capabilities, the Codex UI candidate introduces **significant UI-layer and contract changes**, with **one critical contract incompatibility** (`ManagedLibraryReply.Hit.source_revision_id` added as a non-optional `Decodable` field in uncommitted edits) and **one notable startup/navigation shift** (removing the `discoveryWorkspace != nil` dedicated `PersonalLibraryManagementView` root window in favor of always mounting `DiscoveryView`, while mounting `PersonalLibraryManagementView` unconditionally inside `LibraryWorkspaceView`).

Most core backend, transport, persistence, and bridge operations remain intact from RC02.

### Summary Table

| # | Capability | Classification | Key Finding |
|---|---|---|---|
| 1 | Normal application launch | **replaced by incompatible contract** (behavioral root-view change) | `VIPDesktopApp.body` no longer conditionally mounts standalone `PersonalLibraryManagementView` when `discoveryWorkspace != nil`; always mounts `DiscoveryView`. Added Debug-only `VIP_NUI_GENERATED_WORKSPACE` launch path in uncommitted diff. |
| 2 | Existing library discovery | **preserved** | `library_list` / `library_status` and `LibraryWorkspaceView` continue to work; `PersonalLibraryManagementView` is now unconditionally mounted in `LibraryWorkspaceView` (previously gated behind `developmentRuntimeOverride` + `generatedQualificationFixture`). |
| 3 | Native folder registration | **preserved** | `Add folder…` -> `choose(.library_create)` -> `BridgeOperation.library_create` unchanged in transport and backend. |
| 4 | Index folder controls | **preserved** | `library_index` / `library_relink` controls and backend dispatch remain intact inside `PersonalLibraryManagementView`. |
| 5 | Indexing progress, cancellation, retry and recovery | **preserved** | `library_status`, `library_cancel`, `library_retry`, `library_reconcile` and `PersonalStatusObservation` remain intact. |
| 6 | Incremental indexing and unchanged-generation reuse | **preserved** | Backend `completed_generation` and `personal_library_publication` untouched; new `library_samples` (uncommitted) enforces `manifest.sha256 == generation` (`STALE_LIBRARY_GENERATION`). |
| 7 | Turkish and English retrieval | **replaced by incompatible contract** (uncommitted) | New `DiscoverSearchMode.indexedLibrary` picker and `searchPublishedPersonalLibrary` added in uncommitted diff. However, `ManagedLibraryReply.Hit` now requires non-optional `source_revision_id: String`, which will fail decoding against RC02 backend replies that omit it. |
| 8 | Result attribution and automatic previews | **preserved** (with stricter validation) | `fetchPersonalPreviewImage` upgraded to return typed `PersonalPreviewImageResult` (`.available`, `.unavailable`, `.failed`), enforcing `manifest_commitment_sha256`, `sampleID`, `derivativeID`, and `PersonalPreviewCache` decoded-byte bounds (10 MiB total / 2 MiB single image). |
| 9 | Source playback | **preserved** | `library_playback`, `source_playback`, `source_identity_playback`, and `PlaybackController.swift` are unmodified from RC02. |
| 10 | Collections | **preserved** | `CollectionsWorkspaceView` and `collection_*` bridge operations are unmodified from RC02. |
| 11 | Settings and diagnostics | **preserved** (minor relabeling) | `WorkspaceSection` labels changed (`"AI Search"` -> `"Discover"`, `"Video Library"` -> `"Library"`, `"Index Manager"` -> `"Index & System"`). Underlying settings/diagnostics transport untouched. |
| 12 | Desktop/MCP interoperability | **preserved** | No changes to MCP contracts, bridge envelope structure, or `BridgeTransport.swift` / `BridgeLifecycle.swift` (only additive `library_samples` operation in uncommitted `BridgeContracts.swift`). |
| 13 | Restart and data persistence | **preserved** | No changes to persistence paths, workspace state schemas, or `~/VIP-Discovery` / `~/VIP-Workspace` contracts. |

---

## Detailed Capability-by-Capability Trace

### 1. Normal application launch
- **RC02 Baseline (`c02f5329...`):**
  - `UI`: `VIPDesktopApp.swift` (`body` ~L5379–5390) checks `if discoveryWorkspace != nil` and renders a standalone `ScrollView { PersonalLibraryManagementView(model: model).padding(24) }`; otherwise renders `DiscoveryView(model: model)`.
  - `Model`: `DiscoveryModel` initialized with `BridgeStartupSettings`.
  - `Transport`: `makeBridgeLaunchConfiguration(settings:parentEnvironment:)` supports `generatedQualificationFixture` (`#if DEBUG`) requiring `developmentRuntimeOverride`.
  - `Backend / Persistence`: Standard Python bridge launch.
- **Candidate (`8af2150f...` + uncommitted):**
  - `UI`: Committed change removes the `if discoveryWorkspace != nil` branch in `VIPDesktopApp.swift` (`body`), always mounting `DiscoveryView(model: model)`.
  - `Transport`: Uncommitted change adds `generatedNativeUIWorkspace(in:)` (`VIP_NUI_GENERATED_WORKSPACE`, `#if DEBUG` only) in `makeBridgeLaunchConfiguration`, restricted to `/private/tmp/vip-qualification-[a-z0-9_]{8}` and throwing `BridgeError.invalidArguments` if `developmentRuntimeOverride` is false.
- **Classification:** **replaced by incompatible contract** (root window routing changed for `discoveryWorkspace != nil` users; Release behavior for standard launch continues through `DiscoveryView`).

### 2. Existing library discovery
- **RC02 Baseline:**
  - `UI`: `LibraryWorkspaceView` gated `PersonalLibraryManagementView` behind `model.startupSettings.developmentRuntimeOverride && generatedQualificationFixture(...) != nil` (`LibraryWorkspaceViews.swift`).
  - `Model / Transport`: `manageLibrary(.library_list)` / `.library_status`.
  - `Backend / Persistence`: `src/vip_fvs/personal_library_management.py` returns registered libraries from workspace index.
- **Candidate:**
  - `UI`: Committed change mounts `PersonalLibraryManagementView(model: model)` unconditionally in `LibraryWorkspaceView`. Uncommitted change adds an empty-state `ContentUnavailableView("No registered personal libraries", ...)` and clickable catalog items calling `selectSource(item)`.
  - `Model / Transport`: Adds `loadPersonalLibraryCatalog(libraryID:offset:limit:)` in committed `VIPDesktopApp.swift`.
  - `Backend`: Uncommitted change adds `library_samples` handler in `src/vip_fvs/personal_library_management.py`.
- **Classification:** **preserved** (now more broadly visible in `LibraryWorkspaceView`).

### 3. Native folder registration
- **RC02 Baseline -> Candidate:**
  - `UI`: `Button("Add folder…") { choose(.library_create) }` in `PersonalLibraryManagement.swift`.
  - `Model / Transport / Backend / Persistence`: `BridgeOperation.library_create` and backend handler are unchanged.
- **Classification:** **preserved**.

### 4. Index folder controls
- **RC02 Baseline -> Candidate:**
  - `UI`: `library_index` and `library_relink` actions in `PersonalLibraryManagementView`.
  - `Model / Transport / Backend / Persistence`: Unchanged.
- **Classification:** **preserved**.

### 5. Indexing progress, cancellation, retry and recovery
- **RC02 Baseline -> Candidate:**
  - `UI / Model`: `PersonalStatusObservation` and `statusObservation.beginRequest()` retained; selection changes now also call `cancelPreviewWork()`.
  - `Transport / Backend / Persistence`: `library_status`, `library_cancel`, `library_retry`, `library_reconcile` unchanged.
- **Classification:** **preserved**.

### 6. Incremental indexing and unchanged-generation reuse
- **RC02 Baseline -> Candidate:**
  - `Backend / Persistence`: `completed_generation` and `personal_library_publication` unchanged.
  - Uncommitted `library_samples` in `src/vip_fvs/personal_library_management.py` explicitly verifies `manifest.sha256 != generation` and raises `ValueError("STALE_LIBRARY_GENERATION")` on mismatch.
- **Classification:** **preserved**.

### 7. Turkish and English retrieval
- **RC02 Baseline:**
  - `UI`: `WorkspaceSection.search` (`"AI Search"`) rendered `searchWorkspace`.
  - `Model`: `ManagedLibraryReply.Hit` decoded `occurrence_id`, `window_fingerprint`, `score`, `start_pts`, `end_pts_exclusive`, `timebase_num`, `timebase_den`.
  - `Transport / Backend`: `library_search` accepts `library_id`, `query`, `top_k`.
- **Candidate:**
  - `UI`: Renamed section to `"Discover"`. Uncommitted change adds segmented `Picker("Discover mode", ...)` with `Workspace` and `Personal Library` (`DiscoverSearchMode.indexedLibrary`), routing to `PersonalLibraryDiscoveryView(model: model)`.
  - `Model`: Uncommitted change adds `searchPublishedPersonalLibrary(libraryID:query:topK:)` AND **changes `ManagedLibraryReply.Hit` to require non-optional `source_revision_id: String`**.
  - `Contract Risk`: Any RC02 backend or fixture returning `library_search` hits without `source_revision_id` will fail `JSONDecoder` decoding in the candidate.
- **Classification:** **replaced by incompatible contract** (uncommitted `ManagedLibraryReply.Hit.source_revision_id` requirement).

### 8. Result attribution and automatic previews
- **RC02 Baseline:**
  - `Model`: `fetchPersonalPreviewImage` returned `NSImage?` with basic status/size checks.
  - `Cache`: `PersonalPreviewCache` had no byte-cost eviction limit.
- **Candidate:**
  - `Model`: `fetchPersonalPreviewImage` (committed) returns `PersonalPreviewImageResult` (`.available`, `.unavailable`, `.failed`), verifying `imageResult.scope == .retainedWindow(selectionID)`, `manifest_commitment_sha256`, `sampleID`, `derivativeID`, `mediaState == .ready`, and `decodedCost <= 2 MiB`.
  - `Cache`: `PersonalPreviewCache` enforces `maximumDecodedBytes = 10 MiB` FIFO eviction and `maximumSingleImageDecodedBytes = 2 MiB`.
  - `UI`: Uncommitted change keys `previewStates` by `ManagedLibraryReply.PreviewKey` (`libraryID`, `generation`, `occurrenceID`, `windowFingerprint`).
- **Classification:** **preserved** (hardened with identity and memory bounds).

### 9. Source playback
- **RC02 Baseline -> Candidate:**
  - `PlaybackController.swift`, `BridgeOperation.library_playback`, `source_playback`, `source_identity_playback`, and backend handlers have zero diff.
- **Classification:** **preserved**.

### 10. Collections
- **RC02 Baseline -> Candidate:**
  - `CollectionsWorkspaceView` and all `collection_*` operations in `BridgeContracts.swift` have zero diff.
- **Classification:** **preserved**.

### 11. Settings and diagnostics
- **RC02 Baseline -> Candidate:**
  - `UI`: `WorkspaceSection` display labels changed in committed `VIPDesktopApp.swift` (`"AI Search"` -> `"Discover"`, `"Video Library"` -> `"Library"`, `"Index Manager"` -> `"Index & System"`).
  - `Model / Transport / Backend`: No behavioral changes.
- **Classification:** **preserved**.

### 12. Desktop/MCP interoperability
- **RC02 Baseline -> Candidate:**
  - `BridgeTransport.swift`, `BridgeLifecycle.swift`, and existing `BridgeOperation` cases are unchanged.
  - Uncommitted `BridgeContracts.swift` adds `library_samples` additively (required args: `library_id`, `generation`, `occurrence_id`, `source_revision_id`; optional: `limit`, `offset`).
- **Classification:** **preserved**.

### 13. Restart and data persistence
- **RC02 Baseline -> Candidate:**
  - No changes to on-disk workspace layout, generation manifest storage, or preference persistence.
- **Classification:** **preserved**.

---

## Key Regressions & Actionable Notes

1. **Uncommitted breaking `Decodable` contract (`ManagedLibraryReply.Hit.source_revision_id`):** Verify whether the live backend always emits `source_revision_id` for `library_search` hits before merging the uncommitted diff in `~/.codex/vip-native-ui-figma-parity`.
2. **Root view routing change (`VIPDesktopApp.body`):** Confirm that `discoveryWorkspace != nil` launches are intended to land in `DiscoveryView` (with `PersonalLibraryManagementView` nested inside the `Library` tab) rather than directly in `PersonalLibraryManagementView`.
3. **Uncommitted tree state:** Candidate worktree contains 11 modified files plus untracked `.build/` and `FIGMA_TRACEABILITY_MATRIX.md` relative to `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`.
