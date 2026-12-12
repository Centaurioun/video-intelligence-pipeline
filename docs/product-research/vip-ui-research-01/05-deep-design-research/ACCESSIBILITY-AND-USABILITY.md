# Accessibility, Usability & Adversarial Product Evaluation

**Domain:** H — Accessibility, Usability & Adversarial Product Evaluation (`VIP-UI-RESEARCH-01E`)  
**Status:** Independent Evaluation (`PROPOSED` / `EDITORIAL_INFERENCE` grounded in `VERIFIED_SOURCE_CODE` & `VENDOR_DOCUMENTED` specs)  
**Scope:** Desktop operator UI, shared-core state presentation, and Adaptive Workspace critique. No production code modified.

---

## 1. Provenance & Evidence Baseline

- **Product & Architecture Specs (`VERIFIED_SOURCE_CODE` / `VENDOR_DOCUMENTED`):**
  - `PRODUCT.md` and `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` define a shared local core serving both an independent MCP server and a dedicated desktop operator UI.
  - Five proposed UI surfaces: **AI Search** (default), **Video Library** (Video Hub-inspired contact sheets, filmstrips, cached hover scrubbing, metadata filters, play/seek), **Collections** (saved source-attributed moments), **Index Manager**, and **Settings**.
  - Explicit spec requirements: *"keyboard-accessible equivalent to hover, visible focus, clear non-color-only state and media controls"*, honest offline/missing-source states, and distinct assertion-level evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, plus `NOT_OBSERVED` as an availability condition).
- **UI Implementation State (`NOT_OBSERVED`):**
  - No production desktop UI implementation exists in the repository at this stage; all UI/UX evaluations below are `PROPOSED` design requirements and `EDITORIAL_INFERENCE` risk assessments based on the approved specifications.

---

## 2. Accessibility Deep Dive

### 2.1 Keyboard-Only Operation
Video discovery tools routinely fail keyboard-only users by relying on mouse hover for scrubbing and click-only overlays for actions.
- **Roving Tabindex for Grids & Filmstrips (`PROPOSED`):**
  - Thumbnail grids (Video Library) and horizontal filmstrips/contact sheets must use a single tab stop for the container (`tabindex="0"` on the active item) with Arrow keys (`Left`/`Right`/`Up`/`Down`) moving focus within the grid/strip. Pressing `Tab` moves to the next major landmark (e.g., Search Bar -> Filter Bar -> Results Grid -> Inspector/Preview Drawer), not through 500 individual thumbnails.
- **Keyboard-Driven Scrubbing (`PROPOSED`):**
  - When a video card or filmstrip is focused, `Left`/`Right` (or `J`/`L` in player context) must step through cached preview frames/timestamps. `Shift + Left/Right` should jump by larger intervals (e.g., 10s or next matched moment).
  - `Space` or `Enter` on a focused moment/card opens the inline preview or seeks the source player to that candidate timestamp.
- **Shortcut Discoverability & Conflict Avoidance (`PROPOSED`):**
  - Single-key shortcuts (e.g., `J`/`K`/`L`, `/`) must be suppressed when focus is inside text inputs (AI Search bar, Collection name, filter inputs). Provide a `?` shortcut cheat-sheet modal.

### 2.2 Focus Management
- **Virtualized Lists & Grids (`EDITORIAL_INFERENCE`):**
  - Large libraries (hundreds of hours of video) require virtualized scrolling. If DOM/view nodes are recycled while focused, focus is silently dropped to `document.body` (or window root). The UI must track the focused item ID in state and restore focus to the corresponding element if it re-enters the viewport or after a filter/sort update.
- **Drawers, Modals & Context Menus (`PROPOSED`):**
  - Opening an Inspector/Preview drawer or "Add to Collection" popover must trap focus inside the overlay while open, close on `Escape`, and **return focus** to the exact trigger element (e.g., the specific moment card) upon dismissal.
- **Visible Focus Rings (`PROPOSED`):**
  - High-contrast focus indicators (minimum 2px solid outline with 2px offset, meeting 3:1 contrast against adjacent colors) must remain visible on dark media surfaces and thumbnails.

### 2.3 Screen-Reader Compatibility (macOS VoiceOver / ARIA)
- **Semantic Structure (`PROPOSED`):**
  - Contact sheets and filmstrips must not be announced as an unlabeled soup of `<img>` tags. Each result card should be a semantic list item or gridcell with an `aria-label` summarizing: `[Source Title], [Start–End Timecode], [Evidence Class], [Availability Status]` (e.g., *"Interview_04.mp4, 00:14:22 to 00:14:45, Visually Observed, Source Offline — Cached Preview Available"*).
- **Live Regions (`PROPOSED`):**
  - Use `aria-live="polite"` for search result counts (*"14 moments found across 3 videos"*) and background indexing milestones.
  - Use `aria-live="assertive"` (sparingly) for critical state transitions such as AI quota exhaustion falling back to Direct Local Search, or source-drive disconnection during playback.

### 2.4 Alternatives to Hover Interactions
- **Hover Scrubbing (`PROPOSED`):**
  - Spec requires *"cached hover scrubbing"* (`VERIFIED_SOURCE_CODE` in spec). For keyboard and touch/switch users, every hover-scrubbable thumbnail must expose:
    1. **Focus-triggered scrubbing:** Focusing the card reveals a compact keyboard-operable `<input type="range">` (or native slider) + step buttons, allowing frame-by-frame or segment-by-segment inspection without a pointer.
    2. **Explicit Filmstrip / Contact Sheet View:** A static, keyboard-navigable multi-frame strip where all key frames are visible simultaneously without requiring pointer movement.
- **Hover-Only Action Overlays (`PROPOSED`):**
  - Actions like *"Play from here"*, *"Save to Collection"*, or *"Copy MCP Reference"* must never be `display: none` until `:hover`. They must appear on `:focus-within` and remain accessible via a persistent context/action menu button on each card.

### 2.5 Reduced Motion
- **Respecting `prefers-reduced-motion` (`PROPOSED`):**
  - When macOS Reduce Motion is enabled:
    - Disable kinetic/smooth-scroll animations, drawer slide transitions, and animated card expansions (use instant state swaps or subtle opacity fades).
    - Disable any auto-playing or looping video/GIF previews on focus or hover; display a static representative frame until the user explicitly triggers playback.

### 2.6 Readability & Non-Color-Only State
- **Typography & Timecodes (`PROPOSED`):**
  - Timecodes (`HH:MM:SS.ms`) must use `tabular-nums` (monospaced digits) so timestamps align vertically in lists and don't jitter during scrubbing.
  - Maintain WCAG AA contrast (4.5:1 for body text, 3:1 for large text/UI controls) even over dark-mode media backgrounds; use solid or high-opacity scrims behind text overlaid on thumbnails.
- **Non-Color-Only State Indicators (`PROPOSED`):**
  - Never rely solely on green/amber/red dots for:
    - **Source Availability:** Pair icon + text label (e.g., `[Offline: Cached Only]` vs `[Available]`).
    - **Evidence Classes:** Pair distinct badge shapes/icons + text (`MEASURED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, `NOT_OBSERVED`).

---

## 3. Usability & Adversarial Product Evaluation

### 3.1 Information Overload
- **The 6,000-Sample Trap (`EDITORIAL_INFERENCE`):**
  - As noted in the spec, a 10-minute video at 0.1s sampling yields ~6,000 samples. Exposing raw sample density, confidence floats (`0.8472`), and technical metadata on every result card will overwhelm operators.
  - **Mitigation:** Default cards to 3 scannable elements: (1) Visual preview (representative frame or compact contact sheet), (2) Source identity + time range, (3) Plain-language match reason + availability badge. Tuck technical provenance (exact model/tool ID, sample rate, raw score) into an on-demand Inspector drawer.

### 3.2 Excessive Navigation & Hidden Functionality
- **Five-Surface Fragmentation (`EDITORIAL_INFERENCE`):**
  - Splitting **AI Search**, **Video Library**, **Collections**, **Index Manager**, and **Settings** into 5 separate top-level views risks forcing users to context-switch constantly (e.g., searching in *AI Search*, wanting to browse adjacent clips in *Video Library*, then checking *Index Manager* to see why a folder is missing).
  - **Mitigation:** Keep **AI Search** and **Video Library** unified or seamlessly pivotable (e.g., "Open in Library at this timestamp" preserves context), and surface compact **Index Status** (e.g., "2 folders indexing / 1 drive offline") in a persistent status bar rather than hiding it in Index Manager.

### 3.3 Accidental State Loss
- **Context Destruction on View Switch (`EDITORIAL_INFERENCE`):**
  - If switching from *AI Search* to *Collections* or *Index Manager* unmounts the search results, clears the query, or resets scroll/selection state, users will lose research threads.
  - **Mitigation:** Preserve active query, filters, scroll position, and multi-selection state per surface across tab switches. Persist recent search history locally so accidental window closes don't destroy a research session.

### 3.4 Inconsistent Workspace Behavior
- **Card & Control Drift (`EDITORIAL_INFERENCE`):**
  - If *AI Search* shows moment cards with one set of keyboard shortcuts, *Video Library* shows file cards with another, and *Collections* shows a third layout, muscle memory breaks.
  - **Mitigation:** Standardize a single **Media Result Card** component family across all surfaces, with consistent `Space` (preview), `Enter` (open/seek), and `S` (save to collection) bindings.

### 3.5 Search Mode Confusion
- **AI-Assisted vs. Direct Local Fallback (`EDITORIAL_INFERENCE`):**
  - The spec makes AI the default when connected, with automatic or manual fallback to Direct Local Semantic Search. If the UI silently switches modes, users will not understand why query phrasing suddenly behaves differently (e.g., conversational query expansion vs. literal local embedding match).
  - **Mitigation:** Display an explicit, unmistakable **Search Mode Pill** inside or adjacent to the search bar (`[AI Search: Connected]` vs `[Local Search: Offline Fallback]`), with a one-click manual toggle and a clear banner when automatic fallback occurs.

### 3.6 Misleading AI Explanations & Confidence Presentation
- **False Precision & Evidence Laundering (`EDITORIAL_INFERENCE`):**
  - Presenting `EDITORIAL_INFERENCE` (e.g., AI-generated summary of *why* a clip matches) with the same visual authority as `MEASURED` (e.g., exact file duration/PTS) or `VISUALLY_OBSERVED` misleads users.
  - Showing raw similarity scores (e.g., `92% match`) implies calibrated probability when it is actually uncalibrated cosine/reranker distance.
  - **Mitigation:** Never display raw uncalibrated percentages as "confidence." Use qualitative, honest framing (e.g., *"Strong visual match"*, *"Partial audio match"*) paired with the exact **Evidence Class** badge (`VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) and explicit `NOT_OBSERVED` markers when a modality (e.g., audio transcript) was not indexed.

### 3.7 Excessive Customization, Feature Creep & Maintenance Risks
- **Feature Creep (`EDITORIAL_INFERENCE`):**
  - The spec explicitly parks automated cutting, montage, rough-cut/Reels, NLE timelines, and media export. Any UI affordance that hints at timeline editing (e.g., trim handles, track lanes, export buttons) will re-introduce scope creep and confuse users.
- **Technical Complexity & Maintenance (`EDITORIAL_INFERENCE`):**
  - Building a custom layout engine, user-configurable workspaces, or a plugin/theming system for a local-first desktop app multiplies QA surface area (especially for focus management and screen readers) without improving retrieval quality.

---

## 4. Adversarial Challenge: Adaptive Workspace

### 4.1 The Risk of Over-Complication
An **"Adaptive Workspace"**—if interpreted as an autonomous UI that dynamically spawns, resizes, or rearranges panels based on AI intent or query type—poses severe usability and accessibility risks:
1. **Layout Thrashing & Disorientation:** Users lose spatial memory when panels move between queries.
2. **Screen-Reader Chaos:** Dynamic DOM/view restructuring breaks landmark navigation and steals or invalidates focus.
3. **State Persistence Bugs:** Saving/restoring arbitrary split-pane trees across sessions and window sizes is a notorious source of edge-case bugs.

### 4.2 Minimum Coherent Form (`PROPOSED`)
The **minimum coherent form** of an Adaptive Workspace is **not** autonomous layout rearrangement—it is a **predictable 3-zone shell with user-initiated, context-aware mode/drawer adaptation**:
1. **Zone 1 — Persistent Navigation Rail (Fixed Left, collapsible):**
   - `Search` (unified AI + Local), `Library`, `Collections`, `Index`, `Settings`, plus a compact **System/Offline Status** indicator at the bottom.
2. **Zone 2 — Primary Canvas (Center, flexible):**
   - Adapts *content presentation* (Grid vs. List vs. Filmstrip/Contact Sheet) via explicit user toggle, while keeping the search/filter header anchored at the top.
3. **Zone 3 — Contextual Inspector / Preview Drawer (Right, toggleable):**
   - Opens on demand when a user selects a moment or source to inspect: plays/seeks source (if online), shows filmstrip + timecodes, displays evidence class & provenance, and offers "Save to Collection." Closes cleanly with `Escape` and restores focus.

---

## 5. Representative User Journeys

### Journey 1: Keyboard-Only Researcher Finding & Saving a Moment
1. User presses `Cmd+K` (or `/`) to focus the Search Bar, types *"person holding a red folder near whiteboard"*, and presses `Enter`.
2. Screen announces/shows `"12 moments found (AI Search)"`. User presses `Tab` to enter the Results Grid (roving tabindex lands on Card 1).
3. User presses `Right Arrow` to Card 2, then `Shift + Right` (or `F`) to expand the inline Filmstrip/Scrubber.
4. User steps through 3 cached frames using `Left`/`Right` arrows, presses `Space` to preview playback at `00:12:04`, confirms it's the right take, and presses `S` to save the source-attributed moment to `"Project_Alpha"` Collection.
5. User presses `Escape` to close the preview and continues browsing from Card 2 with focus intact.

### Journey 2: VoiceOver User Verifying an Offline Result
1. User navigates to Results Grid via VoiceOver landmarks.
2. VoiceOver reads Card 3: *"Studio_Cam_B.mov, 00:41:10 to 00:41:28, Visually Observed, Source Drive Offline — Cached Preview Available."*
3. User activates Card 3 (`VO+Space`). The Inspector Drawer opens and receives focus on its heading.
4. Playback button is disabled with `aria-disabled="true"` and explicit text: *"Original file unavailable (Drive 'Archive_02' disconnected). Showing cached 12-frame contact sheet."*
5. User inspects the contact sheet frames and evidence provenance, then presses `Escape`; focus returns to Card 3.

### Journey 3: Mid-Session AI Quota Exhaustion & Local Fallback
1. User is refining a query in **AI Search**. Midway through, the AI provider returns a quota-limit error.
2. UI does **not** wipe the query or crash. A non-blocking status banner + `aria-live="assertive"` announcement states: *"AI Search limit reached. Switched to Direct Local Semantic Search."*
3. The Search Mode Pill updates to `[Local Search: Fallback]`. Results re-query using the local core, preserving the user's text, filters, and saved Collections.

---

## 6. Practical Acceptance Criteria (`PROPOSED`)

| ID | Criterion | Verification Method |
|---|---|---|
| **A11Y-01** | 100% of core workflows (search, filter, scrub/inspect, play/seek, save to collection, index status) are completable using **keyboard only** with no mouse. | Manual keyboard-only walkthrough of Journeys 1–3. |
| **A11Y-02** | Every hover-scrubbing or hover-action affordance has a **focus-visible / keyboard-operable equivalent** (e.g., slider + step buttons or filmstrip). | Inspect all interactive media cards; verify `:focus-within` and keyboard stepping. |
| **A11Y-03** | Focus is **never lost** to `document.body` during virtualized scrolling, filter updates, or modal/drawer dismissal. | Automated/manual focus-tracking check across list recycling and drawer open/close. |
| **A11Y-04** | Screen reader (VoiceOver) announces result counts, evidence classes, and offline/fallback state transitions via semantic labels and `aria-live` regions. | VoiceOver audit on macOS. |
| **A11Y-05** | `prefers-reduced-motion` disables all kinetic transitions and auto-playing hover loops. | Toggle macOS Reduce Motion and verify static frames / instant transitions. |
| **A11Y-06** | All status indicators (online/offline, AI/local mode, evidence classes) use **icon + text**, never color alone, and meet WCAG AA contrast. | Contrast & grayscale visual audit. |
| **USAB-01** | Switching between Search, Library, and Collections **preserves** query, scroll position, and selection state. | Multi-surface navigation state test. |
| **USAB-02** | AI fallback to Direct Local Search is **explicitly announced** without losing the user's current query or results context. | Simulated provider-error / offline test. |
| **USAB-03** | No raw uncalibrated similarity floats are shown as "confidence"; `EDITORIAL_INFERENCE` is visually distinct from `MEASURED` / `VISUALLY_OBSERVED`. | UI copy & badge audit against evidence-class contract. |
