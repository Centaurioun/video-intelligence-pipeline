# Sources & Evidence Register — VIP-UI-RESEARCH-01E

**Date:** 2026-12-12  
**Scope:** Consolidated register of repository sources, external vendor/domain references, prior `01A–01D` artifacts, and explicit `NOT_OBSERVED` gaps referenced across `VIP-UI-RESEARCH-01E`.

---

## 1. Verified Repository Sources (`VERIFIED_SOURCE_CODE`)

| Source Path | What Was Verified | Used By |
| :--- | :--- | :--- |
| `PRODUCT.md` | 2026-12-01 Owner-approved product direction: local-first + AI-first discovery, ~400-hour target archive hypothesis, 5 core surfaces (`AI Search`, `Video Library`, `Collections`, `Index Manager`, `Settings`), Video Hub App-inspired contact sheets/filmstrips/cached hover scrubbing, honest missing-source states, parked Gate 3 editing/export. | Domains A, B, C, D, E, F, G, H |
| `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` | Shared VIP core + independent MCP server + desktop UI architecture; Codex preferred first headless client; local fallback; disclosure boundaries; assertion evidence classes. | Domains D, G, H |
| `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` | Current project state, custody/containment boundaries, and handoff context. | Domain A |
| `src/vip_fvs/multi_source_retrieval.py` | `MultiSourceRetrievalCandidate`, `MultiSourceRetrievalResult`, `retrieve_multi_source` ranked retrieval contract with stream attribution. | Domain E |
| `src/vip_fvs/multi_source_index.py` | `MultiSourceEntryResult`, `MultiSourceIndexResult`, `index_multi_source_manifest` with incremental/resumable disposition counts. | Domain E |
| `src/vip_fvs/local_preview.py` | `PreviewRefusal`, `PreviewSourcePin`, `PreviewAuthorization`, `PreviewArtifact`, `LocalPreviewAdapter`. | Domain E |
| `src/vip_fvs/temporal_handles.py` | `TemporalHandleRefusal`, `verify_source_file_immutable_no_links`, `resolve_occurrence_stream_binding`, `refine_clip_with_handles`. | Domain E |
| `src/vip_fvs/coordinator.py` | `CoordinatorNotConfigured`, `run_vertical_slice` synchronous entry point. | Domain E |
| `src/vip_fvs/cli.py`, `cli_multi_source.py` | CLI-specific parsing and synthetic-only preflight (`_synthetic_attestations`). | Domain E |
| `src/vip_fvs/source_authority/` & `native/source-authority/Package.swift` | macOS native source authority bindings targeting Swift 6.0 and `.macOS(.v13)`. | Domains A, E, F |
| `src/gate3/*`, `reels_contracts.py`, `editorial_plan.py` | Parked Gate 3 timeline/render/QC code (excluded from active UI/MCP finish line). | Domain E |
| `prototypes/google-video-analyzer/` | Preserved React 19 + Vite + TypeScript + D3 snapshot with direct `@google/genai` + `GEMINI_API_KEY` coupling (Rule 16: do not refactor into production). | Domain E |

---

## 2. Prior Design Exploration (`OBSERVED_VISUAL_REFERENCE`)

| Artifact | Role in 01E |
| :--- | :--- |
| `DEEP-DIVE-SPECIFICATION-01D.md`, `WIREFRAME-WALKTHROUGH-01D.md` | Prior `01D` baseline: established safety invariants (non-color-only badges, generation-stamped cancellation, durable content-addressed collection refs), but introduced 5 structural assumptions challenged in Domain A (conflated `QueryBar`, popover `Collections`, omitted `Index Manager`/`Settings`, global `Minimal/Dense` toggle, passive `Library` cold start). |

---

## 3. External Vendor & Cross-Domain References (`VENDOR_DOCUMENTED`)

| Reference | Grounded Mechanics | Used By |
| :--- | :--- | :--- |
| **Apple Platform Docs** (`AVFoundation`, `AVKit`, `VideoToolbox`, `ImageIO`, `Metal`, `NSCollectionView`, `NSAccessibility`, `QoSClass`) | Hardware-accelerated decode, async thumbnail decode, mature 10k+ cell reuse/prefetching, VoiceOver/IME support, QoS isolation. | Domain F |
| **Video Hub App** | Pre-cached contact-sheet sprites and hover scrubbing over raw video decoding. | Domains B, C |
| **Photo Mechanic / Lightroom / Capture One** | Zero-mouse keyboard triage (`J/K/L`, arrows, `1–5`), 2-up/N-up Survey comparison. | Domain C |
| **Soundminer / ADSR / Loopcloud** | Audition-on-select, density overview, persistent shortlist tray. | Domain C |
| **napari / QuPath / Fiji** | Multi-scale pyramid/zoomable inspection, explicit provenance/overlay toggles. | Domain C |
| **Frame.io / Iconik / Eagle** | Hover-scrubbing sprite sheets, justified aspect-preserving grids, offline proxy badges. | Domain C |
| **Tauri / Electron / Qt (PySide6) / WebCodecs** | Framework footprint, `WKWebView` vs. Chromium media/GPU trade-offs, GIL/notarization considerations. | Domain F |
| **MCP (Model Context Protocol)** | Independent headless tool exposure, opaque identifiers, bounded read-only default. | Domain D |

---

## 4. Explicit `NOT_OBSERVED` Gaps

The following items are **not** present or verified in this worktree and must not be treated as measured or implemented:
1. **Production Desktop GUI & MCP Server:** `NOT_OBSERVED` in `src/` on `main` (referenced in `2026-12-01` spec and engineering-branch handoffs such as `desktop_workspace.py`, `preview_catalog.py`, `SharedRetrievalViews.swift`, `mcp_server.py`, but absent from this worktree).
2. **Runtime Benchmarks (`MEASURED`):** No 10,000-item scroll, 8×8 sprite-atlas hover-scrub, or ~400-hour archive memory/latency benchmarks exist in-repo yet.
3. **Preview Cache Eviction & MCP Error Schema:** Exact LRU vs. pinned-collection eviction policy under disk pressure and exact MCP error-code schemas (`OFFLINE_DISK`, `PARTIAL_INDEX`, `LOCAL_FALLBACK`) are `NOT_OBSERVED`.
4. **Deployed Corpus & Model Qualification:** ~400-hour archive is a design target hypothesis; `EmbeddingGemma 2` and `MediaPipe` pose evidence are historical spike candidates (`OBSERVED_DEMONSTRATION`), not yet admitted/qualified in `src/vip_fvs/`.
