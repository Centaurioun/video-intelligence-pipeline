# Deliverable 9: Evidence-Gated Reusable Integration Candidates

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research`  
**Base Commit:** `ca5f16d5f7908b162079cadce32299a8051d039c`  
**Status:** `CANDIDATE_INTERFACES_DELIVERED` (Non-canonical research deliverable; `src/vip_fvs/*` untouched)  
**Scope & Claim Framing:** `feasibility_only = true` | `ballet_efficacy_claimed = false` | `canonical_vip_modified = false`  
**Implementation Module:** `experiments/eg2_research/integration_candidates.py`  
**Unit Test Suite:** `tests/eg2_research/test_integration_candidates.py`

> **Evidence & Authority Boundary:** All accept, caveated-experimental, reject, and hold decisions below are strictly gated by `MEASURED` Lane B findings (`docs/research/eg2-multimodal-research-2026-12-04/12_M2_LANE_B_FEASIBILITY_REPORT.md` and `outputs/eg2_research/lane_b/lane_b_results.json`). Existing canonical contracts in `src/vip_fvs/*` remain unchanged; any promotion into `src/vip_fvs/*` requires explicit Owner authorization and maintainer review.

---

## 1. Evidence-Gated Decision Matrix

| Candidate Interface / Opportunity | Deliverable 9 Disposition | Measured Lane B Evidence (`12_M2_LANE_B_FEASIBILITY_REPORT.md` / `lane_b_results.json`) | Implemented Guardrail in `integration_candidates.py` |
|---|---|---|---|
| **Offline `LOCAL_MPS` EG2 Inference & `SpaceBinding` Receipt Contract (`O01`, `O12`)** | **ACCEPT AS CANDIDATE INTERFACE** | `BF16` + `140` tokens deterministic (`0.0` video / `2.22e-16` image repeat cosine delta, `~0.15s` image / `~1.15s` 16f video); `do_sample_frames=False` + `max_frames=len(frames)` gave `100%` frame retention (`8/8`, `16/16`, `32/32`). `280` tokens increased driver memory to `7.06 GiB` (`~2.39x` latency); `FP32` spiked RSS to `5.43 GiB` (`5.98x` latency, `3.71e-5` cosine delta vs `BF16`). | `EG2InferenceProfile` defaults to `bfloat16` + `140`; requires `experimental_opt_in=True` for `280` or `float32`; enforces `do_sample_frames=False`; isolates each profile in its own `SpaceBinding` (`build_candidate_space_binding`) and blocks cross-space queries via `assert_query_candidate_compatible`. |
| **Terminology-Aware Query Expansion + FTS5 + RRF (`O02`, `O04`, `B1`)** | **ACCEPT AS CANDIDATE INTERFACE** | `B0` bare FR/TR queries scored `P@1 = 0.0` (`MRR = 0.2107`); `B1` (`<= 3` variants, zero vector averaging, SQLite FTS5 `unicode61`, `rrf_fuse(k=60)`) reached `P@1 = 0.75` (`MRR = 0.8750`, `+0.6643` delta) and emitted `AMBIGUOUS_TERM:arabesk->(arabesque vs arabesk music)`. Lift relied on synthetic oracle metadata (`concept_id + description`). | `CandidateRetrievalAdapter` bridges `QueryEnvelope.from_text(...)` to `expand_query_variants(max_variants<=4)` + `LexicalSidecarIndex` + `rrf_fuse(k=60)`, delegates optionally to `SemanticIndexEngine` (`query_engine_text_b1`), preserves `AMBIGUOUS_TERM` warnings, and falls back gracefully to dense-only (`dense_only_no_lexical_metadata`) when FTS5 metadata is absent. |
| **Typed Image-Reference & Video-Reference Query Seams (`O05`, `O06`)** | **ACCEPT AS EXPERIMENTAL CANDIDATE INTERFACE (CAVEATED)** | `O05` image-to-video hit `MRR = 1.0`, `P@1 = 1.0`, **but exposed `silhouette_over_bg_margin = -0.011721`** (same-background/different-pose `0.908787` > same-pose/different-background `0.897066`). `O06` video-to-video reused cached candidate vectors across CFR/VFR/NTSC (`SOURCE_PTS`) with `MRR = 0.8333`, `P@1 = 0.6667` (`2/6` misses across background/reversal shifts). | `CandidateMultimodalQuery` wraps `IMAGE_REFERENCE` and `VIDEO_REFERENCE` (`experimental_candidate=True`) **without** modifying `QueryEnvelope` or creating invalid `EXECUTABLE` reference envelopes. `VIDEO_REFERENCE` requires `SOURCE_PTS` `TemporalCoordinate`; `IMAGE_REFERENCE` emits `BACKGROUND_OVER_POSE_BIAS_WARNING`. |
| **Single-Vector Interleaved Text+Image Query (`O09`)** | **REJECT SINGLE-VECTOR INTERLEAVING; ROUTE VIA CALIBRATED LATE FUSION** | Single-vector `"{text} <|image|>"` (`prompt_name=None`) collapsed `6/6` queries to `image_only` (`delta = 0.0` on every strict/broad metric, `cos(inter, img) > cos(inter, txt)` on `6/6`) and missed `o09_q1` (`vid_arabesque_studio_cfr` instead of `vid_arabesque_stage_vfr`). Unweighted 1:1 `rrf_text_image` resolved `o09_q1` but degraded `o09_q4` and `o09_q5` due to weak `text_only` (`MRR = 0.4196`). | `SingleVectorInterleavingRejectedError` fails closed on `INTERLEAVED_SINGLE_VECTOR` or `fusion_mode="single_vector_interleaved"` (unless explicit override). `COMPOUND_TEXT_IMAGE` routes through `calibrated_late_fuse` with configurable arm weights (`0.70`/`0.30` default) and `min_text_top_score` / `min_text_score_spread` gating so weak `text_only` arms do not degrade `image_only`. |
| **Temporal-Direction / Timestamped Video Interfaces (`O10`, `O12`)** | **HOLD / DO NOT EXPOSE AS DIRECTIONAL OR TIMESTAMPED** | Frame-order permutation shifted cosine distance `7.70e-4` to `2.42e-3` (above `3.71e-5` noise floor), yet forward-vs-reversed cosine stayed `0.9983–0.9992` and directional text-to-video accuracy was **`3/6` (50% chance)** with `vid_static_control` beating `"figure rising upward..."` by `+0.0337`. `add_timestamps=True` crashed with `ValueError: no fps` in `transformers 5.24.1`. | `TemporalDirectionUnsupportedError` fails closed whenever `add_timestamps=True` or `directional_motion_claim=True` (`EG2InferenceProfile`, `validate_video_processor_options`, `CandidateMultimodalQuery`). `SOURCE_PTS` `TemporalCoordinate` binds non-directional video-reference intervals cleanly. |

---

## 2. Candidate Module Architecture (`experiments/eg2_research/integration_candidates.py`)

### 2.1 Module-Level Import & Boundary Invariants
1. **Zero Heavy Imports at Module Load:** `integration_candidates.py` imports exclusively Python stdlib, `numpy`, `eg2_research.{baselines,eg2_local_inference,provenance}`, and `vip_fvs.query_modality` (all pure stdlib + NumPy). Zero `torch`, `transformers`, `sentence_transformers`, `PIL`, `cv2`, or `vip_embed_spike` imports occur at module level, allowing `PYTHONPATH=src:experiments python3 -m unittest discover -s tests/eg2_research -p 'test_*.py' -v` to run cleanly on system `python3`.
2. **Canonical Non-Mutation:** `src/vip_fvs/query_modality.py`, `src/vip_fvs/retrieval_adapter.py`, and `src/vip_fvs/semantic_index.py` are **not modified**. `PersistentLocalSemanticIndexEngine` is **not duplicated**; `CandidateRetrievalAdapter.query_engine_text_b1(...)` delegates directly via the structural `SemanticIndexEngineProtocol` (`build_generation_spec`, `query`).
3. **`QueryEnvelope` Fail-Closed Preservation:** `QueryEnvelope(modality=IMAGE_REFERENCE|VIDEO_REFERENCE, capability=EXECUTABLE)` continues to raise `ValueError("REFERENCE_MODALITY_NOT_EXECUTABLE")`. `CandidateMultimodalQuery` keeps a `DECLARED` / `NOT_AVAILABLE` `QueryEnvelope` inside `declared_reference_envelope` and isolates experimental execution behind `experimental_candidate=True`.

### 2.2 Public Surface Summary

- **Profiles & Space Isolation (`O01`, `O12`):**
  - `EG2InferenceProfile`: `default_bf16_140()` (default), `experimental_bf16_280()` (opt-in), `experimental_fp32_140()` (opt-in). Rejects `float16`, `do_sample_frames=True`, `add_timestamps=True` (`TemporalDirectionUnsupportedError`), and un-opted-in `280`/`float32`.
  - `build_candidate_space_binding(profile)` -> `SpaceBinding` with distinct SHA-256 `space_id` per `(dtype, vision_tokens_per_frame)` configuration (`bf16_140`: `2e6e1be1eda3...`, `bf16_280`: `51242b8dcb46...`, `fp32_140`: `daeb85ef8156...`).
  - `validate_video_processor_options(frame_count, profile=...)` -> enforces `do_sample_frames=False`, `max_frames=frame_count`, `add_timestamps=False`.
- **Typed Candidate Queries (`O05`, `O06`, `O09`, `O10`/`O12`):**
  - `CandidateQueryModality`: `TEXT`, `IMAGE_REFERENCE`, `VIDEO_REFERENCE`, `COMPOUND_TEXT_IMAGE`, `INTERLEAVED_SINGLE_VECTOR` (fail-closed rejected by default).
  - `CandidateMultimodalQuery`:
    - `from_text(text)` / `from_query_envelope(envelope)`: bridges `TEXT` `QueryEnvelope` (`experimental_candidate=False`), or lifts `DECLARED` `IMAGE_REFERENCE` / `VIDEO_REFERENCE` envelopes into `experimental_candidate=True` (requiring explicit `SOURCE_PTS` `TemporalCoordinate` for `VIDEO_REFERENCE`).
    - `from_image_reference(reference)`: attaches `BACKGROUND_OVER_POSE_BIAS_WARNING`.
    - `from_video_reference(reference, temporal_coordinate=..., add_timestamps=False, directional_motion_claim=False)`: enforces `time_domain == "SOURCE_PTS"` and `DIRECTIONAL_MOTION_UNSUPPORTED_WARNING`; raises `TemporalDirectionUnsupportedError` on `add_timestamps=True` or `directional_motion_claim=True`.
    - `from_compound_text_image(text, reference, fusion_mode="calibrated_late_fusion")`: raises `SingleVectorInterleavingRejectedError` if `fusion_mode == "single_vector_interleaved"` without explicit override.
- **Calibrated Late Fusion (`O09` Replacement):**
  - `CalibratedFusionConfig` & `calibrated_late_fuse(image_scores, text_scores, config=...)`: supports `"calibrated_score"` (margin-preserving weighted cosine combination) and `"weighted_rrf"`, with `image_weight=0.70`, `text_weight=0.30` defaults and weak-arm gating (`min_text_top_score`, `min_text_score_spread`) so noisy `text_only` arms are gated out rather than degrading `image_only` top-1 hits, while informative text overrides (e.g., `o09_q1` stage vs studio) still resolve.
- **Adapter (`B1`, `O05`, `O06`, `O09`):**
  - `CandidateRetrievalAdapter`: executes `TEXT` (`B1` expansion `<=4` + FTS5 + RRF `k=60`, with automatic `dense_only_no_lexical_metadata` / `dense_only_no_lexical_hits` fallback), `IMAGE_REFERENCE`, `VIDEO_REFERENCE`, and `COMPOUND_TEXT_IMAGE`, plus `query_engine_text_b1(engine=..., ...)` for `SemanticIndexEngine` delegation.

---

## 3. Maintainer-Reviewed Canonical `vip_fvs` Extension Proposal (Non-Binding)

> **Authorization Notice:** The changes below are **PROPOSED ONLY** (`PROPOSED_VIP_FVS_EXTENSIONS` in `integration_candidates.py`). They are **not** implemented in `src/vip_fvs/*` and remain **non-binding until explicit Owner authorization** and `M3` human-labeled real-archive validation.

1. **`vip_fvs.query_modality.QueryEnvelope` & `ReferenceQuery`:**
   - Keep `IMAGE_REFERENCE` and `VIDEO_REFERENCE` at `CapabilityLevel.DECLARED` / `ModalityAvailability.NOT_AVAILABLE` until `M3` real-archive evaluation confirms acceptable false-positive/background-bias rates (`O05` `silhouette_over_bg_margin = -0.011721` must be addressed via `FT1` or calibrated reranking before production exposure).
   - Add an optional `SourcePTSTemporalInterval` (carrying `stream_index`, `timebase_num`, `timebase_den`, `start_pts`, `end_pts_exclusive`, `selected_frame_pts`, `time_domain="SOURCE_PTS"`) alongside `CoarseReferenceInterval` before any canonical promotion of `VIDEO_REFERENCE`, ensuring CFR/VFR/NTSC streams never fall back to `seconds * nominal_fps`.
   - Do **not** add a single-vector `INTERLEAVED_TEXT_IMAGE` `QueryModality`; represent compound queries as structured `(text, reference)` pairs routed through calibrated late fusion.
2. **`vip_fvs.semantic_index.SemanticIndexEngine` & `vip_fvs.retrieval_adapter`:**
   - Add a read-only `query_by_vector(index_root, spec, query_vectors, *, top_k)` method to `SemanticIndexEngine` (backed by `persistent_local_index.search.exact_top_k_indexed`) so pre-encoded `IMAGE_REFERENCE` and `VIDEO_REFERENCE` vectors reuse the existing memory-mapped index and deterministic tie-breaking without duplicating `PersistentLocalSemanticIndexEngine`.
   - Add an optional `LexicalSidecarIndex` hook and `calibrated_late_fuse` option in `vip_fvs.retrieval_adapter` for `B1` (`O02`+`O04`) and compound text+image queries, retaining explicit `AMBIGUOUS_TERM` warning propagation and dense-only fallback when archive metadata is absent.

---

## 4. Verification & Hygiene Summary

- **Worktree Boundary:** Only the three Deliverable 9 files under `<vip-research-worktree>` were created (`integration_candidates.py`, `test_integration_candidates.py`, `13_INTEGRATION_CANDIDATES.md`); `git diff -- src/` is empty, `<vip-eg2-spike-repo>` was not modified, and `ft1_dataset_multimodal_inference` was not touched.
- **Path Hygiene:** Zero user-home prefix literals appear in any Deliverable 9 file (verified programmatically by `test_zero_hardcoded_users_path_literals_in_deliverable_9_files`).
- **Offline Test Execution:** Verified via `PYTHONPATH=src:experiments python3 -m unittest tests/eg2_research/test_integration_candidates.py -v` and full discovery `PYTHONPATH=src:experiments python3 -m unittest discover -s tests/eg2_research -p 'test_*.py' -v` on system `python3`.
