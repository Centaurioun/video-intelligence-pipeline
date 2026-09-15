# Persistent Local Semantic Index v1 — Design

**Status:** OWNER-APPROVED DESIGN, pending written-spec review before implementation planning  
**Date:** 2026-09-15  
**Planning branch:** `planning/persistent-local-semantic-index-v1`  
**Authority base:** `main@8ae593303a3a77c6273c9bfd144c5f6a8407743b`  
**Experimental evidence:** `docs/experiments/2026-09-15-single-video-semantic-retrieval-spike-findings.md`  
**Preserved spike:** `experiment/single-video-semantic-spike-v1@0c14fce1fa979d466292fbd5cfd1e876bfacee92`

## 1. Decision

Build the next vertical slice as a **local persistent semantic index** that separates expensive one-time media indexing from cheap repeated natural-language search.

The approved hybrid is:

- an append-only, contiguous row-major `float32` embedding matrix stored as an ordinary local file and memory-mapped for search;
- SQLite for source/sample provenance, active/superseded state, restartability, row ranges, and lifecycle metadata;
- one small retained thumbnail per indexed sample for visual inspection without reopening source media;
- a generation manifest that pins the exact semantic embedding space and sampling policy;
- exact brute-force cosine search first; no ANN/vector database until measured query latency justifies it.

This capability remains a **repository-level experimental vertical slice**. It does not alter Gate maturity, does not become Gate-0 authority merely by existing, and does not weaken the project rule that semantic retrieval timestamps are candidate evidence rather than exact edit boundaries.

## 2. Goal and user-visible workflow

### 2.1 Index once

```text
local video file or directory
  -> immutable source identity (SHA-256)
  -> cheap stream metadata probe
  -> one-pass source-native PTS sampling
  -> retained thumbnail for each sample
  -> local SigLIP/MPS image embedding
  -> append vectors + provenance to persistent index
```

### 2.2 Query repeatedly

```text
natural-language text
  -> validate index semantic-space identity
  -> local SigLIP text embedding with padding="max_length"
  -> exact cosine search over persisted image embeddings
  -> ranked source + measured PTS/timebase + timestamp + thumbnail
```

An ordinary query MUST NOT decode source video and MUST NOT image-re-embed indexed media.

The v1 query CLI SHOULD accept one or more text queries in one process so model cold-load can be amortized without introducing a daemon or server.

## 3. Evidence motivating the design

The preserved real-video spike established, on one 265.333 s HEVC source, that:

- corrected local SigLIP retrieval produced `5 STRONG + 2 USEFUL + 0 MISS` on seven pre-declared queries;
- the original 7/7 MISS failure was caused by missing `padding="max_length"` on SigLIP text preprocessing, not by the image encoder or cosine search;
- Apple MPS preserved semantic ranking and accelerated image embedding versus CPU serial;
- full per-frame `ffprobe -show_frames` enumeration was unnecessary and dominated runtime;
- a one-pass sampler could bind extracted pixels to measured decoder-emitted PTS/timebase while removing that bottleneck;
- the optimized diagnostic run reached real-time factor `0.169` on that source;
- software HEVC decode, not embedding, became the dominant measured cost.

These are diagnostic findings from one real source, not archive-scale production guarantees. The design therefore focuses first on eliminating repeated decode/re-embedding across queries rather than adding more compute infrastructure.

## 4. Scope

### 4.1 In scope

- index one video or recursively enumerate a user-authorized local directory;
- source SHA-256 identity and unchanged-source skip;
- exact duplicate-byte reuse by digest when already indexed in the same generation;
- one-pass coarse visual sampling at a generation-wide default interval of **4.5 seconds**;
- source-native measured PTS/timebase per sample;
- local SigLIP image embedding on the validated local runtime/device path;
- append-only persistent vector storage;
- SQLite metadata/lifecycle store;
- one retained small JPEG thumbnail per indexed sample;
- restart after interruption without invalidating previously COMPLETE sources;
- exact brute-force cosine top-K search;
- one or more text queries per query invocation;
- fail-closed semantic-space compatibility checks;
- source change detection and supersession;
- local-only operation.

### 4.2 Explicitly out of scope

- Gate promotion or Gate-0 contract mutation;
- exact edit-boundary generation;
- semantic timestamps treated as edit boundaries;
- provider/cloud inference or storage;
- network egress during indexing/query;
- CUDA/NVIDIA provisioning;
- VideoToolbox optimization;
- audio/ASR/music analysis;
- generative video narration/captioning;
- object tracking;
- ANN/FAISS/Qdrant/Milvus/pgvector/Elasticsearch/Redis;
- server, daemon, scheduler, queue, HTTP API, or UI;
- distributed/concurrent writers;
- automatic model upgrade;
- cross-generation vector mixing;
- automatic migration of old generations;
- archive-scale production claims.

## 5. Storage layout

The index root is always explicitly supplied by the user/operator. v1 MUST NOT silently write into the source-media tree or repository.

A generation has this logical layout:

```text
<index-root>/
  generations/
    <generation-id>/
      manifest.json
      index.sqlite
      vectors.f32
      thumbs/
        <row-id>.jpg
      staging/
```

### 5.1 `vectors.f32`

`vectors.f32` is an append-only raw row-major `float32` matrix with fixed embedding dimension for the generation. A raw fixed-width matrix is chosen instead of a mutable `.npy` header because append and crash-tail truncation are simpler and auditable.

For SigLIP base in the current experiment:

- row width: 768 values;
- bytes per row: `768 * 4 = 3072`;
- vectors are L2-normalized before persistence;
- row identity is the zero-based physical row number.

The committed logical row count is stored in SQLite and the manifest. Query code memory-maps exactly the committed byte prefix; uncommitted/torn tail bytes are never searched.

### 5.2 SQLite responsibilities

SQLite stores lifecycle/provenance, not the dense vector payload. It records:

- generation identity;
- source objects and source locations;
- source indexing state;
- sample rows and temporal provenance;
- active/superseded status;
- committed vector byte length / committed row count;
- row ranges for each source object;
- model/preprocessing/sampling identity references.

SQLite must use transactions for state promotion. The design assumes a single writer in v1; a second writer fails closed rather than coordinating concurrent append.

### 5.3 Thumbnails

Each indexed sample retains one small JPEG thumbnail, target longest side 160 px and approximately quality 70. Thumbnails are a regenerable inspection cache, not temporal evidence.

At the design-time scale of ~320,000 samples, rough thumbnail storage is expected to be on the order of 2–3 GB, depending on content. Missing thumbnails do not invalidate vector/PTS evidence, but query results must clearly report a missing thumbnail rather than silently decoding source media.

## 6. Generation identity and semantic-space compatibility

A generation is immutable with respect to semantic embedding space. `manifest.json` pins at minimum:

- schema version;
- generation ID;
- model identity;
- frozen model revision;
- weights SHA-256;
- processor/tokenizer identity digest;
- image preprocessing identity digest;
- text preprocessing contract, including `padding="max_length"`;
- embedding dimension;
- numeric dtype;
- vector normalization contract;
- sampling policy ID;
- sampling policy version;
- sampling interval (`4.5 s` in v1);
- selected-stream policy;
- created-at timestamp;
- committed row count.

The implementation derives a deterministic `space_id` from the semantic-space fields. At query load, the live query-side model/processor/preprocessing identity MUST match the generation `space_id` exactly. Any mismatch fails closed and names the mismatched field.

A new model, weights digest, processor/preprocessing contract, dimension, dtype, or normalization contract requires a **new generation**. v1 never blends vectors from different generations.

Sampling-policy changes also create a new generation in v1. Per-source sampling intervals are intentionally excluded.

## 7. Source identity, duplicates, and change detection

### 7.1 Identity

Source byte identity is SHA-256. Path is location metadata, not identity.

The database distinguishes:

- a **source object**: immutable bytes identified by SHA-256;
- a **source location**: a local path currently referring to those bytes.

### 7.2 Unchanged source

If a path resolves to bytes whose digest already has a COMPLETE source object in the current generation, indexing skips image decode/embedding and records or refreshes the path association.

### 7.3 Exact duplicate bytes

If two authorized files have the same SHA-256, the second location reuses the existing row range. No second image embedding pass is performed.

### 7.4 Changed source

If a previously known path now has a different digest, the old source object remains historical; the path association moves to the new digest after the new object is indexed successfully. Old vectors are marked inactive/superseded for ordinary search but are never overwritten in place.

## 8. Indexing protocol and restartability

v1 uses one writer and per-source staging.

For each not-yet-COMPLETE source:

1. compute/confirm source SHA-256 read-only;
2. probe stream-level metadata without full-frame enumeration;
3. run the one-pass sampler, producing sampled pixels plus measured PTS/timebase;
4. generate thumbnails into a source-specific staging directory;
5. compute local image embeddings and L2-normalize them;
6. write the source's vectors to a temporary fixed-width vector segment and fsync it;
7. under the single-writer lock, reconcile the committed vector-file length from SQLite;
8. truncate any uncommitted tail from a previous interrupted append;
9. append the staged vector bytes to `vectors.f32` and fsync;
10. in one SQLite transaction, insert sample provenance, record row range, update committed byte length/row count, and promote the source to COMPLETE;
11. publish/move thumbnails into their final row-addressed paths; orphan or missing thumbnails remain a cache issue, not a vector/temporal-evidence issue;
12. remove source staging material.

Crash semantics:

- COMPLETE sources remain valid;
- an IN_PROGRESS source is redone;
- vector bytes beyond SQLite's committed byte length are uncommitted tail and are truncated before the next append;
- no source media is modified;
- no partially indexed source is searchable.

The indexer never rewrites or compacts historical vector rows in v1. Superseded rows remain physically present but inactive.

## 9. SQLite logical schema

Exact SQL syntax belongs in the implementation plan, but the design requires these logical entities.

### 9.1 `generation_state`

Stores:

- generation ID;
- schema version;
- `space_id`;
- sampling policy identity;
- committed row count;
- committed vector byte length;
- writer-state metadata.

### 9.2 `source_objects`

Stores at minimum:

- source SHA-256;
- source revision identity if used by the caller;
- size bytes;
- stream index;
- codec;
- width/height;
- source-native timebase numerator/denominator;
- duration metadata;
- indexing state (`IN_PROGRESS`, `COMPLETE`, `FAILED`, `SUPERSEDED` as applicable);
- row start/end;
- indexed-at timestamp;
- active flag.

### 9.3 `source_locations`

Stores:

- path;
- source SHA-256;
- last observed size/mtime as discovery hints only;
- last observed timestamp.

Size/mtime may accelerate discovery but MUST NOT substitute for digest identity when deciding that bytes are unchanged.

### 9.4 `samples`

Stores one record per persisted vector row:

- row ID;
- source SHA-256;
- selected stream index;
- measured integer PTS;
- timebase numerator/denominator;
- derived `pts_time`;
- human-readable timestamp;
- thumbnail relative path;
- active flag.

Embedding dimension/dtype/model identity are generation-level invariants rather than repeated per row.

## 10. Temporal evidence discipline

The one-pass sampler must preserve the invariant already proven in the spike:

```text
persisted sample pixels
<-> same decoded frame
<-> measured decoder/source-native PTS
<-> recorded timebase
```

Exact source frame location must never be inferred as `seconds * nominal_fps`, including for VFR inputs.

The persistent index stores candidate-retrieval temporal evidence only. A search hit may suggest where useful content exists, but any later editing/refinement workflow must reopen the source and deterministically refine around the candidate using source-native temporal evidence.

## 11. Query protocol

An ordinary query invocation performs:

1. open `manifest.json` and SQLite read-only;
2. validate file lengths/counts and generation identity;
3. load the frozen local SigLIP model/processor;
4. compute the live query-side `space_id` and fail closed on mismatch;
5. embed each supplied text query exactly once with `padding="max_length"`;
6. L2-normalize query vectors;
7. memory-map the committed `vectors.f32` prefix;
8. perform exact matrix-vector cosine scoring;
9. mask inactive/superseded rows to `-inf`;
10. select deterministic top-K rows;
11. join row IDs to source/PTS metadata and thumbnail paths;
12. return ranked results.

Query-time behavior MUST NOT:

- decode source video;
- image-re-embed indexed frames;
- mutate index state;
- consult provider/cloud services;
- mix generations.

Tie ordering must be deterministic. The implementation plan should reuse an existing project ordering convention where practical rather than inventing an unrelated one.

## 12. Scale and search strategy

At 400 hours and one sample every 4.5 seconds:

- sample count ≈ `400 * 3600 / 4.5 = 320,000`;
- 768-dimensional float32 vectors require approximately `320,000 * 768 * 4 = 983,040,000` bytes (~937.5 MiB binary);
- one exact query is a ~320,000 x 768 matrix-vector operation.

The design therefore starts with exact brute-force cosine search over a memory-mapped contiguous matrix. ANN is explicitly deferred until measured query latency or memory behavior on the intended machine proves exact search insufficient.

This is a design-time scale estimate, not a benchmark claim.

## 13. Command surface

The minimal v1 surface is two experiment-level commands.

### 13.1 `index`

Conceptual form:

```text
index --input <video-or-directory> --index-root <path> [--device mps|cpu]
```

Responsibilities:

- discover only the explicitly authorized input;
- create or resume one compatible generation;
- skip unchanged/duplicate source objects;
- index new/changed source objects;
- report counts and failures without mutating source media.

### 13.2 `query`

Conceptual form:

```text
query --index-root <path> --query <text> [--query <text> ...] --top-k <N> [--device mps|cpu]
```

Responsibilities:

- validate index/model compatibility;
- embed text only;
- exact-search persisted vectors;
- return source digest/path, measured PTS/timebase, derived timestamp, score, and thumbnail path.

No service process is required in v1.

## 14. Error and integrity behavior

Fail closed on at least:

- missing/corrupt manifest;
- SQLite/schema incompatibility;
- semantic `space_id` mismatch;
- vector file shorter than committed byte length;
- committed byte length not divisible by row width;
- row IDs outside committed range;
- source sampling without attributable measured PTS;
- MPS explicitly requested but unavailable/unsupported;
- concurrent writer detected.

A vector file longer than SQLite's committed byte length is treated as an interrupted uncommitted tail. It may be truncated only by the controlled single-writer resume path after verifying SQLite state.

Per-source failures must not invalidate prior COMPLETE sources.

## 15. Testing strategy

Implementation must be TDD-driven and include at minimum:

- semantic-space mismatch fails closed;
- fixed-width append and memmap row identity;
- crash-tail recovery/truncation;
- source digest unchanged -> skip;
- duplicate bytes at another path -> reuse rows;
- changed bytes at same path -> new object/new rows, old rows inactive;
- interrupted source -> no partial searchable rows;
- CFR sample PTS attribution;
- VFR sample PTS attribution without nominal-FPS inference;
- query does not invoke FFmpeg/video decode;
- query does not image-re-embed;
- inactive rows cannot win search;
- exact cosine top-K deterministic ordering;
- missing thumbnail is reported without source decode;
- source SHA before/after indexing remains unchanged on real smoke media.

A later bounded real-media smoke may use the already authorized test video only with fresh owner authorization for that run. No protected/archive-wide execution is implied by this design.

## 16. Ownership and promotion boundary

v1 implementation stays under an experimental repository boundary, reusing existing Gate-0 adapters/utilities only where doing so does not alter their governing contracts.

The index is not automatically a Gate-0 artifact, Gate-2 persistence mechanism, or production service. Promotion into a governed Gate or shared contract requires a separate owner decision supported by measured evidence from this experiment.

This choice deliberately avoids importing storage/lifecycle concerns into Gate-0 authority before they have earned that complexity.

## 17. Rejected alternatives and reconsideration triggers

### 17.1 SQLite vector BLOBs

Rejected for the dense vector payload because row-by-row BLOB scanning loses the simple contiguous BLAS/memmap path and bloats the database/backup surface.

Reconsider only if measured matrix-file lifecycle becomes harder than the benefit warrants.

### 17.2 ANN / FAISS / vector database

Rejected for v1 because ~320k vectors are plausibly tractable with exact search and no measured latency problem exists yet.

Reconsider if measured exact-search latency, RAM/memory-map behavior, or scale growth becomes unacceptable.

### 17.3 Query-time thumbnails

Rejected because it would reintroduce video decode into ordinary search.

Reconsider only if retained thumbnail storage is measured to be materially problematic.

### 17.4 Per-source sampling policy

Rejected in v1 to keep one generation internally consistent and easy to reason about.

Reconsider if real retrieval evidence shows materially different source classes need different coarse densities.

### 17.5 Automatic generation migration

Rejected. A semantic-space change creates a separate generation. No lazy cross-generation mixing is allowed.

Reconsider only after at least two real semantic-space generations exist and migration cost is measured.

### 17.6 VideoToolbox/cloud/distributed indexing

Rejected from this design because current measured inference is not the primary bottleneck and local single-machine throughput is already diagnostic-useful.

Reconsider after persistent indexing is working and measured archive-scale throughput remains operationally insufficient.

## 18. Non-claims

This design does not establish:

- 400-hour indexing completion time;
- production reliability;
- archive-wide retrieval quality;
- query latency on a 320k-row real index;
- retained-thumbnail average size;
- multi-process safety;
- exact edit boundaries;
- provider/cloud suitability;
- Gate completion or promotion.

Those remain to be measured separately.

## 19. Owner-approved defaults for v1

The approved v1 interpretation is single-valued:

- ownership: repository-level experimental vertical slice;
- dense vector store: append-only raw contiguous float32 matrix (`vectors.f32`);
- lifecycle/provenance: SQLite;
- thumbnail policy: retain one small thumbnail per sample;
- sampling interval: generation-wide fixed 4.5 s;
- search: exact brute-force cosine first;
- vector database/ANN: not included;
- source identity: SHA-256;
- duplicate bytes: reuse existing row range;
- changed source: append new rows, supersede old rows, never overwrite historical rows;
- writer model: one writer, fail closed on concurrency;
- semantic-space change: new generation; no cross-generation mixing or automatic migration;
- query-time source decode: forbidden;
- query-time image re-embedding: forbidden;
- semantic timestamps: candidate evidence only, never exact edit boundaries.
