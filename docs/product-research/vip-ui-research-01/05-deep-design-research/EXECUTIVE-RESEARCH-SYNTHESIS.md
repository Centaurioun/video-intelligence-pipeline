# Executive Research Synthesis — VIP-UI-RESEARCH-01E

**Date:** 2026-12-12  
**Scope:** Cross-domain synthesis of all 10 specialist research documents (`VIP-UI-RESEARCH-01E`, Domains A–H).  
**Status:** Design Research Synthesis Only (No production code modified).

---

## 1. Prior Research (`01A–01D`) vs. Original `01E` Findings

| Aspect | Prior `01A–01D` Baseline (`OBSERVED_VISUAL_REFERENCE`) | Original `01E` Findings (`EDITORIAL_INFERENCE` / `PROPOSED`) |
| :--- | :--- | :--- |
| **Navigation & Surfaces** | Top-bar `Library \| Search` tabs + `Cmd+B` `Collections` popover + `Index` status pill modal. | **4-Workspace Left-Rail Shell** (`Discover`, `Library`, `Collections`, `Index & System`) + **Persistent Right Inspector**, surfacing all 5 `PRODUCT.md` (`VERIFIED_SOURCE_CODE`) jobs without modal/popover burial (Domain A). |
| **Search vs. Filter** | Single global `QueryBar` that auto-switches `Library` → `Search`. | **Separated Input Model**: `Discover` owns the semantic `QueryBar`; `Library` owns a zero-AI local catalog filter; `Cmd+K` routes intent explicitly (Domain A). |
| **Density Control** | Global binary `Minimal` / `Dense` toggle (`Cmd+Shift+M`). | **3-Tier Progressive Disclosure** with per-workspace density (`Library` defaults to `Minimal`/visual; `Discover` & `Collections` default to `Dense`/evidence) (Domain A). |
| **Workspace Adaptation** | Explored adaptive workspace concepts. | **Adversarial Guardrail**: Rejects autonomous layout rearrangement; defines minimum coherent Adaptive Workspace as a **fixed 3-zone shell** with user-initiated view/drawer toggles (Domain H). |
| **Desktop Stack** | Unspecified (`NOT_OBSERVED` in `01D`). | **SwiftUI shell + AppKit (`NSCollectionView`) + `AVFoundation` + `Metal`/`ImageIO`** over local IPC to `src/vip_fvs` Python core, aligned with `native/source-authority/Package.swift` (`VERIFIED_SOURCE_CODE`) (Domain F). |
| **Offline & Failure States** | Basic availability badges. | **5-Axis Orthogonal State Model** + 18-scenario matrix enforcing *Missing Source ≠ Deleted Media* and *Unavailable Evidence ≠ Negative Evidence* (Domain G). |
| **AI & MCP Integration** | High-level AI search concept. | **AI-First Without Chatbot Trap**: Transparent Query Plan strip, French/Turkish/phonetic alias disambiguation, and **Research Session Manifest** handoff from headless Codex/Claude MCP into VIP's visual Inspector (Domain D). |

---

## 2. Cross-Domain Synthesis & Resolved Tensions

### 2.1 Information Architecture: 4-Workspace Rail vs. 3-Zone Fixed Shell (Domains A & H)
- **Tension:** Domain A proposed 4 workspaces (`Discover`, `Library`, `Collections`, `Index & System`) + `Inspector`, while Domain H warned against 5-surface fragmentation and autonomous layout thrashing.
- **Resolution (`PROPOSED`):** Both converge on a **fixed 3-zone shell**: (1) Left Navigation Rail (4 primary workspaces: `Discover`, `Library`, `Collections`, `Index & System`—unifying `Index Manager` & `Settings`), (2) Flexible Center Canvas (preserving query, scroll, and selection state across switches per `USAB-01`), and (3) Toggleable Right `Inspector` (`Cmd+I`, `Esc` restores focus).

### 2.2 Visual Direction vs. Native macOS Performance (Domains B, C & F)
- **Tension:** Domain B proposed 4 distinct visual directions (*Archival Light Table*, *Precision Telemetry Deck*, *Quiet Cinema Stage*, *Semantic Atlas*), while Domain F identified SwiftUI `LazyVGrid` scroll-hitch risks at 10,000+ items and `Metal`/`NSCollectionView` requirements.
- **Resolution (`PROPOSED`):** Use **one unified 3-layer token system** (supporting Darkroom default `#0E1116` and Archival Light `#F5F4F0`) and **one Media Card / Filmstrip component** backed by `NSCollectionView` + `ImageIO`/`Metal` sprite-atlas UV scrubbing. This delivers *Precision Telemetry Deck* density in `Discover`/`Collections` and *Archival Light Table* clarity in `Library` without duplicating UI code.

### 2.3 AI-Native Handoff vs. Offline & Stale-Index Truth (Domains D & G)
- **Tension:** Domain D's headless Codex/Claude MCP workflows and `Research Session Manifest` handoffs could break or mislead if source disks are unmounted or indexes update mid-session.
- **Resolution (`PROPOSED`):** Every MCP-imported candidate and UI card carries the **5-axis orthogonal state** (Source Availability, Index Coverage, Preview Cache State, AI/Inference Mode, Result Freshness). Stale-generation fencing preserves `query_snapshot` and `raw_hits` while disabling stale action tokens and surfacing a non-destructive *"Index updated — Re-run query"* banner.

### 2.4 Core Reuse & Custody Boundary (Domains E & G)
- **Verified Baseline (`VERIFIED_SOURCE_CODE`):** `src/vip_fvs/` already provides `MultiSourceRetrievalCandidate`, `MultiSourceIndexResult`, `LocalPreviewAdapter`, and `temporal_handles.py` (`verify_source_file_immutable_no_links`).
- **Architectural Boundary (`PROPOSED`):** Strict unidirectional dependency: `Desktop GUI -> Typed Local IPC -> Shared Core (src/vip_fvs) <- Independent MCP Server`. `prototypes/google-video-analyzer/` remains a preserved snapshot (Rule 16); `src/gate3/` remains parked.

---

## 3. Verification & Benchmark Gaps (`NOT_OBSERVED`)

- **No Production GUI/MCP on `main`:** Desktop GUI and MCP server implementations are `NOT_OBSERVED` in `src/` on `main`.
- **No Runtime Benchmarks (`MEASURED`):** 10,000-item `NSCollectionView` scroll, 8×8 sprite-atlas hover-scrubbing, and ~400-hour archive memory/latency metrics are `NOT_OBSERVED` and must be benchmarked when implementation is authorized.
