# Cross-Critique 02 — Retrieval / Provider Boundary

**Status:** Phase 0.5 cross-critique; research and architecture-audit input only.
**Scope:** challenge the retrieval, local-embedding, and provider-layer memos as
one design surface. This critique does not approve a model, provider, vector
database, API integration, schema migration, or production implementation.
**Owned file:** this file only.

## Reviewed inputs and evidence boundary

This critique reads exactly these three pre-ASTRA memos:

- `docs/research/pre-astra/03-local-embeddings.md`
- `docs/research/pre-astra/04-multimodal-retrieval.md`
- `docs/research/pre-astra/05-provider-layer.md`

The source paths below are cited only as the pinned evidence paths described by
those memos. They were not treated as runtime validation. A source path is not
evidence that a future provider, model, API, price, quota, temporal behavior,
or quality target is currently available.

The project evidence classes remain authoritative:

- `MEASURED` — deterministic technical facts obtained from the source or a
  reproducible local run, such as `ffprobe` media facts or source PTS.
- `MATCHED` — duplicate/derived-source relationships supported by a matching
  run and its settings/revision.
- `VISUALLY_OBSERVED` — model or human visual observations tied to the supplied
  visual evidence and provenance.
- `EDITORIAL_INFERENCE` — hook, quality, highlight, crop, usefulness, or other
  editorial judgement; never a model confidence field by itself.

The memos use additional research labels (`OBSERVED`, `EVIDENCE`, `INFERENCE`,
`RECOMMENDATION`, `UNVERIFIED`, and `NOT_OBSERVED`). Those labels are useful for
the argument but must not be written into canonical media records as a fifth
evidence taxonomy. Static source inspection is not a `MEASURED` result, and a
decimal timestamp is not measured frame precision.

## Executive verdict

The three memos converge on the right safety direction: preserve source
identity, separate semantic windows from deterministic frame/PTS refinement,
keep vector search behind a provider boundary, retain independent modality
evidence, and migrate vector spaces side by side. However, the combined design
is not yet internally closed. The main risks are boundary omissions rather than
provider choice:

1. The local-embedding memo defines a complete vector-space identity, while the
   provider response contract does not return that identity, dimension, metric,
   dtype, or vector payload contract. A provider response can therefore look
   valid while being unusable or unsafe for retrieval.
2. The provider layer still mixes embedding, observation, transcription,
   reranking, and validation under one broad operation/response envelope. This
   makes a provider-shaped API leak into the archive and hides which outputs can
   actually participate in ANN retrieval.
3. The sample runtime policy allows `local`, `deepseek`, and `gemini` while also
   setting `media_policy: local-only`. A cloud provider cannot satisfy that
   request unless it is reduced to a local-only adapter, which is a different
   path and must not inherit the cloud provider identity.
4. `space_id`, `encoder_revision`, `vector_revision`, `segment_id`, and
   `source_revision` are all reasonable concepts, but the three memos do not
   assign one canonical ownership and point-ID rule. This leaves same-dimension
   vectors and changed segmentation vulnerable to accidental mixing.
5. Fusion is correctly kept benchmark-first, but the boundary between provider
   fusion, retrieval fusion, query decomposition, and editorial confidence is
   still porous. The safest simplification is to make retrieval fusion an
   external, logged ranking stage and treat provider-fused embeddings as an
   optional, separately identified representation.
6. The cost tiers call local computation “cheap” by role while also admitting
   that throughput, memory, quality, energy, storage, and latency are
   unmeasured. A zero API bill is not a zero cost or a valid SLA.

Until these issues are resolved, freeze only the invariants and contracts
listed in the final section. Keep model names, cloud API versions, modality
spaces, fusion parameters, segmentation, and cost thresholds reversible.

## 1. Boundary audit: what is actually provider-neutral?

### 1.1 The embedding contract is missing from the provider response

**Finding — BLOCKER for retrieval integration.**

`docs/research/pre-astra/03-local-embeddings.md` requires a capability and
provenance manifest containing `space_id`, model and weight revision,
preprocessing, temporal policy, dimension, dtype, normalization, metric, and
modality compatibility. It also states that a bare `float[]` is unsafe. The
same memo's intended operations return `EmbeddingResult`/`EmbeddingBatch`.

`docs/research/pre-astra/04-multimodal-retrieval.md` requires each modality
embedding to carry `encoder_id`, `encoder_revision`, `vector_dim`, and
`normalization`.

Yet the normalized response in
`docs/research/pre-astra/05-provider-layer.md` contains provider/model fields
and segment observations, but no vector, `space_id`, distance metric, dtype,
normalization, vector serialization version, or explicit embedding/index
compatibility result. Its `operation` enum includes `embed`, but the response
shape is principally an observation envelope.

**Why it matters.** A successful `embed` call could be persisted without any
way for the vector index to prove that the query and indexed vector share a
space. The omitted fields also make cache reuse, reindex validation, and
cross-provider comparisons non-auditable.

**Minimal correction — RECOMMENDATION.** Split the normalized contracts:

- an **embedding result** must return the vector (or a governed vector
  reference), `space_id`, modality, dimension, dtype, normalization, metric,
  vector serialization/version, source/query identity, and the manifest digest;
- an **observation result** must return semantic windows, observations, source
  evidence, and precision labels, but no implied vector-space membership;
- a **transcription result** must return transcript spans, ASR provenance,
  language, and timestamp precision;
- a **retrieval/fusion result** must return per-channel ranks/scores and the
  policy revision. Fusion is not provider evidence.

An `embed` operation with no embedding result contract should be
`UNSUPPORTED`/`FAILED`, not a successful observation response.

### 1.2 Provider family, provider role, and capability are conflated

The local-embedding memo's illustrative `provider_role` includes `local`,
`deepseek`, `gemini`, and `optional_twelvelabs`, while the provider-layer memo
uses the same families for embedding, visual observation, transcription, and
reranking. The role names do not establish that any one family supplies all of
those capabilities.

`docs/research/pre-astra/05-provider-layer.md` explicitly says that only the
preserved prototype's `gemini-2.5-flash` literal was verified by static source
inspection. It marks the report's DeepSeek model/API claims, later Gemini model
claims, native-audio behavior, pricing, and limits as unverified. The local
memo likewise marks Qwen3-VL-Embedding names, 2B/8B variants, dimensions,
default 2 FPS behavior, and runtime compatibility as unverified.

**Why it matters.** A runtime resolver that treats `gemini`, `deepseek`, or a
local model family as an embedding provider can silently invent a vector path
from an observation API. Conversely, an embedding checkpoint can be asked for
structured observations it never promised to produce.

**Minimal correction — RECOMMENDATION.** Use two independent identifiers:

```text
provider_family: local | deepseek | gemini | twelvelabs | other
capability_role: embedding | observation | transcription | rerank | deterministic_media
```

The capability probe must enumerate the operation, input mode, query/index
modality pairs, output space(s), limits, and evidence coverage. A provider
family is eligible only for the roles actually observed and benchmarked. Do
not place a model name in the canonical archive schema; keep it in a versioned
capability/embedding manifest.

### 1.3 The broad provider operation enum hides incompatible semantics

The provider-layer request enum (`embed | observe | transcribe | rerank |
validate`) is convenient for orchestration but too broad as a single logical
contract. Embedding is a vector-producing, index-compatible operation;
observation is a structured evidence operation; transcription has its own
timestamp and language contract; reranking consumes candidates rather than
creating archive evidence; validation checks artifacts. Their retry, cache,
retention, cost, and evidence rules differ.

**INFERENCE.** A single envelope can still wrap these operations at the
transport/tracing layer, but each role needs a typed payload and validator.
`provider_options` should remain adapter-local metadata, not an unversioned
escape hatch that changes canonical identity or ranking.

## 2. Modality contract audit

### 2.1 “Text → video” is not one contract

The local-embedding memo's compatibility matrix requires a declared shared
cross-modal space for text→video, image→video, and video→video. The retrieval
memo also allows a free-text query to be decomposed into visual, audio, and
transcript subqueries, while the provider memo allows a provider request to
declare all three modalities. These are different retrieval routes:

1. a genuinely shared cross-modal embedding space;
2. a text-to-transcript lexical/vector route;
3. query decomposition into separate modality searches followed by fusion; or
4. a provider-native observation/search API with no local vector contract.

**Finding — hidden assumption.** The current language can be read as if one
provider can satisfy all four routes. None of the three memos establishes that
property for a current local checkpoint, DeepSeek endpoint, Gemini model, or
TwelveLabs path.

**Minimal correction — RECOMMENDATION.** Make a query route explicit before
dispatch:

```text
query_modality: text | image | video | audio | transcript
index_channel: visual | audio | transcript | fused | lexical
space_id: required for vector channels; null for lexical-only
route_revision: parser/decomposition revision
```

An unsupported query/index pair must return `UNSUPPORTED`; it must not be
silently projected into an unrelated space. A text query may use lexical
transcript search without claiming text/video embedding compatibility.

### 2.2 Sampled-frame and native-video modes are not interchangeable

`docs/research/pre-astra/05-provider-layer.md` correctly calls these different
evidence paths. The sampled-frame path can return a local manifest with frame
hashes and source timestamps. The native-video path may use provider-side
sampling, preprocessing, retention, and timing that are opaque. The local memo
also requires a temporal contract such as `native-video` versus
`frame-sampled`.

The request contract nevertheless has a single `sampling` object with `fps`,
`frame_timestamps`, `resolution`, `include_audio`, and `max_frames`, and its
illustrative runtime policy defaults to `preferred_input_modes:
["sampled-frames"]`. These settings are not all meaningful for native-video
uploads, and “include audio” cannot be true when the selected frame path has no
audio manifest.

**Minimal correction — RECOMMENDATION.** Make input-mode settings a tagged
union:

- `sampled-frames`: frame manifest, extraction revision, timestamps/PTS,
  hashes, resolution, and frame count are required;
- `extracted-audio`: track/channel, sample rate, interval, extraction digest,
  and audio availability are required;
- `native-video`: provider-opaque coverage is acceptable only when explicitly
  labelled; provider-reported effective sampling/coverage, retention, and
  media inclusion are recorded when available.

Do not carry `include_audio: true` as a default. Requested modalities must be
validated against the selected input path and observed capability. A fallback
from native video to sampled frames creates a new input mode and evidence
record; it must not inherit the native coverage claim.

### 2.3 Audio is an independent path, not a boolean on video

Both the retrieval and provider memos say audio must remain independent and
must not be inferred from video availability. This is correct, but the
provider request still places `include_audio` beside visual sampling and the
response uses a general `capabilities_observed` list. That shape can hide
whether audio was extracted, uploaded, actually processed, or merely
requested.

**Minimal correction — RECOMMENDATION.** Record per modality:

```text
requested | available | supplied | processed | evidenced | failure_reason
```

For transcript observations, keep ASR provenance and timestamp precision.
Do not add a new canonical evidence class casually: the provider memo's
possible `AUDIO_OBSERVED` class conflicts with the project's four-class
taxonomy unless the architecture audit explicitly approves a taxonomy change.
Until then, audio/model observations need modality-specific provenance while
remaining distinct from `MEASURED` technical facts.

## 3. Fusion and ranking audit

### 3.1 Keep fusion outside the provider boundary

The retrieval memo recommends modality-specific vectors as the baseline and a
fused vector only as a separately benchmarked coarse path. It describes RRF,
weighted score fusion, and query-aware routing. The local-embedding memo still
offers an optional `embed_multimodal(inputs, fusion_spec, space)` operation,
and the provider memo's `operation` enum includes `rerank`.

**Finding — boundary leakage.** Provider-side fused embeddings, retrieval-time
score fusion, query decomposition, and cross-encoder reranking are distinct
operations with different provenance. If they are all called “fusion,” a
provider result can become an implicit ranking decision before the canonical
retrieval layer can compare alternatives.

**Minimal correction — RECOMMENDATION.** The default provider output is a
component vector or component observation. Retrieval owns RRF/weighted/routed
fusion and records `fusion_policy_revision`, candidate ranks, missingness,
normalization/calibration revision, and final rank. A fused embedding is an
optional indexed representation with its own `space_id`, component availability
manifest, and benchmark row. A reranker consumes a frozen candidate list and
must not mutate canonical source identity or evidence class.

### 3.2 RRF still needs explicit join, coverage, and weight policy

The retrieval memo correctly rejects joining by timestamp alone and requires a
canonical segment/window ID. It also correctly says RRF avoids score
normalization, while its modality weights still need evaluation. The referenced
sample joins by `(video_id, start_time)` and implements fixed and query-aware
variants.

**INFERENCE.** RRF is not calibration-free in the broader sense: `k`, modality
weights, per-channel candidate depth, missing-modality behavior, and duplicate
diversity policy can all change rank. If a channel returns no candidate because
its vector is unavailable, that is a coverage state, not a zero similarity.

**Minimal correction — RECOMMENDATION.** Every fusion run must log:

- canonical catalog/segment revision and deterministic join key;
- per-modality candidate depth, rank, raw score, and missing/error state;
- RRF `k`/weights or weighted-score calibration revision;
- query decomposition/parser revision and deterministic fallback reason;
- duplicate/diversity policy revision; and
- final rank plus the evidence links that support the candidate.

The sample's `confidence_score = max(modality_scores)` must remain a source
implementation detail, not a user-facing confidence or probability. The
provider response's `confidence` should default to null unless separately
calibrated and labelled.

### 3.3 Query-aware routing is an expensive model dependency, not a free policy

The retrieval memo identifies LLM query decomposition and anchor-softmax
routing as unverified, and the provider memo says cloud enrichment should be
policy-triggered. This is consistent, but the proposed runtime profiles still
make query-aware routing look like a normal retrieval option.

**Minimal correction — RECOMMENDATION.** Gate query-aware routing behind:

- an explicit parser/model revision and privacy policy;
- a bounded latency/cost budget separate from vector retrieval;
- deterministic fixed-policy fallback; and
- an offline comparison against fixed-weight RRF on the same judgment set.

If a user explicitly requests visual-only or transcript-only search, routing
must not add hidden modalities. Editorial adjectives cannot become hard
metadata filters or measured evidence merely because an LLM parsed them.

## 4. Space identity and reindexing audit

### 4.1 The ID vocabulary is not yet canonical

The local-embedding memo says any model, weights, processor, runtime,
preprocessing, temporal policy, projection, dimension, normalization, or metric
change creates a new `space_id`, and binds vector identity to source hash,
window, modality, and space. The retrieval memo proposes a point ID of
`(segment_id, modality, encoder_revision, vector_revision)`. The provider memo
allows “new vector revision or namespace” and stores encoder/settings digests in
metadata.

These are compatible intentions but not one invariant. In particular:

- the retrieval point ID omits `space_id` unless `encoder_revision` is treated
  as its surrogate;
- the source hash and segmentation/window revision are not guaranteed to be
  part of the point ID;
- a changed segmentation policy may create different logical windows while the
  old `segment_id` remains deceptively reusable; and
- `vector_revision` can mean an embedding artifact revision, an index build,
  or a catalog generation unless explicitly scoped.

**Minimal correction — RECOMMENDATION.** Define these separately:

```text
source_revision       = immutable source content/revision identity
catalog_revision      = segmentation/window catalog revision
segment_id            = canonical_video_id + source_revision + catalog_revision + window identity
space_id              = content-addressed encoder/preprocessing/temporal/vector manifest
embedding_run_id      = one reproducible population attempt for (catalog_revision, space_id)
vector_point_id       = segment_id + modality + space_id
search_index_revision = physical ANN build for an embedding_run_id
```

If the implementation needs an opaque point ID, it should be a digest of these
fields, not a provider video ID, title, path, or timestamp. A segmentation
change must never overwrite the old catalog's points merely because a new
window happens to share a start/end value.

### 4.2 Side-by-side reindexing is right but under-specified at cutover

All three memos recommend non-destructive migration, coverage reconciliation,
and a pointer/alias cutover. That is the correct safety posture. The missing
part is the atomic consistency predicate between the metadata database and the
vector index.

**Minimal correction — RECOMMENDATION.** A new search namespace is eligible
only when one immutable run record proves:

1. the exact `catalog_revision`, `space_id`, and `embedding_run_id`;
2. expected `(segment, modality)` rows, with success, failure, or quarantine
   for every row;
3. point IDs and vector manifests match the metadata ledger;
4. dimension, metric, finite-value, repeatability, modality-pair,
   local-egress, and retrieval-regression checks pass; and
5. the active pointer can switch and roll back without deleting the old
   namespace or source media.

The fused-asset sample's destructive collection recreation is correctly
identified as a migration hazard by the memos. A dimension mismatch must fail
closed. “Index populated” is not a sufficient verification status.

### 4.3 Cache and reindex identity need the same space key

The local memo requires complete space compatibility. The provider memo's cache
key includes model/revision, prompt/schema, input manifests, sampling, and
policy, but it does not name `space_id` directly. A future implementation
could derive it, but derivation must be canonical or cache reuse is ambiguous.

**Minimal correction — RECOMMENDATION.** Include `space_id`,
`catalog_revision`, and `embedding_run_id` (or an explicit run-independent
cache scope) in vector-cache keys. Observation/transcript caches should not be
forced to use an embedding space key; they need their own typed contract and
invalidation rules.

## 5. Cost-tier and privacy audit

### 5.1 “Cheap local” is an unmeasured hypothesis

The provider memo's profile flow places local indexing before optional cloud
enrichment and describes local as the low-cost bulk path. The local memo
explicitly says no local throughput, memory, determinism, quality, or
zero-egress result was measured. The retrieval memo likewise requires storage,
throughput, p50/p95 latency, and missingness measurements before selecting a
representation.

**Finding.** “No API fee” is not “free,” and a local embedding model may spend
more wall-clock, GPU/CPU, memory, thermal, energy, or storage resources than a
bounded cloud call. Cost tiers cannot be frozen from the report's 400-hour
price sensitivity examples or from provider names.

**Minimal correction — RECOMMENDATION.** Cost gates should record separate
units:

```text
provider_billing_usd
cpu_ms / gpu_ms / peak_memory_bytes / energy_or_thermal_proxy
media_uploaded_bytes / egress_bytes
vector_bytes + metadata_bytes
p50/p95 latency and queue wait
cache_hit_rate
```

Use `max_cost_usd` only when a current quote exists. Local-only runs need a
resource budget (time, memory, queue, storage, or energy proxy), not a fake
zero-dollar guarantee. Unknown pricing or usage should trigger
`NEEDS_APPROVAL`, as the provider memo recommends, rather than being silently
treated as zero.

### 5.2 The illustrative policy is internally contradictory

The provider memo's example policy lists:

```json
"allowed_provider_families": ["local", "deepseek", "gemini"],
"media_policy": "local-only",
"allow_cloud": false
```

This is a direct contradiction. DeepSeek and Gemini are cloud paths in the
memo's own role matrix; allowing their family while denying cloud transfer
cannot produce a valid dispatch. A cloud provider key being configured does
not change the media policy.

**Minimal correction — RECOMMENDATION.** Resolve privacy before provider
selection:

- `local-only` filters the eligible set to providers proven to execute without
  media, frame, transcript, or prompt egress;
- `approved-cloud-transfer` names allowed provider family, data class,
  retention, region/tenant policy, and consent state before a cloud adapter is
  eligible;
- if no provider satisfies the policy, return an explicit no-provider or
  `ESCALATED` result.

Do not retain a cloud family in an allowed set merely to have a fallback that
the privacy policy forbids. A local adapter that downloads weights or emits
telemetry also needs egress observation; “local” is not proof of zero egress.

### 5.3 Cloud fallback changes the evidence contract

The provider memo correctly says that a native-video failure falling back to
0.5 FPS frames must become `sampled-frame` with a manifest and lower coverage.
The same rule needs to apply to all cost/profile changes: local-to-cloud,
full-window-to-top-K, audio-included-to-audio-absent, or high-resolution-to-
low-resolution fallback. The fallback must not retain the original provider,
input mode, coverage, cost, or evidence claims.

## 6. Contradictions and simplifications matrix

| Severity | Cross-memo contradiction or hidden assumption | Required simplification / gate |
|---|---|---|
| Blocker | `03` requires complete vector-space identity; `05`'s normalized response has no vector-space/metric/dimension contract. | Typed embedding result with `space_id`, vector metadata, and compatibility status. |
| Blocker | `05` policy allows cloud families while `media_policy` is `local-only`. | Privacy policy filters eligible providers before cost/priority resolution. |
| High | `03` treats provider roles as embedding-capable; `05` mixes embedding, observation, transcription, and rerank. | Separate provider family from capability role and use typed operation contracts. |
| High | `04` point ID uses encoder/vector revisions; `03` uses content-addressed `space_id`; `05` says vector revision/namespace. | Canonicalize source, catalog, segment, space, run, point, and physical-index revisions. |
| High | `04` recommends retrieval-time fusion; `03` permits provider multimodal fusion; `05` has generic rerank. | Fusion/rerank lives outside provider evidence; fused vectors are optional separate spaces. |
| High | `05` has shared sampling fields and `include_audio: true` across native/sampled modes. | Tagged input-mode contracts with per-modality supplied/processed/evidenced state. |
| Medium | RRF avoids score normalization but still depends on `k`, weights, candidate depth, missingness, and join coverage. | Log and benchmark the complete fusion policy, not just the formula. |
| Medium | Local is described as cheap while runtime quality/resource/egress is unmeasured. | Measure billing and local resource units separately; keep profiles reversible. |
| Medium | Research labels differ (`EVIDENCE`/`OBSERVED`/`UNVERIFIED`) and could leak into the four project classes. | Keep research labels in notes; map media outputs only to the approved four classes. |
| Medium | Query-aware LLM decomposition is an optional expensive dependency but reads like a normal route. | Explicit route revision, privacy/cost gate, fixed-policy fallback, offline comparison. |

## 7. Minimum cross-memo contract to freeze

The following is the smallest coherent boundary suggested by the three memos.
It is a **RECOMMENDATION**, not an implementation specification.

### Freeze as invariants

- Canonical source identity, source revision/hash, and catalog/segment revision
  are independent of provider IDs, paths, titles, and ANN point IDs.
- Semantic windows are candidate evidence with an explicit precision label;
  deterministic frame/PTS refinement is a separate local/source operation.
- Provider family, capability role, model revision, and vector `space_id` are
  distinct fields.
- Every ANN vector is bound to a content-addressed space manifest and an
  explicit query-to-index modality pair. Dimension equality is necessary, never
  sufficient.
- Embedding, observation, transcription, retrieval fusion, reranking, and
  deterministic validation have typed contracts, even if a shared trace
  envelope carries them.
- Retrieval fusion joins canonical segment IDs, preserves per-modality
  missingness/ranks/scores, and records a versioned policy.
- Metadata/provenance is authoritative; the vector store is an index with
  minimal filter payload and no duplicate/source truth.
- Reindexing is side by side with coverage reconciliation, verified pointer
  cutover, rollback, and source preservation.
- `local-only` is a hard egress policy. Cloud fallback requires explicit
  consent/data-class/retention policy and produces a newly labelled evidence
  record.
- All claims and outputs retain the distinction between `MEASURED`, `MATCHED`,
  `VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`.

### Keep reversible until benchmark/probe evidence exists

- Qwen3-VL-Embedding 2B/8B or another local checkpoint; its dimensions,
  runtime, license, temporal coverage, and cross-modal geometry.
- DeepSeek and Gemini model IDs, endpoint/API revisions, native-video/audio
  support, FPS/limits, pricing, retention, and quotas.
- Fused versus independent modality vectors and any provider-side fused path.
- RRF constants, modality weights, weighted-score calibration, query-aware
  anchors, decomposition, and reranking models.
- Segmentation/window duration, overlap, sampling FPS, resolution, and audio
  inclusion policy.
- Vector database, ANN settings, alias implementation, and local/cloud
  deployment topology.
- Numeric cost ceilings and profile labels until archive-slice resource and
  retrieval measurements exist.

### Do not infer from the current memos

- That any named model currently exposes the listed modality matrix or shares a
  text/image/video vector space.
- That native video samples every frame, includes audio, or returns measured
  temporal boundaries.
- That `confidence`, cosine similarity, RRF rank, or a provider score is a
  probability of relevance or editorial usefulness.
- That local processing is free, deterministic, fast, or zero-egress without a
  local run and an observable network policy.
- That a populated vector collection is complete, reindex-safe, or consistent
  with metadata without a run ledger and coverage reconciliation.

## 8. Benchmark and capability gates required to resolve the critique

Before any provider or representation is frozen, the same consented archive
slice and versioned judgment set should compare, at minimum:

1. independent modality vectors with fixed-policy RRF;
2. calibrated weighted fusion;
3. optional fused segment vectors;
4. query-aware routing with deterministic fallback; and
5. lexical transcript retrieval for exact spoken phrases.

For every run, persist `catalog_revision`, `space_id`/encoder revision,
provider/API revision, input mode and manifests, fusion/parser policy,
duplicate-policy revision, status, latency, storage, resource/billing usage,
and result IDs. Report per cohort and missing-modality state:

- Recall@K, MRR, nDCG@10, and zero-result/reformulation rates;
- semantic-window overlap separately from deterministic source-frame/PTS
  accuracy;
- transcript/audio recall and exact phrase behavior;
- duplicate/source mapping and result diversity;
- p50/p95 search and indexing latency, queue wait, storage, and resource cost;
- malformed/partial/timeout/retry/fallback behavior; and
- privacy/egress compliance and cache correctness.

No current memo supplies these benchmark outputs. The acceptance claims remain
`UNVERIFIED` until they are measured on the actual archive and query cohorts.

## 9. Exact source ledger used by the reviewed memos

These are the exact paths/revisions named in the three reviewed memos. They are
included so a future audit can reproduce the evidence boundary; they are not a
claim that the referenced runtime behavior was executed in this critique.

| Exact source path(s) | Revision named by the memos | Boundary challenged here |
|---|---|---|
| `docs/research/pre-astra/03-local-embeddings.md` | Workspace memo; report SHA recorded inside memo as `c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af` | Capability manifest, space identity, modality matrix, semantic-window boundary, side-by-side reindexing. |
| `docs/research/pre-astra/04-multimodal-retrieval.md` | Workspace memo; source revisions listed below | Retrieval unit, independent/fused vectors, RRF/weighted/routed fusion, duplicate policy, metadata/vector DB boundary. |
| `docs/research/pre-astra/05-provider-layer.md` | Workspace memo; source revisions listed below | Provider request/response, native versus sampled input, audio path, runtime policy, cost/privacy/cache, capability gates. |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` | Report SHA as recorded in `03-local-embeddings.md`: `c789a924c618ec47651cfd79bac1117c3609d26bc751d5e16bd756ce35c4e3af` | Project evidence classes and report hypotheses that remain unverified. |
| `reference-pack/multi_modal_video_search/NOTES.md`; `external/multi_modal_video_search/README.md`; `external/multi_modal_video_search/src/search_client.py`; `external/multi_modal_video_search/src/mongodb_client.py`; `external/multi_modal_video_search/src/bedrock_client.py` | `9f6dc2edf20e11f40486b31b89aefe83778a633f` | Static separate-modality storage, RRF/weighted/query-aware examples, timestamp join limitations, and provider coupling. |
| `reference-pack/twelve_labs_content_recommendation/NOTES.md`; `external/twelve_labs_content_recommendation/backend-api/ingest_videos.py`; `external/twelve_labs_content_recommendation/backend-api/app.py` | `3747cf1e88f153a0a80ce534e9a37e13435ab85a` | Fused asset scope, fixed-dimension assumptions, and destructive collection recreation hazard. |
| `reference-pack/sage/NOTES.md`; `external/sage/backend/app.py` | `fe6facc507fb7b65e806adc45224b971aca3fc1e` | Fixed two-second clip comparison and provider-specific scope assumptions. |
| `reference-pack/videoduplicatefinder/NOTES.md`; `external/videoduplicatefinder/README.md`; `external/videoduplicatefinder/VDF.CLI/Output/ResultFormatter.cs`; `external/videoduplicatefinder/VDF.Core/ViewModels/DuplicateItem.cs`; `external/videoduplicatefinder/VDF.Core/ScanEngine_AiPartial.cs` | `657605427548d37f4b49402cd57b152588671c0a` | Approximate duplicate offsets and `MATCHED` provenance boundaries. |
| `reference-pack/video_embeddings_evaluation_framework/NOTES.md`; `external/video_embeddings_evaluation_framework/temporal_action_localization/libs/utils/metrics.py` | `4efffd37bee3ba8ee75b98cd3409108570027c46` | Semantic-window tIoU/AP vocabulary; no frame/PTS accuracy implication. |
| `prototypes/google-video-analyzer/PHASE_0_RESEARCH_NOTE.md`; `prototypes/google-video-analyzer/api.ts`; `prototypes/google-video-analyzer/functions.ts`; `prototypes/google-video-analyzer/modes.ts` | Workspace snapshot; revision not recorded in the reviewed memo | Static Gemini Files upload/polling shape and `gemini-2.5-flash` literal only; runtime behavior remains unobserved. |

## Decision status

**RECOMMENDATION — proceed to architecture audit only after the boundary fixes
are accepted.** The memos support a provider-neutral, provenance-first
architecture, but they do not yet define a complete embedding contract or a
consistent policy resolver. No provider/model/API, fused representation, cost
tier, or cloud fallback should be frozen from the current prose.

**NOT_OBSERVED / UNVERIFIED:** no local checkpoint, cloud request, provider
capability probe, vector index, archive benchmark, cost measurement, native
sampling trace, or zero-egress run was performed for this cross-critique.
