# Rejected and Downgraded Findings

**Campaign:** `VIP-INDEPENDENT-OPERATIONAL-AUDIT-01`  
**Role:** `verifier` (Independent Verifier)  
**Audited Candidate:** `d63a8e726186c6ef757916504238bc42a481596e` (tree `7ed9a9a3f78b934727be5525735d56d38fac2ebb`)  
**Status:** `COMPLETE`

This document records every finding rejected or downgraded during independent adversarial verification (`FALSE_POSITIVE`, `ALREADY_MITIGATED`, `HISTORICAL_ONLY`, or severity downgrade), with exact code/test evidence supporting the rejection or adjustment.

## Summary Table

| Finding ID | Workstream | Specialist Severity | Final Severity | Disposition | Basis Summary |
|---|---|---|---|---|---|
| `VIP-AUD-D001` | D (`prod-audit`) | P1 | **P2** | `VERIFIED_DEFECT` (severity downgrade) | `.disabled(busy \|\| model.isWorking)` at `PersonalLibraryManagement.swift:128` blocks UI library switching and new searches during in-flight playback resolution; remaining risk is `onDisappear` lifecycle race. |

## Detailed Rejection & Downgrade Records

### `VIP-AUD-D001` — Severity Downgrade (P1 → P2)
- **Claimed Issue:** `play(_:)` (`apps/macos/VIPDesktop/Sources/PersonalLibraryManagement.swift:85-89,134-168`) does not capture library/generation/request token before `await model.manageLibrary(...)`, allowing switching libraries or starting a new search while playback resolution is in-flight to let the resumed task overwrite `player` and play stale video.
- **Adversarial Evidence:**
  - `PersonalLibraryManagement.swift:138` sets `busy = true` synchronously before launching the `Task`.
  - `PersonalLibraryManagement.swift:128` applies `.disabled(busy || model.isWorking)` to the entire `VStack` containing `Picker("Library", selection: $selection)` and `Button("Find moments")`.
  - Therefore, normal user interaction **cannot** switch libraries or start a new search while `play(_:)` is awaiting `model.manageLibrary(...)`.
  - The defect **is still real** for view lifecycle transitions (specifically `onDisappear` at line 130 clearing `player = nil` while `manageLibrary(...)` is in-flight, allowing the resumed `Task` to assign `player = next` and call `next.play()` after disappearance), and adding a token check is still advisable.
- **Adjustment:** Retained as `VERIFIED_DEFECT`, downgraded from **P1 → P2**.

## Note on Rejected Claims

Zero P0/P1 findings from Workstreams A, B, C, or D were found to be `FALSE_POSITIVE`, `ALREADY_MITIGATED`, or `HISTORICAL_ONLY`. All 18 P1 findings were independently traced to exact code lines at `d63a8e726186c6ef757916504238bc42a481596e`: 14 `VERIFIED_DEFECT` (13 P1, 1 downgraded to P2) and 4 `VERIFIED_LIMITATION` (P1).
