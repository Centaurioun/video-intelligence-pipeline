# Source identity

- Logical ID: brand_integration_assistant.
- Source used: the public upstream repository mrnkim/brand-integration-assistant-public, not a user fork.
- Source URL: https://github.com/mrnkim/brand-integration-assistant-public
- Local research checkout: external/brand_integration_assistant.
- Current exact-name fork check: NOT_OBSERVED. Centaurioun/brand-integration-assistant-public was not resolvable in the current authenticated GitHub context, and no public/visible Centaurioun owner appeared in the observed upstream fork inventory. This does not prove that a private, inaccessible, renamed, or historical fork cannot exist.
- Relationship: GitHub metadata identifies the selected source as public and non-fork. The upstream source is used read-only for Phase-0 evidence.
- Capture date: 2026-09-11.

# Exact analyzed revision

- Default branch: main (VERIFIED from upstream metadata and remote/main comparison).
- Analyzed commit: 88431c98c64f0ead7621a316a0faf7c0bedb6888.
- Observed commit date: 2026-01-14.
- Local checkout state: clean detached sparse, shallow partial clone with blob:none. The configured sparse paths are README.md, package.json, src/app/api/, src/scripts/, and src/types/. Local origin/HEAD symbolic-ref is NOT_OBSERVED, but local main/origin/main and remote upstream main resolve to the pinned SHA.
- Complete upstream commit tree observed: 74 blobs, approximately 987,971 logical bytes. GitHub-reported repository disk usage: 966 KB. The local sparse checkout is not a full-repository-size measurement.
- Curated capture: 11 selected source files, approximately 45,830 source bytes at capture, under reference-pack/brand_integration_assistant/source/. Original paths and pinned revision are recorded by the source pack and selection manifest.

# Purpose

Brand Integration Assistant is an advertising-focused context-matching prototype. It tags ad/video content, finds semantically similar content, and asks a video provider for suggested ad-break/chapter insertion points.

# Why it matters to this project

Its useful transferable evidence is the shape of segment-vector metadata, a two-signal candidate-retrieval pattern, batch ingestion/skip behavior, and a semantic insertion-proposal UX. Its advertising taxonomy, provider coupling, and operational/security decisions must not be adopted as the project architecture.

# Relevant architecture

- Next.js 15 application using Twelve Labs API calls and Pinecone.
- Provider video embeddings are stored as 1024-dimensional clip/segment vectors with start/end offsets, scope, provider video ID, provider index ID, and category metadata.
- Ingestion scripts page through provider videos, consult a processed-state endpoint, fetch embeddings serially, sleep 500 ms between items, and continue after individual failures.
- Text matching creates an embedding using the source-pinned Marengo-retrieval-2.7 name; video matching queries stored clip vectors.
- The observed UI-side context matcher combines text and clip-vector results and applies a hard-coded 2x boost to overlap candidates.
- Analyze returns a rigid marketing hashtag list. Chapter generation asks the provider for three semantically strategic ad-placement chapters.

# Data flow

Provider video/index metadata and embeddings -> vectors/store -> title-derived Pinecone segment IDs -> text and video similarity search -> UI candidate merge/rank -> optional provider analysis or semantic chapter/insertion proposal.

This is an advertising reference flow. It does not include verified local extraction, canonical-source provenance, edit approval, or deterministic frame refinement.

# Relevant interfaces

- src/app/api/vectors/store/route.ts: provider segment vector to Pinecone metadata/batch-upsert contract.
- src/app/api/vectors/check-status/route.ts: processed-state check by provider video ID.
- src/scripts/storeContentEmbeddings.js: provider pagination, skip, serial throttling, and per-item failure continuation.
- src/app/api/embeddingSearch/textToVideo/route.ts and videoToVideo/route.ts: text/vector candidate retrieval.
- src/app/api/search/route.ts: semantic clip-search normalization.
- src/app/api/analyze/route.ts: structured marketing enrichment request.
- src/app/api/generateChapters/route.tsx: provider chapter/insertion-point proposal.
- src/types/index.ts: video, segment, vector, and candidate type definitions.

# Reuse hypothesis

Preliminary only:

- REIMPLEMENT CONCEPT: provider-neutral segment metadata, multi-signal candidate retrieval, and semantic insertion-proposal UX.
- BENCHMARK ONLY: its heuristic candidate-ranking behavior.
- DO NOT USE: credential-returning route, destructive reset/deletion paths, advertising-specific taxonomy, title-derived ID scheme, source-era provider API/model assumptions, or hard-coded 2x ranking rule.

No code-reuse recommendation is made. GitHub reports no declared license for this source, so code-reuse permission is NOT_OBSERVED.

# Key files

Curation intent: retain narrowly scoped evidence for ingest/vector/search/insertion concepts and exclude credentials, destructive controls, and unrelated UI.

| Original source path | Why retained |
| --- | --- |
| README.md | Stated contextual matching and configuration assumptions. |
| package.json | Runtime/dependency snapshot. |
| src/app/api/vectors/store/route.ts | Segment metadata, ID, category, and upsert pattern. |
| src/app/api/vectors/check-status/route.ts | Processed-state/skip pattern. |
| src/scripts/storeContentEmbeddings.js | Pagination, throttling, skips, and failure continuation. |
| src/app/api/embeddingSearch/textToVideo/route.ts | Text-to-candidate vector matching. |
| src/app/api/embeddingSearch/videoToVideo/route.ts | Candidate content/video comparison. |
| src/app/api/search/route.ts | Semantic clip-search normalization. |
| src/app/api/analyze/route.ts | Structured enrichment request pattern. |
| src/app/api/generateChapters/route.tsx | Semantic chapter/insertion-point concept. |
| src/types/index.ts | Segment/vector/candidate type contract. |

# What was intentionally omitted from the curated pack

- Full UI, ad-library pages, media/assets, dependency lockfiles, generated dependencies, and Git history.
- Credential-returning get-token route and all raw secret-handling patterns.
- Destructive vector-reset/delete routes and reset scripts.
- Advertising-specific tags and domain logic that do not answer provider-neutral architecture questions.

These omissions are deliberate safety and context-control decisions, not evidence that the omitted routes are safe or complete.

# Known limitations / outdated assumptions

- The source is tightly coupled to Twelve Labs, Pinecone, two provider indexes, and source-era v1.3/model configuration. Current provider/API/model compatibility is NOT_OBSERVED.
- Vector IDs are sanitized title plus segment ordinal, without source index, provider video ID, content hash, or revision. Same-title assets and re-ingestion can collide or overwrite.
- Provider start_offset_sec/end_offset_sec values are stored without source FPS, PTS/timebase, timestamp precision, frame evidence, model/prompt revision, or canonical-source provenance. They must not be treated as frame-accurate cuts.
- Processed-state, reset, and delete filters operate largely on provider video ID; category determination differs between store and status paths. This is a scope/identity consistency risk.
- The 2x overlap boost is a hard-coded heuristic. No observed ranking calibration, relevance evaluation, diversity control, or explanation model supports it.
- Semantic chapters/insertion points are provider suggestions, not deterministic edit boundaries or render-QC evidence.
- A targeted source inspection found a GET route that returns the configured API token to callers, and no middleware/auth guard was observed in the complete 74-file tree. Do not reuse this credential-exposure pattern.
- Targeted inspection also found per-video Pinecone delete and full-vector-store reset behaviors. Do not reuse unguarded destructive controls.
- No tenant isolation, authorization, audit trail, deletion retention policy, local dedupe, frame-refinement flow, or license declaration was observed.

# Open architecture questions

- What provider-neutral source/hash, segment/window, index namespace, and revision IDs prevent collision and preserve provenance?
- How should semantic provider offsets be labeled, validated, and escalated to measured PTS/frame refinement?
- How should multi-signal candidate ranking be calibrated, benchmarked, diversity-aware, and editorially controllable?
- What authenticated/RBAC, audit, data-retention, and non-destructive reset/delete controls are required?
- How should semantic insertion proposals be separated from final render/edit decisions?
- What current provider interface should be benchmarked before any adapter commitment?
- Is any source-code reuse permitted after an explicit license review?

# Verification state

| Item | State | Evidence |
| --- | --- | --- |
| Upstream identity, visibility, non-fork status, default branch, and SHA match | VERIFIED | Authenticated GitHub metadata/API plus local/remote Git comparison. |
| Exact analyzed SHA and clean sparse checkout | VERIFIED | Local revision, status, remote, and sparse configuration inspection. |
| Exact-name Centaurioun fork | NOT_OBSERVED | Current authenticated exact-name and public/visible fork checks only. |
| Curated source selection | VERIFIED | Current source directory and selection manifest inspection. |
| Credential-returning and destructive-route patterns | VERIFIED | Targeted static inspection of source paths; no credential value is reproduced. |
| Runtime behavior, current API/model compatibility, ranking quality, and insertion accuracy | NOT_OBSERVED | No provider credentials/index/runtime execution. |
| Frame-accurate timestamp support | NOT_OBSERVED | Static source stores provider offsets only; no PTS/frame refinement path was observed. |
| License permission for code reuse | NOT_OBSERVED | GitHub metadata reported no license declaration. |
