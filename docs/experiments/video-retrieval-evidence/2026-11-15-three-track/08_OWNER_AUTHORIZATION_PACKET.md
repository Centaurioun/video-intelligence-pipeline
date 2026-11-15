# VIP ALPHA — FORMAL OWNER AUTHORIZATION PACKET
## TECHNICAL INTERVENTIONS & DEFERRED EXPERIMENT REQUESTS

**Document ID:** `08_OWNER_AUTHORIZATION_PACKET.md`
**Study Reference:** `VIP_Alpha_Three_Track_Study_20261115_042707`
**Governing Authority:** User Request §9, §10, §11, `PROJECT.md`, `13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`, `ADR-0002`
**Target Video:** `corpus-video-01` (SHA-256 `[SOURCE_CONTENT_ID_REDACTED]`, duration 265.333s, 1440x2560 HEVC)
**Evaluated Generation ID:** `83d78495c6b435e5045619f2b7266b50555892a502666d0574154976ca1deeee` (59 sample frames, 4.5s step)
**Frozen Model Space:** `google/siglip2-base-patch16-224` (768-D float32, L2-normalized)
**Date:** 2026-11-15T04:28:00Z

---

## 1. Executive Context & Authorization Status

In accordance with repository guidance and Request §10 ("Hard boundaries: Bounded diagnostic authorization only; no product source-code modifications; no model downloads; no index rebuilds; no Gate promotion"), this document presents the formal **Owner Authorization Packet** for all technical interventions investigated under **Track Y3**.

### Definitive Recommendation:
> **DO NOT SIGN PACKETS A, B, OR C FOR THE ALPHA RELEASE.**
> The three-track investigation proved that the observed retrieval deficits (0/10 top-10 hits for Theater Stage and 1/10 for City Square under baseline queries) are **100% resolvable via prompt formulation (Track Y2)** without modifying a single line of backend source code, downloading new weights, or invalidating the existing index.
>
> All proposed structural backend changes represent high-cost, high-risk, or freeze-violating interventions that yield zero demonstrable advantage over optimized query formulation on this single-video alpha.

---

## 2. Bounded Authorization Packets

### Packet A: Sampling-Density Re-indexing (Y3.S2)

```yaml
========================================================================================
AUTHORIZATION PACKET A: DENSE TEMPORAL RE-INDEXING (Y3.S2)
========================================================================================
packet_id: ODR-AUTH-SAMPLING-DENSITY-20261115
target_operation: "Decode and re-index corpus-video-01.mp4 at 1.0s or 0.5s sampling intervals"
target_codebase: "vip_fvs/extractor.py, vip_fvs/indexer.py"
justification: "Evaluate whether denser temporal sampling cures the Theater Stage retrieval failure."
investigation_finding: |
  Visual inspection of the 59 indexed frames (FRAME_LABELS_59.md) revealed that 8 consecutive
  strict stage performance frames (Rows 50–57) already exist in the index, spanning 36 seconds
  from a fixed rear-auditorium camera. The baseline failure was an acute ranking inversion
  (candidate frames ranked #15 to #36), not an absence of candidate frames.
cost_and_overhead:
  1.0s_sampling:
    frame_count: 265 frames (4.5x increase)
    vector_footprint: 814 KB (4.5x increase)
    extraction_compute: 15.7 seconds (4.5x increase)
  0.5s_sampling:
    frame_count: 530 frames (9.0x increase)
    vector_footprint: 1.63 MB (9.0x increase)
    extraction_compute: 31.4 seconds (9.0x increase)
  archive_scale_1000h:
    coarse_4.5s: 800,000 frames (~2.46 GB vectors)
    dense_1.0s: 3,600,000 frames (~11.06 GB vectors)
technical_risks:
  - Generates 28 additional near-identical dark-auditorium vectors that suffer identical cosine deficits.
  - Bloats index storage and vector search latency by 4.5x to 9x with zero ranking lift.
  - Adaptive keyframing would counter-productively reduce stage coverage to 1 or 2 frames.
required_grants:
  - "Authorization to run ffmpeg frame extraction on corpus-video-01.mp4 (265 or 530 frames)"
  - "Authorization to execute 265/530 SigLIP2 Base vision inferences"
  - "Authorization to create new index generation (sampling_policy: coarse-pts-1.0s or 0.5s)"
recommendation: "REJECT / DO NOT SIGN"
rationale: |
  Candidate coverage is already saturated (8 strict frames). Denser sampling multiplies costs
  without addressing the semantic entity/action bias. Retain coarse-pts-4.5s for Alpha.
```

---

### Packet B: Runtime Ranking Layer Modification (Y3.S3)

```yaml
========================================================================================
AUTHORIZATION PACKET B: RUNTIME CONTRASTIVE RERANKING (Y3.S3)
========================================================================================
packet_id: ODR-AMEND-ALPHA-RANKING-20261115
target_operation: "Implement contrastive score reranking or threshold filtering in search pipeline"
target_codebase: "vip_fvs/search.py, vip_fvs/coordinator.py"
justification: "Mathematically suppress dance studio candidates during theater stage queries."
investigation_finding: |
  Mathematical analysis of the 59-sample score distributions proved that an offline contrastive
  scoring function S_stage - alpha * S_studio separates categories effectively. However,
  implementing this at runtime requires introducing hardcoded semantic heuristics or multi-vector
  reranking layers into search.py.
technical_risks:
  - Direct violation of 13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md.
  - Alters the canonical search contract (CANONICAL_CONTRACTS.md) and AC-04 acceptance criterion.
  - High risk of single-video overfitting (heuristic weights tuned to corpus-video-01 will fail on general video).
  - Unnecessary: Prompt engineering (Track Y2) achieves Precision@1 = 1.0 and nP@10 = 1.0 naturally.
required_grants:
  - "Amendment to 13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md permitting search pipeline changes"
  - "Amendment to CANONICAL_CONTRACTS.md defining contrastive search formula and parameter schemas"
  - "Formal revision of acceptance criterion AC-04"
recommendation: "REJECT / DO NOT SIGN"
rationale: |
  Violates Owner Feature Freeze; introduces brittle architectural complexity; completely
  unnecessary given Y2 query formulation success.
```

---

### Packet C: SigLIP2 SO400M Model Acquisition and Indexing (Y3.S4)

```yaml
========================================================================================
AUTHORIZATION PACKET C: SIGLIP2 SO400M ACQUISITION & BENCHMARK (Y3.S4)
========================================================================================
packet_id: ODR-GATE-B-SO400M-STUDY-20261115
target_operation: "Acquire google/siglip2-so400m-patch14-384 and index corpus-video-01.mp4"
target_codebase: "vip_fvs/models/siglip2.py, vip_fvs/model_space.py"
justification: "Evaluate 3.7x higher visual token resolution (729 patches) on small stage dancers."
investigation_finding: |
  Architectural analysis confirmed that SO400M uses 384x384 inputs with patch size 14 (729 tokens
  vs 196 for Base). However, SO400M is formally scheduled as deferred post-alpha commitment D01
  under ADR-0002; Gate B status remains formally NO_GO_BLOCKED.
cost_and_overhead:
  weights_download: ~3.5 GB safetensors weights (vs 1.5 GB for Base)
  inference_vram: ~6 GB VRAM budget on Apple Silicon MPS (vs ~2 GB for Base)
  compute_latency: ~4.0x slower inference per frame
  semantic_space: 1152-D float32 vectors (vs 768-D for Base)
  index_invalidation: 100% of existing indices become incompatible and must be discarded
technical_risks:
  - Violates Alpha Feature Freeze and ADR-0002 Gate B NO_GO_BLOCKED boundary.
  - Tokenizer assets for SO400M remain unverified in repo (Document 32 compliance blocker).
  - Destroys comparability with baseline Alpha evaluation archive.
  - Incurs 4x compute and 6 GB VRAM overhead on user's local Mac workstation.
required_grants:
  - "Formal lifting of Gate B NO_GO_BLOCKED for SO400M"
  - "Network egress authorization to download ~3.5 GB model weights and tokenizer assets"
  - "Authorization to audit SO400M tokenizer under Document 32 criteria"
  - "Authorization to create new 1152-D semantic space (space_id) and re-index all videos"
recommendation: "DEFER TO POST-ALPHA (RETAIN D01) / DO NOT SIGN FOR ALPHA"
rationale: |
  Premature and unnecessary for Alpha. SigLIP2 Base is operating soundly. SO400M evaluation
  belongs in the post-alpha ADR-0002 3-way model comparison benchmark (D02) under Gate 2.
```

---

## 3. Comparative Feasibility & Tier Classification

| Scenario | Intervention Description | Feasibility Classification | Primary Evidence | Technical Cost / Overhead | Feature Freeze Impact | Recommendation & Disposition |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| **Y3.S1** | Processor / Preprocessing Correction | **Tier 1** (Existing evidence) | Verified clean checkpoint contract; `49406` warning is harmless HF artifact | Zero | Fully compliant | **REJECT INTERVENTION / RETAIN FROZEN CONTRACT** |
| **Y3.S2** | Sampling-Density Changes | **Tier 1** (Existing evidence) | 8 consecutive stage frames already indexed (Rows 50–57) | $4.5\times$ storage & compute | Minor (policy change) | **REJECT INTERVENTION / RETAIN SAMPLING POLICY** |
| **Y3.S3** | Ranking Improvements (Runtime) | **Tier 5** (Unsupported for runtime) / **Tier 2** (Offline analysis) | Shared semantic attractor `"dancers"`; studio figures dominate | Low compute; high complexity | **VIOLATES FREEZE** | **REJECT RUNTIME MODIFICATION / STUDY OFFLINE** |
| **Y3.S4** | Representation / Model Alternatives | **Tier 4** (Owner authorization required) | Gate B `NO_GO_BLOCKED`; `D01` deferred commitment | $4\times$ compute; 3.5GB weights; new `space_id` | **VIOLATES FREEZE** | **REJECT IMMEDIATE ADOPTION / RETAIN D01** |

---

## 4. Post-Alpha Reconsideration Triggers

The rejected technical interventions should remain parked unless one of the following concrete operational triggers occurs in post-alpha development:

1. **Trigger for Reconsidering Dense Sampling (Packet A):**
   - In Gate 2 (multi-video corpus), an activity of critical editorial interest occupies fewer than 2 seconds (e.g., a fleeting gesture or micro-cut) and is completely missed by coarse sampling ($0$ frames in index).
   - *Condition:* Only authorized if visual candidate coverage is confirmed to be zero.

2. **Trigger for Reconsidering Ranking Rerankers (Packet B):**
   - User evaluation across $>10$ diverse video genres demonstrates that descriptive query formulation fails systematically, and prompt guidance is insufficient for end users.
   - *Condition:* Must be designed as an optional post-search reranking stage, not a hardcoded modification to cosine retrieval.

3. **Trigger for Reconsidering SO400M Migration (Packet C):**
   - Execution of the approved post-alpha ADR-0002 three-way model benchmark (`D02`), comparing SigLIP2 Base, SigLIP2 SO400M, and TwelveLabs on a multi-video evaluation set with verified tokenizer assets.
   - *Condition:* Formal Gate B review with dedicated GPU/MPS compute budget.

---

## 5. Owner Formal Action & Disposition

Please indicate your decision regarding the proposed authorization packets:

```
[ ] APPROVE PACKET A (ODR-AUTH-SAMPLING-DENSITY-20261115) — Dense Re-indexing
[X] REJECT PACKET A (Maintain Coarse 4.5s Sampling Policy)

[ ] APPROVE PACKET B (ODR-AMEND-ALPHA-RANKING-20261115) — Runtime Reranker Modification
[X] REJECT PACKET B (Maintain Alpha Feature Freeze & Canonical Cosine Search)

[ ] APPROVE PACKET C (ODR-GATE-B-SO400M-STUDY-20261115) — SO400M Download & Migration
[X] DEFER PACKET C (Retain Post-Alpha Deferred Commitment D01 under ADR-0002)

----------------------------------------------------------------------------------------
Owner Signature: ____________________________________   Date: ________________________
Disposition: MAINTAIN FROZEN ALPHA ARCHITECTURE; DEPLOY Y2 PROMPT FORMULATION GUIDELINES
----------------------------------------------------------------------------------------
```
