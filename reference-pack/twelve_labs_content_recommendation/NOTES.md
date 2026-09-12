# Source identity

- Logical id: `twelve_labs_content_recommendation`.
- Observed local research checkout: `external/twelve_labs_content_recommendation`.
- Observed origin: `https://github.com/Centaurioun/Twelve-Labs-Content-Recommendation.git`.
- Capture date: 2026-09-11. The local checkout is detached, sparse, and `blob:none`.
- The checked README documents a different `Hrishikesh332/...-` clone URL. This documentation/origin discrepancy is recorded, not resolved as a claim about fork ancestry.
- No `LICENSE`, `COPYING`, or `NOTICE` file was observed at the analyzed revision; reuse permission is `NOT_OBSERVED`.

# Exact analyzed revision

- Observed remote default branch: `master`.
- Analyzed commit: `3747cf1e88f153a0a80ce534e9a37e13435ab85a`.
- The checkout was inspected statically at that detached SHA. No AWS, TwelveLabs, Qdrant, upload, collection recreation, or query was executed.

# Purpose

This Flask example implements video-level content recommendations using TwelveLabs Marengo embeddings, S3 object storage, and Qdrant similarity search.

# Why it matters to this project

It is useful evidence for a narrow ingestion → vector-store → query flow, explicit vector-shape compatibility checks, stable-looking point IDs, run logs, and result persistence. It also demonstrates why a video-level embedding is insufficient for the intended clip/segment retrieval problem.

# Relevant architecture

- `backend-api/ingest_videos.py` is a standalone ingestion path: enumerate files, upload to S3, create a provider embedding task, poll it, select an asset embedding, and upsert one Qdrant point.
- `backend-api/app.py` starts a Flask backend, initializes TwelveLabs/Qdrant/S3 clients, checks the collection vector size, and provides a text search endpoint.
- The observed collection uses `content_collection`, 512 dimensions, cosine distance, and the source's hard-coded `marengo3.0` model constant.
- Vector mismatch can optionally invoke destructive `recreate_collection` when an environment flag is enabled. That is a source behavior, not an approved migration pattern.

# Data flow

```text
sorted local video paths
  -> S3 object key / public-or-presigned source URL
  -> TwelveLabs Embed API v2 task (visual + audio + transcription)
  -> one fused asset-level embedding
  -> Qdrant upsert with path/S3-oriented payload
  -> POST /search text embedding
  -> Qdrant top-10 similarity results
```

The source explicitly requests `embedding_scope: ["asset"]`; it does not create or persist clip/window vectors.

# Relevant interfaces

- `backend-api/ingest_videos.py` is the command-line ingestion seam; it records a run log and end-of-run CSV.
- `GET /api/health` and `POST /search` are the observed Flask interfaces in `backend-api/app.py`.
- Search accepts JSON `{"query": "..."}`, prepends `Recommend: `, creates a text embedding, and calls Qdrant `query_points` with limit 10.
- The observed payload contains `video_id`, `video_url`, `s3_key`, `is_url`, `original_filename`, `source_path`, and `confidence`.
- Search supplies `start_time=0` and `end_time=30` when those fields are absent; since ingestion does not store them, these are placeholders rather than retrieved temporal evidence.

# Reuse hypothesis

Preliminary classification: **REIMPLEMENT CONCEPT**, **BENCHMARK ONLY**, and **DO NOT USE** for its provider/storage-specific implementation.

Useful concepts are explicit collection compatibility checks, path-keyed deterministic-looking upserts, per-file result rows, and failure isolation. A future architecture must replace asset-only vectors with provenance-bearing segments and must not carry forward any destructive collection reset by default.

# Key files

- `README.md` — stated recommendation/Qdrant scope and environment assumptions.
- `backend-api/ingest_videos.py` — S3 ingestion, provider task polling, asset selection, IDs, Qdrant upsert, logs, and results CSV.
- `backend-api/app.py` — client initialization, collection compatibility policy, text search, and response formatting.
- `backend-api/requirements.txt` — provider/storage dependency snapshot.

# What was intentionally omitted from the curated pack

The current selection manifest marks this reference `copy_source: false`. No raw implementation is committed. Intentionally omitted material includes the Flask/backend and frontend code, notebook, architecture images, cloud configuration, potential logs/CSV output, upload folders, media, dependency artifacts, and credentials. The exact paths above remain inspectable in `external/twelve_labs_content_recommendation` at the recorded SHA.

# Known limitations / outdated assumptions

- License/reuse permission is `NOT_OBSERVED`.
- The source is a cloud/provider-specific asset-level recommender, not a local-first or provider-neutral segment index.
- Asset scope plus missing timing payload means it cannot substantiate clip-level, temporal, sub-second, or frame-accurate retrieval. The `0`–`30` response values are source defaults, not measurements.
- IDs are deterministic from a relative path/S3 key, not media-content hash. Renaming/reparenting changes identity; no source checksum or revision is persisted in the point payload.
- Logs append, but the results CSV is per-run output and no read-before-upload/embed resume ledger is observed. Repeated input can target the same Qdrant point yet still upload/re-embed first.
- Qdrant collection recreation is destructive when its opt-in flag is set. S3 public/presigned delivery, wildcard CORS, and debug/demo server posture require separate security design.
- The source pins TwelveLabs `1.2.1` while many dependencies are unpinned; current compatibility was not tested.

# Open architecture questions

- What canonical video/segment/source-revision IDs and content hashes should replace path/S3-key identity?
- How should clip/window boundaries, PTS/timebase, model/prompt/version, evidence class, and source provenance be persisted alongside each vector?
- What safe migration, backup, and reindex policy replaces collection recreation?
- Which local, DeepSeek, Gemini, and optional TwelveLabs embeddings belong in a benchmark rather than a fixed production dependency?

# Verification state

- **VERIFIED:** local origin, remote default branch, pinned SHA, sparse source paths, and cited static source contracts.
- **PARTIALLY_VERIFIED:** the README's divergent clone URL is observed; upstream/fork relationship is not asserted from it.
- **NOT_OBSERVED:** live cloud behavior, collection contents, produced logs/CSV, embedding quality, result relevance, temporal accuracy, cost, and security under deployment.
- **NOT_APPROVED:** Qdrant schema, model selection, S3 topology, collection-reset behavior, or source-code reuse.
