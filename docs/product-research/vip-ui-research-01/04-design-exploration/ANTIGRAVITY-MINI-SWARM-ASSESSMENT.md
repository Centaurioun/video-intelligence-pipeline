# VIP-UI-RESEARCH-01D — Adaptive Workspace Design Mini-Swarm Assessment

**Date:** 2026-12-12  
**Status:** Design exploration / Owner review pending. Documentation only.  
**Inputs:** Consolidated Synthesis ([RESEARCH-SYNTHESIS-AND-ADAPTIVE-WORKSPACE.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/cb1bb88a6f08d7763928d228099244284068d697/docs/product-research/vip-ui-research-01/03-synthesis/RESEARCH-SYNTHESIS-AND-ADAPTIVE-WORKSPACE.md)), Research A ([PR #340](https://github.com/Centaurioun/video-intelligence-pipeline/pull/340)), Research B ([PR #339](https://github.com/Centaurioun/video-intelligence-pipeline/pull/339)).  
**Scope:** Quota-constrained two-worker design exploration (UX + Modular Architecture) and coordinator synthesis. No product code, no framework selection, no backend/model/Gate changes.

---

## 1. Executive Synthesis & Recommended Direction

**Recommended Initial Arrangement:** **Concept A — Task-Led Presets** starting with **two core presets (`Library` + `Search`, each with an integrated `Inspector` drawer/pane)**, plus an **orthogonal `Minimal / Dense` presentation toggle**. A third `Research / Compare` preset is deferred as a bounded, additive layout descriptor.

- **Why:** Delivers a clean-sheet end-user experience on day one without Concept C's dual-pane density overhead or Concept B's cramped 3-way split, while exercising the shared component + shared session architecture so adding a 3rd preset later requires zero core/engine changes.
- **Core Architectural Principle:** One application shell, one shared discovery core/bridge, one byte-budgeted preview cache, and typed workspace descriptors. Switching workspaces changes **presentation only**—never AI mode, model, index, Strict/Personal profile, or authorization.

---

## 2. Workspace Concepts (UX Exploration)

All three concepts share one product shell, one discovery core, and one session state (query snapshot, scope, selected source/moment, durable collection refs, availability). Minimal vs. information-dense is an orthogonal density/focus toggle, not a separate workspace.

### Concept A: Task-Led Presets (`Library | Search | Research`) — **Recommended**
```text
[Top Bar: Presets(Library|Search|Research) | Query+Scope | Density(Min/Dense) | Collections | Index/Status]
+---------------------------------------------------------------------------------------------------+
| (Library)   [Filters] | [Grid of Source Cards: cover + cached scrub + offline/coverage badge]     |
| (Search)    [Query/AI+Fallback] | [Toggle: Source-Grouped / Flat Moments] | [Filmstrip Cards]     |
| (Research)  [Saved/Results List] | [Contact Sheet / Chronological Strip] | [Inspector + Player*]  |
+---------------------------------------------------------------------------------------------------+
```
- **Workflow:** Start in `Library` (cached catalog, no AI/decoder/network required) or `Search` → run AI-first query (with direct local fallback) → toggle Source-Grouped vs. Flat Moments → open selected item in `Inspector` / `Research` for contact sheet, moment inspection, playback* (only when route-eligible), and saving to Collections.
- **Pros:** Clear mental model per task; low cognitive load; Minimal mode stays clean while keeping critical availability/offline badges visible.
- **Cons:** Requires explicit preset switch for deep comparison; must preserve scroll/selection across switches.
- **Visible vs. Hidden:** Active preset canvas + top bar + critical availability/offline reasons always visible; non-active panels, technical index details, and raw scores hidden behind progressive disclosure/Inspector.

### Concept B: Unified Canvas + Adaptive Inspector
```text
[Top Bar: Search/Filter Bar (AI+Local) | Group(Source/Moment) | View(Grid/Strip) | Density | Collections]
+-----------------------------------+---------------------------------------------------------------+
| [Collapsible Left Rail]           | [Main Stage: Source Grid OR Moment Filmstrips]                |
|  - Collections & History          |  (Hover/keyboard cached scrub on cards)                       |
|  - Offline/Index Scope            +---------------------------------------------------------------+
|  - Saved Filters                  | [Adaptive Bottom/Right Inspector: Contact Sheet + Player* + Meta]
+-----------------------------------+---------------------------------------------------------------+
```
- **Workflow:** Launches directly into unified stage; typing a query transitions Source Grid to Moment Filmstrips; selecting a card opens the Inspector.
- **Pros:** Zero-friction transition between browse, search, and inspect; strong continuity via persistent left rail.
- **Cons:** Cramped on smaller screens when rail + stage + inspector are open; harder to optimize for pure-library vs. deep-comparison.

### Concept C: Split-Stage Workbench (Dual-Pane Browse/Search + Persistent Pinboard)
```text
[Top Bar: Workspace Mode(Browse|Search|Compare) | Query+Scope | Density | Index/Status]
+---------------------------------------------------+-----------------------------------------------+
| [Left Pane: Library / Search Results]             | [Right Pane: Pinboard / Inspection Stage]     |
|  - Source-Grouped or Flat Moments                 |  - Pinned Source/Moment Contact Sheets        |
|  - Cached hover/keyboard scrub                    |  - Side-by-side comparison + Player*          |
|  - Offline/stale badges                           |  - Active Collection / Research Notes         |
+---------------------------------------------------+-----------------------------------------------+
```
- **Workflow:** Left pane handles discovery; right pane holds pinned candidates, contact sheets, and active Collection for side-by-side comparison.
- **Pros:** Best for cross-source moment comparison and collection building.
- **Cons:** High visual density by default; Minimal mode must collapse right pane; overkill for quick single-video lookup.

---

## 3. Modular UI Composition & Resource Boundaries

### Minimum Useful Modular Boundaries
1. **Product Shell:** Top-level navigation, workspace switcher, global capability triggers (`Index`, `Settings`, `Collections`), and persistent status/consent banners.
2. **Workspace Descriptor:** Typed, bounded preset configuration + orthogonal `Minimal / Dense` toggle. No retrieval, policy, or layout-DSL logic.
3. **Shared Presentation Components:** Pure-view modules accepting explicit data/capability projections and emitting user intent (`SourceCard`, `MomentFilmstripCard`, `Thumbnail/Atlas`, `ContactSheet`, `Filmstrip/Scrub`, `SourceInspector`, `Player*`, `QueryBar`, `AvailabilityBadge`, `CollectionAction`). Components must **not** hash, decode, retrieve, or authorize independently.
4. **Shared Application Session:** Single in-memory coordinator for current query snapshot (original/effective intent, scope), raw hits/ranks, stable IDs, selected occurrence/candidate, durable references, capability/availability projection, and backend/bridge handles.
5. **Core & Cache Services:** Single shared Python/native bridge, one byte-budgeted decode/preview cache, and independent MCP/CLI peers.

### State, Lifecycle & Authority Rules
- **Shared vs. Workspace-Local State:** Shared session holds query, results, selection, and availability; workspace-local holds scroll position, panel sizes, sort/view density, and focus. Switching workspaces preserves shared state without silent query reruns.
- **Preferences vs. Durable Collections:** Persist UI preferences (active workspace, density, sort/panel prefs) separately from durable collection truth (content-addressed source/candidate references) and transient session handles. Never store credentials in layout config.
- **Lazy Loading & Cancellation:** Mount active workspace views on demand; dispose offscreen decoded images and player handles on unmount/scroll-away. Cancel orphaned preview fetches on scroll/workspace switch and ignore stale request generations. Shared search/index jobs must **not** cancel when an initiating view unmounts.
- **Single-Instance Core/Cache:** Enforce one shared core/bridge instance and bounded decode/inference queues. Static-first previews (no live decode per hover). Never instantiate a model, worker, or decoder per tile or per workspace.
- **Accessibility:** Every hover/scrub interaction must have a keyboard-navigable equivalent; preserve focus across transitions where feasible; convey availability/unavailable states with text/icons, never color alone.
- **Backend Authority & Provenance:** UI renders backend-authoritative `MEASURED`/`MATCHED`/`VISUALLY_OBSERVED`/`AUDIO_OBSERVED`/`EDITORIAL_INFERENCE` classes, source-native PTS/timebase, and exact `NOT_OBSERVED`/unavailable reasons. Presentation grouping never alters raw rank or collapses distinct sources; generation changes invalidate stale transient actions while preserving durable collection refs.

---

## 4. Essential vs. Conditional, Rejected Alternatives & Risks

- **Essential (Day-1):** Fast cold start into cached catalog; `Library` + `Search` presets + `Inspector` drawer + `Minimal/Dense` toggle; `AvailabilityBadge` with honest offline/unavailable reasons; keyboard-accessible cached scrub; single shared core/cache.
- **Conditional (Defer until needed):** `Research/Compare` 3rd preset (Concept C pinboard); in-app chat UI; portable search-session handoff; reference-image/pose/OCR modalities.
- **Rejected Alternatives:**
  1. *Four independent UIs* — multiplies state drift, cache duplication, and test burden.
  2. *Arbitrary docking / plugin ABI / generic layout DSL* — high schema, accessibility, and lifecycle cost without demonstrated workflow need.
  3. *Live decode on hover / per-workspace model instances* — violates low-resource local-first principle.
- **Design Risks & Contradictions:**
  1. *VIDEO_WINDOW action gap* (Synthesis §4): `SharedRetrievalViews.swift` currently marks playback/preview/similarity/collection actions unavailable; UI must surface honest disabled reasons rather than fabricating seek/parity.
  2. *Preview gap*: Current synthetic 6-sample 0–5s generator is insufficient for whole-duration overview; static-first duration-spread contact sheets are needed, without turning sample offsets into measured frame evidence.
  3. *Source availability I/O*: Full-file digest on library listing risks startup latency; separate cheap provisional availability from verified action-time identity.

---

## 5. Concise Adversarial Review & Next Step

- **Adversarial Check:** Does Concept A (`Library` + `Search` + `Inspector`) risk feeling like "mode switching" for users who want to search immediately from the library? **Mitigation:** Keep `QueryBar` always visible in the Top Bar; typing a query from `Library` can smoothly transition to `Search` results while preserving a one-click return to `Library`.
- **Decisions Requiring Owner Review:** (1) Confirm `Library` + `Search` + `Inspector` (+ `Minimal/Dense` toggle) as the initial preset set; (2) Confirm `QueryBar` auto-transition behavior from `Library` to `Search`; (3) Confirm `Research/Compare` as a deferred 3rd preset.
- **Smallest Next Design Step:** Create a static, synthetic-placeholder wireframe walkthrough of the `Library` → `Search` → `Inspector` journey (including offline, stale-generation, and `VIDEO_WINDOW` unavailable states) for Owner sign-off before any implementation planning.
