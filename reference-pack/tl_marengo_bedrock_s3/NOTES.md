# Source identity

- **Logical ID:** `tl_marengo_bedrock_s3`
- **Repository:** [twelvelabs-io/tl-marengo-bedrock-s3](https://github.com/twelvelabs-io/tl-marengo-bedrock-s3)
- **Source URL / local checkout:** `https://github.com/twelvelabs-io/tl-marengo-bedrock-s3.git` / `external/tl_marengo_bedrock_s3`
- **Relationship:** public upstream repository (`isFork: false`, no GitHub parent observed). A matching Centaurioun fork was **NOT_OBSERVED** in the visible namespace lookup on 2026-09-11.
- **Default branch:** `main`; GitHub-reported repository size: about 15.1 MB; observed sparse checkout: about 5.5 MB including Git metadata.
- **Capture date:** 2026-09-11. The sparse checkout contains the README and one demonstration notebook only.

# Exact analyzed revision

- **Commit:** `b30fdf7cdc19e24f1b7f2fc5f03951c570c4f23c`
- **Observed commit subject/date:** `Initial commit` / 2025-08-22.
- **Sparse scope observed:** `README.md` and `marengo_s3vectors.ipynb` structure/function names; the notebook was not executed.

# Purpose

A managed-cloud demonstration of invoking TwelveLabs Marengo through Amazon Bedrock, storing vectors in Amazon S3 Vector Store, and running cross-modal similarity search over text, video, image, and audio embeddings.

# Why it matters to this project

It is useful as an optional managed-embedding/storage topology and for its explicit distinction between small local Base64 inputs and S3-URI media inputs. It is not evidence that AWS, Bedrock, S3 Vectors, or Marengo is a settled architecture choice.

# Relevant architecture

`local media or S3 URI -> Bedrock async Marengo invocation -> S3 output -> S3 Vector Store -> cosine/vector query`.

The notebook defines functions for text/video/audio/image embedding, each with local/Base64 or S3-URI variants, then stores vectors and queries a managed S3 vector index. README documentation describes 1024-dimensional embeddings and a cosine-similarity query path.

# Data flow

1. Small local media is Base64-encoded, or media is uploaded/referenced by an S3 URI.
2. An asynchronous Bedrock invocation requests a Marengo embedding.
3. Output is read from S3 and stored in an S3 Vector Store.
4. A text or embedding query is submitted to the vector store and returns cross-modal candidates.

The README's claim that the two input methods yield identical embeddings is documentation only; it was not rerun and is **NOT_OBSERVED** for this workspace.

# Relevant interfaces

- `marengo_s3vectors.ipynb`: `generate_*_embedding`, `generate_*_embedding_from_s3`, `store_embeddings`, and `search_similar` demonstration functions.
- README: Bedrock model ID/configuration, S3/S3 Vector Store prerequisites, IAM permissions, and cleanup interface.
- Managed API boundary: Bedrock asynchronous invocation plus S3 Vector Store put/query operations.

# Reuse hypothesis

**PRELIMINARY CLASSIFICATION: OPTIONAL / REIMPLEMENT CONCEPT / BENCHMARK ONLY.**

Keep this as an optional managed-service comparison point. If a managed backend is later justified, reimplement a provider-neutral adapter and provenance model rather than importing notebook code. Use it only for a benchmark/fallback decision after local-first alternatives are evaluated.

# Key files

- `README.md` — selected as a compact architecture/dependency orientation record.
- `external/tl_marengo_bedrock_s3/marengo_s3vectors.ipynb` — inspected externally for notebook topology and function names; it remains outside the committed corpus.

# What was intentionally omitted from the curated pack

- **All raw source snapshots, including the notebook, are intentionally excluded** (`copy_source: false`). The selection manifest and this note preserve the review path without copying executable third-party notebook content.
- AWS credentials/profiles, account/bucket identifiers, media, notebook outputs, vector-store data, generated embeddings, dependencies, and full history.
- No provider calls, uploads, indexes, or cleanup commands were run.

# Known limitations / outdated assumptions

- The design is AWS/Bedrock/S3 Vector Store and Marengo-specific; model availability, regions, APIs, prices, and service limits can drift.
- It is a notebook demonstration, not a validated ingestion/retry/provenance service.
- The documented cleanup routine deletes vector indexes/buckets and S3 output objects; it must never be automated against this project's source archive.
- No canonical duplicate/provenance graph, clip-level semantic segmentation policy, transcript handling, or frame/PTS refinement contract is supplied.
- The Base64/S3 equivalence and performance claims are **NOT_OBSERVED** because the notebook was not executed.

# Open architecture questions

1. Does a managed vector store provide enough measurable benefit over a local vector store to warrant cost and lock-in?
2. What provider-neutral data model can preserve source identity, semantic-window evidence, and embedding provenance across local and managed backends?
3. How should all temporary media/output cleanup remain explicitly scoped and non-destructive?
4. Which managed-service capabilities deserve comparison in the PoC rather than early implementation?

# Verification state

| Item | State | Evidence |
|---|---|---|
| Source identity and public upstream metadata | VERIFIED | GitHub metadata and origin remote were inspected. |
| Default branch and pinned analyzed SHA | VERIFIED | `main` and `b30fdf7c...4f23c` were read from the sparse checkout. |
| Notebook topology/function names | VERIFIED | Notebook headings and selected function identifiers were inspected without execution. |
| Matching Centaurioun fork | NOT_OBSERVED | Visible-namespace lookup returned no matching reference name on capture date. |
| Raw source is absent from committed reference pack | VERIFIED | Intentional `copy_source: false` policy; scoped `build-reference-pack.py --check` emitted `MAPPED` for its selected external path. |
| Provider calls, equivalence, cost, and retrieval performance | NOT_OBSERVED | No AWS account, media, credentials, or notebook execution was used. |
