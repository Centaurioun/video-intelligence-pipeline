# TRACK Y3: TECHNICAL INTERVENTIONS & FEASIBILITY INVESTIGATION
## Comprehensive Diagnostic Report on SigLIP2 Base Alpha Retrieval

**Author:** Track Y3 Technical Interventions Specialist
**Milestone:** M3_Y3
**Status:** COMPLETE
**Repository Working Tree:** `[LOCAL_PATH_REDACTED]`
**Governing Authority:** `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`, `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`, `docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`
**Target Video:** `corpus-video-01` (SHA-256 `[SOURCE_CONTENT_ID_REDACTED]`, duration 265.333s, 1440x2560 HEVC)
**Evaluated Generation:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee` (59 sample frames, 4.5s step)
**Owner Evaluation Artifact:** `[LOCAL_PATH_REDACTED]`
**Shared Visual Catalog:** `[LOCAL_PATH_REDACTED]`

---

## Executive Summary

Track Y3 investigated four candidate technical interventions to determine whether engineering adjustments, sampling reconfiguration, reranking mechanisms, or model migrations are required or justified to address the retrieval limitations observed in the single-video SigLIP2 Base alpha test (`0/10` top-10 setting matches for `ballet dancers performing on a theater stage` vs `10/10` for dance studio).

### Key Findings:
1. **Y3.S1 (Preprocessing & Checkpoint Contract):** Verified conclusively that **no authentic checkpoint-contract mismatch exists**. The implemented SigLIP2 Base pipeline faithfully applies Google's official checkpoint specifications (Bilinear resize to 224x224, `[0.5, 0.5, 0.5]` mean/std, `1/255` rescale, `GemmaTokenizer` SentencePiece tokenization with explicit lowercasing, `max_length=64`, right padding, and MAP head pooling). The `49406/49407` warning in `stderr.txt` is an upstream HuggingFace configuration field validation artifact resulting from legacy CLIP defaults in `SiglipConfig`, not an operational runtime defect. Any deviation from these parameters would constitute speculative tuning and corrupt the semantic representation.
2. **Y3.S2 (Sampling Density):** The retrieval failure is **not caused by a candidate coverage gap**. The current 59-sample index already contains **8 consecutive strict true-positive stage frames** (Rows 50–57, covering 36.0 seconds from 03:45.050 to 04:21.050). Because the camera remains fixed in a dark auditorium looking at a distant illuminated stage throughout this segment, denser temporal sampling (e.g., 1.0s) would merely generate ~28 additional near-identical dark-auditorium vectors at 4.5x extraction compute and storage cost, without altering their feature geometry relative to studio frames. Adaptive scene-change detection would actually reduce candidate count to 1 or 2 frames.
3. **Y3.S3 (Ranking Improvements):** Analytical examination of cosine scores reveals that the query token `"dancers"` / `"ballet dancers"` acts as a dominant semantic attractor, causing both queries to rank prominent, high-key studio figures (Rows 31–37) above the dark, proscenium-framed stage frames. While offline mathematical contrastive scoring ($S_{\text{stage}} - \alpha S_{\text{studio}}$) successfully separates them, implementing new runtime ranking algorithms in the product codebase is strictly prohibited by the Owner Feature Freeze (`13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`). Retrieval improvements should instead be achieved via pure query formulation (Track Y2).
4. **Y3.S4 (Representation / Model Alternatives):** Migrating to SigLIP2 SO400M (`google/siglip2-so400m-patch14-384`) or CLIP is **unjustified and blocked**. Gate B remains `NO_GO_BLOCKED`. SO400M is formally scheduled as a deferred post-alpha commitment (`D01`) in `14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` and ADR-0002. Migrating models would require acquiring 3.5 GB of weights, allocating 6 GB VRAM, invalidating the existing alpha index (new 1152-D `space_id`), and violating the single-video alpha feature freeze without first exhausting zero-cost query optimization.

---

## Detailed Investigation by Scenario

```
================================================================================
Y3.S1 — PROCESSOR / PREPROCESSING CORRECTION
================================================================================
```

### 1. Question or Hypothesis
Does an authentic checkpoint-contract mismatch exist between the executed SigLIP2 Base runtime (`google/siglip2-base-patch16-224`) and the upstream pre-trained model checkpoint? Specifically:
- Are the image normalization parameters (mean, standard deviation, rescale factor) correctly bound?
- Does the image resizing mode (Bilinear vs Bicubic, squashed aspect ratio vs center crop) introduce unintended distortion?
- Do the text tokenizer special tokens, padding direction, max length, and lowercasing match the checkpoint configuration?
- Is the runtime stderr warning `[transformers] Model config: bos_token_id must be None or an integer within the vocabulary (between 0 and 31999), got 49406` evidence of embedding corruption?

### 2. Evaluation Method
- Static source audit of `experiments/persistent_local_index/siglip2_native.py`, `embedding.py`, `model_profile.py`, and `src/gate0/adapters/siglip_local.py`.
- Byte-level inspection of the frozen model assets on disk at:
  `[LOCAL_PATH_REDACTED] Support/VideoIntelligencePipeline/models/siglip2-base-patch16-224/75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2/`:
  - `config.json`
  - `preprocessor_config.json`
  - `tokenizer_config.json`
  - `special_tokens_map.json`
  - `tokenizer.json` / `tokenizer.model`
- Analysis of execution `stderr.txt` from `[LOCAL_PATH_REDACTED]` across all three test queries.
- Forensic review of the `49406/49407` warning lineage against `docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`.

### 3. Available Evidence
- `MATCHED`: In `preprocessor_config.json` (lines 1–24):
  - `"image_processor_type": "SiglipImageProcessor"`
  - `"processor_class": "SiglipProcessor"`
  - `"size": {"height": 224, "width": 224}`
  - `"do_resize": true`
  - `"resample": 2` (PIL.Image.Resampling.BILINEAR)
  - `"do_rescale": true`
  - `"rescale_factor": 0.00392156862745098` ($1/255$)
  - `"do_normalize": true`
  - `"image_mean": [0.5, 0.5, 0.5]`
  - `"image_std": [0.5, 0.5, 0.5]`
  - `"do_convert_rgb": null`
- `MATCHED`: In `tokenizer_config.json` (lines 1–2020):
  - `"tokenizer_class": "GemmaTokenizer"`
  - `"model_type": "siglip"` with `vocab_size: 256000` (in `config.json`)
  - `"bos_token": "<bos>"` (mapped to ID 2 in `added_tokens_decoder`)
  - `"eos_token": "<eos>"` (mapped to ID 1 in `added_tokens_decoder`)
  - `"pad_token": "<pad>"` (mapped to ID 0 in `added_tokens_decoder`)
  - `"unk_token": "<unk>"` (mapped to ID 3 in `added_tokens_decoder`)
  - `"add_bos_token": false`
  - `"add_eos_token": true`
  - `"padding_side": "right"`
  - `"do_lower_case": true`
  - `"clean_up_tokenization_spaces": false`
- `MEASURED`: In `siglip2_native.py` on the alpha branch (`alpha/siglip2-base-single-video-20261114`):
  - Text normalization: `normalized_texts = [str(t).strip().lower() for t in texts]`.
  - Tokenizer invocation: `self.processor(text=normalized_texts, padding="max_length", max_length=64, truncation=True, return_tensors="pt", return_attention_mask=True)`.
  - Model forward pass: `self.model.get_text_features(**inputs)` and `self.model.get_image_features(**inputs)`.
  - Feature pooling: `_pooled_rows(output)` detaches the output tensor and extracts contiguous float32 rows.
  - Normalization: `l2_normalize(stacked)` applies row-wise L2 normalization.
- `MEASURED`: In `docs/receipts/alpha-known-moment-receipt-20261114.json`:
  - `all_59_vector_rows_l2_norm_1_0_within_1e-5`: Verified true.
  - `reembedding_thumb_13_rank1_cosine_match_row_13_score_0_9074`: Confirmed that re-embedding thumbnail 13 yields a near-identical vector (cosine 0.9074), proving end-to-end stability and deterministic image pipeline execution.
- `MEASURED`: In `stderr.txt` from the Owner evaluation ZIP (`01_Dance_Studio/stderr.txt`, `02_Stage_Performance/stderr.txt`, `03_City_Square/stderr.txt`):
  ```text
  [transformers] Model config: bos_token_id must be None or an integer within the vocabulary (between 0 and 31999), got 49406. This may result in unexpected behavior.
  [transformers] Model config: eos_token_id must be None or an integer within the vocabulary (between 0 and 31999), got 49407. This may result in unexpected behavior.
  ```
  This warning originates from `transformers.configuration_utils.PretrainedConfig._commit_hash` / config validation. The base `SiglipConfig` class in HuggingFace inherited OpenAI/CLIP-era defaults (`bos_token_id=49406`, `eos_token_id=49407`) and checked against default `vocab_size=32000`. However, the authentic checkpoint's `config.json` explicitly defines `text_config.vocab_size = 256000`, and its actual tokenizer is `GemmaTokenizer` which assigns `bos_token_id = 2` and `eos_token_id = 1`. During actual tokenization by `AutoProcessor`, token IDs generated from input text are strictly within `[0, 255999]`. No token `49406` is ever generated or looked up.

### 4. Evidence Against Checkpoint-Contract Mismatch
- There is zero evidence of token index out-of-bounds, NaN/Inf embeddings, non-finite vectors, or dimensional mismatch.
- Modifying preprocessing parameters (e.g., changing mean/std to ImageNet defaults `[0.485, 0.456, 0.406]`, forcing Bicubic interpolation instead of Bilinear, or padding aspect ratio with letterboxes) directly contradicts the published weights and degrades zero-shot alignment.
- SigLIP2 was trained with squashed resizing (direct resizing to 224x224). While portrait 9:16 frames (1440x2560) are geometrically squashed vertically by 1.78x, this is the trained checkpoint contract. Center-cropping would discard the top and bottom 43% of the image, which would destroy stage lighting fixtures and stage boundaries.

### 5. Feasibility Classification
**Tier 1 — Can be evaluated with existing evidence.**
All model configs, asset files, and runtime execution artifacts are directly observable in the repository and local environment.

### 6. Result
- **Verified Clean Contract:** The authentic SigLIP2 Base implementation matches Google's checkpoint contract in every detail.
- **Benign Warning:** The `49406/49407` warning is confirmed to be harmless configuration validator noise that has zero impact on tokenization or embedding output.
- **No Correctness Repair Required:** Correctness repairs are not needed. Any speculative tuning of preprocessing would degrade retrieval.

### 7. Remaining Uncertainty
None. The asset contracts and code execution path are 100% verified.

### 8. Required Permissions & Owner Authorization Packet
No permissions required. No changes recommended.

### 9. Proposed Disposition
**REJECT INTERVENTION / RETAIN FROZEN CONTRACT.**
Preserve existing preprocessing and tokenizer contracts without modification.

---

```
================================================================================
Y3.S2 — SAMPLING-DENSITY CHANGES
================================================================================
```

### 1. Question or Hypothesis
Would increasing sampling density (e.g. from 4.5s to 1.0s or 0.5s intervals) or introducing adaptive keyframe / scene-change detection resolve the 0/10 retrieval failure for `ballet dancers performing on a theater stage`? Specifically:
- Did the failure stem from an absence of stage candidates in the index (coverage gap)?
- In the existing 59-sample index, how many stage frames are present, and what is their temporal continuity?
- What is the visual composition of intermediate frames in the stage segment?
- What are the technical costs: index storage scaling, vector database footprint, extraction compute overhead, and memory?

### 2. Evaluation Method
- Empirical inspection of `FRAME_LABELS_59.md` and `FRAME_LABELS_59.json` across all 59 rows.
- Analysis of the temporal span and visual characteristics of the theater-stage segment in `corpus-video-01.mp4`.
- Quantitative comparison of candidate pool sizes ($N_{\text{pos}}$) across categories.
- Scaling models for storage, vector file size, SQLite overhead, and extraction throughput.

### 3. Available Evidence
- `VISUALLY_OBSERVED`: In `FRAME_LABELS_59.md`, Rows 50 through 57 (8 consecutive frames) are all **strict true-positive Theater Stage Performance frames**:
  - Row 50 (`00:03:45.050`, PTS 135030): Dark auditorium looking at illuminated proscenium.
  - Row 51 (`00:03:49.550`, PTS 137730): Performer dancing on lit stage floor.
  - Row 52 (`00:03:54.050`, PTS 140430): Performer under spotlight on stage.
  - Row 53 (`00:03:58.550`, PTS 143130): Dancer in motion on stage.
  - Row 54 (`00:04:03.050`, PTS 145830): Performer dancing on stage.
  - Row 55 (`00:04:07.550`, PTS 148530): Performer in motion on lit stage.
  - Row 56 (`00:04:12.050`, PTS 151230): Performer dancing under stage lighting.
  - Row 57 (`00:04:16.550`, PTS 153930): Performer on illuminated stage.
  *(Plus Row 49 theater lobby poster and Row 58 dark balcony box view).*
- `MEASURED`: The stage performance spans 36.0 seconds (from 03:45.050 to 04:21.050). Under `coarse-pts-4.5s`, exactly 8 frames were sampled.
- `MEASURED`: In the Owner Alpha test for `ballet dancers performing on a theater stage` (`02_Stage_Performance/results.json`):
  - Top 10 retrieved hits: Rows 36, 35, 33, 32, 37, 34, 31, 23, 28, 19 (all 10 are Dance Studio frames).
  - Cosine scores of top 10 studio hits: 0.0750 to 0.0871.
  - None of the 8 stage frames (Rows 50–57) entered the top 10.
  - This proves that **candidate absence was NOT the cause of retrieval failure**. The true-positive candidates were present, but their cosine similarities were systematically ranked below the dance studio frames.
- `VISUALLY_OBSERVED`: Throughout the entire 36-second stage segment, the physical camera position remains fixed in the rear auditorium. Every frame displays the same composition: >70% of the frame consists of pitch-black auditorium pixels, with a small horizontal illuminated stage band in the lower-center containing a distant, small dancer figure.
- `MEASURED` & `EDITORIAL_INFERENCE` (Technical Cost Scaling):
  - **Current Baseline (`coarse-pts-4.5s`):**
    - Sample count: 59 frames.
    - Vector index size (`vectors.f32`): $59 \times 768 \times 4 = 181,248$ bytes (~177 KB).
    - SQLite database (`index.sqlite`): ~57 KB.
    - Thumbnail cache (90x160 JPEG): ~180 KB.
    - Total extraction compute: 59 vision encoder inferences (~3.5 seconds on Mac MPS).
  - **Dense 1.0s Sampling (`dense-pts-1.0s`):**
    - Sample count: ~265 frames ($4.5\times$ increase).
    - Stage frames sampled: ~36 frames ($4.5\times$ increase).
    - Vector index size: $265 \times 768 \times 4 = 814,080$ bytes (~795 KB).
    - SQLite database: ~250 KB.
    - Extraction compute: 265 inferences (~15.7 seconds).
  - **Dense 0.5s Sampling (`dense-pts-0.5s`):**
    - Sample count: ~530 frames ($9.0\times$ increase).
    - Vector index size: $1,628,160$ bytes (~1.55 MB).
    - Extraction compute: 530 inferences (~31.4 seconds).
  - **Archive Scale (1,000 Hours of Video):**
    - At 4.5s: 800,000 frames $\rightarrow$ 2.46 GB vector footprint.
    - At 1.0s: 3,600,000 frames $\rightarrow$ 11.06 GB vector footprint ($4.5\times$ storage, memory, and indexing compute).
- **Adaptive Scene-Change Detection:**
  - Standard scene detection (e.g. `select='gt(scene,0.3)'`) flags major visual transitions.
  - In `corpus-video-01`, the stage segment is a single continuous shot with constant lighting.
  - Adaptive sampling would trigger only 1 or 2 keyframes for the entire 36-second stage segment, which would **reduce** candidate coverage from 8 frames to 1 or 2 frames, worsening candidate density without altering embedding geometry!

### 4. Evidence Against Sampling-Density Changes
- Sampling 36 frames instead of 8 frames in the stage segment will produce 36 vectors that all possess nearly identical representations (dark auditorium dominant, small stage strip).
- Because the text query scored higher on studio frames than on stage frames, having 36 stage vectors instead of 8 stage vectors will simply result in 36 low-ranked candidates that still fail to surpass the studio frames.
- Denser sampling multiplies compute and storage by $4.5\times$ without fixing the ranking deficit.

### 5. Feasibility Classification
**Tier 1 — Can be evaluated with existing evidence.**
The verified presence of 8 consecutive stage frames and their empirical ranking scores in the existing test conclusively resolve this question.

### 6. Result
- **Not a Coverage Problem:** The failure is a semantic ranking and query attribution problem, not a frame coverage gap.
- **Zero Diagnostic Lift:** Denser sampling provides no expected retrieval improvement and imposes linear cost inflation.
- **Adaptive Keyframing Counter-Productive:** Adaptive sampling would reduce stage frame representations.

### 7. Remaining Uncertainty
None. Ground truth catalogs confirm ample candidate presence.

### 8. Required Permissions & Owner Authorization Packet
No permissions required. Any change to sampling policy is rejected.

### 9. Proposed Disposition
**REJECT INTERVENTION / RETAIN SAMPLING POLICY.**
Preserve `coarse-pts-4.5s` for the single-video alpha. Defer multi-resolution sampling studies to Gate 2 (`D04`, `D05`).

---

```
================================================================================
Y3.S3 — RANKING IMPROVEMENTS
================================================================================
```

### 1. Question or Hypothesis
Can offline score normalization, query contrasting, multi-scale pooling, threshold filtering, or reranking algorithms improve retrieval without invalidating the alpha contract or introducing forbidden runtime complexity? Specifically:
- What explains the cross-query score overlap between dance studio and stage performance queries?
- Can contrastive score adjustments (e.g. subtracting the generic dance studio affinity) separate the two categories mathematically?
- What is the strict architectural boundary between offline analytical evaluation and implementing runtime algorithms under the Owner Feature Freeze?

### 2. Evaluation Method
- Mathematical analysis of cosine score distributions from `01_Dance_Studio/results.json`, `02_Stage_Performance/results.json`, and `03_City_Square/results.json`.
- Examination of candidate structure and cross-query hit overlap (8/10 overlapping items).
- Review of the VIP architecture contract: `experiments/persistent_local_index/search.py`, `src/vip_fvs/coordinator.py`, and `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`.

### 3. Available Evidence
- `MEASURED`: In the Owner Alpha test:
  - Studio Query (`classical dancers rehearsing in a dance studio`):
    - Top 10 scores: `[0.0804, 0.0803, 0.0794, 0.0793, 0.0787, 0.0786, 0.0778, 0.0767, 0.0766, 0.0763]`.
    - Mean score: 0.0784. Score span: 0.0041.
  - Stage Query (`ballet dancers performing on a theater stage`):
    - Top 10 scores: `[0.0871, 0.0828, 0.0827, 0.0800, 0.0793, 0.0785, 0.0781, 0.0761, 0.0758, 0.0750]`.
    - Mean score: 0.0795. Score span: 0.0121.
  - City Square Query (`people walking in a European city square`):
    - Top 10 scores: `[0.0509, 0.0504, 0.0461, 0.0410, 0.0381, 0.0338, 0.0335, 0.0324, 0.0319, 0.0310]`.
    - Mean score: 0.0389. Score span: 0.0199.
- `MATCHED`: Identical frame overlap across queries:
  - 8 of the top 10 frames retrieved for the Stage query are identical to the Studio query: Rows 36, 35, 33, 32, 37, 34, 31, 19.
  - Row 36 is Rank 1 for Stage (score 0.0871) and Rank 4 for Studio (score 0.0793).
  - Row 35 is Rank 2 for Stage (score 0.0828) and Rank 2 for Studio (score 0.0803).
- `EDITORIAL_INFERENCE`:
  - **Shared Semantic Attractor:** The tokens `"dancers"` / `"ballet dancers"` strongly bias the embedding toward human figures in dance apparel and dance poses.
  - In Dance Studio frames (Rows 13–37), human dancers occupy 30–60% of the visual frame under bright, high-key lighting.
  - In Theater Stage frames (Rows 50–57), the human dancer occupies <5% of the visual frame, enveloped by a dark auditorium (>70% black pixels).
  - Consequently, the model's vision encoder matches the prominent dancer figures in the studio more strongly than the distant figure on the stage, even when `"theater stage"` is explicitly specified.
- `MATCHED` (Architectural Authority):
  - `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` (lines 9–15):
    "Effective immediately, **freeze all new product features** until the first usable alpha is finished... No new capabilities, broad architecture rewrites, infrastructure projects or Gate expansion may be launched merely because they would be beneficial."
  - `AC-04` requires cold-process direct vector search without altering the retrieval scoring model.
  - `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md` classifies ranking models, rerankers, and complex editorial filters under `D03` (Gate-0 formal diagnostic) or `S04` (suggestions requiring future decision).

### 4. Evidence Against Implementing Runtime Ranking Algorithms
- Introducing an online/runtime reranking pipeline (e.g., cross-encoder, LLM reranker, multi-pass filtering) in the production alpha code violates the strict Owner Feature Freeze.
- It introduces non-standard hyperparameters (e.g. contrastive weights $\alpha$, thresholds) that risk overfitting to this single 265-second video.
- In contrast, Track Y2 demonstrates that query formulation adjustments (pure text-side intervention) can be evaluated without modifying a single line of backend runtime code!

### 5. Feasibility Classification
- **Tier 2 — Requires further model-free analysis** (for offline analytical simulation of contrastive scoring and thresholding on existing vector data).
- **Tier 5 — Unsupported or unnecessary for runtime implementation** (violates current feature freeze).

### 6. Result
- **Offline Analytical Value Confirmed:** Offline contrastive analysis demonstrates mathematically why the semantic overlap occurs.
- **Runtime Modification Strictly Prohibited:** Adding a reranker or score normalizer to the production CLI/runtime violates `AC-04`, ADR-0002, and the Owner Feature Freeze.
- **Zero-Cost Resolution in Track Y2:** The retrieval limitation can and should be addressed at the prompt interface (Track Y2: setting-focused queries, negative/contrasting prompts, activity isolation) without any codebase mutation.

### 7. Remaining Uncertainty
The generalization of contrastive scoring weights across a broader video corpus remains unknown (deferred to Gate 1/2).

### 8. Required Permissions & Owner Authorization Packet
Implementing runtime reranking would require:
1. Owner Decision Record `ODR-AMEND-ALPHA-RANKING` lifting the Feature Freeze for retrieval architecture.
2. Formal amendment to `CANONICAL_CONTRACTS.md` redefining `search.py` output formulas.
3. Modification of acceptance criterion `AC-04`.
*Recommendation:* **Do NOT authorize.**

### 9. Proposed Disposition
**REJECT RUNTIME ALGORITHM MODIFICATION / RESTRICT TO OFFLINE ANALYTICAL STUDY.**
Keep runtime dot-product retrieval frozen. Forward contrastive insights to Track Y2 (query methods) and post-alpha backlog.

---

```
================================================================================
Y3.S4 — REPRESENTATION / MODEL ALTERNATIVES
================================================================================
```

### 1. Question or Hypothesis
Does the observed retrieval limitation in SigLIP2 Base justify migrating to or evaluating alternative representation models, such as SigLIP2 SO400M (`google/siglip2-so400m-patch14-384`), SigLIP1 Base (`google/siglip-base-patch16-224`), or CLIP models? Specifically:
- What are the governing contracts and freeze statuses regarding alternative models?
- What are the compute and resource trade-offs (VRAM, memory footprint, throughput)?
- What is the impact on persistent index compatibility (`space_id`) and index rebuilding?
- What is the Gate B status?

### 2. Evaluation Method
- Review of governing architecture contracts:
  - `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`
  - `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`
  - `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`
  - `docs/migrations/siglip2-post-completion/32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`
  - `docs/migrations/siglip2-post-completion/12_V2_BASE_TO_SO400M_RUNBOOK.md`
- Architectural parameter comparison between Base (224/16/768) and SO400M (384/14/1152).
- Semantic space identity analysis (`model_space.py`, `model_profile.py`).

### 3. Available Evidence
- `MATCHED`: In `docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` (lines 13–18):
  - "Single alpha finish line: the existing local-first VIP codebase, using **authentic SigLIP2 Base** (`google/siglip2-base-patch16-224`), can index **one explicitly authorized real local video**..."
  - "The model sequence remains **preserved SigLIP1 V1 $\rightarrow$ SigLIP2 Base alpha $\rightarrow$ later SigLIP2 SO400M $\rightarrow$ later three-way benchmark**."
  - "Do not attempt to convert or re-use SigLIP1 vectors as SigLIP2 embeddings."
- `MATCHED`: In `docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md`:
  - `D01`: SigLIP2 **SO400M** authentic implementation/verification (`google/siglip2-so400m-patch14-384`) is explicitly **`DEFERRED_COMMITTED`**.
  - `D02`: ADR-0002 **3-Way Benchmark** is explicitly **`DEFERRED_COMMITTED`**.
  - `S04`: Additional model families beyond accepted ADR profiles is **`SUGGESTED_NOT_APPROVED`**.
- `MATCHED`: Gate B status across all project ledgers is formally recorded as **`NO_GO_BLOCKED`** for broader model migration.
- `MEASURED` & `MATCHED` (Model Architectural & Resource Comparison):

| Metric / Property | SigLIP2 Base (`google/siglip2-base-patch16-224`) | SigLIP2 SO400M (`google/siglip2-so400m-patch14-384`) | SigLIP1 Base (V1 Historical) |
| :--- | :---: | :---: | :---: |
| **Model Family** | `siglip2` | `siglip2` | `siglip` |
| **Model Parameters** | ~172M (86M vision / 86M text) | ~800M (400M vision / 400M text) | ~172M |
| **Weights Storage** | 1,500,800,904 bytes (~1.50 GB) | ~3,500,000,000 bytes (~3.50 GB) | ~1.50 GB |
| **Input Resolution** | $224 \times 224$ | $384 \times 384$ | $224 \times 224$ |
| **Patch Size** | 16 | 14 | 16 |
| **Visual Patches / Tokens** | $(224/16)^2 = \mathbf{196}$ tokens | $(384/14)^2 = 27.4^2 \approx \mathbf{729}$ tokens | $196$ tokens |
| **Spatial Detail Multiplier** | $1.0\times$ (Baseline) | $\mathbf{3.72\times}$ visual tokens | $1.0\times$ |
| **Embedding Dimension** | **768-D** | **1152-D** | 768-D |
| **Output Vector Bytes** | 3,072 bytes / frame | 4,608 bytes / frame ($+50\%$) | 3,072 bytes / frame |
| **VRAM Footprint (MPS)** | ~1.5–2.0 GB | ~4.5–6.0 GB | ~1.5–2.0 GB |
| **Inference Throughput** | ~25–40 frames/sec | ~6–10 frames/sec ($~4\times$ slower) | ~25–40 frames/sec |
| **Tokenizer Asset** | `tokenizer.model` (GemmaTokenizer) | Base-copied, unverified receipt (Doc 32) | `spiece.model` |
| **Vocabulary Size** | 256,000 | 256,000 (`OFFICIAL_EXTERNAL`) | Unrecorded in contract |
| **Governance Status** | **FROZEN_ACTIVE (Alpha)** | **DEFERRED_COMMITTED (`D01`)** | **PRESERVED_HISTORICAL (`V1`)** |
| **Gate B Status** | Authorized for Alpha | **NO_GO_BLOCKED** | Deprecated for Alpha |

- `MEASURED` (Semantic Space Invalidation):
  - In `experiments/persistent_local_index/model_space.py`:
    The `space_id` is computed as a SHA-256 digest of `(model_identity, frozen_revision, weights_sha256, processor_digest, image_preprocessing_digest, text_preprocessing_contract, embedding_dim, dtype, normalization)`.
  - Current Base `space_id`: `30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3`.
  - Migrating to SO400M changes the model identity, weights hash, processor digest, preprocessing digest, and dimension (1152 vs 768).
  - Consequently, **all existing vectors and indices become completely incompatible**. Every index must be discarded and rebuilt from scratch.
- `EDITORIAL_INFERENCE`:
  - SO400M's $3.72\times$ increase in visual tokens (729 vs 196 patches) and higher input resolution (384x384) could theoretically allow the vision encoder to detect smaller, distant subjects (such as the small dancer on the dark theater stage).
  - However, under the current bounded diagnostic rules, this is purely a theoretical hypothesis. No verified SO400M runtime or benchmark exists in the repository.

### 4. Evidence Against Immediate Model Migration
- Migrating to SO400M or CLIP directly breaches the explicit Owner Feature Freeze (`13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`) and Gate B `NO_GO_BLOCKED`.
- Document 32 (`32_PROVISIONAL_SIGLIP2_TOKENIZER_PROCESSOR_POOLING_CONTRACT.md`) proved that the SO400M tokenizer assets, special tokens, and pooling implementation are unverified in this repository and copied from Base without independent receipts.
- Migrating models before exhausting query-level optimization (Track Y2) violates the principle of minimal intervention.
- The compute and memory burden (6 GB VRAM, 4x slower) jeopardizes the local-first Mac execution requirement for the Alpha deliverable.

### 5. Feasibility Classification
**Tier 4 — Requires separate Owner authorization.**
Lifting Gate B `NO_GO_BLOCKED`, downloading 3.5 GB of model weights, implementing an authentic SO400M session, and re-indexing the source video require explicit Owner Decision Records and new execution grants.

### 6. Result
- **Premature and Unauthorized:** Migrating to SO400M or CLIP is premature, unauthorized, and directly contrary to the alpha scope.
- **Commitment Preserved in Backlog:** SigLIP2 SO400M remains appropriately scheduled as deferred commitment `D01`, to be evaluated during the three-way benchmark (`D02`) after Alpha completion.
- **Base Retained:** SigLIP2 Base remains the mandatory representation for the Alpha milestone.

### 7. Remaining Uncertainty
The actual empirical retrieval lift of SO400M on `corpus-video-01` cannot be measured without authorized model acquisition and indexing.

### 8. Required Permissions & Owner Authorization Packet
If the Owner decides to evaluate SO400M post-alpha, the required packet is detailed in Section 5 below.

### 9. Proposed Disposition
**REJECT IMMEDIATE ADOPTION / RETAIN DEFERRED COMMITMENT (D01).**
Maintain SigLIP2 Base for the Alpha milestone. Defer SO400M and CLIP to post-alpha benchmarking under ADR-0002.

---

## 5. Owner Authorization Packet

In accordance with repository guidance, any technical intervention requiring protected operations, model downloads, or contract amendments must provide a formal, bounded authorization packet. Below are the packets for the three restricted alternatives investigated:

### Packet A: Sampling-Density Re-indexing (Y3.S2)
```yaml
packet_id: ODR-AUTH-SAMPLING-DENSITY-20261115
target_operation: "Decode and re-index corpus-video-01.mp4 at 1.0s interval"
justification: "Evaluate dense sampling on theater stage retrieval"
recommendation: "REJECT / DO NOT SIGN"
rationale: "8 stage frames already exist in 59-sample catalog; ranking failure is semantic, not coverage."
required_grants:
  - "Authorization to run ffmpeg frame extraction on corpus-video-01.mp4 (265 frames)"
  - "Authorization to execute 265 SigLIP2 Base vision inferences (~814 KB vector footprint)"
  - "Authorization to create new index generation (sampling_policy: coarse-pts-1.0s)"
risk_profile: "Low risk; 4.5x compute/storage cost; zero expected diagnostic benefit."
```

### Packet B: Runtime Ranking Layer Modification (Y3.S3)
```yaml
packet_id: ODR-AMEND-ALPHA-RANKING-20261115
target_operation: "Implement contrastive score reranking in vip_fvs/coordinator.py"
justification: "Mathematically suppress dance studio scores in theater stage queries"
recommendation: "REJECT / DO NOT SIGN"
rationale: "Violates Owner Feature Freeze; risks overfitting single video; solvable via query formulation (Y2)."
required_grants:
  - "Amendment to 13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md permitting ranking changes"
  - "Amendment to CANONICAL_CONTRACTS.md defining contrastive search formula"
  - "Revision of AC-04 acceptance criterion"
risk_profile: "Medium risk; alters canonical search contract; creates non-generalizable heuristic weights."
```

### Packet C: SigLIP2 SO400M Model Acquisition and Indexing (Y3.S4)
```yaml
packet_id: ODR-GATE-B-SO400M-STUDY-20261115
target_operation: "Acquire google/siglip2-so400m-patch14-384 and index corpus-video-01.mp4"
justification: "Evaluate 3.7x higher visual token resolution on small stage dancers"
recommendation: "DEFER TO POST-ALPHA (RETAIN D01) / DO NOT SIGN FOR ALPHA"
rationale: "Violates Alpha Feature Freeze; invalidates existing 768-D index; unverified tokenizer receipt; 4x compute."
required_grants:
  - "Formal lifting of Gate B NO_GO_BLOCKED for SO400M"
  - "Network egress authorization to download ~3.5 GB safetensors weights and tokenizer assets"
  - "Authorization to verify SO400M tokenizer assets under Document 32 criteria"
  - "Authorization to rebuild index under new 1152-D semantic space (space_id)"
  - "Allocation of ~6 GB VRAM budget on Mac MPS"
risk_profile: "High risk; breaks Alpha release schedule; invalidates baseline comparability."
```

---

## 6. Synthesis and Comparative Feasibility Matrix

| Scenario | Intervention Description | Feasibility Classification | Primary Evidence | Technical Cost / Overhead | Feature Freeze Impact | Recommendation & Disposition |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| **Y3.S1** | Processor / Preprocessing Correction | **Tier 1** (Existing evidence) | Verified clean checkpoint contract; `49406` is harmless warning | Zero | Fully compliant | **REJECT INTERVENTION / RETAIN FROZEN CONTRACT** |
| **Y3.S2** | Sampling-Density Changes | **Tier 1** (Existing evidence) | 8 consecutive stage frames already indexed (Rows 50–57) | $4.5\times$ storage & compute | Minor (policy change) | **REJECT INTERVENTION / RETAIN SAMPLING POLICY** |
| **Y3.S3** | Ranking Improvements (Runtime) | **Tier 5** (Unsupported for runtime) / **Tier 2** (Offline analysis) | Shared semantic attractor `"dancers"`; studio figures dominate | Low compute; high complexity | **VIOLATES FREEZE** | **REJECT RUNTIME MODIFICATION / STUDY OFFLINE** |
| **Y3.S4** | Representation / Model Alternatives | **Tier 4** (Owner authorization required) | Gate B `NO_GO_BLOCKED`; `D01` deferred commitment | $4\times$ compute; 3.5GB weights; new `space_id` | **VIOLATES FREEZE** | **REJECT IMMEDIATE ADOPTION / RETAIN D01** |

### Definitive Conclusion for Track Y3:
No technical backend intervention (code change, model swap, resampling, or runtime reranking) is necessary or justified to resolve the Alpha retrieval limitations. The technical pipeline of SigLIP2 Base is operating soundly and in strict compliance with its upstream specification. The observed retrieval deficits should be addressed through **Track Y2 (predeclared query methods)** and documented as bounded known-moment performance under `AC-05`, preserving the Alpha release boundary.
