# Product & Information Architecture — VIP-UI-RESEARCH-01E (Domain A)

**Date:** 2026-12-12  
**Role:** Domain A Specialist (Product Design & Information Architecture)  
**Scope:** Independent, critical investigation of VIP's product structure, navigation, first-launch, everyday workflows, search/discovery, archive organization, workspace selection, contextual inspection, collections, settings, diagnostics, progressive disclosure, customization, discoverability, and cognitive load.  
**Status:** Design Research / Documentation Only. No production code modified.

---

## 1. Grounding & Provenance Legend

All claims in this document use the required provenance labels:
- `VERIFIED_SOURCE_CODE`: Directly observed in files in this worktree (`PRODUCT.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `src/vip_fvs/`, `native/source-authority/`).
- `OBSERVED_VISUAL_REFERENCE`: Directly observed in prior design exploration artifacts (`DEEP-DIVE-SPECIFICATION-01D.md`, `WIREFRAME-WALKTHROUGH-01D.md` in `adaptive_workspace_design`).
- `EDITORIAL_INFERENCE`: Analytical synthesis or critique derived from verified constraints.
- `PROPOSED`: New architectural or UX recommendation for VIP.
- `NOT_OBSERVED`: Referenced in handoffs/specs (e.g., `desktop_workspace.py`, `preview_catalog.py`, `SharedRetrievalViews.swift`, `mcp_server.py` on the engineering branch) but not present in this worktree's local file tree.

---

## 2. Executive Critique: Challenging Prior Assumptions

Prior design exploration (`DEEP-DIVE-SPECIFICATION-01D.md`, `WIREFRAME-WALKTHROUGH-01D.md`) established a solid safety baseline (non-color-only availability badges, generation-stamped cancellation, durable content-addressed collection refs). However, it made **five structural assumptions** that create friction at ~400-hour archive scale (`EDITORIAL_INFERENCE`):

1. **Conflating Catalog Filtering with Semantic Search in One `QueryBar` (`OBSERVED_VISUAL_REFERENCE` → Challenged):**
   - *Prior assumption:* A single global `QueryBar` in the Top Bar auto-transitions the user from `Library` to `Search`.
   - *Why it fails:* In a performing-arts archive, **filtering the catalog** (e.g., *"show offline Disk B files"* or *"find `swan_rehearsal_01`"*) and **semantic moment discovery** (e.g., *"fouetté turns center stage"*) are distinct cognitive tasks. Auto-switching workspaces on keystroke surprises users, destroys `Library` scroll/filter state, and risks triggering expensive/slow semantic queries when simple metadata filtering was intended.
2. **Treating `Collections` as a Secondary Popover (`Cmd+B`) (`OBSERVED_VISUAL_REFERENCE` → Challenged):**
   - *Prior assumption:* `Library` and `Search` are full-screen workspaces; `Collections` is a drawer/popover.
   - *Why it fails:* With automated Reels/NLE export parked (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`), **curating, annotating, and verifying source-attributed moment selections IS the primary user deliverable**. A cramped popover cannot support comparing 20+ saved moments, checking offline disk dependencies across a collection, or organizing multi-source selections.
3. **Omitting `Index Manager` and `Settings` from Primary Navigation (`OBSERVED_VISUAL_REFERENCE` vs. `VERIFIED_SOURCE_CODE`):**
   - *Prior assumption:* `PRODUCT.md` specifies five surfaces (`AI Search`, `Video Library`, `Collections`, `Index Manager`, `Settings`), yet 01D wireframes only show `Library | Search | Collections(3) | Index: Ready`.
   - *Why it fails:* In a quality-first, multi-scale local indexing system with partial/stale coverage and explicit AI disclosure boundaries (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`), `Index Manager` is not an "advanced hidden dialog"—it is where users understand *what is searchable* and *why a query missed footage*.
4. **Global Binary `Minimal` / `Dense` Toggle (`Cmd+Shift+M`) (`OBSERVED_VISUAL_REFERENCE` → Challenged):**
   - *Prior assumption:* One global toggle switches the entire app between `Minimal` and `Dense`.
   - *Why it fails:* Visual browsing (`Library`) benefits from `Minimal` density (clean contact sheets), whereas result verification (`Search` / `Inspector`) requires `Dense` evidence truth (PTS range, evidence class, rank, coverage). A global binary toggle forces an awkward compromise.
5. **Passive `Library` Cold Start (`OBSERVED_VISUAL_REFERENCE` → Challenged):**
   - *Prior assumption:* App always cold-starts in `Library` grid.
   - *Why it fails:* For an AI-first discovery tool, cold-starting in a raw file grid reinforces a "local file manager" mental model rather than "natural-language discovery," while cold-starting in an empty `Search` view feels broken when disks are offline or unindexed.

---

## 3. Product Structure & Information Architecture

### 3.1 Core Mental Model: Four Primary Workspaces + One Persistent Inspector (`PROPOSED`)

Instead of 2 tabs + hidden drawers, VIP's IA should map cleanly to the **four core user jobs** (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`), plus a **contextual Inspector**:

| Surface | Primary User Job | Persistence & Scope |
|---|---|---|
| **1. Discover (`AI Search`)** | Natural-language & alias-aware moment discovery across indexed sources; AI query expansion + local fallback. | Session-scoped query/results; `Source-Grouped` or `Flat Moments` view. |
| **2. Library (`Video Library`)** | Visual catalog browsing, source-level health/offline status, metadata filtering, filmstrip scrubbing. | Virtualized catalog (`>50` sources); local filter bar distinct from semantic search. |
| **3. Collections** | Curating, ordering, annotating, and verifying durable content-addressed moment refs (`content_digest` + `native_pts_range`). | Durable local store; survives restarts, offline disks, and index rebuilds. |
| **4. Index & System (`Index Manager` + `Settings`)** | Coverage truth (indexed vs. unindexed vs. stale), multi-scale profile selection, AI/MCP connection & disclosure authority, diagnostics. | Versioned profiles & explicit custody/disclosure controls. |
| **Contextual `Inspector`** *(Right Drawer / Split)* | Deep evidence inspection: duration-spread contact sheet, PTS-native bounds, assertion evidence class, playback/seek (when authorized & online). | Opens from `Discover`, `Library`, or `Collections`; `Esc` restores exact originating focus. |

### 3.2 Navigation & Persistent Chrome (`PROPOSED`)
- **Left Rail (Collapsible, Icon + Label) or Compact Top Bar:** Houses the 4 primary workspaces (`Discover`, `Library`, `Collections` with item count, `Index & System` with coverage/health badge).
- **Separated Input Model:**
  - `Discover` owns the **Semantic `QueryBar`** (AI-assisted + Local Fallback pill, French/Turkish/phonetic alias hints).
  - `Library` owns a **Local Catalog Filter** (filename, disk/volume, indexed/offline/stale status)—fast, zero-AI, zero-workspace-switch.
  - Global `Cmd+K` (or `/`) opens a **Command/Search Palette** that lets the user choose: *"Search moments for '...'"* (jumps to `Discover`) or *"Filter library for '...'"* (jumps to `Library`).

---

## 4. Lifecycle & Everyday Workflows

### 4.1 First-Launch & Cold-Start States (`PROPOSED`)
VIP must handle four distinct cold-start realities honestly without blocking startup (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`, `01_CURRENT_STATE_AND_HANDOFF.md`):
1. **Empty / Zero-Source Archive:** Guided onboarding card: *"Add a local folder or connect an indexed catalog"* + clear explanation that VIP never modifies source bytes.
2. **Indexed Catalog, Offline Source Disks:** Cold-start shows cached catalog/previews immediately; offline sources display `SOURCE_ABSENT` (text + icon, never color-only) with last-known volume name.
3. **Partial / Stale Index:** Top-level status badge (`Index: Partial X/Y` or `Stale`) + one-click link to `Index Manager` to inspect what is excluded.
4. **AI Disconnected / Disclosure Denied:** App launches normally; `Discover` displays `Local Fallback` mode (lexical + local embedding/metadata search) with an explicit explanation of what is unavailable without AI expansion.

### 4.2 Everyday Discovery Workflow (`PROPOSED`)
1. **Query (`Discover`):** User types natural language (e.g., *"pas de bourrée"* or Turkish/phonetic alias). If AI is connected, VIP shows expanded/rewritten query terms transparently (not as hidden magic) and allows toggling to `Local Fallback`.
2. **Triage (`Source-Grouped` vs. `Flat Moments`):** Users scan filmstrip cards. Toggling grouping **never** mutates raw rank, evidence class, or omitted-hit counts (`OBSERVED_VISUAL_REFERENCE`, `EDITORIAL_INFERENCE`).
3. **Inspect (`Inspector`):** Clicking or pressing `Enter`/`Space` opens `Inspector` with duration-spread contact sheet, exact `native_pts_range`, and assertion class (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, or `NOT_OBSERVED` status). If `VIDEO_WINDOW` actions are unavailable on the current route, playback/seek controls are explicitly disabled with the reason—never fabricated (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`).
4. **Curate (`Collections`):** `Cmd+S` saves the durable ref. In `Collections`, the user reviews all saved moments across sources, adds notes, and sees at a glance which refs are currently `Online` vs. `SOURCE_ABSENT`.

---

## 5. Archive Organization, Scale & Truthfulness

- **>50-Source Virtualization (`OBSERVED_VISUAL_REFERENCE`, `EDITORIAL_INFERENCE`):** Never derive archive totals from the current page. Display `Showing 1–50 of N known sources` (or `50+ (total unknown)`).
- **Provisional vs. Action-Time Identity (`EDITORIAL_INFERENCE`):** Listing/scrolling uses lightweight path/stat provisional status; full `content_digest` verification runs at action-time (playback, seek, collection commit) to avoid saturating disk I/O on a ~400-hour archive.
- **Immutable Sources (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`):** No delete, rename, or auto-deduplication actions in the UI. Duplicate/match results are surfaced as `MATCHED` evidence, never as destructive cleanup prompts.

---

## 6. Settings, Advanced Diagnostics & Progressive Disclosure

### 6.1 Three-Tier Progressive Disclosure (`PROPOSED`)
Instead of a blunt global `Minimal`/`Dense` switch:
1. **Tier 1 — Default Clean Surface:** Visual thumbnails/filmstrips, title, duration, `AvailabilityBadge` (`SOURCE_ABSENT`, `Offline`), and primary evidence badge.
2. **Tier 2 — Per-Workspace Density:** `Library` defaults to `Minimal` (visual browse); `Discover` and `Collections` default to `Dense` (ranks, PTS ranges, evidence classes, coverage). Remembered per workspace.
3. **Tier 3 — Diagnostics & Provenance Drawer (in `Index & System` + `Inspector`):** Exposes `index_generation_id`, `content_digest`, `source_id`, `VIDEO_WINDOW` route eligibility, MCP server status, AI disclosure/account boundary, and W06 containment/custody status (`VERIFIED_SOURCE_CODE`: `01_CURRENT_STATE_AND_HANDOFF.md`) without cluttering everyday browsing.

### 6.2 Discoverability & Cognitive Load Guardrails (`PROPOSED`)
- **Keyboard-First, Mouse-Friendly:** Retain 01D's keyboard map (`Cmd+1..4` for the 4 workspaces, `Cmd+K` for palette, `Shift+Left/Right` for cached scrub, `Esc` for focus restoration), and surface a `?` shortcut cheat-sheet.
- **Evidence-Class Literacy:** Use plain-language tooltips on `VISUALLY_OBSERVED` vs. `MATCHED` vs. `EDITORIAL_INFERENCE` so users never mistake a semantic candidate window for a frame-accurate cut (`VERIFIED_SOURCE_CODE`: `PRODUCT.md`).
- **Stale-Generation Fencing:** When the index updates mid-session, keep `query_snapshot` and `raw_hits` visible, invalidate transient action tokens, and show a non-destructive *"Index updated — Re-run query"* banner.
