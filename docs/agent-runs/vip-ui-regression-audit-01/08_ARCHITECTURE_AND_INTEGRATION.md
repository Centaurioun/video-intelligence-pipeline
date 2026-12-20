# 08 — Source Architecture & Integration Strategy

**Audit ID:** `VIP-UI-REGRESSION-AUDIT-01`  
**Agent:** E (`arch-integration`)  
**Status:** Read-only architectural assessment (no implementation authorized)  
**RC02 Baseline:** `c02f53297f5e1d4714932e3d21eeccaeb795659b` (current worktree)  
**Codex UI Candidate:** `~/.codex/vip-native-ui-figma-parity` (`codex/vip-native-ui-figma-parity`, HEAD `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc`, plus uncommitted working-tree changes)

---

## 1. Executive Summary

The Codex UI campaign **did replace the working RC02 personal-library app root with the historical `DiscoveryView` workspace shell** without completing production service integration:

- In RC02 (`c02f53297f5e1d4714932e3d21eeccaeb795659b`), `VIPDesktopApp.body` conditionally mounted `PersonalLibraryManagementView(model: model)` whenever `discoveryWorkspace != nil` (`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:5380-5392`).
- In Codex HEAD (`8af2150fb`), that branch was deleted so `VIPDesktopApp.body` unconditionally mounts `DiscoveryView(model: model)` (`apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift:5413-5420`).
- `DiscoveryView`'s navigation (`enter(_ section:)`) dispatches historical workspace operations (`loadLibraryCatalog()`, `loadCollections()`, `loadIndexManager()`) that are separate from the RC02 `library_*` managed-library bridge contract.
- Meanwhile, the Codex candidate **also has valuable, targeted improvements** in both committed and uncommitted diffs:
  - Committed (`8af2150fb`): typed `PersonalPreviewImageResult` (`.available`, `.unavailable`, `.failed`) with stricter `media_image` identity checks (scope, manifest commitment SHA-256, `sampleID`, `derivativeID`, decode byte cap) and `loadPersonalLibraryCatalog(libraryID:offset:limit:)`.
  - Uncommitted (dirty working tree): `library_samples` contract wiring (`BridgeContracts.swift`, `VIPDesktopApp.swift`, `src/vip_fvs/personal_library_management.py`), `searchPublishedPersonalLibrary(...)`, and a segmented `DiscoverSearchMode` picker (`Workspace` / `Personal Library`).

**Recommendation:** Adopt **Option C — Thin Shell Convergence on RC02 Contracts**. Keep RC02's working `library_*` / `media_*` production bridge semantics and `discoveryWorkspace` safety boundary intact, mount the Figma-aligned `DiscoveryView` navigation shell only when backed by real RC02 `PersonalLibraryManagementView` / `library_*` adapters, and selectively port the verified preview/identity hardening and `library_samples` contract additions as bounded commits. Do **not** replace `PersonalLibraryManagementView` with unintegrated historical workspace views.

---

## 2. Source Trace: Key Components & Contracts

| Component | RC02 (`c02f53297`) | Codex HEAD (`8af2150fb`) | Codex Dirty Tree (uncommitted) |
|---|---|---|---|
| `VIPDesktopApp.swift` (`body`) | Branches on `if discoveryWorkspace != nil` → `PersonalLibraryManagementView`; else `DiscoveryView`. | Unconditionally mounts `DiscoveryView`. **Regression root cause.** | Unchanged from `8af2150fb`; adds `DiscoverSearchMode` segmented picker inside `.search`. |
| `VIPDesktopApp.swift` (`enter(_:)`) | Calls `loadLibraryCatalog()`, `loadCollections()`, `loadIndexManager()`. | Same historical actions; tabs renamed (`Discover`, `Library`, `Collections`, `Index & System`, `Settings`). | Adds `PersonalLibraryDiscoveryView` under `.indexedLibrary` mode. |
| `VIPDesktopApp.swift` (launch config) | Supports `discoveryWorkspace` and `generatedQualificationFixture` (Debug-only). | Unchanged. | Adds `generatedNativeUIWorkspace` (`VIP_NUI_GENERATED_WORKSPACE`, Debug-only, `/private/tmp/vip-qualification-*`). |
| `LibraryWorkspaceViews.swift` | Historical metadata browser; `PersonalLibraryManagementView` gated behind `developmentRuntimeOverride && generatedQualificationFixture != nil`. | Removed gate so `PersonalLibraryManagementView` appears inside `LibraryWorkspaceView`. | Copy tweak clarifying registered personal-library sources vs. ranked search in Discover. |
| `PersonalLibraryManagement.swift` | Working RC02 `ManagedLibraryReply`, `decodeManagedLibraryReply`, `PersonalPreviewCache`, and management view. | +231/-? lines integrating unified workspace/RC02 catalog. | +555/-? lines uncommitted refactor. |
| `PersonalDiscoveryHitView.swift` | Basic preview image display. | +93 lines for bounded automatic preview states. | Unchanged. |
| `BridgeContracts.swift` | `library_list`, `library_create`, `library_relink`, `library_index`, `library_status`, `library_catalog`, `library_cancel`, `library_retry`, `library_reconcile`, `library_playback`, `library_search`, plus `media_status`, `media_accept_snapshot`, `media_catalog`, `media_manifest`, `media_image`. | Identical to RC02. | Adds `library_samples` (`allowedArguments`, `requiredArguments`, `successPayloadGroups`). |
| `BridgeTransport.swift` / `BridgeLifecycle.swift` | Unchanged across both commits and dirty tree. | Identical. | Identical. |
| `DiscoveryModel` (`fetchPersonalPreviewImage`) | Returns `NSImage?`; silently collapses errors and unavailable states to `nil`. | Returns `PersonalPreviewImageResult` (`.available`, `.unavailable`, `.failed`); verifies `scope`, `manifest_commitment_sha256`, `sampleID`, `derivativeID`, and decoded byte cap. | Adds `loadPersonalLibrarySamples(...)` and `searchPublishedPersonalLibrary(...)`. |

### Operation Coverage Matrix

- **Working RC02 production path (`library_*`):** `library_list`, `library_catalog`, `library_search`, `library_index`, `library_cancel`, `library_playback` are all defined in `BridgeContracts.swift` and wired through `manageLibrary(...)` in `DiscoveryModel`.
- **New/uncommitted path:** `library_samples` exists only in the uncommitted Codex working tree (`BridgeContracts.swift`, `VIPDesktopApp.swift`, `src/vip_fvs/personal_library_management.py`).
- **Media preview path:** `media_manifest` and `media_image` are wired in `fetchPersonalPreviewImage(...)`; Codex `8af2150fb` materially strengthens identity validation and error reporting.
- **Historical workspace mismatch:** `Collections` (`collection_*`) and `Index & System` (`index_manager*`) in `DiscoveryView` target the historical manifest/index-root bridge operations, **not** the RC02 `discoveryWorkspace` personal-library contract. Mounting `DiscoveryView` unconditionally exposes tabs whose backing operations either do not reflect the active personal library or require historical configuration fields.

---

## 3. Root Cause Determination

The observed UI regression is directly caused by **premature root replacement** in `VIPDesktopApp.swift` (`8af2150fb`):
1. Deleting `if discoveryWorkspace != nil` bypassed the proven RC02 `PersonalLibraryManagementView` entry point.
2. `DiscoveryView` was mounted over the live `discoveryWorkspace` session even though its tab entry actions (`loadLibraryCatalog()`, `loadCollections()`, `loadIndexManager()`) and settings form were built for the older manifest/index-root workflow.
3. Subsequent uncommitted work attempted to bridge the gap inline (adding `library_samples`, `DiscoverSearchMode.indexedLibrary`, and `PersonalLibraryDiscoveryView`) inside a dirty worktree rather than isolating and qualifying each contract delta.

---

## 4. Integration Option Comparison

| Option | Description | Preserves RC02? | Achieves Figma? | Risk / Cost | Verdict |
|---|---|---|---|---|---|
| **A. Revert to RC02 `PersonalLibraryManagementView` only** | Discard Codex UI changes; keep `if discoveryWorkspace != nil` permanently. | **Yes** (100%). | **No** (no Discover/Library/Collections shell). | Lowest risk, but leaves Figma design unmet. | Safe fallback / rollback target only. |
| **B. Land Codex `8af2150fb` + dirty tree as-is** | Replace RC02 root with `DiscoveryView` unconditionally and merge uncommitted work. | **No** (breaks `discoveryWorkspace` routing; mixes historical and RC02 tabs; uncommitted Python/Swift changes). | Partial (shell present, but unintegrated tabs/states). | High regression and scope-creep risk. | **Reject.** |
| **C. Thin Shell Convergence on RC02 Contracts (Recommended)** | Keep RC02 `library_*` / `media_*` contracts authoritative. Refactor `DiscoveryView` tabs to bind to RC02 services where supported (and clearly mark/gate unsupported historical tabs when `discoveryWorkspace != nil`). Port only the verified preview/identity hardening from `8af2150fb` and, if approved, `library_samples` as a separate contract packet. | **Yes** (no silent fallbacks; existing RC02 tests remain valid). | **Yes** (incremental, verifiable parity with Figma shell). | Low-to-moderate; cleanly decomposed and reversible. | **Recommended.** |

---

## 5. Recommended Architecture

1. **Authoritative Root Selection:** Never remove the `discoveryWorkspace != nil` distinction until every visible tab in `DiscoveryView` has a verified RC02 contract binding. During convergence, gate the new shell behind explicit capability checks or bind each tab directly to RC02 `DiscoveryModel` adapters.
2. **Contract Separation:** Keep `library_*` (`BridgeContracts.swift`) and historical `media_*` / `collection_*` / `index_manager*` strictly separated. Do not silently fall back from a failed `library_*` call to a historical operation.
3. **Preview Hardening (Cherry-Pick Worthy):** Retain `PersonalPreviewImageResult` and the `manifest_commitment_sha256` / `sampleID` / `derivativeID` verification from `8af2150fb` so preview failures are observable rather than collapsed to `nil`.
4. **Qualification Isolation:** Keep `VIP_NUI_GENERATED_WORKSPACE` strictly `#if DEBUG` and out of Release builds, and separate it from ordinary product commits.
5. **No Implementation Yet:** This document is a read-only architectural assessment. No source edits, merges, or runtime changes are authorized until Owner review.
