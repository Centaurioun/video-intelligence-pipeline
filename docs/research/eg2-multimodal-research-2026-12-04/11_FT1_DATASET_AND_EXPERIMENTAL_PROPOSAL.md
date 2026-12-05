# FT1 Dataset Engineering & Experimental Execution Proposal

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research`  
**Status:** `PROPOSAL_ONLY_NOT_EXECUTED` *(Zero FT1 training executed; zero third-party media downloaded; Owner authorization required before data capture or training)*  
**Upstream Gate Prerequisite:** `FT0_PASS — COMPOSITE_EVIDENCE_WITH_POST_HOC_CHECKPOINT_VERIFICATION` (`08_FT0_TERMINAL_HANDOFF.md`)  
**Reconciled Reference Inputs:**
- `docs/research/eg2-multimodal-research-2026-12-04/05_R3_1_RECONCILIATION_AND_FT0_READINESS.md`
- `docs/research/eg2-multimodal-research-2026-12-04/08_FT0_TERMINAL_HANDOFF.md`
- `docs/research/eg2-multimodal-research-2026-12-04/09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md` & `dataset_suitability_register.json`
- `docs/research/eg2-multimodal-research-2026-12-04/10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` & `ballet_concept_ontology_v2.json`
- `experiments/eg2_research/{provenance,contracts,baselines,eval_harness,ft0_package,ft0_local_runner}.py`
- `docs/research/embeddinggemma2-cookbook-2026-12-01/FINE_TUNING_RESEARCH.md`

> **Evidence & Scope Discipline:** Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`); `NOT_OBSERVED` is an availability/status marker, never an evidence class or a negative result. `FT0` is terminally closed and proved 1-step synthetic image-triplet mechanics on `LOCAL_MPS` only; this document specifies the dataset, statistical power, predeclared thresholds, parameter ablations, rights gates, custody, and stop conditions required before any `FT1` training may be authorized.

---

## 1. Experimental Arms, Concept Scope & Semantic Space Isolation

All arms evaluate over the **identical frozen candidate pool, query set, and `test` split** (`dataset_digest` and `split_digest` locked in `contracts.DatasetValidationReport` and verified by `eval_harness.compare_arms`). Cross-space similarity comparison or raw vector averaging is **fail-closed** via `provenance.assert_query_candidate_compatible` and `provenance.assert_space_isolated`.

### 1.1 Controlled Concept Scope (`ballet_concept_ontology_v2.json`)

Per `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §3 and `FINE_TUNING_RESEARCH.md` §3, `FT1` is strictly bounded to **still-image static postures and visual/lexical controls** where `still_frame_sufficient = true`:

| Scope Role | Count | `concept_id`s | Evaluation & Labeling Rule |
|---|---|---|---|
| **FT1 Core Static Poses** (`FT1_STATIC_IMAGE`) | `6` | `arabesque`, `attitude_derriere`, `retire`, `plie`, `tendu`, `pointe_demi_pointe` | Primary strict-precision targets (`P@5(strict)`). Single still frame valid **only** when supporting leg, working-leg knee line, and foot-floor contact are unoccluded; otherwise `UNKNOWN` (`grade=None`). |
| **FT1 Broad-Scene, Shortcut & Disambiguation Controls** (`FT1_CONTROL`) | `10` | `studio_de_danse`, `theatre`, `tutu`, `barre_practice`, `danse_non_ballet`, `aucun_indice_de_ballet`, `arabesk_music`, `non_visible_inconnu`, `mouvement_ambigu`, `objet_non_identifie` | Measures broad-scene noninferiority (`studio_de_danse`, `theatre`), guards against costume/setting shortcuts (`tutu`, `barre_practice`), tests Turkish `arabesk` vs `arabesque` collision (`arabesk_music`), and preserves abstention. |
| **Excluded FT2 Dynamic Actions** (`FT2_DYNAMIC_VIDEO`) | `16` | `passe`, `demi_plie`, `grand_plie`, `degage`, `developpe`, `grand_battement`, `releve`, `pirouette`, `chaines`, `saute`, `grand_jete`, `assemble`, `pas_de_chat`, `sissonne`, `cabriole`, `port_de_bras` | **`still_frame_sufficient = false` — STRICTLY BARRED** from confirmed gold single-frame `FT1` labeling or `FT1` training positives (`passe` and `releve` mid-phase stills map to `mouvement_ambigu` / `UNKNOWN`). |

*(Gate before label freeze: `ballet_concept_ontology_v2.json` currently carries `expert_validation_status = "PENDING_BALLET_SME_REVIEW"` and must transition to SME-approved before supervised label freezing.)*

### 1.2 Experimental Arms (`baselines.BASELINE_COMPARISON_DESIGN` & `provenance.SpaceBinding`)

| Arm | `space_role` (`SpaceBinding`) | Training / Adaptation Mechanism | Archive Re-Embedding Required? | Admission & Isolation Invariants |
|---|---|---|---|---|
| **`B0`** *(Locked Baseline)* | `baseline_frozen` | Zero training. Frozen `google/embeddinggemma-2` (`revision = f9972ac22e696a105c482202646979e33e4b5a1e`, `model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`), `Retrieval-query` prompt (`'task: search result | query: '`). | `0` (original read-only index) | All 8 snapshot SHA-256 digests verified pre- and post-run; original index remains strictly read-only. |
| **`B1`** *(Terminology + FTS5 + RRF Baseline)* | `baseline_frozen` (dense `B0` + lexical sidecar) | Zero training. Bounded `baselines.expand_query_variants(query, max_variants=4)` (original, `canonical_fr`, `en_visual`, `tr_alias`; `vector_averaging_enabled=False`; emits `AMBIGUOUS_TERM` warnings for `arabesk` -> `arabesk music`) + `LexicalSidecarIndex` (SQLite FTS5 `unicode61`, `active=1` & `generation_id` isolated, zero fake-vector fallback) + `rrf_fuse(..., k=60)`. | `0` (reuses `B0` vectors + FTS5 sidecar over reviewed text metadata) | Identical candidates & split as `B0`; no vector averaging across language variants; deterministic tie-breaking. |
| **`R0`** *(Low-Cost Learned Control)* | `reranker_frozen_base` | `baselines.FrozenVectorReranker` (`requires_reembed_archive=False`), trained strictly on `train` `TripletRecord` interaction features (query-candidate cosine, elementwise MAD, optional bounded alias match indicators) over frozen `B0` vectors. | `0` (scores `B0` vectors without mutating base embeddings) | Explicitly labeled as a **learned** control (`training_mode="frozen_vector_pairwise_reranker"`), fitted on `train` only, tuned on `val` only, evaluated on frozen `test`. |
| **`FT1`** *(Contrastive Text-Image Adaptation)* | `adapted_isolated` (`base_space_id = B0.space_id`, `checkpoint_sha256`) | Contrastive fine-tuning (`SentenceTransformer` + `MultipleNegativesRankingLoss`, `prompts={"anchor": "Retrieval-query"}`, `bf16=True`, `fp16=False`, `push_to_hub=False`, `report_to="none"`) on `train` `modality="image"` triplets (`TripletRecord`), with concept-unique MNRL batches via `ft0_package.validate_mnrl_batches`. | **Yes — isolated benchmark re-embed only** (never overwrites `B0` archive index) | `assert_space_isolated(B0_space, FT1_space)` enforced; zero cross-space cosine comparisons; full `vision_config`/`text_config`/`audio_config` & modality-preservation check required. |

**Optional Rank-Level Hybrid Ablation (`FT1+B1_RRF`):** If `FT1` passes standalone thresholds, a secondary ablation may fuse `FT1` dense rankings with `B1`'s `LexicalSidecarIndex` via `rrf_fuse(..., k=60)` **strictly at rank level after independent space-isolated retrieval** — never by mixing `B0` and `FT1` embedding vectors.

### 1.3 Concept-Unique MNRL Batching & Degeneracy Guard (`ft0_package.py`)

`MultipleNegativesRankingLoss` treats every other positive/negative document in a mini-batch as an in-batch negative. Because `FT1` has only `6` static pose concepts (plus controls), random batching would repeatedly place two distinct `arabesque` images in the same batch and penalize true matches as false negatives:

1. **Mandatory Batch Validator:** Every training batch must pass `ft0_package.validate_mnrl_batches(train_triplets, batch_size)` before stepping, failing closed with `MNRL_IN_BATCH_CONCEPT_COLLISION` if any `concept_id` appears more than once in a batch with `batch_size > 1`.
2. **Maximum Safe Batch Size:** With `6` core static poses, the hard structural ceiling for multi-triplet concept-unique batches is `per_device_train_batch_size <= 6` (or `<= K` distinct `concept_id`s present in the sampling strata). Any larger effective batch size must come either from `gradient_accumulation_steps` over concept-disjoint micro-batches or explicit hard-negative mining within `batch_size=1` triplets.
3. **Singleton Nondegeneracy (`batch_size=1`):** As verified in `ft0_local_runner.py:verify_mnrl_batch_nondegenerate`, `batch_size=1` produces `0.0` MNRL loss unless every `TripletRecord` supplies an explicit reviewed `negative_sample_id` (`sim_matrix` shape `(1, 2)`). All `FT1` triplets require explicit hard/domain negatives (`hard_negative_type` populated).

---

## 2. Independent Group-Disjoint Test Design & Sample-Size Justification

### 2.1 Six-Axis Leakage Isolation (`contracts.validate_group_disjoint_splits`)

Before active-learning candidate mining, `R0` fitting, or `FT1` triplet construction, all samples are partitioned into `train`, `val`, and `test` via `contracts.validate_group_disjoint_splits(samples, split_by_sample_id)`. Using `gate0.split.relation_components`, the validator builds connected components across all **6 leakage axes** and fails closed (`SplitLeakageError`) if any connected component spans more than one split:

1. `source_id` (underlying recording/photo shoot or document),
2. `source_revision_sha256` (exact byte-content revision),
3. `group_id` (choreographic/event/recording batch),
4. `performer_group_id` (dancer or ensemble — preventing performer identity memorization from leaking across splits),
5. `session_id` (studio session / multi-camera synchronized takes),
6. `derived_from_asset_id` (crops, frames, photometric edits, or trimmed windows linked to their parent asset).

Operational split firewalls:
- **`train` only:** `R0` pairwise fitting, `FT1` gradient updates, and hard-negative mining (`require_training_rights=True` rejects any non-`train` `TripletRecord` in `validate_dataset_bundle`).
- **`val` only:** Hyperparameter selection (LR, trainable layer scope, early stopping, `R0` regularization).
- **`test` sealed:** Untouched until `FT1`, `R0`, and `B1` configurations are frozen and `PredeclaredThresholds.owner_approved_ref` is recorded.

### 2.2 Mathematical Proof: Why the `6 × 30 = 180` Sketch Is Underpowered

`FINE_TUNING_RESEARCH.md` §3 mentions an illustrative `6 × 30 = 180` static image pilot (`~60/20/20` -> `108` train / `36` val / `36` test images) while explicitly warning that those numbers are resource-bounded rather than a power calculation. We formalize why `180` images (`~36` test images across `6–12` `group_id` clusters) **cannot** support efficacy claims in `eval_harness.py`:

1. **Structural Gate in `eval_harness.py`:** `eval_harness.group_bootstrap_ci` aggregates `P@5` to the `group_id` cluster level (`group_means`) and emits `power_status = "UNDERPOWERED_EXPLORATORY"` whenever `n_groups < 10`. Under `PredeclaredThresholds(require_powered_groups=True)`, `eval_harness.compare_arms` automatically forces `accepted_efficacy_claim = False` and appends `UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION`.
2. **Cluster-Adjusted Confidence Interval Width:** Let $n = 36$ test images be distributed across $G$ independent `group_id` clusters of average size $m = n / G$ with intra-cluster correlation $\rho \in [0.25, 1.0]$ (images of the same dancer/studio/take correlate strongly). The design effect is $\text{DEFF} = 1 + (m - 1)\rho$, giving effective sample size $n_{\text{eff}} = n / \text{DEFF}$:
   - **Worst-case clustered ($G = 6$ groups, $m = 6$, $\rho \to 1.0 \implies n_{\text{eff}} \approx 6$):** For a proportion around $p = 0.50$, the 95% normal-approximation CI half-width is $\pm 1.96 \sqrt{0.25 / 6} = \mathbf{\pm 40.0\%}$ (exact Wilson 95% half-width: **$\pm 31.2\%$**).
   - **Moderate clustering ($G = 12$ groups, $m = 3$, $\rho = 0.50 \implies \text{DEFF} = 2.0, n_{\text{eff}} = 18$; or $G=12$ cluster means):** At $n_{\text{eff}} = 12$, the 95% CI half-width is $\pm 1.96 \sqrt{0.25 / 12} = \mathbf{\pm 28.3\%}$ (Wilson: **$\pm 24.6\%$**); even at $n_{\text{eff}} = 18$, it remains **$\pm 23.1\%$** (Wilson: **$\pm 21.0\%$**).
   - **Unclustered lower bound ($G = 36$ completely independent test photos, $\text{DEFF} = 1$):** Even with zero clustering, $n = 36$ yields a 95% CI half-width of $\pm 1.96 \sqrt{0.25 / 36} = \mathbf{\pm 16.3\%}$ (Wilson: **$\pm 15.5\%$**), and **per-concept** ($n = 6$ test images per static pose) the half-width degrades to **$\pm 40.0\%$** (Wilson **$\pm 31.2\%$**).
   - **Conclusion:** Across `6–12` groups, 95% CIs span **$\pm 25\%$ to $\pm 40\%$** — $2.5\times$ to $4\times$ wider than the minimum practically meaningful gain $\Delta P@5 = +0.10$. An observed $+0.10$ gain on `36` test images is statistically indistinguishable from noise.

### 2.3 Minimum `group_id` Power Derivation & Tiered Scaling Plan

Let $\Delta_g = P@5_{\text{FT1}}(g) - P@5_{\text{B1}}(g)$ denote the paired cluster-level strict `P@5` difference for independent test group $g \in \{1, \dots, G_{\text{test}}\}$, with empirical cluster-level standard deviation $\sigma_\Delta$. Because `eval_harness.group_bootstrap_ci` resamples `group_id` clusters with replacement, the required number of independent `test` groups to detect target gain $\Delta_0 = +0.10$ with statistical power $1 - \beta = 0.80$ ($z_{0.80} = 0.8416$) at $\alpha = 0.05$ is:

$$G_{\text{test}} \ge \left(\frac{(z_{\alpha} + z_{\beta}) \cdot \sigma_\Delta}{\Delta_0}\right)^2$$

| Cluster Difference SD $\sigma_\Delta$ | Target Effect $\Delta_0$ | One-Sided ($\alpha=0.05$, $z_{\text{sum}}=2.487$) | Two-Sided ($\alpha=0.05$, $z_{\text{sum}}=2.802$) | Interpretation |
|---|---|---|---|---|
| `0.15` | `+0.10` | `14` groups (`13.9`) | `18` groups (`17.7`) | Low inter-performer variance (optimistic) |
| `0.18` | `+0.10` | `20` groups (`20.0`) | `26` groups (`25.4`) | Realistic paired studio/stage variance |
| `0.20` | `+0.10` | `25` groups (`24.7`) | `32` groups (`31.4`) | Conservative paired cluster variance |
| `0.22` | `+0.10` | `30` groups (`29.9`) | `38` groups (`38.0`) | High heterogeneity across schools/lighting |

**Resulting Tiered Pilot-to-Powered Scaling Gates:**

| Tier | `n_groups` (`train` / `val` / `test`) | Target Static + Control Images (`train` / `val` / `test`) | Allowed Claims & Harness Disposition |
|---|---|---|---|
| **Tier 1 — Exploratory Plumbing Pilot** *(Not for Efficacy Claims)* | `train >= 24`, `val >= 10`, **`test = 10–14`** *(minimum to clear `< 10` error, still underpowered for `+0.10`)* | `~180–280` images (`~108–168` / `~36–56` / `~36–56`) | Verifies end-to-end data ingestion, MNRL convergence, `val` ablation stability, and pipeline health. `compare_arms` may run with `require_powered_groups=True` only as diagnostic; efficacy claims remain **withheld** unless CI lower bound and `G_test` support power. |
| **Tier 2 — Powered Primary Efficacy Evaluation** *(Recommended FT1 Gate)* | `train >= 60–90`, `val >= 20–25`, **`test >= 25–30`** *(independent `performer_group_id` / `session_id` / `source_id` components)* | `~750–1,080` images (`~450–648` / `~150–216` / `~150–216`; ~25–36 per static concept in `test` + controls) | Satisfies ~80% cluster-bootstrap power to detect $\Delta P@5(\text{strict}) \ge +0.10$ at $\sigma_\Delta \le 0.18$–$0.20$ (`group_bootstrap_ci` reports `GROUP_BOOTSTRAP_OBSERVED`). |
| **Tier 3 — Powered Per-Concept & Language Slices** | `>= 20–25` independent `test` groups represented **within each** `concept_id` and `query_language` (`FR`/`EN`/`TR`) slice | `~1,200–1,800` images | Required only if promotion claims target individual pose families or individual language slices rather than `overall`. |

### 2.4 Query Design, Five-State Review & Leakage-Free Labeling (`O22`)

1. **Multilingual Query Stratification (`QuerySpec`):** For each of the `6` static poses and `10` controls, author independent queries across `FR` (canonical French step name), `EN` (non-templated visual anatomical phrasing), and `TR` (Turkish aliases such as `arabesk`, `atitüd`/`atitud`, `pile`, `tendo`, `puant`, `yarım puant`, keeping lookup normalization isolated via `baselines.normalize_lookup_text`). **Zero phrasing overlap** is permitted between `train` `TripletRecord.anchor_query` strings and `test` `QuerySpec.text` strings.
2. **Blind Dual-Reviewer `O22` Judgment Protocol:** Reviewers inspect anonymized opaque `sample_id` stills without model scores. Enforce `contracts.JudgmentRecord` (`evidence_class="VISUALLY_OBSERVED"`, `evidence_status="OBSERVED"`, `synthetic_only=False`, `rubric_version` bound to SME-approved `ballet_concept_ontology_v2.json` digest, `uncertainty` and `adjudication_ref` populated).
3. **Mandatory `UNKNOWN` / `UNJUDGED` Preservation & IAA Gate:** Occluded feet/knees or mid-transition stills remain `UNKNOWN` (`grade=None`) — never coerced to `IRRELEVANT` (`grade=0`). Before freezing labels, dual review (`20%` stratified + `100%` of boundary/hard-negative cases) must achieve **Cohen's $\kappa \ge 0.75$** and **Krippendorff's $\alpha \ge 0.75$** per concept.

---

## 3. Predeclared Efficacy, Noninferiority & Cross-Modal Guard Thresholds

`eval_harness.compare_arms` fails closed (`THRESHOLDS_NOT_PREDECLARED`, `accepted_efficacy_claim=False`) whenever `predeclared_thresholds` is `None`, `synthetic_only=True`, `human_gold_accepted=False`, `r3_1_reconciliation_status` is unreconciled, or `power_status == "UNDERPOWERED_EXPLORATORY"` with `require_powered_groups=True`.

### 3.1 Proposed `eval_harness.PredeclaredThresholds` (Pending Owner Ratification)

The following concrete thresholds are **proposed for Owner signoff** (requiring an immutable `owner_approved_ref` ID recorded **before** `test` evaluation):

```python
PredeclaredThresholds(
    min_strict_p_at_5_gain=0.10,       # vs B1 (terminology + FTS5 + RRF) on overall.strict.p_at_5
    max_broad_p_at_5_regression=0.05,  # max allowed drop on overall.broad_inclusive.p_at_5
    owner_approved_ref="<PENDING_OWNER_APPROVAL_REF>",
    require_powered_groups=True,       # blocks promotion if test n_groups < 10
)
```

### 3.2 Complete Go / No-Go Evaluation Predicate Matrix

| Predicate | Comparator | Proposed Threshold | Scope / Mechanism |
|---|---|---|---|
| **1. Primary Superiority (`P@5(strict)`)** | `FT1` vs `B1` | `delta_p_at_5 >= +0.10` (`min_strict_p_at_5_gain`) | `overall.strict.p_at_5` on frozen Tier-2 `test` split (`eval_harness.compare_arms`), with 95% cluster-bootstrap CI lower bound `> 0.0` for full efficacy endorsement. |
| **2. Ranking Quality Non-Regression** | `FT1` vs `B1` & `B0` | `delta_ndcg_at_10 >= 0.0`, `delta_mrr >= +0.05` | Enforced in `compare_arms` (`delta_ndcg_at_10 >= 0.0` mandatory for `accepted_efficacy_claim=True`). |
| **3. Cost-Justification Gate vs `R0`** | `FT1` vs `R0` | `delta_p_at_5(FT1 - R0) >= +0.05` | `FT1` requires full archive image re-embedding in an isolated space; if `R0` (zero re-embedding) achieves within `0.05` `P@5` of `FT1`, reject `FT1` deployment in favor of `R0` or `B1`. |
| **4. Broad-Scene & Control Noninferiority** | `FT1` vs `B1` & `B0` | `delta_broad_p_at_5 >= -0.05` (`max_broad_p_at_5_regression <= 0.05`) | Checked on `overall.broad_inclusive` and explicitly on `concept_family:setting_garment` (`studio_de_danse`, `theatre`, `tutu`, `barre_practice`) and `concept_family:non_ballet` (`arabesk_music`, `danse_non_ballet`). |
| **5. Hard-Negative Confusion Guard** | `FT1` vs `B1` | `delta_hard_negative_confusion_rate <= 0.0` (non-increasing) | Confirms `FT1` reduces (does not worsen) `arabesque`/`attitude_derriere`, `tutu` shortcut, and `arabesk_music` false positives. |
| **6. Powered Independent Groups Gate** | `FT1` `test` | `n_groups >= 10` (hard code gate) & `n_groups >= 25–30` (Tier 2 power target) | `require_powered_groups=True`; `n_groups < 10` forces `UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION`. |
| **7. Cross-Modal / Video Non-Regression Guard** | `FT1` vs `B0` on video & audio probes | `delta_video_p_at_5 >= -0.03` (or `SpaceBinding` scoped strictly `image_only`) | Evaluate `FT1` on frozen `B0` video/audio probes (e.g., ordered directional/setting clips via Lane B/cleared video eval). **If `FT1` degrades video retrieval by `> 0.03` or if video transfer is unobserved/negative, `FT1` MUST remain strictly scoped as an isolated image-only research candidate and MUST NOT replace `B0` for video/audio indexing (`FINE_TUNING_RESEARCH.md` §5).** |

---

## 4. Trainable Parameter Strategies, Ablation Matrix & Modality-Retention Gate

### 4.1 Observed `EmbeddingGemma2Model` Runtime Anatomy (`08_FT0_TERMINAL_HANDOFF.md`)

From the verified `FT0` composite evidence (`ft0_local_exec_requalification_01`), `SentenceTransformer` wraps `EmbeddingGemma2Model` (`1,376` tensors in `model.safetensors`, `872` runtime parameter tensors totaling `744,371,488` scalars; `bfloat16` default, `vision_config` + `text_config` + `audio_config` present). In `FT0`, selecting the last `4` vision tensors totaled `3,932,160` trainable scalars (`~0.53%` of total parameters) while leaving `868` tensors (`740,439,328` scalars) frozen bit-exact:

- `0.model.embed_vision.embedding_projection.weight` (`[512, 768]`, `393,216` scalars)
- `0.model.vision_tower.encoder.layers.15.mlp.down_proj.linear.weight` (`[768, 3072]`, `2,359,296` scalars)
- `0.model.vision_tower.encoder.layers.15.self_attn.o_proj.linear.weight` (`[768, 768]`, `589,824` scalars)
- `0.model.vision_tower.encoder.layers.15.self_attn.v_proj.linear.weight` (`[768, 768]`, `589,824` scalars)

### 4.2 Trainable Parameter Ablation Matrix (Tuned Strictly on `val`)

All ablations share identical `train`/`val` splits, `MultipleNegativesRankingLoss`, `prompts={"anchor": "Retrieval-query"}`, `bf16=True` (with `float32` master weights for trainable tensors on `LOCAL_MPS` to prevent BF16 ULP underflow observed in `ft0_local_runner.py`), `fp16=False`, and predeclared search budget (`<= 2` learning rates `{1e-5, 2e-5}`, `<= 5` epochs with `val` early stopping, fixed seed):

| Strategy ID | Trainable Surface | Approx. Trainable Scale | Key Trade-Offs & Overfitting / Modality Risk | Dependency & Feasibility Status |
|---|---|---|---|---|
| **`S1` — Selective Last-N Vision Layers + `embed_vision.embedding_projection`** *(Primary Candidate)* | `embed_vision.embedding_projection` + last `k ∈ {1, 2, 4}` `vision_tower.encoder.layers.*` (linear attention/MLP projections; norms/patch-embeds frozen) | `~3.93M` (`k=1` partial, FT0 verified) to `~15–30M` (`k=2..4` layers) | **Best bias-variance & safety profile:** adapts high-level anatomical pose features while preserving `text_encoder` and `audio_encoder` bit-exact (`all_frozen_unchanged=True`), limiting catastrophic forgetting on broad scenes and Turkish/French lexical queries. | **Verified feasible on `LOCAL_MPS`** (extending FT0's verified `select_trainable_vision_and_frozen_controls`). |
| **`S2` — Full Vision Tower + `embed_vision`** | Entire `vision_tower.*` + `embed_vision.*` (`text_encoder` & `audio_encoder` frozen) | `NOT_OBSERVED` exact sum (`> 100M` scalars; bounded by `744.37M` total) | Higher visual plasticity if Tier-2/3 data is large (`>= 750–1,200` images), **high risk** of overfitting to studio background/costume cues and forgetting general visual semantics on small `n`. Requires `val` early stopping + weight decay ablation. | `LOCAL_MPS` memory capacity for full vision tower backward pass is **`NOT_OBSERVED`** (requires pre-run memory probe or Colab L4/A100 BF16). |
| **`S3` — LoRA / PEFT Adapters** | Low-rank adapters (`r ∈ {8, 16}`) on `vision_tower` attention/MLP projections (or dual vision+text) | `~0.5M–4M` adapter scalars | Low optimizer memory footprint; clean rollback/adapter-swap semantics. However, causal-LM QLoRA recipes do **not** transfer blindly to `EmbeddingGemma2Model` multimodal pooling/projection layers. | **`peft` is `NOT_INSTALLED`** in `<vip-eg2-spike-repo>/.venv` (`06_*` §2). Requires explicit dependency lockfile + install grant and a 1-step adapter `save_pretrained`/`merge_and_unload`/reload smoke first. |
| **`S4a` — Query-Side Only (`text_encoder` / query linear head)** | Last text layer(s) or query projection only (`vision_tower` frozen) | `~1M–10M` scalars | Avoids candidate archive re-embedding if proven compatible with frozen `B0` vectors, **but** cannot repair frozen `vision_tower` inability to separate fine anatomical differences (`arabesque` vs `attitude_derriere`, grounded `tendu` vs lifted `degage`). | Low compute; evaluated against `R0` (`FrozenVectorReranker`), which already captures query-candidate re-scoring at zero model-weight mutation. |
| **`S4b` — Dual-Encoder Joint Adaptation (`vision_tower` + `text_encoder`)** | Selected vision layers + top text-encoder layers (`audio_encoder` frozen) | `~10M–50M+` scalars | Maximum cross-modal alignment flexibility, **highest overfitting risk** on small FR/EN/TR vocabularies and highest risk of distorting text-to-video / text-to-audio compatibility (`O05`/`O06`). | Strictly secondary ablation only if `S1` underperforms on `val` and `test` video non-regression guard is enforced. |

### 4.3 Mandatory Modality-Retention & Roundtrip Gate (`ft0_package.py`)

Upstream `FINE_TUNING_RESEARCH.md` §4 documents that the Cookbook notebook disables `audio_config` (`audio_config=None`). `FT1` enforces the stricter VIP contract (`FT0Config.preserve_all_modalities=True`, `audio_config_stripped=False`):

1. **Zero Silent Modality Stripping:** `config.json` and `processor_config.json` in any saved `FT1` checkpoint **must** retain `vision_config`, `text_config`, `audio_config`, and `EmbeddingGemma2Processor` intact (`audio_config=None` is rejected unless an explicit `base_encoder_restoration_plan` is approved and verified).
2. **Bit-Exact Frozen Encoder Audit:** Using `_streaming_frozen_digest` (`ft0_local_runner.py`), verify `all_frozen_digest_pre == all_frozen_digest_post` across all unselected parameters (especially `audio_encoder` and unselected `text_encoder`/`vision_tower` layers).
3. **Checkpoint Key Resolution & Reload Integrity:** Verify `resolve_checkpoint_tensor_keys` (`0.model.` -> checkpoint-native `model.safetensors` keys), fresh-process `SentenceTransformer(..., local_files_only=True)` reload within `roundtrip_atol = 1e-5`, and forward-pass finite-embedding checks across text, image, audio (where supported), and video modalities.

---

## 5. Dataset Rights Gate, Resource Requirements, Custody & Stop Conditions

### 5.1 Dataset Rights Gate (`contracts.validate_dataset_bundle(..., require_training_rights=True)`)

Per `09_DATASET_DISCOVERY_AND_SUITABILITY_REGISTER.md` (41 audited entries), **zero publicly available datasets** simultaneously clear commercial ML training, classical ballet step coverage, verified adult-only (`minors_excluded`), and derivative model weights (`derived_artifact_cleared`). Consequently:

1. **Sole Viable `PRIMARY_FT1_CANDIDATE`:** `commissioned_adult_demonstrator_corpus` (`10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §7), requiring:
   - Government-ID `18+` age attestation (`minors_excluded=True`) without retaining raw ID scans;
   - Explicit written GDPR Art. 6(1)(a)/(b) + Art. 9(2)(a) informed consent authorizing commercial ML training (`rights_cleared=True`, `training_cleared=True`), derivative model weights (`derived_artifact_cleared=True`), and—only where signed—remote GPU cloud transfer (`cloud_transfer_cleared=True`);
   - Versioned `retention_deletion_ref` specifying raw media TTL, Art. 17 erasure workflow, and `pii_redacted=True` opaque manifest IDs (`sample_id`, `group_id`, `performer_group_id`, `session_id` free of names or filesystem paths);
   - Post-training EDPB Opinion 28/2024 memorization/extraction risk review prior to any external weight release.
2. **Strict Quarantining of Public Non-Commercial Datasets:** `ujannchor` (`CC BY-NC-SA 4.0` + YouTube + minors), `imperial_dance` (no license), `finedance` (`NTU S-Lab`), `aist_plusplus` (AIST commercial restriction), and `amass` (MPI NC) **MUST NEVER** enter commercial `FT1` weight training (`validate_dataset_bundle(require_training_rights=True)` rejects any sample lacking `training_cleared=True`, `minors_excluded=True`, `derived_artifact_cleared=True`, and `retention_deletion_ref`).

### 5.2 Environment, Dependency Delta & Compute Resource Budget

`06_FT0_LOCAL_EXECUTION_GRANT_PROPOSAL.md` §2 verified the exact environment of `<vip-eg2-spike-repo>/.venv` (`Python 3.14.9`, `torch 2.15.0` with `mps_available=True`, `transformers 5.24.1`, `sentence-transformers 6.3.0`, `safetensors 0.8.0`, `pillow 13.0.0`, `numpy 2.5.5`, `mediapipe 1.2.3`) and confirmed that **`accelerate`, `datasets`, `peft`, and `timm` are `NOT_INSTALLED`**.

| Compute Option | Dependency & Auth Prerequisites | Observed Baseline / Projected Footprint | Advantages & Limits |
|---|---|---|---|
| **Option A — `LOCAL_MPS` (`Apple M5 Pro`, 24 GiB unified memory)** | Zero cloud transfer (`cloud_transfer_cleared` optional); uses custom `SentenceTransformer` + `MultipleNegativesRankingLoss` + `torch.optim.AdamW` + `validate_mnrl_batches` loop extending `ft0_local_runner.py` (works without `accelerate`/`datasets`, or after explicit pinned install if `SentenceTransformerTrainer` is desired). | **Measured (`FT0`):** `1,494.5 MiB` allocated after BF16 load (`1,568.3 MiB` after step for `4` float32 trainable tensors, `batch_size=1`), `14.91s` for 1 step + save/reload. **Projected (`S1`, Tier-2 `~500`–`650` train triplets × `3`–`5` epochs):** `~1,500–3,250` steps; wall-clock & sustained thermal throttling **`NOT_OBSERVED`** beyond 1 step (requires bounded multi-step `val` timing probe first). | Zero Colab CU spend, zero off-host media transfer, offline `HF_HUB_OFFLINE=1` compliant. Slower than datacenter BF16 GPUs for `S2` (full vision tower) or `batch_size > 1` (`max_batch <= 6`). |
| **Option B — Colab NVIDIA `L4` (24 GB VRAM) / `A100` (40/80 GB VRAM) BF16** | Requires explicit **Owner compute & cloud-transfer grant** (`cloud_transfer_cleared=True` on every uploaded `SampleRecord`), pinned lockfile (`torch`, `transformers`, `sentence-transformers`, `accelerate`, `datasets`, plus `peft` only if `S3` authorized), and `max_cu_cap` set **after** observing live CU/hour rate (`100` monthly units $\ne$ `100` GPU hours; `FINE_TUNING_RESEARCH.md` §4). | **`NOT_OBSERVED`** (live Colab entitlement, accelerator availability, and CU burn rate must be timed in a bounded dry-run before full `FT1` launch). Expected ~1.5–4 GB checkpoint footprint per saved checkpoint (`max_checkpoint_count <= 2`). | Native upstream `SentenceTransformerTrainer` BF16 path; faster epoch turnaround for `S1`/`S2` ablations and `batch_size=6` MNRL batches. |

**Proposed Hard Resource Ceilings (Require Explicit Owner Ratification Before Execution):**
- **Checkpoint Disk Cap:** `max_output_bytes <= 12 GiB` (`max_checkpoint_count <= 2`: best-`val` + final), stored strictly in gitignored artifact storage outside Git.
- **Wall-Clock & Compute Cap:** Bounded `LOCAL_MPS` session cap (e.g., `<= 3600 s` per ablation run) or explicit Colab `max_cu_cap` derived from observed live CU/hour (`hours = units / live_cu_per_hour`), zero auto-buy, zero background persistence.
- **Network & Telemetry:** `push_to_hub = False`, `report_to = "none"`, zero external dataset downloads or telemetry egress during training.

### 5.3 Checkpoint Custody, Negative-Result Preservation & Rollback

1. **Isolated Custody Manifest:** Every trained `FT1` candidate checkpoint lives outside Git with an immutable custody packet recording: base `model.safetensors` SHA-256 (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`), adapted `model.safetensors` SHA-256, `SpaceBinding` (`space_id`, `base_space_id`), `DatasetValidationReport` (`dataset_digest`, `split_digest`), `ballet_concept_ontology_v2.json` SME-approved digest, `FT1` config/hyperparameter digest, trainable/frozen parameter audit, `RightsRecord` summary, and rollback instructions.
2. **Negative-Result Preservation:** If `FT1` fails to beat `B1` (`delta_p_at_5 < +0.10`), fails to beat `R0` by `+0.05`, regresses on broad-scene queries (`> 0.05`), degrades video retrieval, or shows shortcut reliance (`tutu`/performer/lighting), the run's `ArmComparisonReport`, `regression_flags`, and failure analysis **must be preserved intact** without rerunning `test` with tuned hyperparameters.
3. **Rollback & Non-Promotion:** `B0` baseline weights and canonical `src/vip_fvs/` remain completely untouched (`assert_space_isolated`). Passing `FT1` research evaluation does **not** automatically promote `FT1` to production or advance any Gate; any future integration requires a separate Owner decision balancing re-embedding cost vs. `R0`/`B1`.

### 5.4 Explicit Fail-Closed Stop Conditions

Execution **must halt immediately** (preserving partial stage receipts and never silently continuing or falling back) on any of the following triggers:

1. **Rights / SME / IAA Gate Failure:** Any sample fails `validate_dataset_bundle(require_training_rights=True)` (`missing_rights`, `minors_excluded=False`, missing `derived_artifact_cleared` or `retention_deletion_ref`, missing `cloud_transfer_cleared` on cloud runs), `ballet_concept_ontology_v2.json` lacks SME signoff, or `O22` pilot IAA falls below $\kappa = 0.75$ / $\alpha = 0.75$.
2. **Split Leakage or Batch Collision:** `validate_group_disjoint_splits` raises `SplitLeakageError` on any of the 6 axes, any `FT2_DYNAMIC_VIDEO` still frame enters gold training labels, or `validate_mnrl_batches` detects `MNRL_IN_BATCH_CONCEPT_COLLISION`.
3. **Unratified Thresholds or Underpowered Test Set:** Missing `PredeclaredThresholds.owner_approved_ref`, or `test` has `n_groups < 10` (`UNDERPOWERED_EXPLORATORY_BLOCKS_PROMOTION`) / fails Tier-2 power prerequisites for efficacy claims.
4. **Numerical / Precision / Parameter Integrity Failure:** `fp16=True` attempted, `loss` non-finite or `0.0` (degenerate batch), absent/non-finite gradients on intended trainable parameters, zero parameter update (BF16 ULP underflow), mutation of `all_frozen_digest` (`audio_encoder` or frozen `text`/`vision` layers), or baseline `model.safetensors` SHA-256 mismatch.
5. **Modality Stripping or Reload Failure:** `audio_config` stripped without `base_encoder_restoration_plan`, `resolve_checkpoint_tensor_keys` fails, or fresh-process reload exceeds `roundtrip_atol = 1e-5` / produces non-finite embeddings.
6. **Resource, Egress, or Security Breach:** MPS OOM / CUDA OOM, wall-clock / disk / `max_cu_cap` exceeded, `push_to_hub` or external reporting enabled, or unexpected network egress observed.


---

## Attributable Amendment (2026-12-05 — Lane A Scientific Evaluation Hardening, Findings 1–6)

> **Amendment Provenance:** Appended prospectively after Architect audit and TDD hardening (`experiments/eg2_research/eval_harness.py`, `experiments/eg2_research/ft0_package.py`, `15_ARCHITECT_FINDINGS_AND_EVAL_HARDENING.md`). Historical text in §§1–5 above is preserved verbatim as prior research record. All proposed numerical thresholds remain **`PENDING_OWNER_RATIFICATION`** and are **not** silently ratified by code.

### Amendment to §1.3 — Multi-Label MNRL Compatibility & Gradient Accumulation Semantics (Findings 5 & 6)
1. **Complete Multi-Label Batch Compatibility (`ft0_package.validate_mnrl_batches`, `build_sample_concept_maps`):** Checking duplicate `concept_id` alone is insufficient because a single ballet image can satisfy multiple concepts simultaneously (`10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §4.3). `validate_mnrl_batches` now accepts `sample_positive_concepts`, `sample_unknown_concepts`, `sample_negative_concepts`, `require_explicit_negative_verified`, and `reject_duplicate_positives` (wired from `build_sample_concept_maps(bundle)` inside `run_ft0_dry_run`), failing closed on:
   - Positive samples marked `UNKNOWN`/`UNJUDGED` for the target concept (`MNRL_POSITIVE_UNKNOWN`),
   - Explicit negatives that are positive (`MNRL_EXPLICIT_NEGATIVE_IS_POSITIVE`), `UNKNOWN`/`UNJUDGED` (`MNRL_EXPLICIT_NEGATIVE_UNKNOWN`), or unverified when strict negative verification is enabled (`MNRL_EXPLICIT_NEGATIVE_UNVERIFIED`),
   - Duplicate `positive_sample_id` within a batch (`MNRL_IN_BATCH_DUPLICATE_POSITIVE`),
   - Cross-triplet in-batch false negatives or unknown compatibilities (`MNRL_MULTILABEL_IN_BATCH_FALSE_NEGATIVE`, `MNRL_MULTILABEL_IN_BATCH_UNKNOWN_COMPATIBILITY`).
2. **Gradient Accumulation vs. In-Batch Contrastive Negative Pool (`ft0_package.describe_mnrl_negative_pool`, `MNRLNegativePoolSummary`):** The historical §1.3 reference to `gradient_accumulation_steps` is amended to separate two distinct quantities:
   - **Optimizer effective batch size:** `per_device_train_batch_size * gradient_accumulation_steps`.
   - **Contrastive negative-pool size per anchor:** `(per_device_train_batch_size - 1) + explicit_negatives_per_triplet`.
   Under standard `MultipleNegativesRankingLoss`, `gradient_accumulation_steps` averages gradients across micro-batches and does **not** enlarge the per-anchor in-batch InfoNCE denominator (`gradient_accumulation_expands_negative_pool=False`; cross-batch memory / GradCache is `NOT_OBSERVED`).

### Amendment to §2.3 — Cluster Observation Independence & Conditional Power Separation (Findings 2 & 3)
1. **Elimination of 1:N Query-to-Group Fan-Out (`eval_harness.evaluate_arm_rankings`):** Replicating one query's `P@5` across multiple relevant candidate `group_id`s manufactures pseudo-groups from non-independent observations (e.g., `6` evaluated queries yielding `n_groups=7` in `outputs/eg2_research/lane_b/lane_b_results.json`). `evaluate_arm_rankings` now enforces:
   - When `query_group_ids=None`: strictly 1 observation per `query_id` (`observation_independence_verified=False`, flagging `SHARED_POOL_MULTI_GROUP_FANOUT_BLOCKED` when evaluated queries share judged candidates or span `> 1` connected component, otherwise `UNVERIFIED_QUERY_INDEPENDENCE`).
   - When `query_group_ids: Mapping[str, str]` is provided: strict 1:1 validation (`INVALID_QUERY_GROUP_IDS` on non-mapping, collection values, missing scored queries, or blank IDs), setting `observation_independence_verified=True`.
   - Candidate-pool structure across all 6 leakage axes (`gate0.split.relation_components`) is reported separately in `CandidateClusterDiagnostics` using component-restricted hit rates without inflating query-level `n_groups`.
2. **Bootstrap Floor vs. Statistical Power (`eval_harness.assess_statistical_power`, `PowerAssumptionSpec`, `PowerAssessment`):**
   - `n_groups >= 10` (`GROUP_BOOTSTRAP_OBSERVED` with `bootstrap_floor_only=True`) is strictly a **minimum bootstrap-computability floor**, not proof of adequate statistical power.
   - `Tier 2` (`test >= 25–30` groups) does **not** unconditionally establish 80% power: in §2.3's own table, `25–30` groups corresponds to a **one-sided** $\alpha=0.05$ normal approximation at $\sigma_\Delta = 0.20\text{–}0.22$, whereas **two-sided** $\alpha=0.05$ requires `32` groups at $\sigma_\Delta=0.20$ and `38` groups at $\sigma_\Delta=0.22$ (before accounting for uneven cluster sizes or intra-cluster correlation).
   - `assess_statistical_power` separates `UNDERPOWERED_EXPLORATORY`, `EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED`, and `CONDITIONAL_POWER_ASSUMPTIONS_MET` (explicitly contingent on stated `PowerAssumptionSpec` assumptions).

### Amendment to §3.2 — Full FT1 Predicate Matrix Enforcement & Hard-Negative Resolution (Findings 1 & 4)
1. **Fail-Closed Efficacy Admission (`eval_harness.compare_arms`, `evaluate_ft1_predicate_matrix`):** `PredeclaredThresholds` and `compare_arms` now support and enforce `min_mrr_gain`, `max_hard_negative_confusion_increase`, `critical_slice_noninferiority_bounds` (failing closed on missing or regressed slices such as `concept_family:setting_garment` and `concept_family:non_ballet`), `require_paired_ci_positive` (`paired_group_bootstrap_ci` over aligned cluster keys), `observation_independence_verified`, and `PowerAssumptionSpec` (`require_powered_groups=True` blocks BOTH `UNDERPOWERED_EXPLORATORY` and `EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED`). Under default `require_complete_predicate_matrix=True`, standalone `compare_arms` blocks promotion (`MULTI_ARM_PREDICATES_REQUIRE_MATRIX_EVALUATOR` / `INCOMPLETE_FT1_PREDICATE_MATRIX`), and full 7-predicate admission runs through `evaluate_ft1_predicate_matrix` (adding `R0` margin and `FT1` vs `B0` video non-regression or `image_only_space_scoped=True`).
2. **Test-Split Hard-Negative Resolution:** When `TripletRecord`s are restricted to `train`, `evaluate_arm_rankings` resolves per-concept `hard_negatives` on `test` via explicit `hard_negative_sample_ids_by_concept` overrides, split-scoped triplets, `ConceptSpec.hard_negatives` (sample ID or `concept_id`/`canonical_fr` positive-in-split lookup), and `IRRELEVANT` top-10 fallback, exposing `delta_hard_negative_confusion_rate` in `ArmComparisonReport`.
3. **No Silent Ratification:** Proposed numerical values (`+0.10` `P@5`, `+0.05` `MRR`, `+0.05` `R0` margin, `-0.05` broad/critical-slice bound, `-0.03` video bound) remain **unratified proposals** requiring explicit Owner signoff (`owner_approved_ref`).
