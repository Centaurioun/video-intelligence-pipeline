# Probes P1 (`O09`) and P2 (`O05`/`O11`) Execution Receipts, Controlled Results, and Recommendations

**Date:** 2026-12-05  
**Program:** VIP EG2 Multimodal Research (`embeddinggemma2_multimodal_research`)  
**Execution Mode:** Strictly Offline `LOCAL_MPS`, `bfloat16`, `140` video soft tokens, `add_timestamps=False`, `do_sample_frames=False`, Serialized `P1 -> release_model() -> P2`  
**Authorization Basis:** Option C Staged Activation (Option B bounded synthetic probes activated; Gate `G1` CLOSED; zero real media, zero training, zero network egress)  
**Authoritative Gitignored Receipt Directory:** `outputs/eg2_research/probes_p1_p2/`  

> **Epistemic & Preservation Guarantee:** Every numeric metric, token count, digest, and wall-clock figure in this document traces `1:1` to `outputs/eg2_research/probes_p1_p2/*.json` and `inference_receipts.jsonl` (`MEASURED`). All negative and inconclusive results are preserved verbatim without post-hoc reinterpretation. Historical `M0`/`M1`, `FT0` (`08_FT0_TERMINAL_HANDOFF.md`), and Lane B (`12_M2_LANE_B_FEASIBILITY_REPORT.md`, `outputs/eg2_research/lane_b/*`) artifacts remain untouched.

---

## 1. Verified Execution Receipts & Resource Ledger (`Deliverable 1`)

### 1.1 Preflight & Post-Run Model Integrity (`preflight_receipt.json`)

| Check / Surface | Measured Value (`outputs/eg2_research/probes_p1_p2/preflight_receipt.json`) | Status |
|---|---|---|
| **Preflight Status** | `PREFLIGHT_PASS` | `VERIFIED` |
| **Offline Environment** | `HF_HUB_OFFLINE = "1"`, `TRANSFORMERS_OFFLINE = "1"` | `VERIFIED` |
| **MPS & Media Tools** | `mps_available = true`, `require_mps = true`, `ffmpeg_present = true`, `ffprobe_present = true` | `VERIFIED` |
| **Model Identity** | `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`, license `apache-2.0` | `VERIFIED` |
| **8-File Snapshot Preflight** | All 8 pinned snapshot files verified (`config.json`, `config_sentence_transformers.json`, `model.safetensors`, `modules.json`, `preprocessor_config.json`, `processor_config.json`, `sentence_bert_config.json`, `tokenizer_config.json`) | `VERIFIED` |
| **`model.safetensors` SHA-256 (Pre & Post)** | `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` (`baseline_unchanged = true`) | `VERIFIED` |
| **Pinned `SpaceBinding` (`space_id`)** | `2e6e1be1eda3bc4e0a7b86fb2b89fd35635f830f6e0a2f82b33c2b317304ba76` (`768-D`, `bfloat16`, `l2`) | `VERIFIED` |
| **Spike Runtime Versions** | `python 3.14.9`, `torch 2.15.0`, `transformers 5.24.1`, `sentence_transformers 6.3.0`, `numpy 2.5.5`, `PIL 13.0.0`, `cv2 5.1.0`, `vip_embed_spike = imported_readonly` | `VERIFIED` |
| **Pre-Frozen Blinded P2 ROI Digest** | `roi_manifest_sha256 = 46fa5e3d07a0f5fd13dea760176ff2c4c9dd48cbd55c9385af212e205caf807e` (`roi_manifest_verified_unchanged_post_run = true`, frozen before `client.load()`) | `VERIFIED` |

### 1.2 Resource Ledger & Ceiling Compliance (`resource_ledger.json`)

| Resource Dimension | P1 Measured | P1 Cap | P2 Measured | P2 Cap | Combined Measured | Combined Cap | Compliance |
|---|---:|---:|---:|---:|---:|---:|---|
| **Encoded Inputs** *(incl. repeats)* | `31` | `<= 36` | `20` | `<= 32` | **`51`** | `<= 68` | `PASS` |
| **Cumulative MPS Seconds** *(incl. `model_load`)* | `11.206478 s` | `<= 120.0 s` | `16.621515 s` | `<= 120.0 s` | **`27.827993 s`** | `<= 240.0 s` | `PASS` |
| **Synthetic Media Assets Created** | `6` (`2` PNG + `4` MP4) | — | `10` (`4` PNG + `4` MP4 + `2` MKV) | — | **`16`** | `<= 24` | `PASS` |
| **Non-Model Artifacts on Disk** | `163,261` bytes *(end of P1)* | — | — | — | **`805,071` bytes** *(post-P2 ledger)* | `<= 2,147,483,648` (`2 GiB`) | `PASS` |
| **Optimizer Steps / Checkpoints** | `0` / `0` | `0` / `0` | `0` / `0` | `0` / `0` | **`0` / `0`** | `0` / `0` | `PASS` |
| **Colab CU / Network Egress** | `0.0` / `false` | `0.0` / `false` | `0.0` / `false` | `0.0` / `false` | **`0.0` / `false`** | `0.0` / `false` | `PASS` |

*(Accounting note: `p2_o05_o11_results.json` records `artifact_bytes_used = 763175` immediately before `p2_o05_o11_results.json` and the final `resource_ledger.json` flush; the terminal `resource_ledger.json` records `805,071` bytes total across `outputs/eg2_research/probes_p1_p2/`.)*

#### Per-Experiment Input Breakdown (`resource_ledger.json:per_experiment_input_counts`)

| Phase | `experiment_id` | Role | Encoded Inputs |
|---|---|---|---:|
| **P1** | `p1_candidates_16f_cfr` | `4` deterministic `16f` CFR candidate videos (`arabesque_studio`, `arabesque_stage`, `attitude_studio`, `retire_stage`) | `4` |
| **P1** | `p1_arm1_text_only_retrieval_query` | Documented Arm 1 (`prompt_name="Retrieval-query"`) | `2` |
| **P1** | `p1_arm2_text_only_no_prompt` | Documented Arm 2 (`prompt_name=None`) | `2` |
| **P1** | `p1_arm3_image_only_no_prompt` | Documented Arm 3 (`prompt_name=None`, image only) | `2` |
| **P1** | `p1_arm4_interleaved_suffix_no_prompt` | Documented Arm 4 (`"{text} <|image|>"`, `prompt_name=None`) | `4` |
| **P1** | `p1_arm5_interleaved_suffix_retrieval_query` | Documented Arm 5 (`"{text} <|image|>"`, `prompt_name="Retrieval-query"`) | `4` |
| **P1** | `p1_arm6_interleaved_prefix_no_prompt` | Documented Arm 6 (`"<|image|> {text}"`, `prompt_name=None`) | `4` |
| **P1** | `p1_arm7_interleaved_empty_text_ablation` | Documented Arm 7 (`"<|image|>"`, `prompt_name=None`) | `2` |
| **P1** | `p1_arm8_aux_interleaved_prefix_retrieval_query` | **Auxiliary 8th Control** (`"<|image|> {text}"`, `prompt_name="Retrieval-query"`) | `4` |
| **P1** | `p1_repeatability_controls` | Repeatability controls (`1` text + `1` image + `1` interleaved) | `3` |
| **P2** | `p2_part_a_full_frame_queries` | Part A full-frame color-neutralized query PNGs (`4` cells) | `4` |
| **P2** | `p2_part_a_full_frame_videos` | Part A full-frame `16f` videos (`4` `cfr_30_mp4` + `2` `vfr_mkv`) | `6` |
| **P2** | `p2_part_b_roi_queries` | Part B pre-frozen padded ROI query crops (`padding_ratio=0.15`) | `4` |
| **P2** | `p2_part_b_roi_videos` | Part B pre-frozen padded ROI `16f` CFR video crops on identical `SOURCE_PTS` | `4` |
| **P2** | `p2_repeatability_controls` | Repeatability controls (`1` ROI image + `1` ROI `16f` CFR video) | `2` |
| **Total** | **15 experiment groups** | **P1 (`31`) + P2 (`20`)** | **`51`** |

---

## 2. Controlled Experimental Results — Probe P1 (`O09` Multimodal Conditioning) (`Deliverable 2`)

**Fixture Manifest Digest:** `01ce4ca1d7cf054dd994a847d0e11b92d9e53a412ca5d0695345d039204f2ece` (`seed = 20261205`, `synthetic_only = true`).  
**Repeatability Noise Floor (`p1_o09_results.json:repeatability_controls`):** Predeclared tolerance `<= 1.0e-4` cosine distance. Measured across all 3 repeatability controls (`text_only_retrieval_query`, `image_only_no_prompt`, `interleaved_suffix_retrieval_query`): **`bitwise_equal = true`, `max_cosine_distance = 0.0`, `max_l2_distance = 0.0`, `max_coordinate_delta = 0.0` (`within_predeclared_tolerance = true`)**.

### 2.1 Layer 1 — Token Presence & Prompt Routing (`p1_o09_results.json:token_presence`)

The primary diagnostic table cleanly separates the **7 documented arms (`20` inputs)** from the **auxiliary 8th control (`4` inputs)**, **candidate videos (`4` inputs)**, and **repeatability controls (`3` inputs)**:

| Group / Arm | `prompt_name` | `resolved_prompt_text` | Inputs | `actual_input_token_count` | `image_soft_token_count` | `text_token_count` | `non_special_text_token_count` | Distinct `input_ids_sha256` |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **Arm 1 (`text_only_retrieval_query`)** | `"Retrieval-query"` | `"task: search result \| query: "` | `2` | `12` | `0` | `12` | `10` | `2` (`c6e1bc4b...`, `0ecdca89...`) |
| **Arm 2 (`text_only_no_prompt`)** | `None` | `null` | `2` | `5` | `0` | `5` | `3` | `2` (`bd3ab3f0...`, `0521f370...`) |
| **Arm 3 (`image_only_no_prompt`)** | `None` | `null` | `2` | `260` | **`256`** | `4` | `0` | `1` (`049fdf33...`) |
| **Arm 4 (`interleaved_suffix_no_prompt`)** | `None` | `null` | `4` | `264` | **`256`** | `8` | `4` | `2` (`5dd36628...`, `8822c323...`) |
| **Arm 5 (`interleaved_suffix_retrieval_query`)** | `"Retrieval-query"` | `"task: search result \| query: "` | `4` | `271` | **`256`** | `15` | `11` | `2` (`2bc7f580...`, `1ef875b1...`) |
| **Arm 6 (`interleaved_prefix_no_prompt`)** | `None` | `null` | `4` | `263` | **`256`** | `7` | `3` | `2` (`4ecb5d15...`, `a8b933f9...`) |
| **Arm 7 (`interleaved_empty_text_ablation`)** | `None` | `null` | `2` | `260` | **`256`** | `4` | `0` | `1` (`049fdf33...`) |
| **Auxiliary Arm 8 (`interleaved_prefix_retrieval_query`)** *(reported separately)* | `"Retrieval-query"` | `"task: search result \| query: "` | `4` | `271` | **`256`** | `15` | `11` | `2` (`339a7980...`, `697e2656...`) |
| **Candidate Videos (`p1_candidates_16f_cfr`)** | `None` | `null` | `4` | `1970` | `0` *(video tokens `258884`)* | `1970` *(1970 non-image IDs)* | `0` | `1` (`2f1e2514...`) |
| **Repeatability Controls (`p1_repeatability_controls`)** | Mixed (`RQ` / `None`) | Matches source arm | `3` | `12` / `260` / `271` | `0` / `256` / `256` | `12` / `4` / `15` | `10` / `0` / `11` | `0` new (`3` exact matches) |

**Key Layer 1 Findings (`MEASURED`):**
1. **Prompt Routing Guard Verified:** `text_only_prompt_routing_differs = true`. Setting `prompt_name=None` produced `resolved_prompt_text = null` (`5` total tokens, `3` non-special tokens), whereas `prompt_name="Retrieval-query"` prepended `"task: search result | query: "` (`12` total tokens, `10` non-special tokens). The `SentenceTransformer.encode_query` silent `"query"` leakage risk was prevented.
2. **Actual Image Soft-Token Count (`256`, NOT `280`):** Every image and interleaved `224x224` input produced **`image_soft_token_count = 256`** (`pixel_values = [1, 2520, 768]`, `actual_input_token_count = 260` for image-only), **not** the `280` ceiling declared in `config.json` (`vision_soft_tokens_per_image = 280`). Consequently, `token_presence.all_image_and_interleaved_have_280_soft_tokens = false` (`MEASURED` discrepancy between config upper-bound metadata and aspect-ratio-adaptive processor output on `1:1` `224x224` frames).
3. **Genuine Text Token Presence in Interleaved Arms:** Across all `31` inputs there are **`14` distinct `input_ids_sha256` digests**, `all_prompt_or_text_have_positive_text_tokens = true`, and `interleaved_empty_text_ablation` (`"<|image|>"`, `prompt_name=None`) matches `image_only_no_prompt` identically (`049fdf334fd78e22...`, `260` tokens, `0` non-special text tokens). Note that `"{text} <|image|>"` (`Arm 4`) had `non_special_text_token_count = 4` (including the separator space before `<|image|>`) vs `3` in `"<|image|> {text}"` (`Arm 6`).

### 2.2 Layer 2 — Embedding Sensitivity (`p1_o09_results.json:embedding_sensitivity`)

#### Documented Interleaved Arms (Arms 4, 5, 6)
| Arm (`is_auxiliary_control = false`) | Base Image | Condition (`text`) | `cos(inter, img_only)` | `cos(inter, empty_abl)` | `cos(inter, txt_match)` | `cos(inter, txt_rq)` | `cos(inter, txt_np)` | `cos(desc, contra)` | `delta_cos(desc - contra)` | `> Noise Floor (0.0)` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Arm 4 (`interleaved_suffix_no_prompt`)** | `studio` | `descriptive` (`bright studio background`) | `0.838670` | `0.838670` | `0.799457` | `0.796898` | `0.799457` | `0.923400` | `0.076600` | `true` |
| **Arm 4 (`interleaved_suffix_no_prompt`)** | `studio` | `contradictory` (`dark stage background`) | `0.832215` | `0.832215` | `0.789260` | `0.784820` | `0.789260` | `0.923400` | `0.076600` | `true` |
| **Arm 4 (`interleaved_suffix_no_prompt`)** | `stage` | `descriptive` (`dark stage background`) | `0.861987` | `0.861987` | `0.790606` | `0.786590` | `0.790606` | `0.951848` | `0.048152` | `true` |
| **Arm 4 (`interleaved_suffix_no_prompt`)** | `stage` | `contradictory` (`bright studio background`) | `0.852410` | `0.852410` | `0.782887` | `0.793933` | `0.782887` | `0.951848` | `0.048152` | `true` |
| **Arm 5 (`interleaved_suffix_retrieval_query`)** | `studio` | `descriptive` (`bright studio background`) | `0.823035` | `0.823035` | `0.851890` | `0.851890` | `0.799054` | `0.908722` | **`0.091278`** | `true` |
| **Arm 5 (`interleaved_suffix_retrieval_query`)** | `studio` | `contradictory` (`dark stage background`) | `0.818663` | `0.818663` | `0.835882` | `0.835882` | `0.786043` | `0.908722` | **`0.091278`** | `true` |
| **Arm 5 (`interleaved_suffix_retrieval_query`)** | `stage` | `descriptive` (`dark stage background`) | `0.849027` | `0.849027` | `0.838138` | `0.838138` | `0.783657` | `0.936638` | `0.063362` | `true` |
| **Arm 5 (`interleaved_suffix_retrieval_query`)** | `stage` | `contradictory` (`bright studio background`) | `0.840121` | `0.840121` | `0.840068` | `0.840068` | `0.775402` | `0.936638` | `0.063362` | `true` |
| **Arm 6 (`interleaved_prefix_no_prompt`)** | `studio` | `descriptive` (`bright studio background`) | `0.830132` | `0.830132` | `0.767502` | `0.776926` | `0.767502` | `0.921843` | `0.078157` | `true` |
| **Arm 6 (`interleaved_prefix_no_prompt`)** | `studio` | `contradictory` (`dark stage background`) | `0.812137` | `0.812137` | `0.752503` | `0.765919` | `0.752503` | `0.921843` | `0.078157` | `true` |
| **Arm 6 (`interleaved_prefix_no_prompt`)** | `stage` | `descriptive` (`dark stage background`) | `0.836581` | `0.836581` | `0.757995` | `0.773658` | `0.757995` | `0.943477` | `0.056523` | `true` |
| **Arm 6 (`interleaved_prefix_no_prompt`)** | `stage` | `contradictory` (`bright studio background`) | `0.835178` | `0.835178` | `0.746460` | `0.770226` | `0.746460` | `0.943477` | `0.056523` | `true` |

#### Auxiliary 8th Control (Reported Separately — `is_auxiliary_control = true`)
| Arm (`is_auxiliary_control = true`) | Base Image | Condition (`text`) | `cos(inter, img_only)` | `cos(inter, empty_abl)` | `cos(inter, txt_rq)` | `cos(inter, txt_np)` | `cos(desc, contra)` | `delta_cos(desc - contra)` | `> Noise Floor (0.0)` |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| **Arm 8 (`interleaved_prefix_retrieval_query`)** | `studio` | `descriptive` (`bright studio background`) | `0.834808` | `0.834808` | `0.819568` | `0.771936` | `0.931641` | `0.068359` | `true` |
| **Arm 8 (`interleaved_prefix_retrieval_query`)** | `studio` | `contradictory` (`dark stage background`) | `0.830550` | `0.830550` | `0.803768` | `0.753923` | `0.931641` | `0.068359` | `true` |
| **Arm 8 (`interleaved_prefix_retrieval_query`)** | `stage` | `descriptive` (`dark stage background`) | `0.846460` | `0.846460` | `0.808882` | `0.754308` | `0.950416` | `0.049584` | `true` |
| **Arm 8 (`interleaved_prefix_retrieval_query`)** | `stage` | `contradictory` (`bright studio background`) | `0.834434` | `0.834434` | `0.809333` | `0.748949` | `0.950416` | `0.049584` | `true` |

**Key Layer 2 Findings (`MEASURED`):**
- Interleaved embeddings are genuinely sensitive to text changes well above the `0.0` `BF16` repeatability floor: `delta_cos(descriptive - contradictory)` spans **`0.048152` to `0.091278`**, and adding `"Retrieval-query"` to suffix interleaving (`Arm 5`) increased text alignment (`cos(inter, txt_rq) = 0.835882–0.851890`) and text sensitivity (`0.091278` studio / `0.063362` stage) relative to `prompt_name=None` (`Arm 4`, `0.076600` / `0.048152`).

### 2.3 Layer 3 — Retrieval Constraint Satisfaction (`p1_o09_results.json:retrieval_constraint_satisfaction`)

Contradictory override tests ask whether text overrides the query image's original background across the 4-video `16f` CFR pool:
- **Case A (Studio -> Stage Override):** `p1_img_arabesque_studio` + `"dark stage background"` -> target `p1_vid_arabesque_stage_cfr` vs original `p1_vid_arabesque_studio_cfr`.
- **Case B (Stage -> Studio Override):** `p1_img_arabesque_stage` + `"bright studio background"` -> target `p1_vid_arabesque_studio_cfr` vs original `p1_vid_arabesque_stage_cfr`.

| Method / Arm | Role | Case A (`studio` + `"dark stage"` -> `stage`) `score(tgt) - score(orig)` | Case A `top1` (`target_is_top1`) | Case B (`stage` + `"bright studio"` -> `studio`) `score(tgt) - score(orig)` | Case B `top1` (`target_is_top1`) |
|---|---|---:|---|---:|---|
| **`image_only_no_prompt` (Control)** | Image baseline | **`-0.053594`** (`0.901371 - 0.954965`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.047064`** (`0.902236 - 0.949300`) | `p1_vid_arabesque_stage_cfr` (`false`) |
| **`text_only_no_prompt` (Control)** | Text baseline | **`+0.045369`** (`0.647880 - 0.602511`) | `p1_vid_arabesque_stage_cfr` (`true`) | **`+0.000472`** (`0.613778 - 0.613306`) | `p1_vid_arabesque_studio_cfr` (`true`) |
| **`text_only_retrieval_query` (Control)** | Text baseline | **`+0.045321`** (`0.606297 - 0.560976`) | `p1_vid_arabesque_stage_cfr` (`true`) | **`+0.001330`** (`0.583643 - 0.582313`) | `p1_vid_retire_stage_cfr` *(not arabesque_studio; rank 2 vs 3)* |
| **Arm 4 (`interleaved_suffix_no_prompt`)** | Documented arm | **`-0.001930`** (`0.839245 - 0.841174`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.044764`** (`0.806039 - 0.850802`) | `p1_vid_arabesque_stage_cfr` (`false`) |
| **Arm 5 (`interleaved_suffix_retrieval_query`)** | Documented arm | **`-0.003458`** (`0.827768 - 0.831225`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.052122`** (`0.786355 - 0.838477`) | `p1_vid_arabesque_stage_cfr` (`false`) |
| **Arm 6 (`interleaved_prefix_no_prompt`)** | Documented arm | **`-0.004422`** (`0.820014 - 0.824436`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.038521`** (`0.787643 - 0.826164`) | `p1_vid_arabesque_stage_cfr` (`false`) |
| **Arm 8 (`interleaved_prefix_retrieval_query`)** | **Auxiliary control** | **`-0.004955`** (`0.834151 - 0.839107`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.048365`** (`0.777312 - 0.825676`) | `p1_vid_arabesque_stage_cfr` (`false`) |
| **`calibrated_late_fuse` (`compensatory_weighted`, `0.5/0.5`)** | Late fusion baseline | **`-0.004136`** (`0.753834 - 0.757971`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.022867`** (`0.742939 - 0.765806`) | `p1_vid_arabesque_stage_cfr` (`false`) |
| **`calibrated_late_fuse` (`conjunctive_threshold_gated`, `0.5/0.5`, `min=0.0`)** | Conjunctive gate | **`-0.004136`** (`0.753834 - 0.757971`) | `p1_vid_arabesque_studio_cfr` (`false`) | **`-0.022867`** (`0.742939 - 0.765806`) | `p1_vid_arabesque_stage_cfr` (`false`) |

**Key Layer 3 Findings (`MEASURED` Negative & Nuanced Results):**
1. **Constraint Satisfaction Negative Result (`0/8` interleaved, `0/4` 0.5/0.5 late-fuse):** Neither any tested single-vector interleaved arm (`Arm 4`, `Arm 5`, `Arm 6`, auxiliary `Arm 8`) nor equal-weight `0.5/0.5` `calibrated_late_fuse` (compensatory or `min=0.0` conjunctive) succeeded in flipping `top1` to the text-requested contradictory scene (`target_is_top1 = false` across all cases).
2. **Why `0.5/0.5` Late Fusion Also Failed Here:** Image-only cosine scores span `0.837–0.955` with a `~0.047–0.054` scene gap, while `text_only_retrieval_query` cosine scores for `"bright studio background"` had almost zero studio-vs-stage discrimination (`+0.001330`, and actually ranked `p1_vid_retire_stage_cfr` at `0.585603` ahead of `p1_vid_arabesque_studio_cfr` at `0.583643`). Equal `0.5/0.5` weighting therefore halved the visual gap (`-0.047064 -> -0.022867` on Case B; `-0.053594 -> -0.004136` on Case A) without inverting rank 1.
3. **Partial Conditioning Effect on Case A (`studio` -> `dark stage`):** Interleaving strongly compressed the Case A deficit from `-0.053594` (`image_only`) to `-0.001930` (`Arm 4`) / `-0.003458` (`Arm 5`) / `-0.004422` (`Arm 6`) / `-0.004955` (`Arm 8`), showing genuine directional pull when text carried strong cross-scene signal (`+0.0453` in `text_only`), yet remained insufficient to flip `top1`.
4. **Scoped Negative-Result Rule (`p1_o09_results.json:scoped_negative_result_rule`):** This negative result rejects **only** the tested single-vector interleaving configurations (`"{text} <|image|>"` / `"<|image|> {text}"` with `None` or `"Retrieval-query"`) and equal-weight uncalibrated `0.5/0.5` late fusion on this bounded synthetic probe. It does **not** permanently reject the entire `google/embeddinggemma-2` capability.

---

## 3. Controlled Experimental Results — Probe P2 (`O05`/`O11` Matched Pose/Background & Blinded ROI) (`Deliverable 2`)

**Fixture Manifest Digest:** `605bf356ff9502577b38a6f8ac26a1adb4e9460519808b5b1646607e4f295ce4` (`seed = 20261205`, `synthetic_only = true`).  
**Confounder Neutralization:** Silhouette RGB neutralized identically to achromatic neutral gray **`[148, 148, 148]`** across both `studio_light` and `stage_dark` backgrounds; all 4 primary 2×2 candidate videos share identical `cfr_30_mp4` (`1/30` timebase, `16` frames); `2` `vfr_mkv` (`1/1000` timebase) stage controls share **`identical_source_frames_sha256 = true`**.  
**Pre-Frozen Blinded ROI Manifest:** `roi_manifest.json` (`roi_manifest_sha256 = 46fa5e3d07a0f5fd13dea760176ff2c4c9dd48cbd55c9385af212e205caf807e`, `blinded_pre_freeze = true`, `roi_manifest_verified_unchanged_post_run = true`). Stores `1` `CropTransform` per query PNG and **`16` `CropTransform` entries per `16f` video** (`padding_ratio = 0.15`, `time_domain = "SOURCE_PTS"`, `224x224` source dimensions):
- `arabesque` bounds: `[25, 22, 222, 213]` (`197x191` px -> `256` soft tokens/image; `2146` tokens/`16f` video)
- `attitude_derriere` bounds: `[37, 22, 185, 213]` (`148x191` px -> **`266`** soft tokens/image; `2114` tokens/`16f` video — aspect-ratio-adaptive processor behavior observed in `inference_receipts.jsonl:44-49`).  
**Repeatability Controls (`p2_o05_o11_results.json:repeatability_controls`):** `roi_image` (`bitwise_equal = true`, `max_cosine_distance = 0.0`, `max_l2_distance = 0.0`); `roi_video` (`bitwise_equal = true`, `max_cosine_distance = 2.220446049250313e-16`, `max_l2_distance = 0.0`).

### 3.1 Matched-Query 2×2 Results: Full-Frame vs. Pre-Frozen Padded ROI (`p2_o05_o11_results.json`)

*(Strictly fixed-query comparisons — zero cross-query subtraction.)*

#### A. Full-Frame Color- & Container-Neutralized 2×2 (`matched_query_2x2_full_frame`)
| Fixed Query (`concept` / `bg`) | `same_pose_same_bg` | `same_pose_diff_bg` | `diff_pose_same_bg` | `diff_pose_diff_bg` | `same_pose_diff_bg - diff_pose_same_bg` | `color_neutralized_margin` *(spsb - max(dpsb, dpdb))* | Top-1 (`exact_match`) |
|---|---:|---:|---:|---:|---:|---:|---|
| `p2_img_arabesque_studio` | `0.953775` | `0.878050` | `0.921028` | `0.852806` | **`-0.042979`** | `+0.032747` | `p2_vid_arabesque_studio_cfr` (`true`) |
| `p2_img_arabesque_stage` | `0.949209` | `0.885187` | `0.917403` | `0.862963` | **`-0.032216`** | `+0.031806` | `p2_vid_arabesque_stage_cfr` (`true`) |
| `p2_img_attitude_studio` | `0.949399` | `0.873219` | `0.931893` | `0.862845` | **`-0.058674`** | `+0.017506` | `p2_vid_attitude_studio_cfr` (`true`) |
| `p2_img_attitude_stage` | `0.946719` | `0.886108` | `0.936148` | `0.879812` | **`-0.050040`** | `+0.010571` | `p2_vid_attitude_stage_cfr` (`true`) |

#### B. Pre-Frozen Blinded Padded ROI 2×2 (`matched_query_2x2_padded_roi`, `padding_ratio = 0.15`)
| Fixed Query (`concept` / `bg`) | `same_pose_same_bg` | `same_pose_diff_bg` | `diff_pose_same_bg` | `diff_pose_diff_bg` | `same_pose_diff_bg - diff_pose_same_bg` | `color_neutralized_margin` *(spsb - max(dpsb, dpdb))* | ROI vs Full `same_pose_diff_bg - diff_pose_same_bg` Improvement | Top-1 Match / Exact Order Match |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `p2_img_arabesque_studio` | `0.965445` | `0.887299` | `0.913541` | `0.851593` | **`-0.026242`** | `+0.051904` | **`+0.016737`** | `top1=true`, `exact=true`, `top2=1.0` |
| `p2_img_arabesque_stage` | `0.959446` | `0.909907` | `0.920906` | `0.873059` | **`-0.010999`** | `+0.038541` | **`+0.021217`** | `top1=true`, `exact=true`, `top2=1.0` |
| `p2_img_attitude_studio` | `0.933356` | `0.865180` | `0.923365` | `0.865197` | **`-0.058185`** | `+0.009991` | **`+0.000489`** | `top1=true`, `exact=false` *(rank 3/4 tie-flip `0.865197` vs `0.865180`)*, `top2=1.0` |
| `p2_img_attitude_stage` | `0.947095` | `0.901884` | `0.938357` | `0.895630` | **`-0.036474`** | `+0.008737` | **`+0.013566`** | `top1=true`, `exact=true`, `top2=1.0` |

**Paired Cosine Shift (`blinded_roi_vs_full_frame_paired_cosine_shift` across all 16 query-candidate pairs):**
- `mean_shift = +0.004044`, `max_abs_shift = 0.024720` (`p2_img_arabesque_stage` vs `p2_vid_arabesque_studio_cfr`: `0.885187 -> 0.909907`, `+0.024720`).

**Key Matched-Query & ROI Findings (`MEASURED` Negative & Nuanced Results):**
1. **Negative Finding — Background Dominance Persists After Color & Container Neutralization:** Once RGB silhouette hue and CFR/VFR container confounders were eliminated, `matched_query_same_pose_diff_bg_minus_diff_pose_same_bg` was **strictly negative in `4/4` full-frame queries (`-0.032216` to `-0.058674`) and `4/4` padded-ROI queries (`-0.010999` to `-0.058185`)**. On zero-shot synthetic silhouettes, matching background consistently outranked matching pose when pose and background conflicted (`rank 2` was always `diff_pose_same_bg`, beating `same_pose_diff_bg` at `rank 3`—except `attitude_studio` ROI where `diff_pose_diff_bg` edged `same_pose_diff_bg` by `+0.000017` for rank 3 vs 4). Every query still achieved `4/4` `top1` on `same_pose_same_bg` (`color_neutralized_margin > 0` across all 8 evaluations).
2. **Positive/Nuanced ROI Finding — Padded ROI Mitigates Background Dominance in `4/4` Queries:** Pre-frozen padded `CropTransform` (`padding_ratio = 0.15`) reduced the background-over-pose deficit in **`4/4` queries** (`arabesque_studio`: `-0.042979 -> -0.026242`; `arabesque_stage`: `-0.032216 -> -0.010999`; `attitude_stage`: `-0.050040 -> -0.036474`; `attitude_studio`: `-0.058674 -> -0.058185`), while preserving **`4/4` `top1` match** and **`1.0` `top2` overlap**. For `arabesque`, ROI also sharpened `color_neutralized_margin` (`+0.032747 -> +0.051904` studio, `+0.031806 -> +0.038541` stage).

### 3.2 Container/Timebase Isolation (`CFR` vs. `VFR`, `matched_query_container_cfr_vs_vfr_delta`)

| Candidate Pair (`identical_source_frames_sha256 = true`) | `cos(CFR, VFR)` | `L2(CFR, VFR)` | Per-Query `cos_cfr - cos_vfr` Range Across All 4 Queries |
|---|---:|---:|---|
| `p2_vid_arabesque_stage_cfr` (`1/30`) vs `p2_vid_arabesque_stage_vfr` (`1/1000`) | **`0.996885`** | `0.078929` | `-0.003337` (`arabesque_stage`) to `+0.001058` (`attitude_stage`) |
| `p2_vid_attitude_stage_cfr` (`1/30`) vs `p2_vid_attitude_stage_vfr` (`1/1000`) | **`0.993872`** | `0.110710` | `-0.000044` (`attitude_stage`) to `+0.006874` (`arabesque_studio`) |

Even with mathematically identical source pixel frames (`identical_source_frames_sha256 = true`) and `add_timestamps = false`, H.264/MP4 (`cfr_30_mp4`) vs Matroska (`vfr_mkv`) re-encoding produced non-zero embedding deltas (`cos = 0.993872–0.996885`, per-query score delta up to `0.006874`), confirming that container/compression differences were a real confounder in Lane B's mixed-container `O05` pool.

### 3.3 Mandatory MediaPipe Boundary Disclaimer (`p2_o05_o11_results.json`)

- **`mediapipe_detector_accuracy_tested = false`** (`absence_claim_permitted = false`, `performer_identity_established = false`).
- **Explicit Boundary:** Synthetic/manual `CropTransform` ROI rectangles test **EG2 ROI representation sensitivity ONLY** and **do NOT test, measure, or imply MediaPipe Pose Landmarker detector accuracy**.
- The spike `wp4-capability.md` finding that MediaPipe Pose Landmarker Lite v1 detected `60/60` poses on bright studio footage vs **`0/60` on dark-stage footage** remains **unmitigated** (`NOT_OBSERVED` on real stage media in this probe). Therefore, any real-archive ROI pipeline cannot assume dark-stage MediaPipe bounding boxes will exist and must fall back cleanly to full-frame representation without treating missed detections as pose absence.

---

## 4. Evidence-Based Recommendations (`Deliverable 4`)

### 4.1 Mixed-Modality Retrieval (`O09`)

1. **Do NOT ship single-vector interleaving (`"{text} <|image|>"` or `"<|image|> {text}"`) or uncalibrated `0.5/0.5` late fusion as a scene/attribute override mechanism.** P1 proved (`MEASURED`) that although text tokens are present (`14` distinct `input_ids_sha256`, `delta_cos = 0.048152–0.091278`), neither interleaved single-vector prompts nor `0.5/0.5` `calibrated_late_fuse` flipped top-1 under contradictory scene overrides (`0/8` interleaved, `0/4` late-fuse).
2. **Preserve `SingleVectorInterleavingRejectedError` as the default fail-closed guard** in `integration_candidates.py` and keep `prompt_name=None` routed cleanly away from `SentenceTransformer.encode_query` (preventing silent `"query"` prefix leakage).
3. **Future Authorized Work Paths (Gated on `O22` Real Judgments):**
   - Investigate **asymmetric / calibrated late fusion** (`calibrated_late_fuse` with `val`-tuned weights and score-scale normalization/z-scoring rather than raw cosine mixing, since image-to-video cosines `[0.84, 0.96]` and text-to-video cosines `[0.55, 0.65]` have mismatched dynamic ranges).
   - Investigate **query-dependent modality gating or separate visual/text indexes + hard attribute/lexical filtering** (`LexicalSidecarIndex` / `rrf_fuse` or `conjunctive_threshold_gated` over normalized visual and text/metadata arms) when text specifies scene/costume constraints that contradict a visual reference.
   - Keep `google/embeddinggemma-2` mixed-modality capability open for future adapted/fine-tuned or alternative prompt templates (per the scoped negative-result rule).

### 4.2 Visual Reference & ROI Representation (`O05` / `O11`)

1. **Pair Full-Frame + Pre-Frozen Padded `CropTransform` (`padding_ratio >= 0.15`) on `SOURCE_PTS` — Never Replace Full-Frame Exclusively:** P2 proved (`MEASURED`) that padded ROI mitigated background-over-pose dominance in `4/4` matched queries while preserving `4/4` top-1 agreement. However, tight crops alone cannot capture floor contact, barre, or partner/ensemble context (`O11` boundary), and aspect-ratio shifts alter processor soft-token counts (`256 -> 266` observed on `attitude_derriere` crops).
2. **Require Container & Timebase Provenance / Normalization (`SOURCE_PTS` + codec parity) in Evaluation Pools:** Because `CFR` MP4 vs `VFR` MKV on identical source pixels shifted scores up to `0.006874` (`cos = 0.993872`), matched visual benchmarks must control container/codec alongside `TemporalCoordinate(time_domain="SOURCE_PTS")`.
3. **Never Assume MediaPipe Dark-Stage Detector Viability:** Because `0/60` dark-stage detection in spike `wp4-capability.md` remains unmitigated and P2 used synthetic boxes (`mediapipe_detector_accuracy_tested = false`), any future M3 ROI intake must use graceful full-frame fallback (`absence_claim_permitted = false`, `performer_identity_established = false`) and validate detector recall separately on real dark-stage `O22` footage before coupling MediaPipe to retrieval.
4. **Prioritize Contrastive Fine-Tuning (`FT1` / `O08`, after `Stage 1A/1B`) for Background-Invariant Pose Similarity:** Zero-shot `EG2` remained background-dominated (`-0.011` to `-0.059`) even after grayscale silhouette neutralization and ROI cropping, confirming that domain adaptation (`FT1`) or frozen-vector reranking (`R0` on `O22` data) is needed to make pose outweigh lighting/background.
