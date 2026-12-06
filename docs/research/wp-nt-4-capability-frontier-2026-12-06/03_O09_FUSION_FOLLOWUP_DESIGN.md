# `O09` Constraint-Aware Fusion Reconciliation & Follow-Up Experiment Design

**Date:** 2026-12-06  
**Opportunity ID:** `O09` (Mixed-Modality Queries & Attribute Constraints)  
**Work Package / Lane:** `WP-NT-4` Lane C (Planning & Design Only)  
**Current Execution Status:** **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** *(O09 preserved as pending; zero real-model inference, zero MPS execution, zero tuning on `test`, zero `src/` or `experiments/` edits in this planning cycle)*  
**Primary Authoritative Anchors:**
- `docs/research/eg2-multimodal-research-2026-12-04/12_M2_LANE_B_FEASIBILITY_REPORT.md` (§7, §11.1)
- `docs/research/eg2-multimodal-research-2026-12-04/16_LANE_C_MULTIMODAL_RECONCILIATION_AND_PROBES.md` (§1, §2, §5.1)
- `docs/research/eg2-multimodal-research-2026-12-04/19_PROBES_P1_P2_RESULTS_AND_RECOMMENDATIONS.md` (§1, §2, §4.1)
- `docs/research/eg2-multimodal-research-2026-12-04/20_STAGE_1A_READINESS_AND_OWNER_DECISIONS.md` (§1, §4)
- `experiments/eg2_research/{integration_candidates.py,baselines.py,contracts.py,eval_harness.py,probe_p1_p2_runner.py}` (on `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5` and `dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686`)
- `docs/superpowers/specs/2026-12-05-dataset-workbench-and-non-training-eg2-design.md` (Deliverables 4, 5, 8)
- `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md` (2026-12-01 AI-first MCP retrieval product scope)

> **Epistemic, Path & Authority Discipline:**  
> 1. Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) and keeps `NOT_OBSERVED` strictly as an availability/status marker—never an evidence class.  
> 2. Preserves source-native `SOURCE_PTS` rational timebases (`Fraction`), immutable media, and non-editing discovery scope (semantic timestamps are never cut/edit boundaries).  
> 3. **Non-Repetition Guarantee:** Completed `M2` Lane B and Probes `P1`/`P2` are preserved verbatim and **not repeated**.  
> 4. **Blocker Record:** Because synthetic probes have exhausted synthetic fusion signal and neither `Stage 1A` (`test`-only) nor `FT1-SILVER` `eval_only` provides a `val` calibration split or compound labeled queries, `O09` empirical calibration and efficacy evaluation are explicitly recorded as **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`**.  
> 5. **Pre-Implementation Base-Branch Reconciliation:** Active `independent_capability_frontier@92788977033515770c58444592dbcc65fde31ae6` matches `main@92788977` and does **not** contain `experiments/eg2_research/`. Any future authorized `O09` code or offline unit-contract work must first reconcile onto `embeddinggemma2_multimodal_research@38fb035e` (or preferably `dataset_workbench_research@ddc591f7` for `required_splits` support) without modifying `experiments/dataset_workbench/*`, `src/vip_fvs/*`, `apps/`, or `codex/*`.

---

## 1. Preserved P1 Mixed-Modality Reconciliation (No Repetition of P1/P2)

### 1.1 Exact Reconciled Findings from Lane B (`O09`) and Probe `P1`

Lane B (`12_M2_LANE_B_FEASIBILITY_REPORT.md` §7 & §11.1) and Probe `P1` (`19_PROBES_P1_P2_RESULTS_AND_RECOMMENDATIONS.md` §2) established the exact empirical boundary of zero-shot `google/embeddinggemma-2` (`BF16`, `LOCAL_MPS`, `140` video soft tokens, `add_timestamps=False`) on compound image+text constraint-override queries:

1. **Genuine Text Tokenization & Embedding Sensitivity Were Verified (`MEASURED`):**
   - Across `31` P1 inputs, `14` distinct `input_ids_sha256` digests were recorded (`all_prompt_or_text_have_positive_text_tokens = true`), and `image_soft_token_count = 256` on `224x224` frames (differing from the `280` config ceiling).
   - Interleaved vectors shifted well away from `image_only` (`cos(interleaved, image_only) = 0.812137–0.861987` in P1; `0.828407–0.891150` in Lane B) and responded to descriptive vs. contradictory text changes well above the `0.0` `BF16` repeatability floor (`delta_cos(desc - contra) = 0.048152–0.091278`).
   - Prompt routing (`prompt_name="Retrieval-query"` vs `None`) was verified (`text_only_prompt_routing_differs = true`: `"task: search result | query: "` -> `12` tokens vs `5` tokens), confirming `Arm 5` (`"{text} <|image|>"` + `"Retrieval-query"`) achieved the strongest text sensitivity (`delta_cos = 0.091278` studio / `0.063362` stage) yet still failed retrieval override.

2. **`0/8` Single-Vector Interleaved Constraint-Override Failure (`MEASURED`):**
   - On contradictory scene-override cases (`Case A`: `p1_img_arabesque_studio` + `"dark stage background"` -> target `p1_vid_arabesque_stage_cfr`; `Case B`: `p1_img_arabesque_stage` + `"bright studio background"` -> target `p1_vid_arabesque_studio_cfr`), **all 8 tested interleaved evaluations failed (`0/8` `target_is_top1 = false`)**:
     - `Arm 4` (`"{text} <|image|>"`, `prompt_name=None`): Case A `-0.001930`, Case B `-0.044764`.
     - `Arm 5` (`"{text} <|image|>"`, `prompt_name="Retrieval-query"`): Case A `-0.003458`, Case B `-0.052122`.
     - `Arm 6` (`"<|image|> {text}"`, `prompt_name=None`): Case A `-0.004422`, Case B `-0.038521`.
     - Auxiliary `Arm 8` (`"<|image|> {text}"`, `prompt_name="Retrieval-query"`): Case A `-0.004955`, Case B `-0.048365`.

3. **`0/4` Uncalibrated `0.5/0.5` Raw `calibrated_late_fuse` Failure & Dynamic-Range Mismatch (`MEASURED`):**
   - Running `calibrated_late_fuse` with raw `0.5 / 0.5` weights (under both `compensatory_weighted_ranking` and `conjunctive_threshold_gated` with `min=0.0`, `conjunctive_filter_mode="demote"`) also failed **`0/4`** override cases (`Case A`: `-0.004136`, `0.753834 - 0.757971`; `Case B`: `-0.022867`, `0.742939 - 0.765806`).
   - **Root Mathematical Cause (Dynamic-Range & Margin Asymmetry):**
     - **Visual arm (`image_only_no_prompt`):** Cosine similarities cluster tightly in **`[0.837, 0.955]`** with strong opposing visual gaps (**`-0.053594`** on Case A: `0.901371 - 0.954965`; **`-0.047064`** on Case B: `0.902236 - 0.949300`).
     - **Text arm (`text_only_retrieval_query`):** Cosine similarities live in a markedly lower, compressed range (**`[0.561, 0.648]`** across RQ/NP text controls; RQ specifically `[0.560976, 0.606297]` on Case A and `[0.582313, 0.583643]` on Case B). While `"dark stage background"` produced a strong `+0.045321` text margin on Case A, `"bright studio background"` on Case B produced only **`+0.001330`** spread (`0.583643 - 0.582313`) and ranked `p1_vid_retire_stage_cfr` (`0.585603`) above `p1_vid_arabesque_studio_cfr` (`0.583643`).
     - Consequently, raw `0.5/0.5` averaging simply halved the visual penalty (`-0.047064 -> -0.022867` on Case B) without ever overcoming the visual anchor or correcting weak text arm discrimination.

4. **Preserved Guards & Scoped Negative-Result Rule:**
   - Retain `SingleVectorInterleavingRejectedError` in `experiments/eg2_research/integration_candidates.py` as the default fail-closed guard against zero-shot single-vector interleaving (`"{text} <|image|>"` / `"<|image|> {text}"`).
   - Retain explicit `prompt_name=None` routing away from `SentenceTransformer.encode_query` to prevent silent `"query"` prefix leakage.
   - Preserve the `p1_o09_results.json:scoped_negative_result_rule`: P1 rejects only the tested zero-shot single-vector templates and uncalibrated raw `0.5/0.5` linear late fusion on the synthetic pool; it does **not** permanently foreclose calibrated/normalized multi-arm fusion, structured attribute constraints, or future fine-tuned (`FT1`/`FT2`) conditioning.
   - **P1/P2 will NOT be repeated.** All follow-up work builds strictly on separate visual, textual/lexical, and constraint-aware fusion mechanisms.

---

## 2. Exact Code Audit of `experiments/eg2_research/integration_candidates.py`

Direct line-level inspection of `experiments/eg2_research/integration_candidates.py` (`CalibratedFusionConfig` lines 583–654, `CalibratedFusionHit` lines 656–676, `_evaluate_text_arm_gating` lines 678–701, `_scale_safe_missing_penalty` lines 703–713, `calibrated_late_fuse` lines 715–856, and `CandidateRetrievalAdapter._execute_compound_late_fusion` lines 1592–1707) confirms both the already-hardened invariants and four concrete remaining architectural gaps.

### 2.1 Already Hardened Invariants (Preserve Verbatim)

| Component / Symbol | Verified Behavior in `integration_candidates.py` | Regression Guard |
|---|---|---|
| **Calibration Provenance Guard** | `CalibratedFusionConfig` defaults `is_empirically_calibrated=False`, `calibration_status="UNVALIDATED_HEURISTIC_DEFAULT"` and raises `INVALID_CALIBRATION_PROVENANCE` if `is_empirically_calibrated=True` is paired with the default status (lines 608–610, 650–653). Propagated onto every `CalibratedFusionHit` and `CandidateRetrievalResult.provenance`. | `test_uncalibrated_heuristic_defaults_explicitly_marked` |
| **Degenerate Flat-Text Gating** | `_evaluate_text_arm_gating` enforces `gate_constant_text: bool = True` (`CONSTANT_TEXT_SPREAD` when `len(txt_vals) > 1 and spread_txt <= 0.0`), `EMPTY_TEXT_ARM`, `BELOW_MIN_TEXT_TOP_SCORE`, `BELOW_MIN_TEXT_SCORE_SPREAD`, and exposes `DEFAULT_THRESHOLDS_NO_MAGNITUDE_GATE` when `(-1.0, 0.0)` defaults provide no magnitude gate (lines 678–700). | `test_constant_text_arm_gated_out_and_default_threshold_non_protection_exposed` |
| **Scale-Safe Missing Candidate Policy** | `missing_candidate_policy` supports `"arm_min_penalty"` (`_scale_safe_missing_penalty` using `min(math.nextafter(base, -math.inf), base - max(1e-6, abs(base) * 1e-6))` with `base = min(0.0, min_val)`), `"require_intersection"`, and `"zero_legacy"`. Active-arm filtering prevents gated or zero-weight arms from injecting orphans or fabricating `0.0` above negative scores (lines 703–808). | `test_negative_scores_and_gated_or_zero_weight_arms_never_fabricate_zero` |
| **Strategy & Semantics Separation** | Supports `strategy` in `("calibrated_score", "linear_weighted", "weighted_rrf")` with `rrf_k=60` and intersection parity; supports `fusion_semantics` in `("compensatory_weighted_ranking", "conjunctive_threshold_gated")` with `conjunctive_filter_mode` (`"exclude"` vs `"demote"`) and per-hit `conjunctive_satisfied` provenance (lines 597–645, 776–855). | `test_require_intersection_and_linear_weighted_vs_rrf_parity`, `test_conjunctive_threshold_gated_distinguishes_compensatory_ranking` |

### 2.2 Four Verified Remaining Gaps Requiring Follow-Up Design

| # | Gap Location | Observed Code Behavior | Concrete Impact on `O09` |
|---|---|---|---|
| **1** | **No Per-Query Score Normalization** (`calibrated_late_fuse`, lines 786–803) | `s_img = img_clean[cid]` and `s_txt = txt_clean[cid]` blend **raw unscaled cosine similarities** (`w_img * s_img + w_txt * s_txt`). | Leaves P1's `[0.837, 0.955]` visual vs `[0.561, 0.648]` text scale & variance mismatch unresolved; the higher-mean/higher-spread arm dominates linear blending regardless of nominal weights. |
| **2** | **Static Query-Independent Weights** (`CalibratedFusionConfig`, lines 595–596; `_execute_compound_late_fusion`, lines 1604–1608) | Fixed `image_weight=0.70` and `text_weight=0.30` apply identically to reinforcing queries (pose + confirming description) and overriding queries (pose + contradicting scene/costume/attribute constraint). | Cannot up-weight the text/constraint arm on `OVERRIDE_ATTRIBUTE` / `SCENE_CONSTRAINT` queries or down-weight an uninformative arm when spread/entropy collapses. |
| **3** | **Hardcoded `dense_only_no_lexical_metadata` & No Attribute Decomposition** (`_execute_compound_late_fusion`, lines 1609, 1640–1642, 1688) | `_execute_compound_late_fusion` calls `expand_query_variants(...)` (recording `expansion`) **but** then embeds only `[cand_query.text]`, **never calls `self._search_lexical(...)`**, never decomposes explicit attribute constraints (scene, costume, prop, count/ensemble), and hardcodes `lexical_fallback_mode="dense_only_no_lexical_metadata"` (line 1688). | Compound queries lose `B1`'s `+0.6643` MRR lexical/alias signal (`LexicalSidecarIndex` FTS5 + `BALLET_ALIAS_TABLE`) and cannot execute deterministic attribute or lexical constraint checks. |
| **4** | **No `UNKNOWN` / `NOT_OBSERVED` Attribute Semantics in Conjunctive Gating** (`calibrated_late_fuse`, lines 810–831) | `conjunctive_threshold_gated` evaluates only `has_both` and numeric thresholds (`img_clean[cid] >= min_img`, `txt_clean[cid] >= min_txt`), setting `conjunctive_satisfied` strictly to `True` or `False`. | Absent metadata or unobserved attribute state cannot be represented as `UNKNOWN` (`NOT_OBSERVED`); missing evidence is silently coerced into constraint failure (`False`), violating VIP's strict `UNKNOWN != IRRELEVANT` invariant. |

---

## 3. Smallest Credible 6-Arm Follow-Up Comparison Design

All six arms operate over the **exact same candidate pool** (`CandidateRecord[]` verified via `SpaceBinding` isolation and 6-axis `assert_reference_query_source_disjoint` / `validate_group_disjoint_splits`), identical query splits, and identical evaluation entrypoint (`eval_harness.evaluate_arm_rankings(..., query_group_ids=...)` + `paired_group_bootstrap_ci`).

### 3.1 Six-Arm Comparison Matrix

| Arm ID | Modality & Retrieval Path | Score Scaling / Rank Mechanism | Weighting & Constraint Semantics | Role in Comparison |
|---|---|---|---|---|
| **`A0_image_only`** | Visual reference dense cosine (`O05` via `_embed_image_ref`) | Raw cosine (rank invariant) | Visual only (`1.0 / 0.0`) | Visual reference anchor (captures pose + visual setting bias). |
| **`A1_text_b1`** | Textual `B1` (`expand_query_variants <= 4` + dense variants + `LexicalSidecarIndex` FTS5 + `rrf_fuse(k=60)`) | RRF over active dense + FTS5 variants (dense-only fallback when metadata absent) | Text + lexical only (`0.0 / 1.0`) | Non-training lexical/semantic text anchor (fixes Gap #3 baseline). |
| **`A2_raw_linear_fuse`** | Separate visual (`A0`) + raw text dense (`_embed_texts([text])[0]`) | None (raw cosines, `arm_min_penalty`) | Static `0.70 / 0.30` compensatory (`CalibratedFusionConfig` default) | Legacy unnormalized baseline comparator (quantifies scale-mismatch failure). |
| **`A3_norm_linear_fuse`** | Separate visual (`A0`) + `A1` text/lexical arm | **Within-query score normalization** (`z-score` vs `min-max` ablated strictly on `val`) **before** `arm_min_penalty` | `val`-calibrated static weights `(w_img, w_txt)` compensatory | Isolates pure score-normalization + `B1` text arm lift without query routing or hard gating. |
| **`A4_weighted_rrf`** | Separate visual (`A0`) + `A1` text/lexical arm | Rank-based `weighted_rrf` (`rrf_k=60`, scale-free) | `val`-calibrated static arm weights `(w_img, w_txt)` compensatory | Tests whether scale-invariant rank fusion matches or beats score normalization (`A3`). |
| **`A5_query_dep_conjunctive`** | Separate visual (`A0`) + `A1` text/lexical arm + deterministic structured attribute matcher | Dual-scale: within-query normalized (`z-score` / `val`-selected) for **ranking**, **absolute / `val`-calibrated scales** for **conjunctive thresholds & abstention** | Deterministic query intent/constraint classifier (`REINFORCE`, `OVERRIDE_ATTRIBUTE`, `SCENE_CONSTRAINT`) -> query-dependent `(w_img, w_txt)` + **hard attribute / conjunctive gating** (`exclude` vs `demote_uncertain`) | Target `O09` architecture: tests query-dependent weighting + hard constraint satisfaction + explicit `UNKNOWN` abstention vs compensatory soft fusion (`A3`/`A4`). |

---

### 3.2 Score Normalization Specification (`A3` & `A5` Ranking Path)

Within-query normalization resolves `[0.84, 0.96]` vs. `[0.55, 0.65]` dynamic-range mismatch while preserving deterministic, finite, scale-safe handling of absent candidates:

1. **Order of Operations (Critical Invariant):**
   $$\text{Observed Scores } S_a = \{s_a(c) : c \in \mathcal{C}_a\} \xrightarrow{\text{normalize\_arm}(S_a)} \tilde{S}_a \xrightarrow{\text{apply missing policy}} \text{fused\_score}(c)$$
   Normalization (`z-score` or `min-max`) MUST run **strictly over the observed scores $S_a$ of an active arm BEFORE** computing `_scale_safe_missing_penalty` (`arm_min_penalty`). If `arm_min_penalty` were injected before normalization, an arbitrarily negative sentinel would stretch the denominator ($\sigma_a$ or $\max - \min$) and compress all observed candidates toward `1.0`.
2. **Candidate Normalization Modes (Ablated Strictly on `val`):**
   - **Within-Query `z-score`:**
     $$\tilde{s}_a(c) = \frac{s_a(c) - \mu_a}{\sigma_a}, \quad \mu_a = \frac{1}{|\mathcal{C}_a|} \sum_{c \in \mathcal{C}_a} s_a(c), \quad \sigma_a = \sqrt{\frac{1}{|\mathcal{C}_a|} \sum_{c \in \mathcal{C}_a} (s_a(c) - \mu_a)^2}$$
   - **Within-Query `min-max` (Ranking Only):**
     $$\tilde{s}_a(c) = \frac{s_a(c) - \min(\mathcal{C}_a)}{\max(\mathcal{C}_a) - \min(\mathcal{C}_a)}$$
3. **Degenerate-Arm Guards (`N <= 1`, `std <= eps`, `span <= eps`):**
   - Let $\epsilon_{\text{norm}} = 10^{-8}$.
   - If $|\mathcal{C}_a| == 0$: arm is gated out (`EMPTY_ARM`, active weight `0.0`).
   - If $|\mathcal{C}_a| == 1$: because `integration_candidates.py:696` checks `len(txt_vals) > 1 and spread_txt <= 0.0`, a single-candidate pool ($|\mathcal{C}_a| == 1$) is **already** retained even with `gate_constant_text=True`. Map $\tilde{s}_a(c) = 0.0$ cleanly (`DEGENERATE_SINGLE_ITEM_ZERO_SHIFT`) rather than dividing by zero, and never emit `NaN`/`Inf`.
   - Symmetric flat-arm handling for **both** text (`gate_constant_text`) and image (`gate_constant_image` / `gate_constant_arm`) when $|\mathcal{C}_a| > 1$ and $\text{span}_a = \max(\mathcal{C}_a) - \min(\mathcal{C}_a) \le \epsilon_{\text{norm}}$ (or $\sigma_a \le \epsilon_{\text{norm}}$):
     - When `gate_constant_arm=True` (default), the flat multi-item arm carries zero discriminative information and is gated out (`CONSTANT_TEXT_SPREAD` / `CONSTANT_IMAGE_SPREAD`), falling back cleanly to the remaining active arm; if **both** arms are flat/gated, `calibrated_late_fuse` returns `[]` (`integration_candidates.py:761`).
     - When `gate_constant_arm=False`, map all flat multi-item arm scores to `0.0` (`DEGENERATE_FLAT_ARM_ZERO_SHIFT`, matching $N=1$) to prevent `0/0` `NaN`.
4. **Post-Normalization Missing Penalty & `zero_legacy` Prohibition:**
   - Re-apply `_scale_safe_missing_penalty(\tilde{S}_a)` on the **normalized** observed map $\tilde{S}_a$ so any candidate missing from one arm under `"arm_min_penalty"` receives a strictly lower score than every observed candidate in that arm, preserving finite ordering.
   - **Hard Guard:** Explicitly **forbid `missing_candidate_policy="zero_legacy"` whenever `score_normalization != "none"`** (fail closed with `ValueError`), because `z-score` or `0.0`-shifted observed scores can be $\le 0.0$, which would let fabricated `0.0` missing values outrank valid observed candidates.

---

### 3.3 Critical Normalization Separation (`A5` Conjunctive Thresholds & Abstention)

**Hard Architectural Rule:** Within-query `min-max` (and pure within-query `z-score` alone) **MUST NEVER** be used to evaluate `A5` conjunctive thresholds (`conjunctive_min_image_score`, `conjunctive_min_text_score`) or abstention triggers.

- **Mathematical Failure Mode of Within-Query `min-max` Thresholding:**
  - Consider an **all-irrelevant** pool where every candidate text cosine lies in `[0.42, 0.45]`. Within-query `min-max` assigns the top irrelevant candidate $\tilde{s}_{\text{txt}} = 1.0$, falsely passing any `conjunctive_min_text_score <= 1.0` gate!
  - Conversely, consider an **all-matching** pool where every candidate matches the scene constraint (`[0.64, 0.68]`). Within-query `min-max` assigns the lowest matching candidate $\tilde{s}_{\text{txt}} = 0.0$, falsely failing the conjunctive gate!
- **Required Dual-Scale Architecture for `A5`:**
  1. **Ranking Scale ($\tilde{s}_a$):** Uses the `val`-selected within-query normalized score (`z-score` or `min-max`) for relative soft ordering *among candidates that satisfy constraints*.
  2. **Gate / Threshold Scale ($s_a^{\text{abs}}$):** Evaluates `conjunctive_min_image_score`, `conjunctive_min_text_score`, and weak-arm abstention (`min_text_top_score`, `min_text_score_spread`) strictly on **absolute/corpus-anchored or `val`-calibrated scales**:
     - Either raw/calibrated cosine thresholds fitted on `val` for a fixed `SpaceBinding` (`space_id`), **or**
     - **Corpus-anchored `val` reference statistics** ($\mu_{a,\text{val}}, \sigma_{a,\text{val}}$ frozen from `val` alongside `space_id` digest, mapping $s_a^{\text{abs}}(c) = (s_a(c) - \mu_{a,\text{val}}) / \sigma_{a,\text{val}}$) plus `val`-calibrated spread gates.
  - Because `SpaceBinding` (`space_id`) pins model, revision, dtype (`bfloat16`), and soft-token budget (`140`), `val`-calibrated absolute/corpus-anchored thresholds remain comparable across pools in the same `space_id` and immediately reject all-irrelevant pools.

---

### 3.4 Query-Dependent Weighting & Hard Attribute / Conjunctive Semantics (`A5`)

1. **Deterministic Intent & Constraint Classifier (Zero Runtime LLM Calls):**
   - Decomposes `cand_query.text` deterministically using `BALLET_ALIAS_TABLE` / `DomainProfile` concept families (`ballet_concept_ontology_v2.json` families: `static_pose`, `setting_garment`, `non_ballet`, `object`) and structured attribute lexicons (setting: `studio_de_danse`, `theatre`, `dark stage`, `bright studio`; garment/prop: `tutu`, `barre_practice`, `pointe`; count/ensemble: `solo`, `two figures`, `ensemble`):
     - **`REINFORCE`:** Text names the same pose/action family as the reference image without conflicting setting/garment/attribute modifiers -> visual-leaning weights `(w_img_reinforce, w_txt_reinforce)` tuned on `val` (e.g., search grid over `w_img in [0.55, 0.85]`).
     - **`SCENE_CONSTRAINT`:** Text introduces explicit setting, lighting, or ensemble constraints (`"dark stage"`, `"bright studio"`, `"theatre"`, `"barre"`, `"two figures"`) -> text/constraint-leaning weights `(w_img_scene, w_txt_scene)` tuned on `val` (e.g., `w_txt >= 0.50`) + `conjunctive_threshold_gated`.
     - **`OVERRIDE_ATTRIBUTE`:** Text specifies an explicit contradicting or fine-grained attribute/garment/setting predicate (`"tutu"`, `"stage"`, `"studio"`, `"costume"`) where a visual reference cannot compensate for constraint violation -> hard attribute filter (when observed) + text-dominant `conjunctive_threshold_gated` (`(w_img_override, w_txt_override)` tuned on `val`).
   - All classifier rules and lexicon tables are frozen as a versioned deterministic artifact (`constraint_classifier_sha256`) prior to `test` evaluation.

2. **Structured Attribute & Lexical Constraint Layer (Fixing Gap #3):**
   - Queries `LexicalSidecarIndex` (`_search_lexical`) across `expand_query_variants(cand_query.text, max_variants=max_variants)` whenever active lexical docs exist for `lexical_generation_id`, replacing the hardcoded `lexical_fallback_mode="dense_only_no_lexical_metadata"` in `_execute_compound_late_fusion` with true dynamic fallback provenance (`"hybrid_fts5_rrf"`, `"dense_only_no_lexical_hits"`, or `"dense_only_no_lexical_metadata"`).
   - Evaluates explicit structured attribute predicates (when candidate attribute sidecars or `metadata_text` exist) yielding a 3-valued predicate status per required constraint $k$:
     - **`MATCHED_PRESENT`** (verified attribute/lexical evidence satisfies constraint $k$)
     - **`CONTRADICTED_ABSENT`** (verified attribute evidence explicitly contradicts constraint $k$, e.g., `scene == "studio_de_danse"` when query requires `"theatre"` / `"dark stage"`)
     - **`UNKNOWN`** (`NOT_OBSERVED` — attribute metadata missing, occluded, or unjudged for candidate $c$)

3. **Hard Constraints vs. Compensatory Soft Fusion (`A5` vs `A3`/`A4`):**
   - **Compensatory Soft Fusion (`A3` / `A4`):** Allows high visual similarity (`0.95`) to compensate for a low text/constraint score (`0.56`). Useful on `REINFORCE` queries, but structurally vulnerable on `OVERRIDE_ATTRIBUTE` / `SCENE_CONSTRAINT` queries (as proved in P1).
   - **Hard Attribute + Conjunctive Threshold Gating (`A5`):**
     - Any candidate with `CONTRADICTED_ABSENT` on an explicit hard attribute fails the constraint gate (`conjunctive_satisfied = False`, excluded under `"exclude"` or ranked strictly below satisfied/unknown candidates under `"demote"`).
     - Remaining candidates must satisfy **both** absolute/`val`-calibrated arm gates ($s_{\text{img}}^{\text{abs}} \ge \tau_{\text{img}}$ and $s_{\text{txt}}^{\text{abs}} \ge \tau_{\text{txt}}$) to achieve `conjunctive_satisfied = True`.
     - Among `conjunctive_satisfied = True` candidates, ranking uses the `val`-calibrated query-dependent blend $\tilde{w}_{\text{img}}(q)\,\tilde{s}_{\text{img}}(c) + \tilde{w}_{\text{txt}}(q)\,\tilde{s}_{\text{txt}}(c)$.

---

### 3.5 Missing & Unknown Evidence Handling (Three Distinct States)

To satisfy `ORIGINAL_REQUEST.md` Lane C and VIP's strict `UNKNOWN != IRRELEVANT` invariant (`contracts.py` / `eval_harness.py`), fusion MUST keep three distinct missingness/uncertainty conditions strictly separated:

| Condition | Exact Trigger | Required System Behavior | Forbidden Behavior |
|---|---|---|---|
| **1. `ABSENT_FROM_ARM_POOL`** | Candidate $c$ appears in visual top-$K$ shortlist or lexical sidecar, but lacks an observed score in the other active arm (`cid not in arm_scores`). | Apply `missing_candidate_policy` (`"arm_min_penalty"` computed **post-normalization** on observed scores, or `"require_intersection"`). Record `image_score=None` / `text_score=None` in `CalibratedFusionHit`. | Never fabricate `0.0` (which outranks negative z-scores/scores); never normalize with penalty included. |
| **2. `UNKNOWN` / `NOT_OBSERVED` Attribute Evidence** | Required attribute field is absent, `evidence_status == "NOT_OBSERVED"`, or `relevance_state in ("UNKNOWN", "UNJUDGED")` (e.g., dark-stage MediaPipe `NO_DETECTION` or unannotated clip). | Set `attribute_gate_status = "UNKNOWN"` (`conjunctive_satisfied = None` or explicit `abstention_state = "ABSTAIN_UNKNOWN_ATTRIBUTE"`). Expose `"demote_uncertain"` (`MATCHED_PRESENT > UNKNOWN > CONTRADICTED_ABSENT`, with explicit uncertainty warning) strictly as an **additive extension** (`attribute_gate_mode` / additive `fusion_follow_up.py` contract), while under `"exclude"` abstaining from match/contradiction claims—preserving existing `CalibratedFusionConfig.conjunctive_filter_mode` (`"exclude" \| "demote"` at `integration_candidates.py:634`) and `test_lane_c_fusion_and_probes.py` assertions untouched. | **Never** coerce `UNKNOWN`/`NOT_OBSERVED` to `0.0` or `IRRELEVANT` (`CONTRADICTED_ABSENT`), and never treat missing detector output as performer/attribute absence. |
| **3. `CONSTANT_TEXT_SPREAD` / Weak-Arm Degradation** | Text arm has `len > 1` with `spread <= 0.0`, empty hits (`EMPTY_TEXT_ARM`), or `top_score` / `spread` below `val`-calibrated magnitude gates (`_evaluate_text_arm_gating`). | Gate out the uninformative arm (`text_arm_gated_out=True`, `gating_active=True`, explicit `text_gating_reason`), re-normalize remaining active arm weight to `1.0`, and emit explicit fallback/abstention flag when a hard `OVERRIDE_ATTRIBUTE` constraint loses its text/attribute arm. | Never silently blend flat or noisy text scores as if calibrated; never leave `gating_active=False` without exposing `DEFAULT_THRESHOLDS_NO_MAGNITUDE_GATE`. |

---

## 4. Strict `val`-Only Calibration Firewall & Exact Real-Data Dependencies

### 4.1 Three-Split Calibration & Evaluation Firewall (`CALIBRATION_LEAKAGE_FORBIDDEN`)

1. **`train` Split (Optional Frozen Head / Vocab Anchor Only):**
   - May be used only for `R0` (`FrozenVectorReranker`) fitting or corpus frequency/IDF statistics if applicable. Never used for `O09` hyperparameter selection if overlapping with `val`/`test`.
2. **`val` Split (Sole Permitted Tuning Surface):**
   - All `O09` free parameters—within-query normalization mode (`z-score` vs `min-max`), per-intent weights `(w_img, w_txt)` for `REINFORCE` / `SCENE_CONSTRAINT` / `OVERRIDE_ATTRIBUTE`, `A4` RRF weights, corpus-anchored $(\mu_{\text{val}}, \sigma_{\text{val}})$, weak-arm magnitude gates (`min_text_top_score`, `min_text_score_spread`), and absolute `A5` conjunctive thresholds (`conjunctive_min_image_score`, `conjunctive_min_text_score`)—MUST be selected **strictly on `val`**.
   - Selected parameters are frozen into an immutable JSON receipt with SHA-256 digest (`calibration_receipt_sha256`, `val_bundle_digest`, `val_split_digest`, `space_id`), transitioning `CalibratedFusionConfig` to `is_empirically_calibrated=True` and `calibration_status="VAL_CALIBRATED_O22"` (or `"VAL_CALIBRATED_SILVER_EXPLORATORY"` if calibrated on `FT1-SILVER` `three_split`).
3. **`test` Split (Single Held-Out Evaluation Pass):**
   - Verified 6-axis (or 7-axis with `dup_cluster_id`) group-disjoint from `train` and `val` via `contracts.validate_group_disjoint_splits`.
   - Frozen `A0`–`A5` configurations are evaluated **once** on `test` via `eval_harness.evaluate_arm_rankings(..., split="test", query_group_ids=verified_query_group_ids)` + `paired_group_bootstrap_ci` + `compare_arms`.
   - **Fail-Closed Rule (`CALIBRATION_LEAKAGE_FORBIDDEN`):** Tuning any weight, normalization mode, threshold, or classifier rule on `test` (or on any `eval_only` `test` bundle) invalidates `accepted_efficacy_claim` and must fail closed in code.

### 4.2 Exact Real-Data Dependencies & Why Current/Near-Term Bundles Do Not Unblock `O09`

| Dataset / Bundle Source | Split Topology | Label & Rights Tier | Can Calibrate `O09` (`val`)? | Can Confirm `O09` (`test`)? | Exact Reason / Gap |
|---|---|---|---|---|---|
| **Synthetic Lane B / P1 / P2 Fixtures** | Synthetic pool (`4–9` items) | `synthetic_only=True`, `human_gold_accepted=False` | **No** | **No** | Synthetic scale/pose signal is exhausted (`0/8`, `0/4`); unrepresentative cosine distributions. |
| **`Stage 1A` (`pilot_package/*`)** *(when Gate `G1` opens)* | `test`-only (`12–15` groups, `72–120` stills; `0` `train`, `0` `val`) | `human_gold_accepted=True` (`kappa >= 0.75`), single-concept static poses | **No** | **No** | **`0` `val` items** (cannot fit fusion weights/thresholds without `test` leakage) and **no compound `(ref + text constraint)` queries** (`test`-only exploratory single-concept image benchmark). |
| **`FT1-SILVER` `eval_only`** *(50–100 Owner images via `WP-NT-1`)* | `test`-only (`required_splits={"test"}`; `0` `val`) | `human_gold_accepted=False`, `dataset_tier="SILVER_EXPLORATORY"` | **No** | **No** | **`0` `val` items** and `human_gold_accepted=False`; `compare_arms` hard-fails `accepted_efficacy_claim=False`. |
| **`FT1-SILVER` `three_split`** *(future expanded silver)* | `train / val / test` (7-axis disjoint) | `human_gold_accepted=False`, `dataset_tier="SILVER_EXPLORATORY"` | **Exploratory Only** | **Exploratory Only** | Unblocks *exploratory* `O09` prototyping only if compound queries + attributes are annotated (`accepted_efficacy_claim=False`, `calibration_status="VAL_CALIBRATED_SILVER_EXPLORATORY"`). |
| **`O22` Real Labeled Compound-Query Pilot / Stage 1B** | `train / val / test` (6/7-axis disjoint) | `human_gold_accepted=True` (dual human + SME `kappa >= 0.75`, `alpha >= 0.75`), `rights_cleared=True`, `minors_excluded=True` | **Yes** (`val >= 10–15` groups) | **Yes** (`test >= 25–30` one-sided / `32–38` two-sided groups) | **Minimum confirmatory requirement:** Real labeled `(visual_ref, constraint_text)` compound queries spanning `REINFORCE`, `SCENE_CONSTRAINT`, and `OVERRIDE_ATTRIBUTE` with `STRICT`/`BROAD_ONLY`/`IRRELEVANT`/`UNKNOWN` judgments and attribute metadata. |

### 4.3 Explicit Blocker Record & Permitted Offline Preparation

- **Formal Blocker Status:** **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** — `O09` empirical calibration and `A0`–`A5` efficacy evaluation remain **pending** and **must not** be activated on synthetic fixtures, `Stage 1A` `test`-only bundles, or `FT1-SILVER` `eval_only` bundles.
- **Permitted Optional Near-Term Work (Zero MPS, Zero Tuning):** After mandatory §2.3 base-branch reconciliation (`38fb035e` / `ddc591f7`), optional offline pure-Python/NumPy unit-contract work in `experiments/eg2_research/integration_candidates.py` and `tests/eg2_research/` may implement and test:
  1. Within-query `z-score` and `min-max` normalization math (strictly pre-`arm_min_penalty`, with `N <= 1` / `std <= eps` / `span <= eps` guards);
  2. Dual-scale separation enforcing that conjunctive thresholds reject within-query `min-max` inputs;
  3. Deterministic intent/constraint routing (`REINFORCE` / `SCENE_CONSTRAINT` / `OVERRIDE_ATTRIBUTE`), `_search_lexical` wiring inside `_execute_compound_late_fusion` (removing the hardcoded `dense_only_no_lexical_metadata` bypass when `LexicalSidecarIndex` is present), and 3-valued `UNKNOWN`/`NOT_OBSERVED` attribute abstention;
  4. `CALIBRATION_LEAKAGE_FORBIDDEN` firewall assertions ensuring `is_empirically_calibrated=False` remains enforced on all uncalibrated defaults and synthetic unit tests (`0` MPS inputs, `0` real media).

---

## 5. Hard Ceilings (When Unblocked), Acceptance Criteria, Failure Conditions, Stopping Rules & Six-Cycle Summary

### 5.1 Hard Ceilings (Split Between Offline Unit Contracts Now vs. Future Unblocked `O09`)

| Regime | Status | Compute / Input Ceiling | Disk / Runtime Ceiling | Integrity & Firewall Ceiling |
|---|---|---|---|---|
| **Offline Math & Contract Unit Tests** *(Optional Track 1)* | Ready post-base-reconciliation | **`0` MPS inputs**, **`0.0 s` MPS**, synthetic score dicts only | `< 1 MiB` test receipts | `is_empirically_calibrated=False`, zero `import torch`/`transformers`/`sentence_transformers`, zero edits outside `eg2_research` |
| **Future Unblocked `O09` Calibration + `test` Eval** *(Track 2)* | **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** | `<= 1` cached vector pass per candidate/query (`LOCAL_MPS` `BF16` `140t` `add_timestamps=False`, `HF_HUB_OFFLINE=1`); pure-NumPy/CPU grid search over `val` (`<= 300 s` CPU) | `<= 256 MiB` cached vectors + receipts; `0` weight updates | `model.safetensors` pre/post SHA-256 unchanged; frozen SHA-256 `val` receipt before single `test` evaluation; `6/7`-axis split isolation |

### 5.2 Acceptance Criteria, Failure Conditions & Stopping Rules

- **Offline Unit-Contract Acceptance Criteria (Optional Pre-Unblock):**
  1. Normalization runs strictly before `_scale_safe_missing_penalty`; `N=0`, `N=1`, and constant-spread arms never yield `NaN`/`Inf` or `0.0` fabrication.
  2. Attempting to pass within-query `min-max` scores into `conjunctive_threshold_gated` thresholds raises a fail-closed contract error (`CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE`).
  3. `UNKNOWN` / `NOT_OBSERVED` attribute states never collapse to `CONTRADICTED_ABSENT` (`IRRELEVANT`) or `0.0`.
  4. `_execute_compound_late_fusion` queries `LexicalSidecarIndex` when populated and updates `lexical_fallback_mode` dynamically rather than hardcoding `"dense_only_no_lexical_metadata"`.
  5. Supplying `split="test"` or `eval_only` bundles to calibration routines raises `CALIBRATION_LEAKAGE_FORBIDDEN`.
- **Future Real-Data `O09` Acceptance Criteria (Once `O22` Unblocks):**
  1. Best `val`-frozen fusion arm (`A3`, `A4`, or `A5`) beats **both** single-modality baselines (`A0_image_only`, `A1_text_b1`) and unnormalized `A2_raw_linear_fuse` on held-out `test` strict `P@5` and `MRR`, with positive paired cluster-bootstrap CI (`paired_group_bootstrap_ci.ci_low > 0.0` on confirmatory `O22` `n_groups >= 25–30`) and non-inferiority on `REINFORCE` and `broad_inclusive` slices.
  2. On `OVERRIDE_ATTRIBUTE` / `SCENE_CONSTRAINT` slices, `A5_query_dep_conjunctive` reduces `hard_negative_confusion_rate` relative to compensatory `A2`/`A3` without fabricating matches on `UNKNOWN` attributes.
- **Failure Conditions & Stopping Rules:**
  1. **Halt immediately** if any tuning/ablation touches `test`, if `validate_group_disjoint_splits` detects leakage across `train`/`val`/`test`, or if `human_gold_accepted=True` is claimed on silver/synthetic data.
  2. **Reject `A5` complexity if unmerited:** If on `O22` `val`/`test` `A5` fails to outperform simpler `A3_norm_linear_fuse` or `A4_weighted_rrf` on constraint slices—or if calibrated `text` arm noise still degrades `REINFORCE` queries despite gating—retain `A3`/`A4` with weak-arm gating rather than shipping brittle query routing.
  3. **Do not repeat P1/P2:** Under no circumstances re-run zero-shot single-vector interleaving (`SingleVectorInterleavingRejectedError`) or unnormalized `0.5/0.5` raw fusion as an `O09` candidate.

### 5.3 Six-Cycle Iterative Refinement Summary

| Cycle | Focus | Key Audit & Refinement Applied |
|---|---|---|
| **Cycle 1 — Authority & Scope** | `ORIGINAL_REQUEST.md`, `SPEC.md`, `20_*`, `2026-12-05` Workbench spec | Enforced docs-only boundary, preserved P1/P2 verbatim (`0/8`, `0/4`), locked `SingleVectorInterleavingRejectedError`, and recorded `O09` as `BLOCKED_PENDING_O22_REAL_LABELED_DATA` with `base@92788977 -> 38fb035e/ddc591f7` reconciliation noted. |
| **Cycle 2 — Technical Code Truth** | Direct audit of `integration_candidates.py` (`CalibratedFusionConfig`, `calibrated_late_fuse`, `_execute_compound_late_fusion`) & `baselines.py` | Verified exact hardened guards (`is_empirically_calibrated`, `gate_constant_text`, `_scale_safe_missing_penalty`, `weighted_rrf`, `conjunctive_threshold_gated`) and pinpointed all 4 remaining gaps (incl. line 1688 hardcoded `dense_only_no_lexical_metadata`). |
| **Cycle 3 — Experimental Validity & Confounders** | Normalization vs. thresholding & `val`/`test` firewall | Exposed and barred within-query `min-max` inside `A5` conjunctive thresholds (`all-irrelevant -> 1.0` / `all-matching -> 0.0` trap), mandated pre-penalty normalization, and enforced `CALIBRATION_LEAKAGE_FORBIDDEN` against `test` / `Stage 1A` / `FT1-SILVER eval_only`. |
| **Cycle 4 — Systems Scaling & Ceilings** | Offline unit-contract scope vs. unblocked compute | Separated `0`-MPS pure-NumPy contract tests (optional Track 1) from `O22`-gated `LOCAL_MPS` caching + `val` grid search (`<= 300 s` CPU, `0` weight updates). |
| **Cycle 5 — Epistemic & Data Blockers** | Evidence classes, `UNKNOWN` handling, `FT1-SILVER` vs `O22` | Separated `ABSENT_FROM_ARM_POOL` vs `UNKNOWN`/`NOT_OBSERVED` vs `CONSTANT_TEXT_SPREAD`; documented exact `val >= 10–15` + `test >= 25–30` `O22` requirements vs exploratory `FT1-SILVER three_split`. |
| **Cycle 6 — Cross-Deliverable Convergence** | Consistency with `04_*`, `05_*`, `07_*` | Aligned arm IDs (`A0`–`A5`), split requirements (`contracts.py` `required_splits` in `ddc591f7`), zero user-home path literals, and exact Track 1 vs. Track 2 placement. |
