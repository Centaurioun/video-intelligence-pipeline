# Rejected Alternatives & Reconsideration Triggers — VIP-UI-RESEARCH-01E

**Role:** Refinement & Adversarial Synthesis Specialist (`refiner`)  
**Scope:** Preserved record of design, architecture, and technology alternatives evaluated and rejected during the six-cycle synthesis, along with explicit triggers that would justify revisiting them.  
**Provenance Legend:** `VERIFIED_SOURCE_CODE`, `VENDOR_DOCUMENTED`, `OBSERVED_VISUAL_REFERENCE`, `EDITORIAL_INFERENCE`, `PROPOSED`, `NOT_OBSERVED`.

---

## 1. Shell, Navigation & Workspace Alternatives

| Rejected Alternative | Origin | Why Rejected (`EDITORIAL_INFERENCE` / `VERIFIED_SOURCE_CODE`) | Reconsideration Trigger |
| :--- | :--- | :--- | :--- |
| **01D Dual-Mode Top-Bar Shell (`Library \| Search` + `Cmd+B` Collections Popover)** | `OBSERVED_VISUAL_REFERENCE` (01D) | Conflates catalog filtering with semantic search in one `QueryBar`; treats `Collections` as a cramped popover; hides `Index Manager` behind a status pill. | Only if `Collections` is demoted to a temporary scratchpad and `Index Manager` is fully automated with zero user-facing coverage gaps. |
| **3-Pane NLE-Bin Split (Always-visible `Library` + `Discover` + `Inspector`)** | Domain A Alt C | Cramps contact sheets on 1280px–1440px laptops; risks decoded-texture cache thrashing by mounting `Library` and `Discover` simultaneously; invites NLE mental models. | If VIP's minimum supported display shifts exclusively to 27"+ 4K/ultrawide monitors *and* Gate 3 NLE editing is explicitly unparked. |
| **Autonomous "Adaptive Workspace" (AI-driven panel spawning/rearrangement)** | Domain H Critique | Causes layout thrashing, destroys spatial memory, breaks VoiceOver landmark navigation, and multiplies split-pane persistence bugs. | Never for primary navigation; only consider user-initiated layout presets if empirical usability testing proves a specific multi-pane workflow is blocked. |
| **Dual Top-Bar + Left-Rail Chrome** | Domain B Wireframe | Duplicates navigation chrome and reduces vertical viewport height for media grids. | None; single 56px/200px Left Rail + contextual workspace header is strictly superior. |

---

## 2. Visual & Media Presentation Alternatives

| Rejected Alternative | Origin | Why Rejected (`EDITORIAL_INFERENCE`) | Reconsideration Trigger |
| :--- | :--- | :--- | :--- |
| **Ultrawide-Only *Semantic Atlas* 3-Column Default** | Domain B Concept D | Breaks on 1280px–1440px laptops; forces horizontal scrolling or cramped 1-column result grids. | May be offered as an optional 2560px+ breakpoint enhancement, never as the default shell. |
| **Global Binary `Minimal` / `Dense` Toggle (`Cmd+Shift+M`)** | `OBSERVED_VISUAL_REFERENCE` (01D) | Forces an awkward compromise: `Library` benefits from clean visual browsing (`Compact/Balanced`), while `Discover` and `Collections` require `Dense` evidence truth. | None; per-workspace remembered density is strictly better. |
| **Forced 16:9 Center-Cropping on Grid Cards** | Domain C Critique | Decapitates vertical (9:16) performers and crops stage edges in mixed-aspect performing-arts archives. | Only as an explicit user-selected `Fill` toggle; `contain` mats remain the default. |
| **Naive `t=0` First-Frame Thumbnails** | Domain C | Performance recordings frequently start with blackouts, slates, or empty stages. | None; interior/peak representative-frame selection is required. |

---

## 3. Desktop Technology & Reuse Alternatives

| Rejected Alternative | Origin | Why Rejected (`VENDOR_DOCUMENTED` / `EDITORIAL_INFERENCE`) | Reconsideration Trigger |
| :--- | :--- | :--- | :--- |
| **Refactor `prototypes/google-video-analyzer/` (React/TS)** | Domain E (`VERIFIED_SOURCE_CODE`) | Explicitly prohibited by `AGENTS.md` Rule 16; couples browser state directly to `@google/genai` via `GEMINI_API_KEY`. | Never; preserved snapshot only. |
| **Electron (Chromium + Node.js)** | Domain F | High baseline RAM (~150–300+ MB idle) and bundle size (~100+ MB); weaker native ProRes/HEVC/VFR support than `AVFoundation`. | Only if cross-platform Windows/Linux parity is mandated *and* Tauri/WebKit codec gaps prove insurmountable. |
| **Qt / PySide6** | Domain F | In-process Python GIL contention risk; `PyInstaller`/`briefcase` bundling is notoriously brittle for macOS code signing and notarization. | Only if a cross-platform Python-native UI becomes mandatory and notarization tooling matures. |
| **Rust-Based Native UI (`egui` / `iced` / `GPUI`)** | Domain F | Immature macOS VoiceOver (`NSAccessibility`), IME/accented-text input (critical for French/Turkish queries), and `AVFoundation` embedding. | When Rust GUI toolkits achieve first-class `NSAccessibility` and `AVKit` parity on macOS. |
| **Local Web Interface (Browser-Hosted)** | Domain F | No native macOS file-bookmark persistence across restarts, constrained `file://` access, no native `AVFoundation` ProRes playback. | Only as a secondary read-only remote-viewing companion, never as the primary desktop operator app. |
| **Tauri (Rust + `WKWebView`)** *(Deferred Fallback)* | Domain F | Lacks direct `Metal` texture sharing and native `AVFoundation` ProRes/VFR handling without custom `WKURLSchemeHandler` work. | **Primary Cross-Platform Trigger:** Revisit immediately if Windows or Linux desktop delivery becomes a hard Owner requirement. |

---

## 4. AI, MCP & Reliability Alternatives

| Rejected Alternative | Origin | Why Rejected (`EDITORIAL_INFERENCE` / `VERIFIED_SOURCE_CODE`) | Reconsideration Trigger |
| :--- | :--- | :--- | :--- |
| **Chatbot-First Primary UI** | Domain D | Slows down spatial scanning of 20–50 contact sheets; deterministic filters and "Find Similar" belong in 1-click UI controls. | None; conversational refinement remains an optional collapsible drawer or external Codex/Claude MCP workflow. |
| **Raw Uncalibrated Similarity Percentages (`92% match`)** | Domain H | Misleads operators by presenting uncalibrated cosine/reranker distances as calibrated probabilities ("evidence laundering"). | Only if a future calibrated probability model is empirically validated (`MEASURED`) and approved. |
| **Silent AI-to-Local Fallback** | Domain D / G / H | Users cannot tell why query behavior suddenly changed; violates `PRODUCT.md` transparency. | Never; `Search Mode Pill` + `aria-live` announcement is mandatory. |
| **Auto-Deleting Missing/Offline Catalog Entries** | Domain G (`VERIFIED_SOURCE_CODE`) | Violates `PRODUCT.md` ("Missing Source != Deleted Media"); destroys indexed embeddings and cached previews when external drives are unplugged. | Never. |
| **Ephemeral-Only MCP Sessions** | Domain D | Forces researchers to manually recreate headless Codex/Claude discoveries inside the desktop UI. | None; durable `content_digest`-anchored Research Session Manifests bridge MCP and GUI. |
