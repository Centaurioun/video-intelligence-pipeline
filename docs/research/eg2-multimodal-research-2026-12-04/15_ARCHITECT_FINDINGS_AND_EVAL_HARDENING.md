# Architect Findings Verification & Lane A Evaluation Hardening

**Date:** 2026-12-05  
**Worktree:** `<vip-research-worktree>`  
**Branch:** `embeddinggemma2_multimodal_research` (base commit `57383808f3342af8406c20c04a3b5e942fe1798a`)  
**Status:** `VERIFIED_AND_HARDENED` *(Offline scientific evaluation & MNRL batch-validation hardening; zero FT1 training, zero model execution, zero new dependency installs, zero network egress)*  
**Primary Artifacts:**
- `experiments/eg2_research/eval_harness.py`
- `experiments/eg2_research/ft0_package.py`
- `docs/research/eg2-multimodal-research-2026-12-04/11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` *(attributable amendment appended)*
- `tests/eg2_research/test_lane_a_eval_hardening.py`

---

## 0. R3.1 Provenance & Verification Scope

`05_R3_1_RECONCILIATION_AND_FT0_READINESS.md` records text-export SHA-256 digests (`R3.1-finetuning-decision-package.md`: `b395cc30850cba502427d9ab6904456218137579123b3192bc38e02e43411828`; `R3.1-FT0-authorization-checklist.md`: `6f6c3a57a0bc036ead8af475cd56802b87c0532b1ea34264a93e079aec546a5f`), and `experiments/eg2_research/baselines.py` sets `R3_1_RECONCILIATION_STATUS = "SUBSTANTIVE_TEXT_EXPORT_RECONCILED"`. Because the raw R3.1 `.md` export files are not stored on disk in this worktree, R3.1 requirements are verified directly against `05_R3_1_RECONCILIATION_AND_FT0_READINESS.md` (§1), `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` (§1.3, §2, §3.1–3.2), `docs/research/embeddinggemma2-cookbook-2026-12-01/FINE_TUNING_RESEARCH.md` (§3–§5), `experiments/eg2_research/eval_harness.py`, and `experiments/eg2_research/ft0_package.py`.

Throughout this hardening pass, four distinct scientific layers remain strictly separated:
1. **Statistical Estimands:** Cluster-level retrieval metrics (`P@5`, `MRR`, `nDCG@10`, `hard_negative_confusion_rate`, paired `delta_P@5` CI) over independent query-cluster units (`query_group_ids`), distinct from candidate-pool connected-component diagnostics (`CandidateClusterDiagnostics`).
2. **Sample-Size & Power Assumptions:** Explicit `PowerAssumptionSpec` (`target_delta`, `assumed_sigma_delta`, `alpha`, `target_power`, `two_sided`, `design_effect_note`) evaluated via `assess_statistical_power`, separated from the minimum bootstrap-computability floor (`n_groups >= 10`, `bootstrap_floor_only=True`).
3. **Exploratory Results:** Runs with `n_groups < 10`, `power_spec is None`, `synthetic_only=True`, or unverified observation independence (`query_group_ids=None`) remain diagnostic/exploratory and cannot assert efficacy.
4. **Efficacy Admission:** Fail-closed promotion (`accepted_efficacy_claim`) requiring non-synthetic human-gold data, reconciled R3.1 status, verified observation independence, conditional power assumptions met on both arms, and complete predicate satisfaction (`evaluate_ft1_predicate_matrix` for full FT1 admission; `compare_arms(..., require_complete_predicate_matrix=False)` for explicitly scoped pairwise checks). Proposed numerical thresholds (`+0.10`, `+0.05`, `-0.05`, `-0.03`) remain **`PENDING_OWNER_RATIFICATION`** and are never silently ratified by code.

---

## 1. Summary of Architect Findings & Dispositions

| # | Architect Finding | Verification Status | Exact Code / Doc Paths | Disposition |
|---|---|---|---|---|
| **1** | `eval_harness.compare_arms` does not enforce the full proposed FT1 efficacy predicate matrix | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`PredeclaredThresholds`, `compare_arms`, `ArmComparisonReport`); `11_*` §3.2; `05_*` §1 | **`VERIFIED_AND_HARDENED`** — Added full predicate fields, fail-closed `compare_arms`, and multi-arm `evaluate_ft1_predicate_matrix` without ratifying numerical values. |
| **2** | Group bootstrap associates query-level metrics with multiple relevant candidate groups (non-independent observations) | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`evaluate_arm_rankings`, `_aggregate_slice`); `outputs/eg2_research/lane_b/lane_b_results.json:219-247`; `src/gate0/split.py` (`relation_components`) | **`VERIFIED_AND_HARDENED`** — Eliminated 1:N fan-out; added strict 1:1 `query_group_ids` validation, `observation_independence_verified` gating, and separate 6-axis `CandidateClusterDiagnostics`. |
| **3** | Generic 10-group threshold does not establish adequate statistical power | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`group_bootstrap_ci`, `compare_arms`); `11_*` §2.3 & §3.2 | **`VERIFIED_AND_HARDENED`** — Marked `BootstrapCI.bootstrap_floor_only=True`; added `PowerAssumptionSpec`, `PowerAssessment`, `assess_statistical_power`; amended `11_*` §2.3 so `25–30` groups is not presented as unconditional power proof. |
| **4** | Paired group-level CI, `R0` comparator, `MRR` criteria, critical-slice noninferiority, and hard-negative guards require reconciliation | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`evaluate_arm_rankings`, `compare_arms`, `SliceEvaluation`); `11_*` §3.2; `contracts.py` (`ConceptSpec.hard_negatives`, `TripletRecord`) | **`VERIFIED_AND_HARDENED`** — Added `paired_group_bootstrap_ci`, `strict_p_at_5_by_unit`, `delta_hard_negative_confusion_rate`, `ConceptSpec.hard_negatives` resolution on `test`, `R0` margin & critical-slice enforcement in `PredeclaredThresholds` / `evaluate_ft1_predicate_matrix`. |
| **5** | `validate_mnrl_batches` checks duplicate `concept_id`s only, not multi-label positive/negative compatibility | `CONFIRMED` | `experiments/eg2_research/ft0_package.py` (`validate_mnrl_batches`, `run_ft0_dry_run`); `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §4.3 | **`VERIFIED_AND_HARDENED`** — Added `build_sample_concept_maps(bundle)`, wired into `run_ft0_dry_run`, and extended `validate_mnrl_batches` for multi-label positive/negative/unknown checks across all batch sizes. |
| **6** | Gradient accumulation must not be represented as expanding the in-batch negative pool | `CONFIRMED` | `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §1.3; `experiments/eg2_research/ft0_package.py` | **`VERIFIED_AND_HARDENED`** — Added `MNRLNegativePoolSummary` / `describe_mnrl_negative_pool` and amended `11_*` §1.3 separating optimizer effective batch size from per-anchor negative pool size. |

---

## 2. Detailed Verification & Technical Hardening Record

### Finding 1 — `eval_harness.compare_arms` & Full FT1 Efficacy Predicate Matrix
- **Pre-Fix Defect:** `PredeclaredThresholds` modeled only `min_strict_p_at_5_gain`, `max_broad_p_at_5_regression`, `owner_approved_ref`, and `require_powered_groups`. `compare_arms` computed `delta_mrr` but never gated on it, ignored `hard_negative_confusion_rate`, checked only `overall.broad_inclusive` without checking `concept_family:setting_garment` or `concept_family:non_ballet`, lacked paired CI enforcement, and omitted `R0` cost-justification and `B0` video non-regression guards (`11_*` §3.2). TDD reproduction (`TestFinding1PredicateMatrixAndCompareArms.test_unmodified_compare_arms_gaps_when_mrr_critical_slices_hn_regress`) proved unmodified `compare_arms` returned `accepted_efficacy_claim=True` despite a `-0.20` broad-scene regression on both `concept_family:setting_garment` and `concept_family:non_ballet`.
- **Hardened Contract (`experiments/eg2_research/eval_harness.py`):**
  - Preserved backward-compatible 3–4 arg `PredeclaredThresholds(...)` and `compare_arms(baseline, candidate, *, predeclared_thresholds=None)` signatures.
  - Added `min_mrr_gain`, `max_hard_negative_confusion_increase`, `critical_slice_noninferiority_bounds`, `require_paired_ci_positive`, `min_groups`, `power_spec`, `min_r0_p_at_5_margin`, `max_video_p_at_5_regression`, and `require_complete_predicate_matrix: bool = True` to `PredeclaredThresholds`.
  - Added `delta_hard_negative_confusion_rate`, `paired_group_delta_p_at_5_ci`, `predicate_results`, `power_assessment`, `observation_independence_verified`, and `observation_independence_status` to `ArmComparisonReport` (and `to_dict()` / `comparison_digest`).
  - Under `require_complete_predicate_matrix=True`, standalone `compare_arms` fails closed (`INCOMPLETE_FT1_PREDICATE_MATRIX` when pairwise predicates are omitted; `MULTI_ARM_PREDICATES_REQUIRE_MATRIX_EVALUATOR` because `R0` and video/space-scoping require multi-arm evaluation).
  - Added `evaluate_ft1_predicate_matrix(...)` returning `FT1PredicateMatrixReport` across all 7 predicates of `11_*` §3.2 (with `R0` margin check and `FT1` vs `B0` video non-regression or `image_only_space_scoped=True`).

### Finding 2 — Group Bootstrap Observation Independence & Elimination of 1:N Fan-Out
- **Pre-Fix Defect:** `evaluate_arm_rankings` collected `rel_groups` across all `STRICT`/`BROAD_ONLY` (or all judged) candidates per query and `_aggregate_slice` replicated a single query's `P@5` across every `gid in gids`. In `outputs/eg2_research/lane_b/lane_b_results.json:219-247`, `O06_video_to_video` had `evaluated_query_count = 6` yet reported `bootstrap_p_at_5.n_groups = 7`; similarly `test_eval_harness.py` had 2 scored queries producing `n_groups = 3`. This violated observation independence and ignored the remaining 5 leakage axes in `contracts.validate_group_disjoint_splits`.
- **Hardened Contract (`experiments/eg2_research/eval_harness.py`):**
  - Eliminated 1:N query-to-group fan-out completely.
  - When `query_group_ids=None`: aggregates strictly 1 unit per `query_id` sorted deterministically (keeping `ArmEvaluationReport.report_digest` bit-identical across repeated calls), sets `observation_independence_verified=False`, `observation_unit="query_id"`, and sets `observation_independence_status` to `"SHARED_POOL_MULTI_GROUP_FANOUT_BLOCKED"` when evaluated queries share judged candidates or span `> 1` connected component (otherwise `"UNVERIFIED_QUERY_INDEPENDENCE"`).
  - When `query_group_ids: Mapping[str, str]` is supplied: validates strictly 1:1 non-empty string cluster IDs (rejecting non-mappings, collections, missing scored `query_id`s, or blank strings with `ValueError("INVALID_QUERY_GROUP_IDS:...")`), setting `observation_independence_verified=True` and `observation_unit="explicit_query_cluster"`.
  - Added separate `CandidateClusterDiagnostics` / `CandidateComponentDiagnostic` partitioning `split` samples over all 6 leakage axes via `gate0.split.relation_components` (`cc_0000`, ...) and computing within-component hit rates without replicating full-pool query `P@5` across components (`observation_independence_verified=False`, `CANDIDATE_CLUSTER_POOL_DIAGNOSTIC_ONLY`).
  - `compare_arms` and `evaluate_ft1_predicate_matrix` block `accepted_efficacy_claim=True` whenever `observation_independence_verified=False`.

### Finding 3 — Minimum Bootstrap Floor vs. Statistical Power Assumptions
- **Pre-Fix Defect:** `group_bootstrap_ci` used `n_groups < 10` -> `UNDERPOWERED_EXPLORATORY` vs `>= 10` -> `GROUP_BOOTSTRAP_OBSERVED`, and `compare_arms` treated `cand_power != "UNDERPOWERED_EXPLORATORY"` as passing `require_powered_groups=True`. Simultaneously, `11_*` §2.3 framed `Tier 2` (`test >= 25–30`) as satisfying ~80% power for `+0.10` without foregrounding that `25–30` corresponds to a one-sided normal approximation at $\sigma_\Delta \le 0.20$–$0.22$ (`32` and `38` groups under two-sided $\alpha=0.05$).
- **Hardened Contract (`experiments/eg2_research/eval_harness.py`, `11_*` §2.3):**
  - Preserved `group_bootstrap_ci`'s `GROUP_BOOTSTRAP_OBSERVED` label at `n_groups >= 10` for backward compatibility while marking `BootstrapCI.bootstrap_floor_only=True`.
  - Added `PowerAssumptionSpec`, `PowerAssessment`, and `assess_statistical_power(...)` using stdlib `statistics.NormalDist().inv_cdf` (zero `scipy` dependency) to distinguish `UNDERPOWERED_EXPLORATORY`, `EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED`, and `CONDITIONAL_POWER_ASSUMPTIONS_MET`.
  - Wired `assess_statistical_power` into `compare_arms` and `evaluate_ft1_predicate_matrix` so `require_powered_groups=True` checks both baseline and candidate arms and blocks `accepted_efficacy_claim=True` on both `UNDERPOWERED_EXPLORATORY` and `EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED`.

### Finding 4 — Paired Cluster CI, `R0`, `MRR`, Critical Slices & Hard-Negative Guards
- **Pre-Fix Defect:** `compare_arms` computed unpaired point deltas only; lacked `paired_group_bootstrap_ci`; ignored `delta_mrr`, critical slices, and `delta_hard_negative_confusion_rate`; and `evaluate_arm_rankings` populated `hard_negs_by_concept` solely from `t.split == split` triplets (which is empty on `test` whenever `validate_dataset_bundle(require_training_rights=True)` enforces train-only triplets).
- **Hardened Contract (`experiments/eg2_research/eval_harness.py`):**
  - Added `paired_group_bootstrap_ci` over aligned identical cluster keys and exposed `strict_p_at_5_by_unit` on `ArmEvaluationReport`.
  - Added `delta_hard_negative_confusion_rate` to `ArmComparisonReport` and enforced `max_hard_negative_confusion_increase`, `min_mrr_gain`, `critical_slice_noninferiority_bounds` (failing closed on missing or empty critical slices), `min_r0_p_at_5_margin`, and `max_video_p_at_5_regression`.
  - Added `_resolve_hard_negatives_by_concept` resolving per-concept hard negatives on `split` in priority order: (1) explicit `hard_negative_sample_ids_by_concept`, (2) split-scoped `TripletRecord`s, (3) `ConceptSpec.hard_negatives` (direct `sample_id` in `split`, or `concept_id`/`canonical_fr` resolved to split samples carrying `STRICT`/`BROAD_ONLY` judgments on that concept), and (4) `IRRELEVANT` top-10 fallback when steps 1–3 are empty. `contracts.py` remains untouched.

### Finding 5 — Multi-Label MNRL Batch Compatibility
- **Pre-Fix Defect:** `ft0_package.validate_mnrl_batches` checked only `triplet.concept_id in seen_concepts` for `len(batch) > 1`. Because `10_BALLET_ONTOLOGY_AND_LABEL_STRATEGY.md` §4.3 establishes multi-label still frames (e.g., `arabesque` + `pointe_demi_pointe` + `tutu` + `theatre`), batches with distinct `concept_id`s could still induce in-batch false negatives, duplicate positive anchors, or `UNKNOWN` positive/negative pairs, and `run_ft0_dry_run` did not derive per-sample concept compatibility maps.
- **Hardened Contract (`experiments/eg2_research/ft0_package.py`):**
  - Added `SampleConceptMaps` and `build_sample_concept_maps(bundle)` deriving `sample_positive_concepts` (from `STRICT`/`BROAD_ONLY` judgments + `train` `TripletRecord.positive_sample_id`), `sample_unknown_concepts` (`UNKNOWN`/`UNJUDGED`), and `sample_negative_concepts` (`IRRELEVANT`).
  - Extended `validate_mnrl_batches` (preserving 2-arg backward compatibility) with `sample_positive_concepts`, `sample_unknown_concepts`, `sample_negative_concepts`, `require_explicit_negative_verified`, and `reject_duplicate_positives`, enforcing per-triplet compatibility across all batch sizes and cross-triplet multi-label compatibility whenever `len(batch) > 1`.
  - Wired `build_sample_concept_maps(bundle)` into `run_ft0_dry_run` (`require_verified_negatives=False` default so legacy test bundles without `train` `IRRELEVANT` judgments remain valid while catching positive/unknown collisions).

### Finding 6 — Gradient Accumulation vs. Contrastive Negative Pool Size
- **Pre-Fix Defect:** `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §1.3 stated that effective batch sizes larger than `6` must come from `gradient_accumulation_steps` or `batch_size=1` hard negatives without distinguishing optimizer effective batch size from InfoNCE negative pool size. Under standard `MultipleNegativesRankingLoss`, `gradient_accumulation_steps` averages micro-batch gradients and does **not** enlarge the per-anchor contrastive negative pool (`per_device_train_batch_size - 1` in-batch negatives; cross-batch memory / GradCache is `NOT_OBSERVED`).
- **Hardened Contract (`experiments/eg2_research/ft0_package.py`, `11_*` §1.3 Amendment):**
  - Added `MNRLNegativePoolSummary` and `describe_mnrl_negative_pool(...)` explicitly separating `optimizer_effective_batch_size = per_device_train_batch_size * gradient_accumulation_steps` from `in_batch_negatives_per_anchor = per_device_train_batch_size - 1` and `contrastive_negatives_per_anchor = (per_device_train_batch_size - 1) + explicit_negatives_per_triplet`, with `gradient_accumulation_expands_negative_pool = False` and `cross_batch_memory_enabled = False`.
  - Appended attributable amendment to `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §1.3 while preserving original historical text verbatim.
