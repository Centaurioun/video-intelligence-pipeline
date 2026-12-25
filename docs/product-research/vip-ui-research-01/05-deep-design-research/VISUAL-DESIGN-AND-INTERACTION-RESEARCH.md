# Visual Design, Interaction Design & Workspace Concepts — VIP-UI-RESEARCH-01E

**Domain:** Domain B — Visual Design, Interaction Design & Workspace Concepts  
**Status:** `PROPOSED` (Design Research)  
**Scope:** Desktop Operator Application (AI Search, Video Library, Collections, Index Manager, Settings)  
**Media Policy:** Synthetic placeholder media only (no real archive assets, no production code).

---

## 1. Provenance & Grounding

| Claim / Input | Provenance Label | Source / Basis |
| :--- | :--- | :--- |
| VIP is a local-first desktop operator app + independent MCP server for a performing-arts archive (~400h target hypothesis). | `VERIFIED_SOURCE_CODE` | `PRODUCT.md` |
| Core surfaces: AI Search, Video Library, Collections, Index Manager, Settings. | `VERIFIED_SOURCE_CODE` | `PRODUCT.md` |
| Video Hub App-inspired contact sheets, filmstrips, cached hover scrubbing, compact visuals, and source playback. | `VERIFIED_SOURCE_CODE` | `PRODUCT.md` |
| Honest missing-source/preview states (offline source disks) and distinct assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, `NOT_OBSERVED`). | `VERIFIED_SOURCE_CODE` | `PRODUCT.md` |
| Visual directions, wireframes, density modes, and token/workspace architecture below. | `PROPOSED` | Original Domain B synthesis |

---

## 2. Four Substantially Different Visual Directions

Rather than copying existing NLEs or consumer streaming apps, VIP can anchor its visual identity in one of four distinct directions—or adopt a unified token system that supports a primary direction with workspace-specific emphasis.

### Concept A: *Archival Light Table* (Tactile Editorial & Curatorial Studio)
- **Aesthetic Philosophy:** Inspired by physical museum light tables and archival contact sheets. Neutral, paper-warm light mode by default (`#F5F4F0` canvas, `#FFFFFF` elevated cards, `#E6E4DD` hairline borders) with an optional low-glare darkroom mode.
- **Spatial Character:** Generous breathing room around thumbnails so color and stage lighting are judged accurately without UI chromatic cast.
- **Signature Interaction:** Drag-to-tray curation—search results and contact-sheet frames can be pinned onto a persistent bottom or side "Selection Tray" (Collections) with visible source-disk status tags.
- **Best For:** Performing-arts researchers, curators, and editorial review in bright studio/office environments.

### Concept B: *Precision Telemetry Deck* (Dark-First Media Engineering & Evidence Console)
- **Aesthetic Philosophy:** Low-luminance neutral darkroom (`#0E1116` base, `#161B22` panels, `#262C36` 1px structural dividers) engineered for prolonged multi-panel inspection and zero eye strain.
- **Spatial Character:** High-density, zero-waste grid. Every result card and inspector row pairs visual frames with tabular monospace metadata (`PTS`, `timebase`, `fps`, `evidence_class`).
- **Signature Interaction:** Synchronized scrub-and-inspect—hovering a filmstrip cell updates both the mini-preview and the right-hand Evidence Inspector in real time, highlighting which assertion class (`VISUALLY_OBSERVED` vs `EDITORIAL_INFERENCE`) backs the match.
- **Best For:** Power operators, Index Manager diagnostics, and deep temporal verification.

### Concept C: *Quiet Cinema Stage* (Minimalist Presentation & Focus-First Screening Room)
- **Aesthetic Philosophy:** Ultra-quiet chrome where 80%+ of the viewport is dedicated to the media canvas. Controls recede until hovered or invoked via keyboard (`Cmd+K`, `Space`, `J/K/L`).
- **Spatial Character:** Floating translucent command pill at top-center for natural-language AI Search; collapsible side drawers that slide away during playback.
- **Signature Interaction:** Instant stage takeover—clicking any search result expands it into a clean 16:9/4:3 screening stage with a subtle bottom temporal ribbon showing matched intervals.
- **Best For:** Screening candidate footage, client/director review, and distraction-free viewing.

### Concept D: *Semantic Atlas* (AI-Oriented Discovery & Large-Screen Research Environment)
- **Aesthetic Philosophy:** Designed for 27"–32" 4K/ultrawide research monitors. Treats AI query understanding, multi-query expansion, and temporal evidence as first-class visual objects.
- **Spatial Character:** Asymmetric 3-column research canvas: `[Query & Expansion Rail]` | `[Multi-Scale Results Grid / Filmstrip]` | `[Evidence & Source Inspector]`.
- **Signature Interaction:** Interactive query-expansion chips—when the user types *"stage left entrance with warm spotlight"*, VIP displays editable expansion chips (e.g., `French: entrée côté cour`, `Visual: warm key light`, `Temporal: 2–8s window`) that dynamically re-weight the result grid.
- **Best For:** Complex natural-language discovery across large archives with multilingual/phonetic aliases.

---

## 3. Annotated Wireframes & Spatial Architecture

### 3.1 Unified Application Shell (Coexisting Workspaces)

```text
+---------------------------------------------------------------------------------------------------+
| [VIP]  (AI Search)  (Video Library)  (Collections)  (Index Manager)  (Settings)   [Cmd+K] [Theme] |
+--------+------------------------------------------------------------------+-----------------------+
|        |  [ Search: "dancer solo under blue wash, 1998"           ] [AI]  |  EVIDENCE INSPECTOR   |
|  RAIL  |  Chips: [VISUALLY_OBSERVED] [Disk: ARCHIVE_04 (Online)]          |                       |
|        +------------------------------------------------------------------+  Selected:            |
|  [S]   |  RESULTS (42 matches, 14 sources)        [Density: Balanced v]   |  SYNTH_BALLET_04.mp4  |
|  [L]   |  +----------------------+ +----------------------+               |  00:14:22.120 -> .840 |
|  [C]   |  | [16:9 Thumb]  0.89   | | [16:9 Thumb]  0.84   |               |  PTS: 12933180/90000  |
|  [I]   |  | SYNTH_BALLET_04.mp4  | | SYNTH_STAGE_11.mov   |               |                       |
|  [G]   |  | 00:14:22 - 00:14:28  | | 00:03:10 - 00:03:19  |               |  [x] VISUALLY_OBSERVED|
|        |  | [|||||..|||] (scrub) | | [..|||||...] (OFFLINE)|               |  [ ] AUDIO_OBSERVED   |
|        |  +----------------------+ +----------------------+               |  [ ] EDITORIAL_INF    |
|        |                                                                  |                       |
|        |  CONTACT SHEET / FILMSTRIP (Hover-scrub active)                  |  +-------------------+  |
|        |  [f01] [f02] [f03*] [f04] [f05] [f06] [f07] [f08]                |  | Cached Preview    |  |
|        |  ^-- 00:14:22.120 (Source-native PTS)                            |  | (Offline-safe)    |  |
|        +------------------------------------------------------------------+  +-------------------+  |
|        |  STATUS: Local Index v2.4 | 384h indexed | Disk ARCHIVE_02: Offline (cached previews ok) |
+--------+------------------------------------------------------------------+-----------------------+
```

### 3.2 Workspace Coexistence Flow (Mermaid)

```mermaid
flowchart LR
    Shell["Unified App Shell (Top Mode Bar / Icon Rail + Cmd+K)"]
    Shell --> Search["AI Search Workspace"]
    Shell --> Library["Video Library Workspace"]
    Shell --> Collections["Collections Workspace"]
    Shell --> IndexMgr["Index Manager Workspace"]
    Shell --> Settings["Settings Workspace"]

    Search -->|"Pin interval"| Collections
    Search -->|"Open source"| Library
    Library -->|"Inspect/Re-index"| IndexMgr
    Search -.->|"Shared Inspector"| Inspector["Right Evidence Inspector"]
    Library -.->|"Shared Inspector"| Inspector
    Collections -.->|"Shared Inspector"| Inspector
```

---

## 4. Interaction Design & Component Mechanics

### 4.1 Navigation: Sidebar vs. Toolbar vs. Command Palette
- **Primary Pattern:** A compact **56px Icon Rail** on the left (expandable to 200px) paired with a **44px Top Context Bar** housing workspace-specific filters and the global `Cmd+K` Command Palette.
- **Why:** Preserves horizontal width for 3–5 column thumbnail grids and multi-panel inspection on 1280px–1440px laptops, while keeping all 5 core workspaces one click or shortcut (`Cmd+1`..`5`) away.

### 4.2 Inspector Behavior
- **Docked Right Inspector (320px–380px, collapsible via `Cmd+I`):**
  - Displays source identity, disk availability (`ONLINE` vs `OFFLINE — Cached Preview Only`), native `PTS / timebase`, and **Assertion Evidence Badges** (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, `NOT_OBSERVED`).
  - Never fabricates sub-second precision: semantic candidate windows are visually styled with soft-edged interval brackets `[~00:14:22 – 00:14:28]`, whereas source-native PTS/frame locations use crisp tabular monospace.

### 4.3 Thumbnail, Contact Sheet & Filmstrip Presentation
- **Cached Hover Scrubbing:** Moving the cursor horizontally across any video card scrubs through pre-cached keyframe strips at 60fps without spinning up offline/external disks.
- **Honest Missing-Source States:** When a source disk is disconnected, cards remain browsable via cached thumbnails/filmstrips, marked with a subtle `OFFLINE DISK` badge; clicking "Play Original" presents a clear, non-blocking prompt naming the required volume rather than a generic error.
- **Aspect-Ratio Integrity:** Preserve native aspect ratios (4:3 archival, 16:9 HD, pillarboxed) inside uniform card containers using neutral `#111` / `#E8E6E0` letterbox mats—never crop performers' heads or stage edges.

---

## 5. Design System & Coexistence Rules

### 5.1 Typography
- **UI & Labels:** System-native sans (`Inter` / `SF Pro Text`), 13px base, 11px–12px metadata.
- **Timecodes, PTS & Technical IDs:** Tabular monospace (`JetBrains Mono` / `SF Mono` with `font-variant-numeric: tabular-nums`) so scrubbing numbers never jitter horizontally.

### 5.2 Information Density Modes
1. **Compact (Catalog):** 180px min card width, 8px gap, 1-line title + timecode. Ideal for scanning hundreds of contact-sheet results.
2. **Balanced (Studio — Default):** 240px min card width, 12px gap, title + interval + evidence badge + source status.
3. **Spacious (Screening):** 320px+ card width, 16px gap, large preview stage + expanded AI rationale.

### 5.3 Light & Dark Appearance
- **Darkroom (Default for Screening/Telemetry):** Neutral charcoal (`#0E1116` canvas, `#161B22` surface, `#E6EDF3` text) with zero blue-tint saturation so stage lighting and skin tones remain accurate.
- **Archival Light (Default for Curatorial/Daylight):** Warm neutral stone (`#F5F4F0` canvas, `#FFFFFF` surface, `#1C1E21` text) with `#D0CEC7` borders.

### 5.4 Responsive Breakpoints
- **1280px (Laptop):** Icon rail collapsed (56px), Inspector overlays or toggles (`Cmd+I`), 2–3 result columns.
- **1920px (Desktop):** Icon rail + 3–4 result columns + docked 340px Inspector.
- **2560px+ (Ultrawide Research):** Expanded Query/Collection rail (240px) + 4–6 result columns + docked 380px Inspector.

### 5.5 Workspace Coexistence Contract
All 5 workspaces share:
1. **One Token Layer:** Identical surface, border, typography, and evidence-class color tokens.
2. **One Media Card & Filmstrip Component:** Used identically in AI Search, Video Library, and Collections (only action buttons/badges vary by context).
3. **One Inspector Contract:** Selecting any item in Search, Library, or Collections populates the same right-hand Inspector, eliminating context-switching friction.
