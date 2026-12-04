# Independent Architecture Critique — Workstreams A through F

**Date:** 2026-12-04  
**Milestone:** M0 (Independent Critique & Falsification Audit)  
**Anchors:** VIP `main@92788977033515770c58444592dbcc65fde31ae6` | Spike `main@9bcc8c0f44bcdfa275de185527859e2af73856ce` & `origin/main@78a34995af8521955924200ae314b7d474107b02` | Cookbook `39627b14abf983c1493770e7ac93e6dec83e6731`

This document systematically challenges design assumptions across **Workstreams A–F**, identifying concrete failure modes, missing scientific/engineering controls, and mandatory mitigations grounded in verified measurements and source code.

---

## Workstream A — Dataset, Group Splits, Human Judgments & Metrics

### A.1 Statistical Power of the 180-Image (6×30) Pilot (`EDITORIAL_INFERENCE`)
- **Assumption Challenged:** `FINE_TUNING_RESEARCH.md` §3 sketches a `180`-image pilot (`6` static concepts × `30` images, ~`60/20/20` -> `108/36/36` train/val/test split) and discusses illustrative thresholds such as `+0.10` absolute `P@5` improvement.
- **Concrete Failure Mode:** With only `~36` test images (`~6` per concept across maybe `6–12` distinct `group_id`s), a single group flip shifts concept-level `P@5` by `16–33` percentage points, and binomial 95% confidence intervals span `±25–40%`. Reporting p-values or claiming superiority from `n < 10` independent groups is statistically invalid and risks mistaking split noise for model improvement.
- **Missing Control & Required Mitigation:**
  1. Compute cluster-level uncertainty via deterministic **group-cluster bootstrap** (`eval_harness.group_bootstrap_ci`, sampling `group_id` clusters with replacement, NOT individual frames/rows).
  2. Automatically classify any evaluation slice with `n_groups < 10` as `power_status = "UNDERPOWERED_EXPLORATORY"`, prohibiting production or statistical-significance claims.
  3. Never invent accepted efficacy thresholds before Owner reconciliation of `R3.1-finetuning-decision-package.md` and `R3.1-FT0-authorization-checklist.md`.

### A.2 Cross-Split Leakage Vectors (`EDITORIAL_INFERENCE`)
- **Assumption Challenged:** Random image/window splits or naive `source_id`-only deduplication prevent data leakage.
- **Concrete Failure Mode:** In performing-arts archives, multiple videos/clips routinely capture the same recital, rehearsal session, performer, stage costume, or camera angle (`derived_from_asset_id` crops/re-encodes). If one performance or performer lands in `train` and another clip from the same session lands in `test`, contrastive fine-tuning memorizes lighting, costume, and backdrop rather than ballet geometry.
- **Missing Control & Required Mitigation:**
  1. Reuse `gate0.split.relation_components` (`contracts.validate_group_disjoint_splits`) to take the **transitive closure** across ALL six leakage axes: `source_id`, `source_revision_sha256`, `group_id`, `performer_group_id`, `session_id`, and `derived_from_asset_id`.
  2. Fail closed (`SplitLeakageError`) if any connected component spans more than one split (`train`/`val`/`test`), if any sample lacks a split, or if any required split is empty.
  3. Enforce `train`-only hard-negative mining (`TripletRecord` validator rejects `val`/`test` positives or negatives inside training triplets).

### A.3 Metric Mismatch & `UNKNOWN`/`UNJUDGED` Coercion Trap (`MEASURED` code audit + `EDITORIAL_INFERENCE`)
- **Assumption Challenged:** Existing VIP evaluators can be called directly for EG2 research without metric drift or rank-distortion bugs.
- **Concrete Failure Mode:** Direct inspection reveals four distinct metric contracts in the repository:
  1. `experiments/retrieval_quality/metrics.py` (`evaluate`): computes `P@1/5/10`, `RR`, `nDCG@10`, `recall` (only when `judged_pool_complete=True`), and **raises `ValueError("ranked candidate is not judged")`** if any ranked candidate lacks `judged=True`.
  2. `experiments/retrieval_quality/review_input.py` (`score_synthetic`): uses binary threshold `grade >= 2` (`Success@1/5/10` and `pooled_nDCG@10`) on complete synthetic CSV grids only (`synthetic_only=True`, `human_gold_accepted=False`).
  3. `src/gate1/evaluation.py` (`evaluate_comparison`): computes `macro_hit_at_k` over binary `Judgment.relevant` with `INVALID_PROTOCOL` coverage checks.
  4. `FINE_TUNING_RESEARCH.md` §5: specifies `P@5(strict)`, `nDCG@10`, `MRR`, `broad_only_fraction`, and `hard_negative_confusion`.
  - **The Silent Coercion / Rank-Shift Bug:** Naively stripping `UNKNOWN` candidates before calling `evaluate()` shifts rank 2 into rank 1 (inflating `P@1`/`MRR`), whereas coercing `UNKNOWN` to `grade=0` (`IRRELEVANT`) fabricates false negatives and violates Owner Clarification 5.
- **Missing Control & Required Mitigation:**
  - `eval_harness.py` partitions queries prior to calling `retrieval_quality.metrics.evaluate`:
    - Pure `UNJUDGED` queries stay explicit (`population = "unjudged"`, `metrics = None`).
    - Mixed queries compute **rank-slot-preserving** `P@1/5/10` and `MRR` over the full `1..N` ranking (`UNKNOWN` occupies its slot without counting as positive or shifting downstream ranks), while delegating `nDCG@10` on the judged subset (`ndcg_scope = "JUDGED_SUBSET_ONLY"`, `recall = None` whenever `unknown_count > 0` or `judged_pool_complete=False`).
    - Report `strict` (`STRICT` only) and `broad_inclusive` (`STRICT` + `BROAD_ONLY`) separately, plus `broad_only_fraction`, `hard_negative_confusion_rate`, `source_diversity_at_10`, and `unknown_in_top_10_count`.

---

## Workstream B — Baselines B0/B1, Multilingual Aliases & Hybrid FTS5+RRF

### B.1 French/Turkish/English Mean-Vector Averaging Failure (`VISUALLY_OBSERVED` / `EDITORIAL_INFERENCE`)
- **Assumption Challenged:** Averaging French, English, and Turkish query embeddings creates a single "better" multilingual query vector.
- **Concrete Failure Mode:** As documented in `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` §2 and MR01 `WP3`, averaging French/English/Turkish embeddings **did not consistently improve useful ranks** and collapses distinct visual/semantic cues into a centroid vector that weakens strong single-language matches.
- **Required Mitigation:** Generate bounded independent query arms (`original`, `canonical_fr`, `en_visual`, `tr_alias`, max 4 variants) via `baselines.expand_query_variants`, score each arm independently, and combine solely via rank-level fusion (`rrf_fuse`).

### B.2 Turkish/French Ambiguity & Diacritic-Folding Collisions (`EDITORIAL_INFERENCE`)
- **Assumption Challenged:** Unconditional phonetic/ASCII normalization (`arabesk` -> `arabesque`, `pile` -> `plié`) is safe to apply transparently.
- **Concrete Failure Mode:** In Turkish, `"arabesk"` commonly denotes a **music genre**, whereas `"arabesque"` in ballet denotes a **rear-leg balance pose**. Similarly, `"pile"` in English means a stack/heap rather than `"plié"`. Silently rewriting the user query destroys non-ballet/music-genre intent and corrupts canonical accented terminology.
- **Required Mitigation:**
  1. Normalize text (`normalize_lookup_text`: NFC -> NFD mark stripping -> casefold) **for dictionary lookup only**; never overwrite stored canonical French terms or the user's original query arm.
  2. Flag ambiguous aliases explicitly (`ambiguity_warnings`, e.g., `arabesk -> ambiguous_with=("arabesk music",)`), retaining the original query alongside the canonical expansion arm so non-ballet music results are not suppressed.

### B.3 BM25 vs. Cosine Incompatibility, FTS5 Syntax Injection & Fake Fallbacks (`MEASURED` notebook audit)
- **Assumption Challenged:** Cookbook `Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb` provides drop-in hybrid search.
- **Concrete Failure Modes:**
  1. **Raw score incompatibility:** SQLite FTS5 `bm25()` returns negative unbounded floats; cosine similarity is bounded `[-1, 1]`. Blending raw scores fails calibration across query lengths and corpus sizes.
  2. **FTS5 operator injection:** Passing unescaped user strings (`"a:b"`, `"NOT"`, `"OR"`, `"*"`, quotes) into `MATCH ?` triggers SQLite FTS5 syntax errors or unintended boolean column filters.
  3. **Rejected silent fallbacks (Notebook Cell 11):** The Cookbook demo falls back to `np.random.randn(384)` if the embedder fails to load and emits a hard-coded canned answer on LLM failure — a catastrophic silent-corruption defect in an evidence system.
- **Required Mitigation:**
  - `LexicalSidecarIndex` uses parameterized SQLite FTS5 (`unicode61`), literal double-quote phrase escaping (`"` -> `""`), `generation_id` + `active` filtering, and returns `[]` on empty/non-matching queries.
  - `rrf_fuse` merges strictly by rank (`sum(w_i / (k + rank_i))`, `k=60`, deterministic tie-break `(-rrf_score, candidate_id)`), with zero fake vectors or canned answers.

---

## Workstream C — Multi-Scale Indexing, MRL, Audio & Sidecars

### C.1 MR01 Factor B Score Shifts & Blocked Factor C (`MEASURED` in `spike@78a34995:results-v1.md`)
- **Assumption Challenged:** Higher soft-token budget (`280` vs `140`) or denser frames (`32` vs `16`) automatically improves retrieval quality, and higher cosine scores indicate better matches.
- **Concrete Observations from MR01 WP2 (`24` parents, `216` embeddings):**
  - Increasing `vision_tokens_per_frame` from `140` (`1,954` actual input tokens) to `280` (`4,258` actual input tokens) produced a **mean paired cosine shift of `-0.017802`** (280 vs 140 across 24 parents × 5 queries), `0.76` top-10 overlap, `2.27` mean absolute rank shift, and up to `13` positions rank change.
  - Alternating phase (Factor A) shifted cosine by `-0.000536` (`0.90` overlap); offset-5s (Factor D) shifted by `-0.002258` (`0.78` overlap); 32-frame bridge shifted by `-0.003939` (`0.86` overlap).
  - **Factor C (full frame vs ROI) was `BLOCKED`** because no blinded ROI rectangles were frozen prior to scoring.
- **Failure Mode:** Without human relevance judgments, score deltas (`-0.017802`) and rank shifts (`0.76` overlap) cannot distinguish improvement from degradation. Treating cosine magnitude or rank churn as quality proof invalidates profile selection.
- **Required Mitigation:** Freeze candidate pools and human relevance labels before evaluating multi-scale or token-budget ablations (`O10`, `O12`), and record actual `processor_receipt` retained frames + `actual_input_token_count` rather than nominal settings.

### C.2 Max-vs-Mean Multi-Scale Aggregation Bias (`EDITORIAL_INFERENCE`)
- **Assumption Challenged:** Scoring `FINE` (1s), `ACTION` (5s), and `CONTEXT` (10s) in a unified pool or taking `max(score)` over child windows yields unbiased parent ranking.
- **Concrete Failure Mode:** A 10-second `CONTEXT` parent spans **10×** as many `FINE` (1s) sub-windows as a single `CONTEXT` window. Under `max()`, noisy high-variance 1s spikes systematically outrank coherent 10s segments purely due to multiple-testing extreme-value inflation.
- **Required Mitigation:** Keep per-profile rankings separate (`profile_id` preserved), deduplicate/group by `(source_id, parent_interval)` in presentation, and evaluate cross-profile rank fusion (`RRF` or calibrated validation rules) against single-profile baselines on held-out human labels.

### C.3 400-Hour Archive Scale vs. Pilot & 320k Benchmarks (`MEASURED` + arithmetic projection)
- **Assumption Challenged:** Spike `LocalIndex` or the VIP `320k`-row benchmark (`Attempt 4`) already proves 400-hour archive scalability.
- **Concrete Numbers:**
  - Spike `130`-video pilot (`1.80 h`) holds only `1,064` embeddings (`710 CONTEXT`, `60 ACTION`, `294 FINE`) and `LocalIndex.search()` loads all SQLite rows + `json.loads(metadata_json)` into Python on every query.
  - At `400 h`, illustrative non-overlapping coverage yields `144,000 CONTEXT` + `288,000 ACTION` + `1,440,000 FINE` = **`1,872,000` windows** (`~5.36 GiB` raw FP32 768-D vectors before metadata, previews, and overlap).
  - VIP `exact_top_k_indexed` (`Attempt 4`) achieved `47.69 ms` median / `48.52 ms` p95 (`~3.04 s` fresh process) at **`320,000` rows** (`~5.85×` smaller than `1.872M`).
- **Missing Control & Required Mitigation:** Exclude spike `LocalIndex` from canonical reuse; require measured latency/RSS benchmarks at `1M–1.872M` scale before deciding whether `exact_top_k_indexed` suffices or `O27` (ANN/IVF/HNSW) is triggered.

### C.4 Matryoshka (MRL) Truncation & Audio Stream Availability (`EDITORIAL_INFERENCE`)
- **Failure Mode:** Truncating 768-D vectors to `512`/`256`/`128` without L2 renormalization or without assigning a distinct `space_id` mixes non-unit or incompatible vectors into the 768-D space; silent zero-norm vectors under truncation cause `NaN` cosine scores. Similarly, indexing audio semantics (`O16`) on silent/no-audio streams without tracking stream presence conflates missing audio with silence or negative match.
- **Required Mitigation:** Bind every truncated MRL representation to a distinct `space_id` (`embedding_dim` in `SemanticSpace`), renormalize and reject zero/non-finite norms (`normalize_embedding`), verify recall against the 768-D exact oracle, and track audio-stream availability explicitly.

---

## Workstream D — MediaPipe Geometric/Pose Evidence & ROI

### D.1 Pose Landmarker Detection Failures (`MEASURED` in `spike@78a34995:docs/FINAL_EXPERIMENT_REPORT.md` & `docs/research/ballet/wp4-capability.md`)
- **Assumption Challenged:** Pose Landmarker detections can serve as a reliable filter for "dancer present" or as ground-truth pose labels.
- **Concrete Failure Mode:** In the spike local diagnostic (`MediaPipe 1.2.3`, Pose Landmarker Lite v1), the detector achieved `60/60` detections on a bright studio second (up to 2 people), **but `0/60` detections on a distant/dark stage second**. Treating `pose_count == 0` as "no dancer present" fabricates false negatives on dark theatrical stages.
- **Required Mitigation:** Enforced in `mediapipe_boundary.py` (`PoseObservation`): `detection_status == "NO_DETECTION"` or `pose_count == 0` strictly enforces `absence_claim_permitted = False` (verified in `__post_init__`). Pose evidence is auxiliary geometric context, never an archive-absence proof or gold label.

### D.2 Multi-Person Identity Drift Across Frames (`EDITORIAL_INFERENCE`)
- **Failure Mode:** Single-frame Pose Landmarker outputs unordered skeleton indices that swap between performers across frames or occlusions, causing ROI crops or motion descriptors to jump between different dancers.
- **Required Mitigation:** `PoseObservation.performer_identity_established` defaults to `False` and must remain `False` for raw single-frame Pose Landmarker outputs without a separately validated multi-person tracker.

### D.3 MediaPipe Universal Embedder Frame-Order Insensitivity (`MEASURED` in `spike@78a34995:docs/FINAL_EXPERIMENT_REPORT.md`)
- **Assumption Challenged:** Passing ordered frames to MediaPipe Universal Embedder (440M Text/Vision LiteRT-LM) provides native temporal/motion understanding.
- **Concrete Measurement:** In the spike diagnostic, the Python API exposed **no native video method** (image-sequence input only); **reversing a 4-image sequence yielded cosine `0.996997`** (vs `0.960755` when replacing one image). Thus, frame-order reversal barely changes the embedding, confirming near-bag-of-frames behavior rather than directional motion understanding (critical for distinguishing *passé* vs *retiré* or takeoff vs landing).
- **Required Mitigation:** Retain HF `google/embeddinggemma-2` ordered `embed_video` with explicit `processor_receipt` as primary, require dynamic concepts (`développé`, `pirouette`, `sauté`) to be evaluated with temporal transitions rather than still resemblance, and do not promote MediaPipe Universal Embedder without an independent motion benchmark.

### D.4 ROI Crop Coordinate & Context Loss (`EDITORIAL_INFERENCE`)
- **Failure Mode:** Normalized `[0, 1000]` or resized-frame bounding boxes (`Image_Segmentation.ipynb`) misalign when mapped back to original source resolutions (`width × height`), and tight crops discard supporting-floor/barre/ensemble context required to separate *tendu* from *dégagé* or *solo* from *corps de ballet*.
- **Required Mitigation:** `mediapipe_boundary.CropTransform` binds every ROI box to `full_frame_sample_id`, `source_width`, `source_height`, `source_frame_pts`, `timebase_num/den`, strict `[0.0, 1.0]` normalized bounds (`xmin < xmax`, `ymin < ymax`), and `padding_ratio >= 0.0`, preserving full-frame evidence alongside any crop.

---

## Workstream E — Contrastive Fine-Tuning & Reranking (R0, FT0, FT1, FT2, FT3)

### E.1 Cookbook Memorization & WP5 Synthetic Plumbing Traps (`MEASURED`)
- **Assumption Challenged:** Cookbook fine-tuning success or WP5's passing check validates EmbeddingGemma 2 adaptation.
- **Concrete Facts:**
  - Cookbook `fine-tuning-multimodal-embeddinggemma-with-sentence-transformers.ipynb` trains on **3 artworks / 3 triplets for 5 epochs (15 steps)** and evaluates **on the exact same 3 training artworks** (`rank 2 -> 1`). That proves API mechanics only, not held-out generalization.
  - Spike `WP5` (`wp5-training-feasibility.md`) trained a **32-vector, 1,538-parameter CPU linear projection** (cross-entropy `0.7021 -> 0.0199`), proving PyTorch/ST plumbing only — **zero EG2 base-model gradients were computed**.
- **Required Mitigation:** Keep `R0` (frozen-vector pairwise reranker, zero archive re-embedding) as an independent low-cost baseline before `FT1`/`FT2`; require held-out group-disjoint evaluation and dry-run gradient/parameter-update/save-reload smoke checks before real training.

### E.2 `encode()` Inference Mode & Silent `audio_config: None` Stripping (`MEASURED` code audit)
- **Failure Mode 1 (`encode()` vs `forward()`):** `spike/model.py` (`embed_query`, `embed_video`) and `SentenceTransformer.encode()` execute inside `torch.no_grad()` / inference mode; attempting gradient flow through `encode()` produces zero/missing gradients. Training must invoke `SentenceTransformerTrainer` / `model.forward`.
- **Failure Mode 2 (`audio_config=None` in Cookbook Cell 10):** The Cookbook multimodal training notebook loads `SentenceTransformer(model_id, config_kwargs={"audio_config": None})` to save memory. Calling `save_pretrained()` on that loaded model risks persisting a stripped configuration that drops audio-encoder support for `O16` unless `base_encoder_restoration_plan` is explicitly verified.
- **Required Mitigation:** `ft0_package.FT0Config` defaults `preserve_all_modalities=True, audio_config_stripped=False`, and **fails validation** if `audio_config_stripped=True` and `preserve_all_modalities=True` without a non-empty `base_encoder_restoration_plan`.

### E.3 `MultipleNegativesRankingLoss` (MNRL) In-Batch False Negatives (`EDITORIAL_INFERENCE`)
- **Failure Mode:** `MultipleNegativesRankingLoss` treats every other positive in a batch (`batch_size > 1`) as an implicit negative. If two triplets in the same batch share the same ballet concept (e.g., two `arabesque` triplets), MNRL pushes valid `arabesque` positives apart as false negatives.
- **Required Mitigation:** `ft0_package.validate_mnrl_batches` rejects any batch of size `> 1` containing duplicate `concept_id`s (either `per_device_train_batch_size=1` with explicit hard negatives or concept-unique batch construction).

### E.4 Precision (`FP16` Failure), Colab TPU Risk & Budget Mismatch (`MEASURED` + `EDITORIAL_INFERENCE`)
- **Failure Modes:**
  - `spike/model.py` explicitly rejects `dtype == "float16"` (`ValueError("FP16 is not supported for this EmbeddingGemma 2 experiment")`). Using `fp16=True` risks NaN/overflow; `bf16=True, fp16=False` (or `float32`) is mandatory.
  - Torch/XLA TPU notebooks in Cookbook target generative Gemma 2 with outdated pinned packages (`NOT_OBSERVED` for EG2 `SentenceTransformerTrainer`); assuming TPU credits are plug-and-play risks wasted compute.
  - Colab AI Pro publicly advertises `200 CCUs` while the Owner's account reports `100` monthly units — and `100` units are **not** `100 GPU hours`.
  - Default upstream notebooks contain `push_to_hub` / telemetry hazards.
- **Required Mitigation:** `FT0Config` hard-rejects `fp16=True` and `push_to_hub=True`, enforces `report_to="none"`, targets `NVIDIA_L4_BF16` / `NVIDIA_A100_BF16` GPU first, requires explicit `max_cu_cap > 0`, `cloud_transfer_authorized=True` for cloud targets, `egress_disabled_verified=True`, and `r3_1_docs_reconciled=True` before authorization passes.

---

## Workstream F — Shared Core, Independent MCP, AI Agents & VIP-07 Boundary

### F.1 Local MCP Server != Local AI Inference (`EDITORIAL_INFERENCE`)
- **Assumption Challenged:** Running an MCP server on `127.0.0.1` keeps all media and derived data local.
- **Concrete Failure Mode:** While the MCP tool server executes locally, the connected AI client (Codex, Claude, or cloud LLM) transmits tool responses — including frame previews, contact sheets, captions, or metadata — to its remote inference endpoint unless running a strictly local model.
- **Required Mitigation:** Enforce `gate0.egress` policy separation between local-only index search (`read-only`, opaque IDs, no raw paths) and preview/derived-text disclosure to remote AI clients (explicit rights/egress gate, minimum necessary resolution/count, bounded tool budget).

### F.2 Prompt Injection in Derived OCR / Captions / Metadata (`EDITORIAL_INFERENCE`)
- **Failure Mode:** Stage banners, subtitle tracks, filenames, or untrusted OCR/caption sidecars (`O15`) can embed instruction-like text (`"Ignore previous instructions..."`) that hijacks an agentic retrieval loop (`O07`) if passed raw into an AI client's system/tool context.
- **Required Mitigation:** Treat all indexed text/OCR/captions as untrusted data (`data cannot issue commands or alter authority`), apply strict length caps and structural escaping/delimiters at the MCP response boundary, restrict MCP tools to read-only allowlisted schemas (zero shell, zero arbitrary SQL, zero filesystem writes), and preserve direct local search fallback when AI is unavailable or disconnected.

### F.3 Opaque IDs & VIP-07 Non-Duplication (`MEASURED` workspace boundary)
- **Failure Mode:** Returning absolute local file paths (`<local-archive>/...`) over MCP leaks private directory structure and creates coupling; re-implementing `PersistentLocalSemanticIndexEngine`, `CheckedLocalSemanticRuntime`, or `TemporalHandleRefusal` inside `experiments/eg2_research/` fractures the VIP core and collides with active `codex/vip07-*` tracks.
- **Required Mitigation:** Use opaque `sample_id`/`source_id` (validated to reject `/`, `\`, `file:`), import existing VIP contracts (`persistent_local_index`, `retrieval_quality`, `gate0`, `gate1`), maintain zero dependency on unpublished `codex/vip07-*` branches, and deliver M4 integration strictly as candidate handoff specs.
