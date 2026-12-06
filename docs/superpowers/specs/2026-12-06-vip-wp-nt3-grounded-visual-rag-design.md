# WP-NT-3 — Grounded Visual RAG Design Specification

- **Task**: `VIP07-WP-NT3-GROUNDED-VISUAL-RAG-DESIGN-059`
- **Date**: `2026-12-06`
- **Base Checkpoint**: `414fe3db41833912e6d9d7b19a5737486b8417e3` (Stage C `QUALIFIED_STAGE_C_PRODUCT`)
- **Status**: `APPROVED_WITH_AMENDMENTS_060` (Architecture B approved under `VIP07-PRODUCT-FRONTIER-20261206-060`; amended for `A60-01..A60-05`)
- **Authoritative References**:
  - [AI-first MCP retrieval design](2026-12-01-vip-ai-first-mcp-retrieval-design.md)
  - [EG2 Cookbook — Integration Opportunities](../../research/embeddinggemma2-cookbook-2026-12-01/INTEGRATION_OPPORTUNITIES.md)
  - [Current State and Handoff](../../project/01_CURRENT_STATE_AND_HANDOFF.md)

---

## NT3-D01 — Current Repository Capability and Reuse Inventory

Stage C (`be7bcc28` / `414fe3db`) established qualified real-EG2 (Apple MPS, BF16) persistence and 3-interface retrieval parity (`cli`, `mcp`, `bridge`) on synthetic fixtures. The following existing modules form the direct reuse substrate for WP-NT-3:

| Capability | Existing Module(s) | Verified Current State | WP-NT-3 Reuse Role |
|---|---|---|---|
| Controlled EG2 runtime & processor receipts | `src/vip_fvs/eg2_runtime.py`, `src/vip_fvs/eg2_model_loader.py` | `RealEG2SessionBundle`, `OrderedVideoWindow`, `OrderedVideoFrame`, `ProcessorReceipt`, singleton `embed_images((img,))` and `encode_video_windows((w,))` | Reuse exact qualified `POINT` and `VIDEO_WINDOW` profiles (`O01`); no new model or Gemma 4 dependency |
| Hybrid dense + FTS5 lexical POINT serving | `src/vip_fvs/hybrid_product_serving.py`, `src/vip_fvs/lexical_sidecar.py`, `src/vip_fvs/point_metadata_snapshot.py` | RRF fusion returning `channel_ranks`, `query_provenance`, `exact_term_matches`, `exact_term_provenance`, `dense_score`, native PTS/timebase, `evidence_class`, `binding_eligible` | Primary candidate-shortlist producer for `POINT` |
| Admitted ordered-video window serving | `src/vip_fvs/video_serving.py`, `src/vip_fvs/video_index.py` | Returns `window_fingerprint`, `start_pts`, `end_pts_exclusive`, `timebase_num/den`, `stream_index`, `source_sha256`, `occurrence_bindings` | Primary candidate-shortlist producer for `VIDEO_WINDOW` |
| Shared discovery & opaque ref resolution | `src/vip_fvs/discovery_service.py` | `resolve_candidate_reference`, `resolve_candidate_cached_preview`, `resolve_source_identity_cached_preview` | Reuse session-scoped opaque `candidate_ref` & `occurrence_id` resolution |
| Revision-bound preview cache & safe opener | `src/vip_fvs/preview_cache.py`, `src/vip_fvs/preview_catalog.py` | `PreviewCacheIdentity(source_revision_id, configuration_digest)`, `O_NOFOLLOW`/`O_DIRECTORY` containment, `preview_catalog.resolve_cached_preview` | Reuse for safe read-only visual artifact bytes (`cached_preview`) without touching source media |
| Native Desktop Bridge | `src/vip_fvs/bridge.py` | Exposes `search_hybrid`, `search_video`, `cached_preview`, `cached_preview_identity`, `source_playback` over JSONL stdio | Already serves base64 cached previews; align schema with typed visual-evidence bundle |
| Native MCP Server | `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py` | Exposes `search`, `search_intelligence`, `similarity`, `candidate_detail`, `search_hybrid`, `search_video` (text JSON only) | **Gap**: lacks `inspect_visual_evidence` (and `ImageContent` / evidence bundle) for MCP AI clients |
| CLI | `src/vip_fvs/cli.py` | Exposes `search-hybrid`, `search-video`, `preview-real` (gated) | **Gap**: lacks read-only `inspect-visual-evidence` command matching MCP/Bridge parity |

---

## NT3-D02 — O01 / O03 / O12 Research-to-Product Reconciliation

1. **O01 (Exact Model and Processor Identity)**:
   - Retained unchanged. `POINT` and `VIDEO_WINDOW` embeddings remain produced exclusively by the Stage-C-qualified EG2 runtime (`RealEG2SessionBundle`) with explicit `profile_fingerprint` and `semantic_space_id` checks.
   - Grounded Visual RAG **never** alters retrieval scores or re-encodes embeddings with an unqualified model.
2. **O03 (Simple Visual RAG)**:
   - Reconciles Cookbook "Simple Visual RAG" with VIP's AI-first MCP architecture: **EG2 retrieves; the existing supported AI client (Codex/Claude/compatible MCP client) performs visual reasoning** over bounded, source-attributed visual evidence returned by VIP.
   - No second local generative model (e.g., Gemma 4) is introduced. Direct search (`search_hybrid`, `search_video`) continues to work independently of visual inspection.
3. **O12 (Variable Detail / Processor Budgets) & O13 (Selected Visual Review)**:
   - Cookbook O12 tracks actual retained frames and token budgets rather than nominal arithmetic. In VIP's product boundary, O12/O13 translate to a **two-tier bounded evidence inspection budget** per MCP/CLI/Bridge call:
     - **Shortlist Tier (Metadata + Provenance only)**: `top_k` candidates from `search_hybrid` / `search_video` carry **zero** raw image bytes by default, preserving fast response times and bounded token/memory budgets.
     - **Inspected Evidence Tier (Explicitly Requested)**: `inspect_visual_evidence` fetches **only** bounded, revision-bound cached preview frames (e.g., `max_candidates <= 4`, `max_frames_per_candidate <= 4`, `max_total_bytes <= 2 MiB`) for selected candidates, returning explicit `observed_frame_count`, `retained_byte_size`, `preview_configuration_digest`, and `source_time` coordinates.
   - If a preview cache entry is absent or stale, the contract returns `preview_availability: "UNAVAILABLE"` / `NOT_OBSERVED` rather than triggering on-the-fly unbudgeted ffmpeg decoding.

---

## NT3-D03 — Three Genuinely Distinct Architecture Alternatives

| Dimension | Alternative A: Eagerly Augmented Search Responses (No Reasoning) | Alternative B: Bounded On-Demand Evidence Bundle for Existing AI Client (**Recommended**) | Alternative C: Server-Side Controlled Iterative Search-Inspect-Refine Agent Loop |
|---|---|---|---|
| **Mechanism** | `search_hybrid` / `search_video` automatically attach base64 preview images to every candidate in the search response. | Search returns lightweight provenance candidates (`candidate_ref` / `window_fingerprint`). A separate read-only `inspect_visual_evidence` tool/command resolves bounded cached frames + structured provenance for selected candidates, consumed by the MCP AI client. | VIP's MCP server embeds an internal multi-step planner loop that runs search, calls a local VLM or external LLM, refines queries, and returns a final synthesized answer. |
| **Pros** | Single round-trip; zero new MCP tool needed. | Clean separation of retrieval vs visual inspection; preserves fast parity-tested `search_hybrid`/`search_video`; works with any MCP multimodal client; zero new generative model; strict byte/count caps. | Can automate multi-hop refinement in non-agentic UIs. |
| **Cons / Risks** | Bloats every search payload with MBs of base64 images even when user only wants timestamps; breaks existing lightweight JSON parity & context budgets; cannot selectively inspect deeper frames. | Requires 2 client steps (search -> inspect) when visual reasoning is desired. | Violates "no new local generative model / no autonomous server-side agent framework" discipline; couples VIP core to LLM prompting/API keys; hard to test deterministically. |
| **Disposition** | **Rejected** (violates O12 budget discipline and bloats existing Stage-C-qualified search contracts). | **Selected** for WP-NT-3 vertical slice. | **Deferred** (`O07` future client-side orchestration only after O03 evidence contract is proven). |

**Reconsideration Triggers**:
- Revisit Alternative A only if a dedicated desktop thumbnail strip requires fixed tiny low-res sprites (< 16 KiB) inline without MCP context bloat.
- Revisit Alternative C (`O07`) only as **client-side** AI orchestration (Codex/Claude calling `search_*` -> `inspect_visual_evidence` -> narrower `search_*`) after NT-3's `inspect_visual_evidence` contract is qualified.

---

## NT3-D04 — Recommended Smallest Useful Vertical Slice

1. **Core Read-Only Evidence Resolver (`src/vip_fvs/visual_rag_evidence.py`)**:
   - Takes a bounded list of candidate identifiers (`candidate_ref` from `search_hybrid` / `discovery_service`, or explicit `window_fingerprint` + `generation_id` + `revision_id` from `search_video`) and `preview_kind` / `max_frames`.
   - Resolves each candidate's source attribution, native PTS/timebase, retrieval provenance (`channel_ranks`, `exact_term_matches`, `score`), and revision-bound cached preview artifact(s) via `preview_catalog.resolve_cached_preview` (read-only, `O_NOFOLLOW`).
   - Enforces hard caps (`max_candidates=4`, `max_frames_per_candidate=4`, `max_total_bytes=2_097_152`) and builds an **Assertion-Level Grounding & Abstention Skeleton** separating `MATCHED` retrieval facts, `MEASURED` cache/byte/PTS facts, and `NOT_OBSERVED` slots for visual/audio claims not yet inspected by a human or AI client.
2. **Three-Interface Exposure**:
   - **MCP (`mcp_server.py` / `mcp_tools.py`)**: New read-only tool `inspect_visual_evidence` returning structured JSON provenance + `types.ImageContent` blocks (when `include_image_content=True` and preview bytes are available).
   - **Bridge (`bridge.py`)**: New `inspect_visual_evidence` JSONL operation alongside existing `cached_preview`.
   - **CLI (`cli.py`)**: New `inspect-visual-evidence` subcommand outputting canonical JSON (with optional `--include-base64` flag, default metadata-only for terminal safety).
3. **Desktop UI Readiness**: Bridge returns the exact same typed evidence envelope so `VIPDesktop` can display candidate frames alongside source-attributed explanations without duplicating logic.

---

## NT3-D05 — Typed Candidate-to-Visual-Evidence Contract

Schema ID: `vip07.visual-rag-evidence-bundle.v1`

```json
{
  "schema_id": "vip07.visual-rag-evidence-bundle.v1",
  "status": "OK",
  "query_context": {
    "original_query": "controlled arabesque with clear body silhouette",
    "representation_kind": "POINT"
  },
  "budget": {
    "max_candidates": 4,
    "max_frames_per_candidate": 4,
    "max_total_bytes": 2097152,
    "observed_candidates": 1,
    "observed_frames": 1,
    "observed_total_bytes": 18432
  },
  "items": [
    {
      "candidate_id": "pk-1",
      "candidate_type": "POINT",
      "source_attribution": {
        "source_revision_id": "rev-stagec-1",
        "occurrence_id": "occ-stagec-1",
        "selected_stream_index": 0,
        "coordinate_domain": "SOURCE_PTS",
        "start_pts": 0,
        "end_pts_exclusive": 1,
        "timebase_num": 1,
        "timebase_den": 1000
      },
      "retrieval_evidence": {
        "evidence_class": "MATCHED",
        "rank": 1,
        "rrf_score": 0.016393,
        "dense_score": 0.7812,
        "channel_ranks": [["DENSE", 1], ["LEXICAL_FTS5", 1]],
        "exact_term_matches": ["arabesque"],
        "exact_term_provenance": [["arabesque", "transcript:0000"]],
        "binding_eligible": false
      },
  "visual_artifacts": [
    {
      "artifact_id": "vis-001",
      "evidence_scope": "CANDIDATE_BOUND_NATIVE_PTS",
      "preview_kind": "NATIVE_FRAME_PNG",
      "availability": "AVAILABLE",
      "evidence_class": "MEASURED",
      "configuration_digest": "<64-hex>",
      "artifact_sha256": "<64-hex>",
      "mime_type": "image/png",
      "width": 224,
      "height": 224,
      "byte_size": 18432,
      "timing_basis": "SOURCE_NATIVE_PTS",
      "frame_count": 1,
      "sample_pts": 0,
      "timebase_num": 1,
      "timebase_den": 1000,
      "image_ref": "image_content[0]"
    }
  ],
  "grounding_constraints": {
    "can_claim_retrieval_match": true,
    "can_claim_visual_content_without_inspection": false,
    "can_claim_interval_continuity": false,
    "can_claim_audio_event": false,
    "can_claim_exact_edit_boundary": false,
    "audio_evidence_status": "NOT_OBSERVED",
    "visual_inspection_status": "NOT_OBSERVED",
    "abstention_reasons": []
  }
    }
  ]
}
```

**Invariants**:
- If `preview_cache_root` is unconfigured or the revision-bound artifact is missing, `visual_artifacts` has `"availability": "UNAVAILABLE"`, `"evidence_class": null`, `"observation_status": "NOT_OBSERVED"`, and `abstention_reasons` includes `"PREVIEW_ARTIFACT_UNAVAILABLE"`. (`NOT_OBSERVED` is an availability/observation marker, never a sixth canonical evidence class — `A60-03`.)
- Source-context previews (`preview_catalog.py`: `CONTACT_SHEET` / `FILMSTRIP`, 6 requested-offset JPEG tiles, `MAX_CACHED_PREVIEW_BYTES = 40 KiB`, `timing_basis: "REQUESTED_OFFSETS_NOT_NATIVE_PTS"`) MUST carry `evidence_scope: "SOURCE_CONTEXT_ONLY"` and `frame_count: 6`, distinct from `evidence_scope: "CANDIDATE_BOUND_NATIVE_PTS"` (`A60-01`).
- Disclosure of artifact bytes requires an explicit `DisclosureAuthorization` (`A60-04`, default-deny for protected archive previews and external cloud AI).
- See [WP-NT-3 Implementation Plan](../plans/2026-12-06-vip-wp-nt3-grounded-visual-rag-implementation-plan.md) for the binding `A60-01..A60-05` contracts and `NT3-P1..NT3-P5` execution steps.

---

## NT3-D06 — Assertion-Level Grounding and Abstention Policy

Every claim emitted in a Grounded Visual RAG response MUST map to one of the five canonical assertion classes or `NOT_OBSERVED`:

| Claim Type | Required Evidence | Canonical Class | Forbidden Upgrade |
|---|---|---|---|
| Candidate ranked #1 for query `arabesque` with RRF score `0.016393` | Retrieval result (`search_hybrid` / `search_video`) | `MATCHED` | Never claim movement actually occurred solely from retrieval score |
| Exact token `"arabesque"` matched in `transcript:0000` | Lexical sidecar `exact_term_provenance` | `MATCHED` | Never treat transcript text as visual confirmation |
| Frame at `pts=0` (`1/1000`s) has SHA-256 `...`, `224x224` PNG | `preview_catalog` + `ffprobe`/file metadata | `MEASURED` | Never infer frame dimensions/timestamps without measurement |
| Dancer's leg extension / clear silhouette is visible in `vis-001` | AI client actually inspected `image_content[0]` | `VISUALLY_OBSERVED` | Never emit `VISUALLY_OBSERVED` when `visual_artifacts` is `UNAVAILABLE` or uninspected |
| Applause / music cue heard | Indexed audio stream / audio inspection | `AUDIO_OBSERVED` | Must report `NOT_OBSERVED` when no audio stream/artifact is inspected |
| "Candidate 1 best fits 'controlled arabesque' because..." | Synthesis of `MATCHED` + `VISUALLY_OBSERVED` | `EDITORIAL_INFERENCE` | Must cite supporting `artifact_id`s and state uncertainties/gaps |

**Mandatory Abstention Rules**:
1. **No Visual Artifact -> Visual Abstention**: When `availability != "AVAILABLE"`, the client/formatter MUST state `visual_inspection_status: "NOT_OBSERVED"` and abstain from visual claims.
2. **Sparse Frame -> No Continuity Claim**: Inspecting 1–4 frames in a `VIDEO_WINDOW` cannot support "the movement remained controlled throughout the entire interval"; state only what was observed at the specific `sample_pts`.
3. **No Exact Edit Boundary**: `start_pts`/`end_pts_exclusive` are retrieval window coordinates, never NLE cut points (`can_claim_exact_edit_boundary: false`).

---

## NT3-D07 — CLI, MCP, and Desktop Integration Boundaries

- **Shared Core Boundary**: All three interfaces call a single pure function `inspect_visual_evidence(context, request)` in `src/vip_fvs/visual_rag_evidence.py`. No business logic is duplicated in `cli.py`, `mcp_server.py`, or `bridge.py`.
- **MCP (`src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`)**:
  - Registers `inspect_visual_evidence` tool (`candidate_ids`, `representation_kind`, `preview_kind`, `max_frames_per_candidate`, `include_images`).
  - Returns `[TextContent(type="text", text=<json_bundle>), ImageContent(type="image", data=<b64>, mimeType="image/png"), ...]` when `include_images=True` and artifacts are `AVAILABLE`, linking `image_ref: "image_content[i]"` in the JSON bundle.
- **Desktop Bridge (`src/vip_fvs/bridge.py`)**:
  - Adds `inspect_visual_evidence` operation returning the identical JSON bundle (with optional `preview_bytes_base64` per artifact, capped by `max_total_bytes`).
  - Existing `cached_preview` and `cached_preview_identity` remain backward-compatible for `VIPDesktop`.
- **CLI (`src/vip_fvs/cli.py`)**:
  - Adds `inspect-visual-evidence` subcommand returning the identical JSON bundle (excluding raw base64 by default unless `--include-base64` is passed).
- **Parity Invariant**: Excluding transport-specific image encoding (`ImageContent` vs base64 vs omitted), the structured `items`, `source_attribution`, `retrieval_evidence`, `artifact_sha256`, and `grounding_constraints` MUST be byte-identical across CLI, MCP, and Bridge.

---

## NT3-D08 — Resource, Privacy, and Authorization Boundaries

- **Read-Only & No Source Mutation**: `inspect_visual_evidence` only reads already-materialized `preview_cache_root` artifacts via `preview_catalog.resolve_cached_preview` (`O_NOFOLLOW`, directory-fd containment). It never decodes raw video, never mutates source media, and never writes to `point_index` or `video_index`.
- **Hard Resource Caps**:
  - `max_candidates`: hard cap `4` (refuse `> 4` with `VISUAL_RAG_BUDGET_EXCEEDED`).
  - `max_frames_per_candidate`: hard cap `4`.
  - `max_total_bytes`: hard cap `2 MiB` (`2,097,152` bytes); if adding an artifact exceeds `max_total_bytes`, fail closed or truncate remaining image payloads with `budget_exhausted: true` and `NOT_OBSERVED` status on unattached frames.
- **Privacy & Path Safety**:
  - Responses never expose raw host filesystem paths (`preview_cache_root` or `source_path`) — only opaque IDs (`source_revision_id`, `occurrence_id`, `artifact_id`, `configuration_digest`, `artifact_sha256`).
  - Symlinks, `..` traversal, and NUL bytes in any ref/root fail closed with safe error codes (`_SAFE_HANDLER_ERROR_CODES`).
- **Authorization**:
  - Preserves existing `PolicyDecision` / `manifest` / `admission` trust checks. Unadmitted or unverified generations fail closed.
  - Real archive media access and external cloud VLM calls remain **unauthorized** unless separately granted.

---

## NT3-D09 — Synthetic Acceptance Scenarios and Negative Challenges

| ID | Scenario / Challenge | Expected Outcome |
|---|---|---|
| `NT3-S01` | **Happy-path POINT inspection**: Search `arabesque` via `search_hybrid`, pass `candidate_ref` to `inspect_visual_evidence` with populated `preview_cache_root` | Returns `status="OK"`, `MATCHED` retrieval provenance, `MEASURED` artifact (`artifact_sha256`, `byte_size`), `ImageContent` on MCP, and `can_claim_interval_continuity=false`. |
| `NT3-S02` | **Happy-path VIDEO_WINDOW inspection**: Search via `search_video`, inspect `window_fingerprint` with `<= 4` cached frame previews | Returns `OrderedVideoWindow` native PTS bounds, per-frame `sample_pts`, and explicit `can_claim_interval_continuity=false`. |
| `NT3-S03` | **Cross-interface parity**: Run identical `inspect_visual_evidence` request across CLI, MCP, and Bridge | Identical `items`, `artifact_sha256`, `source_attribution`, and `grounding_constraints` across all 3 interfaces. |
| `NT3-N01` | **Missing/absent preview cache**: `preview_cache_root=None` or missing artifact | Returns `availability="UNAVAILABLE"`, `evidence_class="NOT_OBSERVED"`, `abstention_reasons=["PREVIEW_ARTIFACT_UNAVAILABLE"]`, zero `ImageContent`. |
| `NT3-N02` | **Budget overflow refusal**: Request `max_candidates=10` or artifacts exceeding `2 MiB` | Fails closed with `VISUAL_RAG_BUDGET_EXCEEDED` (or enforces `2 MiB` cap cleanly without OOM). |
| `NT3-N03` | **Symlink / traversal / stale ref attack**: Symlinked preview file or unknown `candidate_ref` | Fails closed with `CACHED_PREVIEW_UNAVAILABLE` / `DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED`; no host path leaked. |
| `NT3-N04` | **Grounding & abstention enforcement**: Validate that no bundle ever marks `can_claim_exact_edit_boundary=true` or emits `VISUALLY_OBSERVED` for unattached/unavailable frames | Deterministic schema/contract assertion passes. |

---

## NT3-D10 — Dependency Graph and Proposed Implementation Sequence

```
[Stage C Qualified Substrate: hybrid_product_serving + video_serving + preview_catalog + discovery_service]
        │
        ▼
[Step 1: Core Contract & Resolver (src/vip_fvs/visual_rag_evidence.py)]
   - Typed VisualEvidenceRequest / VisualEvidenceBundle dataclasses
   - Candidate resolution (POINT hybrid + VIDEO_WINDOW), budget caps, grounding constraints
   - Unit tests (NT3-S01, NT3-S02, NT3-N01, NT3-N02, NT3-N03, NT3-N04)
        │
        ├───────────────────────────┬───────────────────────────┐
        ▼                           ▼                           ▼
[Step 2a: MCP Tool]        [Step 2b: Bridge Op]        [Step 2c: CLI Command]
(mcp_tools.py,             (bridge.py:                 (cli.py:
 mcp_server.py:             inspect_visual_evidence)    inspect-visual-evidence)
 ImageContent + JSON)
        │                           │                           │
        └───────────────────────────┴───────────────────────────┘
                                    │
                                    ▼
[Step 3: 3-Interface Model-Free Parity & Integration Suite (NT3-S03)]
   - Verify CLI == MCP == Bridge on synthetic Stage-C-style fixtures + preview cache
                                    │
                                    ▼
[Step 4: Future (Separate Authorization)]
   - Real-media cached preview population & O07 client-side iterative search-inspect-refine
```

---

## Six-Cycle Iterative Refinement Summary

1. **Cycle 1 (Scope & Reuse)**: Audited `src/vip_fvs/` — confirmed `preview_cache.py`, `preview_catalog.py`, `discovery_service.resolve_candidate_cached_preview`, and `bridge.cached_preview` already exist; only `mcp_server.py`, `cli.py`, and a unified typed evidence bundle are missing.
2. **Cycle 2 (Architecture Selection)**: Compared eager inline images (Alt A), on-demand bounded evidence bundle for existing AI clients (Alt B), and server-side VLM agent loop (Alt C). Selected Alt B to preserve Stage-C search parity, avoid a second generative model, and enforce O12 byte/frame caps.
3. **Cycle 3 (Evidence & Grounding Rigor)**: Bound every field in `vip07.visual-rag-evidence-bundle.v1` to the 5 canonical evidence classes (`MATCHED`, `MEASURED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) plus `NOT_OBSERVED`, adding explicit boolean `grounding_constraints` so clients cannot conflate retrieval scores with visual observation or window bounds with edit cuts.
4. **Cycle 4 (Failure & Security Modes)**: Closed symlink/traversal (`O_NOFOLLOW`), host-path leakage, missing-preview hallucination (`UNAVAILABLE` + abstention), and payload-size DoS (`max_candidates=4`, `max_frames=4`, `max_total_bytes=2 MiB`).
5. **Cycle 5 (Cross-Interface Parity)**: Aligned MCP (`TextContent` + `ImageContent`), Bridge (JSONL + base64), and CLI (JSON) on one shared `visual_rag_evidence.py` core.
6. **Cycle 6 (Verification Plan)**: Defined `NT3-S01..S03` and `NT3-N01..N04` runnable model-free against synthetic Stage-C-compatible fixtures before any real-archive or O07 expansion.
