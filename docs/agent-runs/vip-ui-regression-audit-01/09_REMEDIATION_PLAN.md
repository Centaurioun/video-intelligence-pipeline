# 09 — Dependency-Aware Remediation Plan

**Audit ID:** `VIP-UI-REGRESSION-AUDIT-01`  
**Agent:** E (`arch-integration`)  
**Status:** Planning only — **no implementation is authorized until Owner architectural review.**  
**Target Strategy:** Option C — Thin Shell Convergence on RC02 Contracts (see [08_ARCHITECTURE_AND_INTEGRATION.md](08_ARCHITECTURE_AND_INTEGRATION.md))  
**Rollback Baseline:** RC02 `c02f53297f5e1d4714932e3d21eeccaeb795659b`

---

## 1. Dependency Order

```text
P0 (Preserve & Stabilize)
 └── P1 (Restore RC02 Root & Contract Boundary)
      ├── P2 (Port Verified Preview Hardening)
      └── P3 (Isolate & Review library_samples Contract)
           └── P4 (Bind DiscoveryView Tabs to RC02 Services)
                └── P5 (End-to-End Qualification & Owner Review)
```

---

## 2. Task Packets

### P0 — Preserve Dirty Codex State (No Code Changes)
- **Objective:** Ensure uncommitted work in `~/.codex/vip-native-ui-figma-parity` is preserved as a reference snapshot (patch/diff) before any cleanup or cherry-picking.
- **Files:** Read-only archive of `git diff` from `~/.codex/vip-native-ui-figma-parity`.
- **Acceptance:** Patch checksum recorded; working tree not discarded or reset without Owner instruction.
- **Rollback:** N/A (read-only).

### P1 — Restore RC02 `discoveryWorkspace` Root & Boundary
- **Objective:** Guarantee that when `discoveryWorkspace != nil`, the app mounts the working RC02 personal-library experience rather than the unintegrated historical `DiscoveryView`.
- **Scope:** `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`VIPDesktopApp.body`).
- **Acceptance Tests:**
  - Launching with `discoveryWorkspace != nil` renders `PersonalLibraryManagementView` (RC02 baseline behavior).
  - Existing `PersonalLibraryManagementTests`, `PersonalDiscoveryStateTests`, and `BridgeEnvelopeTests` pass.
- **Rollback:** Revert P1 commit to `c02f53297f5e1d4714932e3d21eeccaeb795659b`.

### P2 — Port Verified Preview Hardening (`8af2150fb` Subset)
- **Objective:** Port `PersonalPreviewImageResult` (`.available`, `.unavailable`, `.failed`), `manifest_commitment_sha256` / `sampleID` / `derivativeID` identity checks, and decoded byte-limit enforcement without altering `VIPDesktopApp.body`.
- **Scope:**
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`fetchPersonalPreviewImage`)
  - `apps/macos/VIPDesktop/Sources/PersonalDiscoveryHitView.swift`
  - Associated unit tests in `apps/macos/VIPDesktop/Tests/VIPDesktopTests/`
- **Acceptance Tests:**
  - Identity mismatch (`scope`, `manifest_commitment_sha256`, `sampleID`, or `derivativeID`) returns `.failed("IMAGE_IDENTITY_MISMATCH")`.
  - Oversized decoded image returns `.failed("IMAGE_DECODE_LIMIT")`.
  - Missing/non-ready sample returns `.unavailable`.
- **Rollback:** Revert P2 commit; P1 remains intact.

### P3 — Review & Qualify `library_samples` Contract (Separate Approval)
- **Objective:** Decide whether `library_samples` is an approved RC02 dependency. If approved, land the minimal Python + Swift contract slice with unit tests; otherwise defer.
- **Scope:**
  - `src/vip_fvs/personal_library_management.py`
  - `tests/vip_fvs/unit/test_personal_library_management.py`
  - `apps/macos/VIPDesktop/Sources/BridgeContracts.swift`
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`loadPersonalLibrarySamples`)
- **Acceptance Tests:**
  - `BridgeEnvelopeTests` validates required/allowed args and response payload schema for `library_samples`.
  - Python unit tests cover valid paging, invalid `generation`/`occurrence_id`, and empty results.
- **Rollback:** Revert P3 commit; `library_list`, `library_catalog`, `library_search`, `library_index`, `library_cancel`, `library_playback` remain unaffected.

### P4 — Bind `DiscoveryView` Tabs to RC02 Services (Figma Convergence)
- **Objective:** Incrementally connect Figma-aligned `DiscoveryView` navigation (`Discover`, `Library`, `Collections`, `Index & System`, `Settings`) to RC02 `library_*` operations. Tabs without an approved RC02 backend binding must be explicitly gated/disabled rather than falling back to historical manifest/index-root calls.
- **Scope:**
  - `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift`
  - `apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift`
  - `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` (`DiscoveryView`, `enter(_:)`)
- **Acceptance Tests:**
  - `Discover` searches published personal libraries via `library_search` and displays verified previews.
  - `Library` lists registered personal libraries and catalog entries via `library_list` / `library_catalog`.
  - `Index & System` reflects `library_status` / `library_index` / `library_cancel` state accurately.
  - Unsupported historical actions do not silently execute when `discoveryWorkspace != nil`.
- **Rollback:** Revert P4 commit; app falls back to P1+P2 working RC02 root.

### P5 — End-to-End Qualification & Owner Review
- **Objective:** Run full `swift test` and targeted Python integration tests, verify `#if DEBUG` isolation of `VIP_NUI_GENERATED_WORKSPACE` (no Release leakage), and present visual/functional evidence for Owner approval before switching the default app root.
- **Acceptance Tests:**
  - Release build compiles with zero references to `VIP_NUI_GENERATED_WORKSPACE` or `VIP_GENERATED_QUALIFICATION_FIXTURE`.
  - Zero regressions in RC02 core flows (`library_list`, `library_catalog`, `library_search`, `library_index`, `library_cancel`, `library_playback`, `media_manifest`, `media_image`).
- **Rollback:** Keep default root at RC02 `c02f53297f5e1d4714932e3d21eeccaeb795659b`.

---

## 3. Global Rollback Criteria

Stop and revert to RC02 `c02f53297f5e1d4714932e3d21eeccaeb795659b` if any of the following occurs:
1. A `discoveryWorkspace` launch routes to historical manifest/index-root operations instead of `library_*`.
2. Preview fetching silently collapses transport/identity failures into empty UI without status feedback.
3. Any Release build exposes a Debug-only qualification environment variable (`VIP_NUI_GENERATED_WORKSPACE`).
4. Any `library_index` / `library_cancel` / `library_playback` regression is observed relative to RC02.

---

## 4. Authorization Gate

No task packet above (`P1`–`P5`) is authorized for implementation in this audit. Execution requires explicit Owner architectural review and approval of the chosen integration option.
