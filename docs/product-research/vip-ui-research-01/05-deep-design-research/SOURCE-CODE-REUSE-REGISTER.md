# Source Code Reuse Register (VIP-UI-RESEARCH-01E)

**Scope:** Domain E — Inventory of existing VIP source files, components, functions, and data contracts, classified by reuse disposition for the modular desktop UI, shared core, and independent MCP service.  
**Provenance Legend:** `VERIFIED_SOURCE_CODE`, `VENDOR_DOCUMENTED`, `PROPOSED`, `NOT_OBSERVED`.

---

## 1. Disposition Summary

| Disposition | Meaning |
| :--- | :--- |
| **Preserve** | Keep intact as-is (e.g., parked Gate 3 / historical evidence, or preserved snapshot). |
| **Reuse Directly** | Import/call directly from the shared core or MCP/GUI bridge without semantic changes. |
| **Adapt / Wrap** | Keep core logic/contracts, wrap with async/IPC/cancellation or capability-driven UI adapters. |
| **Refactor** | Restructure internal coupling before product use (e.g., separate synthetic-only guards from general product paths when authorized). |
| **Replace / Reimplement** | Do not carry forward; build clean replacement in the target architecture. |
| **Retire from Everyday UI** | Keep in backend/diagnostics/CLI only; do not expose in primary operator surfaces. |

---

## 2. Register of Inspected Source Modules & Contracts

| Module / Path | Key Symbols & Contracts (`VERIFIED_SOURCE_CODE`) | Disposition | Rationale & Notes |
| :--- | :--- | :--- | :--- |
| `src/vip_fvs/multi_source_retrieval.py` | `MultiSourceRetrievalCandidate`, `MultiSourceRetrievalResult`, `retrieve_multi_source` | **Reuse Directly** | Core ranked retrieval contract with stream attribution and candidate sorting. Ideal shared contract for both GUI AI Search and MCP tool responses. |
| `src/vip_fvs/multi_source_index.py` | `MultiSourceEntryResult`, `MultiSourceIndexResult`, `index_multi_source_manifest` | **Adapt / Wrap** | Provides incremental/resumable disposition counts (`INDEXED`, `SKIPPED_UNCHANGED`, `REUSED_DUPLICATE`, `FAILED`). Wrap with progress callbacks and cancellation for Index Manager UI. |
| `src/vip_fvs/local_preview.py` | `PreviewRefusal`, `PreviewSourcePin`, `PreviewAuthorization`, `PreviewArtifact`, `LocalPreviewAdapter` | **Reuse Directly / Adapt** | Enforces digest-bound preview rendering and local path safety. Reuse `PreviewArtifact` metadata for cached hover-scrubbing and offline-disk fallback. |
| `src/vip_fvs/temporal_handles.py` | `TemporalHandleRefusal`, `verify_source_file_immutable_no_links`, `resolve_occurrence_stream_binding`, `refine_clip_with_handles` | **Reuse Directly** | Enforces source-byte immutability and native integer PTS/rational timebase binding. Essential for accurate source playback/seek. |
| `src/vip_fvs/coordinator.py` | `CoordinatorNotConfigured`, `run_vertical_slice` | **Adapt / Wrap** | Single synchronous entry point (`__init__.py`). Wrap in an async worker/IPC boundary for non-blocking GUI and MCP execution. |
| `src/vip_fvs/cli.py` & `src/vip_fvs/cli_multi_source.py` | `_preview_real`, `index_multi_product`, `_index_result_summary` | **Retire from Everyday UI** | CLI-specific argument parsing and synthetic-only preflight (`_synthetic_attestations`). Preserve for headless/CI/diagnostics; do not shell out from GUI. |
| `src/vip_fvs/source_authority/` & `native/source-authority/` | macOS native source authority bindings | **Reuse Directly** | Preserve for macOS-specific source custody verification when running on Darwin. |
| `src/gate3/*`, `src/vip_fvs/reels_contracts.py`, `src/vip_fvs/editorial_plan.py` | `reels_*`, `editorial_plan`, Gate 3 timeline/render/QC | **Preserve (Parked)** | Per 2026-12-01 Owner product-scope override (`VENDOR_DOCUMENTED`), preserve all editing/render/QC code but exclude from active UI/MCP finish line. |
| `prototypes/google-video-analyzer/` | `App.tsx`, `api.ts` (`generateContent`, `uploadFile`), `VideoPlayer.tsx`, `Chart.tsx` | **Replace / Reimplement** | Per `AGENTS.md` Rule 16, preserved snapshot only. Direct browser `@google/genai` + `GEMINI_API_KEY` coupling is incompatible with VIP security/custody boundaries. |
| `src/gate0/`, `src/gate1/`, `src/gate2/` | Gate evaluation harnesses, `siglip_local.py`, `ffprobe_frame_rows.py` | **Retire from Everyday UI** | Keep as backend/evaluation infrastructure. Expose only summary diagnostics/evidence-class metadata in Settings/Diagnostics if needed. |
| Desktop GUI & MCP Server | — | **NOT_OBSERVED** | No production desktop GUI or MCP server implementation exists in `src/` on `main`; must be built against the shared `src/vip_fvs` core contracts. |
