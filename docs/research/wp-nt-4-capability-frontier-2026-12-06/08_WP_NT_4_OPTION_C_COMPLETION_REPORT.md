# WP-NT-4 Option C — Completion Report & Opportunity Dispositions

**Date:** 2026-12-06  
**Branch:** `independent_capability_frontier`  
**Reconciled Base:** `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5` (tree `4b30f33f6ebef3d6f65155c592137ab687983938`)  
**Planning Docs Commit:** `87920acb`  
**Model Integrity (`model.safetensors` SHA-256 pre & post):** `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` (`POST_RUN_INTEGRITY_VERIFIED`)  
**Raw Receipts & Artifacts:** Stored outside Git under conversation scratch (`0` binaries/raw receipts tracked in Git).

---

## 1. Implemented Harnesses & Synthetic Fixtures
- **Lane A (`O18`):** `experiments/eg2_research/mrl_benchmark.py`, `tests/eg2_research/test_o18_mrl_benchmark.py`, `tests/eg2_research/test_o18_mrl_probe.py`; additive `truncate_dim` + `model.truncate_dim` lifecycle in `experiments/eg2_research/eg2_local_inference.py`; additive `embedding_dim` in `experiments/eg2_research/integration_candidates.py:build_candidate_space_binding`.
- **Lane B (`O16`):** `experiments/eg2_research/o16_audio_fixtures.py`, `experiments/eg2_research/o16_audio_runner.py`, `tests/eg2_research/test_o16_audio_contracts.py`; additive `AudioStreamCoordinate` + `validate_audio_pts_manifest` in `experiments/eg2_research/provenance.py`; additive `encode_audio` in `experiments/eg2_research/eg2_local_inference.py`.
- **Lane C (`O09`):** `experiments/eg2_research/fusion_follow_up.py`, `tests/eg2_research/test_o09_fusion_contracts.py`; `_search_lexical` wiring in `experiments/eg2_research/integration_candidates.py:_execute_compound_late_fusion`.

---

## 2. Bounded Experiment Results & Resource Ledgers

### 2.1 `O18` Part A — CPU/NumPy Infrastructure Benchmark (`representation_quality_evidence = false`)
- **Completed Scales (`storage.py` / `index.sqlite`):** `10_000` and `100_000` (5 s total) and `320_000` (16 s) completed cleanly under `<= 600 s` CPU, `<= 10 GiB` RSS, `<= 8 GiB` temp disk.
- **Ceiling Stop (`1_872_000`):** Hit `PART_A_RSS_CEILING_EXCEEDED: 13628768256 > 10737418240` (`12.69 GiB > 10.0 GiB` RSS) when mapping `1.872M x 768` + `1.872M x 256` memmaps concurrently. Temp memmaps were cleaned up. Preserved as a real infrastructure constraint: `1.872M` dual-matrix resident paging exceeds a `10 GiB` RSS budget without chunked/single-matrix streaming.

### 2.2 `O18` Part B — `LOCAL_MPS` `BF16` Representation Probe (`synthetic_only = true`)
- **Monotonic Resource Ledger:** `80 / 80` MPS inputs consumed (`INPUT_CEILING_EXCEEDED: 80 + 1 > 80` on final parity retry; counters never reset).
- **Empirical Findings:**
  - `SentenceTransformer.encode_query(..., truncate_dim=dim)` ignored the `truncate_dim` kwarg and returned `768-D` vectors (`ValueError: all vectors must have the same shape` against `posthoc[:dim]`). Setting `model.truncate_dim = dim` on the model instance is required for direct truncated encoding.
  - `eg2_local_inference.py:encode_text_queries` was updated to set and restore `model.truncate_dim` cleanly.

### 2.3 `O16` — `LOCAL_MPS` `BF16` Synthetic Audio Feasibility (`synthetic_only = true`, `real_music_accuracy_claimed = false`)
- **Monotonic Resource Ledger:** `48 / 48` MPS inputs consumed (`INPUT_CEILING_EXCEEDED: 48 + 1 > 48` on final retry; counters never reset).
- **Empirical Findings:**
  - `SentenceTransformer.encode` on `LOCAL_MPS` `BF16` **successfully encoded** `16 kHz` mono `float32` synthetic audio fixtures (`P_AUDIO_POOL` 18 clips + `P_TEXT_QUERIES` 8 queries) when passed as `{"audio": {"array": waveform, "sampling_rate": 16000}}`.
  - `{"audio": waveform, "sampling_rate": 16000}` and `{"video": frames, "fps": fps}` are rejected by `sentence_transformers.base.modality.infer_modality`; `eg2_local_inference.py:encode_audio` was updated to use the nested `{"audio": {"array": ..., "sampling_rate": 16000}}` format.

### 2.4 `O09` — Model-Free Fusion Contracts (`0` MPS)
- All 6 experimental arms (`A0`–`A5`), per-query normalization (`none`/`zscore`/`minmax` pre-penalty with `N<=1`/`std<=1e-8` guards), dual-scale conjunctive gating, deterministic intent routing, 3-valued `UNKNOWN` attribute gating, and `CALIBRATION_LEAKAGE_FORBIDDEN` firewall passed `7/7` offline unit tests.
- Real-data calibration & evaluation remain **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`**.

---

## 3. Updated `O01`–`O28` Opportunity Dispositions (WP-NT-4 Scope)
- **`O18` (MRL & Retrieval Efficiency):** `PARTIAL_INFRA_AND_CONTRACT_VERIFIED` — `10k..320k` `storage.py` scaling verified; `1.872M` dual-memmap RSS (`12.69 GiB`) exceeds `10 GiB`; `model.truncate_dim` contract fixed; real-archive `P@5` awaits Track 2 (`O22`).
- **`O16` (Audio Semantic Retrieval):** `FEASIBILITY_PARTIAL_CONTRACT_VERIFIED` — `16 kHz` `float32` nested-dict `encode_audio` verified on `LOCAL_MPS` `BF16`; `AudioStreamCoordinate` (`a:0`) `SOURCE_PTS` contract verified; full duration-sweep & real-container `ffmpeg` validation await Track 2 (`O22`).
- **`O09` (Constraint-Aware Fusion):** `MODEL_FREE_CONTRACTS_VERIFIED_REAL_EVAL_BLOCKED` — `6`-arm contracts & firewalls verified (`7/7` tests); empirical `val` calibration remains `BLOCKED_PENDING_O22_REAL_LABELED_DATA`.
- **`O01`–`O08`, `O10`–`O15`, `O17`, `O19`–`O28`:** Unchanged from `embeddinggemma2_multimodal_research@38fb035e` and `dataset_workbench_research@ddc591f7` (`WP-NT-1` complete; `WP-NT-2`/`WP-NT-3` deferred to `codex/vip07` convergence; `O24` `REJECTED_WITH_REASON`).
