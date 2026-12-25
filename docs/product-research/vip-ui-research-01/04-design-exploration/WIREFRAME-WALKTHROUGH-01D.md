# VIP-UI-RESEARCH-01D — Static Wireframe Walkthrough (`Library` → `Search` → `Inspector`)

**Date:** 2026-12-12  
**Status:** Design exploration / Owner review pending. Documentation only.  
**Parent Assessment:** [ANTIGRAVITY-MINI-SWARM-ASSESSMENT.md](./ANTIGRAVITY-MINI-SWARM-ASSESSMENT.md)

---

## 1. Synthetic-Placeholder Journey

### Step 1: Cold Start in `Library` (Cached Catalog, No AI/Decoder Required)
```text
[Top Bar: (Library*) | Search | [QueryBar: "Search moments or videos..."] | (Min / Dense*) | Collections(3) | Index: Ready]
+----------------------------------------------------------------------------------------------------------------------+
| [Filters: All Sources | Offline(1) | Indexed]  Sort: Name                                                          |
| +-------------------------------+  +-------------------------------+  +-------------------------------+              |
| | [Thumb: swan_rehearsal_01]    |  | [Thumb: stage_cam_b_04]       |  | [Thumb: archive_tape_09]      |              |
| | swan_rehearsal_01.mov  14:22  |  | stage_cam_b_04.mov     08:10  |  | [OFFLINE: Drive disconnected] |              |
| | [Indexed] [Cached Scrub]      |  | [Indexed] [Cached Scrub]      |  | archive_tape_09.mov    22:05  |              |
| +-------------------------------+  +-------------------------------+  +-------------------------------+              |
+----------------------------------------------------------------------------------------------------------------------+
```
- **`Minimal` vs `Dense`:** `Minimal` hides the filter bar, metadata, and coverage tags, keeping only title, thumbnail, and critical `[OFFLINE]`/`[Consent]` badges.

### Step 2: Typing in `QueryBar` → Smooth Transition to `Search`
```text
[Top Bar: Library | (Search*) | [QueryBar: "fouette turns center stage" (AI + Local Fallback)] | (Min / Dense*) | Col(3)]
+----------------------------------------------------------------------------------------------------------------------+
| View: [Source-Grouped* | Flat Moments]   Scope: 42 Indexed Sources   Mode: AI-Assisted (Local Fallback Ready)        |
| v swan_rehearsal_01.mov (3 hits, top rank #1)                                                                        |
|   +-----------------------+  +-----------------------+  +-----------------------+                                    |
|   | [Filmstrip 04:12-04:28]  | [Filmstrip 09:01-09:15]  | [Filmstrip 11:40-11:52]                                    |
|   | #1 VISUALLY_OBSERVED  |  | #4 VISUALLY_OBSERVED  |  | #7 MATCHED            |                                    |
|   | Hover/Arrow: Scrub    |  | Hover/Arrow: Scrub    |  | Hover/Arrow: Scrub    |                                    |
|   +-----------------------+  +-----------------------+  +-----------------------+                                    |
+----------------------------------------------------------------------------------------------------------------------+
```
- **Behavior:** Preserves raw ranks (`#1`, `#4`, `#7`) and evidence classes; toggling `Flat Moments` ungroups without rerunning the query. Hover or `Left`/`Right` arrow keys scrub cached cells.

### Step 3: Opening `Inspector` (Contact Sheet, `VIDEO_WINDOW` Gap, Collection Save)
```text
+-------------------------------------------------------+--------------------------------------------------------------+
| [Search Results (kept in place, #1 selected)]         | [Inspector Drawer: swan_rehearsal_01.mov @ 04:12-04:28] [X]  |
|   [Filmstrip #1 *Selected*]                           | +----------------------------------------------------------+ |
|                                                       | | [Duration-Spread Contact Sheet: 6-12 distributed tiles]  | |
|                                                       | +----------------------------------------------------------+ |
|                                                       | Evidence: VISUALLY_OBSERVED (PTS-native: 04:12.40 - 04:28.10)|
|                                                       | [Play / Seek: UNAVAILABLE - VIDEO_WINDOW actions disabled    |
|                                                       |  on current route; inspect contact sheet or open source]     |
|                                                       | [+ Save to Collection]  [Copy Durable Ref]                   |
+-------------------------------------------------------+--------------------------------------------------------------+
```
- **Continuity:** Closing `Inspector` or switching back to `Library` retains query, selection, and saved Collection refs.

---

## 2. State-Transition & Availability-Truth Matrix

| State / Event | `Library` | `Search` | `Inspector` |
|---|---|---|---|
| **1. Offline / absent source** | Card renders cached metadata + explicit `SOURCE_ABSENT` badge (text+icon, not color-only). No silent rebinding or deletion. | Raw hit remains in results with `SOURCE_ABSENT` status; rank preserved. Collection save allowed (durable ref). | Inspector opens with cached contact sheet/metadata; playback/seek disabled with reason: *"Source unavailable at last known path"*. |
| **2. `VIDEO_WINDOW` action unavailable** *(per `SharedRetrievalViews.swift`)* | N/A (source-level browse). | Candidate card shows semantic window & evidence class (`MATCHED`/`VISUALLY_OBSERVED`), marks playback/similarity actions disabled. | Inspector disables playback, seek, similarity, and collection actions with explicit `NOT_OBSERVED` / route-unavailable reason; no fabricated seek. |
| **3. Stale generation on workspace switch** | Preserves scroll/density; displays generation-mismatch banner if index updated. | Preserves query snapshot & raw hits without silent rerun; marks transient action authority stale with explicit *"Re-run query"* CTA. | Preserves durable collection refs; invalidates transient playback/action handles and explains next safe action. |
| **4. Preview fetch cancellation & keyboard focus** | Scroll-away or switch to `Search` cancels in-flight tile preview fetches; focus moves to `QueryBar` or returns to last focused card. | Switching to `Inspector` cancels offscreen grid fetches; keyboard scrub (`←`/`→`) steps cached contact-sheet cells without live decode. | Closing `Inspector` disposes player/texture handles and restores focus to the exact originating candidate/source card. |
