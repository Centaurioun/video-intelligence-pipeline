# Source identity

- Logical ID: creator_discovery.
- Source used: the public upstream repository mrnkim/creator-discovery, not a user fork.
- Source URL: https://github.com/mrnkim/creator-discovery
- Local research checkout: external/creator_discovery.
- Current exact-name fork check: NOT_OBSERVED. Authenticated GitHub GraphQL/REST lookup for Centaurioun/creator-discovery did not resolve, and the observed upstream fork list had no Centaurioun owner. This does not exclude private, inaccessible, renamed, or historical forks.
- Relationship: GitHub metadata identifies the selected source as public and non-fork. The upstream source is used read-only for Phase-0 evidence.
- Capture date: 2026-09-11.

# Exact analyzed revision

- Default branch: main (VERIFIED from upstream metadata, local tracking configuration, and remote SHA comparison).
- Analyzed commit: 80a61f8e49b46a83229155363eb330b55a0aad3f.
- Observed commit date: 2025-12-24.
- Local checkout state: clean detached sparse, shallow partial clone with blob:none. Its selected paths are README.md, package.json, src/app/api/, src/types/brandMentions.ts, and src/utils/heatmap.ts.
- GitHub-reported repository disk usage: 963 KB. The local sparse checkout was approximately 304 KiB and is not a full-repository-size measurement.
- Curated capture: 12 selected source files, approximately 65,135 source bytes at capture, under reference-pack/creator_discovery/source/. Original paths and the pinned revision are preserved through the source pack and selection manifest.

# Purpose

Creator Discovery is a Next.js media-intelligence demonstration with creator-to-brand matching, scoped text/image video search, and brand/product event extraction plus heatmaps.

# Why it matters to this project

It provides useful evidence for clip-vector metadata, normalized provider result handling, cross-index search, bounded retry, and heatmap/filter UX. Its advertising product logic and Twelve Labs/Pinecone implementation are not proposed as a future core dependency.

# Relevant architecture

- Next.js 15 App Router with TypeScript, React Query, Tailwind, Twelve Labs APIs, and Pinecone.
- The vector store receives provider video-embedding segments, preserves start/end offsets and scope in Pinecone metadata, and uploads in batches of 100.
- Text-to-video creates a provider text embedding using the source-pinned Marengo-retrieval-2.7 name, then queries Pinecone with clip scope and returns the highest match per video.
- Video-to-video reads stored clip vectors, searches matching clips, and again collapses results to the best match per video.
- Text/image search calls one or two provider indices, normalizes result fields, merges by score, and has limited retry for HTTP 500 failures.
- Brand-mention analysis asks the provider for structured events, then writes cacheable result data back to provider user metadata. The heatmap turns those events into bucketed UI summaries.

# Data flow

Provider video/index and embedding data -> vectors/store -> title-derived Pinecone segment IDs and metadata -> text/video vector retrieval or provider semantic search -> normalized candidate results -> brand/event metadata and heatmap UI.

For brand events: provider video metadata -> events lookup -> cached user metadata when present, otherwise provider analyze request -> raw event fields persisted back to user metadata -> percentage-bucket heatmap.

# Relevant interfaces

- src/app/api/vectors/store/route.ts: provider segment vector to Pinecone metadata/upsert contract.
- src/app/api/vectors/check-status/route.ts: processed-state check based on provider video ID.
- src/app/api/embeddingSearch/textToVideo/route.ts and videoToVideo/route.ts: vector candidate retrieval.
- src/app/api/search/text/route.ts and image/route.ts: scoped provider search and result normalization.
- src/app/api/brand-mentions/analyze/route.ts and events/route.ts: structured event analysis/cache workflow.
- src/types/brandMentions.ts and src/utils/heatmap.ts: event/time-bucket contracts.

# Reuse hypothesis

Preliminary only:

- ADAPT: an explicitly provider-neutral interface for normalized semantic candidate results, provenance-bearing cache invalidation, and bounded retry.
- REIMPLEMENT CONCEPT: clip-vector metadata, search/filter UX, and heatmap presentation.
- DO NOT USE: advertising/brand-specific taxonomy, direct provider/Pinecone coupling, title-derived IDs, or raw model-derived timing as editing evidence.

No code-reuse recommendation is made. No LICENSE, COPYING, or NOTICE was observed at the pinned revision, so code-reuse permission is NOT_OBSERVED.

# Key files

Curation intent: retain only the routes and type transforms that expose vector, search, structured-event, and timeline-UI contracts.

| Original source path | Why retained |
| --- | --- |
| README.md | Product scope and configuration assumptions. |
| package.json | Runtime/dependency snapshot. |
| src/app/api/vectors/store/route.ts | Segment metadata, IDs, and batched upsert evidence. |
| src/app/api/vectors/check-status/route.ts | Existing-work/skip pattern. |
| src/app/api/embeddingSearch/textToVideo/route.ts | Text embedding to clip-vector retrieval. |
| src/app/api/embeddingSearch/videoToVideo/route.ts | Video-to-video candidate retrieval. |
| src/app/api/search/text/route.ts | Scoped multimodal provider search, retry, and merge. |
| src/app/api/search/image/route.ts | Image search/result normalization. |
| src/app/api/brand-mentions/analyze/route.ts | Structured event-analysis and metadata-cache pattern. |
| src/app/api/brand-mentions/events/route.ts | Cached-event orchestration. |
| src/types/brandMentions.ts | Event/time data contract. |
| src/utils/heatmap.ts | Event-to-heatmap transformation and precision tradeoff. |

# What was intentionally omitted from the curated pack

- Full pages, components, admin interfaces, and demonstration assets.
- Unselected provider routes, proxy implementation, configuration files, lockfile, generated dependencies, and Git history.
- Advertising-specific product UI that does not clarify the architecture questions above.

These can be consulted from external/creator_discovery only for a concrete audit question.

# Known limitations / outdated assumptions

- The source is tightly coupled to Twelve Labs, two configured indices, Pinecone, API v1.3-style configuration, and Marengo-retrieval-2.7. Live compatibility and model behavior are NOT_OBSERVED.
- Vector IDs are a sanitized title plus segment ordinal. They omit content hash, source revision, and provider/index namespace, so same-title collision/overwrite and re-ingestion ambiguity are possible.
- Provider segment offsets are stored as numeric start/end values without source PTS/FPS/timebase, precision, evidence-frame, model-revision, or vector-created-at provenance. They are semantic/provider-derived candidates, not frame-accurate cuts.
- The analysis prompt calls its timeline both 0-100 percentages and start/end seconds, and the handler stores the raw numbers without conversion. Event timing units are therefore ambiguous.
- The heatmap uses video duration or the largest event end, maps events into percentage buckets, and assigns each event to a best-overlap bucket. It is a visual intensity summary, not an exposure-accurate timeline.
- Event cache lookup lacks observed source-media revision, model, prompt, and freshness invalidation checks; stale inferences can be returned.
- No local dedupe/canonical provenance integration, tenant boundary, authorization, rate limit, relevance evaluation, calibration, or frame-refinement workflow was observed.
- No declared license was observed at the pinned revision.

# Open architecture questions

- What canonical source hash, duplicate provenance, segment/window ID, and model/prompt revision fields are required?
- How should provider semantic seconds, percentages, and visualization buckets be normalized and labeled?
- How should deterministic PTS/frame refinement be separated from semantic event intervals?
- Which retry, idempotency, cache freshness, and audit rules belong in a provider-neutral ingestion boundary?
- How should relevance, diversity, and editorial usefulness be benchmarked instead of inferred from Pinecone score?
- What tenancy, authentication, and API-limit controls are needed?
- Is any source-code reuse permitted after an explicit license review?

# Verification state

| Item | State | Evidence |
| --- | --- | --- |
| Upstream identity, visibility, non-fork status, default branch, and current SHA match | VERIFIED | Authenticated GitHub metadata/API plus local Git/remote comparison. |
| Exact analyzed SHA and clean sparse checkout | VERIFIED | Local revision, status, sparse configuration, and tracked main ref inspection. |
| Exact-name Centaurioun fork | NOT_OBSERVED | Authenticated GraphQL/REST and visible fork-list check; scope is current accessible state only. |
| Curated source selection | VERIFIED | Current source directory and selection manifest inspection. |
| Timestamp unit ambiguity | VERIFIED | Static prompt/handler inspection. |
| Runtime behavior, current provider compatibility, and retrieval quality | NOT_OBSERVED | No credentials/index/runtime execution. |
| License permission for code reuse | NOT_OBSERVED | No license file/metadata observed at the pinned revision. |
