# 04 — Figma 30-Frame Visual & Interaction Audit Matrix

**Audit ID:** `VIP-UI-REGRESSION-AUDIT-01`
**Agent:** AGENT D (`@figma-audit`)
**Authoritative Figma File:** `VIP-UI-04 D4/D5 Refined Visual Workspace` (`https://www.figma.com/design/eHIFbQvyNcGJhKP4lXfD3Q?node-id=15-334`), 30 frames
**Candidate Worktree Inspected:** `~/.codex/vip-native-ui-figma-parity` (branch `codex/vip-native-ui-figma-parity`, committed HEAD `8af2150fb06787e41d0cc92abbf7f5ca0ec573cc` per traceability matrix; **dirty working tree** — line citations below for `LibraryWorkspaceViews.swift` and `PersonalLibraryManagement.swift` reflect the uncommitted working tree, not committed `8af2150fb`)
**Overall Rendered Parity Status:** `NOT_OBSERVED` (no qualifying rendered native GUI screenshot witness exists for any of the 30 frames)

---

## 1. Live-Figma Access Limitation

> [!IMPORTANT]
> **No Figma MCP connector is attached in this audit environment.** Live read-only inspection of Figma file `eHIFbQvyNcGJhKP4lXfD3Q` (node `15:334`) could not be performed directly. All frame IDs, names, and expected interaction semantics below are reconstructed exclusively from authorized local/repo records:
> - `~/.codex/vip-native-ui-figma-parity/docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/FIGMA_TRACEABILITY_MATRIX.md`
> - `~/.codex/vip-native-ui-figma-parity/docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/LEDGER.md` (records prior Figma MCP session `28b38f50-0ec5-4a81-8dda-c574aa579fef` covering 16 initial key nodes)
> - `~/.codex/vip-native-ui-figma-parity/docs/agent-runs/2026-12-20-codex-native-ui-figma-parity/UNIFIED_WORKSPACE_INTEGRATION_DECISION.md`
> - `docs/agent-runs/vip-gui/2026-11-23_FIGMA_CLICKABLE_PROTOTYPE_V1_3_HANDOFF.md` & `2026-11-23_FIGMA_V1_4_FINAL_QA_ACCEPTANCE.md`
> - SwiftUI sources in `~/.codex/vip-native-ui-figma-parity/apps/macos/VIPDesktop/Sources/`

No Figma file was modified, and no external network call was attempted.

---

## 2. Key Cross-Cutting Findings

### 2.1 Filmstrip Verification (Individual Video Chronological Samples)
- **Status:** **Implemented in source; rendered native GUI `NOT_OBSERVED`.**
- In `PersonalLibraryManagement.swift` (lines 203–295, 714–732), `libraryFilmstrips` stores per-video (`item.id`) sample arrays loaded from the authenticated generation-bound `library_samples` contract.
- Each video row displays **chronological admitted source samples** sorted by rational source-native PTS/timebase (`Fraction` in backend service per `LEDGER.md` VIP-RUL-486), with independent 8-sample paging (`Earlier` / `Later` buttons, offset ±8) and caption `"Verified samples · X–Y of Z · source-native PTS"`.
- In `LibraryWorkspaceViews.swift:206`, the accessibility label explicitly states `"Chronological admitted SOURCE sample filmstrip"`.
- **Gap:** Native rendered scroll/layout behavior and populated authenticated sample thumbnails have not been observed in a live GUI run.

### 2.2 Contact Sheet Verification (Selected Video Available Samples)
- **Status:** **Multi-page loading implemented in source; rendered native GUI `NOT_OBSERVED`.**
- Per `LEDGER.md` (VIP-RUL-488), Contact Sheet now continues authenticated generation/occurrence/revision-bound `library_samples` pages until the declared total is loaded, whereas per-video Filmstrip rows retain independent 8-sample paging.
- `WorkspacePresentation.swift:250` defines `.contactSheet = "Contact sheet"` and `LibraryWorkspaceViews.swift:187` switches display when `model.workspacePresentation.display == .contactSheet`.
- **Note:** `FIGMA_TRACEABILITY_MATRIX.md` row `16:334` still notes `"first selected-source page present / all-available-samples requirement not yet met"`, which lags behind the later `LEDGER.md` VIP-RUL-488 checkpoint. Both require native GUI verification to confirm full sample coverage.

### 2.3 Historical Synthetic / Development UI Exposed to the Owner
- **`LibraryWorkspaceViews.swift:383`** (uncommitted working tree): Contains a button labeled **`"Run authorized synthetic reconcile / resume"`** (`arrow.triangle.2.circlepath`) in the Index & System surface, **gated by `if model.indexReconciliationAuthorizedAtStartup && model.indexMutationCapability == "AUTHORIZED_SYNTHETIC_RECOVERY"` (lines 381–382)**. It is therefore dev/qualification copy present in source behind a capability gate rather than unconditionally visible to an ordinary Owner, though it still reflects qualification-era wording inside a production view file.
- **Root / Qualification Seam**: Per `LEDGER.md` (VIP-RUL-483 & VIP-RUL-488), the NUI generated route is compile-time `#if DEBUG` only and accepts only `/private/tmp/vip-qualification-[a-z0-9_]{8}` with blank legacy manifest/index args. However, `FIGMA_TRACEABILITY_MATRIX.md` confirms no release-build stripped-seam provenance audit has been completed yet.

### 2.4 Missing or Incomplete Controls & Visual States
- **Hover scrub (`15:1163`)**: Explicitly **not implemented** (`NOT_OBSERVED` functionally and visually).
- **Grouping semantics (`15:821`, `23:776`)**: Compact and gallery display modes exist in `WorkspacePresentation`, but grouped result semantics/data equivalence are unverified.
- **Appearance / Theme (`15:1303`)**: `WorkspaceAppearance` supports `.system`, `.light`, `.dark` (`WorkspacePresentation.swift:257–261`) and is applied via `.preferredColorScheme(model.workspacePresentation.appearance.colorScheme)` (`PersonalLibraryManagement.swift:349`), but no rendered light-theme screenshot witness exists.
- **Responsive Sizing (`21:1320`, `24:814`)**: `WorkspacePresentation.minimumWindowWidth = 900.0` and `minimumWindowHeight = 620.0` (`WorkspacePresentation.swift:272–273`), matching the design contract, but native resize behavior at 900×620 is `NOT_OBSERVED`.
- **Preview Memory & Concurrency**: Automatic visible-result previews enforce `maximumConcurrentRequests = 3`, 2 MiB per-image cap, 10 MiB decoded cache cap (16 MiB aggregate), cancellation on offscreen/generation change, and distinct `NOT_REQUESTED` / `LOADING` / `AVAILABLE` / `UNAVAILABLE` / `FAILED` states. Native GUI observation of this queue under scroll is `NOT_OBSERVED`.

---

## 3. Complete 30-Frame Traceability Matrix

Columns:
- **Visual**: Visual fidelity vs Figma (`NOT_OBSERVED` = no native screenshot witness)
- **Interact**: Interaction fidelity (`NOT_OBSERVED` / `MISSING` / `PARTIAL`)
- **Backend**: Functional backend connectivity in candidate source
- **Gaps / Duplication / Dev-UI Notes**: Missing controls, duplicated surfaces, or synthetic/dev copy

| # | Frame ID | Figma Frame Name (D4) | Candidate Surface / Source | Visual | Interact | Backend | Gaps / Duplication / Dev-UI Notes |
|---|---|---|---|---|---|---|---|
| 1 | `15:335` | Library / visual gallery | `PersonalLibraryManagementView`, `LibraryWorkspaceView` | NOT_OBSERVED | NOT_OBSERVED | `library_catalog` wired; fixture pending | Automatic previews & readable metadata need populated native run. |
| 2 | `15:466` | Library / filmstrip & contact sheet | `PersonalLibraryManagementView` | NOT_OBSERVED | NOT_OBSERVED | `library_samples` wired (8-sample row paging) | Chronological per-video rows present; native scroll unobserved. |
| 3 | `15:702` | Discover / visual ranked results | `PersonalLibraryDiscoveryView` | NOT_OBSERVED | NOT_OBSERVED | `library_search` + preview queue wired | Populated authenticated generation unobserved. |
| 4 | `15:821` | Discover / grouped compact results | `PersonalLibraryDiscoveryView`, `WorkspacePresentation` | NOT_OBSERVED | NOT_OBSERVED | Compact mode exists | Grouping behavior/data equivalence unverified. |
| 5 | `15:920` | Research / candidate & source context | `PersonalLibraryDiscoveryView`, `SourceContextSamples` | NOT_OBSERVED | NOT_OBSERVED | Candidate window + generation-bound samples | Whole-source thumbnails pending GUI observation. |
| 6 | `15:1095` | Focus / cached visual inspection | `WorkspacePresentation`, selected hit inspector | NOT_OBSERVED | NOT_OBSERVED | Focus layout state exists | State-preserving Research↔Focus transition unobserved. |
| 7 | `15:1163` | Library / hover scrub state | `PersonalLibraryManagementView` | NOT_OBSERVED | **MISSING** | None | **Missing control:** hover scrub not implemented or qualified. |
| 8 | `15:1303` | Library / light theme | Workspace appearance | NOT_OBSERVED | NOT_OBSERVED | `WorkspaceAppearance.light` wired | Actual light-theme rendered screenshot unobserved. |
| 9 | `15:1434` | Research / compact inspector closed | Adaptive split / presentation controls | NOT_OBSERVED | NOT_OBSERVED | `inspectorOpen` persisted | Close/compact behavior unverified in native GUI. |
| 10 | `15:1558` | State board / actions & archive lifecycle | Index & System / Collections | NOT_OBSERVED | NOT_OBSERVED | Lifecycle controls exist | Frame-specific action semantics partial; not exercised in GUI. |
| 11 | `16:334` | Library / full contact sheet | Selected-source contact sheet | NOT_OBSERVED | NOT_OBSERVED | Multi-page `library_samples` load (VIP-RUL-488) | Matrix row lagged behind VIP-RUL-488; full native display unobserved. |
| 12 | `16:427` | Collections / retained candidates | `CollectionsWorkspaceView` | NOT_OBSERVED | NOT_OBSERVED | Persistent collection APIs/UI exist | Restart persistence & seek not exercised in candidate. |
| 13 | `16:508` | Index & System / archive lifecycle | `IndexManagerWorkspaceView` (`LibraryWorkspaceViews.swift`) | NOT_OBSERVED | NOT_OBSERVED | Read-only status + gated reconcile | **Gated dev-UI copy:** button labeled `"Run authorized synthetic reconcile / resume"` (`LibraryWorkspaceViews.swift:383`, behind `indexReconciliationAuthorizedAtStartup && indexMutationCapability == "AUTHORIZED_SYNTHETIC_RECOVERY"` at lines 381–382). |
| 14 | `16:609` | Settings / local and AI routes | Settings form | NOT_OBSERVED | NOT_OBSERVED | Existing settings preserved | Exact frame visual fidelity unobserved. |
| 15 | `17:457` | Research / selected candidate sample 42:22 | Research candidate inspector | NOT_OBSERVED | NOT_OBSERVED | Candidate hit timebase fields available | No matching synthetic fixture/witness. |
| 16 | `17:633` | Focus / selected candidate sample 42:22 | Focus inspector | NOT_OBSERVED | NOT_OBSERVED | Layout exists | Navigation/return behavior unobserved. |
| 17 | `17:702` | Contact sheet / selected source sample 1:02:16 | Selected-source contact sheet | NOT_OBSERVED | NOT_OBSERVED | Source samples authenticated | No matching synthetic fixture/witness. |
| 18 | `17:796` | Research / retained reference (planned) | Collections / Research | NOT_OBSERVED | NOT_OBSERVED | Saved reference display exists | Frame-specific flow unobserved. |
| 19 | `19:519` | Research / expanded evidence | Candidate inspector | NOT_OBSERVED | NOT_OBSERVED | Identity/provenance fields partial | Rendered evidence expansion unobserved. |
| 20 | `19:727` | Source viewer / independently eligible scenario | Source playback inspector | NOT_OBSERVED | NOT_OBSERVED | Playback eligibility checks exist | Fail-closed native playback unobserved. |
| 21 | `21:557` | Discover / ready and explicit route | Discover per-library mode | NOT_OBSERVED | NOT_OBSERVED | Route separation (`indexedLibrary`) | No populated route witness. |
| 22 | `21:710` | Discover / pending new query | Search state | NOT_OBSERVED | NOT_OBSERVED | Busy state exists | Pending interaction unobserved. |
| 23 | `21:873` | Discover / completed with no hits | Search state | NOT_OBSERVED | NOT_OBSERVED | Empty result message implemented | Empty-query response unobserved. |
| 24 | `21:1034` | Discover / runtime unavailable | Search error state | NOT_OBSERVED | NOT_OBSERVED | Sanitized failure path exists | Controlled failure witness unobserved. |
| 25 | `21:1195` | Discover / partial scope and preview states | Ranked results & status | NOT_OBSERVED | NOT_OBSERVED | Result/preview status states exist | Partial generation fixture unobserved. |
| 26 | `21:1320` | Research / minimum 900×620 | Adaptive Research workspace | NOT_OBSERVED | NOT_OBSERVED | Shell min is 900×620 (`WorkspacePresentation.swift`) | Native resize witness unobserved. |
| 27 | `23:677` | Discover / raw compact list | Workspace compact mode | NOT_OBSERVED | NOT_OBSERVED | Display mode exists | Layout output unobserved. |
| 28 | `23:776` | Discover / grouped gallery | Workspace gallery/grouped mode | NOT_OBSERVED | NOT_OBSERVED | Gallery display exists | Grouping semantics and output unobserved. |
| 29 | `24:749` | Discover / terminal request failure | Search error state | NOT_OBSERVED | NOT_OBSERVED | Sanitized failure path exists | Terminal error witness unobserved. |
| 30 | `24:814` | Research / minimum 900×620 next sample | Adaptive Research workspace | NOT_OBSERVED | NOT_OBSERVED | Min-size & sample controls exist | Next-sample interaction unobserved. |

---

## 4. Summary Disposition

- **Total Authoritative Frames:** 30
- **Frames with Native Rendered Screenshot Witness (`PASS`):** **0 / 30**
- **Frames Implemented / Partially Wired in Source:** **29 / 30** (all except `15:1163` hover scrub)
- **Frames Missing Implementation:** **1 / 30** (`15:1163` Library hover scrub)
- **Gated Dev/Synthetic Copy Found:** 1 (`LibraryWorkspaceViews.swift:383` — `"Run authorized synthetic reconcile / resume"`, gated at lines 381–382, not unconditionally visible)
- **Required Next Step for Visual Sign-Off:** Reconnect a read-only Figma MCP session (or export reference PNGs) **and** capture native candidate screenshots across a populated generated library fixture for all 30 frames (especially Filmstrip, Contact Sheet, Light Theme, 900×620 minimum window, and error/empty/loading states).
