# WP-NT-4 — Terminal Research Handoff & Publication Record

**Date:** 2026-12-06  
**Branch:** `independent_capability_frontier`  
**Base:** `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`  
**Model Integrity (`model.safetensors` SHA-256 pre & post):** `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`  
**Scope Boundary:** WP-NT-4 research closure is **NOT** VIP Gate promotion or canonical product integration approval. Fine-tuning remains **OPTIONAL** and **DEFERRED**.

---

## 1. Adopted Terminal Research Dispositions

### 1.1 `O18` — Native MRL & Retrieval Efficiency
- **Native reduced-dimensional encoding (`512/256/128` via `model.truncate_dim`):** **`PASS`** (within tested model/processor/input/normalization scope).
- **Direct-vs-post-hoc parity:** **`PASS`** within tested scope (`9/9` pairs: `cosine_similarity` `0.99999999`–`1.00000001`, `max_cosine_distance <= 1.55e-15`, `max_l2_distance <= 6.31e-8`).
- **Two-stage shortlist retrieval (`256-D` + `768-D` rerank):** **`EXPLORATORY_INTEGRATION_CANDIDATE`** (not an adopted production configuration; retaining both `256-D` and `768-D` vectors does not automatically reduce total storage).
- **Production dimension selection:** **`NOT_AUTHORIZED`**.
- **Real-archive semantic retrieval quality:** **`NOT_OBSERVED`**.
- **Large-scale `1.872M` infrastructure benchmark:** **`FAIL_RESOURCE_CEILING_EXCEEDED`** (`12.69 GiB > 10.0 GiB` RSS; `10k/100k/320k` `PASS`).

### 1.2 `O16` — Audio Semantic Retrieval
- **Local audio encoding (`16 kHz` mono `float32` nested dict):** **`PASS`**.
- **Embedding repeatability:** **`PASS`** within tested scope (`bitwise_equal = True`, `max_cosine_distance = 0.0`).
- **Observed processor duration limit:** **`PASS`** for the exact tested local processor configuration (`30.0 s` / `2999` frames / `750` audio tokens clamp; `cos_sim(30s, 35s) = 1.0`).
- **Synthetic text-to-audio discrimination:** **`PARTIAL / INCONCLUSIVE`** (`aud_noise_white` acted as a hub for 5/6 queries; `q_major_chord` ranked tonal fixtures top-3).
- **Audio-to-audio (`b2_*.npy`, offline):** `aud_tonal_cmaj_sustained` vs `aud_tonal_amin_sustained` `0.9673`, vs `aud_rhythm_120bpm` `0.8285`, vs `aud_silence_zero` `0.8010`; `aud_silence_zero` vs `aud_noise_white` `0.7938`; `aud_applause_bursts` vs `aud_noise_white` `0.8700`.
- **Real-world music & performing-arts retrieval:** **`NOT_OBSERVED`**.
- **Production audio-semantic integration:** **`DEFERRED`**.

### 1.3 `O09` — Constraint-Aware Fusion
- **Model-free contracts (`6` arms, `UNKNOWN` gating, `CALIBRATION_LEAKAGE_FORBIDDEN`):** **`PASS`** (`7/7` unit tests, `0` MPS).
- **Real-data calibration & effectiveness:** **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`**.

---

## 2. Resource Ledgers & Fresh Exact-Head Verification
- **Requalification Grant (`39 / 60` MPS inputs, `2.064576 s` MPS, `111,711 B` artifacts):** `O18` `12/12` (`0.51847 s`), `O16` `27/48` (`1.546106 s`).
- **Historical Exhausted Grant:** `128 / 128` MPS inputs (`12.732113 s` MPS, `140,156 B` artifacts).
- **Fresh Exact-Head Regressions:**
  - `tests/eg2_research`: **`199 passed, 358 subtests passed in 17.68s`**
  - `tests/retrieval_quality`: **`49 passed in 0.09s`**

---

## 3. Remaining `WP-NT-2`, `WP-NT-3`, `WP-NT-5` Dependencies & Reconsideration Triggers
- **`WP-NT-2` (`O02`, `O04`) & `WP-NT-3` (`O01`, `O12`, `O03`):** Gated on `codex/vip07` convergence (not activated here).
- **`WP-NT-5` (`O05`, `O06`, `O10`, `O11`, `O19`) & `O09` Real-Data Eval:** Gated on `O22` human-gold / cleared pilot data (`BLOCKED_PENDING_O22_REAL_LABELED_DATA`).
- **Reconsideration Triggers:** `O18` production dimension selection requires `O22` real-archive `P@5` + bounded-memory `1.872M` benchmark; `O16` requires real-container `ffmpeg` audio + `SOURCE_PTS` validation.
