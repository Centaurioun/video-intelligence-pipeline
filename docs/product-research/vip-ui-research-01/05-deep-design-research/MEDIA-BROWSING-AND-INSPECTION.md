# Visual Media Browsing & Discovery Experience (Domain C)

> **Scope & Provenance Notice:** This document is a Domain C deep design research artifact for `VIP-UI-RESEARCH-01E`. It investigates visual media browsing, temporal inspection, and discovery workflows for VIP's local-first performing-arts archive (~400-hour target hypothesis per `PRODUCT.md` [`VERIFIED_SOURCE_CODE`]). No production code is modified. Every factual claim is tagged with an explicit provenance label: `VERIFIED_SOURCE_CODE`, `VENDOR_DOCUMENTED`, `OBSERVED_DEMONSTRATION`, `OBSERVED_VISUAL_REFERENCE`, `MEASURED`, `EDITORIAL_INFERENCE`, `PROPOSED`, or `NOT_OBSERVED`.

---

## 1. Executive Summary & Core Product Alignment

Per `PRODUCT.md` (`VERIFIED_SOURCE_CODE`), VIP's active product direction centers on source-attributed natural-language video and moment discovery, quality-first reusable multi-scale local indexes, cached preview/index access even when original source disks are offline, and Video Hub App-inspired contact sheets, filmstrips, cached hover scrubbing, and original-source playback—while explicitly deferring automated cutting, NLE timelines, rendering, and media export.

For a performing-arts researcher/editor navigating hundreds of hours of rehearsals, performances, and multi-angle takes, **browsing speed and spatial-temporal orientation** are the primary bottlenecks (`EDITORIAL_INFERENCE`). Unlike consumer video players (optimized for linear consumption) or NLEs (optimized for frame-accurate assembly), a discovery-first browser must:
1. **Minimize time-to-relevance** across 100+ results and multi-hour recordings.
2. **Preserve source-native temporal truth** (integer PTS / rational timebase, distinguishing candidate semantic windows from exact frame boundaries per `PRODUCT.md` `VERIFIED_SOURCE_CODE`).
3. **Operate gracefully offline** using cached multi-scale visual proxies when source disks are disconnected (`VERIFIED_SOURCE_CODE`).

---

## 2. View Modes: Grids, Lists, Filmstrips & Contact Sheets

Different research tasks demand different information densities. A single fixed view forces awkward trade-offs between visual scanning and metadata comparison (`EDITORIAL_INFERENCE`).

| View Mode | Primary Strength | Optimal Performing-Arts Use Case | Key Failure Mode if Misused |
| :--- | :--- | :--- | :--- |
| **Thumbnail Grid** | High-speed visual pattern recognition; spatial scanning of lighting, costume, stage blocking. | Initial triage of a broad query (e.g., *"red dress solo"*). | Collapses long recordings into 1–2 frames, hiding internal structure (`EDITORIAL_INFERENCE`). |
| **Compact List / Table** | Dense metadata sorting (duration, date, resolution, FPS, source status, match score). | Auditing coverage, checking offline/online disk status, comparing technical specs. | Zero visual context; forces click-to-preview loops (`EDITORIAL_INFERENCE`). |
| **Contact Sheet (Multi-Frame)** | Reveals the temporal arc of a video or long segment in a single glance without scrubbing. | Scanning a 45-minute rehearsal to see act transitions, lighting cues, or camera-angle changes. | Fixed-interval sheets waste cells on static blackouts or empty stage (`EDITORIAL_INFERENCE`). |
| **Horizontal Filmstrip** | Sequential frame-by-frame or window-by-window progression with proportional temporal feel. | Inspecting a matched moment's immediate lead-in and lead-out motion. | Consumes horizontal space; poor for comparing 20+ items simultaneously (`EDITORIAL_INFERENCE`). |

### Cross-Domain Lessons
- **Video Hub App** (`VENDOR_DOCUMENTED`): Demonstrates the value of pre-cached, lightweight contact-sheet sprites and hover-scrubbing over raw video decoding for instant library scanning.
- **Eagle / DAMs** (`VENDOR_DOCUMENTED`): Justified/masonry grids preserve native aspect ratios without cropping, while hover-over quick-actions (tag, favorite, preview) keep the grid uncluttered.
- **PROPOSED for VIP**: Support four switchable density/view modes (`Grid`, `List`, `Contact Sheet`, `Filmstrip`) with persistent per-surface state (e.g., `Library` defaults to `Grid` or `Contact Sheet`; `AI Search` defaults to `Moment Cards` with embedded mini-filmstrip).

---

## 3. Contextual Temporal Inspection (Without Editing Workflow)

VIP must provide **timeline-like contextual inspection** without becoming an NLE (`PRODUCT.md` `VERIFIED_SOURCE_CODE`).

- **Read-Only Temporal Context Bar (`PROPOSED`)**: When a matched moment or video is selected, display a horizontal temporal scrubber bar representing the full source duration (or zoomed local window) with:
  - **Hit Density Markers**: Subtle tick marks or heat-map bands showing where *other* matches for the current query occur in the same recording.
  - **Candidate Interval Bracket**: A distinct visual bracket for the active matched window (`[t_start, t_end]`), visually styled as a *candidate evidence range* (e.g., soft dashed or translucent pill) rather than a hard NLE in/out cut point, reinforcing that semantic timestamps are candidate evidence (`VERIFIED_SOURCE_CODE`).
  - **No-Edit Guardrail**: No razor/split tools, no track stacking, no ripple/overwrite controls, no export/render buttons.

---

## 4. Scrubbing & Preview Playback

### 4.1 Cached Hover Scrubbing
- **Mechanism**: Pre-generated sprite sheets or indexed WebP/JPEG thumbnail strips mapped to cursor X-position across a card (`VENDOR_DOCUMENTED` in Video Hub App, YouTube, Frame.io).
- **Offline Resilience**: Because sprite/filmstrip caches live in the local VIP index/cache, hover scrubbing works identically whether the original source disk is mounted or offline (`PROPOSED`, aligned with `PRODUCT.md` `VERIFIED_SOURCE_CODE`).
- **Jitter & Latency Mitigation (`PROPOSED`)**: Debounce initial hover by ~80–120ms to prevent accidental scrubbing during fast mouse traversal; snap to nearest cached keyframe/sprite cell; show a compact timestamp pill (`HH:MM:SS`) tracking the cursor.

### 4.2 Keyboard-Driven Scrubbing
- **Cross-Domain Standard**: Professional media tools (Lightroom, Photo Mechanic, Premiere, Frame.io) rely on **zero-mouse triage** (`VENDOR_DOCUMENTED`).
- **PROPOSED Keybindings**:
  - `J / K / L`: Reverse / Pause / Forward playback at variable speeds (`1x`, `2x`, `4x`).
  - `Left / Right Arrow`: Step by small temporal increment (e.g., 1s or nearest cached preview frame); `Shift + Arrow` for larger jumps (10s / 30s).
  - `[ / ]` or `Up / Down`: Jump to previous/next matched moment within the current video or result list.
  - `Space`: Toggle play/pause on the active preview.
  - `1–5` or `F`: Quick rating / favorite / save to Collection.

### 4.3 Whole-Video vs. Matched-Moment Previews & Neighboring Context
- **The Context Problem**: A 6-second matched moment (e.g., *"lift during duet"*) is often incomprehensible without seeing the 5–15 seconds of preparation before it and the landing/transition after it (`EDITORIAL_INFERENCE`).
- **PROPOSED Dual-Mode Preview**:
  - **Moment-First Launch**: Clicking a search-result moment starts preview playback (or filmstrip focus) at `t_start - pre_roll` (e.g., 3–5s lead-in) with the matched interval highlighted on the scrubber.
  - **Seamless Expansion**: A single toggle (`Expand to Full Source` or zooming out the temporal bar) transitions from the matched window to the full recording without losing playhead position.
  - **Original Source vs. Cached Proxy**: Clearly badge whether playback is streaming from the **Original Source File** (mounted) or **Cached Preview** (offline/proxy), never silently substituting one for the other (`PROPOSED`, honoring honest missing-source states in `PRODUCT.md` `VERIFIED_SOURCE_CODE`).

---

## 5. Aspect-Ratio Handling (Portrait, Landscape & Mixed Archives)

Performing-arts archives mix 16:9 stage cameras, 4:3 archival transfers, and 9:16 vertical smartphone/social recordings (`EDITORIAL_INFERENCE`).
- **Uniform Crop vs. Aspect-Preserving (`PROPOSED`)**:
  - In **Grid / Contact Sheet** views, default to `contain` (letterbox/pillarbox on a neutral dark surface) or **Justified Masonry** so vertical dancers/performers are never decapitated by forced 16:9 center-cropping.
  - Provide a user toggle (`Fit` vs. `Fill`) for users who prefer strict grid alignment during rapid scanning.
  - Display subtle aspect-ratio/orientation badges (e.g., `9:16` or portrait icon) when mixed orientations appear in the same result set.

---

## 6. Very Long Performance Recordings (1–3+ Hours)

Standard video players fail on 2-hour recordings: a 1-pixel mouse movement on a 7,200-second scrubber jumps ~10–15 seconds, making fine inspection impossible (`EDITORIAL_INFERENCE`).

- **PROPOSED Multi-Scale Zoomable Scrubber**:
  - **Overview Track**: Full-duration bar (0:00 to 2:30:00) showing all matched-moment clusters.
  - **Local Zoom Window**: Dragging or scrolling on the scrubber (or clicking a cluster) opens/zooms a local 2-minute or 5-minute band where 1 pixel ≈ 0.2–0.5 seconds.
- **Hierarchical Contact Sheets (`PROPOSED`)**:
  - Level 1: Coarse overview (e.g., 1 frame every 2–5 minutes) to locate acts/scenes.
  - Level 2: Drill-down into a selected 5-minute segment (1 frame every 5–10 seconds).

---

## 7. Representative-Frame Selection

A naive first-frame (`t=0`) thumbnail for a performance video is almost always a black screen, slate, or empty stage (`EDITORIAL_INFERENCE`).
- **PROPOSED Strategy**:
  - For **whole-video cards**, select a representative frame from the highest visual-activity / non-black / non-blurry interior window (or the top-scoring matched moment's peak frame when displayed in search results).
  - For **matched moments**, display the frame closest to the semantic peak (or mid-window) rather than the boundary frame, which may still be transitioning.

---

## 8. Source-Grouped vs. Flat Moment Results

- **Flat Moment Results**: Best when the user wants the **single best 5–10 moments** across the entire archive regardless of which file they came from (`EDITORIAL_INFERENCE`).
- **Source-Grouped Results**: Best when a single 90-minute rehearsal produces 18 matching moments; grouping collapses them under one source header with a mini-timeline of hits, preventing one long video from flooding the top 20 results (`EDITORIAL_INFERENCE`).
- **PROPOSED**: Default to **Source-Grouped** in `AI Search` when multiple hits share a source, with a one-click toggle to **Flat Moment Rank** (and vice-versa).

---

## 9. Similar Video, Related-Moment & Alternate-Take Exploration

Performing-arts archives frequently contain **multiple takes** of the same choreography or **multi-camera angles** of the same performance (`EDITORIAL_INFERENCE`).
- **PROPOSED Discovery Pivots**:
  - **"Find Similar Moments"**: Triggered from any moment card or paused preview frame; queries the local multi-scale index using that moment's visual/semantic embedding to surface alternate takes, different angles, or recurring motifs.
  - **"Other Moments in This Source"**: Quick drawer or inline expansion showing all other indexed/matched segments in the same recording.

---

## 10. Large Result-Set Navigation, Selection & Comparison

### 10.1 Large Result-Set Navigation
- **Virtualization**: Render only visible DOM/canvas rows for 1,000+ result sets to maintain 60fps scrolling (`EDITORIAL_INFERENCE`).
- **Faceted Filtering**: Filter by source folder, date/era, duration bucket, orientation, online/offline disk status, and evidence class (`PROPOSED`).

### 10.2 Selection, Multi-Selection & Comparison Workflows
- **Cross-Domain Inspiration**:
  - **Photo Mechanic / Lightroom** (`VENDOR_DOCUMENTED`): `Click` to focus, `Cmd/Ctrl+Click` for disjoint multi-select, `Shift+Click` for range select, and a **Survey / Compare View** (2-up or 4-up synchronized or independent playback) to compare alternate takes side-by-side.
  - **Audio Sample Managers (Soundminer / ADSR)** (`VENDOR_DOCUMENTED`): Instant audition on selection change + persistent **audition/shortlist tray** at the bottom of the window.
- **PROPOSED for VIP**:
  - Support multi-select across moments and videos to **Save to Collection** or **Compare (2-up / 4-up)** in a lightweight side-by-side preview modal/pane (strictly read-only inspection, no NLE timeline).

---

## 11. Search History & Research Continuity

- **The Continuity Gap**: Researchers rarely finish an archive investigation in one session; they refine queries, branch into "similar moments," and return days later (`EDITORIAL_INFERENCE`).
- **PROPOSED**:
  - **Session Search History**: Non-destructive breadcrumb/history of recent queries, active filters, and clicked moments.
  - **Saved Searches / Research Threads**: Allow pinning a query + filter state + shortlisted moments into a named **Collection** or **Research Thread** so the user can resume exact context later.

---

## 12. Cross-Domain Synthesis Matrix

| External Domain | Reference Tools | Key Pattern Adopted for VIP |
| :--- | :--- | :--- |
| **RAW Photo Browsers** | Photo Mechanic, Lightroom, Capture One (`VENDOR_DOCUMENTED`) | Zero-mouse keyboard triage (`J/K/L`, arrows, `1–5`), instant cached-preview culling, 2-up/N-up Survey comparison. |
| **Audio Sample Managers** | Soundminer, ADSR, Loopcloud (`VENDOR_DOCUMENTED`) | Audition-on-select, waveform/density overview, persistent shortlist tray, rapid metadata filtering. |
| **Scientific Image Analysis** | napari, QuPath, Fiji (`VENDOR_DOCUMENTED`) | Multi-scale pyramid/zoomable inspection for huge datasets, explicit provenance/overlay toggles, non-destructive read-only viewing. |
| **Enterprise DAMs** | Frame.io, Iconik, Eagle (`VENDOR_DOCUMENTED`) | Hover-scrubbing sprite sheets, justified aspect-preserving grids, timecoded comment/moment markers, offline proxy badges. |

---

## 13. Open Questions & Verification Needs

- `NOT_OBSERVED`: Concrete desktop UI framework (e.g., Electron/Tauri/React vs. native) and exact sprite-sheet / thumbnail cache format are not yet fixed in `PRODUCT.md` (`VERIFIED_SOURCE_CODE`).
- `PROPOSED`: Benchmark hover-scrub sprite generation cost and memory footprint on a representative 100–400 hour mixed-resolution archive before locking default contact-sheet density.
