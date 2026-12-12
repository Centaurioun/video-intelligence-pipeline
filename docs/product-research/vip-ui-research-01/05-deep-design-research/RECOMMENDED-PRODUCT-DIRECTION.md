# Recommended Product Direction — VIP-UI-RESEARCH-01E

**Date:** 2026-12-12  
**Status:** `PROPOSED` (Design Research Recommendation; implementation requires separate authorization).  
**Governing Basis:** `PRODUCT.md` (`VERIFIED_SOURCE_CODE`, 2026-12-01) and `2026-12-01-vip-ai-first-mcp-retrieval-design.md` (`VERIFIED_SOURCE_CODE`).

---

## 1. Product Shell & Information Architecture (`PROPOSED`)

Adopt a **Fixed 3-Zone Shell** with **4 Primary Workspaces** and **1 Persistent Contextual Inspector**:
1. **Zone 1 — Collapsible Left Navigation Rail (`Cmd+1..4`):**
   - **Discover (`AI Search`):** Default workspace; owns the semantic `QueryBar`, transparent **Query Plan** strip, French/Turkish/phonetic alias disambiguation chips, and `Source-Grouped` vs. `Flat Moments` toggle.
   - **Library (`Video Library`):** Visual catalog (`Grid`, `List`, `Contact Sheet`, `Filmstrip`) with a dedicated **Local Catalog Filter** (filename, disk/volume, indexed/offline/stale)—zero AI, zero accidental workspace switching.
   - **Collections:** Full workspace for curating, annotating, and auditing durable content-addressed moment refs (`content_digest` + `native_pts_range`) and importing **Research Session Manifests** from headless Codex/Claude MCP sessions.
   - **Index & System (`Index Manager` + `Settings`):** Coverage truth (`COMPLETE`, `PARTIAL_WINDOW`, `STALE_REVISION`), multi-scale profile controls, AI/MCP connection & disclosure boundary settings, and diagnostics.
2. **Zone 2 — Primary Canvas:** Preserves active query, filters, scroll position, and selection across workspace switches (`USAB-01`).
3. **Zone 3 — Toggleable Right `Inspector` (`Cmd+I`, `Esc` restores focus):** Duration-spread contact sheet, read-only temporal context bar with `t_start - pre_roll` playback, `native_pts_range`, assertion evidence badges (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, `NOT_OBSERVED`), and 2-up/4-up comparison trigger.

---

## 2. Visual, Media & Interaction Standards (`PROPOSED`)

- **Appearance & Tokens:** 3-layer token system supporting **Darkroom** (`#0E1116` canvas, default for screening/telemetry) and **Archival Light** (`#F5F4F0` canvas, default for curatorial review). Tabular monospace (`tabular-nums`) for all timecodes and PTS values.
- **Aspect-Ratio Integrity:** Default to `contain` (neutral letterbox/pillarbox) or justified masonry so performers are never cropped.
- **Long-Recording Navigation (1–3+ Hours):** Multi-scale zoomable scrubber (overview track + 2–5 min local zoom band) and hierarchical contact sheets.
- **No-Edit Guardrail:** Strictly read-only temporal inspection; no razor/split, track lanes, or export/render controls (Gate 3 remains parked).

---

## 3. Technical & Core Reuse Architecture (`PROPOSED`)

- **Desktop Stack (macOS-first):** **SwiftUI** shell + **AppKit (`NSCollectionView`)** for 10k+ virtualized grids + **`AVFoundation`/`AVKit`** for source-native playback + **`Metal`/`ImageIO`** for packed sprite-atlas hover scrubbing (`QoSClass.utility`/`background` isolation for indexing). Aligns with `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`).
- **Core & MCP Boundary:** Unidirectional `Desktop GUI -> Typed Local IPC -> Shared Core (src/vip_fvs) <- Independent MCP Server`.
- **Direct Core Reuse (`VERIFIED_SOURCE_CODE`):** Reuse `MultiSourceRetrievalCandidate`, `MultiSourceIndexResult`, `LocalPreviewAdapter`, and `temporal_handles.py` (`verify_source_file_immutable_no_links`); keep `prototypes/google-video-analyzer/` preserved (Rule 16).

---

## 4. Offline, Epistemic & Accessibility Invariants (`PROPOSED`)

- **5-Axis Orthogonal State:** Surface *Source Availability*, *Index Coverage*, *Preview Cache State*, *AI/Inference Mode*, and *Result Freshness* independently using **icon + text** (never color alone, `A11Y-06`).
- **Epistemic Honesty:** Never display raw uncalibrated similarity floats as "confidence" (`USAB-03`); distinguish `EDITORIAL_INFERENCE` from `MEASURED`/`VISUALLY_OBSERVED`; treat `NOT_OBSERVED` as unavailable evidence, never negative evidence.
- **Keyboard & VoiceOver First:** Roving tabindex in grids/filmstrips, `J/K/L` + `Left/Right` cached scrubbing, `:focus-within` action visibility, `prefers-reduced-motion` compliance, and `aria-live` announcements (`A11Y-01..06`, `USAB-01..03`).

---

## 5. Next Verification Step (When Implementation Is Authorized)

1. Build a minimal throwaway benchmark (`MEASURED` target) testing 10,000-item `NSCollectionView` scroll + 8×8 sprite-atlas hover scrubbing under simulated background indexing load.
2. Standardize MCP error-code schemas (`OFFLINE_DISK`, `PARTIAL_INDEX`, `LOCAL_FALLBACK`) and preview-cache eviction policy.
