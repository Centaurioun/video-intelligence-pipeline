# M2 Lane B Bounded Local EG2 MPS Feasibility Report (Deliverables 6 & 7)

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research`  
**Base Commit:** `ca5f16d5f7908b162079cadce32299a8051d039c`  
**Execution Status:** `LANE_B_COMPLETE`  
**Scope & Claim Framing:** `feasibility_only = true` | `synthetic_only = true` | `human_gold_accepted = false` | **`ballet_efficacy_claimed = false`**  
**Read-Only Baseline Model:** `google/embeddinggemma-2` at `<vip-eg2-spike-repo>/models/embeddinggemma-2` (`revision = f9972ac22e696a105c482202646979e33e4b5a1e`, `license = apache-2.0`)  
**Artifact Directory (Gitignored):** `<vip-research-worktree>/outputs/eg2_research/lane_b/`

> **Evidence & Scope Discipline:** All measurements below are `MEASURED` from a single strictly offline, read-only, non-training `LOCAL_MPS` execution (`seed = 20261204`) over `22` deterministic synthetic PNG and CFR/VFR MP4/MOV fixtures. Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`); `NOT_OBSERVED` is an availability/status condition, never an evidence class. All retrieval metrics carry `power_status = "UNDERPOWERED_EXPLORATORY"` (`n_groups = 4–7 < 10`) and `accepted_efficacy_claim = false`. Negative and inconclusive results are preserved in full.

---

## 1. Executive Summary

1. **Pre-Run & Post-Run Safety / Baseline Integrity (`PASS`):** Strict offline flags (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`) and `LOCAL_MPS` were verified. All 8 pinned snapshot files matched pre-run, and post-run `model.safetensors` SHA-256 remained bit-exact unchanged (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`, `baseline_unchanged = true`). Zero optimizer steps, zero checkpoints, zero Colab CU, and zero network egress occurred.
2. **Resource Ceilings (`PASS`, Well Within Caps):** Created `22 / 24` synthetic assets, reserved `99 / 200` encoded input slots (`98` completed rows in `inference_receipts.jsonl` + `1` reserved slot for the fail-closed `add_timestamps=True` error probe), consumed `72.635506 s / 1800.0 s` cumulative MPS time, and wrote `222,827` bytes (`~0.21 MiB / 2 GiB`).
3. **Repeatability & Precision Stability (`PASS`):** `BF16` repeatability yielded `bitwise_equal = true` (`0.0` coordinate delta; `2.22e-16` image cosine rounding / `0.0` video cosine delta, within `<= 1e-4`). `BF16` vs. `FP32` cross-precision cosine delta was `3.71e-5` (`within_tolerance_5e3 = true`), though `FP32` spiked process RSS to `5.43 GiB` and `5.98x` image latency.
4. **Core Feasibility & Negative Findings:**
   - **`O05` Image-to-Video (`MRR = 1.0`, `P@1 = 1.0`):** Cross-modal image-to-video retrieval succeeded on the small synthetic pool, **but exposed a negative visual-vs-background margin (`-0.011721`)**: same-background / different-pose similarity (`0.908787`) exceeded same-pose / different-background similarity (`0.897066`).
   - **`O06` Video-to-Video (`MRR = 0.8333`, `P@1 = 0.6667`):** Reused cached candidate vectors cleanly across CFR, VFR, NTSC (`30000` timebase), and phase-shifted queries, with rank-1 drops (`2/6` misses) under cross-background / motion-reversal shifts.
   - **`O09` Interleaved Text+Image (`CONVERGED TO IMAGE-ONLY FAILURE`):** Single-vector interleaved `"{text} <|image|>"` (`prompt_name=None`) produced **`0.0` delta vs. `image_only` across every strict and broad metric** (`6/6` identical top-1) and failed the background-override test (`o09_q1`), where `rrf_text_image` succeeded (`top1 = vid_arabesque_stage_vfr`) while unweighted `rrf_text_image` hurt two other queries due to weak `text_only` (`MRR = 0.4196`).
   - **`O10`/`O12` Temporal Order, Sampling & Budget (`NEGATIVE DIRECTIONAL DISCRIMINATION` + `add_timestamps` ERROR):** Reversing/shuffling 16 frames shifted cosine distance by `7.70e-4` to `2.42e-3` (above the `<= 3.71e-5` noise floor), yet forward-vs-reversed cosine stayed `0.9983–0.9992` and directional text-to-video accuracy was **`3/6` (50% chance)** with static control beating `"figure rising upward..."` by `+0.0337`. Processor retained `100%` of `8`/`16`/`32` frames (`986`/`1,970`/`3,938` tokens @ `140` budget; `4,130` tokens @ `280` budget with `~2.39x` latency and `7.06 GiB` MPS driver memory). `add_timestamps=True` failed closed (`ValueError: no fps in video metadata`).
   - **`O02`/`O04` Terminology Expansion + FTS5 + RRF (`B0 -> B1`):** `B0` bare FR/TR queries scored `P@1 = 0.0` (`MRR = 0.2107`); `B1` reached `P@1 = 0.75` (`MRR = 0.875`, `+0.6643` delta) using `<= 3` variants + FTS5 over synthetic oracle metadata (caveat: real-archive lexical lift depends on metadata presence).

---

## 2. Pre-Execution Compatibility, Integrity & Space Bindings

### 2.1 Preflight & Post-Run Baseline Integrity (`preflight_receipt.json`)

| Check Item | Verified Value | Status |
|---|---|---|
| **Offline Environment** | `HF_HUB_OFFLINE="1"`, `TRANSFORMERS_OFFLINE="1"` | `PASS` |
| **Compute & Media Tools** | `mps_available = true`, `ffmpeg_present = true`, `ffprobe_present = true` | `PASS` |
| **Runtime Stack** | Python `3.14.9`, PyTorch `2.15.0`, Transformers `5.24.1`, SentenceTransformers `6.3.0`, NumPy `2.5.5`, Pillow `13.0.0`, OpenCV `5.1.0`, `vip_embed_spike = imported_readonly` | `PASS` |
| **Pre-Run `model.safetensors` SHA-256** | `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` (plus all 7 config/tokenizer/processor digests matched) | `PASS` |
| **Post-Run `model.safetensors` SHA-256** | `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` (`baseline_unchanged = true`) | `PASS` |

### 2.2 Compatibility Probe (`compatibility_probe`, 5 Inputs)

All five required modality paths executed cleanly on `LOCAL_MPS` (`bfloat16`) with finite, unit-normalized `768-D` embeddings (`pre_norm_l2` in `[0.9966, 0.9998]`):

| Probe Asset | Modality | Space ID Prefix | Frames / Soft Budget | Actual Input Tokens | Wall-Clock (s) |
|---|---|---|---|---|---|
| `compat_txt_arabesque` | `text` (`Retrieval-query`) | `2e6e1be1eda3` (`B0`) | `—` | `—` | `0.182302` |
| `compat_img_arabesque` | `image` | `2e6e1be1eda3` (`B0`) | `—` | `—` | `0.322820` |
| `compat_vid_140` | `video` (`bfloat16`, `140`) | `2e6e1be1eda3` (`B0`) | `8 / 140` | `986` (`[1, 986]`) | `1.213217` |
| `compat_vid_280` | `video` (`bfloat16`, `280`) | `51242b8dcb46` (`B0_280`) | `8 / 280` | `2,066` (`[1, 2066]`) | `1.469081` |
| `compat_interleaved` | `interleaved_text_image` | `2e6e1be1eda3` (`B0`) | `—` | `—` | `0.158044` |

Full `SpaceBinding` digests recorded in `lane_b_results.json`:
- `bf16_140` (`B0`): `2e6e1be1eda3bc4e0a7b86fb2b89fd35635f830f6e0a2f82b33c2b317304ba76`
- `bf16_280` (`B0_280`): `51242b8dcb46fa113ee09fe31821704de06f26387cdf22a0c0a4f53fd8d7a702`
- `fp32_140` (`B0_fp32`): `daeb85ef81569daf0929a9d15bb428754585d4ced5646cbe7803f54c6bddaa2a`

---

## 3. Complete Resource Consumption Ledger

Verified across `resource_ledger.json` and all `98` completed inference records in `inference_receipts.jsonl`:

| Resource Metric | Ceiling | Measured | Notes |
|---|---|---|---|
| **Synthetic Assets Created** | `<= 24` | `22` | `8` PNG images + `14` CFR/VFR videos (`fixture_manifest_digest = a8b11c548715711e3215e1ea49ebd88f3076172ad7f304c4e7b475deaa41c8bc`) |
| **Encoded Inputs Used (Ledger)** | `<= 200` | `99` | `98` completed inferences in `inference_receipts.jsonl` + `1` pre-reserved slot for `o12_add_timestamps_true` (failed closed inside processor) |
| **Cumulative MPS Time** | `<= 1800.0 s` | `72.635506 s` | Includes BF16 + FP32 model loads; sum of per-call inference `wall_clock_seconds` = `69.272690 s` |
| **Artifact Footprint on Disk** | `<= 2 GiB` | `222,827` bytes (`0.21 MiB`) | `26` files total (`lane_b_results.json` recorded `222,543` bytes before the final `resource_ledger.json` flush) |
| **Peak Process RSS** | `—` | `5,834,342,400` bytes (`5.43 GiB`) | Occurred during `repeatability_fp32_control`; BF16 peak RSS was `1,805,271,040` bytes (`1.68 GiB`) |
| **Peak MPS Allocated / Driver** | `—` | `2.77 GiB` / `7.06 GiB` | `mps_allocated_bytes` = `1,494,520,320` (`1.39 GiB`) in BF16, `2,978,148,352` (`2.77 GiB`) in FP32; `mps_driver_bytes` peaked at `7,584,595,968` (`7.06 GiB`) after 280-token 16-frame inference |
| **Training / Cloud / Network** | `0 / 0 / 0.0 / false` | `0` steps, `0` checkpoints, `0.0` CU, `false` | Strictly read-only local inference |

### Per-Experiment Input, Timing & Memory Breakdown

| Experiment / Stage | Ledger Reserved | Receipt Rows | Inference Wall-Clock (s) | Max MPS Alloc (bytes) | Max MPS Driver (bytes) | Max Process RSS (bytes) |
|---|---|---|---|---|---|---|
| `compatibility_probe` | `5` | `5` | `3.345464` | `1,494,520,320` | `4,003,430,400` | `1,398,308,864` |
| `repeatability_control` (`BF16`) | `4` | `4` | `2.601133` | `1,494,520,320` | `4,127,670,272` | `1,398,308,864` |
| `O05_image_to_video` | `16` | `16` | `10.450687` | `1,494,520,320` | `4,110,893,056` | `1,398,308,864` |
| `O06_video_to_video` | `6` | `6` | `6.862620` | `1,494,520,320` | `4,110,893,056` | `1,398,308,864` |
| `O09_interleaved_query` | `19` | `19` | `3.248909` | `1,494,520,320` | `4,117,839,872` | `1,398,308,864` |
| `O10_O12_temporal_and_budget` | `36` | `35` | `41.621162` | `1,494,520,320` | `7,582,400,512` | `1,805,271,040` |
| `O02_O04_terminology_hybrid` | `12` | `12` | `0.235903` | `1,494,520,320` | `7,584,595,968` | `1,805,271,040` |
| `repeatability_fp32_control` | `1` | `1` | `0.906812` | `2,978,148,352` | `4,194,074,624` | `5,834,342,400` |
| **Total** | **`99`** | **`98`** | **`69.272690`** | **`2,978,148,352`** | **`7,584,595,968`** | **`5,834,342,400`** |

*(Remaining `3.362816 s` in `cumulative_mps_seconds = 72.635506 s` reflects model loading into MPS.)*

---

## 4. Repeatability & Numerical Precision Control (`repeatability_control`)

| Control Comparison | Bitwise Equal | Max Coord Delta | Max L2 Distance | Max Cosine Distance | Predeclared Gate | Verdict |
|---|---|---|---|---|---|---|
| **BF16 Image Repeat** (`img_arabesque_studio` rep1 vs rep2) | `true` | `0.0` | `0.0` | `2.220446049250313e-16` | `<= 1e-4` | **PASS** |
| **BF16 Video Repeat** (`vid_arabesque_studio_cfr`, 16f, 140t, rep1 vs rep2) | `true` | `0.0` | `0.0` | `0.0` | `<= 1e-4` | **PASS** |
| **BF16 vs. FP32 Image** (`img_arabesque_studio`, end-of-run FP32 reload) | `false` | `0.0012485981` | `0.0086123699` | `3.708645324007609e-05` | `<= 5e-3` | **PASS** |

- **Interpretation:** BF16 MPS inference on fixed inputs is deterministic down to `float32` bit equality (`2.22e-16` cosine distance is `float64` dot-product rounding). Even across `BF16` vs. `FP32`, cosine drift is `3.71e-5`, establishing a tight noise floor for interpreting `O10`/`O12` temporal perturbations. However, `FP32` doubled MPS tensor memory (`1.39 -> 2.77 GiB`), nearly quadrupled RSS (`1.30 -> 5.43 GiB`), and slowed single-image encoding `5.98x` (`0.1515 s -> 0.9068 s`), confirming `BF16` as the viable local MPS precision.

---

## 5. `O05` Image-to-Video Retrieval (`O05_image_to_video`)

- **Setup:** `8` cached candidate video embeddings (`16` frames, `140` tokens, `BF16`) queried by `6` synthetic ballet-pose images (`8` total images encoded including non-pose controls `img_diagonal_green` and `img_ring_red`; `16` inputs total).
- **Aggregate Metrics (`evaluated_query_count = 6`, `n_groups = 5`, `power_status = "UNDERPOWERED_EXPLORATORY"`, `report_digest = 784afd53d3a0af80db8324e661ff734d87ee483dd0d54863e25889cd3d4f4927`):**

| Mode | P@1 | P@5 (`bootstrap 95% CI`) | P@10 | MRR | nDCG@10 | Recall |
|---|---|---|---|---|---|---|
| **Strict** | `1.0000` | `0.2000` (`[0.20, 0.20]`) | `0.1000` | `1.0000` | `1.0000` | `1.0000` |
| **Broad-Inclusive** | `1.0000` | `0.2000` (`[0.20, 0.20]`) | `0.1833` | `1.0000` | `0.9671` | `1.0000` |

*(Note: With 1 strict positive per query in an 8-item pool, the theoretical ceiling for `P@5` is `1/5 = 0.20` and for `P@10` is `1/8` padded / `0.10` over 10-slot denominator.)*

- **PRESERVED NEGATIVE FINDING — Background Bias Outweighs Pose Silhouette (`visual_vs_background_margins`):**
  - `img_arabesque_studio` vs `vid_arabesque_studio_cfr` *(same pose, same studio background)*: **`0.963358`**
  - `img_arabesque_studio` vs `vid_attitude_studio_cfr` *(**different pose**, same studio background)*: **`0.908787`**
  - `img_arabesque_stage` vs `vid_arabesque_studio_cfr` *(same pose, **different dark stage vs. bright studio background**)*: **`0.897066`**
  - **`silhouette_over_bg_margin = -0.011721` (NEGATIVE)**
  - **Assessment:** Zero-shot EG2 retrieves same-background pose matches cleanly (`P@1 = 1.0`), but lighting/background similarity (`studio` vs. `stage`) outweighs geometric pose silhouette (`-0.0117`) when querying across settings.

---

## 6. `O06` Video-to-Video Retrieval (`O06_video_to_video`)

- **Setup:** Reused the `8` cached `O05` candidate video embeddings (`reused_cached_candidate_videos = 8`) and encoded `6` held-out video queries (`6` inputs) spanning VFR (`vid_arabesque_stage_vfr`), NTSC fractional timebase (`30000` den, `vid_attitude_stage_vfr`), phase-1 temporal grid shifts (`vid_retire_stage_cfr`, `vid_plie_studio_cfr`), and reversed-motion clips (`vid_motion_right_to_left`, `vid_motion_fall`).
- **Aggregate Metrics (`evaluated_query_count = 6`, `n_groups = 7`, `power_status = "UNDERPOWERED_EXPLORATORY"`, `report_digest = ff26b7650b24c546f45dea6fe667cf9008a253ccfcb3c5114ee89b0fc403a497`):**

| Mode | P@1 | P@5 (`bootstrap 95% CI`) | P@10 | MRR | nDCG@10 | Recall |
|---|---|---|---|---|---|---|
| **Strict** | `0.6667` (`4/6`) | `0.2000` (`[0.20, 0.20]`) | `0.1000` | `0.8333` | `0.8770` | `1.0000` |
| **Broad-Inclusive** | `0.6667` (`4/6`) | `0.2667` (`[0.2095, 0.3336]`) | `0.2000` | `0.8333` | `0.8540` | `1.0000` |

- **Assessment:** Cross-container/PTS decoding (`SOURCE_PTS` across CFR, VFR `1/1000`, and NTSC `1/30000`) executed without drift or timestamp errors, and `4/6` held-out queries hit rank 1. However, `P@1` dropped from `1.0` (`O05`) to `0.6667` (`MRR = 0.8333`) when crossing background/timebase/motion-direction boundaries (`2/6` queries missed rank 1).

---

## 7. `O09` Interleaved Text+Image Query vs. Independent & RRF Arms (`O09_interleaved_query`)

- **Setup:** Added `vid_arabesque_stage_vfr` to the pool (`9` total candidates) so studio-vs-stage compound constraints are disambiguated (`1` video + `6` text + `6` image + `6` interleaved = `19` inputs). Each of `6` compound queries paired a text constraint with a pose image (e.g., `o09_q1`: `"dark stage background"` + `img_arabesque_studio`, exact target `vid_arabesque_stage_vfr`). `text_only` used `prompt_name = "Retrieval-query"`; `image_only` and `interleaved_eg2` (`"{text} <|image|>"`) used `prompt_name = None`.

### 7.1 Four-Arm Retrieval Comparison (`n_groups = 6`, `UNDERPOWERED_EXPLORATORY`)

| Arm | Strict P@1 | Strict P@5 | Strict MRR | Strict nDCG@10 | Broad P@1 | Broad MRR | Broad nDCG@10 |
|---|---|---|---|---|---|---|---|
| `text_only` | `0.1667` | `0.1333` | `0.4196` | `0.5569` | `0.1667` | `0.4821` | `0.5642` |
| `rrf_text_image` (`k=60`) | `0.5000` | `0.2000` | `0.6722` | `0.7530` | `0.6667` | `0.8056` | `0.7666` |
| `image_only` | `0.6667` | `0.2000` | `0.7917` | `0.8436` | `1.0000` | `1.0000` | `0.8727` |
| `interleaved_eg2` | **`0.6667`** | **`0.2000`** | **`0.7917`** | **`0.8436`** | **`1.0000`** | **`1.0000`** | **`0.8727`** |

- **Paired Deltas (`interleaved_eg2` vs. baselines, `accepted_efficacy_claim = false`):**
  - vs. `image_only`: `delta_mrr = 0.0`, `delta_p_at_5 = 0.0`, `delta_ndcg_at_10 = 0.0`, `delta_broad_mrr = 0.0` (**`INCONCLUSIVE_ZERO_DELTA`**).
  - vs. `rrf_text_image`: `delta_mrr = +0.1194`, `delta_ndcg_at_10 = +0.0906`, `delta_p_at_5 = 0.0`.
  - vs. `text_only`: `delta_mrr = +0.3720`, `delta_ndcg_at_10 = +0.2867`, `delta_p_at_5 = +0.0667`.

### 7.2 PRESERVED NEGATIVE FINDING — Interleaved Query Collapses to Image Modality (`modality_dominance`)

| Query ID | Text Constraint + Image Query | `cos(inter, img)` | `cos(inter, txt)` | `top1_text` | `top1_image` | `top1_interleaved` | `top1_rrf` |
|---|---|---|---|---|---|---|---|
| `o09_q1` | `"dark stage background"` + `img_arabesque_studio` *(target: `vid_arabesque_stage_vfr`)* | `0.844989` | `0.762341` | `vid_ensemble_stage_cfr` | `vid_arabesque_studio_cfr` | **`vid_arabesque_studio_cfr`** *(MISS)* | **`vid_arabesque_stage_vfr`** *(HIT)* |
| `o09_q2` | `"bright studio background"` + `img_arabesque_stage` *(target: `vid_arabesque_studio_cfr`)* | `0.848978` | `0.796168` | `vid_ensemble_stage_cfr` | `vid_arabesque_stage_vfr` | **`vid_arabesque_stage_vfr`** *(MISS)* | `vid_arabesque_stage_vfr` *(MISS)* |
| `o09_q3` | `"bright studio floor"` + `img_attitude_studio` | `0.828407` | `0.821709` | `vid_motion_left_to_right` | `vid_attitude_studio_cfr` | `vid_attitude_studio_cfr` | `vid_attitude_studio_cfr` |
| `o09_q4` | `"dark stage spotlight"` + `img_retire_stage` | `0.853422` | `0.809718` | `vid_ensemble_stage_cfr` | `vid_retire_stage_cfr` | `vid_retire_stage_cfr` | `vid_arabesque_stage_vfr` *(MISS)* |
| `o09_q5` | `"bright studio wide stance"` + `img_plie_studio` | `0.852550` | `0.825573` | `vid_ensemble_stage_cfr` | `vid_plie_studio_cfr` | `vid_plie_studio_cfr` | `vid_motion_left_to_right` *(MISS)* |
| `o09_q6` | `"two figures ensemble on dark stage"` + `img_ensemble_stage` | `0.891150` | `0.822153` | `vid_ensemble_stage_cfr` | `vid_ensemble_stage_cfr` | `vid_ensemble_stage_cfr` | `vid_ensemble_stage_cfr` |

- **Critical Conclusion:** On `6/6` compound queries, `cos(interleaved, image)` (`0.8284–0.8912`) exceeded `cos(interleaved, text)` (`0.7623–0.8256`), and **`top1_interleaved` matched `top1_image` on 6/6 queries (100%)**. Single-vector interleaved EG2 ignored the textual scene constraint (`o09_q1`, `o09_q2`) and yielded zero metric difference from `image_only`. Unweighted `rrf_text_image` resolved `o09_q1` where interleaved failed, but `text_only` noise (`MRR = 0.4196`, repeatedly scoring `vid_ensemble_stage_cfr` #1) degraded `o09_q4` and `o09_q5`.

---

## 8. `O10` / `O12` Ordered Frame Sensitivity, Temporal Sampling & Processor Budget

### 8.1 Ordered Frame Permutation Sensitivity (`order_sensitivity`, 16 Frames, 140 Tokens)

All three modes (`forward`, `reversed`, `shuffled`) shared an **identical frame-hash multiset** and **3 distinct `ordered_frames_sha256` digests**:

| Motion Asset | `cos(fwd, rev)` | `dist(fwd, rev)` | `dist(fwd, shuf)` | `dist(rev, shuf)` | Ratio vs. BF16-FP32 Noise (`3.71e-5`) |
|---|---|---|---|---|---|
| `vid_motion_left_to_right` | `0.999230` | `0.000770` | `0.000959` | `0.001132` | `20.8x – 30.5x` |
| `vid_motion_rise` | `0.999014` | `0.000986` | `0.000960` | `0.001022` | `25.9x – 27.5x` |
| `vid_motion_extend` | `0.998287` | `0.001713` | `0.002040` | `0.002424` | `46.2x – 65.4x` |

- **Interpretation:** EG2 is **not strictly order-invariant** — frame-order shifts (`7.70e-4` to `2.42e-3`) exceed BF16 repeat noise (`0.0`) and cross-precision noise (`3.71e-5`). Yet forward-vs-reversed cosine remains `0.9983–0.9992`, showing ~`99.8–99.9%` invariance to arrow reversal.

### 8.2 PRESERVED NEGATIVE FINDING — Directional Motion Discrimination (`directional_discrimination`)

| Directional Pair | Text Fwd vs. Fwd Seq | Text Fwd vs. Rev Seq | Text Fwd vs. Static | Fwd Correct? | Text Rev vs. Rev Clip | Text Rev vs. Fwd Clip | Rev Correct? |
|---|---|---|---|---|---|---|---|
| `left_to_right` vs `right_to_left` | `0.671904` | `0.672925` | `0.656800` | **`false`** (`-0.001021`) | `0.671332` | `0.670456` | `true` (`+0.000876`) |
| `rise` vs `fall` | `0.628509` | `0.629130` | **`0.662172`** | **`false`** (`-0.000621`) | `0.624766` | `0.626580` | **`false`** (`-0.001814`) |
| `extend` vs `retract` | `0.702763` | `0.702256` | `0.675927` | `true` (`+0.000506`) | `0.679080` | `0.678279` | `true` (`+0.000801`) |

- **Assessment:** Only **`3/6` (50% chance)** directional text-to-video checks preferred the matching motion arrow, with minuscule score margins (`0.0005–0.0018`). Worse, on `rise` vs. `fall`, **both** directional prompts failed and `vid_static_control` outscored the actual rising clip by **`+0.033663`**. Zero-shot EG2 (`add_timestamps=False`) does **not** reliably encode temporal direction.

### 8.3 Temporal Sampling, Processor Retention & Token Budget (`sampling_ablation` & `budget_ablation`)

| Config (`asset` avg across `ltr`, `rise`) | Supplied Frames | Retained Frames | Retention | `pixel_values_videos` Shape | Actual Input Tokens (`input_ids`) | Wall-Clock Range (s) | Max MPS Driver (`bytes`) |
|---|---|---|---|---|---|---|---|
| `8f_p0` (`budget=140`) | `8` | `8` | `100%` | `[8, 1260, 768]` | `986` | `0.5673 – 0.5711` | `5,960,646,656` (`2nd` call) |
| `16f_p0` / `16f_p1` (`budget=140`) | `16` | `16` | `100%` | `[16, 1260, 768]` | `1,970` | `1.1426 – 1.1587` | `6,508,658,688` |
| `32f_p0` (`budget=140`) | `32` | `32` | `100%` | `[32, 1260, 768]` | `3,938` | `2.5238 – 2.6465` | `5,954,355,200` |
| `16f` (`budget=280`, fwd/rev) | `16` | `16` | `100%` | `[16, 2520, 768]` | `4,130` | `2.6847 – 2.8003` | `7,582,400,512` (`7.06 GiB`) |

- **Processor Behavior:** Setting `do_sample_frames=False` and `max_frames=len(frames)` guaranteed `100%` frame retention (`8/8`, `16/16`, `32/32`) with exact linear token scaling (`986 -> 1,970 -> 3,938` at `140` tokens/frame; `2,066 -> 4,130` at `280` tokens/frame). Doubling the token budget from `140` to `280` increased `16`-frame input tokens `2.10x`, wall-clock latency `~2.39x`, and MPS driver footprint to `7.06 GiB` (retrieval accuracy at `280` vs. `140` was not judged in Lane B).

### 8.4 PRESERVED FAILURE — `add_timestamps=True` Processor Probe (`add_timestamps_probe`)

- **Outcome:** `status = "ERROR_PRESERVED"` (`ValueError`):
  > `Asked to build a prompt with frame timestamps, but no fps was provided in video metadata. The capture rate of already-decoded frames cannot be inferred. Please pass a VideoMetadata object with a valid fps, or set add_timestamps=False.`
- **Engineering Implication:** In `transformers 5.24.1`, `EmbeddingGemma2Processor` fails closed when `add_timestamps=True` is passed with raw `list[np.ndarray]` frames lacking `VideoMetadata.fps`. Furthermore, a single scalar `fps` assumes CFR and conflicts with VFR streams (`vid_arabesque_stage_vfr`, `vid_attitude_stage_vfr`).

---

## 9. `O02` / `O04` Terminology Expansion + FTS5 + RRF on Genuine EG2 Vectors

- **Setup:** `4` FR/TR queries (`o02_q1`: `"arabesque"` [FR], `o02_q2`: `"arabesk"` [TR], `o02_q3`: `"atitüd"` [TR], `o02_q4`: `"pile"` [TR]) against `8` cached `O05` candidate videos + in-memory SQLite FTS5 (`unicode61`) over `f"{vid.concept_id} {vid.description}"`. `12` text queries encoded (`3` bounded variants per query, `vector_averaging_enabled = false`). `o02_q2` emitted `AMBIGUOUS_TERM:arabesk->(arabesque vs arabesk music)`.
- **Strict Retrieval Metrics (`evaluated_query_count = 4`, `n_groups = 4`, `UNDERPOWERED_EXPLORATORY`, `comparison_digest = c32bcefc385d3db8c714b95cf34211181730b3243fb77b78782fcddf7521e8b6`):**

| Arm / Slice | P@1 | P@5 (`95% CI`) | P@10 | MRR | nDCG@10 | Recall |
|---|---|---|---|---|---|---|
| **`B0` (Single-Query Dense EG2)** | **`0.0000`** | `0.1000` (`[0.05, 0.175]`) | `0.1000` | `0.2107` | `0.3941` | `1.0000` |
| **`B1` (Expansion + FTS5 + RRF `k=60`)** | **`0.7500`** | `0.2000` (`[0.20, 0.20]`) | `0.1000` | `0.8750` | `0.9077` | `1.0000` |
| **Delta (`B1 - B0` Overall)** | **`+0.7500`** | `+0.1000` (`FR: +0.0, TR: +0.1333`) | `0.0000` | **`+0.6643`** (`FR: +0.6667, TR: +0.6635`) | **`+0.5136`** (`FR: +0.5000, TR: +0.5182`) | `0.0000` |

*(Broad-inclusive deltas: `delta_broad_mrr = +0.3333`, `delta_broad_ndcg_at_10 = +0.4491`, `delta_broad_p_at_5 = +0.1500`; `accepted_efficacy_claim = false`, `regression_flags = ["THRESHOLDS_NOT_PREDECLARED"]`.)*

- **CRITICAL METHODOLOGICAL CAVEAT:**
  1. Zero-shot dense EG2 (`B0`) failed to place the right video at rank 1 for **any** of the 4 bare ballet terms (`P@1 = 0.0`, even on canonical French `"arabesque"`).
  2. `B1`'s large lift (`MRR 0.2107 -> 0.8750`) leveraged an in-memory FTS5 sidecar indexed with synthetic oracle strings (`concept_id + description`). On real unannotated archive footage without clean concept tags, FTS5 will not match raw visual content — only dense English visual descriptions (`"ballet dancer standing on one supporting leg..."`) and existing metadata/transcripts contribute.

---

## 10. Evidence-Based Recommendations for Deliverable 9 Candidate Integration Interfaces

Per `feasibility_only = true` and `ballet_efficacy_claimed = false`, Lane B qualifies **interface mechanics and failure boundaries**, not ballet domain accuracy. Recommendations for Deliverable 9 candidate integration interfaces:

| Candidate Interface / Opportunity | Deliverable 9 Disposition | Evidence Basis & Required Guardrails |
|---|---|---|
| **Offline `LOCAL_MPS` EG2 Inference & `SpaceBinding` Receipt Contract (`O01`, `O12`)** | **ACCEPT AS CANDIDATE INTERFACE** | Proven deterministic (`0.0` video / `2.22e-16` image repeat delta), fast (`~0.15s` image, `~1.15s` 16f video @ `140` tokens), and `100%` frame-retentive when `do_sample_frames=False` + `max_frames=len(frames)` are enforced. Keep `BF16` and `140` soft tokens as default; `280` tokens (`7.06 GiB` driver, `~2.39x` slower) and `FP32` (`5.43 GiB` RSS, `5.98x` slower) must remain opt-in experimental profiles. |
| **Terminology-Aware Query Expansion + FTS5 + RRF (`O02`, `O04`, `B1`)** | **ACCEPT AS CANDIDATE INTERFACE** | Zero archive re-embedding, deterministic tie-breaking, dense-only fallback when metadata is absent, explicit `AMBIGUOUS_TERM` warnings (`arabesk`), and large lift over bare `B0` terms (`+0.6643` MRR). Document clearly that FTS5 lift scales with metadata coverage and real-archive validation awaits `M3`. |
| **Typed Image-Reference & Video-Reference Query Seams (`O05`, `O06` extending `vip_fvs.query_modality`)** | **ACCEPT AS EXPERIMENTAL CANDIDATE INTERFACE (CAVEATED)** | Cross-modal image-to-video (`MRR = 1.0`) and video-to-video (`MRR = 0.8333`) execute cleanly in the shared `768-D` `SpaceBinding` with `SOURCE_PTS` provenance across CFR/VFR/NTSC. Candidate interfaces must NOT claim pose-over-background invariance (`silhouette_over_bg_margin = -0.0117`) and must remain separated from canonical defaults (`CapabilityLevel` / `ModalityAvailability` gating). |
| **Single-Vector Interleaved Text+Image Query (`O09`)** | **REJECT SINGLE-VECTOR INTERLEAVING; ROUTE VIA CALIBRATED LATE FUSION** | Single-vector `"{text} <|image|>"` (`prompt_name=None`) collapsed `6/6` queries to `image_only` (`delta = 0.0` on all metrics) and failed scene-override constraints (`o09_q1`). Deliverable 9 compound-query interfaces should use **weighted/calibrated rank-level or score-level fusion** across separate `text` and `image` arms rather than zero-shot single-vector interleaving (with confidence/weight gating so weak `text_only` arms do not degrade `image_only`). |
| **Temporal-Direction / Timestamped Video Interfaces (`O10`, `O12`)** | **HOLD / DO NOT EXPOSE AS DIRECTIONAL OR TIMESTAMPED** | Zero-shot EG2 (`add_timestamps=False`) scored `3/6` (chance) on directional motion and ranked `static_control` above `rise` (`+0.0337`), despite `7.70e-4 – 2.42e-3` order perturbation deltas. `add_timestamps=True` failed closed (`ValueError: no fps`). Keep `add_timestamps=False`, prohibit temporal-arrow claims, and defer multi-scale archive re-indexing (`O10`) until `M3` human-labeled ablations. |

---

## 11. Attributable Post-Hoc Reconciliation Amendment (2026-12-05 — Lane C Scientific Audit)

> **Amendment Discipline:** All `MEASURED` Lane B numbers in Sections 1–10 above are preserved verbatim as historical execution evidence (`lane_b_results.json`, `inference_receipts.jsonl`). This attributable amendment corrects methodological interpretations and discloses confounders identified during Lane C reconciliation (`16_LANE_C_MULTIMODAL_RECONCILIATION_AND_PROBES.md`) without re-running real-model inference.

### 11.1 `O09` Interpretation Correction (Section 1 item 4 & Section 7)
1. **Interleaved Embeddings Were NOT Identical to `image_only`:** Across `modality_dominance` in `lane_b_results.json:612–667`, `cos(interleaved, image)` ranged from **`0.828407`** (`o09_q3`) to **`0.891150`** (`o09_q6`) (`< 1.0`), and `cos(interleaved, text)` ranged from **`0.762341`** (`o09_q1`) to **`0.825573`** (`o09_q5`). The interleaved text+image query vector therefore shifted substantially away from pure `image_only` in embedding space.
2. **Scope of `delta = 0.0`:** The zero delta (`interleaved_vs_image_only`: `delta_mrr = 0.0`, `delta_p_at_5 = 0.0`, `delta_ndcg_at_10 = 0.0`, `delta_broad_mrr = 0.0`, `6/6` matching `top1`) refers strictly to **discrete retrieval metrics** and top-1 identity on the small `9`-video synthetic candidate pool—not vector identity.
3. **Asymmetric Prompt Routing (`lane_b_runner.py:744–771`, `lane_b_results.json:668–672`):** `text_only` invoked `model.encode_query(..., prompt_name="Retrieval-query")` (prepending `"task: search result | query: "`), whereas `image_only` and `interleaved_eg2` (`"{text} <|image|>"`) invoked `model.encode(..., prompt_name=None)`.
4. **Processor Inputs & Token Consumption `NOT_OBSERVED` (`eg2_local_inference.py:737–747, 949–966`, `inference_receipts.jsonl:33–50`):** `processor_receipt` (`actual_input_token_count`, `input_tensor_shapes`) was captured only inside `encode_video`; all `text_only`, `image_only`, and `interleaved_eg2` receipt rows record `actual_input_token_count: null` and `input_tensor_shapes: null`. Controlled prompt-routing, processor-tokenization, and text-ablation verification is specified as design-only **Probe P1** (`16_*` §5.1).

### 11.2 `O05` Matched-Query Background-vs-Pose Reconciliation (Section 1 item 4 & Section 5)
1. **Cross-Query Confounder in `silhouette_over_bg_margin` (`lane_b_runner.py:601–618`):** `silhouette_over_bg_margin = -0.011721` was computed as `cos(img_arabesque_stage, vid_arabesque_studio_cfr)` (`0.897066`) minus `cos(img_arabesque_studio, vid_attitude_studio_cfr)` (`0.908787`), subtracting cosines from **two different query images**.
2. **Matched-Query Evidence (`P@1 = 1.0`):** On the fixed query `img_arabesque_stage`, `O05` ranked `vid_arabesque_studio_cfr` (`0.897066`, same pose / different background) **above** `vid_retire_stage_cfr` (different pose / same dark stage background). Conversely, for fixed query `img_arabesque_studio`, `vid_arabesque_stage_vfr` was absent from `O05`'s 8-video `pool_video_ids` (`lane_b_runner.py:509–518`), so that matched-query same-pose/different-background contrast is **`NOT_OBSERVED`** in `lane_b_results.json`.
3. **Synthetic Fixture Confounders (`lane_b_fixtures.py:244–290, 758–765`):** Distinct synthetic poses used distinct RGB silhouette colors (`(232,178,42)` arabesque, `(236,108,66)` attitude, `(56,134,232)` retire, `(38,188,178)` plie, `(182,104,236)` ensemble), and `stage` vs `studio` videos mixed container/timebase formats (`vfr_mkv`/`ntsc_30000_mp4` vs `cfr_30_mp4`). Matched-query 2×2 controls are specified in design-only **Probe P2** (`16_*` §5.2).

### 11.3 `O06` Same-Source Phase-Variant & Group-Count Disclosure (Section 1 item 4 & Section 6)
1. **`2/6` Same-Source Phase Variants (`lane_b_runner.py:150–165, 626–634`, `inference_receipts.jsonl:12–13, 28–29`):** Of the `6` `O06` queries (`P@1 = 0.6667`, `4/6`), **`2/6` (`q_vid_retire_phase1` and `q_vid_plie_phase1`) queried candidates with identical `source_revision_sha256`** (`d0cf952ef008654c551dc25293e3dbab479002c20475eeb108c3386776cbd7b8` and `6c8cb872cb7448960704af998310d1e7f97283a5c9db350f24685caf28f5faf5`) and identical static-pose pixel content (differing only in phase-1 PTS grid index).
2. **Cross-Source Performance:** Excluding those `2` same-source phase variants leaves `4` cross-source queries, which accounted for both rank-1 misses (`2/4 = 50%` cross-source `P@1` in this synthetic pool). Because `_build_eval_bundle` assigned distinct synthetic `source_id`/`group_id` per `asset_id` without comparing `source_revision_sha256`, same-source leakage was not blocked. `integration_candidates.py` now provides `exclude_same_source_candidates` and `assert_reference_query_source_disjoint`, and design-only **Probe P3** (`16_*` §5.3) requires strict source-disjoint human-labeled clips.
3. **Bootstrap Group-Count Artifact (`lane_b_results.json:219–247`):** `O06_video_to_video` reported `evaluated_query_count = 6` alongside `bootstrap_p_at_5.n_groups = 7` due to candidate-group fan-out in `eval_harness.py` (remediated under Lane A).
