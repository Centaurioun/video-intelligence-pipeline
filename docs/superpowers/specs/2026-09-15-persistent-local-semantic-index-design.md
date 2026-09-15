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
- one small retained thumbnail per indexed sample so results are visually inspectable without reopening source media;
- a generation manifest that pins the immutable semantic-space and sampling identities;
- exact brute-force cosine search first; no ANN/vector database until measured query latency justifies it.

This capability remains a **repository-level experimental vertical slice**. It does not alter Gate maturity, become Gate-0 authority merely by existing, or weaken the rule that semantic timestamps are candidate retrieval evidence rather than exact edit boundaries.

## 2. Goal and user workflow

### 2.1 Index once

```text
local video file or authorized directory
  -> immutable source identity (SHA-256)
  -> cheap stream metadata probe
  -> one-pass source-native PTS sampling
  -> retained thumbnail per sample
  -> local SigLIP/MPS image embedding
  -> append vectors + temporal/source provenance to persistent index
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

The v1 query command accepts one or more text queries in one process so model cold-load can be amortized without adding a daemon or server.

## 3. Evidence motivating the design

The preserved real-video spike established, on one 265.333 s HEVC source, that:

- corrected local SigLIP retrieval produced `5 STRONG + 2 USEFUL + 0 MISS` on seven pre-declared queries;
- the original 7/7 MISS failure came from missing `padding="max_length"` on SigLIP text preprocessing, not from the image encoder or cosine ranking;
- Apple MPS preserved semantic ranking and accelerated image embedding versus CPU serial;
- full per-frame `ffprobe -show_frames` enumeration was unnecessary and dominated runtime;
- a one-pass sampler could bind extracted pixels to measured decoder-emitted PTS/timebase while removing that bottleneck;
- the optimized diagnostic run reached real-time factor `0.169` on that source;
- software HEVC decode, not embedding, became the dominant measured cost.

These are diagnostic findings from one real source, not archive-scale production guarantees. The next value step is therefore to avoid repeated decode/re-embedding across queries rather than add more compute infrastructure.

## 4. Scope

### 4.1 In scope

- index one video or recursively enumerate an explicitly authorized local directory;
- source SHA-256 identity and unchanged-source skip;
- exact duplicate-byte reuse by digest within a generation;
- one-pass coarse visual sampling at a generation-wide interval of **4.5 seconds**;
- source-native measured PTS/timebase per sample;
- local SigLIP image embedding on the validated local runtime/device path;
- append-only persistent vector storage;
- SQLite metadata/lifecycle store;
- one retained small JPEG thumbnail per sample;
- restart after interruption without invalidating prior COMPLETE sources;
- exact brute-force cosine top-K search;
- one or more text queries per invocation;
- fail-closed semantic-space compatibility;
- source change detection and supersession;
- local-only operation.

### 4.2 Explicitly out of scope

- Gate promotion or Gate-0 contract mutation;
- exact edit-boundary generation;
- provider/cloud inference or storage;
- network egress during indexing/query;
- CUDA/NVIDIA provisioning;
- VideoToolbox optimization;
- audio/ASR/music analysis;
- generative video narration/captioning;
- object tracking;
- ANN/FAISS/Qdrant/Milvus/pgvector/Elasticsearch/Redis;
- server, daemon, scheduler, queue, HTTP API, or UI;
- distributed or concurrent writers;
- automatic model upgrade;
- cross-generation vector mixing;
- automatic generation migration;
- archive-scale production claims.

## 5. Storage layout

The index root is always explicitly supplied by the user/operator. v1 MUST NOT silently write into the source-media tree or repository.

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

`vectors.f32` is an append-only raw row-major `float32` matrix with fixed embedding dimension for the generation. A raw fixed-width file is preferred over a mutable `.npy` header because append and crash-tail truncation are simpler and auditable.

For the current SigLIP base space:

- row width: 768 values;
- bytes per row: `768 * 4 = 3072`;
- vectors are L2-normalized before persistence;
- row identity is the zero-based physical row number.

**SQLite is authoritative for mutable commit state.** It stores the committed row count and committed vector byte length. Query code memory-maps exactly that committed prefix. Bytes beyond the committed byte length are an interrupted/uncommitted tail and are never searchable.

`manifest.json` contains immutable generation identity plus informational creation/finalization counts; it is not the authority for crash recovery or the current append boundary.

### 5.2 SQLite responsibilities

SQLite stores lifecycle/provenance, not dense vectors. It records:

- generation identity reference;
- authoritative committed row count and vector byte length;
- source objects and path locations;
- indexing state;
- sample temporal provenance;
- active/superseded state;
- source row ranges;
- writer-state metadata.

SQLite transactions promote source state. v1 permits one writer only; a second writer fails closed rather than coordinating concurrent append.

### 5.3 Thumbnails

Each sample retains one small JPEG thumbnail, target longest side 160 px at approximately quality 70. Thumbnails are a regenerable inspection cache, not temporal evidence.

At ~320,000 samples, rough thumbnail storage is expected to be on the order of 2–3 GB depending on content. A missing thumbnail does not invalidate vector/PTS evidence, but query must report it as missing rather than silently decode source video.

## 6. Generation identity and semantic-space compatibility

A generation is immutable with respect to semantic embedding space and sampling policy. `manifest.json` pins at minimum:

- schema version;
- generation ID;
- model identity and frozen revision;
- weights SHA-256;
- processor/tokenizer identity digest;
- image-preprocessing identity digest;
- text-preprocessing contract including `padding="max_length"`;
- embedding dimension;
- numeric dtype;
- vector-normalization contract;
- sampling policy ID/version;
- sampling interval (`4.5 s` in v1);
- selected-stream policy;
- created-at timestamp.

The implementation derives a deterministic `space_id` from model/processor/preprocessing/dimension/dtype/normalization fields. At query load, the live query-side identity MUST match `space_id` exactly. Any mismatch fails closed and names the mismatched field.

A model, weights, processor/preprocessing, dimension, dtype, or normalization change requires a **new generation**. A sampling-policy change also creates a new generation in v1. Vectors from different generations are never blended.

## 7. Source identity, duplicate bytes, and change detection

Source byte identity is SHA-256. Path is location metadata, not identity.

The database distinguishes:

- **source object:** immutable bytes identified by SHA-256;
- **source location:** a local path observed to refer to those bytes.

If an observed digest already has a COMPLETE source object in the current generation, indexing reuses its row range and records/refreshes the path association; no second image-embedding pass is performed.

If a known path later has a different digest, that path association moves to the newly indexed source object only after the new object becomes COMPLETE. The old source object remains historical. Its rows become inactive for ordinary search only when no currently active source location in the index refers to that old digest. Exact duplicates at other paths therefore remain searchable without duplicate embeddings.

Size/mtime may be stored as discovery hints, but they MUST NOT replace SHA-256 as byte identity.

## 8. Indexing protocol and restartability

v1 uses one writer and per-source staging.

For each not-yet-COMPLETE source:

1. compute/confirm source SHA-256 read-only;
2. probe stream metadata without full-frame enumeration;
3. run the one-pass sampler, producing sample pixels plus measured PTS/timebase;
4. generate thumbnails in source-specific staging;
5. compute local image embeddings and L2-normalize;
6. write the source vectors to a temporary fixed-width segment and fsync;
7. under the single-writer lock, read SQLite's authoritative committed vector length;
8. truncate any vector bytes beyond that committed length;
9. append staged vector bytes to `vectors.f32` and fsync;
10. in one SQLite transaction, insert samples, record the half-open row range `[row_start,row_end)`, update authoritative committed byte length/row count, associate locations, and promote the source to COMPLETE;
11. publish/move staged thumbnails into final row-addressed paths;
12. remove source staging material.

Crash semantics:

- prior COMPLETE sources remain valid;
- an IN_PROGRESS source is redone;
- vector bytes beyond SQLite's committed byte length are uncommitted tail and are truncated before the next append;
- no source media is modified;
- no partially indexed source is searchable;
- thumbnail orphans/misses are cache defects, not vector/temporal-evidence corruption.

The indexer never compacts or overwrites historical vector rows in v1. Superseded/inactive rows remain physically present and are masked at query time.

## 9. SQLite logical entities

Exact SQL belongs in the implementation plan, but the design requires these entities.

### 9.1 `generation_state`

Stores generation ID, schema version, `space_id`, sampling-policy identity, authoritative committed row count, authoritative committed vector byte length, and writer-state metadata.

### 9.2 `source_objects`

Stores at minimum source SHA-256, optional caller revision identity, size bytes, selected stream index, codec, dimensions, source-native timebase numerator/denominator, duration metadata, indexing state, half-open row range, indexed-at timestamp, and searchable/active state.

### 9.3 `source_locations`

Stores path, source SHA-256, last-observed size/mtime discovery hints, active-location state, and last-observed timestamp.

### 9.4 `samples`

Stores one record per vector row: row ID, source SHA-256, selected stream index, measured integer PTS, timebase numerator/denominator, derived `pts_time`, human-readable timestamp, thumbnail relative path, and active state.

Embedding dimension/dtype/model identity are generation-level invariants rather than repeated per row.

## 10. Temporal evidence discipline

The sampler must preserve the proven invariant:

```text
persisted sample pixels
<-> same decoded frame
<-> measured decoder/source-native PTS
<-> recorded timebase
```

Exact frame location must never be inferred as `seconds * nominal_fps`, including VFR inputs.

The index stores candidate-retrieval temporal evidence only. Any later edit/refinement workflow reopens the source and deterministically refines around the candidate using source-native temporal evidence.

## 11. Query protocol

An ordinary query invocation:

1. opens manifest and SQLite read-only;
2. validates generation identity, committed vector prefix, and row-width integrity;
3. loads the frozen local SigLIP model/processor;
4. derives the live query-side `space_id` and fails closed on mismatch;
5. embeds each supplied text query once with `padding="max_length"`;
6. L2-normalizes query vectors;
7. memory-maps the SQLite-committed `vectors.f32` prefix;
8. performs exact matrix-vector cosine scoring;
9. masks inactive/superseded rows to `-inf`;
10. selects deterministic top-K rows;
11. joins row IDs to source/PTS metadata and thumbnail paths;
12. returns ranked results.

Query-time behavior MUST NOT decode source video, image-re-embed indexed frames, mutate index state, consult provider/cloud services, or mix generations.

Tie ordering must be deterministic and should reuse an existing project ordering convention where practical.

## 12. Scale and search strategy

At 400 hours and one sample every 4.5 seconds:

- sample count ≈ `400 * 3600 / 4.5 = 320,000`;
- vector bytes ≈ `320,000 * 768 * 4 = 983,040,000` (~937.5 MiB binary);
- one exact query is a ~320,000 x 768 matrix-vector operation.

The design therefore begins with exact brute-force cosine over a memory-mapped contiguous matrix. ANN is deferred until measured query latency or memory behavior proves exact search insufficient.

This is a design-time scale estimate, not a benchmark claim.

## 13. Minimal command surface

### 13.1 `index`

```text
index --input <video-or-directory> --index-root <path> [--device mps|cpu]
```

It discovers only authorized input, creates/resumes one compatible generation, skips unchanged/duplicate source objects, indexes new/changed objects, and reports counts/failures without mutating source media.

### 13.2 `query`

```text
query --index-root <path> --query <text> [--query <text> ...] --top-k <N> [--device mps|cpu]
```

It validates compatibility, embeds text only, exact-searches persisted vectors, and returns source digest/path, measured PTS/timebase, derived timestamp, score, and thumbnail path.

No service process is required in v1.

## 14. Error and integrity behavior

Fail closed on at least:

- missing/corrupt manifest;
- SQLite/schema incompatibility;
- semantic `space_id` mismatch;
- vector file shorter than SQLite's committed byte length;
- committed byte length not divisible by row width;
- row IDs outside committed range;
- source sampling without attributable measured PTS;
- MPS explicitly requested but unavailable/unsupported;
- concurrent writer detected.

A vector file longer than the SQLite-committed byte length is an interrupted/uncommitted tail and may be truncated only by the controlled single-writer resume path after SQLite-state verification.

Per-source failures must not invalidate prior COMPLETE sources.

## 15. Testing strategy

Implementation is TDD-driven and includes at minimum:

- semantic-space mismatch fails closed;
- fixed-width append and memmap row identity;
- crash-tail recovery/truncation;
- unchanged digest -> skip;
- duplicate digest at another path -> row reuse;
- changed bytes at same path -> new object/new rows while duplicate references to old digest remain active;
- interrupted source -> no partial searchable rows;
- CFR PTS attribution;
- VFR PTS attribution without nominal-FPS inference;
- query does not invoke FFmpeg/video decode;
- query does not image-re-embed;
- inactive rows cannot win search;
- exact cosine top-K deterministic ordering;
- missing thumbnail is reported without source decode;
- source SHA before/after a separately authorized real smoke remains unchanged.

A later real-media smoke requires fresh owner authorization for the exact file/run. This design authorizes no protected/archive-wide execution.

## 16. Ownership and promotion boundary

v1 stays under an experimental repository boundary, reusing existing Gate-0 utilities only where doing so does not alter governing contracts.

The index is not automatically a Gate-0 artifact, Gate-2 persistence mechanism, or production service. Promotion into a governed Gate/shared contract requires a separate owner decision supported by measured evidence.

## 17. Rejected alternatives and reconsideration triggers

- **SQLite vector BLOBs:** rejected because dense row-by-row BLOB scanning loses the contiguous BLAS/memmap path. Reconsider only if the external matrix lifecycle is measured to be worse than the benefit.
- **ANN/FAISS/vector DB:** rejected because ~320k vectors are plausibly tractable with exact search and no measured latency problem exists. Reconsider on measured exact-search latency/RAM/scale pressure.
- **Query-time thumbnails:** rejected because they reintroduce video decode. Reconsider only if retained-thumbnail storage is materially problematic.
- **Per-source sampling policy:** rejected in v1 to keep each generation internally consistent. Reconsider only if real retrieval evidence shows materially different source classes need different densities.
- **Automatic generation migration:** rejected; semantic-space changes create separate generations. Reconsider only after multiple real generations exist and migration cost is measured.
- **VideoToolbox/cloud/distributed indexing:** rejected from v1 because local inference is not the current primary bottleneck and local throughput is already diagnostic-useful. Reconsider after persistent indexing works and measured archive-scale throughput remains operationally insufficient.

## 18. Non-claims

This design does not establish 400-hour indexing completion time, production reliability, archive-wide retrieval quality, real 320k-row query latency, average thumbnail size, multi-process safety, exact edit boundaries, provider/cloud suitability, or any Gate completion/promotion.

## 19. Owner-approved v1 defaults

- ownership: repository-level experimental vertical slice;
- dense vectors: append-only raw contiguous float32 `vectors.f32`;
- mutable commit/lifecycle authority: SQLite;
- generation manifest: immutable semantic/sampling identity, not crash-recovery authority;
- thumbnail policy: retain one small thumbnail per sample;
- sampling interval: generation-wide fixed 4.5 s;
- search: exact brute-force cosine first;
- vector database/ANN: excluded;
- source identity: SHA-256;
- exact duplicate bytes: reuse row range;
- changed source: append new rows; path reassociation occurs only after new source COMPLETE; old rows become inactive only when no active location still refers to old digest;
- row ranges: half-open `[row_start,row_end)`;
- writer model: one writer, fail closed on concurrency;
- semantic-space change: new generation; no cross-generation mixing or automatic migration;
- query-time source decode: forbidden;
- query-time image re-embedding: forbidden;
- semantic timestamps: candidate evidence only, never exact edit boundaries.
