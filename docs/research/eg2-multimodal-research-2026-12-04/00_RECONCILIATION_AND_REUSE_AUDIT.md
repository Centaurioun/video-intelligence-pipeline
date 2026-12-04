# M0 Reconciliation, Availability Status & Reuse Audit

**Date:** 2026-12-04  
**Milestone:** M0 (Discovery, Reconciliation & Reuse Audit)  
**Integrity Mode:** `development` (strictly offline, synthetic-only, zero model downloads, zero protected media, zero external network/provider calls)  
**Isolated Research Worktree:** `<vip-research-worktree>`  
**Isolated Research Branch / Base SHA:** `embeddinggemma2_multimodal_research` @ `92788977033515770c58444592dbcc65fde31ae6` (matches `main` / `origin/main` post-PR #335)  
**Read-Only Spike Repository:** `<vip-eg2-spike-repo>` (`main` @ `9bcc8c0f44bcdfa275de185527859e2af73856ce`; `origin/main` @ `78a34995af8521955924200ae314b7d474107b02`; `research/ballet-multi-representation-20261129` @ `e59399103324f8a7ef61faf26ad70eda6b86c348`)  
**Cookbook Pack Pinned:** `docs/research/embeddinggemma2-cookbook-2026-12-01/` (`google-gemma/cookbook` @ `39627b14abf983c1493770e7ac93e6dec83e6731`)

---

## 1. Evidence Hygiene & Status Vocabulary

All claims in this M0 package strictly separate **assertion evidence classes** from **availability/execution statuses** in accordance with `AGENTS.md` §6 and `src/gate1/contracts/types.py` (`EVIDENCE_CLASSES`):

- **Approved Assertion Evidence Classes (5 only):**
  - `MEASURED` — deterministic tool/test/benchmark measurement executed on specified inputs with recorded config and receipt.
  - `MATCHED` — rank/hash/identity match emitted by an algorithm or index lookup (similarity != ground-truth correctness).
  - `VISUALLY_OBSERVED` — human or verified visual inspection of concrete, identified frames/previews.
  - `AUDIO_OBSERVED` — human or verified stream-bound inspection of concrete audio evidence.
  - `EDITORIAL_INFERENCE` — qualitative interpretation, research judgment, or proposed design synthesis derived from above evidence.
- **Separate Status Conditions (never overloaded into `EVIDENCE_CLASSES`):**
  - `NOT_OBSERVED` — absent measurement, unexecuted run, or missing empirical proof.
  - `SYNTHETIC_ONLY` / `SYNTHETIC_FIXTURE` / `SYNTHETIC_DRY_RUN` — code/contract verification on synthetic fixtures only.
  - `UNAVAILABLE_LOCALLY` — required external/Owner-supplied artifact not present in either authorized repository.
  - `BLOCKED` — execution prevented by missing authority, missing labels, or unmet prerequisite.

---

## 2. Three-Way Repository & Pack Reconciliation

### 2.1 Snapshot Summary

| Anchor | Repository / Ref | Verified Commit SHA | Observed Scope & Reality |
|---|---|---|---|
| **VIP Canonical `main`** | `video-intelligence-pipeline` (`main`, `origin/main`) | `92788977033515770c58444592dbcc65fde31ae6` | Post-PR #335 (`VIP-06` terminal handoff reconciled, `VIP-07` `NOT_ACTIVATED`, Cookbook pack merged via PR #332, AI-first discovery product scope approved `2026-12-01`, Gate 0–2 `M3_SYNTHETIC_READY`, Gate 3 `M1_CONTRACTED` parked). |
| **VIP Isolated Research Branch** | `video-intelligence-pipeline` (`embeddinggemma2_multimodal_research`) | `92788977033515770c58444592dbcc65fde31ae6` | Clean isolated worktree branched from canonical `main`. Exclusive target for M0 (`docs/research/eg2-multimodal-research-2026-12-04/`), M1 (`experiments/eg2_research/`), M2-prep (`tests/eg2_research/`), and untracked `outputs/eg2_research/`. |
| **Cookbook Research Pack** | `docs/research/embeddinggemma2-cookbook-2026-12-01/` (upstream `google-gemma/cookbook`) | `39627b14abf983c1493770e7ac93e6dec83e6731` | 18 source-only notebooks (outputs stripped, Apache-2.0 preserved), 5 inspected link-only notebooks, `CAPABILITY_REPORT.md`, `FINE_TUNING_RESEARCH.md`, `INTEGRATION_OPPORTUNITIES.md` (`O01`–`O28`), `SIX_CYCLE_REFINEMENT.md`, `SOURCE_MANIFEST.json`. Static research reference only; zero execution. |
| **Spike `main` (130-Video Pilot)** | `<vip-eg2-spike-repo>` (`main`) | `9bcc8c0f44bcdfa275de185527859e2af73856ce` | Local 130-video pilot (`~6,465.9 s` / `1.80 h`): 710 `CONTEXT` (10s/32f/140t) + 60 selective `ACTION` (5s/40f/140t) + 294 selective `FINE` (1s/32f/140t) = 1,064 embeddings (`google/embeddinggemma-2` rev `f9972ac22e696a105c482202646979e33e4b5a1e`, MPS BF16). Includes `LocalIndex` SQLite scan, MediaPipe 1.2.3 Universal Embedder (440M LiteRT-LM) & Pose Landmarker Lite v1 diagnostics, Gradio `search_ui.py` (`127.0.0.1:7861`), `D001`–`D014`. |
| **Spike `origin/main` & `ballet-mr` (MR01 / WP5)** | `<vip-eg2-spike-repo>` (`origin/main`, `research/ballet-multi-representation-20261129`, `research/ballet-mr-vocabulary-20261129`) | `78a34995af8521955924200ae314b7d474107b02` (`origin/main`), `e59399103324f8a7ef61faf26ad70eda6b86c348` (`ballet-mr`), `33fd3b7be54d98bab5218de43c4a76a1333fbe4e` (`vocabulary`) | Note branch divergence: local `main@9bcc8c0f` holds the 130-video pilot commits, whereas `origin/main@78a34995` and `research/ballet-multi-representation-20261129` hold MR01 (`WP1`–`WP6`, `ballet_mr.py`, `results-v1.md`, `wp4-capability.md`, `wp5-training-feasibility.md`, `concepts-v1.md`, `ballet-vocabulary-en-tr.csv`, `D016`–`D019`). Both branches share `src/vip_embed_spike/` core contracts and must be reconciled together without modifying the spike repo. |

### 2.2 Reconciled Deltas & Contradictions Resolved

1. **Spike Branch Divergence (`main@9bcc8c0f` vs `origin/main@78a34995` / `ballet-mr`):**
   - `SPEC.md` and `CAPABILITY_REPORT.md` reference `spike@78a34995` (`origin/main`) for MR01/WP5 and `concepts-v1.md`, while the local checkout's `main` branch (`9bcc8c0f`) sits on the 5-commit 130-video pilot chain (`0a5e7df..9bcc8c0f`).
   - **Resolution (`EDITORIAL_INFERENCE`):** Both refs are read-only primary sources. `src/vip_embed_spike/{model,profiles,media}.py` come from the shared/pilot spike surface, while `ballet_mr.py`, `results-v1.md`, `wp4-capability.md`, `wp5-training-feasibility.md`, `concepts-v1.md`, and `ballet-vocabulary-en-tr.csv` are read directly from `78a34995` (`git show 78a34995:...`).
2. **Retrieval & Evaluation Contract Fragmentation in VIP:**
   - `experiments/retrieval_quality/metrics.py` (`evaluate`) uses 0–3 ordinal grades, explicit `judged` boolean, and rejects any ranked candidate missing from the judged pool (`ValueError("ranked candidate is not judged")`).
   - `experiments/retrieval_quality/review_input.py` (`score_synthetic`) uses `BINARY_RELEVANCE_THRESHOLD = 2`, emitting `Success@1/5/10` and `pooled_nDCG@10` on complete synthetic CSV grids only.
   - `src/gate1/evaluation.py` (`evaluate_comparison`) uses `macro_hit_at_k`, boolean `Judgment.relevant`, and `INVALID_PROTOCOL` coverage checks.
   - `docs/research/embeddinggemma2-cookbook-2026-12-01/FINE_TUNING_RESEARCH.md` §5 proposes `P@5(strict)`, `nDCG@10`, `MRR`, `broad_only_fraction`, and `hard_negative_confusion` for EG2 fine-tuning.
   - **Resolution (`EDITORIAL_INFERENCE`):** Do not replace or mutate frozen Gate-1 or `retrieval_quality` code. M1 `eval_harness.py` bridges them cleanly by partitioning queries with `UNJUDGED` / `UNKNOWN` candidates before calling `retrieval_quality.metrics.evaluate` on judged sub-pools while computing rank-slot-preserving `P@1/5/10` and `MRR` without shifting ranks or coercing `UNKNOWN` to `0`.
3. **Storage & Exact-Search Gap (`spike LocalIndex` vs `VIP persistent_local_index`):**
   - Spike `LocalIndex` (`src/vip_embed_spike/index.py`) loads all SQLite rows and decodes JSON metadata in Python for every query, which is viable at 1,064 rows (`1.80 h`) but fails at ~400h scale (`~1.872M` windows).
   - VIP `experiments/persistent_local_index/search.py` (`exact_top_k_indexed`) uses a compact boolean activity mask, memmap float32 exact scoring, `np.argpartition`, boundary-tie expansion, and rational `pts_instant` tie-breaking — measured (`MEASURED` in Attempt 4 report `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md`) at `47.69 ms` median / `48.52 ms` p95 on `320,000` rows.
   - **Resolution (`EDITORIAL_INFERENCE`):** Exclude spike `LocalIndex` from canonical reuse (`DELIBERATELY_EXCLUDED`), reuse `persistent_local_index.model_space` + `pts_instant` semantics in M1, and defer ANN/Qdrant (`O27`) until real workload benchmarks above `320k–1.872M` windows demonstrate an actual bottleneck.
4. **Cookbook Demo Stacks vs VIP Architecture (`2026-12-01` Design):**
   - Cookbook notebooks bundle unapproved stacks (`Gemma 4` generative models, `Qdrant`, `Google ADK`, `Opik`, `LangChain`, `all-MiniLM-L6-v2` with random-vector fallback, `LiteRT` binary downloads, `push_to_hub` calls).
   - **Resolution (`EDITORIAL_INFERENCE`):** Extract only pure algorithmic/contract patterns (SQLite FTS5 `unicode61` + RRF without fake fallbacks; `SentenceTransformerTrainer` + `MultipleNegativesRankingLoss` + column `prompts={"anchor": ...}` + `bf16=True, fp16=False, push_to_hub=False, report_to="none"`) and explicitly exclude all unapproved stacks.
5. **VIP-07 Candidate Separation:**
   - Multiple active `codex/vip07-*` worktrees exist on the host (`codex/vip07-evidence-first-discovery`, `codex/vip07-p12-exec-20261204`, `codex/vip07-p2-a-ordered-video-20261204`, `codex/vip07-p42-exec-20261204`, `codex/vip07-f68-task-20261204`). None are merged into `main@92788977`, and `01_CURRENT_STATE_AND_HANDOFF.md` records `VIP-07 NOT_ACTIVATED`.
   - **Resolution:** Zero dependency on unpublished `codex/vip07-*` branches; zero duplication of `src/vip_fvs/*`.

---

## 3. R3.1 / FT0 Document Availability & Formal Owner Request

A comprehensive filename and content search across both `<vip-research-worktree>` (`main@92788977`) and `<vip-eg2-spike-repo>` (`main@9bcc8c0f` and `origin/main@78a34995`) confirmed:

| Document | Status | Local Observation |
|---|---|---|
| `R3.1-finetuning-decision-package.md` | **`UNAVAILABLE_LOCALLY`** | Absent from both repositories (`find` returned zero matches). |
| `R3.1-FT0-authorization-checklist.md` | **`UNAVAILABLE_LOCALLY`** | Absent from both repositories (`find` returned zero matches). |

Only `docs/research/embeddinggemma2-cookbook-2026-12-01/FINE_TUNING_RESEARCH.md` (§2–§6) and `INTEGRATION_OPPORTUNITIES.md` (`O08`) are present locally.

### Formal Request to Owner (Non-Blocking for M0/M1/M2 Synthetic Work)
> **Owner Action Requested:** Please supply `R3.1-finetuning-decision-package.md` and `R3.1-FT0-authorization-checklist.md` (with verified SHA-256 digests) before any transition from M1 dry-run / M2 synthetic preparation to M3 real-model `FT0` execution.
>
> Per Owner Clarification 8 and `SPEC.md` §2.1, M0, M1, and M2 synthetic-prep proceed autonomously using `FINE_TUNING_RESEARCH.md` and `experiments/retrieval_quality/` as the local design basis, while enforcing a **hard fail-closed gate** in `experiments/eg2_research/ft0_package.py`:
> - `r3_1_reconciliation_status` defaults to `"PENDING_OWNER_R3_1_DOCS"`;
> - `r3_1_docs_reconciled` defaults to `False` and requires verified 64-hex lowercase SHA-256 digests (`r3_1_decision_package_sha256`, `r3_1_ft0_checklist_sha256`);
> - `accepted_efficacy_claim` in `eval_harness.py` remains `False` and `check_authorization_gate` returns `"BLOCKED"` until R3.1 reconciliation and all FT0 authorization flags are explicitly satisfied.

---

## 4. Complete Reuse & Duplication Audit Table

Every discovered resource across VIP (`main@92788977`), Spike (`9bcc8c0f` / `78a34995`), Cookbook (`39627b14`), and external/Owner inputs is classified below as **`REUSED`**, **`ADAPTED`**, **`UNAVAILABLE`**, or **`DELIBERATELY_EXCLUDED`**.

### 4.1 VIP Canonical Core, Gates, FVS & Existing Experiments (`main@92788977`)

| Resource / Path | Commit / Anchor | Disposition | Concrete Usage / Exclusion Rationale |
|---|---|---|---|
| `experiments/retrieval_quality/metrics.py` (`evaluate`) | `92788977` | **`REUSED`** | Imported via `retrieval_quality.metrics` in `eval_harness.py` for digest-bound `P@1/5/10`, `RR`, `nDCG@10`, `recall`, and explicit `unjudged`/`no_positive`/`not_found_in_ranked_pool`/`positive` populations. |
| `experiments/retrieval_quality/review_input.py` (`validate_review_csv`, `score_synthetic`, `BINARY_RELEVANCE_THRESHOLD`) | `92788977` | **`REUSED`** | Imported via `retrieval_quality.review_input` for pinned-SHA CSV validation (`Success@1/5/10`, `pooled_nDCG@10`, `synthetic_only=True`, `human_gold_accepted=False`). |
| `experiments/retrieval_quality/ai_panel_review.py` & `REVIEW_FIXTURE_PROTOCOL.md` | `92788977` | **`DELIBERATELY_EXCLUDED`** (for M0/M1); **`REUSED`** reference for M4 | 5+5 AI panel workflow belongs to M4/O13 conditional visual review; not executed in offline M1/M2. |
| `experiments/persistent_local_index/model_space.py` (`SemanticSpace`, `GenerationSpec`, `semantic_space_id`, `assert_same_space`) | `92788977` | **`REUSED`** | Imported via `persistent_local_index.model_space` in `provenance.py` to enforce baseline vs. adapted semantic-space isolation and fail-closed `SEMANTIC_SPACE_MISMATCH`. |
| `experiments/persistent_local_index/search.py` (`pts_instant`, `exact_top_k`, `exact_top_k_indexed`, `SearchHit`) | `92788977` | **`REUSED`** | `pts_instant` imported in `provenance.py`; `exact_top_k_indexed` bounded-materialization + deterministic tie-break (`-score`, `source_sha256`, `pts_instant`, `row_id`) referenced as canonical retrieval engine target. |
| `experiments/persistent_local_index/{storage,indexer,embedding,generation_provenance,local_model,media,model_profile,siglip2_native,cli}.py` | `92788977` | **`DELIBERATELY_EXCLUDED`** (from M1 edit); **`REUSED`** via boundary in M3/M4 | Frozen persistent-index experiment; `siglip2_native.py` is historical SigLIP2 path (not active per 2026-12-01 Owner decision). Keep untouched; M3/M4 product integration reuses core interfaces without rewriting. |
| `experiments/gate2_evidence_rebuild.py` | `92788977` | **`DELIBERATELY_EXCLUDED`** | Gate-2 historical rebuild helper; out of EG2 M1 scope. |
| `src/gate0/split.py` (`relation_components`, `freeze_relation_split`, `validate_post_freeze_relations`) | `92788977` | **`REUSED`** | `relation_components` imported via `gate0.split` in `contracts.py` to enforce connected-component group-disjoint splits across all leakage vectors. |
| `src/gate0/temporal.py` (`Rational`, `normalized_pts`, `SampleTarget`) | `92788977` | **`REUSED`** | Referenced/reused for exact integer PTS and rational timebase invariants; never `seconds * nominal_fps`. |
| `src/gate0/labels.py` (`CANONICAL_TIME_DOMAINS`, `_exact_rational`, `FAMILIES`) | `92788977` | **`REUSED`** | Canonical 8-domain time vocabulary (`SEMANTIC_SECONDS` .. `RENDERED_OUTPUT`) reused in `provenance.py`. |
| `src/gate0/egress.py` (`EgressGuard`, `EgressRequestContext`, `EgressDecision`) | `92788977` | **`REUSED`** (design/M3-M4 boundary) | Deny-by-default egress audit pattern referenced for M3/M4 cloud FT0 and MCP client disclosure gates; never modified. |
| `src/gate0/{canonical_json,config,config_freeze,d2_intake,evaluation,execution,failure,identity,inventory,launcher_attestation,media_experiment,policy,ranking,repeat,reviewer_envelope,run_state,cli}.py`, `adapters/`, `arms/`, `contracts/`, `feasibility/`, `media/`, `stages/` | `92788977` | **`DELIBERATELY_EXCLUDED`** (from modification) | Frozen Gate-0 synthetic protocol (`M3_SYNTHETIC_READY`); preserved untouched. |
| `src/gate1/canonical_json.py` (`canonical_bytes`, `sha256_digest`, `sha256_digest_bytes`) | `92788977` | **`REUSED`** | Imported via `gate1.canonical_json` in `provenance.py` and `contracts.py` for deterministic manifest, dataset, split, and config digests. |
| `src/gate1/contracts/types.py` (`EVIDENCE_CLASSES`, `ComparisonContract`, `Judgment`, `RankedCandidate`) & `src/gate1/evaluation.py` (`evaluate_comparison`, `INVALID_VALIDITY`) | `92788977` | **`REUSED`** | `gate1.contracts.types.EVIDENCE_CLASSES` imported directly in `contracts.py` (5 approved classes only). `evaluate_comparison` `INVALID_PROTOCOL` and `macro_hit_at_k` semantics reconciled in M0/M1; frozen Gate-1 code untouched. |
| `src/gate1/{artifacts,cli,harness,ranking,...}.py` | `92788977` | **`DELIBERATELY_EXCLUDED`** (from modification) | Frozen Gate-1 harness; preserved untouched. |
| `src/gate2/*` (`cli,decision,faults,measure,preregistration,recovery,runner,verify,workload`) | `92788977` | **`DELIBERATELY_EXCLUDED`** | Frozen Gate-2 workload/preregistration harness (`M3_SYNTHETIC_READY`); preserved untouched. |
| `src/gate3/*` (`pts,rational,temporal,stream_identity,refinement,authority,qc,...`) | `92788977` | **`REUSED`** (read-only temporal reference for M3/M4 `O14`); **`DELIBERATELY_EXCLUDED`** (editing/render/export) | Source-native PTS/timebase (`pts.py`, `rational.py`) informs temporal contracts; Gate-3 editing/render/export (`plan.py`, `render_adapter.py`, `timeline.py`) is parked per 2026-12-01 Owner scope. |
| `src/vip_fvs/*` (`local_semantic.py`, `semantic_index.py`, `retrieval_adapter.py`, `temporal_handles.py`, `bounded_admission.py`, `corpus_separation.py`, `cli.py`, `reels_*`, etc.) | `92788977` | **`DELIBERATELY_EXCLUDED`** (from duplication/edit); **`REUSED`** (target M4 candidate handoff interface) | Must NOT be duplicated, modified, or depended upon in M1 research code. `semantic_index.SemanticIndexEngine`, `local_semantic.CheckedLocalSemanticRuntime`, and `temporal_handles` define the future M4 candidate integration surface. |
| `codex/vip07-*` branches & worktrees | Local/remote Codex refs | **`DELIBERATELY_EXCLUDED`** | Unpublished active VIP-07 Codex candidate branches; strictly untouched and not depended upon. |

### 4.2 Read-Only Spike Repository (`<vip-eg2-spike-repo>`)

| Resource / Path | Spike Ref | Disposition | Concrete Usage / Exclusion Rationale |
|---|---|---|---|
| `src/vip_embed_spike/ballet_mr.py` (`select_duration_quantiles`, `factorial_cells`, `hash_ordered_frames`, `repeatability_summary`, `select_parent_moments`, `validate_pts_window`, `select_pts_grid`) | `78a34995` | **`ADAPTED`** | Pure functions ported into `experiments/eg2_research/provenance.py` and `eval_harness.py` with source SHA provenance header; `select_parent_moments` fixed to accept rational `Fraction` bounds alongside floats. |
| `src/vip_embed_spike/profiles.py` (`Profile`, `PROFILES`: `FINE`, `ACTION`, `CONTEXT`) | `9bcc8c0f` / `78a34995` | **`ADAPTED`** | Adapted into `provenance.py` as `EG2Profile` / `DEFAULT_EG2_PROFILES` (`FINE` 1s/32f/140t, `ACTION` 5s/40f/140t, `CONTEXT` 10s/32f/140t) with explicit `model_revision`, `stride_seconds`, and `space_id` binding. |
| `src/vip_embed_spike/media.py` (`VideoInfo`, `Segment`, `make_segments`, `_load_pts_manifest` validation rules) | `9bcc8c0f` / `78a34995` | **`ADAPTED`** | Pure PTS manifest validation rules (`validate_pts_manifest`) and segment invariants adapted into `provenance.py` without invoking `ffmpeg`/`ffprobe` in offline synthetic runs. |
| `src/vip_embed_spike/model.py` (`load_model`, `normalize_embedding`, `processor_receipt`, `embed_query`, `embed_video`) | `9bcc8c0f` / `78a34995` | **`ADAPTED`** | Normalization, FP16 rejection, `Retrieval-query` prompt contract, and `processor_receipt` schema adapted into `baselines.py` / `ft0_package.py` without loading weights. |
| `scripts/ballet_mr_experiment.py` (`synthetic_cpu_projection`) & `docs/research/ballet/wp5-training-feasibility.md` | `78a34995` | **`ADAPTED`** | Reference for WP5 dry-run gradient/parameter-update/save-reload smoke checks, implemented in pure `numpy` in `ft0_package.py` (zero `torch` required offline) with optional lazy `torch` hook. |
| `docs/research/ballet/concepts-v1.md` & `ballet-vocabulary-en-tr.csv` | `78a34995` / `33fd3b7b` | **`ADAPTED`** | 28-concept candidate taxonomy (`C01`–`C28`), required visible evidence, hard negatives, and EN/FR/TR aliases adapted into `baselines.py` (`BALLET_ALIAS_TABLE`) and `synthetic_fixtures.py`. |
| `docs/research/ballet/results-v1.md`, `docs/research/ballet/wp4-capability.md`, `docs/FINAL_EXPERIMENT_REPORT.md` | `9bcc8c0f` / `78a34995` | **`REUSED`** (evidence basis) | Historical local measurements (`MR01` WP1–WP6, 130-video pilot, MediaPipe 1.2.3 Universal Embedder & Pose Landmarker diagnostics) reconciled as baseline facts in M0 docs. |
| `src/vip_embed_spike/index.py` (`LocalIndex`), `scripts/search_ui.py`, `scripts/ballet_mr_compare_ui.py`, `scripts/{index_video,index_collection_context,refine_collection,search,cache_video_pts,evaluate_historical_queries,mediapipe_pose_preview,mediapipe_universal_eval,ballet_mr_prepare}.py` | `9bcc8c0f` / `78a34995` | **`DELIBERATELY_EXCLUDED`** | `LocalIndex` performs an unscalable full-table Python JSON+dot-product scan; `search_ui.py` / `ballet_mr_compare_ui.py` are pilot Gradio tools superseded by VIP's shared core + desktop/MCP architecture; MediaPipe/decode scripts invoke local media/FFmpeg/Gradio outside offline M1/M2 scope. |
| Spike `.venv/` (`Python 3.14.9`) & `local_data/` | Local external | **`DELIBERATELY_EXCLUDED`** | Read-only external environment and private pilot data; never imported, modified, or accessed. |

### 4.3 Cookbook Pack (`docs/research/embeddinggemma2-cookbook-2026-12-01/` @ `39627b14`)

| Resource / Notebook | Priority | Disposition | Concrete Usage / Exclusion Rationale |
|---|---|---|---|
| `notebooks/tutorials/Zero_Cloud_Hybrid_RAG_SQLite_FTS5_Gemma.ipynb` | `P1` | **`ADAPTED`** | Adapt SQLite FTS5 `unicode61` lexical sidecar + pure `rrf_fuse` (`sum(w_i/(k+rank_i))`) into `baselines.py`; **strip** `all-MiniLM-L6-v2`, fake `np.random.randn(384)` fallback, hard-coded canned-answer fallback, and all-row dense fetch. |
| `notebooks/docs/embeddinggemma/fine-tuning-multimodal-embeddinggemma-with-sentence-transformers.ipynb` | `P1R` | **`ADAPTED`** | Adapt `SentenceTransformerTrainer` + `MultipleNegativesRankingLoss` + column `prompts={"anchor": ...}` + `bf16=True, fp16=False, push_to_hub=False, report_to="none"` contract into `ft0_package.py`, adding concept-aware batching and modality-retention checks. |
| `notebooks/docs/embeddinggemma/inference-embeddinggemma-with-sentence-transformers.ipynb` | `P1` | **`ADAPTED`** (design/M3) | Task prompt registry checks, normalized dot-product, and MRL dimension truncation (`512/256/128`) design for `O01`/`O18`. |
| `notebooks/docs/embeddinggemma/multimodal-embeddinggemma-with-sentence-transformers.ipynb` | `P1` | **`ADAPTED`** (design/M3) | Reference/interleaved/audio input contracts (`O05`, `O06`, `O09`, `O16`) and encoder selection hygiene. |
| `notebooks/tutorials/{RAG_with_EmbeddingGemma,Agentic_RAG}.ipynb` | `P1` | **`ADAPTED`** (patterns only) / **`DELIBERATELY_EXCLUDED`** (stacks) | Extract grounded candidate response & bounded tool-loop orchestration (`O03`, `O07`); exclude Gemma 4, Jina, Qdrant, ADK, Opik, cloud fallback. |
| `notebooks/tutorials/Image_Segmentation.ipynb`, `notebooks/docs/capabilities/vision/{image,video}.ipynb`, `audio.ipynb`, `text/function-calling-gemma4.ipynb` | `P2` | **`ADAPTED`** (contracts only) / **`DELIBERATELY_EXCLUDED`** (generative models) | Extract 0–1000 coordinate transform/validation (`mediapipe_boundary.py`), ordered frame review, separate audio arm, and schema-validated tool-call lifecycle. |
| `notebooks/docs/embeddinggemma/fine-tuning-embeddinggemma-with-sentence-transformers.ipynb`, `notebooks/tutorials/EmbeddingGemma2_LiteRT_RAG.ipynb` | `P2` | **`DELIBERATELY_EXCLUDED`** (deferred to `O23`/`O20`) | Deferred unless alias baseline (`B1`) fails or MPS latency/RAM gap warrants LiteRT parity testing. |
| `notebooks/docs/core/{huggingface_vision_finetune_qlora,huggingface_text_finetune_qlora,distributed_tuning}.ipynb`, `Data_Parallel_Inference_JAX_TPU_v5e8.ipynb`, `.archive/Gemma/[Gemma_2]Finetune_with_Torch_XLA.ipynb`, plus 5 link-only notebooks (`Gemma_4_HDP_Agentic_Security`, `On_Device_AI`, `langchain`, `huggingface_text_full_finetune`, `[Gemma_3]Local_Agentic_RAG`) | `P3` | **`DELIBERATELY_EXCLUDED`** | Rejected generative SFT/QLoRA, unverified TPU/JAX stacks, LangChain/Agno/Ollama/Qdrant/HDP dependencies (`O24`, `O25`, `O26`, `O27`). |

### 4.4 External / Owner-Supplied Documents

| Resource | Location | Disposition | Concrete Status |
|---|---|---|---|
| `R3.1-finetuning-decision-package.md` | External / Owner | **`UNAVAILABLE`** | Flagged `UNAVAILABLE_LOCALLY`; formal Owner request issued (§3). Blocks final `FT0` authorization, not M0/M1/M2 synthetic work. |
| `R3.1-FT0-authorization-checklist.md` | External / Owner | **`UNAVAILABLE`** | Flagged `UNAVAILABLE_LOCALLY`; formal Owner request issued (§3). Blocks final `FT0` authorization, not M0/M1/M2 synthetic work. |

---

## 5. Workspace Isolation & Non-Mutation Verification (`MEASURED`)

Verification checks executed in `<vip-research-worktree>`:
- Active branch is `embeddinggemma2_multimodal_research` at `92788977033515770c58444592dbcc65fde31ae6` (`main` and `origin/main` share exact SHA `92788977033515770c58444592dbcc65fde31ae6`).
- Zero edits to `AGENTS.md`, `PRODUCT.md`, `docs/INDEX.md`, `src/*`, `schemas/*`, `scripts/*`, `experiments/persistent_local_index/*`, `experiments/retrieval_quality/*`, `tests/gate*`, `tests/vip_fvs/*`, or historical Gate 0–3 receipts.
- Zero edits to `<vip-eg2-spike-repo>` (read-only inspection via `git` only).
- Active `codex/vip07-*` branches and worktrees (`codex/vip07-evidence-first-discovery`, `codex/vip07-p12-exec-20261204`, `codex/vip07-p2-a-ordered-video-20261204`, `codex/vip07-p42-exec-20261204`, `codex/vip07-f68-task-20261204`) remain untouched and unreferenced as runtime dependencies.
- All M0 docs live exclusively under `docs/research/eg2-multimodal-research-2026-12-04/`; all M1/M2-prep code lives under `experiments/eg2_research/`; all verification tests live under `tests/eg2_research/`; all generated dry-run receipts write only to gitignored `outputs/eg2_research/`.
