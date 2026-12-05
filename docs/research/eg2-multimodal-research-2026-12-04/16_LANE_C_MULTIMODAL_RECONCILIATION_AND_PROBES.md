# Lane C Multimodal Reconciliation, Fusion Hardening & Bounded Probe Designs

**Date:** 2026-12-05  
**Milestone:** `M-LaneC-Code` (Lane C — Targeted Multimodal Research & Scientific Hardening)  
**Worktree:** `<vip-research-worktree>` (`embeddinggemma2_multimodal_research` @ `57383808f3342af8406c20c04a3b5e942fe1798a`)  
**Execution Status:** **`DESIGN_AND_OFFLINE_CODE_ONLY`** (`real_model_probes_executed = false` | `execution_authorized = false` | `ballet_efficacy_claimed = false`)  
**Primary Anchors:** `12_M2_LANE_B_FEASIBILITY_REPORT.md` (§11 Amendment), `13_INTEGRATION_CANDIDATES.md`, `experiments/eg2_research/integration_candidates.py`, `experiments/eg2_research/mediapipe_boundary.py`, `outputs/eg2_research/lane_b/{lane_b_results.json,inference_receipts.jsonl}`, and read-only `<vip-eg2-spike-repo>` (`spike@78a34995:docs/research/ballet/{results-v1.md,wp4-capability.md}`, `spike@9bcc8c0f:docs/FINAL_EXPERIMENT_REPORT.md`).

> **Scientific & Authority Discipline:** Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) and keeps `NOT_OBSERVED` strictly as an availability/status marker. No new real-model inference, model downloads, training, media acquisition, or network egress was executed; all probe specifications (`P1`, `P2`, `P3`) remain `proposal_only = true` and `execution_authorized = false` pending one consolidated Owner grant.

---

## 1. `O09` Controlled Diagnostic Reconciliation (`lane_b_runner.py` & `eg2_local_inference.py`)

### 1.1 Exact Evidence Audit & Interpretation Correction
Re-inspection of `experiments/eg2_research/lane_b_runner.py` (`744–771`), `experiments/eg2_research/eg2_local_inference.py` (`737–747, 949–966`), `outputs/eg2_research/lane_b/lane_b_results.json` (`449–451, 612–673`), and `outputs/eg2_research/lane_b/inference_receipts.jsonl` (`33–50`) establishes four precise facts:

1. **Interleaved Embeddings Were NOT Identical to `image_only` (`MEASURED`):**
   - On all `6` queries in `O09_interleaved_query`, `cos(interleaved_eg2, image_only)` ranged from **`0.828407`** (`o09_q3`) to **`0.891150`** (`o09_q6`) — strictly `< 1.0`.
   - `cos(interleaved_eg2, text_only)` ranged from **`0.762341`** (`o09_q1`) to **`0.825573`** (`o09_q5`).
   - Thus, single-vector interleaved encoding shifted the embedding substantially away from pure `image_only` in `768-D` space rather than producing an identical vector.
2. **Scope of `delta = 0.0` (`MEASURED`):**
   - In `lane_b_results.json:449–451` (`interleaved_vs_image_only`), `delta_p_at_5 = 0.0`, `delta_mrr = 0.0`, `delta_ndcg_at_10 = 0.0`, and `delta_broad_mrr = 0.0` measured **discrete retrieval metrics** and `6/6` `top1` ranking identity on the small `9`-video synthetic pool (`o09_pool_ids`).
3. **Asymmetric Prompt Settings Across Arms (`MEASURED` code & receipt audit):**
   - `text_only` called `model.encode_query(..., prompt_name="Retrieval-query")` (prepending `"task: search result | query: "`).
   - `image_only` called `model.encode([{"image": ...}])` with no `prompt_name`.
   - `interleaved_eg2` called `model.encode([{"text": f"{c[1]} <|image|>", "image": ...}])` with **`prompt_name=None`** (`lane_b_runner.py:770`, `lane_b_results.json:668–672`).
4. **Processor Formatting & Token Consumption Were `NOT_OBSERVED` (`inference_receipts.jsonl:33–50`):**
   - `eg2_local_inference.py` only invoked `processor_receipt` inside `encode_video` (`lines 865–915`).
   - Every `text_only`, `image_only`, and `interleaved_eg2` row in `inference_receipts.jsonl:33–50` recorded `actual_input_token_count: null`, `input_tensor_shapes: null`, and `processor_retained_frame_count: null`.

### 1.2 Controlled Diagnostic Comparison Matrix (For Probe P1)
Because prompt formatting and token-budget allocation were uninstrumented in Lane B `O09`, distinguishing architectural image dominance from prompt-template / `<|image|>`-placement effects requires a controlled 7-arm diagnostic (`Probe P1`, §5.1):

| Diagnostic Arm | Payload | `prompt_name` | Token/Tensor Instrumentation Required | Hypothesis Isolated |
|---|---|---|---|---|
| `text_only_retrieval_query` | `text` | `"Retrieval-query"` | `input_ids`, `attention_mask`, `text_token_count` | Baseline prompt-prefixed text embedding |
| `text_only_no_prompt` | `text` | `None` | `input_ids`, `attention_mask`, `text_token_count` | Isolates `prompt_name` shift vs `text_only_retrieval_query` |
| `image_only_no_prompt` | `image` | `None` | `input_ids`, `pixel_values`, `image_soft_token_count` | Baseline pure-visual embedding |
| `interleaved_suffix_no_prompt` | `"{text} <|image|>"` | `None` | `input_ids`, `image_soft_token_count`, `text_token_count` | Reproduces Lane B `O09` formatting with token receipts |
| `interleaved_suffix_retrieval_query` | `"{text} <|image|>"` | `"Retrieval-query"` | `input_ids`, `image_soft_token_count`, `text_token_count` | Tests whether missing `"Retrieval-query"` caused weak text conditioning |
| `interleaved_prefix_no_prompt` | `"<|image|> {text}"` | `None` | `input_ids`, `image_soft_token_count`, `text_token_count` | Tests `<|image|>` token position sensitivity |
| `interleaved_empty_text_ablation` | `"<|image|>"` (empty/neutral text) | `None` | `input_ids`, `image_soft_token_count`, `text_token_count` | Quantifies pure text-token conditioning (`cos` vs descriptive vs contradictory text) |

---

## 2. `calibrated_late_fuse` Audit & Reconciliation (`experiments/eg2_research/integration_candidates.py`)

Four concrete defects were reproduced via TDD (`tests/eg2_research/test_lane_c_fusion_and_probes.py`) and fixed in `integration_candidates.py` while preserving backward compatibility across `test_integration_candidates.py` and `test_lane_ab_challenger.py`:

| Defect Class | Observed Defect in Prior Code | Implemented Fix & Contract | Provenance & Regression Guard |
|---|---|---|---|
| **1. Uncalibrated Heuristic Weights** | `CalibratedFusionConfig` (`image_weight=0.70`, `text_weight=0.30`) and docstrings labeled the fusion `"calibrated"` with zero empirical fit (`lane_b_results.json` never ran it; image `0.89–0.96` vs text `0.62–0.70` scales are unaligned). | Added `is_empirically_calibrated: bool = False` and `calibration_status: str = "UNVALIDATED_HEURISTIC_DEFAULT"` on `CalibratedFusionConfig`, `CalibratedFusionHit`, and `CandidateRetrievalAdapter` provenance; rejects `is_empirically_calibrated=True` unless `calibration_status` is explicitly non-default. | `test_uncalibrated_heuristic_defaults_explicitly_marked` |
| **2. Weak-Text Gating Non-Protection** | Default `min_text_top_score=-1.0`, `min_text_score_spread=0.0` could never trigger on finite cosines (`spread >= 0.0`), leaving even completely constant text arms (`spread == 0.0`) active. | Added `gate_constant_text: bool = True` gating degenerate flat text arms (`len(txt_vals) > 1 and spread_txt <= 0.0`, reason `"CONSTANT_TEXT_SPREAD"`), and exposed `gating_active` + `text_gating_reason` (`"DEFAULT_THRESHOLDS_NO_MAGNITUDE_GATE"` when `(-1.0, 0.0)` defaults do not gate). | `test_constant_text_arm_gated_out_and_default_threshold_non_protection_exposed` |
| **3. Negative-Score & Inactive-Arm Missing-Candidate Bug** | `w_img * image_scores.get(cid, 0.0) + w_txt * text_scores.get(cid, 0.0)` fabricated `0.0` for absent candidates (outranking negative observed scores!), and gated/zero-weight arms still injected orphan candidates into `all_cids`. | Restricted `all_cids` strictly to active arms (`eff_w > 0.0`, non-empty, not gated out; returning `[]` if none active); normalized single-active-arm weights to `1.0` without `0.0` fabrication; added `missing_candidate_policy` (`"arm_min_penalty"` using `min(math.nextafter(base, -math.inf), base - max(1e-6, abs(base) * 1e-6))` with `base = min(0.0, min_arm_val)`, `"require_intersection"`, `"zero_legacy"`); unified `"calibrated_score"` (`"linear_weighted"` alias) and `"weighted_rrf"` intersection parity. | `test_negative_scores_and_gated_or_zero_weight_arms_never_fabricate_zero`, `test_require_intersection_and_linear_weighted_vs_rrf_parity` |
| **4. Compensatory vs. Conjunctive Semantics** | Weighted linear blending allows a high image score (`0.98`) to compensate for a failing text score (`0.20`), without verifying simultaneous constraint satisfaction (`pose MATCH AND scene MATCH`). | Added `fusion_semantics` (`"compensatory_weighted_ranking"` default vs `"conjunctive_threshold_gated"`), `conjunctive_min_image_score`, `conjunctive_min_text_score`, `conjunctive_filter_mode` (`"exclude"` vs `"demote"`), and `conjunctive_satisfied` provenance per hit (requiring both active arms present and above threshold). | `test_conjunctive_threshold_gated_distinguishes_compensatory_ranking` |

---

## 3. `O05` Matched-Query & `O06` Source-Family Reconciliation

### 3.1 `O05` Background-vs-Pose Margin Reconciliation (`lane_b_runner.py:600–619`, `lane_b_fixtures.py:244–290, 758–765`)
- **Cross-Query Subtraction Confounder:** `silhouette_over_bg_margin = -0.011721` subtracted `cos(img_arabesque_stage, vid_arabesque_studio_cfr)` (`0.897066`) minus `cos(img_arabesque_studio, vid_attitude_studio_cfr)` (`0.908787`) — comparing cosines from **two different query images**.
- **Matched-Query Evidence:**
  - Fixing query `img_arabesque_stage`, `O05` achieved `P@1 = 1.0`, meaning `vid_arabesque_studio_cfr` (`0.897066`, same pose / different studio background) beat `vid_retire_stage_cfr` (different pose / same dark stage background).
  - Fixing query `img_arabesque_studio`, `vid_arabesque_stage_vfr` was absent from `O05`'s 8-video `pool_video_ids`, so that matched-query same-pose/different-background contrast is **`NOT_OBSERVED`** in `lane_b_results.json`.
- **Additional Fixture Confounders:** `lane_b_fixtures.py` rendered each pose in a distinct RGB hue (`(232,178,42)` arabesque, `(236,108,66)` attitude, `(56,134,232)` retire, `(38,188,178)` plie, `(182,104,236)` ensemble) and paired `studio` (`cfr_30_mp4`) against `stage` (`vfr_mkv` / `ntsc_30000_mp4`). **Probe P2** (§5.2) isolates matched-query 2×2 cells with color-neutralized and container-matched controls.

### 3.2 `O06` Source-Family Independence Audit (`lane_b_runner.py:150–165, 626–634`, `inference_receipts.jsonl:12–13, 28–29`)
- **Same-Source Phase-Variant Leakage (`2/6` queries):** `q_vid_retire_phase1` (querying `vid_retire_stage_cfr`, `source_revision_sha256 = d0cf952ef008654c551dc25293e3dbab479002c20475eeb108c3386776cbd7b8`) and `q_vid_plie_phase1` (querying `vid_plie_studio_cfr`, `source_revision_sha256 = 6c8cb872cb7448960704af998310d1e7f97283a5c9db350f24685caf28f5faf5`) shared identical `source_revision_sha256` and identical static-pose pixels with their targets, differing only by phase-1 PTS index (`[2, 5, ..., 47]` vs `[1, 4, ..., 46]`).
- **True Cross-Source `P@1`:** The remaining `4` cross-source queries (`q_vid_arabesque_vfr`, `q_vid_attitude_ntsc`, `q_vid_rtl`, `q_vid_fall`) produced `2/4 = 50%` cross-source `P@1` (`MRR` inflated by the `2/6` same-source hits).
- **Root Cause & Code Fix:** `_build_eval_bundle` generated synthetic per-`asset_id` `source_id`/`group_id` strings without checking `source_revision_sha256`. `integration_candidates.py` now provides optional 6-axis fields on `CandidateRecord` plus `exclude_same_source_candidates` and `assert_reference_query_source_disjoint` (checking `ReferenceQuery`, `CandidateRecord`, and full `gate0.split.relation_components` over `DatasetBundle.samples`), failing closed with `SAME_SOURCE_VARIANT_DETECTED`.

---

## 4. Evidence-Based MediaPipe ROI & Temporal Geometry Comparison

Synthesizing `experiments/eg2_research/mediapipe_boundary.py`, `00_*`, `01_*`, `12_*`, and read-only `<vip-eg2-spike-repo>` (`spike@78a34995:docs/research/ballet/{results-v1.md,wp4-capability.md}` and `spike@9bcc8c0f:docs/FINAL_EXPERIMENT_REPORT.md`):

### 4.1 ROI Geometry Comparison (`CropTransform` & `PoseObservation`)

| ROI Representation | Evidence Basis | Verified Strengths | Verified Failure Modes & Required Guardrails |
|---|---|---|---|
| **Full-Frame** | Primary `EG2` 130-video pilot (`710` `CONTEXT` segments) & Lane B `O05`/`O06`/`O10` | Preserves floor-contact, barre, partner, and corps-de-ballet context (`tendu` vs `dégagé`, `solo` vs `ensemble`). | Subject to background/lighting bias (`O05` studio vs stage; `H02`/`H03` visual mismatch in 130-video pilot). |
| **Pose-Guided Padded ROI (`CropTransform`)** | `mediapipe_boundary.py` (`CropTransform`, `padding_ratio >= 0.0`) + spike `Pose Landmarker Lite v1` (`60/60` studio vs `0/60` dark stage) | Reversible normalized `[0.0, 1.0]` bounds bound to `full_frame_sample_id`, `source_width`/`source_height`, and `source_frame_pts` (`SOURCE_PTS`); isolates dancer silhouette from studio/stage backdrop. | **Dark-stage failure (`0/60`):** `PoseObservation` strictly blocks absence claims (`absence_claim_permitted=False`) and single-frame identity (`performer_identity_established=False`). Unordered multi-person indices swap across frames. **MR01 Factor C was `BLOCKED`** because no blinded ROI rectangles were frozen prior to scoring; Probe P2 mandates pre-frozen blinded `CropTransform` boxes on identical `SOURCE_PTS`. |
| **Group / Ensemble ROI** | `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` (`barre_practice`, `two_figure_ensemble`) | Captures multi-dancer spatial spacing and barre context lost in single-person tight crops. | Tight single-dancer MediaPipe crops amputate partner/barre cues; full-frame evidence must remain paired alongside any ROI crop. |

### 4.2 Temporal Geometry & Multi-Scale Representation Comparison

| Dimension | Measured Anchor (`spike@78a34995` / `spike@9bcc8c0f` / Lane B) | Observed Quantitative Behavior | Engineering & Evaluation Implication |
|---|---|---|---|
| **EG2 Multi-Scale Window Profiles** | `CONTEXT` (`10s / 32f / 140t`), `ACTION` (`5s / 40f / 140t`), `FINE` (`1s / 32f / 140t`) | 130-video pilot (`1.80 h`): `1,064` embeddings (`710 CONTEXT`, `60 ACTION`, `294 FINE`); `400 h` projection = `~1.872M` windows (`~5.36 GiB` FP32). | Each `(dtype, vision_tokens_per_frame)` requires an isolated `SpaceBinding`; `max()` pooling across 10× `FINE` children per `CONTEXT` parent inflates extreme values and must not replace per-profile dedup (`O10`). |
| **EG2 Soft-Token & Frame Budgets** | Lane B `O10`/`O12` (`8f`/`16f`/`32f` @ `140t`; `16f` @ `280t`) + MR01 WP2 (`24` parents, `216` embeddings) | Lane B `140t`: `986` (`8f`), `1,970` (`16f`), `3,938` (`32f`) actual `input_ids` with `100%` frame retention (`do_sample_frames=False`). `280t` (`16f`) used `4,130` tokens (`4,258` vs `1,954` in MR01 WP2), `~2.39x` latency, `7.06 GiB` MPS driver. MR01 Factor B (`280` vs `140`) shifted mean cosine `-0.017802`, `0.76` top-10 overlap, `2.27` mean rank shift (max `13`). | **Do not adopt `280t` or `32f` blindly:** MR01 WP2 was unjudged, and Lane B `280t` accuracy was unjudged. Default `EG2InferenceProfile` stays `BF16` + `140t`. |
| **Frame Order & Directional Motion** | Lane B `O10` (`16f`, `140t`) vs MediaPipe Universal Embedder `440M` (`4f`) | EG2 `cos(fwd, rev) = 0.9983–0.9992` (`dist = 7.70e-4..2.42e-3 > 3.71e-5` noise floor), yet directional T2V accuracy was **`3/6` (50% chance)** with `vid_static_control` beating `rise` by `+0.0337`. MediaPipe `440M` has **no native video API** (image-sequence only) and gave `cos(fwd, rev) = 0.996997` (`0.960755` replacement; MP02 `max` `5/5`, `mean` `3/5`; MP05 `5/5`). | Neither zero-shot EG2 (`add_timestamps=False`) nor MediaPipe Universal Embedder supports directional-motion claims (`TemporalDirectionUnsupportedError`). |
| **`SOURCE_PTS` Timebase & `add_timestamps=True`** | Lane B `O06` (`cfr_30_mp4`, `vfr_mkv` `1/1000`, `ntsc_30000_mp4` `1001/30000`) & `O12` probe | `SOURCE_PTS` decoded cleanly across CFR/VFR/NTSC without drift (`add_timestamps=False`). `add_timestamps=True` failed closed (`ValueError: no fps` in `transformers 5.24.1`), and scalar `fps` violates VFR streams. | `add_timestamps=False` remains enforced across `EG2InferenceProfile`, `validate_video_processor_options`, `CandidateMultimodalQuery`, and `ProbeBudgetSpec`. |

---

## 5. Decision-Ready Bounded Real-Model Probe Designs (Proposal Only — Zero Execution)

All three probes are strictly offline (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `LOCAL_MPS`, `bfloat16`, `add_timestamps=False`, `do_sample_frames=False`, `training_allowed=False`, `network_egress_allowed=False`) and encoded as fail-closed builders in `experiments/eg2_research/integration_candidates.py` (`execution_authorized=False`, `proposal_only=True`).

### 5.1 Probe P1 — `O09` Prompt Routing, Processor Tokenization & Text-Ablated Conditioning (`build_o09_diagnostic_probe_spec`)
- **Inputs & Conditions:** `<= 36` encoded inputs across the 7 diagnostic arms in §1.2 (`text_only` with/without `"Retrieval-query"`, `image_only`, `"{text} <|image|>"` with/without `"Retrieval-query"`, `"<|image|> {text}"`, and empty/neutral text ablation `"<|image|>"`), paired with descriptive vs contradictory text controls (`"bright studio"` vs `"dark stage"`).
- **Resource Ceilings:** `max_encoded_inputs <= 36`, `max_mps_seconds <= 120.0`, `LOCAL_MPS` `BF16`, zero weight mutation (`model.safetensors` pre/post SHA-256 receipt required).
- **Exact Metrics:** `processor_input_ids_shape`, `actual_input_token_count`, `image_soft_token_count`, `text_token_count`, `cos(interleaved, image_only)`, `cos(interleaved, text_only)`, `cos(interleaved, empty_text_ablation)`, and `delta_cos(descriptive - contradictory)`.
- **Stop Conditions:** Halt if `encoded_inputs > 36`, `mps_seconds > 120.0`, or any network/weight-mutation anomaly occurs. Reject single-vector interleaving permanently if `cos(interleaved, empty_text_ablation)` stays near `1.0` or contradictory text shift remains negligible even under `"Retrieval-query"` and prefix placement.
- **Owner Grant Prerequisite:** Consolidated bounded real-model probe execution grant.

### 5.2 Probe P2 — `O05` Matched-Query 2×2 Pose-vs-Background & Blinded `CropTransform` ROI (`build_o05_matched_query_roi_probe_spec`)
- **Inputs & Conditions:** `<= 32` encoded inputs across (a) fixed-query 2×2 cells varying pose vs background while neutralizing RGB silhouette color (grayscale/luminance-matched controls) and container/timebase (`cfr_30_mp4` vs `vfr_mkv`), and (b) pre-frozen blinded `CropTransform` padded ROI (`padding_ratio=0.15`) vs full-frame on identical `SOURCE_PTS` (unblocking MR01 Factor C).
- **Resource Ceilings:** `max_encoded_inputs <= 32`, `max_mps_seconds <= 120.0`, `LOCAL_MPS` `BF16` (`140` soft tokens).
- **Exact Metrics:** Matched-query `(same_pose, diff_bg) - (diff_pose, same_bg)` margin per fixed query, color-neutralized margin, CFR-vs-VFR container delta, and blinded ROI vs full-frame paired cosine shift & rank overlap.
- **Stop Conditions:** Halt if `encoded_inputs > 32`, `mps_seconds > 120.0`, any `CropTransform` is unblinded or lacks pre-freeze digest before scoring, or any `NO_DETECTION` result is treated as performer absence.
- **Owner Grant Prerequisite:** Consolidated bounded real-model probe execution grant + pre-frozen blinded `CropTransform` manifest (and rights-cleared adult stills/clips if extending beyond synthetic controls).

### 5.3 Probe P3 — `O06` Source-Disjoint Video Retrieval & Multi-Scale Temporal Geometry (`build_o06_source_disjoint_probe_spec`)
- **Prerequisite Status:** **`BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT`** (`human_labeled_pilot_available=False` by default). Must **not** run on synthetic `O06` phase variants or unjudged MR01 clips.
- **Inputs & Conditions:** `<= 32` encoded inputs across `CONTEXT` (`10s/32f/140t`), `ACTION` (`5s/40f/140t`), and `FINE` (`1s/32f/140t`) on rights-cleared adult pilot clips with `O22` human judgments, enforcing strict 6-axis source-family exclusion via `assert_reference_query_source_disjoint` and per-profile parent deduplication (prohibiting raw `max()` pooling across `FINE` children).
- **Resource Ceilings:** `max_encoded_inputs <= 32`, `max_mps_seconds <= 180.0`, `LOCAL_MPS` `BF16` (`140` soft tokens).
- **Exact Metrics:** Source-disjoint `P@1(strict)`, `P@5(strict)`, `MRR`, `nDCG@10`, per-profile parent-dedup overlap, and cluster-bootstrap CI over observed independent `n_groups`.
- **Stop Conditions:** Halt immediately if cleared `O22` human-labeled pilot clips are absent, if `assert_reference_query_source_disjoint` raises `SAME_SOURCE_VARIANT_DETECTED`, if `encoded_inputs > 32` / `mps_seconds > 180.0`, or if raw `max()` pooling is attempted across `FINE` sub-windows.
- **Owner Grant Prerequisite:** Cleared adult pilot dataset (`O22` human judgments) + consolidated bounded real-model probe execution grant.
