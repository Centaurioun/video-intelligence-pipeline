# VIP-UI-RESEARCH-01D — In-Depth UX, Architecture & Adversarial Qualification Specification

**Date:** 2026-12-12  
**Status:** Design exploration / Owner review pending. Documentation only.  
**Parent Assessment:** [ANTIGRAVITY-MINI-SWARM-ASSESSMENT.md](./ANTIGRAVITY-MINI-SWARM-ASSESSMENT.md) | **Walkthrough:** [WIREFRAME-WALKTHROUGH-01D.md](./WIREFRAME-WALKTHROUGH-01D.md)

---

## 1. Keyboard Navigation & Accessibility Map (`Library` → `Search` → `Inspector`)

| Context | Key / Shortcut | Action & Focus Behavior |
|---|---|---|
| Global | `Cmd+1` / `Cmd+2` | Switch `Library` / `Search` (preserves shared session; restores per-workspace scroll/focus) |
| Global | `Cmd+F` or `/` | Focus `QueryBar` (selects existing query text) |
| Global | `Cmd+Shift+M` | Toggle `Minimal` / `Dense` presentation (retains current focus) |
| Global | `Cmd+B` | Open/close `Collections` drawer/popover |
| `Search` | `Cmd+G` | Toggle `Source-Grouped` / `Flat Moments` (keeps selected item in view) |
| Grid / Strip | `Arrow Keys` | Move card selection; `Home`/`End` jump to first/last |
| Card (Focused) | `Shift+Left` / `Shift+Right` | Step cached contact-sheet / filmstrip scrub cells (no live decode) |
| Card (Focused) | `Enter` or `Space` | Open `Inspector` for selected source/moment (focus moves to `Inspector` header) |
| Card / `Inspector` | `Cmd+S` | Save/toggle durable ref in active Collection |
| `Inspector` | `Esc` | Close `Inspector` and restore focus to exact originating card |

- **Non-Color-Only Status:** All availability, offline, stale, and consent indicators use text + icon badges (`AvailabilityBadge`), remaining visible even in `Minimal` mode.

---

## 2. Edge-Case UX Flows & Collection Continuity

- **>50-Source Catalog Pagination / Virtualization:** `Library` uses a virtualized grid with explicit `Showing 1–50 of N known sources` or `50+ (total unknown)`—never deriving archive totals from the current page. Offscreen tile decodes cancel on scroll/page.
- **Partial / Stale Index Coverage:** Top Bar displays `Index: Partial (X/Y)` or `Stale` (text+icon). `Search` displays an explicit scope banner (*"Searched X of Y sources; Z unindexed"*). Unindexed sources remain visible in `Library`.
- **AI-Disconnected Direct Local Fallback:** When AI/MCP is disconnected or disclosure-denied, `QueryBar` shows a `Local Fallback` pill and queries local indexed metadata/lexical/local-embedding routes without blocking startup or requiring an account/network.
- **Offline / Reconnected Source Transitions:**
  - *Disconnect:* Card immediately shows `SOURCE_ABSENT` + cached thumbnail/metadata; playback/seek disabled with *"Source unavailable at last known path"*.
  - *Reconnect:* Provisional availability updates to `Available (Unverified)` until action-time digest verification passes; no silent path-only rebinding.
- **Durable Collection Refs:** Collections store content-addressed refs (`content_digest`, `source_id`, `native_pts_range`, `evidence_class`, `saved_at`)—never fragile file paths alone. They survive workspace switches, app restarts, and index rebuilds. Notes, tags, and ordered storyboards remain conditional schema fields.

---

## 3. Concrete Reuse, Cache & State-Persistence Boundaries (Synthesis §4)

### Backend vs. Native UI Boundary
- **Python Core / Bridge (`desktop_workspace.py`, `preview_catalog.py`):** Owns source admission, full-digest identity verification, index generation/manifest management, query execution, `VIDEO_WINDOW` eligibility, and evidence-class assignment (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`).
  - *`>50-source` / `STATUS_ONLY` fix:* Return explicit `total_known_count`, `page_cursor`, and `coverage_state` (`COMPLETE`/`PARTIAL`/`UNKNOWN`) from backend; separate `STATUS_ONLY` preview from actual manifest-delta reconciliation.
  - *Full-digest I/O fix:* Use cheap provisional availability (path/stat) for listing/scrolling; reserve full-digest verification for action-time authority (playback/seek/collection-commit).
  - *0–5s synthetic-only preview gap:* Extend derivative generation to support duration-spread contact sheets and match-context strips as separately budgeted, non-`MEASURED` preview artifacts; label 0–5s synthetic previews honestly.
- **Native Shell / Shared Components (`SharedRetrievalViews.swift`):** Owns virtualized grid/list rendering, `Minimal`/`Dense` layout projection, keyboard/scrub interaction, and explicit availability/disabled-reason badges. Never fabricates seek or point references when `VIDEO_WINDOW` marks actions unavailable.

### Byte-Budgeted Shared Preview Cache & Cancellation
- **Three Separate Budgets:** (1) *Decoded Image / GPU Texture Cache* (strict byte cap, evicts offscreen/unmounted workspace textures first); (2) *Disk / File Derivative Cache* (bounded content-addressed store shared across `Library`, `Search`, `Inspector`); (3) *In-Flight Decode / Fetch Queue* (bounded concurrency; never spawns a decoder or model per tile/workspace).
- **Generation-Stamped Cancellation:** Every preview request carries `(workspace_id, generation_id, source_id, offset_spec)`. Scroll-away, workspace switch, or index generation bump cancels in-flight tokens and drops late-arriving results with mismatched `generation_id`.

### State-Persistence Schema Separation
- **UI Preferences** *(persisted locally, versioned)*: `{ active_workspace, density_mode, sort_order, grouping_mode, panel_sizes }`. No credentials, no paths-as-identity.
- **Transient Session Handles** *(in-memory only, invalidated on generation change)*: `{ session_id, index_generation_id, query_snapshot, raw_hits, active_selection, action_authority_tokens }`. On generation mismatch, retain `query_snapshot` and `raw_hits` for display, invalidate `action_authority_tokens`, and surface *"Re-run query"* CTA.
- **Durable Collection Refs** *(persisted separately)*: `{ collection_id, items: [{ content_digest, source_id, native_pts_range, evidence_class, saved_at }] }`.

---

## 4. Adversarial Failure Modes & Synthetic-Prototype Acceptance Tests

### Concrete Failure Modes & Mitigations
1. **`QueryBar` Auto-Transition Surprise:** Typing in `Library` auto-switching to `Search` can confuse users intending to *filter* `Library` by filename/tag. *Mitigation:* Distinguish local `Library` filter vs. `Search` query, or provide an explicit, predictable transition with one-click return.
2. **Cache Thrashing (`Library` ↔ `Search`):** `SourceCard` and `MomentFilmstripCard` compete for the same decode cache. *Mitigation:* Viewport/active-workspace eviction priority.
3. **Stale-Generation Race Conditions:** Slow async `Search` or preview fetches completing after a generation bump. *Mitigation:* Strict `(generation_id, request_id)` fencing at `SharedApplicationSession`.
4. **Accessibility & Focus Traps:** `Inspector` open/close or `Minimal/Dense` toggle dropping focus. *Mitigation:* Deterministic focus restoration to originating card on `Esc`.
5. **`Minimal` Mode Hiding Critical Truth:** Collapsing metadata must never hide `AvailabilityBadge` (`SOURCE_ABSENT`, `VIDEO_WINDOW` disabled reasons) or Strict/Personal consent indicators (C7).
6. **Grouping-vs-Rank Drift:** Toggling `Source-Grouped` vs. `Flat Moments` must never alter raw rank, evidence class, or omitted-hit semantics.

### Proposed Synthetic-Prototype Acceptance Tests (Measurable, No Invented Budgets)
1. **Cold-Start & >50-Source `Library` Truthfulness:** Load >50 synthetic sources (offline, stale, unverified). *Measure:* cold-start first-paint latency, bytes read during listing, displayed counts. *Pass:* Zero full-file digest I/O per item on listing; truthful total vs. page count; `STATUS_ONLY` not presented as real delta.
2. **`QueryBar` & Workspace-Switch State Integrity:** `Library` → query → `Search` (toggle `Source-Grouped`/`Flat`) → `VIDEO_WINDOW` in `Inspector` → `Library` → `Search`. *Measure:* query rerun count, scroll/selection delta, `VIDEO_WINDOW` action state. *Pass:* Zero silent reruns; selection/scroll preserved; `VIDEO_WINDOW` shows explicit unavailable reasons.
3. **Preview Gap & Cache-Bounded Scrubbing:** Scrub across `SourceCard` (0–5s synthetic previews) and `MomentFilmstripCard` while rapidly switching `Library` ↔ `Search`. *Measure:* peak decoded-image/texture memory, active decode threads, frame drops. *Pass:* Zero live decode on hover; cache stays within byte bound; 0–5s previews labeled honestly as early-sample/synthetic.
4. **Stale-Generation & Cancellation Fencing:** Trigger slow `Search` + preview fetch, then immediately issue new query/generation invalidation. *Measure:* rendered `generation_id`, orphaned fetch count. *Pass:* 100% stale responses discarded; durable `Collections` refs intact; transient action authority invalidated.
5. **Keyboard-Only & `Minimal`-Mode Critical Visibility:** Complete full `Library` → `Search` → `Scrub` → `Inspector` → `Minimal/Dense` flow via keyboard only. *Measure:* focus-loss events, unreachable controls, `AvailabilityBadge`/consent visibility in `Minimal` mode. *Pass:* 100% keyboard operable with restored focus; critical badges visible without color-only cues.
