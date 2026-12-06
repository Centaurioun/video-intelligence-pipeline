# VIP-07 WP-NT-5 — Real-Reference Multimodal Retrieval Preparation & Design Package

**Date:** 2026-12-06  
**Task:** `VIP07-WP-NT5-REAL-REFERENCE-RETRIEVAL-PREPARATION-067`  
**Starting Parent:** `eef5edefa4891629210fef239496e6426c3ddc26`  
**Status:** `DESIGN_AND_PREPARATION_ONLY` — No production code, model execution, internet dataset acquisition, or protected-archive access is authorized by this document.

---

## NT5-D01 — Existing Reference-Retrieval Capability Inventory

| Capability / Surface | Existing Repository Asset | Current Scope & Limitation |
|---|---|---|
| **EG2 Image Encoder** | `src/vip_fvs/eg2_model_loader.py:210` (`embed_images`), `src/vip_fvs/local_semantic.py:578` | Encodes PIL/image inputs via `model.encode([{"image": img}], prompt_name=None)` with `max_soft_tokens=280`, returning L2-normalized float32 `(N, 768)` vectors and recording processor observations. Currently used for `POINT` indexing, not external query-time image references. |
| **EG2 Video Window Encoder** | `src/vip_fvs/eg2_model_loader.py:230` (`encode_video_windows`), `src/vip_fvs/eg2_runtime.py:90`, `src/vip_fvs/local_semantic.py:590` | Encodes `OrderedVideoWindow` with `processor(videos=[frames], text=["<|video|>"], do_sample_frames=False, add_timestamps=False, max_frames=len(frames), max_soft_tokens=140)` and validates `ProcessorReceipt` frame retention. Currently used for `VIDEO_WINDOW` indexing, not external query-time video references. |
| **EG2 Text Query Encoder** | `src/vip_fvs/eg2_model_loader.py:200` (`embed_texts`) | Encodes text via `model.encode_query(..., prompt_name="Retrieval-query")` into L2-normalized float32 `(N, 768)`. |
| **In-Context Similarity** | `src/vip_fvs/discovery_service.py:667` (`discover_similar`) | Stored-vector-to-stored-vector similarity from an in-context `candidate_ref` within the same `POINT` `generation_id` and `space_id`. Does **not** accept external user-provided image/video references and does **not** query `VIDEO_WINDOW` indexes. |
| **Point Hybrid Serving** | `src/vip_fvs/hybrid_product_serving.py`, `src/vip_fvs/lexical_sidecar.py`, `src/vip_fvs/point_metadata_snapshot.py` | Text-query dense+lexical RRF over persisted `POINT` generations with `PointMetadataSnapshot` and `LexicalSidecar` provenance. |
| **Ordered Video Serving** | `src/vip_fvs/video_serving.py`, `experiments/persistent_local_index/video_persistence.py` | Text-query dense search over admitted `VIDEO_WINDOW` generations (`profile_fingerprint`, `video_space_id`, `window_fingerprint`, `occurrence_bindings`). |
| **Grounded Visual RAG** | `src/vip_fvs/visual_rag_contracts.py`, `src/vip_fvs/visual_rag_evidence.py`, `cli.py`, `mcp_server.py`, `bridge.py` | **Closed-accepted (WP-NT-3, synthetic scope)**: Delivers candidate-bound native-PTS visual artifacts (`POINT` and `VIDEO_WINDOW`) with trusted session retrieval provenance (`MATCHED` vs `NOT_OBSERVED`), server-only disclosure, and 4 MiB transport budgets. |
| **Terminology & Multi-Query** | `src/vip_fvs/terminology_catalog.py`, `src/vip_fvs/multi_query.py`, `src/vip_fvs/query_modality.py` | Canonical French/English/Turkish dance terminology and bounded multi-query variants; reusable for multimodal hybrid conditions (e.g., reference + descriptive constraint). |

---

## NT5-D02 — O05 / O06 Research-to-Product Reconciliation

Reconciling `docs/research/embeddinggemma2-cookbook-2026-12-01/INTEGRATION_OPPORTUNITIES.md` (`O05`, `O06`) and `CAPABILITY_REPORT.md` with the admitted VIP-07 product architecture:

1. **O05 (Image-Reference Search)**:
   - *Cookbook lesson*: `model.encode({"image": authorized_reference_image})` produces a 768-dim vector in EG2's shared representation space.
   - *VIP-07 reconciliation*: Reuse `eg2_model_loader.embed_images()` (with `max_soft_tokens=280`, `prompt_name=None`, L2 float32 normalization, and `ProcessorReceipt` observation) rather than inventing a new model loader. **Do not** assume `embed_images` (`280` soft tokens, static `<|image|>`) and `encode_video_windows` (`140` soft tokens, multi-frame `<|video|>`) have cross-modal retrieval parity without empirical calibration.
   - *Leakage guard*: Exclude same-source / same-session / derivative matches from positive evaluation credit unless explicitly audited as a sanity check; real value is **cross-source** pose/movement retrieval.

2. **O06 (Video-Reference Search)**:
   - *Cookbook lesson*: Reuse ordered `embed_video` (`do_sample_frames=False`, exact frame retention receipt) rather than `fps * seconds` frame arithmetic.
   - *VIP-07 reconciliation*: Reuse `OrderedVideoWindow` + `encode_video_windows()` + `ProcessorReceipt` validation, binding reference video frames to their exact source-native PTS/timebase. Evaluate whether dynamic temporal information in `VIDEO_WINDOW` outperforms static `POINT` matching on movement sequences (turns, jumps, transitions) vs. static pose resemblance.

3. **Shared Core & Grounded Visual RAG Reuse**:
   - Search-by-reference is a **query modality adapter** feeding the existing persisted `POINT` and `VIDEO_WINDOW` exact-search engines, NOT a new vector store or separate storage format.
   - Retrieved candidates from image/video reference queries flow directly into the existing **WP-NT-3** `inspect_visual_evidence` and session retrieval provenance pipeline (`MATCHED` with `dense_score` and `rrf_score=None`, or RRF if fused with a text arm).

---

## NT5-D03 — Representation Compatibility Matrix

**Rule**: Two vectors sharing `embedding_dim=768` and `eg2` weights does **not** guarantee semantic comparability across query modalities, prompt templates, or token budgets. Every arm below must be tracked with explicit `(query_modality, target_representation, semantic_space_id / profile_fingerprint)` provenance.

| Query Modality | Target Representation | Compatibility & Provenance Status | Binding Research Question |
|---|---|---|---|
| **Text** (`Retrieval-query`) | `POINT` | **Qualified Baseline** (Stage C) | Existing comparison baseline for text-to-frame retrieval. |
| **Text** (`Retrieval-query`) | `VIDEO_WINDOW` | **Qualified Baseline** (Stage C) | Existing comparison baseline for text-to-window retrieval. |
| **Image** (`<\|image\|>`, 280 soft tokens) | `POINT` | **Same-Encoder Compatible** (`embed_images` -> `embed_images`, subject to empirical calibration) | Can static pose and appearance generalize across different sources/dancers/backgrounds? |
| **Image** (`<\|image\|>`, 280 soft tokens) | `VIDEO_WINDOW` | **Cross-Representation Experimental** (`<\|image\|>` 280 tokens vs `<\|video\|>` 140 tokens/window) | Can a single static pose reference locate useful dynamic windows without temporal collapse? |
| **Video** (`<\|video\|>`, ordered frames, 140 soft tokens) | `VIDEO_WINDOW` | **Same-Encoder Compatible** (`encode_video_windows` -> `encode_video_windows`) | Does ordered multi-frame movement encoding improve temporal sequence retrieval over static poses? |
| **Video** (`<\|video\|>`, ordered frames, 140 soft tokens) | `POINT` | **Cross-Representation Experimental** (`<\|video\|>` vs `<\|image\|>`) | Is a video-to-point fallback useful, or does it discard essential temporal ordering? |

---

## NT5-D04 — Three Distinct Implementation Alternatives

1. **Alternative A — Single-Arm Pure Dense Reference Adapter (Minimal Baseline)**:
   - Encode an authorized reference image via `embed_images` or reference `OrderedVideoWindow` via `encode_video_windows`, and run exact cosine dot-product against compatible `POINT` or `VIDEO_WINDOW` persisted indexes.
   - *Pros*: Zero new index rebuilds; preserves exact existing storage contracts; isolates pure EG2 cross-source generalization.
   - *Cons*: Cannot enforce textual modifiers (e.g., *"same pose, ensemble instead of solo"*) and may over-index on costume/background shortcuts.

2. **Alternative B — Representation-Matched Dual-Arm + Bounded RRF Fusion with WP-NT-3 Inspection (Recommended)**:
   - Keep `POINT` (`search_by_image` -> `POINT`) and `VIDEO_WINDOW` (`search_by_video` -> `VIDEO_WINDOW`) strictly separate by default; optionally fuse a visual reference arm with an independent text/terminology arm (`search_hybrid` / `search_video`) via RRF (preserving distinct `dense_score` and `rrf_score` in session provenance), and pass candidates to WP-NT-3 `inspect_visual_evidence`.
   - *Pros*: Preserves representation boundaries, supports combined visual+text constraints without assuming interleaved EG2 prompt parity, reuses WP-NT-3 evidence grounding, and enables clean ablation (`visual_only` vs `text_only` vs `visual+text_rrf`).
   - *Cons*: Requires careful score normalization and separate evaluation of each arm before enabling fusion.

3. **Alternative C — Interleaved Multimodal Prompt Query (`text + <|image|>`) & Cross-Space Reranking**:
   - Encode interleaved `{text, image}` prompts directly in EG2 and rerank across both `POINT` and `VIDEO_WINDOW` using a learned projection or MediaPipe pose-distance reranker.
   - *Pros*: Expressive single-pass multimodal queries and explicit pose-geometry filtering.
   - *Cons*: Requires verifying EG2 interleaved placeholder contracts, calibrating cross-representation scores, and building/validating a separate pose/projection stage — premature before Alternative A/B usefulness is measured.

---

## NT5-D05 — Minimum Useful Reference-Retrieval Vertical Slice

Once WP-NT-5 design is admitted and real-reference evaluation is authorized:
- **Inputs**: One authorized reference image (regular file, no-follow bounded read, decoded PIL RGB, `ProcessorReceipt`) OR one authorized reference `OrderedVideoWindow` (explicit frame list + native PTS/timebase, `do_sample_frames=False`).
- **Execution**:
  1. Validate disclosure/authorization scope and compute query embedding via existing `eg2_model_loader` (`embed_images` or `encode_video_windows`).
  2. Query existing persisted `POINT` or `VIDEO_WINDOW` index (exact cosine search) with explicit `generation_id`, `semantic_space_id` / `profile_fingerprint`, and source-exclusion filter option for cross-source evaluation.
  3. Record normalized provenance (`query_modality`, `query_digest`, `rank`, `dense_score`, `rrf_score=None`) into trusted session history.
  4. Inspect top-K candidates via existing WP-NT-3 `inspect_visual_evidence` across CLI / MCP / Bridge.

---

## NT5-D06 — Reference Dataset Eligibility & Acquisition Protocol

Reuses the **WP-NT-1 Dataset Workbench** governance model (`source_manifest.json`, immutable source hashes, explicit rights/license/consent tracking):
1. **Eligibility Criteria**:
   - Explicitly licensed, public-domain, or owner-authorized adult dance/ballet recordings only.
   - No internet scraping, no unverified third-party redistribution, and no protected archive access without explicit Owner grant.
   - Every source file registered with immutable SHA-256, `source_revision_id`, `occurrence_id`, stream index, and rational native timebase (`num/den`).
2. **Graded Relevance Taxonomy**:
   - `2` (**Exact movement relevance**): Same canonical movement/pose class and phase/execution (e.g., *arabesque penchee* -> *arabesque penchee*).
   - `1` (**Broader movement / pose similarity**): Related movement family or partial pose correspondence (e.g., *attitude derriere* vs *arabesque*).
   - `0` (**Irrelevant**): Unrelated movement, transition, or static background.
   - `NOT_OBSERVED` / **Uncertain**: Occluded, ambiguous, or insufficiently observed candidates (excluded from positive credit; tracked separately).
3. **Bounded Initial Dataset Size**:
   - Target **6–10 distinct movement concepts** across **≥4 independent recording sessions / performers / venues**, yielding ~**30–50 reference queries** (image + short video) and ~**200–400 judged candidate windows/points** (including explicit hard negatives).
   - *Justification & Limitations*: Small enough for 100% human-confirmed gold labels and exact-search local execution on Apple Silicon MPS without cloud compute, while large enough to separate cross-source generalization from single-source memorization. Cannot support archive-scale latency claims or fine-tuning generalization claims.

---

## NT5-D07 — Independent Evaluation & Leakage-Prevention Protocol

1. **Strict Partition & Leakage Separation**:
   - Evaluation positives **must** come from a **different `source_revision_id`, `event_id`, `performer_id`, `recording_session_id`, and `derivative_group_id`** than the query reference.
   - Near-duplicate frames, re-encodes, crops, or mirrored versions of the query's own source are **disqualified** from positive credit (and tracked in a separate near-duplicate/same-source diagnostic bucket only).
2. **Required 9 Hard-Negative Challenges**:
   1. **Same dancer, different movement** — tests performer-identity shortcut.
   2. **Different dancer, same movement** — tests cross-performer movement generalization (positive generalization target vs non-matching dancers).
   3. **Same background, different pose** — tests venue/lighting/background shortcut.
   4. **Different background, same pose** — tests background robustness.
   5. **Similar pose, different movement sequence** — tests temporal sequence discrimination (e.g., static extension vs turn/jump landing).
   6. **Same movement from different camera angles** — tests viewpoint robustness.
   7. **Mirrored or differently oriented movements** — tests left/right and orientation sensitivity.
   8. **Similar costume, different choreography** — tests appearance/color shortcut.
   9. **Partial occlusion or cropping** — tests visibility sensitivity.
3. **Labeling Governance**:
   - Confirmatory metrics require **human-verified** labels. AI-assisted pre-annotations (e.g., from an AI client inspecting WP-NT-3 artifacts) may be used **only** for exploratory triage and must be explicitly tagged `EXPLORATORY_AI_TRIAGE`, never promoted to confirmatory gold labels.

---

## NT5-D08 — Quantitative Success Criteria & Failure Interpretation

1. **Primary Metrics**:
   - **Recall@K** (`K ∈ {1, 5, 10}`), **Precision@K** (`K ∈ {1, 5, 10}`), **MRR**, and **Graded nDCG@10** (using `{0, 1, 2}` labels).
   - **Cross-source subset metrics** (strictly excluding same-source/same-performer).
   - **Hard-negative confusion rate** per challenge category (1–9 above).
   - **Per-movement breakdown** (e.g., *arabesque* vs *pirouette* vs *grand jete*) and **measured retrieval cost** (query encode latency ms, exact search ms, peak RSS, MPS driver memory).
2. **Exploratory vs. Confirmatory Separation**:
   - *Exploratory*: Diagnostic runs on synthetic/pilot clips or AI-triaged labels; used to debug representation mismatches and tune ablations.
   - *Confirmatory*: Frozen, pre-registered evaluation split with human-confirmed labels and strict cross-source separation.
3. **Failure Interpretation & Stop/Go Rules (No Arbitrary Thresholds)**:
   - Compare every reference arm (`Image->POINT`, `Image->VIDEO_WINDOW`, `Video->VIDEO_WINDOW`, `Video->POINT`) against the **Text->POINT** and **Text->VIDEO_WINDOW** baselines on the exact same corpus.
   - If `Image->POINT` fails on *same background / different pose* or *similar costume / different choreography* hard negatives, diagnose appearance shortcut -> consider MediaPipe pose-geometry reranking (`O11`) or controlled fine-tuning (`O08`).
   - If `Video->VIDEO_WINDOW` does not outperform `Image->POINT` on *similar pose / different movement sequence*, diagnose temporal token dilution (`140` soft tokens) before scaling video indexing.

---

## NT5-D09 — Resource & Authorization Requirements

- **Compute**: Local Apple Silicon MPS (BF16/FP32, existing `eg2_model_loader.py` budget ~2.50 GiB MPS driver / ~1.3 GiB RSS observed in Stage C); no cloud GPUs or external APIs required.
- **Software**: Existing `vip07-mcp-qual-py314` environment (`torch`, `transformers`, `PIL`, `numpy`, `sqlite3`, `mcp`).
- **Required Explicit Authorizations for Subsequent Execution Tasks** (none granted by Task 067):
  1. **Dataset Acquisition / Registration Grant**: Owner approval of specific licensed/authorized reference recordings and human-labeling protocol.
  2. **Reference-Query Implementation Grant**: Approval to implement the selected vertical slice (Alternative B) behind CLI/MCP/Bridge.
  3. **Bounded Real-Reference Evaluation Campaign Grant**: Explicit authorization to run EG2 inference on the approved evaluation corpus and record confirmatory metrics.

---

## NT5-D10 — Dependency-Aware Roadmap & Proposed Next Execution Task

1. **Step 1 (Proposed Next Task — `VIP07-WP-NT5-DESIGN-AND-DATASET-WORKBENCH-PREP-068`)**:
   - Admit Alternative B architecture, define the `ReferenceQuery` / `DatasetWorkbench` manifest & leakage-validator schemas (model-free, synthetic-tested), and register the owner-approved initial reference dataset manifest.
2. **Step 2 (Implementation — Model-Free + Synthetic)**:
   - Implement `embed_reference_image` / `embed_reference_video` query adapters and `search_by_reference` across shared core, CLI, MCP, and Bridge, reusing WP-NT-3 `inspect_visual_evidence` for returned candidates.
3. **Step 3 (Bounded Confirmatory Evaluation)**:
   - Under explicit campaign grant, run the 6-arm benchmark (`Text/Image/Video` x `POINT/VIDEO_WINDOW`) with human-confirmed labels and 9 hard-negative diagnostics, producing an independent usefulness report before any fine-tuning (`O08`) or pose-ROI (`O11`) escalation.

---

## Binding Amendments Adopted Under Ruling 068 (`A68-01..A68-08`)

- **`A68-01` (Reuse `query_modality.py`)**: Extend `ReferenceQuery` / `QueryEnvelope` / `QueryModality` / `CoarseReferenceInterval` / `CapabilityLevel` / `ModalityAvailability` through an explicit capability-activation boundary. `CoarseReferenceInterval` remains candidate guidance only, never native PTS.
- **`A68-02` (Reuse `dataset_workbench_research` @ `ddc591f7e2179c1b5b81607f2c4796833615b686`)**: Selectively adapt `schema.py`, `splitting.py`, `dedup.py`, `consensus.py`, `curation.py`, `review_ingest.py`, and `export_eg2.py` rather than building new schemas or merging the research branch wholesale.
- **`A68-03` (Frozen Activation Order)**: (1) `Image -> POINT` pure dense; (2) `Video -> VIDEO_WINDOW` pure dense. Cross-representation (`Image -> VIDEO_WINDOW`, `Video -> POINT`) remains experimental and disabled by default. Optional RRF text fusion only after independent pure-dense arm evaluation and only over compatible candidate identities.
- **`A68-04` (Two-Track Evaluation & Label Reality)**:
  - **Track E (Exploratory, active initial track)**: AI-assisted exploratory annotation, uncertainty tracking, hard-negative diagnostics, targeted human review.
  - **Track C (Confirmatory, pending human-gold resources)**: Frozen evaluation partition, qualified human labels, adjudication.
  - Preserve existing labels `STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNKNOWN` (with numeric grades `2, 1, 0` projected only from judged non-`UNKNOWN` labels; `NOT_OBSERVED` remains an observation-state marker).
- **`A68-05` (Partition Separation)**: Separate `Primary group-disjoint evaluation`, `Performer-confound challenge`, `Background-confound challenge`, `Temporal challenge`, and `Duplicate sanity check` so diagnostic hard negatives are preserved without inflating cross-source generalization.
- **`A68-06` (Metric Denominators & Common Evaluation Unit)**: Distinguish pooled vs. exhaustive Recall@K, report `STRICT` vs `BROAD_ONLY` Precision@K, define MRR first-relevant policy, report `UNKNOWN`-label coverage separately, and evaluate `POINT` vs `VIDEO_WINDOW` over a common source-native movement instance unit.
- **`A68-07` (Diagnostic Failure Interpretation)**: Treat weak metrics as diagnostic signals requiring root-cause analysis (sampling density, window length, preprocessing, viewpoint, annotation ambiguity, token budget) — never auto-trigger fine-tuning or MediaPipe reranking from one metric.
- **`A68-08` (Two-Environment Separation)**: `vip07-mcp-qual-py314` handles MCP/supervision/model-free qualification; the existing EG2 spike `.venv` handles actual EG2 inference (`~2.50 GiB` MPS driver / `~1.3 GiB` RSS are Stage C synthetic observations, not archive-scale guarantees).
