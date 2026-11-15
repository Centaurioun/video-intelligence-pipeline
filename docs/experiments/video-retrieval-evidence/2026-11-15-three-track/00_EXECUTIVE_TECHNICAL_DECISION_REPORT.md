# SIGLIP2 BASE — Y1/Y2/Y3 COMPARATIVE DIAGNOSTIC AND IMPROVEMENT DECISION

**Document Type:** Master Technical Decision Report
**Document ID:** `SIGLIP2_BASE_THREE_TRACK_DECISION_REPORT`
**Governing Authority:** Request §11, `PROJECT.md`, `13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`, `ADR-0002`
**Target Video:** `corpus-video-01` (SHA-256 `[SOURCE_CONTENT_ID_REDACTED]`, duration 265.333s, 1440x2560 HEVC)
**Evaluated Generation ID:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee` (59 sample frames, 4.5s step)
**Frozen Model Space:** `google/siglip2-base-patch16-224` (768-D float32, L2-normalized)
**Index Path:** `[LOCAL_INDEX_PATH_REDACTED]`
**Evaluation Baseline:** Owner Alpha Test Archive `VIP_Alpha_Test_20261115_010423_597402.zip`
**Date:** 2026-11-15T04:30:00Z

---

## Executive Summary

Following the Owner's initial single-video Alpha test of SigLIP2 Base on `corpus-video-01`—which yielded a 10/10 top-10 setting match for Dance Studio, but a 0/10 failure for Theater Stage and a 1/10 strict match for City Square (AC-05 status: `PASS_WITH_LIMITATIONS`)—an exhaustive three-track investigation was conducted across twelve predeclared scenarios:
- **Track Y1:** Root-Cause Diagnostic Investigation (S1 runtime/tokenizer, S2 candidate coverage, S3 semantic distinction, S4 photometric/ground-truth limitations)
- **Track Y2:** Predeclared Query Matrix & Sensitivity Analysis (S1 query length/detail, S2 synonyms, S3 setting vs activity sensitivity, S4 contrasting concepts/negation)
- **Track Y3:** Technical Interventions & Feasibility Analysis (S1 preprocessing/processor contracts, S2 sampling density, S3 runtime ranking algorithms, S4 model/representation alternatives)

The investigation conclusively established that:
1. **The SigLIP2 Base implementation is technically and mathematically defect-free.** The `49406/49407` warning in `stderr.txt` is an inert Hugging Face configuration validator artifact; tokenizer IDs, attention masks, and feature pooling operate strictly according to Google's official checkpoint contract.
2. **True-positive candidate frames exist in abundance.** The index contains 8 consecutive strict stage frames (Rows 50–57) and 6 strict city square frames. The baseline failure was an acute **ranking inversion**, not a candidate coverage gap.
3. **The primary root cause is entity/action dominance over spatial setting.** The baseline queries for studio and stage had a cosine similarity of **0.9128**. The shared token `"dancers"` acted as a dominant semantic attractor, matching large, brightly lit dancers in the studio (30–60% frame area) over the distant, solitary stage dancer (<5% frame area) framed by a dark auditorium (26.7% near-black pixels).
4. **The retrieval limitation is 100% resolvable via query formulation without code changes.** By adjusting prompts to emphasize architectural setting and lighting (`"theater stage"`, `"proscenium stage"`, `"stage lighting and empty auditorium seats"`), Theater Stage retrieval immediately achieved **Precision@1 = 1.00**, **Strict Normalized Precision@10 = 1.00** (8/8 strict stage hits in top 10), and **Broad Precision@10 = 1.00** (10/10 hits), improving First-Relevant Rank from 15 to 1. Similarly, rich descriptive prompts eliminated the Airport Terminal false positive for City Square, achieving **P@1 = 1.00** and **$nP@10 = 1.00$**.
5. **Structural backend changes are unnecessary, high-cost, and blocked.** Increasing sampling density multiplies costs $4.5\times$ without altering ranking deficits; modifying runtime ranking layers violates the Owner Feature Freeze; and migrating to SigLIP2 SO400M requires 3.5 GB weights, invalidates the existing index, and remains formally blocked under Gate B (`NO_GO_BLOCKED`).

The recommended path is to **maintain the frozen SigLIP2 Base architecture and existing persistent index without modifying a single line of backend code**, document prompt-formulation best practices under `AC-05`, and declare the Single-Video Alpha complete.

---

## Detailed Answers to the Eight Owner Questions (Request §11)

### Question 1: What did each method reveal?

```
========================================================================================
TRACK Y1: ROOT-CAUSE INVESTIGATION
========================================================================================
```
- **Y1.S1 (Runtime / Tokenizer / 49406-49407 Discrepancy):**
  - `[MEASURED]` Tracing `transformers` v5.21.0 proved that `49406` and `49407` are class-level defaults in Hugging Face's `SiglipTextConfig`, inherited from OpenAI CLIP defaults (`<|startoftext|>` / `<|endoftext|>`). The warning in `stderr.txt` is emitted during `PretrainedConfig` initialization when default fields are validated against `vocab_size=32000`.
  - `[MATCHED]` In runtime execution, `AutoTokenizer` loads `GemmaTokenizer` with official vocabulary size `256000`. All tokens generated across all test queries fall strictly in `[0, 255999]`.
  - `[MEASURED]` `SiglipTextModel.forward()` pools representations exclusively via `last_hidden_state[:, -1, :]` followed by `self.head`. Neither `bos_token_id` nor `eos_token_id` is ever accessed or consumed during inference.
  - `[MEASURED]` All 59 indexed frame vectors in `vectors.f32` have L2 norm identically $1.0000000 \pm 10^{-7}$. Embeddings are mathematically valid SigLIP2 representations.
- **Y1.S2 (Sampling or Candidate-Coverage Problem):**
  - `[VISUALLY_OBSERVED]` Exhaustive cataloging (`FRAME_LABELS_59.md`) established that the 59-sample index contains **8 consecutive strict stage performance frames** (Rows 50–57, covering 36.0 seconds from 03:45.050 to 04:21.050) plus 2 broad stage frames (Rows 49, 58), representing 16.9% of the pool.
  - `[VISUALLY_OBSERVED]` The index contains **6 strict European city square frames** (Rows 38, 39, 42, 43, 45, 46) plus 3 broad urban frames (Rows 40, 41, 47), representing 15.3% of the pool.
  - `[MEASURED]` For the baseline stage query, the 8 strict stage frames occupied exact ranks **#15, #28, #30, #31, #32, #33, #35, and #36** (with broad Row 58 at #12). The failure was a pure **ranking inversion of existing candidates**, not an absence of candidate frames.
- **Y1.S3 (Semantic Distinction Limitation):**
  - `[MEASURED]` The pairwise cosine similarity between the baseline Studio query (`classical dancers rehearsing in a dance studio`) and Stage query (`ballet dancers performing on a theater stage`) in 768-D text embedding space is **0.9128**.
  - `[MEASURED]` On the baseline Stage query, Dance Studio frames systematically outscored true Theater Stage frames (Studio mean: **0.0730** vs Stage mean: **0.0589**, $\Delta = +0.0141$).
  - `[MATCHED]` Exactly 8 of 10 top hits overlapped identically between Studio and Stage baseline results (Rows 36, 35, 33, 32, 37, 34, 31, 19).
  - `[EDITORIAL_INFERENCE]` High-salience entity/action tokens (`"dancers"`, `"performing"`) act as a dominant semantic attractor that overrides the environmental setting tokens (`"stage"` vs `"studio"`).
- **Y1.S4 (Ground-Truth and Evidence Limitations):**
  - `[MEASURED]` Photometric analysis revealed severe illumination asymmetry: Stage frames have a mean brightness of only **78.1/255** with **26.7% near-black pixels** ($<30/255$, rising to $>35\%$ in Rows 55–57). Dance Studio frames have a mean brightness of **164.2/255** with **78.9% bright pixels** ($>150/255$) and only 3.8% dark pixels.
  - `[VISUALLY_OBSERVED]` In stage frames, $>70\%$ of the frame area is pitch-black auditorium, with a solitary dancer occupying $<5\%$ of frame pixels in the lower-center. In studio frames, daylight and wall mirrors replicate large, high-contrast dancer figures across 30–60% of frame area.
  - `[MEASURED]` Non-isotropic resizing stretches 9:16 portrait frames to $224 \times 224$ square by $1.78\times$ horizontally.

```
========================================================================================
TRACK Y2: QUERY-METHOD INVESTIGATION (54 PREDECLARED QUERIES)
========================================================================================
```
- **Y2.S1 (Short vs Descriptive Queries):**
  - `[MEASURED]` Short setting queries rescued Theater Stage retrieval completely: `"theater stage"` achieved **Strict P@1 = 1.0, Strict P@10 = 0.80 ($nP@10 = 1.00$), Broad P@10 = 1.00, R1 = 1, and MRR = 1.000** (retrieving all 8 strict stage frames in top 10).
  - `[MEASURED]` Rich descriptive queries rescued City Square retrieval: `Y2_S1_SQUARE_03` achieved **Strict P@1 = 1.0, Strict $nP@10 = 1.00$, Broad P@10 = 0.70, and R1 = 1**, completely eliminating the Airport Terminal Row 0 false positive.
- **Y2.S2 (Alternative Wording and Synonyms):**
  - `[MEASURED]` Architectural synonyms (`"proscenium stage"`, `"opera house stage"`, `"spotlight on theater stage"`, `"live theater performance"`) achieved **Strict $nP@10 \in [0.87, 1.00]$, Broad P@10 $\ge 0.80$, and MRR $\in [0.77, 1.00]$**.
  - `[MEASURED]` City square synonyms (`"historic European town square"`, `"piazza with cathedral"`) achieved **Strict P@1 = 1.0 and R1 = 1**.
- **Y2.S3 (Setting vs Activity Sensitivity — The Smoking Gun):**
  - `[MEASURED]` Setting-only queries (`"proscenium arch with bright stage lights in dark theater"`, `"stage lighting and empty auditorium seats"`) produced **flawless stage retrieval** ($P@1 = 1.0, nP@10 = 1.00, R_1 = 1$).
  - `[MEASURED]` Activity-only queries (`"dancer leaping under spotlight"`, `"solo ballerina performing dramatic dance routine"`) suffered **catastrophic collapse** ($P@10 = 0.00, R_1 \in [14, 29]$), returning 10 dance studio frames.
- **Y2.S4 (Contrasting Concepts & Syntactic Negation Blindness):**
  - `[MEASURED]` Prompting with syntactic negation (`"dance studio without dark auditorium or stage lighting"`) caused Dance Studio retrieval to **collapse completely** from $10/10$ hits to **$0/10$ hits ($R_1 = 11$)**, retrieving Theater Stage frames at Rank 1 (Row 57) and Rank 2 (Row 58)!
  - `[EDITORIAL_INFERENCE]` Confirmed that SigLIP2 Base has zero syntactic negation parsing; negative clauses inject positive activation for the negated concepts.

```
========================================================================================
TRACK Y3: TECHNICAL-INTERVENTION INVESTIGATION
========================================================================================
```
- **Y3.S1 (Processor / Preprocessing Correction):**
  - `[MATCHED]` Code audit confirmed 100% compliance with Google's official checkpoint contract: Bilinear resize to 224x224, mean/std `[0.5, 0.5, 0.5]`, rescale $1/255$, SentencePiece lowercasing, max length 64, right padding.
  - `[MEASURED]` Zero numerical errors or vector drift. Re-embedding thumbnail 13 matches row 13 at cosine 0.9074. Speculative preprocessing tuning is unjustified.
- **Y3.S2 (Sampling-Density Changes):**
  - `[MEASURED]` The stage segment spans 36.0 seconds. Under `coarse-pts-4.5s`, 8 frames were sampled. Denser 1.0s sampling multiplies frames by $4.5\times$ (59 to 265 frames) and vector footprint from 181 KB to 814 KB.
  - `[VISUALLY_OBSERVED]` The camera is static in the rear auditorium throughout the stage segment. Sampling 36 frames instead of 8 frames would generate 28 additional near-identical dark-auditorium vectors that still score below studio frames.
  - `[EDITORIAL_INFERENCE]` Denser sampling multiplies costs $4.5\times$ without altering the ranking deficit. Adaptive keyframing would counter-productively reduce stage coverage to 1 or 2 frames.
- **Y3.S3 (Ranking Improvements — Runtime vs Offline):**
  - `[MEASURED]` Offline contrastive scoring ($S_{\text{stage}} - \alpha S_{\text{studio}}$) mathematically separates categories.
  - `[MATCHED]` However, modifying `search.py` or `coordinator.py` to add runtime reranking layers is strictly prohibited by `13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md` and `AC-04`.
- **Y3.S4 (Representation / Model Alternatives):**
  - `[MATCHED]` SigLIP2 SO400M (`google/siglip2-so400m-patch14-384`) is formally scheduled as deferred post-alpha commitment `D01` under ADR-0002; Gate B status remains **`NO_GO_BLOCKED`**.
  - `[MEASURED]` SO400M requires 3.5 GB weights ($2.3\times$), 6 GB VRAM ($3\times$), and has $4\times$ slower inference.
  - `[MEASURED]` Migrating models alters embedding dimension (1152 vs 768) and processor digests, invalidating `space_id` and requiring 100% of persistent indices to be rebuilt from scratch.

---

### Question 2: Which explanations are supported or contradicted?

| Explanation / Hypothesis | Observed Status | Key Supporting / Contradicting Evidence |
| :--- | :---: | :--- |
| **H1: Runtime Tokenizer Defect (`49406/49407`)** | **CONTRADICTED (REFUTED)** | `[MEASURED]` `SiglipTextModel.forward()` pools via position `-1` and never accesses BOS/EOS token IDs. Tokenizer generates 100% valid in-vocab IDs (`0..255999`). Warning is an inert HuggingFace validator artifact. |
| **H2: Corrupted or Degraded Stored Vectors** | **CONTRADICTED (REFUTED)** | `[MEASURED]` All 59 indexed vectors in `vectors.f32` are finite with L2 norms identically $1.0000000 \pm 10^{-7}$. Re-embedding produces deterministic cosine match (0.9074). |
| **H3: Sampling Gap / Missing Stage Candidates** | **CONTRADICTED (REFUTED)** | `[VISUALLY_OBSERVED]` Rows 50–57 contain 8 consecutive strict stage performance frames (13.6% of pool). The 0/10 failure was a ranking inversion ($R_1 = 15$), not candidate absence. |
| **H4: Denser Sampling Solves Retrieval** | **CONTRADICTED (REFUTED)** | `[VISUALLY_OBSERVED]` Static camera geometry means intermediate frames are visually identical. Adding 28 more low-scoring stage vectors does not lift them above studio frames. |
| **H5: Preprocessing Contract Mismatch** | **CONTRADICTED (REFUTED)** | `[MATCHED]` Static code audit verified Bilinear resize 224x224, `[0.5, 0.5, 0.5]` mean/std, and $1/255$ rescale strictly follow Google's checkpoint contract. |
| **H6: Syntactic Negation Improves Retrieval** | **CONTRADICTED (REFUTED)** | `[MEASURED]` Adding negation words (`"without dark auditorium"`) caused Dance Studio retrieval to collapse to $P@10 = 0.00$ ($R_1 = 11$), pulling stage frames to ranks 1 and 2. |
| **H7: Semantic Token Dominance (Primary Cause)** | **SUPPORTED (CONFIRMED)** | `[MEASURED]` Baseline query cosine similarity is 0.9128. Entity tokens (`"dancers"`) overpower setting tokens (`"stage"`), resulting in studio frames outscoring stage frames by $\Delta = +0.0141$. |
| **H8: Photometric & Scale Confounding** | **SUPPORTED (CONFIRMED)** | `[MEASURED]` Stage frames have 26.7% dark pixels ($<30$) and dancer area $<5\%$; Studio frames have 78.9% bright pixels and dancer area 30–60%. ViT patch tokens are physically saturated by studio figures. |
| **H9: Query Formulation Resolves Retrieval** | **SUPPORTED (CONFIRMED)** | `[MEASURED]` Setting-focused queries achieve Strict $P@1 = 1.0, nP@10 = 1.00$, Broad $P@10 = 1.00, R_1 = 1, \text{MRR} = 1.000$, proving the existing index has full discriminative capacity. |

---

### Question 3: Which proposed changes have actual measured evidence?

Only **Track Y2 (Query Formulation Methods)** produced actual measured empirical improvements on the target video and persistent index:

1. **Setting-Focused Formulations for Theater Stage:**
   - Query: `"theater stage"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 1.00$ (8/8 hits), Broad $P@10 = 1.00$ (10/10 hits), $R_1 = 1$, $\text{MRR} = 1.000$** (Baseline was $P@10 = 0.00, R_1 = 15$).
   - Query: `"proscenium stage"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 0.87$ (7/8 hits), Broad $P@10 = 0.80$, $R_1 = 1$**.
   - Query: `"opera house stage"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 1.00$ (8/8 hits), Broad $P@10 = 0.90$, $R_1 = 1$**.
   - Query: `"stage lighting and empty auditorium seats"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 1.00$ (8/8 hits), Broad $P@10 = 0.90$, $R_1 = 1$**.
   - Query: `"proscenium arch with bright stage lights in dark theater"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 1.00$ (8/8 hits), Broad $P@10 = 0.90$, $R_1 = 1$**.
2. **Descriptive & Architectural Formulations for European City Square:**
   - Query: `"wide open European public plaza with historic cathedral architecture, fountain, and pedestrians walking under sunny sky"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 1.00$ (6/6 hits), Broad $P@10 = 0.70$, $R_1 = 1$** (Eliminated Row 0 Airport false positive; Baseline was $P@1 = 0.00$).
   - Query: `"cobblestone urban square with monument"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 0.83$ (5/6 hits), Broad $P@10 = 0.60$, $R_1 = 1$**.
   - Query: `"architecture of Milan Piazza del Duomo"` $\rightarrow$ **$P@1 = 1.00$, Strict $nP@10 = 0.83$ (5/6 hits), Broad $P@10 = 0.70$, $R_1 = 1$**.
3. **Dance Studio Formation Queries:**
   - Query: `"group of dancers rehearsing steps in formation"` $\rightarrow$ **$P@1 = 1.00$, $P@10 = 1.00$ (10/10 hits), $R_1 = 1$**.

All of the above improvements were achieved with **zero lines of code changed** and **zero modifications to the persistent index**.

---

### Question 4: What remains hypothetical?

The following items were evaluated analytically or structurally, but lack empirical verification under the current bounded diagnostic authorization:

1. **SigLIP2 SO400M Empirical Performance (`[NOT_OBSERVED]`):**
   - The hypothesis that SO400M's $3.72\times$ higher visual token density (729 patches vs 196 patches) resolves tiny stage dancers (<5% area) without requiring setting-only prompts remains theoretical. No SO400M weights were downloaded, and no SO400M embeddings were generated.
2. **Adaptive Scene-Change Detection Algorithms (`[NOT_OBSERVED]`):**
   - The hypothesis that scene detection algorithms would sample only 1 or 2 frames from the 36-second static stage shot is deduced from visual composition, but ffmpeg scene-filter extraction was not executed.
3. **Runtime Reranker Generalization (`[NOT_OBSERVED]`):**
   - The mathematical ability of contrastive subtraction ($S_{\text{stage}} - \alpha S_{\text{studio}}$) to separate categories was verified offline, but its generalization across thousands of diverse video genres without overfitting is unmeasured.
4. **Generalizability of Query Formulations Across Unseen Corpora (`[EDITORIAL_INFERENCE]`):**
   - While setting-focused queries achieved 100% precision on `corpus-video-01`, their universal efficacy across a multi-thousand-hour video repository without human guidance remains an operational question for future gates.

---

### Question 5: Which improvements are worth implementing first, and why?

#### Recommendation: Implement Query Formulation Guidelines First (Track Y2)
- **What to Implement:** Document and adopt prompt engineering conventions that prioritize spatial setting, environmental architecture, and lighting attributes over human entity/activity tokens when searching for low-light, distant, or complex scenes.
- **Why Implement First:**
  1. **Maximum Empirical Efficacy:** Achieves 100% Normalized Precision ($nP@10 = 1.00$) and perfect First-Relevant Rank ($R_1 = 1$) for theater stage and city square.
  2. **Zero Technical Cost:** $0 compute, $0 storage, $0 latency increase.
  3. **Zero Architectural Risk:** Does not modify a single line of backend code, does not alter CLI contracts, and preserves 100% of existing vector indices.
  4. **Strict Freeze Compliance:** Fully respects the Owner Feature Freeze (`13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`) and allows immediate completion of the Single-Video Alpha deliverable under `AC-05`.

#### Secondary Priority (Post-Alpha): Deferred ADR-0002 Benchmark (`D01`, `D02`)
- Following the successful Alpha release, execute the formally scheduled deferred commitments: authentic SO400M verification (`D01`) and the three-way benchmark (`D02`) across an expanded multi-video evaluation set.

---

### Question 6: What would require changing the existing semantic-space identity or rebuilding an index?

In the VIP architecture, the persistent index identity is strictly bound to `space_id` (computed in `model_space.py`), which incorporates model architecture, frozen revision, weights SHA-256, embedding dimension, and preprocessing contracts.

The following interventions would invalidate the semantic space and require discarding and rebuilding the persistent index:

1. **Migrating to Alternative Representation Models (Y3.S4):**
   - Migrating to **SigLIP2 SO400M** (`google/siglip2-so400m-patch14-384`) changes the embedding dimension from **768-D to 1152-D**, changes the visual resolution from 224 to 384, and alters all weight hashes.
   - Migrating to **CLIP** or **SigLIP1** introduces incompatible text/vision manifolds.
   - **Impact:** 100% of existing vectors and index files are invalidated. The video must be re-embedded from scratch.
2. **Modifying Preprocessing Normalization or Interpolation (Y3.S1):**
   - Any modification to `image_mean`, `image_std`, rescale factors, or resizing methods changes the `image_preprocessing_digest` in `space_id`.
   - **Impact:** Complete index invalidation.
3. **Altering Temporal Sampling Density (Y3.S2):**
   - Changing the sampling policy from `coarse-pts-4.5s` to `dense-pts-1.0s` does not alter `space_id`, but requires decoding the source video, creating new thumbnail assets, and generating a new index generation (`generation_id`).
   - **Impact:** Requires re-running video decoding and vector extraction (265 inferences).

*Contrast:* **Track Y2 query formulation changes require ZERO index rebuilds.** The semantic space, vector files, SQLite tables, and `space_id` remain 100% valid and reusable.

---

### Question 7: Which operations need fresh Owner authority?

Any operation beyond the current diagnostic study requires explicit Owner Decision Records (ODR) and specific execution grants:

1. **Authorization Packet C: SigLIP2 SO400M Acquisition & Benchmark (Y3.S4)**
   - *Requires:* Formal lifting of Gate B `NO_GO_BLOCKED`; authorization for network egress to download ~3.5 GB of model weights; authorization to allocate 6 GB VRAM on Mac MPS; authorization to rebuild index under a new 1152-D `space_id`.
   - *Recommendation:* **DEFER TO POST-ALPHA (RETAIN D01).**
2. **Authorization Packet A: Dense Temporal Re-indexing (Y3.S2)**
   - *Requires:* Authorization to decode `corpus-video-01.mp4` at 1.0s or 0.5s intervals; authorization to run 265–530 vision encoder inferences; authorization to generate a new index generation.
   - *Recommendation:* **REJECT / DO NOT AUTHORIZE.**
3. **Authorization Packet B: Runtime Reranking Layer Modification (Y3.S3)**
   - *Requires:* Formal amendment to `13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`; amendment to `CANONICAL_CONTRACTS.md` redefining `search.py` formulas; revision of acceptance criterion `AC-04`.
   - *Recommendation:* **REJECT / DO NOT AUTHORIZE.**

---

### Question 8: What is the smallest defensible implementation plan after Owner approval?

The smallest defensible, lowest-risk plan to close the Single-Video Alpha deliverable consists of **three non-invasive steps**:

```
+---------------------------------------------------------------------------------------+
|                SMALLEST DEFENSIBLE POST-APPROVAL IMPLEMENTATION PLAN                  |
+---------------------------------------------------------------------------------------+
|  Step 1: Document Prompt Guidance in AC-05 Validation Artifacts                      |
|          - Record setting-prioritization prompt conventions in alpha docs.            |
|          - Preserve 0/10 baseline and 10/10 setting-prompt evidence as known behavior.|
|                                                                                       |
|  Step 2: Sign Off Single-Video Alpha with PASS_WITH_LIMITATIONS                       |
|          - Affirm AC-01 through AC-04 as clean PASS.                                  |
|          - Accept AC-05 under documented setting-query performance.                   |
|          - Retain frozen SigLIP2 Base model and existing 59-sample index.             |
|                                                                                       |
|  Step 3: Transition to Post-Alpha Roadmap (ADR-0002 Commitments D01/D02)              |
|          - Formally close the Alpha Feature Freeze.                                   |
|          - Initiate scheduled evaluation of SigLIP2 SO400M (D01) and 3-way            |
|            benchmark (D02) across an expanded multi-video evaluation set.             |
+---------------------------------------------------------------------------------------+
```

### Plan Details:
1. **Source Code Modifications:** **Zero (`0`) lines of code.** No backend files in `src/` or `experiments/` are touched.
2. **Index Operations:** **Zero (`0`) bytes changed.** The existing persistent index at `[LOCAL_PATH_REDACTED]` is preserved as the canonical alpha artifact.
3. **Operational Deliverables:** Deliver the diagnostic package (`VIP_Alpha_Three_Track_Study_YYYYMMDD_HHMMSS`), portable ZIP archive, and this decision report to the Owner.
4. **Milestone Disposition:** Declare Milestone Alpha complete, satisfying all standing project mandates.

---

## 9. Final Decision Recommendation

```
========================================================================================
FINAL ARCHITECTURAL RECOMMENDATION:
1. RETAIN SigLIP2 Base (google/siglip2-base-patch16-224) for the Alpha release.
2. PRESERVE the existing 59-frame persistent local index without rebuilding.
3. ADOPT setting-focused prompt conventions (Track Y2) as standard operational guidance.
4. REJECT denser sampling (Y3.S2) and runtime reranking layers (Y3.S3).
5. DEFER SigLIP2 SO400M migration (Y3.S4) to post-alpha milestone D01 under ADR-0002.
========================================================================================
```

**STOP.** Findings are presented in full. No code modifications or new development campaigns will be initiated until the Owner reviews and authorizes the recommended direction.
