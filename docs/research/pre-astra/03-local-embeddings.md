# Pre-Astra Research: Local/free text, image, and video embeddings

**Stream:** C — local embedding/provider boundary
**Phase:** 0 architecture audit; no implementation approval
**Scope:** provider-neutral capability and provenance requirements for a local/free embedding role
**Safety boundary:** no model weights were downloaded, no provider call was made, and no production code was run for this note.

## Executive finding

The local role should be an embedding provider with an explicit capability
manifest and a versioned vector-space identity. It must not be modelled as a
drop-in TwelveLabs/Marengo client. A text, image, or video query is valid only
when the provider declares that the query modality and indexed modality share a
compatible vector space, preprocessing contract, dimension, and distance
metric. Video results must remain provenance-bearing semantic windows; their
seconds are not frame-accurate edit boundaries.

The v1.0 report proposes Qwen3-VL-Embedding as a promising local candidate,
including text/image/video input and 2B/8B variants, but those are report
hypotheses rather than verified current capabilities. Model selection must stay
reversible until a bounded archive benchmark verifies cross-modal retrieval,
temporal coverage, repeatability, throughput, and local-only operation.

## Evidence and provenance register

The governing report was read before forming the recommendations below. Its
SHA-256 is `c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af`.

| Evidence path | Exact analyzed revision | Targeted fact used |
|---|---|---|
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` | SHA-256 above; report dated 2026-09-07 | Local-first flow, provider independence, evidence classes, Qwen3-VL-Embedding hypothesis, clip/window retrieval, and semantic-vs-frame timing boundary (§§4, 6, 8–11, 34–40). |
| `reference-pack/twelve_labs_content_recommendation/NOTES.md` | `3747cf1e88f153a0a80ce534e9a37e13435ab85a` | Asset-level Marengo/Qdrant flow, hard-coded 512 dimensions, path/S3-oriented identity, placeholder times, destructive collection recreation, and unverified live behavior. |
| `external/twelve_labs_content_recommendation/backend-api/ingest_videos.py` and `external/twelve_labs_content_recommendation/backend-api/app.py` | `3747cf1e88f153a0a80ce534e9a37e13435ab85a` | Static source evidence for `embedding_scope=["asset"]`, `marengo3.0`, `VECTOR_SIZE=512`, cosine collection compatibility, and optional `recreate_collection`. |
| `reference-pack/sage/NOTES.md` | `fe6facc507fb7b65e806adc45224b971aca3fc1e` | Fixed two-second clip comparison, ordinal segment pairing, in-memory job/embedding state, and provider/S3 coupling. |
| `external/sage/backend/app.py` | `fe6facc507fb7b65e806adc45224b971aca3fc1e` | Static source evidence for `Marengo-retrieval-2.7`, `video_clip_length=2`, `video_embedding_scopes=["clip", "video"]`, and coverage checks based on two-second spacing. |
| `reference-pack/multi_modal_video_search/NOTES.md` | `9f6dc2edf20e11f40486b31b89aefe83778a633f` | Separate visual/audio/transcription vectors, segment timestamps, explicit fusion strategies, and AWS/Bedrock/Marengo coupling that must remain benchmark evidence. |
| `external/multi_modal_video_search/src/bedrock_client.py`, `src/mongodb_client.py`, `src/search_client.py` | `9f6dc2edf20e11f40486b31b89aefe83778a633f` | Static source evidence for modality-separated storage, fixed/dynamic segmentation, 512-dimension assumptions, and RRF/weighted/dynamic fusion. |
| `reference-pack/creator_discovery/NOTES.md` | `80a61f8e49b46a83229155363eb330b55a0aad3f` | Clip-vector metadata, Marengo-retrieval-2.7, title-derived IDs, ambiguous event units, and missing source/model/revision provenance. |
| `reference-pack/crop_seek/NOTES.md` | `b57bdbc3e9408f24462dec9f2e9e99fc488bb43d` | Crop-to-image-query concept and the absence of durable crop/query provenance, source hashes, and frame refinement. |
| `reference-pack/video_embeddings_evaluation_framework/NOTES.md` and `reference-pack/video_embeddings_evaluation_framework/source/` | `4efffd37bee3ba8ee75b98cd3409108570027c46` | Benchmark-only tIoU/AP/F1 vocabulary; semantic-window metrics are not frame/PTS accuracy. |
| `reference-pack/twelve_labs_claude_plugin/NOTES.md` and `reference-pack/twelve_labs_claude_plugin/source/commands/{index-video.md,search.md,async-analyze.md}` | `c9d4936dbee87ecfd4fb8c54f7369d9b83439f14` | Provider task/index/search interface ideas; API/MCP, model, quota, and semantic-time behavior are not local-provider contracts. |
| `reference-pack/indexing_tooling/NOTES.md` and `external/indexing_tooling/app.py` | `9bff310264ebd466c99a569cba9d111c570de003` | Provider-specific task polling/chunking and source cleanup behavior; source deletion and downloader assumptions are explicitly incompatible with this workspace. |

### Evidence labels used in this note

- **OBSERVED:** directly stated in the report or static inspection of the
  pinned reference/curated files above.
- **INFERENCE:** a conclusion drawn from observed evidence, not a measured
  property of a future local implementation.
- **NOT_OBSERVED / UNVERIFIED:** not executed, not measured, or not proven in
  the Phase-0 workspace. It must not be presented as a capability or result.
- **RECOMMENDATION:** a proposed reversible contract or gate for the later
  architecture/PoC; it is not an approved implementation.

## 1. Observed constraints from the report and references

### OBSERVED — local-first is a role, not a settled model

The report's proposed local flow is:

```text
VDF -> FFmpeg -> local multimodal embedding -> local vector DB
```

It names Qwen3-VL-Embedding as a promising candidate and states text, image,
screenshot, and video support, with 2B and 8B variants and default 2 FPS video
sampling. The same report also requires provider-independent core records,
separate evidence classes, clip/window embeddings, and deterministic source
frame refinement. These are design evidence and hypotheses, not confirmation
that a particular Qwen checkpoint, dimension, runtime, license, or API is
available in this environment.

### OBSERVED — modality separation is useful evidence, not a cloud schema

The multimodal TwelveLabs sample keeps visual, audio, and transcription
vectors separately and fuses results with RRF, weighted scores, or dynamic
routing. This supports the *concept* of explicit modality channels and
explainable fusion. It does not establish that a local model exposes the same
modalities, that their vectors share a space, or that a single dimension is
valid across them.

### OBSERVED — provider time is semantic candidate evidence

The report, SAGE notes, Crop & Seek notes, and multimodal-search notes all
separate semantic seconds from deterministic frame/PTS refinement. A segment
`start`/`end` value returned by an embedding provider is therefore a candidate
window. It cannot be promoted to a frame-accurate cut without a deterministic
inspection of the original source and its PTS/timebase.

### OBSERVED — sample identity and migration shortcuts are unsafe

The inspected samples use combinations of asset scope, title/path/S3-key IDs,
provider video/index IDs, fixed dimensions, in-memory state, and (in the
content-recommendation sample) an optional destructive collection recreation on
vector mismatch. The notes explicitly record absent content hashes, source
revisions, model revisions, PTS/timebase, vector-created-at provenance, and
safe migration behavior.

### INFERENCE — consequences for the abstraction

- A bare `vector: float[]` return type cannot preserve the compatibility facts
  needed for safe search or re-indexing. The provider boundary therefore has
  to return a vector *and* its space/provenance manifest.
- A local model that embeds frames rather than native video can still satisfy a
  video role only through a deterministic, versioned frame-sampling/window
  adapter. That adapter's sampling policy becomes part of vector identity; it
  cannot be hidden as an implementation detail.
- Equal dimensions do not make vectors interchangeable. The model revision,
  weights, preprocessing, temporal policy, normalization, and metric jointly
  define compatibility. This follows from the samples' explicit dimension and
  model mismatch checks plus their missing revision provenance; it is a design
  safety inference, not a measured property of a local checkpoint.
- Separate modality vectors are a safer default than pretending that every
  local “multimodal” model exposes one shared geometry. Cross-modal search can
  be enabled only for declared and benchmarked pairs, with fusion kept
  explainable.

## 2. Recommended provider-neutral embedding boundary

**RECOMMENDATION — contract only; not an implementation.** The core should
depend on a narrow embedding-provider boundary. The boundary should return a
typed embedding result plus its capability and provenance manifest, never a
bare vector.

### 2.1 Capability descriptor

Every provider instance should publish a machine-readable descriptor with at
least:

```text
provider_role: local | deepseek | gemini | optional_twelvelabs
provider_instance_id: stable local configuration identifier
model_family: human-readable family name
model_id: exact checkpoint/model identifier
model_revision: tag, commit, or immutable registry revision
weights_sha256: digest of the locally resolved weights/artifact
runtime: framework, runtime version, device/backend
quantization: none | fp16 | bf16 | int8 | 4bit | ...
processor_revision: tokenizer/image/video processor revision or digest
supported_input_modalities: text, image, video, audio, transcript, multimodal
supported_query_to_index_pairs: explicit modality matrix
output_spaces: space_id, dimension, dtype, normalization, distance metric
temporal_contract: native-video | frame-sampled | not-supported
limits: duration, frames/FPS, resolution, tokens, batch size, context size
network_policy: local-only and observable egress policy
```

`model_id` alone is insufficient. A quantized artifact, processor change,
sampling change, or runtime change can change vector geometry even when the
displayed model name and output dimension remain the same.

### 2.2 Operations

The later interface should expose operations equivalent to:

```text
describe_capabilities() -> CapabilityDescriptor
embed_text(text, preprocessing, space) -> EmbeddingResult
embed_image(image_ref, preprocessing, space) -> EmbeddingResult
embed_video(video_ref, window_spec, preprocessing, space) -> EmbeddingBatch
embed_multimodal(inputs, fusion_spec, space) -> EmbeddingResult (optional)
```

These names are illustrative, not an approved API. A provider must reject an
unsupported modality pair instead of silently projecting it into an unrelated
space. Video embedding should accept a canonical source reference and an
explicit window/sampling manifest; it should not accept an opaque temporary
upload URL as the identity of the media.

### 2.3 Query-to-index compatibility matrix

The provider must declare each supported retrieval pairing. Minimum intended
rows are:

| Query | Indexed representation | Required condition |
|---|---|---|
| text | video/window | Same declared cross-modal space, preprocessing contract, dimension, and metric. |
| image | video/window | Same declared visual/cross-modal space; crop hash and geometry retained. |
| video/clip | video/window | Same model space and compatible segmentation/sampling policy; source windows remain traceable. |
| text | transcript/text channel | Same text space, or an explicitly benchmarked projection; do not infer visual equivalence. |
| image + text | video/window | Only if the model declares multimodal composition semantics and its fusion/preprocessing is versioned. |
| audio | video/window | Optional; requires an explicit audio-capable model/space and time alignment. |

Independent visual, audio, and transcript spaces are acceptable. They require
explicit per-space search and a documented fusion/ranking policy. The local
provider must not claim that “multimodal” means all modalities are naturally
compatible.

### 2.4 Input/output provenance

Each result must carry, or be joinable by an immutable record carrying:

**Source identity**

- `canonical_video_id`, `source_path` as an observed location only,
  `source_sha256`, and source revision/capture date;
- the original media must remain available; analysis proxies must map back to
  the original source and its timebase;
- `segment_id`/`window_id` derived from canonical source identity and a
  versioned segmentation policy, not from title or ordinal alone.

**Window and sampling**

- segmentation policy ID and digest, window start/end, overlap, and reason
  (shot boundary, motion window, fixed fallback);
- extracted frame/sample manifest with source frame number/PTS/timebase when
  measured;
- `timing_precision` such as `semantic-window` or a measured deterministic
  precision. Never invent frame precision from a model response.

**Query identity**

- text normalization/language and a hash of the query text;
- image/video query source hash, crop rectangle, resize/color transforms, and
  reference-window policy;
- transcript/audio revision if those channels are searched.

**Embedding identity**

- provider role and instance, model ID/revision, weights digest, quantization,
  processor/runtime versions, preprocessing digest;
- `space_id`, modality, dimension, dtype, normalization, distance metric, and
  vector serialization/version;
- creation timestamp and job/run ID, plus failure/coverage status.

## 3. Model, version, dimension, and vector-space provenance

**RECOMMENDATION — conservative compatibility rule.** A vector may be queried
against an index only when its complete space identity matches the index. A
matching dimension is necessary but never sufficient.

A conceptual `space_id` should be derived from a canonical manifest containing
at least:

```text
provider_role
model_family / model_id / model_revision
weights_sha256
quantization / runtime / processor_revision
input_preprocessing_hash
segmentation_and_sampling_policy_hash
fusion_or_projection_policy_hash
dimension / dtype / normalization / distance_metric
```

The exact identifier algorithm is a later implementation decision, but it must
be content-addressed or equivalently immutable. The vector identity should
also bind:

```text
source_sha256 + source_revision + segment/window_id + modality + space_id
```

This prevents a same-named model, same-dimensional replacement, or renamed file
from silently overwriting an incompatible vector. If only the runtime or
quantization changes, retain the old space until repeatability evidence proves
the old and new artifacts are intentionally equivalent; the safe default is a
new space.

### NOT_OBSERVED / UNVERIFIED

- The report's Qwen3-VL-Embedding model names, 2B/8B availability, default 2
  FPS behavior, dimensions, licensing, and local runtime compatibility were
  not independently verified here.
- No local checkpoint was resolved, loaded, or compared.
- No evidence establishes that text, image, and video outputs from a proposed
  local checkpoint share a space or dimension.
- No local throughput, memory, determinism, quality, or zero-egress result was
  measured.

## 4. Re-indexing after model or preprocessing changes

**RECOMMENDATION — side-by-side, non-destructive migration.** A model change
must be treated as a new vector space, not an in-place collection mutation.

1. **Detect and record change.** Compare the current capability/provenance
   manifest with the indexed manifest. A changed model revision, weights digest,
   quantization, processor, preprocessing, segmentation, sampling, projection,
   dimension, normalization, or metric creates a new `space_id`.
2. **Create a new namespace.** Build a new index/collection namespace keyed by
   `space_id`; never mix old and new vectors merely because their dimensions
   match.
3. **Re-embed from canonical sources.** Reuse the source inventory and content
   hashes, regenerate the same logical windows under the new policy, and keep a
   frame/sample manifest. Do not delete or rename source media.
4. **Reconcile coverage.** For every expected `(source, window, modality)` row,
   record success, explicit failure, or quarantine. A missing vector is not a
   successful re-index.
5. **Validate before cutover.** Check shape/dimension, finite values,
   repeatability tolerance, modality compatibility, source coverage, local
   egress, and archive retrieval benchmark results. Use the benchmark reference
   metrics (tIoU/AP/F1) only as semantic-window measures; add retrieval and
   deterministic frame/PTS checks for this archive.
6. **Switch by pointer.** Route new queries to the validated namespace through a
   versioned active-space pointer. Keep the prior namespace for rollback and
   comparison until retention/rollback policy permits retirement.
7. **Record outcome.** Persist the old/new space IDs, manifests, counts,
   validation evidence, operator/run identity, and cutover/rollback decision.

Dimension mismatch must fail closed. The content-recommendation sample's
`recreate_collection` behavior is evidence of a migration hazard, not a model
for this system. A destructive reset would erase the rollback boundary and can
silently discard valid vectors.

## 5. TwelveLabs assumptions that must not enter a local provider

The references are useful architecture evidence, but their provider-shaped
defaults must not leak into a local adapter. The table below is a guardrail,
not a claim that every sample is wrong in its original context.

| Sample assumption | Why it cannot be a local-provider default | Local guardrail |
|---|---|---|
| `marengo3.0`, `Marengo-retrieval-2.7`, `Pegasus`, or any fixed provider model name | These are provider/model identifiers from static samples; they do not identify a local checkpoint or establish current compatibility. | Model ID, revision, weights digest, runtime, and capability manifest are required and provider-neutral. |
| Fixed `512` dimensions and cosine because the sample uses them | A local model may have another dimension, modality-specific dimensions, or a projection. Same dimension does not prove same geometry. | Store `space_id`, dimension, dtype, normalization, and metric per vector space; reject mismatches. |
| One asset-level fused embedding | Content Recommendation explicitly requests asset scope and lacks clip/window vectors; this cannot substantiate the report's 2–5-second archive retrieval goal. | Index provenance-bearing windows/clips; support asset summaries only as a separate, clearly labelled scope. |
| Fixed two-second clips as the universal temporal unit | SAGE's two-second setting is a source configuration and its ordinal segment pairing is a comparison demo, not an archive segmentation measurement. | Use a versioned segmentation policy (shot/motion-aware windows, optional overlap, fixed fallback) and retain source PTS/timebase. |
| Provider seconds are frame-accurate edit points | Notes repeatedly classify provider offsets as semantic candidate intervals; Crop & Seek even floors preview values for HLS. | Store semantic precision explicitly; perform deterministic frame/PTS refinement on the original source. |
| Provider index IDs, video IDs, title-derived IDs, path/S3 keys, or random UUIDs as canonical identity | These omit content hash/source revision or can collide/change after rename/reparenting. | Bind IDs to canonical source identity, media SHA-256, revision, window policy, modality, and `space_id`. |
| A single modality label or “multimodal” implies shared geometry | The multimodal sample stores visual/audio/transcription vectors separately. A local model may support only a subset or separate spaces. | Declare a query-to-index modality matrix and explicit fusion/projection policy. |
| Provider text prefixes, endpoint semantics, embedding scopes, or score thresholds | `Recommend:` prefixes, `asset`/`clip` scopes, hard-coded confidence bands, and provider search scores are source behavior, not portable semantics. | Keep preprocessing, scope, score calibration, and ranking policy in versioned local configuration. |
| Pinecone/Qdrant collection shape is the architecture | The samples demonstrate vector-store seams, not an approved database topology; the report keeps vector DB choice open. | Wrap the chosen local index behind the provider-neutral record/space contract. |
| Destructive collection recreation on dimension/model mismatch | The observed opt-in reset destroys old vectors and rollback evidence. | Side-by-side namespace, coverage reconciliation, validated pointer cutover, and rollback. |
| S3 upload, presigned/HLS URL, provider task, or cloud index is part of embedding | These are transport and orchestration details of cloud samples, not requirements of a local model. | Accept local canonical paths/proxies by reference; no upload or cloud task is required by the local contract. |
| Download/chunk/cleanup flow may delete originals after indexing | `indexing_tooling` and the multimodal sample contain cleanup/object-mutation behavior incompatible with source preservation. | Never delete or rename source media automatically; proxies retain source mapping. |
| Browser-held API keys, provider user metadata, or provider-side caches are provenance | They are convenience integration state, not a durable source/model/vector ledger. | Persist local job/run state and cache keys with source/model/preprocessing revisions and explicit invalidation. |
| TwelveLabs pre-extracted feature archives, CUDA assumptions, or action-dataset scores are runtime evidence | The evaluation framework is benchmark-only and its results were not rerun; tIoU/F1 do not certify frame accuracy. | Adapt metric definitions for a consented archive benchmark; add Recall@K/MRR, provenance accuracy, useful-window rate, cost/throughput, and frame/PTS checks. |

## 6. Capability acceptance gates for a later local PoC

**RECOMMENDATION — no model is selected by this note.** Before a local model
becomes an implementation dependency, the later PoC should require:

- **Capability truthfulness:** the descriptor's modality matrix, limits,
  temporal contract, dimension, normalization, and metric are confirmed by a
  local run, not only a README claim.
- **Space compatibility:** text→video, image→video, and video→video are tested
  separately; unsupported pairings fail closed.
- **Temporal coverage:** every indexed window is traceable to source hash,
  source revision, segmentation policy, selected frames, and measured
  PTS/timebase where available.
- **Repeatability:** repeated identical input/configuration produces identical
  or tolerance-bounded vectors, with the tolerance and hardware/runtime
  recorded. If not, the nondeterminism is explicit and benchmarked.
- **Safe migration:** a synthetic model/revision or dimension change proves
  side-by-side re-index, coverage reconciliation, pointer cutover, and rollback
  without deleting the old index or source media.
- **Retrieval usefulness:** a small, consented archive slice has labelled text,
  image, and video queries with Recall@K/precision/MRR and useful semantic-window
  overlap. Adapt tIoU/AP/F1 where labels support it; do not call these frame
  accuracy.
- **Local-only operation:** the run records the model artifact source and an
  observable zero-egress result for the local role. No key, media, or query is
  sent to a cloud provider.
- **Failure accounting:** missing/failed embeddings are explicit in the run
  ledger and cannot be silently omitted from the active-space coverage report.

## 7. Decision status

### RECOMMENDATION — freeze now

- Keep the embedding role behind a provider-neutral capability/provenance
  boundary.
- Make `space_id`, model/artifact revision, dimension, preprocessing, temporal
  policy, source hash, and modality explicit in every vector record.
- Keep semantic windows separate from deterministic frame/PTS refinement.
- Treat TwelveLabs/Marengo samples as concept and benchmark evidence only, not
  as local implementation contracts.

### RECOMMENDATION — keep reversible

- Exact local model/checkpoint (including Qwen3-VL-Embedding 2B vs 8B or another
  candidate).
- Vector database/index implementation and storage layout.
- Fixed versus adaptive segmentation parameters and overlap.
- One shared multimodal space versus independent modality spaces with fusion.
- Quantization/runtime/device and batch/concurrency settings.

### NOT_OBSERVED / UNVERIFIED

This note does not establish current model availability, local quality,
dimension, licensing, performance, frame coverage, or production readiness. No
weights, vector store, index, or provider adapter should be committed or
implemented on the basis of this note alone.
