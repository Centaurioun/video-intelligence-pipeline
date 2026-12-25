# Modular UI Architecture (VIP-UI-RESEARCH-01E)

**Scope:** Domain E — Modular UI Architecture & Implementation Reuse for the Video Intelligence Pipeline (VIP) desktop operator application and shared core/MCP boundary.  
**Provenance Legend:** `VERIFIED_SOURCE_CODE`, `VENDOR_DOCUMENTED`, `PROPOSED`, `NOT_OBSERVED`, `EDITORIAL_INFERENCE`.

---

## 1. Current Baseline & Architectural Boundary

- **Desktop GUI:** `NOT_OBSERVED` in `src/`. The only UI artifact in the repository is `prototypes/google-video-analyzer/` (`VERIFIED_SOURCE_CODE`: React 19 + Vite + TypeScript + D3), which couples browser state directly to `@google/genai` via `process.env.GEMINI_API_KEY` (`prototypes/google-video-analyzer/api.ts`). Per `AGENTS.md` Rule 16, it is a preserved snapshot and must not be refactored into production or reused for provider/key coupling.
- **Shared Core & CLI:** `VERIFIED_SOURCE_CODE` in `src/vip_fvs/` (`coordinator.py`, `multi_source_index.py`, `multi_source_retrieval.py`, `local_preview.py`, `temporal_handles.py`, `cli.py`, `cli_multi_source.py`).
- **MCP Service:** `NOT_OBSERVED` in `src/` on `main`; specified in `PRODUCT.md` (`VENDOR_DOCUMENTED`) as an independently runnable local-first service sharing the same core and local index as the desktop GUI, with no dependency on an open GUI.

---

## 2. State Architecture (4-Tier Separation) (`PROPOSED`)

To prevent UI coupling, stale-read bugs, and accidental mutation of immutable source media, state is partitioned into four explicit tiers:

| Tier | Ownership | Persistence | Examples |
| :--- | :--- | :--- | :--- |
| **1. Shared App State** | Core/Service Bridge | In-memory (session) | Active index root, core health/capability flags, AI adapter connectivity status, active background indexing job handles. |
| **2. Workspace-Specific State** | Active Workspace / Tab | In-memory + ephemeral session restore | Current search query, active filters, selected `MultiSourceRetrievalCandidate`, hover-scrub timestamp, playback position, active request token. |
| **3. Persistent Preferences** | User / Machine Config | Local config file (e.g., JSON/TOML outside repo) | Theme/density, default preview quality/budget, keyboard shortcuts, layout panel sizes, last opened index root. |
| **4. Durable Research / Collection State** | Core / Local Index DB | Versioned local store (SQLite/JSONL) | Saved source-attributed selections, collections, `MultiSourceIndexResult` manifests, `PreviewArtifact` cache metadata, `TemporalHandle` bindings. |

---

## 3. Workspace Descriptors, Layout Config & Navigation (`PROPOSED`)

Per `PRODUCT.md` (`VENDOR_DOCUMENTED`), the desktop UI exposes five primary surfaces:
1. **AI Search** (natural-language query, English rewriting/multi-query fusion, ranked `MultiSourceRetrievalCandidate` results with evidence classes)
2. **Video Library** (catalog browsing, contact sheets, filmstrips, cached hover scrubbing, source playback)
3. **Collections** (durable research selections, source-attributed clips/moments)
4. **Index Manager** (incremental/resumable indexing, versioned profiles, `MultiSourceIndexResult` dispositions)
5. **Settings** (preferences, supported account/API integration, diagnostic/custody inspection)

- **Workspace Descriptors:** Each surface is defined by a declarative descriptor (`id`, `label`, `requiredCapabilities`, `defaultLayout`).
- **Layout Config:** Fixed, predictable split-pane geometry (e.g., Left: Navigation/Facets; Center: Results/Library Grid; Right: Evidence & Source Inspector / Player). Avoid speculative plugin frameworks or arbitrary dockable-window engines; keep layout state serializable as simple pane ratios and collapse flags.
- **Navigation:**URL/route-like internal state (`surface` + `selectedEntityId` + `queryParams`) so deep-linking from MCP results or Collections into a specific source occurrence and PTS interval is deterministic.

---

## 4. Dependency Isolation & Core/MCP Boundary (`PROPOSED`)

- **Strict Unidirectional Dependency:**
  `Desktop GUI` -> `Typed Local IPC / Bridge` -> `Shared Core (src/vip_fvs)` <- `Independent MCP Server`
- **No Browser-Key / Provider Coupling:** AI inference, query rewriting, and local embedding (`siglip_local.py` / EmbeddingGemma 2) live behind core adapters, never in the UI layer.
- **Immutable Source & Custody Preservation:** The UI never writes to source media paths. All source access goes through `verify_source_file_immutable_no_links` and `resolve_occurrence_stream_binding` (`src/vip_fvs/temporal_handles.py`, `VERIFIED_SOURCE_CODE`).
- **Deferred Scope Isolation:** `src/gate3/` and `reels_*` / `editorial_plan.py` (`VERIFIED_SOURCE_CODE`) remain parked and excluded from the active UI navigation and core bridge.

---

## 5. Async Resilience: Cancellation, Request Invalidation & Error Boundaries (`PROPOSED`)

- **Cancellation:** Long-running operations (indexing, preview rendering via `LocalPreviewAdapter`, AI query expansion) must accept a cancellation token / `AbortController` at the UI-to-core boundary so navigating away or typing a new query aborts superseded work.
- **Request Invalidation:** Every search/preview request carries a monotonic `requestId` (or query fingerprint). Responses arriving for a superseded `requestId` are discarded before state commit, preventing out-of-order result flicker.
- **Error Boundaries & Honest Degradation:**
  - Surface-level error boundaries isolate failures (e.g., a corrupted preview frame in Video Library does not crash AI Search or Collections).
  - Map core refusals (`PreviewRefusal`, `TemporalHandleRefusal`, `CorpusAdmissionError` — `VERIFIED_SOURCE_CODE`) to explicit, actionable UI states rather than generic spinners.

---

## 6. Capability-Driven Presentation (`PROPOSED`)

The UI adapts its affordances based on runtime capability flags reported by the core:
- **Offline Source Disks:** When a source volume is unmounted, `Video Library` and `AI Search` remain functional using cached `PreviewArtifact`s and index metadata, while original-source playback controls degrade honestly to an "Offline Source" state.
- **AI Adapter Unavailable:** Direct local semantic search (`retrieve_multi_source`) remains available; AI query rewriting/expansion controls indicate local-only fallback mode.
- **Diagnostics Separation:** Everyday UI surfaces hide low-level Gate/custody/attestation internals, while a dedicated Diagnostics/Custody drawer (or Settings sub-view) preserves access to `manifest_digest`, `generation_id`, `space_id`, and assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`, `NOT_OBSERVED`).

---

## 7. Maintainable Design-System Architecture (`PROPOSED`)

- **3-Layer Token Hierarchy:**
  1. *Primitive tokens* (raw palette, spacing scale, type scale)
  2. *Semantic tokens* (surface background, text primary/muted, evidence-class badges, offline/warning states)
  3. *Component tokens* (card padding, filmstrip height, player controls)
- **No Speculative Plugin Frameworks:** Build a small, typed internal component library (Result Card, Filmstrip/Contact Sheet, Evidence Badge, Temporal Interval Pill, Source Player) tailored to performing-arts archive discovery.
