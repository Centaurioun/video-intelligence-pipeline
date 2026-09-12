# Source identity

- **Logical ID:** `multi_modal_video_search`
- **Repository:** [twelvelabs-io/multi-modal-video-search](https://github.com/twelvelabs-io/multi-modal-video-search)
- **Source URL / local checkout:** `https://github.com/twelvelabs-io/multi-modal-video-search.git` / `external/multi_modal_video_search`
- **Relationship:** public upstream repository (`isFork: false`, no GitHub parent observed). A matching Centaurioun fork was **NOT_OBSERVED** in the visible namespace lookup on 2026-09-11.
- **Default branch:** `main`; GitHub-reported repository size: about 5.3 MB; observed sparse checkout: about 624 KB including Git metadata.
- **Capture date:** 2026-09-11. This is a shallow, sparse research checkout.

# Exact analyzed revision

- **Commit:** `9f6dc2edf20e11f40486b31b89aefe83778a633f`
- **Observed commit subject/date:** `feat(security): require API key on all /api/* endpoints` / 2026-07-17.
- **Sparse scope observed:** FastAPI/auth boundary; Bedrock, MongoDB, search, compare, and Lambda workers; selected deployment documentation.

# Purpose

An AWS-oriented multimodal video-search and comparison sample. It generates separate visual, audio, and transcription embeddings through Bedrock Marengo, persists them in separate MongoDB Atlas collections, fuses per-modality search results, and exposes search/compare APIs.

# Why it matters to this project

Its strongest evidence is the separation of modality vectors, timestamps, and fusion strategies. Those concepts directly inform a provider-neutral semantic-retrieval evaluation, while its cloud deployment topology must not become an unexamined architecture decision.

# Relevant architecture

`S3 -> Lambda -> Bedrock Marengo async embedding job -> segment parser -> MongoDB Atlas modality collections + fingerprints -> FastAPI search/compare -> UI`.

`BedrockMarengoClient` requests `visual`, `audio`, and `transcription` embeddings with fixed or dynamic segmentation. Its parser discards asset-scope entries, groups clip-scope embeddings by `(startSec, endSec)`, and returns timestamped segment records. `MongoDBEmbeddingClient` persists one document per modality per segment; `VideoSearchClient` applies reciprocal-rank fusion, weighted-score fusion, or anchor-based dynamic routing. A comparison client adds segment/fingerprint similarity and optional VMAF-oriented QC concepts.

# Data flow

1. An S3 event or `{bucket, s3_key}` request invokes the ingestion worker.
2. The worker requests a Bedrock embedding job and obtains clip-level visual/audio/transcription vectors.
3. Segment records carry a video ID, S3 URI, numeric start/end seconds, and modality vectors into separate vector collections.
4. A query is embedded once or decomposed into visual/audio/transcription subqueries using a Bedrock LLM; three searches run independently.
5. RRF, weighted-score, or dynamic-weight fusion ranks timestamped candidates; compare endpoints operate on fingerprints and segment embeddings.

The timestamps are semantic segment boundaries in seconds. They are not proof of frame-accurate cut points.

# Relevant interfaces

- `src/lambda_function.py`: S3-trigger or direct-event ingestion contract, segmentation options, storage backend selection, and status output.
- `src/bedrock_client.py`: provider adapter, multimodal query embedding, asynchronous embedding retrieval, and query decomposition.
- `src/mongodb_client.py`: separate `visual_embeddings`, `audio_embeddings`, `transcription_embeddings`, and `video_fingerprints` records with segment time fields.
- `src/search_client.py`: `search()` and `search_dynamic()` plus RRF/weighted fusion.
- `app.py` / README: search and comparison API boundary, including pairwise and multi-diff endpoints.

# Reuse hypothesis

**PRELIMINARY CLASSIFICATION: REIMPLEMENT CONCEPT / ADAPT / BENCHMARK ONLY.**

Retain the idea of separate modality records, explainable fusion, and comparison evaluation. Reimplement those concepts behind the later canonical data model; do not adopt AWS, Bedrock, MongoDB Atlas, S3, App Runner, or Marengo as implied final dependencies. Treat the comparison behavior as a benchmark/research reference, not a replacement for Video Duplicate Finder provenance.

# Key files

`reference-pack/selection-manifest.json` maps ten high-value external files:

- `README.md` — topology, documented schema, fusion rationale, and deployment assumptions.
- `app.py`, `auth.py` — FastAPI and authentication boundary.
- `src/bedrock_client.py` — provider-specific embedding/decomposition adapter.
- `src/mongodb_client.py` — modality-separated persistence and timestamps.
- `src/search_client.py` — RRF, weighted, and dynamic fusion.
- `src/compare_client.py` — video comparison and fingerprint concepts.
- `src/lambda_function.py`, `lambda/subclip/lambda_function.py` — ingestion/FFmpeg worker boundaries.
- `scripts/deploy.sh` — environment-specific topology only.

# What was intentionally omitted from the curated pack

- **All raw third-party source snapshots are intentionally excluded** (`copy_source: false`); the external sparse checkout and selection manifest remain the provenance path.
- AWS infrastructure, credentials, deployment execution, S3 media/proxies, MongoDB data, generated QC reports, dependencies, and full Git history.
- The sample UI, Docker/App Runner configuration, and any large/generated assets not required to understand the concepts.

# Known limitations / outdated assumptions

- This is tightly coupled to AWS S3, Bedrock Marengo, MongoDB Atlas, and CloudFront/App Runner deployment; provider/model availability is not frozen.
- The static worker contains source-object mutation behavior: when an S3 key includes spaces it copies to a renamed key and deletes the original; other input/proxy handling also deletes objects. **That behavior is incompatible with this project's preserve-source-media and non-destructive rules and must not be reused.**
- Three vector stores/searches increase storage and operational complexity; any benefit needs a local benchmark against simpler designs.
- README performance/recall claims and VMAF behavior were not rerun here and are **NOT_OBSERVED**.
- Numeric segment seconds do not establish PTS/frame accuracy; source mapping and deterministic refinement remain separate requirements.

# Open architecture questions

1. Do separate modality vectors materially improve this archive's retrieval enough to justify their storage/query cost?
2. Which fusion method and calibration can be evaluated reproducibly without embedding-provider lock-in?
3. What canonical segment/provenance fields are needed beyond this sample's `s3_uri`, ID, and seconds?
4. How should semantic comparison, VDF-derived provenance, and deterministic frame refinement remain distinct?
5. What non-destructive local ingest/proxy policy replaces the sample's object-renaming/deletion behavior?

# Verification state

| Item | State | Evidence |
|---|---|---|
| Source identity and public upstream metadata | VERIFIED | GitHub metadata and origin remote were inspected. |
| Default branch and pinned analyzed SHA | VERIFIED | `main` and `9f6dc2ed...a633f` were read from the sparse checkout. |
| Static architecture/data-flow claims | VERIFIED | Selected README and implementation files were inspected. |
| Matching Centaurioun fork | NOT_OBSERVED | Visible-namespace lookup returned no matching reference name on capture date. |
| Raw source is absent from committed reference pack | VERIFIED | Intentional `copy_source: false` policy; scoped `build-reference-pack.py --check` emitted `MAPPED` for all ten selected external paths. |
| Runtime/deployment/benchmark claims | NOT_OBSERVED | No AWS, MongoDB, media, or provider execution occurred. |
