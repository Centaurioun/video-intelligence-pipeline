# Product

<!-- impeccable:product-schema 1 -->

> **OWNER_APPROVED_PRODUCT_DIRECTION — 2026-12-01; IMPLEMENTATION NOT AUTHORIZED BY THIS RECORD.** Read the [consolidated AI-first MCP retrieval design](docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md) and [project charter](docs/project/00_PROJECT_CHARTER.md). This replaces the active 2026-11-22 rough-cut/Reels product objective, not the historical evidence or execution contracts. Prior product context is preserved at [pre-change PRODUCT.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/9ac97331f4a63902d9f0eb292c18126e888827ac/PRODUCT.md), in [ADR-0004](docs/decisions/ADR-0004-owner-reels-outcome-and-ai-assisted-review.md) and its linked design.

## Platform

Local-first desktop operator application plus independently runnable MCP service. Concrete desktop framework and supported AI adapter remain implementation choices. Both use one shared core and local index; no dependency on an open GUI for MCP. Direct local search is always available; AI assistance is the default when connected and available.

## Users and purpose

The Owner is the confirmed first user: a researcher/editor searching a large performing-arts archive for useful footage. Archive custodians and other editorial researchers are additional role hypotheses. VIP should make it straightforward to find source videos and relevant temporal intervals in natural language, inspect visual evidence, browse cached previews, play/seek the original media when available and save source-attributed selections. The target ~400-hour archive is not a measured deployed corpus.

## Current capabilities to deliver

- Immutable source catalog, provenance, native temporal evidence and quality-first versioned multi-scale indexing; existing EmbeddingGemma 2 and MediaPipe are preferred reuse candidates, subject to compatibility and qualification.
- Direct local semantic search; AI-assisted intent understanding, English descriptive query rewriting, multi-query search, fusion/reranking and evidence-aware results. Preserve French canonical terms, Turkish/phonetic aliases and accent-insensitive/fuzzy lookup, with ambiguity handling.
- Independent VIP MCP server for Codex/compatible clients and dedicated desktop interface sharing a single core. Supported account integration only; no quota bypass.
- AI Search, Video Library, Collections, Index Manager and Settings surfaces. Video Hub App-inspired contact sheets, filmstrips, cached hover scrubbing, compact visuals and source playback. Reuse existing code with applicable notices and contracts.
- Independent analysis and preview sampling. Cached preview/index access with offline source disks; honest missing-source/preview states. Incremental/resumable indexing and versioned profiles.

Prioritize measured search usefulness over initial index build duration. Denser frames, shorter and overlapping windows, multi-scale representations, visual budgets, ROI and pose sampling are candidates, not predetermined optimal settings. Preserve reusable existing evidence and avoid unnecessary reindexing. No mandatory multilingual vector averaging or new model training.

## Deferred — not removed

Automated clipping/cutting, Reels generation, rough-cut assembly, montage, timeline/edit-plan generation, NLE interchange, render/media export and output QC are out of the current active product scope. Preserve all existing editing/QC code, tests, specifications, historical acceptance, branches and rationale. Exclude those capabilities from the active product completion denominator. Gate 3 is parked; no new edit/export work, Gate promotion or maturity change. Reopen only through an explicit future Owner decision. Search-result metadata and original-source playback are distinct from edited-media output.

## Operating and evidence constraints

Preserve source bytes and distinct occurrence/revision identities. Canonical assertion classes are MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED and EDITORIAL_INFERENCE; NOT_OBSERVED is a status. Semantic/provider time and score are candidate evidence, not exact boundaries or probabilities. Source-native integer PTS/rational timebase/stream and frame evidence govern exact locations; never use seconds × nominal FPS for VFR identity. Model agreement is provisional, not human gold. Gate 0/1/2 evidence boundaries remain intact; no Gate state changes. A product direction grants no implementation execution, protected/real archive processing, model download/training, external provider disclosure or production authority.

Local tools do not imply local remote-model inference/storage. Tool reads and privileged writes are separately controlled; no unrestricted archive or credential exposure. Rights, participant consent where applicable and provider-specific data handling remain prerequisites for external media disclosure. Use supported account/API mechanisms and local image compression. Preserve license notices.

## Success and next decisions

Demonstrate relevant ranked search results with reliable source identity, temporal candidate evidence, understandable visual previews and useful browsing, both through the GUI and independent MCP. Show limitations, coverage, missing sources and uncertainty; evaluate useful retrieval quality and operating costs on authorized workloads. Exact settings, schemas, adapter, UI framework and compatible reuse paths remain implementation decisions. Do not demand a Reel/export to complete discovery. The new direction is not a delivered product claim; use proportionate planning, testing, review and actual evidence before claiming success.

See [current handoff](docs/project/01_CURRENT_STATE_AND_HANDOFF.md) and [next-plan direction](docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md).
