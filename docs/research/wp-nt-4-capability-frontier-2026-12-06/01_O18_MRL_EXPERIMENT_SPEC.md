# Lane A (`O18`): Matryoshka Representation Learning (MRL) & Retrieval Efficiency — Experiment Specification & Resource Proposal

**Date:** 2026-12-06  
**Work Package:** VIP WP-NT-4 Independent Non-Training Capability Frontier (Deliverable 1 / Lane A)  
**Opportunity ID:** `O18` (MRL Candidate Generation & Retrieval Efficiency)  
**Planning Status:** `SPEC_READY_AWAITING_OWNER_AUTHORIZATION` (Docs-Only Planning Cycle — zero model inference, zero model loading, zero dependency installs, zero code edits)  
**Canonical Evidence & Epistemic Scope:** Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) distinct from `NOT_OBSERVED` (availability/status condition, never an evidence class). Separates synthetic-vector infrastructure benchmarks (`Part A`, `synthetic_vector_infra_only = true`, `representation_quality_evidence = false`, `eg2_mrl_recall_status = "NOT_OBSERVED"`) from bounded genuine EmbeddingGemma 2 (`EG2`) `LOCAL_MPS` MRL parity and representation probes (`Part B`, `synthetic_only = true` until `Stage 1A` / `O22` real labeled data).

---

## 1. Mandatory Pre-Implementation Base-Branch Reconciliation

Before any future WP-NT-4 Python code, runner, or test file under `experiments/eg2_research/` or `tests/eg2_research/` is authored from this specification:

1. **Verified Git Topology Gap:** The active docs-planning worktree `independent_capability_frontier` sits at `92788977033515770c58444592dbcc65fde31ae6` (`== main@92788977`). That commit contains `experiments/persistent_local_index/` and `docs/research/embeddinggemma2-cookbook-2026-12-01/`, **but does NOT contain** `experiments/eg2_research/`, `tests/eg2_research/`, or `experiments/dataset_workbench/`.
2. **Required Ancestry Reconciliation:** No WP-NT-4 implementation code or tests may be written directly onto `92788977`. Any future authorized implementation branch MUST first reconcile cleanly onto:
   - `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5` (15 commits ahead of `92788977`; adds `experiments/eg2_research/*`, `tests/eg2_research/*`, and `docs/research/eg2-multimodal-research-2026-12-04/*`), **or preferably**
   - `dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686` (30 commits ahead of `92788977`; strictly contains `38fb035e` plus `experiments/dataset_workbench/*` and additive `eval_only` updates in `eg2_research/{contracts.py,eval_harness.py}`),
   via fast-forward or clean cherry-pick/merge of the `docs/research/wp-nt-4-capability-frontier-2026-12-06/` documentation commit.
3. **Pre-Write Verification Gate:** Before writing code, verify `git merge-base --is-ancestor 38fb035e7646756b7d41593994852bee3f7256e5 HEAD` (and `ddc591f7e2179c1b5b81607f2c4796833615b686` if consuming Workbench bundle schemas), verify a clean working tree, and enforce exclusive file ownership (zero edits to `experiments/dataset_workbench/*`, `src/vip_fvs/*`, `apps/*`, or active `codex/*` branches).

---

## 2. Verified EG2 MRL Support, Truncation & Re-Normalization Mechanics

All architectural and runtime claims below were verified directly against the pinned local model snapshot `<vip-eg2-spike-repo>/models/embeddinggemma-2/{config.json,modules.json,config_sentence_transformers.json,1_Pooling/config.json,README.md}`, Cookbook reference `docs/research/embeddinggemma2-cookbook-2026-12-01/notebooks/docs/embeddinggemma/inference-embeddinggemma-with-sentence-transformers.ipynb`, `docs/research/embeddinggemma2-cookbook-2026-12-01/CAPABILITY_REPORT.md` (§3.1, §5), and installed `sentence_transformers 6.3.0` (`sentence_transformer/model.py:769-1015`, `util/tensor.py:164-194`).

### 2.1 Supported MRL Dimensions & Model-Card Quality Cliff

| Tier | Compression Ratio | Status in Local Config / Model Card | Model Card MTEB (Multilingual v2) | Model Card MTEB (Eng v2) | Model Card MIEB (Lite) | Model Card MMEB (v2 Overall) | Model Card MSEB (Retrieval) | Model Card MAEB |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| **`768-D` (Native)** | `1:1` | `text_config.embedding_dim = 768`, `1_Pooling/config.json:embedding_dimension = 768` | `61.36` | `68.46` | `65.67` | `59.01` | `69.54` | `49.87` |
| **`512-D`** | `1:1.5` | Trained / recommended MRL tier | `61.17` | `68.41` | `65.34` | `58.38` | `69.18` | `49.76` |
| **`256-D`** | `1:3` | Trained / recommended MRL tier | `60.41` | `67.78` | `64.16` | `56.24` | `66.76` | `49.13` |
| **`128-D`** | `1:6` | Trained / recommended MRL tier *(text-oriented)* | `57.89` | `65.68` | `59.97` | **`45.65`** | **`56.71`** | `47.28` |

Key verified facts and boundaries:
1. **Recommended Tiers vs. `[128..768]` Prefix Note:** Cell 34 of `inference-embeddinggemma-with-sentence-transformers.ipynb` notes that EG2 supports any output prefix in `[128..768]`, **however** only `768`, `512`, `256`, and `128` are trained/recommended and benchmarked MRL tiers (`README.md` §3).
2. **`128-D` Multimodal & Audio Quality Cliff:** As documented in `<vip-eg2-spike-repo>/models/embeddinggemma-2/README.md`, `256-D` stays close to `768-D` (`MMEB v2 59.01 -> 56.24`, `MSEB 69.54 -> 66.76`), whereas **`128-D` drops sharply on multimodal (`MMEB v2 59.01 -> 45.65`, `-13.36`) and audio retrieval (`MSEB 69.54 -> 56.71`, `-12.83`)**. The Model Card explicitly cautions that *"128d is best suited to text-only workloads"* and *"should be validated against your own workload before adoption."* Consequently, `O18` must never adopt `128-D` standalone for multimodal video/image search without passing explicit oracle-recall and retrieval-quality gates.
3. **Non-Equivalence of Arbitrary Dimensionality Reduction:** Arbitrary PCA, SVD, or random projections (e.g., Johnson-Lindenstrauss) are **not** equivalent to trained Matryoshka Representation Learning (`MRL`). EG2's contrastive objective explicitly concentrates semantic variance into the leading `[0:d]` prefix coordinates so that prefix slices remain aligned across text, image, audio, and video without fitting a corpus-dependent projection matrix. Post-hoc PCA/SVD/random projection requires separate basis fitting, drifts when corpus distributions change, breaks prefix compatibility with `model.encode(..., truncate_dim=d)`, and is **out of scope / prohibited** as a substitute for EG2 MRL prefix truncation.

### 2.2 Exact `modules.json` & `SentenceTransformer._inference` Truncation Pipeline Trap

Inspecting `<vip-eg2-spike-repo>/models/embeddinggemma-2/modules.json` and `sentence_transformers 6.3.0` (`sentence_transformer/model.py:769-1015`, `util/tensor.py:164-194`) reveals the exact execution order:

```text
Input -> [0: Transformer] -> [1: Pooling (mean, 768)] -> [2: Normalize (L2 unit-norm 768-D)]
      -> truncate_embeddings(out_features["sentence_embedding"], truncate_dim)   # slices [..., :d] AFTER 2_Normalize!
      -> IF normalize_embeddings=True: torch.nn.functional.normalize(embeddings, p=2, dim=1)
      -> ELSE (DEFAULT normalize_embeddings=False!): RETURNS UN-NORMALIZED d-DIM PREFIX!
```

Verified pipeline traps and mandatory invariants:
1. **`normalize_embeddings=False` Default Trap:** `SentenceTransformer.encode()` defaults to `normalize_embeddings=False` (`model.py:781`). Because `2_Normalize` runs **inside `self(features)` BEFORE `truncate_embeddings`** (`model.py:977-984`), calling `model.encode(..., truncate_dim=d)` without `normalize_embeddings=True` returns a **sub-unit-norm** `d`-dimensional prefix (`||v[:d]||_2 <= 1.0`). Using un-normalized truncated vectors in `persistent_local_index/search.py` (`_scores_for` computes `matrix @ query`, assuming unit norm so `dot == cosine`) silently corrupts ranking because rows with more energy in dimensions `[d:768]` are penalized relative to rows with energy concentrated in `[0:d]`, and `storage.py:_validate_vectors` (`_UNIT_NORM_TOLERANCE = 1e-4`) rejects non-unit vectors on index append.
2. **Mandatory Post-Slice L2 Re-Normalization & Finite Guard (`BF16` Norm vs. `storage.py` Persistence):**
   - Raw `BF16` `model.encode(..., truncate_dim=d, normalize_embeddings=True)` performs L2 normalization in `torch.bfloat16` before casting to `float32`, so `BF16` ULP rounding leaves `| ||v||_2 - 1.0 |` up to `7.61e-4..4.32e-3`—which exceeds `storage.py:_UNIT_NORM_TOLERANCE = 1e-4`.
   - Therefore, raw `BF16` `encode(..., truncate_dim=d, normalize_embeddings=True)` is used **solely** to measure direct-vs-post-hoc parity. **Every vector persisted to `float32` / `storage.py` MUST undergo explicit `float64` L2 re-normalization (`normalize_embedding`: `v64 = np.asarray(vec[:d], dtype=np.float64); norm = np.linalg.norm(v64); normalized = (v64 / norm).astype(np.float32)`) post-`encode()`**, rejecting `not np.isfinite(v64).all()` or `norm <= 1e-12` (zero-norm / degenerate prefix collapse) so that `| ||v||_2 - 1.0 | <= 1e-4` holds strictly in `float32`.
   - **Spike Wrapper Bypass on `truncate_dim`:** When `truncate_dim is not None`, `EG2LocalInferenceClient` bypasses `vip_embed_spike.model.{embed_query,embed_video}` (which hardcode `normalize_embeddings=False` and accept no `truncate_dim`) and invokes `model.encode(..., truncate_dim=d, normalize_embeddings=True)` directly, followed by `float64` finite/norm verification (`normalize_embedding`) before any `float32` persistence.
3. **Post-Hoc Prefix Equivalence & `BF16` Rounding Contract:**
   - In `sentence_transformers 6.3.0`, both `truncate_embeddings` and `torch.nn.functional.normalize` inside `_inference` execute in the model tensor's active dtype (**`torch.bfloat16`** on `LOCAL_MPS` default) before `.cpu()` and `_tensor_to_numpy` cast to `float32`.
   - In contrast, post-hoc truncation from a cached `float32` `768-D` array (`vec[:d] / ||vec[:d]||_2` computed in `float32` or `float64`) avoids `bfloat16` 7-bit mantissa quantization during re-normalization.
   - Because `bfloat16` has only 7 mantissa bits (~`2^-7 = 7.8125e-3` ULP relative spacing), comparing `BF16` direct `model.encode(..., truncate_dim=d, normalize_embeddings=True)` against `float32`/`float64` post-hoc slicing from `768-D` **can exceed `1e-5` purely from `BF16` rounding** (consistent with Lane B's measured `BF16` vs `FP32` floor of `3.71e-5` cosine distance and `8.61e-3` L2 distance in `docs/research/eg2-multimodal-research-2026-12-04/12_M2_LANE_B_FEASIBILITY_REPORT.md` §4).
   - **Mandatory Parity Contract (`O18`):**
     - All `BF16` direct-vs-post-hoc parity probes MUST use `eg2_research.provenance.repeatability_summary` and report `cosine_distance`, `max_l2_distance`, and `max_coordinate_delta`.
     - `BF16` direct vs `float32`/`float64` post-hoc tolerance: **`cosine_distance <= 1e-4`** and **`max_l2_distance <= 5e-3`**.
     - Strict **`<= 1e-6`** cosine/L2 parity applies **ONLY** when running an explicit `FP32` model control or casting the `768-D` post-hoc slice through `bfloat16` before `bfloat16` L2 re-normalization.

---

## 3. Representation Identity, Space Compatibility & Persistent Index Contract

### 3.1 `SemanticSpace` / `SpaceBinding` Per Dimension & Precision Separation

In `experiments/persistent_local_index/model_space.py`, `SemanticSpace` hashes nine immutable fields (`_SPACE_FIELDS`):
`(model_identity, frozen_revision, weights_sha256, processor_digest, image_preprocessing_digest, text_preprocessing_contract, embedding_dim, dtype, normalization)`.
In `experiments/eg2_research/eg2_local_inference.py:build_lane_b_space_binding` and `integration_candidates.py:build_candidate_space_binding`, `processor_digest` and `image_preprocessing_digest` additionally bind `vision_tokens_per_frame` (e.g., `140`) and `add_timestamps=False`.

To prevent silent cross-dimension or cross-precision mixing:
1. **Distinct `SpaceBinding` per `d`:** Every dimension `d in {768, 512, 256, 128}` MUST bind an independent `SemanticSpace(embedding_dim=d, normalization="l2", ...)` and `SpaceBinding` with a unique `space_id`. Queries and candidates MUST share both `embedding_dim` and `space_id`, enforced fail-closed by `assert_query_candidate_compatible(query_space_id, candidate_space_id)` (`experiments/eg2_research/provenance.py:284`).
2. **Explicit Separation of Inference `dtype` vs. Persistent Index Storage `dtype`:**
   - **Inference precision** (`bfloat16` on `LOCAL_MPS` default in `EG2InferenceProfile`, or `float32` control) governs model forward pass and `truncate_dim` rounding behavior and is recorded in `EG2InferenceProfile.dtype` / inference `SpaceBinding.space.dtype` (for inference receipts and `SpaceBinding` provenance).
   - **Persistent index vector storage dtype** in `experiments/persistent_local_index/{storage.py,indexer.py,search.py}` is **strictly `float32`** (`<f4` little-endian `np.memmap` in `vectors.f32`; `storage.py:522` and `indexer.py:69` reject any `spec.space.dtype != "float32"`).
   - **Invariant:** Never store `bfloat16` raw vectors in `vectors.f32` and never conflate inference precision (`bfloat16`) with persistent index storage dtype (`float32`) when validating `SemanticSpace` compatibility. A persistent `float32` index generated from `BF16` inference MUST bind its provenance explicitly to the source `EG2InferenceProfile` (`dtype="bfloat16"`, `vision_tokens_per_frame=140`) while declaring storage `dtype="float32"` in the index `GenerationSpec` (e.g., via explicit `inference_precision` metadata on the attestation/receipt, never mutating `storage.py`'s `float32` check or mixing `FP32`-inferred and `BF16`-inferred generations under one `space_id`).

### 3.2 `persistent_local_index/` Audit & Additive Two-Stage Shortlist Contract

Direct inspection of `experiments/persistent_local_index/` confirms:
- `model_space.py:34` sets module default `EMBEDDING_DIM = 768`, **but** `SemanticSpace.embedding_dim` is already parameterized and propagated across `semantic_space_id()`, `indexer.py:73` (`spec.space.embedding_dim * 4`), `storage.py:524-531`, and `search.py:534,550,660,1255,1275,1408`.
- `storage.py:211-262` (`_reject_sibling_generation_with_other_space`) and `search.py:600-630` (`_raise_if_sibling_space_conflicts`) **fail closed** with `SEMANTIC_SPACE_MISMATCH:embedding_dim` if two generations with different `embedding_dim` values live under the same `index_root/generations/`. Therefore, standalone MRL indexes for `d in {512, 256, 128}` MUST reside in separate `index_root` directories (or use an explicitly coupled two-stage generation layout), never as unlinked sibling directories under one `index_root`.
- `search.py` currently has **zero** MRL truncation or two-stage shortlist logic. `exact_top_k_indexed` and `_exact_top_k_located_indexed` perform a single full-matrix `_scores_for(matrix, query_vector)` scan followed by `_select_candidate_rows` and bounded SQLite metadata fetching.

**Additive Two-Stage Shortlist Contract (`M2_{d,k}`):**
To benchmark and (if accepted) support two-stage shortlist + exact `768-D` rerank without breaking `exact_top_k` or existing `exact_top_k_indexed` contracts:
1. **Stage 1 (Shortlist Scan on `d`-dim Memmap):**
   - Given a `d`-dim unit-normalized `float32` query prefix `q_d` (compatible with the `d`-dim Stage-1 space) and `d`-dim memmap `matrix_d` (`shape=(N, d)`, `dtype=<f4`), compute exact float32->float64 dot products via `_scores_for(matrix_d, q_d)`.
   - Select candidate `row_id`s using `_select_candidate_rows(scores_d, remaining_mask, needed=k_shortlist)` semantics: **every row tied at the `k_shortlist`-th descending score threshold MUST be included in the shortlist** (tie-cohort preservation), and if inactive/missing metadata rows leave fewer than `top_k` active returnable hits in `Stage 2`, expand deterministically to the next Stage-1 score cohort (mirroring `exact_top_k_indexed` lines 299-330).
2. **Stage 2 (Sparse `768-D` Exact Rerank):**
   - Given the bounded list `shortlist_rows` (`len >= k_shortlist` only on exact boundary ties), read **only** `matrix_768[shortlist_rows, :]` (`k_shortlist` rows of `768 * 4 = 3,072` bytes each) from the `768-D` `vectors.f32` memmap—never scanning the full `N x 768` matrix.
   - Re-score `shortlist_rows` with the full `768-D` unit-normalized query `q_768` (`_scores_for(matrix_768[shortlist_rows], q_768)`), fetch metadata only for `shortlist_rows` (or winning Stage-2 cohort via `fetch_sample_metadata` / `fetch_located_sample_metadata`), and rank using the **exact canonical deterministic total order** (`_sort_key` in `search.py:146-153`):
     `(-score_768, source_sha256.encode("utf-8"), pts_instant(pts, timebase_num, timebase_den), row_id)`.
   - Keep `exact_top_k` (`search.py:156`) untouched as the frozen single-stage `768-D` oracle, and enforce `N_d == N_768` plus row-ID `1:1` generation alignment (`parent_768_generation_id` + `parent_768_committed_rows`) fail-closed before scanning.

---

## 4. Experimental Arms, Metrics & 400-Hour (`1.872M` Windows) Scaling Projections

### 4.1 Experimental Arms

| Arm ID | Mode | Indexed Vector Dim | Query Dim | Stage 1 Scan | Stage 2 Rerank | Purpose |
|---|---|---:|---:|---|---|---|
| **`M0`** | Oracle exact baseline | `768` | `768` | Full `768-D` `_scores_for` | None | Frozen exact cosine reference (`exact_top_k_indexed`) |
| **`M1_512`** | Standalone MRL | `512` | `512` | Full `512-D` `_scores_for` | None | `1:1.5` storage/RAM reduction without `768-D` store |
| **`M1_256`** | Standalone MRL | `256` | `256` | Full `256-D` `_scores_for` | None | `1:3` storage/RAM reduction without `768-D` store |
| **`M1_128`** | Standalone MRL | `128` | `128` | Full `128-D` `_scores_for` | None | `1:6` storage/RAM reduction (cliff control) |
| **`M2_{d,k}`** | Two-stage MRL shortlist + exact `768-D` rerank | `d` + `768` (`d in {512, 256, 128}`) | `d` + `768` | Full `d`-D scan for `k_shortlist in {20, 50, 100, 200, 500}` (with tie-cohort preservation) | Exact `768-D` `_scores_for` on `shortlist_rows` + canonical `_sort_key` | Decouples hot scan working-set RAM (`d`-D) from final ranking precision (`768-D`) |

*(Total two-stage grid: `3` reduced dimensions x `5` `k_shortlist` values = `15` `M2_{d,k}` configurations, evaluated purely in-memory/on-disk over already-computed vectors—**zero** extra model inference per `(d, k_shortlist)` arm!)*

### 4.2 Required Metrics

1. **Retrieval Quality Metrics (Genuine EG2 / Labeled Sets Only — NEVER on Synthetic-Vector `Part A`):**
   - Computed via `eg2_research/eval_harness.py` (`evaluate_arm_rankings` / `compare_arms`) in both `strict` and `broad_inclusive` modes, preserving `UNKNOWN`/`UNJUDGED` states without grade coercion:
     `P@1`, `P@5`, `P@10`, `MRR`, `nDCG@10` (plus paired group deltas & `paired_group_bootstrap_ci` when `n_groups >= 10`, or explicit `UNDERPOWERED_EXPLORATORY` flag when `n_groups < 10`).
2. **Oracle Fidelity Metrics (Against `M0` `768-D` Exact Top-`K`):**
   - `recall@K_shortlist`: fraction of `M0`'s top-`K` (`K in {5, 10, 20}`) rows captured in `M2_{d,k}`'s Stage-1 `shortlist_rows` (and final top-`K` match rate after Stage-2 rerank).
   - `jaccard@K`: `|topK(arm) & topK(M0)| / |topK(arm) | topK(M0)|` for `K in {5, 10, 20}`.
   - Rank correlation on `M0`'s top-`100` rows: Kendall's $\tau_b$ and Spearman's $\rho$ comparing `M1_d` and `M2_{d,k}` orderings against `M0`'s top-`100` order.
   - Deterministic tie-order parity (`100%` match vs `exact_top_k` on equal-score tie cohorts).
3. **Systems Efficiency Metrics:**
   - **Query latency (ms):** Cold-open (fresh `memmap` + SQLite open + active mask load) and warm-cache (pre-opened memmap, median/P50 and P95 across repeated queries).
   - **Memory footprint:** Peak process RSS (`resource.getrusage(RUSAGE_SELF).ru_maxrss` -> bytes, platform-aware per `eg2_local_inference.py:74-79`) and Stage-1 `memmap` working-set bytes (`N * d * 4`).
   - **Storage & I/O footprint:** Exact vector file bytes on disk (`vectors.f32` / Stage-1 + Stage-2 files), SQLite/receipt metadata bytes, and Stage-2 `768-D` random-read bytes per query (`len(shortlist_rows) * 768 * 4`).

### 4.3 Verified 400-Hour (`1.872M` Windows) Storage, RAM & I/O Projections

From `CAPABILITY_REPORT.md` §5, an illustrative 400-hour archive with non-overlapping multi-scale windows totals **`1,872,000` rows** (`144,000` `CONTEXT` + `288,000` `ACTION` + `1,440,000` `FINE`). All vector byte figures below use exact `float32` (`4` bytes/element, `1 GiB = 1,073,741,824 B`):

| Configuration | Raw Vector Bytes (`N = 1,872,000`) | Raw Vector Size (`GiB`) | Hot Scan `memmap` Working Set | Relative Scan RAM vs `M0` | Total Vector Disk vs `M0` | Stage-2 `768-D` Read / Query (`k=100` / `k=500`) |
|---|---:|---:|---:|---:|---:|---|
| **`M0` (`768-D` standalone)** | `5,750,784,000 B` | **`5.36 GiB`** | `5.36 GiB` | `1.00x` | `1.00x` | `0 B` (full scan) |
| **`M1_512` (`512-D` standalone)** | `3,833,856,000 B` | **`3.57 GiB`** | `3.57 GiB` | `1.50x` smaller | `0.67x` | `0 B` |
| **`M1_256` (`256-D` standalone)** | `1,916,928,000 B` | **`1.79 GiB`** | `1.79 GiB` | **`3.00x` smaller** | **`0.33x`** | `0 B` |
| **`M1_128` (`128-D` standalone)** | `958,464,000 B` | **`0.89 GiB`** | `0.89 GiB` | `6.00x` smaller | `0.17x` | `0 B` |
| **`M2_{256,k}` (`256-D` + `768-D`)** | `7,667,712,000 B` | **`7.14 GiB`** | **`1.79 GiB`** | **`3.00x` smaller** | `1.33x` | `307,200 B` (**`300 KiB`**) / `1,536,000 B` (**`1.46 MiB`**) |
| **`M2_{128,k}` (`128-D` + `768-D`)** | `6,709,248,000 B` | **`6.25 GiB`** | **`0.89 GiB`** | `6.00x` smaller | `1.17x` | `307,200 B` (**`300 KiB`**) / `1,536,000 B` (**`1.46 MiB`**) |

**Mandatory Scaling & Overhead Caveats:**
1. **SQLite, Thumbnails & Page-Cache Exclusion:** The `5.36 / 3.57 / 1.79 / 0.89 GiB` and `7.14 GiB` figures measure **raw `float32` vector storage ONLY**, before `index.sqlite` (`source_objects`, `source_locations`, `samples`, B-tree indexes, WAL), `thumbs/*.jpg` caches, partial-window / overlapping-stride adjustments, or OS page-cache duplication.
2. **Latency Extrapolation Boundary:** Historical Attempt 4 (`docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md`) measured **`47.69 ms` median** (`~48.52 ms` p95) at `320,000` `768-D` rows after metadata-materialization optimization, where the `768-D` matvec scan itself took `39–42 ms`. Linear scaling to `1.872M` rows (`5.85x`) motivates MRL (`~230–280 ms` projected `768-D` scan vs `~77–95 ms` projected `256-D` scan), **but actual `1.872M` latency and RSS on current hardware remain `NOT_OBSERVED` until measured in `Part A`**.

---

## 5. Strictly Decoupled Sub-Protocols (`Part A` vs. `Part B`)

### 5.1 Verified Pre-Existing Artifact State (No Cached Raw Vectors)

Direct inspection of `embeddinggemma2_multimodal_research/outputs/eg2_research/{lane_b,probes_p1_p2}/` confirms that **neither Lane B nor Probes P1/P2 persisted raw `768-D` `.npy` or `.f32` vector arrays** (only JSON result summaries, `inference_receipts.jsonl`, `preflight_receipt.json`, `resource_ledger.json`, `roi_manifest.json`, and fixture media live in those directories). Furthermore, private spike `local_data/` is **not authorized** for unapproved access. Therefore, `O18` cannot piggyback on previously cached `768-D` vectors and MUST separate infrastructure benchmarking (`Part A`) from bounded `EG2` inference (`Part B`).

### 5.2 `Part A` — Synthetic-Vector Infrastructure Benchmark (`CPU/NumPy` Only, Zero Model Inference)

1. **Scope & Prohibition:** Pure Python + NumPy + `persistent_local_index/` on CPU. **Zero** `torch`, `transformers`, `sentence_transformers`, MPS, or model weights loaded.
2. **Scale Sweep:** `N in {10_000, 100_000, 320_000, 1_872_000}` rows:
   - `10_000`, `100_000`, and `320_000` exercise full `storage.py` (`index.sqlite` + `open_generation_for_query`) end-to-end across the full arm sweep (`M0`, `M1_{512,256,128}`, `M2_{d,k}` for `d in {512,256,128}` and `k_shortlist in {20,50,100,200,500}`) with cold and warm timings (`>= 20` warm queries + `>= 3` cold opens per scale).
   - `1_872_000` executes directly over raw `np.memmap` (`vectors.f32`, `7.141 GiB` for `256+768`) + a lightweight deterministic `active_mask` / `SampleMeta` stub (bypassing full `index.sqlite` creation) for `M0`, `M1_256`, and `M2_{256,100}` so total `Part A` temp disk stays strictly within `<= 8 GiB` (`7.141 GiB < 8.0 GiB`, avoiding `~0.9–1.3 GiB` for two `1.872M`-row `index.sqlite` DBs; cleaned up on completion unless retention is explicitly requested, and skipping `1.872M` `M2_{512,*}` simultaneous co-residence).
3. **Deterministic Synthetic-Vector Fixtures (`seed = 20261206`):**
   - Generate unit-normalized `float32` `768-D` vectors with controllable prefix-energy concentration (e.g., decaying variance across coordinate blocks so `[:256]` and `[:512]` correlate monotonically with `768-D` dot products—purely for exercising shortlist recall plumbing, **never** claimed as EG2 model quality) plus explicit **adversarial edge fixtures**:
     - Equal-score tie cohorts straddling the `k_shortlist` boundary (`row_id` tie-cohort expansion check);
     - Mixed active/inactive masks (`active=0` rows injected at top Stage-1 scores to verify Stage-2 fallback cohort expansion);
     - Multi-timebase rational PTS ties (`1/3 s == 2/6 s` in `pts_instant`) to verify `100%` deterministic `_sort_key` equivalence against `exact_top_k`.
4. **Mandatory Non-Claim Metadata (Fail-Closed Schema Invariant):**
   Every `Part A` JSON output and receipt MUST emit:
   - `"representation_quality_evidence": false`
   - `"synthetic_vector_infra_only": true`
   - `"eg2_mrl_recall_status": "NOT_OBSERVED"`
   - `"evidence_class": null`

### 5.3 `Part B` — Genuine EG2 MRL Quality & Parity Probe (`LOCAL_MPS`, Requires Owner Grant)

1. **Execution Mode:** Strictly offline `LOCAL_MPS`, `dtype = "bfloat16"` (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`), `0` optimizer steps, `0` checkpoints, `model.safetensors` SHA-256 verified pre- and post-run (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`).
2. **Input Budget (`<= 80` Cumulative Inclusive MPS Inputs):**
   - **Primary cached `768-D` corpus + queries (`<= 68` inputs):** Deterministic synthetic multimodal probe set (`seed = 20261206`, reusing Lane B / P1 / P2 fixture generators: text queries with `prompt_name="Retrieval-query"` and `prompt_name=None`, synthetic pose/scene PNG images, and `16f` CFR MP4 clips with `vision_tokens_per_frame=140`, `do_sample_frames=False`, `add_timestamps=False`). Each item is encoded **once** at native `768-D` and its unit-normalized `float32` vector is persisted to `<output_dir>/vectors_768.npy` (`<= 68 * 768 * 4 = 208,896 B`, i.e. `~0.20 MiB`) alongside `inference_receipts.jsonl`.
   - **Direct `truncate_dim` Parity Probes (`<= 9` inputs):** `3` representative inputs (`1` text query, `1` PNG image, `1` `16f` CFR video) encoded by bypassing `vip_embed_spike.model.{embed_query,embed_video}` and calling `model.encode(..., truncate_dim=d, normalize_embeddings=True)` directly in `EG2LocalInferenceClient` across `d in {512, 256, 128}` (`3 * 3 = 9` inputs). Raw `BF16` outputs are compared against post-hoc `[:d] + float64 L2-norm` slices of their cached `768-D` vectors solely under the `BF16` parity contract (`cosine_distance <= 1e-4`, `max_l2_distance <= 5e-3`), and any persisted `float32` representation undergoes `float64` `normalize_embedding` verification.
   - **Repeatability Controls (`<= 3` inputs):** `1` text, `1` image, and `1` video re-encoded (`<= 1e-4` cosine distance repeatability check).
   - **Total Reserved MPS Inputs:** `<= 68 + 9 + 3 = 80` cumulative inclusive inputs (`LaneBResourceGuard` hard ceiling `max_encoded_inputs = 80`).
3. **What `Part B` Establishes vs. What Awaits `Stage 1A` / `O22` Real Data:**
   - **Established by `Part B` (on cached synthetic/cleared inputs):** (a) real `EG2` `BF16` `truncate_dim={512,256,128}` + `normalize_embeddings=True` parity vs post-hoc slicing from cached `768-D` `.npy` vectors; (b) non-zero / finite norm stability across text, image, and video prefixes; (c) actual `EG2` semantic-space oracle fidelity (`recall@K_shortlist`, `jaccard@K`, Kendall/Spearman) on synthetic text-to-video and image-to-video pools; and (d) reusable cached `.npy` + `SpaceBinding` verification.
   - **Explicitly `NOT_OBSERVED` in `Part B` (Awaits `Stage 1A` / `O22` Real Data):** Real-archive ballet `P@5` / `nDCG@10` lift or degradation under MRL truncation (`ballet_efficacy_claimed = false`), dark-stage/ensemble occlusion effects under `128-D`/`256-D`, and powered paired comparisons (`power_status = "UNDERPOWERED_EXPLORATORY"` whenever `n_groups < 10`, per `eval_harness.py:144`). Once cleared `Stage 1A` / `O22` `768-D` vectors are cached in a separate authorized run, the exact same offline `O18` evaluator replays `M0`, `M1_d`, and `M2_{d,k}` at **zero** additional MPS cost.

---

## 6. Hard Resource Ceilings, Acceptance Criteria, Failure Conditions & Stopping Rules

### 6.1 Hard Resource Ceilings

| Dimension | `Part A` Ceiling (`CPU/NumPy` Infra) | `Part B` Ceiling (`LOCAL_MPS` EG2 Probe) | Enforcement Mechanism |
|---|---|---|---|
| **Wall-Clock / Compute Time** | `<= 600.0 s` CPU wall-clock | `<= 120.0 s` cumulative `LOCAL_MPS` *(incl. `model_load`)* | `LaneBResourceGuard.record_mps_elapsed` + explicit CPU step timeout |
| **Encoded MPS Inputs** | `0` *(zero `torch`/model imports)* | **`<= 80` cumulative inclusive** *(<=68 primary + <=9 parity + <=3 repeats)* | `LaneBResourceGuard.reserve_inputs` pre-encode ledger flush |
| **Memory (`RSS`)** | `<= 10 GiB` peak process RSS | Inherited `BF16` MPS envelope (`~1.7–2.5 GiB` RSS) | `_process_rss_bytes()` sampled after each scale/encode |
| **Disk Footprint** | `<= 8 GiB` temp disk *(full `storage.py` at `10k..320k`; raw `np.memmap` + stub at `1.872M` = `7.141 GiB < 8.0 GiB`; cleaned up post-run)* | **`<= 64 MiB`** persistent cached `.npy` vectors + receipts + fixtures | `LaneBResourceGuard.check_artifact_footprint` (`max_artifact_bytes = 67_108_864`) |
| **Network / Training / Media** | `0` network, `0` real media, `0` training | `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `0` weight updates, `0` real media | `enforce_offline_env()`, `verify_model_snapshot_fingerprints()`, `verify_post_run_model_integrity()` |

### 6.2 Acceptance Criteria

1. **Pipeline & Equivalence Correctness:**
   - `100%` of persisted `float32` truncated vectors (`512`, `256`, `128`) are finite and unit-normalized via explicit post-`encode()` `float64` L2 re-normalization (`normalize_embedding`), satisfying `| ||v||_2 - 1.0 | <= 1e-4` (`storage._UNIT_NORM_TOLERANCE`).
   - Raw `BF16` `model.encode(..., truncate_dim=d, normalize_embeddings=True)` outputs (used solely for parity measurement, where `BF16` ULP rounding allows `| ||v||_2 - 1.0 |` up to `7.61e-4..4.32e-3`) achieve **`cosine_distance <= 1e-4`** and **`max_l2_distance <= 5e-3`** vs post-hoc `768-D` `float64`-normalized slices across text, image, and video (and `<= 1e-6` if an `FP32` or `bfloat16`-casted parity control is run).
   - `Part A` two-stage shortlist (`M2_{d,k}`) achieves **`100%` deterministic tie-order parity** with `exact_top_k` on equal-score tie cohorts and inactive-row expansion cases, and executes `assert_query_candidate_compatible` fail-closed on cross-dimension queries.
2. **Two-Stage Candidate Adoption Gate (on `M2_{d,k}`):**
   - Selected `(d, k_shortlist)` achieves **`recall@10 >= 0.98`** (of `M0` `768-D` exact top-10) on genuine `EG2` (`Part B` and future `Stage 1A`/`O22`) vectors, **`>= 2.0x` reduction in Stage-1 scan `memmap` working-set RAM** (satisfied structurally by `d <= 256`, `3.0x`), and measured warm P50 latency improvement over `M0` at `N >= 320,000`.
3. **Standalone `128-D` Adoption Guard:**
   - Standalone `M1_128` is rejected for multimodal search unless it meets workload `P@5` / `recall@10` thresholds on `O22` real multimodal queries (`NOT_OBSERVED` in `Part A/B`).

### 6.3 Failure Conditions & Fail-Closed Stopping Rules

Execution MUST halt immediately and record failure state (`no silent fallback`) on any of:
1. **Non-Finite or Zero-Norm Vector:** Any `NaN`/`Inf` coordinate or post-slice norm `<= 1e-12` (`VECTOR_NON_FINITE` / `VECTOR_NOT_UNIT_NORM`).
2. **`BF16` Parity Breach:** Any `Part B` direct-`truncate_dim` vs post-hoc slice probe exceeds `cosine_distance > 1e-4` or `max_l2_distance > 5e-3` (halt and inspect `sentence_transformers` / `modules.json` behavior before indexing).
3. **Resource Ceiling Breach:** Any `LaneBResourceGuard` limit (`> 80` MPS inputs, `> 120.0 s` MPS, `> 64 MiB` Part B disk) or `Part A` limit (`> 600 s` CPU, `> 10 GiB` RSS, `> 8 GiB` temp disk) raises `CeilingExceededError` fail-closed.
4. **Model Integrity or Offline Breach:** Missing `HF_HUB_OFFLINE=1`, unavailable MPS (`STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK`), or pre/post `model.safetensors` SHA-256 mismatch (`POST_RUN_BASELINE_MUTATED`).
5. **`128-D` Multimodal Recall Collapse:** If `128-D` drops `recall@100 < 0.90` against `768-D` on `Part B` multimodal queries, record the measured collapse verbatim and exclude `128-D` from standalone multimodal index candidates.

---

## 7. Six-Cycle Iterative Refinement Summary (`O18`)

| Cycle | Focus Lens | Key Defect / Risk Caught | Concrete Refinement Embedded in This Spec |
|---|---|---|---|
| **Cycle 1** | Authority & Branch Scope | `independent_capability_frontier@92788977` lacks `experiments/eg2_research/` and `outputs/eg2_research/{lane_b,probes_p1_p2}/` cached no raw `.npy` vectors. | Locked mandatory §1 base-branch reconciliation onto `38fb035e`/`ddc591f7` before any code; decoupled `Part A` (CPU) from `Part B` (MPS `.npy` caching). |
| **Cycle 2** | Technical Config & API Truth | `SentenceTransformer.encode()` defaults to `normalize_embeddings=False` while `truncate_embeddings` runs **after** `2_Normalize` in `torch.bfloat16`; `128-D` drops `MMEB v2` by `13.36` pts. | Mandated post-slice L2 re-normalization with finite/norm guard, documented `BF16` rounding floor (`<= 1e-4` cos / `<= 5e-3` L2), and banned arbitrary PCA/SVD equivalence claims. |
| **Cycle 3** | Experimental Validity & Confounders | Conflating synthetic-vector infra speedups with `EG2` semantic quality, or reusing `eval_harness` without `n_groups < 10` power warnings. | Forced `Part A` non-claim flags (`representation_quality_evidence=false`, `eg2_mrl_recall_status="NOT_OBSERVED"`) and isolated `Part B` underpowered/synthetic caveats. |
| **Cycle 4** | Systems Scaling & Ceilings | Simultaneous multi-dimension `1.872M` matrices could exceed `8 GiB` temp disk / `10 GiB` RSS; `storage.py` rejects sibling generations with differing `embedding_dim`. | Bounded `1.872M` sweep to sequential `M0`/`M1_256`/`M2_{256,100}` (`7.14 GiB` max), separate `index_root`s, and explicit `Stage-2` `_select_candidate_rows` tie-cohort expansion. |
| **Cycle 5** | Epistemic & Data Blockers | `SpaceBinding.space.dtype` (`bfloat16` inference vs `float32` memmap) could trigger `VECTOR_DTYPE_UNSUPPORTED` or cross-space pollution. | Separated inference precision (`bfloat16` in `EG2InferenceProfile`) from `float32` persistent storage dtype (`<f4`), preserving `space_id` isolation per `d`. |
| **Cycle 6** | Cross-Deliverable Convergence | `O18` input/MPS/disk ceilings must compose cleanly with `O16` (Lane B) and `O09` (Lane C) in `05_DEPENDENCY_AWARE_PLAN.md` and `07_CONSOLIDATED_AUTHORIZATION_REQUEST.md`. | Froze `Part B` at `<= 80` inclusive MPS inputs, `<= 120.0 s` MPS, `<= 64 MiB` disk so combined `Option C` (`O18 + O16`) fits cleanly under `<= 128` inputs and `<= 300.0 s` MPS. |
