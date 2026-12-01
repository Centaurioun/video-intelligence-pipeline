# EmbeddingGemma 2 + MediaPipe + agentic visual RAG — capability reuse report

**2026-12-01 | Documentation only | Proposed research and product opportunities.** Review anchors: canonical VIP `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`, spike `78a34995af8521955924200ae314b7d474107b02`, Cookbook `39627b14abf983c1493770e7ac93e6dec83e6731`. Sources are indexed in [SOURCES.md](SOURCES.md). The Owner requested comprehensive re-evaluation of the conversation, more examples and preservation of relevant notebooks, not unconditional adoption. This report builds on the current approved product direction; it does not reopen editing or replace the core design.

## 1. Executive conclusion and corrections to earlier discussions

The best approach is not to install every Google demo. Extract **methods, data contracts, source-code patterns and testable capabilities** from the notebooks. Retain one shared local retrieval core; Codex, Claude or another supported AI client is the reasoning/research layer. EmbeddingGemma 2 (EG2, `google/embeddinggemma-2`) is a 740M embedding model, not Gemini Embedding 2 (cloud), not a generative Gemma 4 VLM, and not a ballet classifier. Google's model card describes a 768-dimensional common representation for text, images, audio and video. Shared dimensionality does not prove cross-modal retrieval parity for our media. Its generative ancestry does not make it able to output captions, polygons or free-text answers. Use separately capable tools for those functions; the product does not require a new generative model.

The Owner prefers EG2 over continuing the SigLIP 2 route, based on exploratory experience. Retain the historical comparison and prior Gate status; there is no independently labeled proof of universal superiority. MediaPipe supplies supporting pose geometry, not definitive motion labels. A learned representation ranks candidates; a qualified visual reviewer can examine supporting frames; human decisions and exact PTS are distinct from either. Replace Google demo generation with existing supported AI clients where capability, permissions and account limits permit. Local MCP does not mean remote AI inference is local.

Three options considered: **A**, single dense search with current EG2 only (lowest complexity, essential offline baseline but limited iterative semantics); **B**, EG2 + existing MediaPipe + bounded retrieval/evidence tools + existing agent (recommended as staged continuation of already approved architecture); **C**, all-new multimodal model, cloud vector system, ADK and generative Gemma stack (unnecessary duplication and disclosure/migration risks). **D**, specialized fine-tuned EG2 as isolated research arm, not replacement baseline or prerequisite. Select B as product proposal, D as parallel research proposal. Preserve A as fallback and comparison; reconsider C only on measured capability gaps, not upstream example popularity.

## 2. Existing assets and actual evidence

Read [current design](../../superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), [spike model](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike/blob/78a34995af8521955924200ae314b7d474107b02/src/vip_embed_spike/model.py), [profiles](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike/blob/78a34995af8521955924200ae314b7d474107b02/src/vip_embed_spike/profiles.py), [index](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike/blob/78a34995af8521955924200ae314b7d474107b02/src/vip_embed_spike/index.py), [MR01 report](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike/blob/78a34995af8521955924200ae314b7d474107b02/docs/research/ballet/results-v1.md), [WP5](https://github.com/Centaurioun/vip-embeddinggemma2-mediapipe-spike/blob/78a34995af8521955924200ae314b7d474107b02/docs/research/ballet/wp5-training-feasibility.md). These links point to private, authorized research source, not an import or public disclosure grant.

| Finding | Evidence / boundary |
|---|---|
| Existing spike model loads local files only, MPS BF16/FP32 and rejects FP16; query uses Retrieval-query; video uses supplied ordered frames with processor sampling disabled and receipt validation | Static repository verification. Preserve existing model/processor compatibility before adding adapters. |
| CONTEXT 10s/32 frames/140 requested soft tokens/10s stride; ACTION 5s/40/140/5s; FINE 1s/32/140/1s | Static profile definitions, not optimality proof; actual retained frames and input tokens govern. |
| MR01: 5 independent local passes, 86 candidates each, bitwise-equal vectors, top-10 overlap 1.0; historical median per embedding 2.53–2.58s, elapsed per pass 470.75–492.53s | Historical reported local measurements, not rerun here or transferable to archive-scale throughput. |
| MR01: 24 parents, 216 embeddings; 16 vs 32 frames top-10 overlap 0.86; budget 280 vs 140 overlap 0.76; offset-5s 0.78; alternate phase 0.90; 16 frames produced 1,954 vs 4,258 input tokens for the two budget settings | Rank/score shifts only; no independent relevance truth, not improvements. ROI factor blocked without frozen crop rectangles. |
| 28 concepts, 112 query variants French/English/Turkish/ensemble; no accepted human relevance labels | Do not compute P@k or declare best language from unjudged ranks. |
| WP5 synthetic 32-vector, 1,538-parameter classifier/projection passed gradient and save/reload; full model training NOT_RUN | Framework feasibility only; neither useful retrieval nor embedding adaptation measured. |
| Historical canonical persistent index experiment reported ~47.69 ms median exact search at 320k rows after metadata materialization optimization | [Attempt 4 report](../../experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md); isolated experimental evidence, not EG2 production adoption. |
| Current spike LocalIndex loads all rows and metadata into Python for dot-product sorting | Small pilot simplicity; do not blindly scale it or replace optimized canonical exact search with cookbook demo storage. |

Earlier conversational ten-video counts (330 sampled frames, 288/330 MediaPipe detections, 59 contact sheets and 1,064 stored embeddings across CONTEXT/ACTION/FINE) are historical reported figures in the design, not independently rerun proof. No real media, private vectors, manifests, sample identities, credentials or provider outputs are copied here. Gate 0–2 retain M3 synthetic-ready status and recorded owner-dependent frontiers; Gate 3 M1 contracted/parked. This research pack changes no certification.

## 3. Source-by-source reuse

### 3.1 Inference and multimodal notebooks — highest direct leverage

The four EG2 notebooks are the most relevant upstream references. Inference shows retrieval/task prefixes, semantic similarity, clustering/classification and Matryoshka representation learning (MRL). Multimodal demonstrates text/image/audio/video encoding, encoder selection, configurable processing and interleaved inputs. Model overview/card describe the full common vector space, 768-dimensional output and shorter MRL representations. Selective encoder configurations trade model resources for modality support; verify parity and use distinct model/processor fingerprints rather than assuming an omitted encoder leaves all results unchanged.

**Reuse now in planning:** preserve the exact existing query prompt registry and document vs query distinction. Notebook `Retrieval-query` and model-card naming need actual loaded registry verification; never blindly change prompt strings. English visual descriptions, canonical French terms with accents, Turkish aliases/phonetic correction, and bounded alternate phrasings each get an independent query arm. Do not average by default. Preserve original user query and language. Validate every normalized finite vector and dimension, include checkpoint/processor/config/precision/prompt/normalization fingerprints; never mix incompatible representations simply because both have 768 coordinates.

Conceptual query examples (not implemented, model calls require separate authority):

```python
# Existing spike's embed_query is the reference path for text.
# Example only: inspect loaded model/processor registry before adapting.
image_vector = model.encode({"image": authorized_reference_image})
audio_vector = model.encode({"audio": authorized_audio})
# For video use existing embed_video(model, ordered_frames, token_budget)
# and exact PTS/frame receipt; no automatic resampling or seconds*FPS.
combined_query = {
    "text": "Find a group formation similar to <|image|> with one featured dancer.",
    "image": authorized_reference_image,
}
combined_vector = model.encode(combined_query)
```

The notebook demonstrates such input forms, not guaranteed VIP API parity, and interleaved placeholders/format need exact version checks. Test image-to-video and video-to-video separately, with same-source and near-duplicate leakage controls. Use current index if the reference query is compatible; otherwise create isolated benchmark index. For mixed conditions compare direct interleaving against separate image/text ranks with RRF; image resemblance alone might ignore the group constraint. Search-by-reference is a query modality, not a new storage engine.

MRL: preserve full FP32 768-vector oracle; compare 512/256/128 prefixes after renormalizing and reject zero/nonfinite. Evaluate top-K recall of exact 768 candidate set plus labeled useful-result quality and real latency/RSS. Only then decide whether shorter prefixes help candidate generation. Do not substitute reduced dimensions without a versioned representation. No automatic quantization or runtime migration.

### 3.2 Simple RAG — use the architecture, not the demo's generator

The Simple RAG notebook loads text-only EG2 and a Gemma 4 generator, uses category matching then document retrieval and illustrative threshold 0.4. That is a tutorial for handbook search. In VIP the corpus consists of source-linked candidate windows and, when available, metadata, frames, pose records and derived descriptions. Retrieve using existing dense engine; optional soft category signals; use top-K and observed relevance, not hard category routing or uncalibrated cosine threshold. Pass structured evidence to the existing authorized AI client, rather than downloading a Gemma 4 generator. Local search returns candidates even if no agent is available.

Example user intent: “Find a solo classical ballet dancer in a wide shot, performing a développé followed by a sustained balance.” Translate into multiple descriptive queries and French/Turkish aliases; retrieve candidates from CONTEXT and ACTION; group duplicates by source interval; inspect ordered frames and pose where available. A static high-leg pose alone is not a développé sequence. Return the candidate, available PTS bounds and source link, describe what was actually observed, and explain the unobserved transition if only sparse frames exist. Do not claim an absence from an incomplete corpus.

Proposed response contract (illustrative, opaque IDs, not real media):

```json
{
  "candidate_id": "fixture-c001",
  "source_id": "fixture-s001",
  "representation_id": "fixture-action-v1",
  "candidate_window": {"start_pts": 90000, "end_pts": 540000, "timebase": [1, 90000]},
  "rank_evidence": {"class": "MATCHED", "profile": "ACTION", "score": 0.62},
  "observations": [
    {"class": "VISUALLY_OBSERVED", "claim": "raised extended leg in inspected frame"},
    {"class": "MEASURED", "claim": "sampled frame PTS recorded"}
  ],
  "unobserved": ["continuous leg unfolding", "audio"],
  "assessment": {"class": "EDITORIAL_INFERENCE", "claim": "possible developpe candidate"},
  "boundary_status": "CANDIDATE_NOT_EXACT_EVENT"
}
```

This is a design illustration, not a frozen schema; the actual evidence contract governs. A score is similarity, never probability of correctness. Bind each observation to inspected frame/evidence IDs and source revision. Keep actual source paths local. Do not classify an AI's unverified statement as MEASURED.

### 3.3 Agentic Visual RAG — bounded search, not a new agent framework

The Agentic RAG notebook shows ADK agent tools, knowledge-base retrieval, trace/monitoring and Qdrant cloud; it uses FastEmbed `jinaai/jina-embeddings-v2-small-en` rather than EG2. The described Google Search fallback is not clearly present as an actual knowledge agent tool. Its lesson is tool orchestration and grounded answers; do not adopt Jina, Qdrant, ADK, Opik, API keys or cloud fallback for VIP. Existing clients are interchangeable only where supported interfaces and media access permit. Codex MCP can invoke local search; Claude or other clients may use the same approved tool surface. If a provider cannot inspect media, return structured local evidence and mark visual inspection unavailable instead of inventing results. Never assume any subscription grants unlimited API access.

Proposed bounded agent loop:
1. Parse intent, preserve original text and generate a small deduplicated query set.
2. Invoke shared-core read-only search, optionally multi-scale and lexical; merge by source-linked candidate ID.
3. Check evidence availability and choose only promising candidates for inspection.
4. Request minimum necessary cached preview/pose data through a policy gate; return unknown if denied.
5. Re-query only for a specific unmet condition; terminate when budget exhausted or no material new candidates.
6. Return source-attributed result plus reasons, observed/unobserved conditions, query/profiles used and candidate coverage limitations.

Example initial budget for design discussion: max 4 query variants, top 20 per arm, 12 unique candidate previews, at most 2 search iterations, no arbitrary filesystem/shell/network or tool self-escalation. These numbers are proposed controls, not production defaults. Same user request may be solved by one search; do not make agentic expansion mandatory. Local logs record query revision, rank/arm, model config, candidate IDs, tool status, evidence classes, elapsed time and budget, but no private content or credentials in Git. Guard against malicious OCR/caption/metadata prompt injection: data cannot issue commands or alter authority. Validate MCP tool arguments, response schemas, allowlists, size and timeout. Use read-only minimum disclosure. Preserve local fallback.

### 3.4 Newly discovered high-value hybrid search: SQLite FTS5 + RRF

[Hybrid notebook](notebooks/tutorials/Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb) implements `SQLiteHybridRAGStore`, Unicode61 FTS5, BM25 rank, dense dot product and reciprocal rank fusion with stable document IDs. It is NOT an EG2 example: uses all-MiniLM-L6-v2, random 384-vector fallback if loading fails, and a hard-coded answer fallback if generation fails. These latter two behaviors are **explicitly rejected**: missing model or failed generation must be error/NOT_OBSERVED, never synthetic scores or fabricated answer. It fetches all dense records, unlike the optimized exact VIP search; do not copy this storage loop. Preserve transactionally consistent source identity and active-row generation, use parameterized queries with bounded literal-safe FTS expressions, and test Unicode/diacritics. BM25 scores are not cosine; do not blend raw scores or treat them as comparable probabilities.

Reuse RRF as a small pure function over **ranked lists with stable candidate identities**, not full-store migration. Example formula `sum(weight_i/(k+rank_i))`. For equal weights and k=60, candidate A dense rank 1 and sparse rank 2 has ~0.03252, B dense rank 2 only ~0.01613. Illustrative, not a measured search gain. Cap arm count, deduplicate repeated query variants and apply deterministic tie policy. A candidate may appear only in dense if no metadata label exists, so sparse terms cannot become a mandatory filter. Evaluate RRF weights and k on validation; hold out independent test. Use optional lexical sidecar for known terms, title/event, alias dictionary, approved human labels and derived OCR/captions when available. Lexical exactness is not visual confirmation. Distinguish title/metadata terms from observed movement. No arbitrary model-generated SQL.

### 3.5 Image understanding and segmentation — conditional ROI evidence

The image notebook (original upload independently matched upstream blob) demonstrates multi-image prompting, OCR, object boxes, token counting and variable detail. Segmentation uses a separate generative VLM, normalized 0–1000 polygon/box outputs, plotting and JSON repair. These functions do not originate from EG2. Existing authorized AI can perform visual interpretation only if input/response capability is verified. ROI detection should first reuse local MediaPipe detections and actual image dimensions. Treat any AI box/mask as provisional model output, validate type, coordinate order, finite range, bounds, area and source frame; no invented masks through permissive JSON repair. Coordinates may refer to resized rather than original image: preserve transform and orientation. Never replace full-frame evidence by a crop.

ROI experiment: for a wide stage with small dancers, compare full-frame vs dancer ROI vs group ROI on identical PTS and fixed pre-scored rectangles. Pad boxes to preserve limbs, use coverage thresholds, retain uncertainty/occlusion, avoid identity assumptions and invalid tracking. In multi-person scenes one pose estimate cannot establish performer identity across frames. Keep source/frame/ROI IDs and versioned transforms; compare independent human judgments. Group choreography requires full-frame context. Frozen rectangles and source-native sampling are required before measuring ROI gains (MR01 factor C was blocked). Use 140/280/other supported token budgets selectively; actual processor counts, retained frames and resource use determine cost, not nominal token multiplication. Higher resolution cannot create missing information in source footage.

### 3.6 Video understanding — selected candidates, not exact movement labels

The video notebook uses generative `AutoProcessor`/`AutoModelForMultimodalLM`, not an embedding trainer. Reuse the idea of ordered visual evidence and structured follow-up questions; use existing AI client if it accepts video or multiple frames. Preserve source-native frame identities, PTS/timebase and ordered manifests; contact sheets are previews not continuous playback. A pirouette requires temporal rotation evidence, a jump requires takeoff/airborne/landing, a transition needs ordered supporting frames. Ask for exact inspected frame IDs, visible geometry, contradictions and uncertainty. Use a narrower source-native decode when needed and authorized. No model timestamps promoted to measured event boundaries. Output may recommend human playback/seek, not editing or export.

### 3.7 Audio, OCR, caption and clustering — optional sidecars

EG2 supports audio embeddings (separate encoder) in the multimodal notebook; audio understanding notebook is generative speech understanding/ASR/translation, not an EG2 speech recognizer. Separate audio semantic arm (applause, speech, music, silence as candidate signals), actual audio stream presence and observed evidence. Do not equate music similarity to tempo, beat, rhythm, audio fingerprint or speech transcript accuracy. Audio timestamps must use measured stream coordinates/alignment. Keep no-audio and no-permission states explicit. No automatic microphone recording or provider calls.

Caption/OCR examples are search enrichment, not labels. Generate only selected candidate descriptions via supported client with authority, not full-archive remote captioning. Store derived text as separate versioned sidecars referencing source, sampled frame IDs, prompt, tool/config and evidence state; do not overwrite source metadata or silently promote AI captions. Index only authorized text, avoid prompt injection and personally identifying details. Use a human-reviewed alias dictionary and optional cluster/zero-shot category suggestions as navigation. Clustering may group costumes, stage/camera or identity rather than movement; validate cluster utility and never treat it as gold labels or delete/demote records based on cluster. Novel categories and unknown are valid.

### 3.8 LiteRT RAG and accelerator references

The new EG2 LiteRT notebook uses `litert-community/embeddinggemma-2-740m-litert-lm`, EmbeddingEngine, Qdrant Edge and a separate Gemma 4 generation engine for document RAG. It demonstrates local edge packaging, not proof of video encoding, all encoder support, same preprocessing, compatible prompt registry or fine-tuned model conversion. Keep current Sentence Transformers/MPS runtime. Trial only if measured memory/cold-load/packaging problem justifies it, with exact parity and checkpoint lineage. Do not download .litertlm or Qdrant Edge now. Older on-device notebook uses EG v1 300M; link only.

Distributed Keras/JAX tuning, JAX TPU inference and historical Torch/XLA notebook illustrate accelerator preflight/sharding. They are generative-model or older-stack examples, not EG2 contrastive video training evidence. A100/L4 BF16 GPU is closest to official EG2 fine-tuning reference; TPU requires exact current trainer/collator/XLA backend adaptation and reproducible gradient smoke. No promised speed, cost or account entitlement. See [fine-tuning protocol](FINE_TUNING_RESEARCH.md).

### 3.9 Fine-tuning and QLoRA distinctions

The multimodal fine-tuning notebook explicitly shows image triplets and states that dataset columns may also accept video paths, audio waveforms and multimodal dictionaries. It uses `Dataset.from_list`, `SentenceTransformerTrainer`, `MultipleNegativesRankingLoss`, column-specific `prompts={"anchor": model.prompts[task_name]}`, BF16 and save_pretrained. Demo: three artworks, three triplets, five epochs, fifteen steps, one correct artwork moves rank 2 to 1. Same three artworks are evaluated; this is proof of tutorial behavior, not independent generalization, not ballet relevance. Video input support is a documented capability to smoke-test; image training is not proof of motion training. Existing spike encode() is inference-only; train via forward/trainer with gradients, never backpropagate through encode.

Text-only contrastive adaptation can improve terms but alter shared space; compare aliases/descriptive query baseline first. Preserve full model, freeze appropriate encoders rather than accidentally saving incomplete configuration if deployment needs audio/video. Gemma 4 vision/text QLoRA notebooks train generative models with TRL SFTTrainer and bitsandbytes/PEFT; not direct EG2 training recipes. No need to train a new agent/generative model when existing agents perform reasoning. QLoRA adaptation to EG2 is a distinct experiment requiring validated targets, dtype, multimodal contrastive gradients and save/reload. Hub upload cells and logging integrations remain disabled in any future VIP-derived executable notebook unless explicitly authorized.

## 4. Shared-core architecture and reuse map

```text
Codex / Claude / compatible AI client        Visual desktop UI / local CLI
                 |                                       |
          independent VIP MCP                  shared-core direct interface
                 +-------------------+-------------------+
                    authority / bounded query orchestration
                    terminology -> dense arms + lexical arm
                     candidate fusion / source grouping
              read-only search index + pose/preview evidence stores
                     source-native PTS evidence / playback
                           immutable local source
```

Use existing canonical core and spike implementation as candidates, not duplicate retrieval engines. Model adapter exposes modality-specific query vectors with explicit model space; profile scheduler owns source-native decoding; index owns generation/compatibility and deterministic scoring; evidence service resolves opaque IDs, policy, preview/cache and source availability. UI/MCP use same query contracts. Use existing persistent-index `exact_top_k_indexed` semantics as a reuse candidate, particularly active mask, stable tie order, bounded metadata materialization and rational PTS. Check exact gate/product source contracts before implementation; older frame index is not automatically compatible with window representations. Separate privileged index/build mutation from read-only search. Local MCP does not grant archive egress.

Suggested future capability names (NOT frozen API): `search_text`, `search_reference_image`, `search_reference_video`, `search_multi_query`, `get_candidate_evidence`, `get_preview`, `get_pose_evidence`, `get_index_status`. No unrestricted file paths or media export. A capability receipt includes mode, version, authorized disclosure scope, source/stream/revision, actual inspected frame IDs, unsupported modalities and failure status. Query sidecar may include source diversity grouping, near-duplicate suppression in presentation only, score/rank explanation and selective reranking; never delete source or convert similarity into canonical identity.

## 5. Evaluation, resource discipline and decision rules

Keep original profile generation read-only. Compare A transparent metadata/alias baseline, B unchanged EG2 dense, C bounded query expansion/fusion, D optional multiscale, E pose/ROI, F selected evidence review, G candidate fine-tuned model. Each contrast changes one factor or is a deliberately frozen factorial with traceable settings; separate effects from interactions. Predefine queries and source-family test split, pool blind results and hard negatives, random consensus audits, source-diverse ranking, human reviewer rubric (strict, broad-only, irrelevant, unknown). No denominator for recall without sufficiently judged pool or complete eligible set; label unjudged as unknown, do not count as negative. P@5/P@10, MRR, graded nDCG@10, candidate overlap, per-query failure modes, time to first useful result, P50/P95 latency, compute, RAM, storage and reviewer time. Temporal overlap only for valid annotated intervals and measured PTS; no exact cut or video export. Use group-aware paired comparisons and uncertainty intervals where feasible; sample size limits clearly reported.

For 400h target, illustrative full non-overlapping windows: 144k CONTEXT, 288k ACTION, 1.44M FINE; total 1.872M, ~5.36 GiB raw FP32 vectors at 768 dims before metadata, preview, cache and duplicates. Partial coverage, source boundaries and overlap change counts. Historical 86-candidate runtime cannot establish total indexing cost. Initial longer indexing acceptable only where useful quality measured; compare profile coverage/cost and incremental resumability. Existing exact index measurement is not evidence for 1.872M window query performance. Keep short-profile conditional coverage possible; no production global re-index until evidence/authority. Benchmark local warm/cold model, batching, processor receipts, window coverage, restart/resume, deterministic identity and failure behavior; consider ANN/vector DB only after actual measured bottleneck and candidate recall tests.

## 6. Recommended scope and next action

The [opportunity register](INTEGRATION_OPPORTUNITIES.md) is the actionable reading map. First reconcile current spike/canonical code, then select the smallest separately authorized plan. In product lane prioritize direct search + reference query adapters + bounded dense/lexical fusion + Simple Visual RAG, then agent iteration and optional visual enrichments. In research lane prioritize real, bounded fine-tuning feasibility using cleared materials and independent holdout. Neither blocks the other; no duplicate implementation work. No training on protected archive or evaluator outputs by default. User explicitly wants to test fine-tuning; record as priority research, not permanent postponement or promise of success.

## 7. Verification and non-claims

The source tree was pinned, selected notebook source cells inspected and copied without outputs; an original large image notebook was recovered through the exact upstream blob and verified against the supplied file identity. Broader notebook tree screened by path, not every unrelated notebook code-read. No notebook executed, no model downloaded, no GPU/TPU used, no user account checked, no new capability benchmark run, no labels accepted, no private source/media accessed, no product code changed. Static source verification is not runtime acceptance. No independent subagent available; six passes are one researcher's explicit adversarial refinements, not independent review. Full local workspace verification requires a real authorized checkout. Source archive and links are subject to final remote tree readback and normal protected-main integration.
