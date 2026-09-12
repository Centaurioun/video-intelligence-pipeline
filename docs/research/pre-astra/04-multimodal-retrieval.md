# Pre-ASTRA Research — Multimodal Retrieval

**Stream:** D — multimodal retrieval and storage boundary
**Status:** Phase 0.5 research input; not an implementation specification
**Scope:** representation choice, modality fusion, query contracts, metadata filters, duplicate handling, and the metadata/vector database boundary
**Repository rule:** this document is the only workspace file changed by this stream.

## Decision posture

The current recommendation is **modality-specific segment/window vectors as the retrieval baseline, with an optional fused vector as a separately benchmarked coarse-retrieval path**. This is a reversible recommendation, not a provider or model commitment.

The baseline should preserve the three signals independently:

- visual: what appears on screen and what actions/compositions are visible;
- audio: non-speech sound, music, and ambience; and
- transcript: spoken language and dialogue.

The result ranker can then compare fixed-weight, calibrated weighted fusion, and RRF without re-indexing. A fused vector remains useful as a lower-cost candidate path if it wins an offline comparison for the relevant query cohort. Neither path is sufficient by itself for canonical identity, duplicate provenance, metadata filtering, or frame-accurate editing.

## Reading and evidence policy

The `reference-pack/` notes were read first. The ignored `external/` checkouts were opened only for three recorded gaps: exact fusion formulas and join keys, the fused-asset embedding contract, and duplicate-match flags/offset behavior. No provider request, media scan, embedding job, vector database query, or benchmark was run.

Labels in this document are deliberately separate:

- **EVIDENCE** — a claim directly supported by the pinned local source or by the preserved v1.0 report. Static source evidence is not runtime validation.
- **INFERENCE** — a design implication derived from that evidence and the project's stated constraints.
- **UNVERIFIED** — a quality, cost, latency, compatibility, or operational claim that has not been measured in this workspace.
- **RECOMMENDATION** — a proposed, reversible design or experiment for the architecture audit.

The pipeline's data records still need the four project evidence classes from the report: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, and `EDITORIAL_INFERENCE`. The labels above describe this research argument; they must not replace evidence classes on media or model outputs.

## Evidence ledger

| Topic | Evidence | Interpretation boundary |
|---|---|---|
| Independent modality vectors | `reference-pack/multi_modal_video_search/NOTES.md` records three timestamped modality collections and its analyzed commit `9f6dc2edf20e11f40486b31b89aefe83778a633f`; the pinned `external/multi_modal_video_search/README.md` describes separate visual, audio, and transcription vectors and explicitly lists the 3x storage/three-search tradeoff (lines 29–55). | Architecture pattern only; the README's quality/performance claims are not measured here. |
| Fusion implementations | `external/multi_modal_video_search/src/search_client.py` at `9f6dc2edf20e11f40486b31b89aefe83778a633f` implements RRF, weighted score fusion, and anchor-softmax routing (lines 267–386 and 388–459). | Implementation evidence for formulas and fields, not evidence that one method wins on this archive. |
| Fused vector path | `reference-pack/twelve_labs_content_recommendation/NOTES.md` pins commit `3747cf1e88f153a0a80ce534e9a37e13435ab85a`; `external/twelve_labs_content_recommendation/backend-api/ingest_videos.py` requests asset-scope `fused_embedding` and extracts one asset vector (lines 331–383). | Demonstrates a low-complexity fused-asset path; it is not segment retrieval and has no timing evidence. |
| Segment/window identity | The v1.0 report proposes clip-level embeddings, timestamps, 2–6 second motion-aware windows, 20–30% overlap, and a separate SQLite metadata store (`Video_Intelligence_Pipeline_Raporu_v1.0.md`, sections 9–12). | Preserved report hypotheses, not approved settings or measured recall. |
| Duplicate evidence | `reference-pack/videoduplicatefinder/NOTES.md` pins `657605427548d37f4b49402cd57b152588671c0a`; its pinned README documents exact/near/partial matching, visual confirmation, and optional AI matching. The external source records flags and rounded partial offsets in `VDF.CLI/Output/ResultFormatter.cs` and `VDF.Core/ViewModels/DuplicateItem.cs` at that SHA. | Duplicate relationships are `MATCHED` evidence and approximate offsets, not semantic relevance or frame-accurate cuts. |
| Temporal evaluation | `reference-pack/video_embeddings_evaluation_framework/NOTES.md` pins `4efffd37bee3ba8ee75b98cd3409108570027c46`; its source metrics evaluate tIoU/AP over semantic intervals. | Useful benchmark vocabulary; it does not certify PTS/frame accuracy or end-user retrieval quality. |
| Video-to-video comparison | `reference-pack/sage/NOTES.md` pins `fe6facc507fb7b65e806adc45224b971aca3fc1e` and documents fixed two-second clip comparison and paired timelines. | A comparison UX/reference, not evidence for a fixed two-second production policy or robust archive alignment. |

## 1. Retrieval unit and canonical identity

### Evidence

The report's target is finding a 2–5 second usable shot in a large archive, and its proposed local flow is `VDF → FFmpeg → local multimodal embedding → local vector DB`. It also warns that semantic model timestamps are not frame-accurate cut points (`Video_Intelligence_Pipeline_Raporu_v1.0.md`, sections 2–4). The multi-modal reference groups modality vectors by timestamped segment, while SAGE demonstrates fixed clip intervals but not a canonical archive identity.

### Recommendation

Use a **canonical segment/window** as the retrieval unit, not a whole asset and not a provider result row. A segment record should carry at least:

- `segment_id`, `video_id`, `canonical_video_id`, and source revision/content hash;
- semantic `start_sec`/`end_sec`, segmentation method, overlap/window revision, and `precision = semantic-window` until deterministic refinement exists;
- source path or stable source locator, file hash, capture/import run, and technical media facts from `ffprobe` as `MEASURED` values;
- modality availability and the vector reference(s) for each model/encoder revision;
- transcript span references and language; and
- duplicate-group/relationship references, if a `MATCHED` run found them.

The vector point ID must not be a title, display name, or path alone. The content-recommendation example uses a stable-looking point ID derived from an S3 key and stores one fused asset vector, but the curated notes explicitly flag path/content identity, missing timing, and asset-only scope as limitations.

### Inference

This identity lets the same segment be returned by visual, audio, transcript, image, or video search and makes the fusion join deterministic. It also allows the model/embedding revision to change without overwriting the canonical segment or its provenance.

## 2. Single fused vector vs modality-specific vectors

### Evidence

The fused-asset reference requests `embedding_option: ["fused_embedding"]` and `embedding_scope: ["asset"]` in `external/twelve_labs_content_recommendation/backend-api/ingest_videos.py` at `3747cf1e88f153a0a80ce534e9a37e13435ab85a` (lines 331–343), then stores one 512-dimensional vector in Qdrant. The source's `app.py` treats a vector-size mismatch as requiring re-embedding (lines 193–250). This is a compact vector search flow, but its curated notes state that it does not persist clip/window vectors or reliable timing.

The multi-vector reference's README at commit `9f6dc2edf20e11f40486b31b89aefe83778a633f` states that separate vectors permit search-time modality weighting without re-indexing, while costing three vector searches and about three times the vector storage in that implementation (`external/multi_modal_video_search/README.md`, lines 29–55). It also keeps one document per modality with shared `video_id`, segment ID, and start/end fields (`external/multi_modal_video_search/src/mongodb_client.py`, lines 62–107).

### Trade-off matrix

| Option | Strengths | Failure modes / costs | Status |
|---|---|---|---|
| One fused vector per asset | Small storage and simple ANN query; one score space. | Asset-level pooling loses temporal localization; query cannot emphasize transcript or audio independently; provider/model fusion is opaque; modality failures can be hidden. | **EVIDENCE:** observed in the reference. **RECOMMENDATION:** benchmark only, not the sole archive representation. |
| One fused vector per segment/window | Lower query complexity than three searches while retaining temporal units; can support text/image/video if one encoder contract is valid. | Still fixes modality mixing at index time; difficult to debug; a missing/weak modality can contaminate the fused vector; model revision requires a new vector namespace. | **RECOMMENDATION:** optional coarse path, must be compared against independent vectors. |
| Separate visual/audio/transcript vectors per segment/window | Query-time weighting, modality diagnostics, missing-modality fallback, and different retrieval contracts. | More storage, more ANN calls, join/fusion complexity, and potentially higher p95 latency. | **RECOMMENDATION:** default benchmark baseline. |
| Hybrid: independent vectors plus optional fused vector | Independent vectors preserve recall/debuggability; fused vector can cheaply produce a first candidate pool. | Highest storage and indexing complexity; duplicate candidates must be joined before final ranking. | **RECOMMENDATION:** only after the two simpler baselines are measured. |

### Recommendation

For Phase 0.5, keep **one vector namespace per modality per segment/window and model revision**. Add a fused namespace only as an explicit experiment, not as an implicit replacement. A vector may be omitted when a modality is unavailable; the absence must be represented in metadata rather than as a synthetic zero vector.

No provider, dimension, or embedding model is frozen here. The report's Qwen, TwelveLabs, DeepSeek, and Gemini references are candidate roles for a benchmark, not settled dependencies.

## 3. Modality semantics and fusion

### Modality contracts

The following contracts are conceptual and provider-neutral. Each produced embedding must include `encoder_id`, `encoder_revision`, `vector_dim`, `normalization`, `created_at`, `source_segment_id`, and the evidence/provenance fields needed to reproduce it.

| Modality | Index input | Best-supported intent | Required provenance | Do not infer |
|---|---|---|---|---|
| `visual` | Frames or a video window sampled from the source/proxy, with sampling times retained. | People, objects, pose/action, scene, composition, camera motion, crop suitability candidates. | Source revision, sampled frame times, proxy/original relation, model revision, window bounds. | A semantic match is not proof of a frame-accurate edit point or editorial quality. |
| `audio` | Audio from the same window, with track/channel and sample-rate metadata. | Music, applause, ambience, sound effects, non-speech events. | Track identity, extraction settings, audio interval, silence/availability status, model revision. | Audio similarity alone is not proof that the visible action matches. |
| `transcript` | Whisper or equivalent timestamped transcript spans, plus normalized text. | Spoken phrases, dialogue, instructor wording, language-aware search. | ASR model/revision, language, span start/end, confidence, diarization state if present. | Transcript timestamps are not PTS/frame boundaries; ASR confidence is not relevance. |
| `fused` (optional) | A provider/model-defined combination of visual/audio/transcript for one window. | Coarse multimodal candidate recall when one encoder contract supports all query types. | Component availability, fusion/model revision, inputs included, sampling map. | A fused score cannot explain which modality caused a hit unless component scores are retained. |

The report's local transcript example (`start`, `end`, `text`) is a useful minimum shape, but the final contract also needs ASR provenance and explicit timestamp precision. OCR, face identity, and editorial scores are separate concerns; they must not be silently folded into the transcript or visual vector contract.

### Query contracts

Every query should be normalized into a stable request record before retrieval:

```text
query_id
raw_input / language
query_kind: text | image | video | transcript
optional_text_hint
optional_source_locator + content_hash
optional_video_window + timestamp_precision
metadata_filters
requested_modalities
fusion_policy + weights_origin
encoder/model revisions
top_k_per_modality + final_k
```

The following are the required input boundaries:

| Query kind | Contract | Retrieval behavior |
|---|---|---|
| Text → video | Raw user text, language, and optional parsed metadata filters. Keep the original string and parser revision. | Embed into requested modality spaces, or decompose into visual/audio/transcript subqueries. Preserve lexical terms for exact names, spoken phrases, and later explainability. |
| Image → video | Immutable image bytes or source hash, decode/resize/color transform record, optional text hint, and encoder revision. | Query the visual (or explicitly multimodal) space. Do not fabricate audio/transcript evidence for an image-only query. |
| Video → video | Source identity, selected source window, sampling times, audio inclusion, transcript inclusion, and whether the source is an original or derived clip. | Search visual/audio/transcript independently where available; preserve the source window for duplicate/original mapping. Semantic similarity is not a duplicate verdict. |
| Transcript → video | Raw phrase or timestamped transcript span, language, ASR provenance if the input came from a media file, and lexical-normalization revision. | Search transcript vectors and lexical transcript fields first; optionally add visual/audio only when the user asks for mixed evidence. |

Text and transcript are related but not identical: a transcript query usually needs lexical exactness and language handling, while a free-text intent query may be decomposed across modalities. A query parser may propose filters or weights, but it must not silently convert editorial adjectives into measured metadata.

### Fusion methods

#### RRF

The pinned multi-modal implementation documents and executes:

```text
RRF(d) = Σ_m w_m / (k + rank_m(d))
```

with `k = 60` in `external/multi_modal_video_search/src/search_client.py` at `9f6dc2edf20e11f40486b31b89aefe83778a633f` (lines 54–75 and 267–328). It joins results by `(video_id, start_time)` in the sample (lines 283–308); our join key must instead be the canonical `segment_id`/window revision because timestamps alone can collide or shift.

**Inference:** RRF is the safest first fusion experiment when modality scores come from different distributions or encoders. It uses rank agreement without requiring score calibration, but it does not prove relevance and its `w_m` values still need evaluation.

#### Weighted score fusion

The same source implements:

```text
Weighted(d) = Σ_m normalized_weight_m × sim_m(d)
```

(`external/multi_modal_video_search/src/search_client.py`, lines 330–386; the README formula is at lines 103–122). This is useful when each modality score is known to be comparable after calibration. Raw cosine scores from independent models must not be summed merely because they share a numeric range.

**Recommendation:** test weighted fusion only with a documented normalization and calibration set. Keep per-modality raw scores and ranks in the result for audit; do not expose a weighted score as a probability.

#### Query-aware routing

The sample computes cosine similarity from the query embedding to visual, audio, and transcription anchor embeddings, then applies a temperature-scaled softmax (`external/multi_modal_video_search/src/search_client.py`, lines 117–163 and 388–459; README lines 144–201). Its query decomposition path also asks an LLM for modality-specific subqueries (`external/multi_modal_video_search/src/bedrock_client.py`, lines 462–610).

**Unverified:** the anchor prompts, temperature, and LLM decomposition have not been evaluated on this archive. The sample falls back to the original query when decomposition fails, which is operationally useful but does not establish quality.

**Recommendation:** query-aware routing is an experiment after fixed-weight RRF. Log the original query, subqueries, weights, anchor similarities, parser/model revision, and fallback reason. Cap the minimum weight for modalities explicitly requested by the user; allow an all-visual or transcript-only mode when the query contract requires it. If routing fails, fall back deterministically to the benchmarked fixed policy.

### Fusion result contract

Every candidate result should expose:

- canonical segment/window ID and source/canonical IDs;
- per-modality rank and raw similarity, including missing modality state;
- fusion policy, weights, normalization/calibration revision, and final rank;
- metadata-filter decisions and any rejected-filter reason;
- duplicate relationship/group and applied diversity/penalty action; and
- timestamp precision and links to the source/proxy evidence.

The sample's `confidence_score = max(modality_scores)` is not a calibrated confidence measure. Retain raw scores for diagnostics and name any user-facing field `fusion_score` or `rank_score` unless a separate calibration experiment supports probabilistic language.

## 4. Metadata filters and lexical anchors

### Evidence

The v1.0 report lists client, city, discipline, orientation, and date as metadata signals (`Video_Intelligence_Pipeline_Raporu_v1.0.md`, section 35). The multi-modal persistence reference passes a `video_id` filter inside each vector search (`external/multi_modal_video_search/src/mongodb_client.py` at `9f6dc2edf20e11f40486b31b89aefe83778a633f`, lines 148–211). The content recommendation example stores provider/path-oriented payload fields beside the vector, but the curated notes identify their identity and timing limitations.

### Recommendation

Apply deterministic, user-requested filters before or inside ANN retrieval when the vector backend supports them. Candidate metadata should include only the fields needed for filtering and hydration, for example:

- `canonical_video_id`, source revision/hash, segment/window revision;
- media type, orientation, width/height, duration bucket, capture/import date;
- project/client/discipline/location only when measured or explicitly curated;
- language and availability flags for audio/transcript/visual;
- quality/QC state, rights/retention state, and review state; and
- duplicate group/relationship state where a query explicitly asks for originals, derived clips, or unique footage.

Keep the canonical metadata and provenance in the metadata DB. Denormalize a small, versioned filter payload into vector records for pre-filtering, then hydrate and re-check the canonical row before returning a result. A stale or missing filter payload must fail closed for restrictive filters rather than silently broaden the result set.

Use lexical transcript fields alongside transcript vectors for exact spoken phrases, names, and rare terms. Do not force metadata adjectives such as “energetic” or “strong hook” into hard filters unless an approved measurement or editorial label exists.

## 5. Duplicate relationships and penalties

### Evidence

VDF documents a separate duplicate/partial phase: audio fingerprint candidates are visually confirmed by default, and the output includes a partial clip offset (`external/videoduplicatefinder/README.md` at `657605427548d37f4b49402cd57b152588671c0a`, lines 17–34). Its optional AI path adds transformed/visual partial matches and requires multiple consistent sampled hits (`README.md`, lines 38–54). The pinned source writes `GroupId`, similarity, flags, and a rounded integer-second `PartialClipOffset` in `external/videoduplicatefinder/VDF.CLI/Output/ResultFormatter.cs` at that SHA (lines 45–69); `VDF.Core/ViewModels/DuplicateItem.cs` labels the offset as the source position and exposes `AiMatched` (lines 173–190). The source's dense matching code calculates a median sampled offset and rounds it to seconds in `VDF.Core/ScanEngine_AiPartial.cs` (lines 274–325).

### Inference

Duplicate detection is a provenance graph, not a modality score and not a reason to discard source media. Exact copies, transformed copies, partial clips, and merely similar takes should remain distinct relationships. VDF's group ID is run-scoped evidence; it is not by itself a stable canonical ID.

### Recommendation: metadata shape

Persist duplicate observations separately from retrieval vectors:

```text
duplicate_observation_id
run_id + settings/model revision
source_video_id / target_video_id
relationship: exact | near | transformed | partial | similar-take | unknown
similarity + method flags
partial_source_offset_sec
offset_precision: rounded-second | semantic | measured-PTS | NOT_OBSERVED
evidence_class: MATCHED
review_state: unreviewed | accepted | rejected | ambiguous
```

Do not automatically canonicalize or delete a file from a vector hit. Preserve all source media and retain an explicit `canonical_video_id` only after a reviewable provenance policy has accepted the relationship.

### Recommendation: result diversity and penalty policy

Avoid an arbitrary additive penalty while fusion is still being calibrated. Use a two-stage policy:

1. Retrieve and fuse candidates by semantic relevance.
2. Apply a configurable duplicate/diversity policy at presentation time: collapse exact duplicates by accepted canonical group, cap repeated members of a group on the first page, and provide “show variants/duplicates” to expand them.

For ordinary scene search, an accepted derived partial clip may receive a small, benchmarked demotion behind its canonical source. For an explicit “find the original source” or “find similar exports” query, that penalty must be disabled or reversed. An ambiguous or unreviewed match must not be penalized as if it were a confirmed duplicate.

If a numeric score is eventually needed, model it as a post-fusion rank action with versioned parameters (`duplicate_policy_revision`), not as hidden changes to modality scores. Evaluate both ranking quality and duplicate/source recall.

## 6. SQLite/metadata DB vs vector DB boundary

### Evidence

The v1.0 report explicitly proposes SQLite tables for videos, segments, duplicates, transcripts, analyses, and edit history, while stating that the vector DB should be used for embedding/search (`Video_Intelligence_Pipeline_Raporu_v1.0.md`, section 11). The multi-modal sample stores shared segment fields in each modality collection and separately stores video fingerprints in a dedicated collection (`external/multi_modal_video_search/src/mongodb_client.py` at `9f6dc2edf20e11f40486b31b89aefe83778a633f`, lines 62–107 and 282–335).

### Recommendation: metadata DB is authoritative

SQLite (or a deliberately selected local metadata store) should own:

- immutable source identity, content hash, path/locator, import/revision state;
- measured media metadata, source/proxy relationship, and timestamp/timebase facts;
- canonical video and segment/window records, segmentation revision, and modality availability;
- transcript spans, ASR provenance, and lexical-search fields;
- duplicate observations, accepted canonical relationships, review state, and source-preservation policy;
- embedding-run records: provider/model/encoder revision, settings digest, vector namespace, status, error, and point ID;
- query logs, judgments, evaluation results, and ranking-policy revisions; and
- analysis/editorial records with their correct evidence class.

The metadata DB is the system of record for joins, audit, resume/idempotency, filters, and reindex bookkeeping. It must not store only a provider video ID or path and call that provenance.

### Recommendation: vector DB is an index, not the source of truth

The vector store should own ANN-optimized vector payloads and the minimum filterable fields needed to narrow a search. A point should reference, rather than redefine, the canonical record:

```text
point_id = (segment_id, modality, encoder_revision, vector_revision)
vector = embedding
payload = {segment_id, canonical_video_id, modality, revision, filter_digest}
```

Do not rely on vector-store payloads for authoritative transcript text, duplicate decisions, source paths, retention policy, or frame/PTS claims. The search flow should be:

```text
metadata filter plan
  → vector search per requested modality/namespace
  → deterministic join by segment_id
  → RRF/weighted/query-aware fusion
  → canonical metadata hydration and duplicate/diversity policy
  → evidence-labelled result
```

If the vector DB is unavailable, the metadata DB still supports inventory, provenance, and exact metadata queries; it does not promise semantic retrieval. If the metadata DB is unavailable, vector hits must not be presented as fully provenanced archive results.

### Reindex and consistency boundary

Embedding/model changes create a new vector revision or namespace. The metadata DB records expected point counts and the exact encoder/settings digest; the vector index is populated and checked against those records before becoming searchable. A future implementation should reindex sideways and switch a logical search alias only after verification. The fused-asset example's opt-in collection recreation on vector-size mismatch is evidence of a migration risk, not an approved migration strategy.

## 7. Proposed benchmark before freezing the representation

### Evidence

The report proposes a 10-hour PoC slice, at least 50 ground-truth queries, and retrieval/duplicate/temporal metrics, but labels provider quality and target thresholds as future work (`Video_Intelligence_Pipeline_Raporu_v1.0.md`, sections 57–60). The evaluation-framework notes state that tIoU/AP measure semantic intervals and do not certify PTS/frame accuracy. No benchmark output exists in this repository.

### Recommendation

Use a fixed, versioned judgment set covering:

- visual action/scene queries;
- audio/music/ambience queries;
- exact spoken/transcript queries;
- mixed visual + spoken intent;
- text → video, image → video, video → video, and transcript → video;
- metadata-filtered queries;
- duplicate/original-source queries; and
- head, torso, and tail frequency bands when logs are available.

Compare at least these systems on the same segment catalog:

1. fused segment vector;
2. independent modality vectors + fixed-weight RRF;
3. independent modality vectors + calibrated weighted fusion; and
4. independent modality vectors + query-aware routing, with deterministic fallback.

Report per query cohort and overall:

- Recall@5/10/100, MRR, and nDCG@10;
- semantic-window tIoU or temporal overlap where labels exist;
- duplicate/source mapping accuracy and group diversity;
- zero-result and reformulation rate on held-out queries;
- indexing throughput, vector/storage footprint, and p50/p95 search latency;
- per-modality missingness and error rate; and
- human edit usefulness only as a separately labelled editorial measure.

The pinned evaluation framework's tIoU/AP machinery is benchmark-only evidence; it can inform semantic-window scoring but cannot turn a semantic timestamp into a frame cut. The v1.0 report's proposed top-10/duplicate thresholds remain **UNVERIFIED acceptance hypotheses** until this judgment set and latency budget are actually measured.

### Required experiment logs

Each run must persist the catalog revision, query-set revision, encoder/model revision, fusion policy, filter plan, duplicate-policy revision, latency, and result IDs. A score change without these run identities is not a comparable before/after result.

## 8. Decisions for the architecture audit

### Recommended to freeze for the next phase

- Canonical retrieval unit is a provenance-bearing segment/window, not an asset-only vector.
- Visual, audio, and transcript evidence remain independently addressable.
- Semantic windows and deterministic frame/PTS refinement remain separate.
- Metadata DB is authoritative; vector DB is an ANN index/cache with a minimal filter payload.
- Duplicate matching is a non-destructive, reviewable `MATCHED` provenance graph, not an automatic delete or silent ranking rewrite.
- All modality/fusion/model changes require a versioned judgment-set run and latency/storage measurements before adoption.

### Keep reversible and benchmark first

- One fused segment vector versus independent modality vectors.
- RRF constant and modality weights.
- Weighted-score normalization/calibration method.
- Query-aware anchors, temperature, or LLM query decomposition.
- Segment duration/overlap and sampling policy.
- Vector DB product, index settings, and local/cloud deployment.
- Whether an optional fused vector is worth its additional storage.

### Explicitly do not build yet

- A provider-specific production schema or mandatory TwelveLabs/Bedrock/Qwen dependency.
- A vector-only database that owns provenance or duplicate truth.
- Automatic duplicate deletion or irreversible canonicalization.
- Frame-accurate editing based solely on semantic/vector timestamps.
- Query-aware LLM routing without logged fallbacks and an offline comparison.
- Editorial scoring folded into semantic retrieval without labelled judgments.

## 9. Source ledger and exact revisions

The following are the primary local evidence paths used for this stream. The SHA is the exact analyzed checkout revision; all are read-only research inputs.

| Source | Exact revision | Use in this document |
|---|---|---|
| `reference-pack/multi_modal_video_search/NOTES.md`; `external/multi_modal_video_search/README.md`; `external/multi_modal_video_search/src/search_client.py`; `external/multi_modal_video_search/src/mongodb_client.py`; `external/multi_modal_video_search/src/bedrock_client.py` | `9f6dc2edf20e11f40486b31b89aefe83778a633f` | Separate modality vectors, RRF, weighted fusion, query-aware anchors/decomposition, segment fields, and filter shape. |
| `reference-pack/twelve_labs_content_recommendation/NOTES.md`; `external/twelve_labs_content_recommendation/backend-api/ingest_videos.py`; `external/twelve_labs_content_recommendation/backend-api/app.py` | `3747cf1e88f153a0a80ce534e9a37e13435ab85a` | Fused asset vector, asset scope, vector-size compatibility, and limitations of a single asset vector. |
| `reference-pack/videoduplicatefinder/NOTES.md`; `external/videoduplicatefinder/README.md`; `external/videoduplicatefinder/VDF.CLI/Output/ResultFormatter.cs`; `external/videoduplicatefinder/VDF.Core/ViewModels/DuplicateItem.cs`; `external/videoduplicatefinder/VDF.Core/ScanEngine_AiPartial.cs` | `657605427548d37f4b49402cd57b152588671c0a` | Duplicate/partial relationships, visual confirmation, AI flags, and rounded sampled offsets. |
| `reference-pack/video_embeddings_evaluation_framework/NOTES.md`; `external/video_embeddings_evaluation_framework/temporal_action_localization/libs/utils/metrics.py` | `4efffd37bee3ba8ee75b98cd3409108570027c46` | Semantic-window tIoU/AP evaluation boundary; no frame-accuracy claim. |
| `reference-pack/sage/NOTES.md` | `fe6facc507fb7b65e806adc45224b971aca3fc1e` | Clip-level temporal comparison and paired-timeline concept, with fixed-window limitations. |
| `Video_Intelligence_Pipeline_Raporu_v1.0.md` | Workspace report; commit SHA not recorded in this audit | Existing project hypotheses for segment strategy, SQLite/vector boundary, query modes, duplicate penalty, and benchmark scope. |

The reference pack intentionally marks several sources map-only and records license/reuse limitations. This document reuses concepts as research evidence; it does not authorize source-code copying or third-party runtime dependencies.

## 10. Open questions and evidence gaps

- Does independent modality retrieval improve Recall@10/nDCG enough to justify storage and p95 latency on the project's actual archive?
- Are visual, audio, and transcript vectors produced in comparable segment windows, or do provider-specific segmentation rules require alignment in the metadata DB?
- Which exact spoken-phrase queries need lexical transcript retrieval in addition to transcript vectors?
- What duplicate policy best balances source diversity with “find the original” tasks, and how often are VDF relationships ambiguous on dance footage?
- What metadata filters are measured, user-curated, or editorial inference, and which must be visible as such in the UI?
- What local vector engine and index settings meet the p95 budget without making metadata/vector consistency fragile?

Until these are answered by the benchmark, representation and fusion choices remain **UNVERIFIED**, and no production implementation is authorized by this research note.
