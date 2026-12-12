# Six-Cycle Cumulative Iterative Refinement — VIP-UI-RESEARCH-01E

**Role:** Refinement & Adversarial Synthesis Specialist (`refiner`)  
**Scope:** Cumulative adversarial synthesis across all 10 specialist research documents in `docs/product-research/vip-ui-research-01/05-deep-design-research/`.  
**Status:** `PROPOSED` (Design Research / Documentation Only; no production code modified).  
**Provenance Legend:** `VERIFIED_SOURCE_CODE`, `VENDOR_DOCUMENTED`, `OBSERVED_DEMONSTRATION`, `OBSERVED_VISUAL_REFERENCE`, `MEASURED`, `EDITORIAL_INFERENCE`, `PROPOSED`, `NOT_OBSERVED`.

---

## Cycle 1: Shell & Navigation Architecture (4-Workspace Rail vs. 3-Zone Fixed Shell vs. 5 Surfaces)

### 1. Examine Preceding Result
- `PRODUCT.md` (`VERIFIED_SOURCE_CODE`) defines five core surfaces: `AI Search`, `Video Library`, `Collections`, `Index Manager`, and `Settings`.
- Domain A (`PRODUCT-AND-INFORMATION-ARCHITECTURE.md`, `ADAPTIVE-WORKSPACE-DESIGN-ALTERNATIVES.md`) challenges 01D's 2-tab (`Library | Search`) + `Collections` popover, proposing a **4-workspace left rail** (`Discover`, `Library`, `Collections`, `Index & System`) + persistent right `Inspector`.
- Domain H (`ACCESSIBILITY-AND-USABILITY.md`) warns against **5-surface fragmentation** and autonomous "Adaptive Workspace" layout thrashing, proposing a **3-zone fixed shell** (Left Nav Rail + Center Primary Canvas + Right Inspector Drawer) with 5 nav items (`Search`, `Library`, `Collections`, `Index`, `Settings`) and a bottom System/Offline status strip.
- Domain B (`VISUAL-DESIGN-AND-INTERACTION-RESEARCH.md`) illustrates both a 5-tab top bar and a 56px left icon rail.

### 2. Identify Assumptions, Contradictions & Weaknesses
- **Contradiction:** Domain A's 4-workspace rail merges `Index Manager` and `Settings` into `Index & System`, whereas Domain B and Domain H list 5 separate top-level nav items. Having both a 5-tab top bar *and* a 56px left icon rail (Domain B wireframe) wastes vertical and horizontal chrome.
- **Weakness:** Treating `Settings` as a peer workspace to `AI Search` and `Video Library` inflates navigation without improving daily discovery, while burying `Index Manager` in a modal (01D) hides partial/stale index truth.

### 3. Consider Credible Alternatives
- **Alt 1A:** 5-item Left Rail (`Search`, `Library`, `Collections`, `Index`, `Settings`).
- **Alt 1B:** 4-workspace Left Rail (`Discover`, `Library`, `Collections`, `Index & System`) with `Settings` as a dedicated sub-tab inside `Index & System` (plus macOS-standard `Cmd+,` shortcut).
- **Alt 1C:** 3-pane NLE-bin split (always-visible `Library` + `Discover` + `Inspector`).

### 4. Critically Evaluate Tradeoffs
- **Alt 1C** fails on laptop viewports (1280px), causes decoded-texture cache thrashing (`EDITORIAL_INFERENCE`), and invites NLE mental models.
- **Alt 1A** vs. **Alt 1B**: **Alt 1B** keeps daily navigation lean (4 primary workspaces) while keeping `Index Manager` one click away with a live coverage badge (`Partial X/Y`, `Stale`, `Ready`) and giving `Settings` standard macOS `Cmd+,` access.

### 5. Amend Proposed Direction (`PROPOSED`)
- Adopt a **3-Zone Fixed Shell** (Collapsible 56px/200px Left Rail + Single Active Primary Canvas + Toggleable Right `Inspector` Drawer, `Cmd+I`).
- House **4 primary workspaces** in the Left Rail: `Discover` (`Cmd+1`), `Library` (`Cmd+2`), `Collections` (`Cmd+3`), and `Index & System` (`Cmd+4`, containing `Index Manager`, `AI/MCP Disclosure`, `Diagnostics`, and `Settings` via `Cmd+,`), plus a persistent **System/Offline Status Strip** at the rail footer.
- Separate input intent: `Discover` owns the Semantic `QueryBar`; `Library` owns a zero-AI Local Catalog Filter; `Cmd+K` routes intent explicitly between them.

### 6. Preserve Rejected Alternatives & Reconsideration Triggers
- *Rejected:* 01D 2-tab Top Bar + `Collections` popover; Dual Top-Bar + Left-Rail chrome; 3-pane NLE-bin split. (See `REJECTED-ALTERNATIVES.md` for reconsideration triggers.)

---

## Cycle 2: Visual Identity, Density & Media Presentation

### 1. Examine Preceding Result
- Cycle 1 locked the 3-Zone Fixed Shell with 4 workspaces.
- Domain B proposes 4 visual directions (*Archival Light Table*, *Precision Telemetry Deck*, *Quiet Cinema Stage*, *Semantic Atlas*) and 3 global density modes (`Compact`, `Balanced`, `Spacious`).
- Domain A challenges global binary density toggles, arguing `Library` needs `Minimal` visual browsing while `Discover`/`Collections` need `Dense` evidence truth.
- Domain C (`MEDIA-BROWSING-AND-INSPECTION.md`) requires aspect-ratio-preserving `contain` / Justified Masonry for mixed 16:9, 4:3, and 9:16 footage, multi-scale zoomable scrubbers for 1–3+ hour recordings, and pre-roll context (`t_start - 3–5s`).

### 2. Identify Assumptions, Contradictions & Weaknesses
- **Contradiction:** Domain B's *Semantic Atlas* assumes a 27"–32" 4K/ultrawide 3-column layout, which breaks on 1280px–1440px laptops. Domain B's global density toggle conflicts with Domain A's per-workspace density need.
- **Weakness:** Naive `t=0` thumbnails on performance recordings show blackouts/slates (`EDITORIAL_INFERENCE`), and 16:9 center-cropping decapitates vertical (9:16) performers.

### 3. Consider Credible Alternatives
- **Alt 2A:** Pick one visual direction (e.g., *Precision Telemetry Deck* only) and one global density.
- **Alt 2B:** Unified 3-layer token system supporting **Darkroom (default)** and **Archival Light** appearances, with **per-workspace default density** and **aspect-preserving `contain` mats**.

### 4. Critically Evaluate Tradeoffs
- **Alt 2A** forces either eye strain in bright rooms or poor contrast in darkrooms, and forces `Library` and `Discover` into the same card density.
- **Alt 2B** delivers *Precision Telemetry Deck* rigor in `Discover`/`Inspector` and *Archival Light Table* clarity in `Library`/`Collections` without maintaining 4 separate UI themes.

### 5. Amend Proposed Direction (`PROPOSED`)
- Adopt **Unified 3-Layer Token System** (Primitive → Semantic → Component) with **Darkroom (default)** and **Archival Light** themes.
- Set **per-workspace default density** (remembered per workspace): `Library` → `Compact/Balanced` aspect-preserving grid (`contain` mats with `Fit`/`Fill` toggle); `Discover` → `Balanced` moment cards with inline mini-filmstrip; `Collections` → `Dense` audit/curation view.
- Mandate **Read-Only Multi-Scale Temporal Context Bar** in `Inspector` (overview track + local 2–5 min zoom window, soft candidate interval brackets, `t_start - 3–5s` pre-roll, zero NLE trim/export affordances) and **interior/peak representative-frame selection**.

### 6. Preserve Rejected Alternatives & Reconsideration Triggers
- *Rejected:* Ultrawide-only *Semantic Atlas* 3-column default; global binary density toggle; forced 16:9 center-cropping.

---

## Cycle 3: Desktop Technology & Core/MCP Boundary

### 1. Examine Preceding Result
- Cycles 1–2 define a 3-zone shell with 60/120fps hover-scrubbing, 10k+ virtualized grids, and mixed-codec (ProRes/HEVC/VFR) playback.
- Domain F (`DESKTOP-TECHNOLOGY-ASSESSMENT.md`) recommends **SwiftUI + AppKit (`NSCollectionView`) + `AVFoundation` + `Metal`/`ImageIO`** over local IPC to `src/vip_fvs`.
- Domain E (`MODULAR-UI-ARCHITECTURE.md`, `SOURCE-CODE-REUSE-REGISTER.md`) verifies `src/vip_fvs` Python core and `native/source-authority/Package.swift` (Swift 6.0, macOS 13+), while `Desktop GUI` and `MCP Server` are `NOT_OBSERVED` in `src/`.
- Domain H requires strict `roving tabindex`, VoiceOver (`NSAccessibility`), `prefers-reduced-motion`, and **focus-ID preservation** across virtualized cell recycling.

### 2. Identify Assumptions, Contradictions & Weaknesses
- **Weakness/Risk:** SwiftUI `LazyVGrid` exhibits layout/scroll-hitch regressions at >5k–10k items (`VENDOR_DOCUMENTED` / `EDITORIAL_INFERENCE`). Conversely, `NSCollectionView` cell recycling can silently drop VoiceOver/keyboard focus if focus-ID tracking is not explicitly wired.
- **Contradiction:** `prototypes/google-video-analyzer/` is React/TS with direct browser `@google/genai` coupling (`VERIFIED_SOURCE_CODE`), which violates `AGENTS.md` Rule 16 and custody boundaries.

### 3. Consider Credible Alternatives
- **Alt 3A:** **SwiftUI shell + AppKit (`NSCollectionView`) + `AVFoundation` + `Metal`/`ImageIO`** + typed local IPC daemon to `src/vip_fvs`.
- **Alt 3B:** **Tauri (Rust + `WKWebView`)** + sidecar IPC to `src/vip_fvs`.
- **Alt 3C:** **Qt / PySide6** in-process with Python.

### 4. Critically Evaluate Tradeoffs
- **Alt 3C** risks GIL contention and brittle macOS notarization (`EDITORIAL_INFERENCE`).
- **Alt 3B** offers cross-platform potential but lacks native `AVFoundation` ProRes/VFR/Metal texture sharing without custom `WKURLSchemeHandler` work.
- **Alt 3A** aligns with `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`), guarantees VoiceOver/IME for French/Turkish queries, and isolates background indexing at `QoSClass.utility`.

### 5. Amend Proposed Direction (`PROPOSED`)
- Confirm **SwiftUI + AppKit (`NSCollectionView`) + `AVFoundation` + `Metal`/`ImageIO`** communicating with `src/vip_fvs` over a **typed local IPC boundary** (Unix domain socket / localhost HTTP+NDJSON).
- Mandate **generation-stamped cancellation tokens** on `NSCollectionViewDataSourcePrefetching`, **focus-ID preservation** across cell recycling, and **8×8 / 5×5 packed texture atlases** decoded off-main-thread.
- Keep **Tauri** as the documented cross-platform fallback if Windows/Linux delivery becomes a hard requirement.

### 6. Preserve Rejected Alternatives & Reconsideration Triggers
- *Rejected:* Electron, Qt/PySide6, Rust egui/iced, Local Web Interface, and refactoring `prototypes/google-video-analyzer/`.

---

## Cycle 4: AI-Native Interaction, Multilingual Queries & Evidence Truthfulness

### 1. Examine Preceding Result
- Cycles 1–3 establish the `Discover` workspace, `QueryBar`, and `Inspector` backed by `src/vip_fvs` over IPC.
- Domain D (`AI-NATIVE-INTERACTION-DESIGN.md`) proposes an AI-first `Query Plan` strip, editable expansion chips, Turkish/French/phonetic alias disambiguation, compound-query `Strict` vs. `Broad` separation, and `Abstention`.
- Domain G (`OFFLINE-AND-FAILURE-EXPERIENCE.md`) defines 5 orthogonal state axes (`Source Availability`, `Index Coverage`, `Preview Cache State`, `AI & Inference Mode`, `Result Freshness`) and `NOT_OBSERVED` != negative evidence.
- Domain H warns against **evidence laundering** (presenting `EDITORIAL_INFERENCE` with the same authority as `MEASURED` or showing raw cosine floats as `% match`).

### 2. Identify Assumptions, Contradictions & Weaknesses
- **Weakness:** If the AI provider hits quota or goes offline mid-session, a silent switch to local search confuses users (`EDITORIAL_INFERENCE`). Similarly, showing `0.8472` or `92% match` implies calibrated probability.

### 3. Consider Credible Alternatives
- **Alt 4A:** Conversational chat-sidebar UI for all query refinement.
- **Alt 4B:** **Non-chatbot AI-First Search** with transparent `Query Plan` strip, inline disambiguation chips, qualitative match framing + exact `Evidence Class` badges, and explicit `Search Mode Pill` (`AI-Assisted` vs. `Local Fallback`).

### 4. Critically Evaluate Tradeoffs
- **Alt 4A** slows down spatial scanning of 20–50 contact sheets (`EDITORIAL_INFERENCE`).
- **Alt 4B** keeps deterministic controls (filters, "Find Similar") 1-click fast while using AI for open-vocabulary intent and multilingual/phonetic bridging.

### 5. Amend Proposed Direction (`PROPOSED`)
- Enforce **Zero-Percentage-Confidence** on primary cards: display qualitative match framing + exact **Assertion Evidence Class** badge (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, plus `NOT_OBSERVED` availability condition); tuck raw scores/fusion ranks into the `Inspector` diagnostics drawer.
- Couple the **Search Mode Pill** (`AI-Assisted` vs. `Local Fallback`) directly to Domain G's `AI & Inference Mode` axis, preserving query text, filters, and results on automatic fallback (`aria-live="assertive"`).

### 6. Preserve Rejected Alternatives & Reconsideration Triggers
- *Rejected:* Chatbot-first primary UI; raw uncalibrated percentage confidence scores; silent AI-to-local fallback.

---

## Cycle 5: Headless MCP Session Handoff, Collections & Offline Custody

### 1. Examine Preceding Result
- Cycle 4 locks AI/Local search truthfulness and evidence classes.
- Domain D proposes one-click visual handoff of external Codex/Claude MCP **Research Session Manifests** into VIP's `Collections`.
- Domain G identifies `Expired Candidate References` (when source revision changes) and `OFFLINE_DISK` states.
- Domain E mandates opaque IDs across MCP and `verify_source_file_immutable_no_links` / `resolve_occurrence_stream_binding` in `src/vip_fvs/temporal_handles.py` (`VERIFIED_SOURCE_CODE`).

### 2. Identify Assumptions, Contradictions & Weaknesses
- **Weakness:** If an external MCP session saves file paths or raw timestamps without `content_digest` + `index_generation_id`, offline disks or source edits will silently break or mis-seek `Collections` items.

### 3. Consider Credible Alternatives
- **Alt 5A:** Ephemeral MCP results (no handoff to desktop `Collections`).
- **Alt 5B:** **Durable Research Session / Collection Manifest** anchored to `content_digest` + `native_pts_range` + `index_generation_id` (opaque IDs over MCP, resolved locally by `src/vip_fvs`).

### 4. Critically Evaluate Tradeoffs
- **Alt 5A** forces researchers to manually re-run headless Codex discoveries in the GUI.
- **Alt 5B** bridges headless AI reasoning with human visual inspection while preserving immutable source custody.

### 5. Amend Proposed Direction (`PROPOSED`)
- Standardize **Durable Collection & Research Session Manifests** using `content_digest`, `native_pts_range`, `index_generation_id`, and `evidence_class`.
- When a source revision changes, preserve the saved item as `STALE_SOURCE_CHANGED` / `Reference Expired` with original timecode/notes intact and offer `Relocate in Current Revision`.
- When a disk is offline (`OFFLINE_DISK`), keep cached contact sheets/filmstrips browsable and disable original-source playback with an explicit volume-name prompt.

### 6. Preserve Rejected Alternatives & Reconsideration Triggers
- *Rejected:* Ephemeral-only MCP sessions; raw-path-only collection references; auto-deleting missing/offline catalog entries.

---

## Cycle 6: Accessibility, Scale (~400h) & Scope Guardrails

### 1. Examine Preceding Result
- Cycles 1–5 produce a cohesive, local-first, AI-first macOS architecture across 4 workspaces, 3-layer tokens, SwiftUI+AppKit/Metal, truthful evidence badges, and durable MCP-to-GUI handoff.

### 2. Identify Assumptions, Contradictions & Weaknesses
- **Weakness 1 (Hover Lockout):** Cached hover scrubbing and hover-only card overlays lock out keyboard-only and VoiceOver users.
- **Weakness 2 (Modal Storms):** At ~400-hour scale, 12+ offline or corrupt files could spawn repeated blocking error dialogs.
- **Weakness 3 (Scope Creep):** `Temporal Context Bar` and `Collections` could drift into NLE timeline/export affordances (`PRODUCT.md` parks Gate 3).

### 3. Consider Credible Alternatives
- **Alt 6A:** Defer accessibility and error aggregation until post-MVP polish.
- **Alt 6B:** Bake **A11Y-01..06 & USAB-01..03** + **No-Edit Guardrail** + **Aggregated Non-Blocking Status** into the core component contract from day one.

### 4. Critically Evaluate Tradeoffs
- Retrofitting `roving tabindex`, focus-ID preservation, and `NSAccessibility` onto `NSCollectionView` after building 50+ components is expensive and error-prone (`EDITORIAL_INFERENCE`).

### 5. Amend Proposed Direction (`PROPOSED`)
- Mandate **keyboard-operable scrubbing equivalents** (`focus-within` range slider + `Left/Right` + `Shift+Arrow` + `J/K/L`) and `prefers-reduced-motion` static-frame enforcement.
- Mandate **aggregated non-blocking status summaries** in `Index & System` and the rail footer (zero modal storms).
- Enforce the **No-Edit Guardrail**: zero razor/trim/track/export affordances anywhere in `Discover`, `Library`, `Collections`, or `Inspector`.

### 6. Preserve Rejected Alternatives & Reconsideration Triggers
- *Rejected:* Hover-only scrubbing/actions; per-file error modal storms; post-MVP accessibility retrofit; any NLE/Gate-3 UI affordances.
