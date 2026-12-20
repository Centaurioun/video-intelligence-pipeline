# 07 — Qualification Escape Analysis & Regression Strategy

**Audit ID:** `VIP-UI-REGRESSION-AUDIT-01` (Agent F — `data-qual`)  
**Sources Reviewed:**
- `~/.codex/vip-native-ui-figma-parity/docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/LEDGER.md`
- `~/.codex/vip-native-ui-figma-parity/docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/UNIFIED_WORKSPACE_INTEGRATION_DECISION.md`
- Preserved `/private/tmp/vip-nui-*` artifact metadata.

## 1. Evidence Inventory (What Actually Passed vs. Was Missing)

| Layer | Reported Result | Limitation / Escape |
|---|---|---|
| **Swift XCTest (focused)** | NUI-01: 14/14; NUI-02: 61/61; NUI-03: 62/62; RUL-488 `PersonalLibraryManagementTests`: 14/14. | Exercised pure state/contract logic with synthetic in-memory fixtures only. Did not mount the real production app bundle, AppKit window lifecycle, or live bridge IPC. |
| **Python baseline-vs-candidate** | Both `c02f53297f5e1d4714932e3d21eeccaeb795659b` and candidate: `2767 passed, 99 failed, 1 skipped, 1 xfailed, 1 warning`. `/private/tmp/vip-nui-failure-diff.txt` = `0` bytes (identical failure IDs). | Proved zero *new* Python unit failures, but did not validate the desktop-to-backend integration contract or resolve the 99 pre-existing baseline failures. |
| **Synthetic generated qualification** | `/private/tmp/vip-generated-nuifig02`: `INTERRUPTED_UNCERTAIN / LIVE_OWNERSHIP_UNCONFIRMED`. `/private/tmp/vip-generated-nuifig03`: child transport exited before any useful request (exit status/stderr not captured). Retries stopped under RUL-481. | Desktop fixture initialized its own registry/jobs/index while the separate owner served only model IPC; no authenticated populated generation or preview result was ever observed. |
| **Native GUI / AX harness** | Experimental XCTest native-window harness crashed in AppKit accessibility before assertions and was removed. | Left zero automated native-window assertions. |
| **Release & seam checks** | `DEBUG` builds and `verify-workspace.sh --feature-worktree` passed (1 external integrity check `SKIPPED / NOT_OBSERVED`, secret scan clean). | Release build and stripped-seam provenance remained open; full Swift suite after the final UI edit remained pending. |
| **Figma parity & NQ01–NQ11** | 16/30 initial nodes retrieved via MCP; all 30 rendered-frame comparisons and NQ01–NQ11 witnesses remained `NOT_OBSERVED`. | UI changes reached review/PR without visual verification of the integrated app. |

## 2. Root Causes: Why Passing Tests Did Not Catch the Owner-Visible Regression

1. **Production root-shell fork:** `VIPDesktopApp.body` mounted a standalone `PersonalLibraryManagementView` whenever `VIPDiscoveryWorkspace` was present, making the five-destination `DiscoveryView` shell unreachable in production until NUI-02. Unit tests never launched the production-configured app bundle.
2. **Broken fixture topology:** The standalone generated fixture spawned mismatched ownership (desktop fixture vs. model-only owner), so authenticated `library_list` / `library_catalog` / `library_samples` / `media_image` flows failed silently before reaching UI rendering.
3. **Missing stderr/exit-code capture:** When `vip-generated-nuifig03` exited early, stderr and exit status were not recorded, delaying diagnosis and stopping retries under RUL-481.
4. **No rendered GUI / visual smoke gate:** Automated checks never asserted that all five canonical destinations (`Discover`, `Library`, `Collections`, `Index & System`, `Settings`), visible-result thumbnails, Filmstrip/Contact Sheet paging, or the `900×620` minimum layout actually rendered.
5. **Deferring `NOT_OBSERVED` witnesses past checkpoint:** Swift unit passes and Python parity diffs created confidence while every real native GUI witness (NQ01–NQ11) remained `NOT_OBSERVED`.

## 3. Executable Regression & Acceptance Strategy

To prevent this class of escape before any future delivery:

1. **Root-Selection & Launch Contract Gate:** Add a startup test verifying the exact five-destination `DiscoveryView` shell mounts in both `DEBUG` fixture and Release/production workspace configurations with a single `DiscoveryModel` / `PythonBridge`.
2. **Single-Owner Generated-Library IPC Smoke Harness:** In an isolated `/private/tmp/vip-qualification-<id>` workspace, always capture child stdout/stderr and exit codes. Run a live authenticated round-trip: `library_list` → `library_catalog` → `library_samples` → `library_search` → `media_manifest` / `media_image` and fail on empty or mismatched identity responses.
3. **Native GUI Witness Gate (NQ01–NQ11):** Require real AX/screenshot witnesses at both default size and `900×620` minimum for:
   - All five canonical destinations reachable and interactive.
   - Automatic visible-result preview loading, concurrency cap (`3`), offscreen cancellation, and stale-generation rejection.
   - `UNAVAILABLE` vs. `FAILED` preview error isolation without hiding valid search results.
   - Per-video Filmstrip paging (8-sample) and Contact Sheet full-source paging.
4. **Release Build & Seam Strip Verification:** Mandatory `xcrun swift build -c release` plus an automated check confirming the `DEBUG`-only `/private/tmp/vip-qualification-*` seam is absent from the Release binary.
5. **Final Post-Edit Test Gate:** Run the full Swift test suite *after* the final UI edit and maintain `0` candidate-only failures on the controlled Python baseline-vs-candidate diff before marking a candidate ready for Owner inspection.
