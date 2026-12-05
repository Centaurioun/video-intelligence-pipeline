# Consolidated Owner Decision Package & Resumable Handoff (`M-Docs-Close`)

**Date:** 2026-12-05  
**Program:** VIP EG2 — Scientific Hardening and Next Experimental Frontier  
**Worktree / Branch:** `<vip-research-worktree>` (`embeddinggemma2_multimodal_research`)  
**Base Commit:** `57383808f3342af8406c20c04a3b5e942fe1798a` (tree `3fba723be396daa77336f088accffd21829f004a`)  
**Non-Activation Status:** `OFFLINE_HARDENING_AND_PROPOSAL_PACKAGE_READY`  
(`real_model_probes_executed = false` | `ft1_training_executed = false` | `real_media_acquired = false` | `canonical_vip_modified = false` | `remote_push_executed = false`)

> **Preservation & Authority Guarantee:** All accepted `M0`/`M1`, `FT0` (`08_FT0_TERMINAL_HANDOFF.md`), and synthetic `M2` Lane B (`12_M2_LANE_B_FEASIBILITY_REPORT.md`, `14_RESUMABLE_HANDOFF_LANE_A_B.md`, `outputs/eg2_research/lane_b/*`) artifacts and negative findings remain intact. Methodological corrections are recorded via attributable amendments rather than rewriting historical evidence. The five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) remain distinct from `NOT_OBSERVED`.

---

## Executive Summary of Program Deliverables (`1`–`6`)

| # | Deliverable | Primary Artifacts | Verified Outcome |
|---|---|---|---|
| **1** | **Verified Architect Findings (6/6 `CONFIRMED`)** | `15_ARCHITECT_FINDINGS_AND_EVAL_HARDENING.md`, `11_*` (Amendment) | All 6 Architect findings reproduced against code and R3.1 specs (`05_*`, `11_*`, `FINE_TUNING_RESEARCH.md`) with explicit dispositions separating estimands, power assumptions, exploratory results, and efficacy admission. |
| **2** | **Targeted Tested Eval & Fusion Hardening** | `experiments/eg2_research/{eval_harness,ft0_package,integration_candidates}.py`, `tests/eg2_research/test_lane_{a_eval_hardening,c_fusion_and_probes,ab_challenger}.py` | Eliminated 1:N bootstrap fan-out, enforced 7-predicate FT1 matrix evaluator, added multi-label MNRL compatibility & negative-pool contract, fixed 4 `calibrated_late_fuse` defects, and added 6-axis `O06` source-disjoint guards. |
| **3** | **Practical FT1 Pilot Acquisition & Annotation Package** | `17_LANE_B_PRACTICAL_FT1_PILOT_PACKAGE.md`, `pilot_package/{01..08}_*`, `pilot_package/source_reconsideration_matrix.json` | Operationalized non-engineer capture/SME/rights/annotation artifacts, 41-source reconsideration across 4 legal/policy dimensions, Stage 1A -> 1B -> Tier 2 staged gates (`G1`–`G3`), and transparent workload estimates. |
| **4** | **Decision-Ready Bounded Probe Designs (`P1`–`P3`)** | `16_LANE_C_MULTIMODAL_RECONCILIATION_AND_PROBES.md`, `12_*` (§11 Amendment), `13_*`, `integration_candidates.py` | Reconciled `O09`, `O05` matched-query contrast, `O06` `2/6` phase variants, and MediaPipe ROI/temporal geometry; encoded fail-closed `PROPOSAL_ONLY_NOT_EXECUTED` specs for `P1`, `P2`, and `O22`-gated `P3`. |
| **5** | **Updated `O01`–`O28` Dispositions & Dependencies** | `02_OPPORTUNITIES_O01_TO_O28_REGISTER.md`, `opportunities_o01_o28.json` | Updated `O02`, `O05`, `O06`, `O08`, `O09`, `O10`, `O11`, `O12`, `O19`, `O22`, `O28` with strict 28/28 Markdown/JSON parity (`test_m0_opportunities_schema.py` passes) and all prior negative findings preserved. |
| **6** | **Consolidated Owner Decision Request** | Section 6 below | Single bounded authorization request offering clear non-mutating options for Stage 1A adult benchmark pilot (`O22`) and/or bounded offline probes (`P1`, `P2`), with exact ceilings and stop conditions. |

---

## 1. Deliverable 1 — Verified Architect Findings (`6/6 CONFIRMED`) & Layer Separation

Verification against `05_R3_1_RECONCILIATION_AND_FT0_READINESS.md` (§1), `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` (§1.3, §2, §3.1–3.2), `FINE_TUNING_RESEARCH.md` (§3–§5), `experiments/eg2_research/eval_harness.py`, and `experiments/eg2_research/ft0_package.py` (`15_ARCHITECT_FINDINGS_AND_EVAL_HARDENING.md`):

*(Provenance note: Raw R3.1 `.md` exports are not stored on disk in this worktree; SHA-256 digests are anchored in `05_*` and `baselines.py:R3_1_RECONCILIATION_STATUS = "SUBSTANTIVE_TEXT_EXPORT_RECONCILED"`.)*

| # | Finding | Status | Exact Code / Doc Paths | Disposition |
|---|---|---|---|---|
| **1** | `eval_harness.compare_arms` does not enforce the full proposed FT1 efficacy predicate matrix | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`PredeclaredThresholds`, `compare_arms`, `ArmComparisonReport`, `evaluate_ft1_predicate_matrix`); `11_*` §3.2 | **`VERIFIED_AND_HARDENED`** — Added full predicate fields, fail-closed `compare_arms` (`INCOMPLETE_FT1_PREDICATE_MATRIX` / `MULTI_ARM_PREDICATES_REQUIRE_MATRIX_EVALUATOR`), and 7-predicate `evaluate_ft1_predicate_matrix`. |
| **2** | Group bootstrap associates query-level metrics with multiple relevant candidate groups (non-independent observations) | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`evaluate_arm_rankings`, `_aggregate_slice`); `outputs/eg2_research/lane_b/lane_b_results.json:219-247`; `src/gate0/split.py` (`relation_components`) | **`VERIFIED_AND_HARDENED`** — Eliminated 1:N query-to-group fan-out (`query_id` fallback when `query_group_ids=None`); added strict 1:1 `query_group_ids` validation, `observation_independence_verified` promotion gate, and separate 6-axis `CandidateClusterDiagnostics`. |
| **3** | Generic 10-group threshold does not establish adequate statistical power | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`group_bootstrap_ci`, `assess_statistical_power`, `PowerAssumptionSpec`); `11_*` §2.3 & §3.2 | **`VERIFIED_AND_HARDENED`** — Marked `BootstrapCI.bootstrap_floor_only=True`; added stdlib-only `assess_statistical_power`; amended `11_*` §2.3 (`25–30` groups = one-sided $\alpha=0.05$ at $\sigma_\Delta \le 0.20\text{–}0.22$; two-sided requires `32`–`38` groups). |
| **4** | Paired group-level CI, `R0` comparator, `MRR` criteria, critical-slice noninferiority, and hard-negative guards require reconciliation | `CONFIRMED` | `experiments/eg2_research/eval_harness.py` (`paired_group_bootstrap_ci`, `strict_p_at_5_by_unit`, `_resolve_hard_negatives_by_concept`, `compare_arms`, `evaluate_ft1_predicate_matrix`); `contracts.py` (`ConceptSpec.hard_negatives`, `TripletRecord`) | **`VERIFIED_AND_HARDENED`** — Added paired cluster CI, `delta_hard_negative_confusion_rate`, `test`-split `ConceptSpec.hard_negatives` resolution, `R0` margin, `MRR` guard, and fail-closed critical slices (`concept_family:setting_garment`, `concept_family:non_ballet`). |
| **5** | `validate_mnrl_batches` checks duplicate `concept_id`s only, not complete multi-label positive/negative compatibility | `CONFIRMED` | `experiments/eg2_research/ft0_package.py` (`validate_mnrl_batches`, `build_sample_concept_maps`, `run_ft0_dry_run`); `10_*` §4.3 | **`VERIFIED_AND_HARDENED`** — Added `build_sample_concept_maps(bundle)` (wired into `run_ft0_dry_run`) and multi-label positive/negative/`UNKNOWN` checks across all batch sizes (`batch_size >= 1`). |
| **6** | Gradient accumulation must not be represented as expanding the in-batch negative pool | `CONFIRMED` | `11_FT1_DATASET_AND_EXPERIMENTAL_PROPOSAL.md` §1.3 (Amended); `experiments/eg2_research/ft0_package.py` (`describe_mnrl_negative_pool`, `MNRLNegativePoolSummary`) | **`VERIFIED_AND_HARDENED`** — Explicitly separated optimizer effective batch (`per_device_train_batch_size * gradient_accumulation_steps`) from per-anchor contrastive negative pool (`(per_device_train_batch_size - 1) + explicit_negatives_per_triplet`). |

**Strict Four-Layer Scientific Separation Maintained Across Code & Docs:**
1. **Statistical Estimands:** Cluster-level retrieval metrics over 1:1 `query_group_ids` (`paired_group_bootstrap_ci`, `delta_mrr`, `delta_hard_negative_confusion_rate`), separate from candidate-pool connected components (`CandidateClusterDiagnostics`).
2. **Sample-Size & Power Assumptions:** `PowerAssumptionSpec` evaluated via `assess_statistical_power` (`CONDITIONAL_POWER_ASSUMPTIONS_MET` vs `EXPLORATORY_MINIMUM_MET_POWER_UNVERIFIED` vs `UNDERPOWERED_EXPLORATORY`), separate from the `n_groups >= 10` bootstrap-computability floor.
3. **Exploratory Results:** `synthetic_only=True`, `n_groups < 10`, `power_spec=None`, or `query_group_ids=None` runs remain diagnostic/exploratory and never assert efficacy.
4. **Efficacy Admission:** Fail-closed via `evaluate_ft1_predicate_matrix` (or explicitly scoped `compare_arms(..., require_complete_predicate_matrix=False)`). Proposed numerical values (`+0.10` `P@5`, `+0.05` `MRR`, `+0.05` `R0` margin, `-0.05` broad/critical-slice bound, `-0.03` video bound) remain **`PENDING_OWNER_RATIFICATION`** and are never silently ratified.

---

## 2. Deliverable 2 — Targeted Tested Evaluation & Fusion Improvements

All code changes remain strictly inside `experiments/eg2_research/` (zero `src/`, `schemas/`, `scripts/`, or `outputs/` edits), preserving stdlib + NumPy-only top-level imports and full backward compatibility across pre-existing test suites:

1. **`experiments/eg2_research/eval_harness.py` & `ft0_package.py` (`test_lane_a_eval_hardening.py` — 17 tests passing):**
   - Eliminated 1:N query-to-group fan-out; enforces 1:1 `query_group_ids` (`INVALID_QUERY_GROUP_IDS`, `SHARED_POOL_MULTI_GROUP_FANOUT_BLOCKED`); adds 6-axis `CandidateClusterDiagnostics`, `PowerAssumptionSpec`, `assess_statistical_power`, `paired_group_bootstrap_ci`, `evaluate_ft1_predicate_matrix`, `ConceptSpec.hard_negatives` resolution on `test`, `build_sample_concept_maps`, multi-label `validate_mnrl_batches`, and `describe_mnrl_negative_pool` (including Challenger boundary regressions for hard-negative confusion guard, query-cluster-map parity, float64/degenerate power bounds, and `IRRELEVANT` positive MNRL rejection).
2. **`experiments/eg2_research/integration_candidates.py` (`test_lane_c_fusion_and_probes.py` — 9 tests passing with expanded boundary assertions; `test_lane_ab_challenger.py` — 9 tests passing):**
   - **`calibrated_late_fuse` (4 demonstrated defects fixed):**
     1. Exposes `is_empirically_calibrated=False` / `calibration_status="UNVALIDATED_HEURISTIC_DEFAULT"` on `0.70`/`0.30` weights (rejects `is_empirically_calibrated=True` without explicit calibration label).
     2. Gates flat/constant text arms (`gate_constant_text=True`, `CONSTANT_TEXT_SPREAD`) and surfaces `DEFAULT_THRESHOLDS_NO_MAGNITUDE_GATE` when `(-1.0, 0.0)` defaults perform no magnitude/margin gating.
     3. Restricts `all_cids` strictly to active arms (never pulling candidates from gated/zero-weight arms), normalizes single-active-arm weights to `1.0` without `0.0` fabrication, and replaces missing-candidate `0.0` substitution with scale-safe negative-score `arm_min_penalty` (`math.nextafter` + relative margin, including `-sys.float_info.max` boundary protection) or `require_intersection`, preserving parity between `"calibrated_score"` (`"linear_weighted"`) and `"weighted_rrf"`.
     4. Separates `fusion_semantics="compensatory_weighted_ranking"` from `"conjunctive_threshold_gated"` (`conjunctive_min_image_score`, `conjunctive_min_text_score`, `conjunctive_filter_mode`, `conjunctive_satisfied`).
   - **`O06` Source-Family Disjoint Helpers:** Optional 6-axis fields on `CandidateRecord` plus `exclude_same_source_candidates` and `assert_reference_query_source_disjoint` (`SAME_SOURCE_VARIANT_DETECTED`), checking `ReferenceQuery`/`CandidateRecord` and full 6-axis `DatasetBundle` connected components.
   - **Design-Only Probe Spec Builders:** `ProbeBudgetSpec`, `BoundedProbeSpec`, `validate_probe_spec` (including `max_mps_seconds` cap enforcement), `build_o09_diagnostic_probe_spec` (P1), `build_o05_matched_query_roi_probe_spec` (P2), and `build_o06_source_disjoint_probe_spec` (P3), all failing closed with `proposal_only=True`, `execution_authorized=False`, `add_timestamps=False`.

---

## 3. Deliverable 3 — Practical FT1 Pilot Acquisition & Annotation Package (`17_*` & `pilot_package/*`)

1. **Operational Artifacts (`docs/research/eg2-multimodal-research-2026-12-04/pilot_package/`, `test_lane_b_pilot_package.py` — 7 tests passing):**
   - `01_ballet_sme_concept_review_worksheet.md` — Plain-language SME review & signoff for the `6` static concepts, `FT2` dynamic exclusions, 5 school variants (`Vaganova`, `RAD`, `Cecchetti`, `French`, `ABT`), and Turkish disambiguation (`arabesk`, `pile`, `puant`).
   - `02_performer_capture_checklist.md` — Coordinator/photographer/videographer pre-shoot, on-set (`18+` visual ID check without retaining scans, 4-part consent/GDPR Art. 6/9/13/17 + EDPB 28/2024 release), and raw-vault checklist.
   - `03_pose_by_pose_shot_list.md` — Shot table for all `6` static poses + near-neighbor hard negatives + studio/stage/tutu/barre/non-ballet controls with mandatory full-body + floor-contact framing.
   - `04_positive_and_hard_negative_matrix.md` — Reviewer reference for `STRICT`, `BROAD_ONLY`, `IRRELEVANT`, and `UNKNOWN` (blank grade) criteria.
   - `05_annotation_and_adjudication_template.csv` — Reviewer spreadsheet matching `contracts.JudgmentRecord` (worked `UNKNOWN`/`UNJUDGED -> blank grade` rows, zero raw paths).
   - `06_asset_rights_and_training_permission_checklist.csv` — Per-asset clearance ledger separating **Copyright**, **Performer Consent**, **Privacy/GDPR & 18+**, and **Project Policy**, mapping 1:1 to `contracts.RightsRecord`.
   - `07_pilot_dataset_manifest_template.json` — Validated synthetic-placeholder `DatasetBundle` passing `cli.load_dataset_bundle_json` + `contracts.validate_dataset_bundle(..., require_training_rights=True)` across `train`/`val`/`test`. *(Engineering note: real non-synthetic ingestion requires setting `derived_artifact_cleared=True` and `retention_deletion_ref` via Python `RightsRecord` construction or extending `cli._parse_rights`.)*
   - `08_capture_and_annotation_workload_estimate.md` — Transparent role-by-role effort model (`ASSUMED_PLANNING_ESTIMATE`, `NOT_OBSERVED` empirically).
   - `source_reconsideration_matrix.json` — Asset-by-asset audit of all `41` sources in `dataset_suitability_register.json` across the 4 separated legal/policy dimensions.

2. **41-Source Reconsideration Summary (`source_reconsideration_matrix.json`):**
   - **`PRIMARY_COMMISSIONED_PATH` (`1`):** `commissioned_adult_demonstrator_corpus` (primary source for all FT1 static pose positives and paired anatomical hard negatives).
   - **`BILATERAL_OUTREACH_CANDIDATE` (`10`):** `ujannchor` (direct bilateral outreach to 18+ soloists/companies for raw media + fresh `O22` labels — never YouTube scraping or CC-NC-SA labels), `aist_dance_db` / `aist_plusplus` (bilateral contract for non-ballet studio hard negatives only), and MoCap/lab priors (`imperial_dance`, `finedance`, `dd100_duolando`, `dancedb_ucy`, `cmu_mocap`, `human3_6m`, `amass`) only if separately justified/authorized.
   - **`ASSET_LEVEL_NON_IDENTIFIABLE_CONTROL_AUDIT` (`6`):** `wikimedia_commons_ballet`, `smithsonian_open_access`, `library_of_congress`, `europeana`, `internet_archive`, `nypl_digital_collections` — barred in bulk for dancers, but individual `CC0 1.0` / `CC BY 4.0` / Public Domain **non-person** control items (empty studios, unoccupied stages, isolated tutus/instruments; zero `CC BY-SA`, zero living identifiable people, zero minors) can pass `06_*` audit.
   - **`CATEGORICALLY_DISQUALIFIED` (`24`):** ToS-barred scraping platforms (`unsplash`, `pexels`, `pixabay`, `openverse`, `jacobs_pillow_dance_interactive`) and YouTube/minors/zero-ballet corpora (`kinetics_400_600_700`, `lets_dance`, `coco_wholebody`, `mpii_human_pose`, `finegym`, etc.).

3. **Staged Pilot & Go / No-Go Gates (`17_*` §§4–6):**
   - **Stage 1A (Eval-Only Benchmark Pilot):** `12–15` independent adult groups (`test` split only, `~72–120` stills, validated via `validate_group_disjoint_splits(..., required_splits=frozenset({"test"}))`; `~40–68` `ASSUMED_PLANNING_ESTIMATE` person-hours). Clears the `n_groups < 10` bootstrap error floor while remaining **exploratory / NOT powered for `+0.10` efficacy claims**. Gate `G2` checks `kappa >= 0.75`, `alpha >= 0.75`, and whether frozen `B1`/`R0` already saturate `test` before shooting `train`/`val`.
   - **Stage 1B / Tier 1 (3-Split `FT1` Plumbing Pilot):** `44–48` total groups (`train >= 24`, `val >= 10`, `test = 10–14`, `~180–280` stills, `~124–186` cumulative / `+77–124` incremental hours). Validates 3-split `FT1` `S1` plumbing (`exploratory only`).
   - **Conditional Tier 2 (Primary Efficacy Scale-Up):** `105–145` total groups (`train >= 60–90`, `val >= 20–25`, `test >= 25–30`, `~750–1,080` stills, `~330–580` cumulative / `+206–395` incremental hours), triggered **only** if Gate `G3` confirms `val` non-shortcut learning and `assess_statistical_power` (`PowerAssumptionSpec` + observed $\hat{\sigma}_\Delta$) fits Owner budget.

---

## 4. Deliverable 4 — Decision-Ready Bounded Experiment Proposals (`P1`–`P3`) & Reconciliation

1. **Key Lane C Reconciliations (`12_*` §11 & `16_*` §§1–4):**
   - **`O09` Correction:** Interleaved `"{text} <|image|>"` embeddings were **not** identical to `image_only` (`cos(inter, img) = 0.828407–0.891150 < 1.0`, `cos(inter, txt) = 0.762341–0.825573`); `delta = 0.0` measured discrete retrieval metrics and `6/6` `top1` match on the 9-video pool; `text_only` used `prompt_name="Retrieval-query"` while `interleaved_eg2` used `prompt_name=None`; processor token receipts were `NOT_OBSERVED` (`null` in `inference_receipts.jsonl:33–50`).
   - **`O05` Matched-Query Reconciliation:** Original `silhouette_over_bg_margin = -0.011721` subtracted across two different queries (`img_arabesque_stage` vs `img_arabesque_studio`). Fixed query `img_arabesque_stage` scored `P@1 = 1.0` (same-pose/diff-bg `0.897066` > diff-pose/same-bg), while `img_arabesque_studio` lacked `vid_arabesque_stage_vfr` in pool (`NOT_OBSERVED`). Distinct RGB silhouette colors and CFR-vs-VFR container pairing confounded the synthetic pool.
   - **`O06` Source-Family Disclosure:** `2/6` queries (`q_vid_retire_phase1`, `q_vid_plie_phase1`) matched candidates with identical `source_revision_sha256` and static-pose pixels; true cross-source `P@1` was `2/4 = 50%`, and `eval_harness.py` remediated the `n_groups=7` candidate fan-out artifact.
   - **MediaPipe ROI & Temporal Geometry Synthesis:** `CropTransform` padded ROI (`60/60` studio vs `0/60` dark stage, `absence_claim_permitted=False`, `performer_identity_established=False`) must remain paired with full-frame context (floor/barre/ensemble) and pre-frozen blinded rectangles on identical `SOURCE_PTS` (unblocking MR01 Factor C). `EG2` `280t` (`4,130` tokens, `~2.39x`, `7.06 GiB`, MR01 Factor B `-0.017802` / max rank shift `13` unjudged) stays opt-in behind `BF16 + 140t + add_timestamps=False`. MediaPipe `440M` lacks a native video API (`0.996997` 4-frame reversal), and `max()` across `10x` `FINE` sub-windows per `CONTEXT` parent inflates extreme values.

2. **Bounded Probe Proposals (`PROPOSAL_ONLY_NOT_EXECUTED`, `execution_authorized = false`):**

| Probe ID | Builder (`integration_candidates.py`) | Status | Hard Ceilings | Primary Metrics & Stop Conditions |
|---|---|---|---|---|
| **Probe P1** (`O09` Diagnostic) | `build_o09_diagnostic_probe_spec` | **Design Ready** (`PROPOSAL_ONLY_NOT_EXECUTED`) | `<= 36` encoded inputs, `<= 120.0 s` `LOCAL_MPS` BF16, `0` weight updates (`model.safetensors` SHA-256 verified), `HF_HUB_OFFLINE=1` | 7 diagnostic arms (`prompt_name`, `<|image|>` prefix/suffix, empty-text ablation, descriptive vs contradictory text); captures `input_ids` / soft-token counts. Halt on ceiling breach or weight drift; reject single-vector interleaving permanently if text-ablated `cos` stays ~`1.0`. |
| **Probe P2** (`O05`/`O11` ROI) | `build_o05_matched_query_roi_probe_spec` | **Design Ready** (`PROPOSAL_ONLY_NOT_EXECUTED`; requires pre-frozen blinded `CropTransform` digest) | `<= 32` encoded inputs, `<= 120.0 s` `LOCAL_MPS` BF16 `140t`, `0` weight updates, `HF_HUB_OFFLINE=1` | Fixed-query 2×2 matched pose-vs-bg cells with luminance/color-neutralized & container-matched controls, plus blinded `CropTransform` (`padding_ratio=0.15`) vs full-frame on identical `SOURCE_PTS`. Halt on unblinded ROI, missing pre-freeze digest, or `NO_DETECTION` absence claims. |
| **Probe P3** (`O06`/`O10` Source-Disjoint) | `build_o06_source_disjoint_probe_spec` | **`BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT`** | `<= 32` encoded inputs, `<= 180.0 s` `LOCAL_MPS` BF16 `140t`, `0` weight updates | `CONTEXT`/`ACTION`/`FINE` per-profile parent-dedup evaluation on cleared adult `O22` clips enforcing `assert_reference_query_source_disjoint`. Halt immediately if `O22` human-labeled pilot clips are absent, `SAME_SOURCE_VARIANT_DETECTED` fires, or raw `max()` sub-window pooling is attempted. |

---

## 5. Deliverable 5 — Updated `O01`–`O28` Dispositions, Dependencies & Preserved Negative Findings

- **Strict 28/28 Parity Preserved:** `docs/research/eg2-multimodal-research-2026-12-04/02_OPPORTUNITIES_O01_TO_O28_REGISTER.md` and `opportunities_o01_o28.json` (`schema_version: 1`, `generated_date: "2026-12-05"`, `3 REUSE + 5 ADAPT + 1 BUILD + 9 EXPERIMENT + 10 DEFER = 28`) pass `test_m0_opportunities_schema.py` 4/4.
- **Summary of Updated Opportunities & Exact Remaining Dependencies:**

| ID | Milestone / Class | Updated Evidence State (`opportunities_o01_o28.json`) | Exact Remaining Dependencies Before Promotion / Next Stage |
|---|---|---|---|
| **`O02`** | `M1` / `BUILD` | `MEASURED_LANE_B_SYNTHETIC_LIFT_PENDING_SME_AND_M3_REAL_ARCHIVE` | `O01`; Ballet SME signoff on `ballet_concept_ontology_v2.json` via `pilot_package/01_*`. |
| **`O05`** | `M3` / `EXPERIMENT` | `MATCHED_QUERY_RECONCILED_AND_PROBE_P2_DESIGN_READY` | `O01`; `O22`; Owner bounded execution grant for Probe P2 (`<= 32` inputs, blinded `CropTransform` manifest). |
| **`O06`** | `M3` / `EXPERIMENT` | `SOURCE_DISJOINT_HARDENED_2_OF_4_CROSS_SOURCE_P1_PROBE_P3_BLOCKED_ON_O22` | `O01`; `O05`; `O22` (`BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT` for Probe P3). |
| **`O08`** | `M3` / `EXPERIMENT` | `FT0_CLOSED_EVAL_AND_MNRL_HARDENED_FT1_PROPOSAL_AND_PILOT_PACKAGE_READY_NOT_EXECUTED` | `O01`; `O22`; `O28` (`G1`–`G3` staged adult pilot); SME signoff (`01_*`); Owner ratification of `PredeclaredThresholds.owner_approved_ref`, `PowerAssumptionSpec`, and FT1 compute/data grant. |
| **`O09`** | `M3` / `EXPERIMENT` | `O09_CORRECTED_CALIBRATED_FUSION_HARDENED_AND_PROBE_P1_DESIGN_READY` | `O05`; `O04`; `O22`; Owner grant for Probe P1 (`<= 36` inputs) and `val`-split calibration before claiming empirical fusion weights. |
| **`O10`** | `M3` / `EXPERIMENT` | `NEGATIVE_DIRECTIONAL_AND_TEMPORAL_GEOMETRY_SYNTHESIZED_PROBE_P3_BLOCKED_ON_O22` | `O01`; `O22` (directional motion remains held by `TemporalDirectionUnsupportedError`). |
| **`O11`** | `M3` / `EXPERIMENT` | `ROI_SYNTHESIZED_BLINDED_PROBE_P2_DESIGN_READY` | `O01`; `O10`; `O22`; Pre-frozen blinded `CropTransform` manifest & Probe P2 Owner grant. |
| **`O12`** | `M2` / `ADAPT` | `MEASURED_LANE_B_140_VS_280_AND_MR01_FACTOR_B_SYNTHESIZED` | `O01` (`BF16 + 140t + add_timestamps=False` locked default; `280t` opt-in unjudged). |
| **`O19`** | `M3` / `EXPERIMENT` | `R0_MATRIX_GATE_WIRED_AND_STAGE1A_HEADROOM_GATE_DEFINED` | `O01`; `O02`; `O22` (Stage-1A benchmark headroom gate `G2`). |
| **`O22`** | `M2` / `ADAPT` | `OPERATIONAL_PILOT_TEMPLATES_AND_CLUSTER_INDEPENDENCE_GATE_READY_PENDING_SME_AND_OWNER` | `O01`; SME signoff (`pilot_package/01_*`); Owner authorization for Stage 1A (`12–15` adult groups, `kappa/alpha >= 0.75`). |
| **`O28`** | `DEFER` / `DEFER` | `PRACTICAL_STAGED_PILOT_PACKAGE_AND_41_SOURCE_RECONSIDERATION_READY_PENDING_OWNER_GRANT` | `O08`; `O22`; `G1`–`G3`; `18+` `RightsRecord` (`derived_artifact_cleared=True`, `retention_deletion_ref`, per-asset `06_*`) and empirical power check. |

- **Preserved Negative Findings & `14_*` Closure:** All 19 historical & Lane A/B negative/inconclusive findings cataloged in `14_RESUMABLE_HANDOFF_LANE_A_B.md` §4 remain preserved intact, alongside the 6 Architect findings and Lane C refinements (`O05` cross-query/color/container confounders, `O06` `2/6` same-source phase variants / `50%` cross-source `P@1`, `O09` prompt asymmetry and unmeasured token counts, and `calibrated_late_fuse` unvalidated heuristic weight disclosure).

---

## 6. Deliverable 6 — One Consolidated Owner Decision Request

This research hardening cycle is **complete and offline**. No real media has been acquired, no real model probes or `FT1` training have run, and `src/vip_fvs/*` remains untouched. To advance either empirical diagnostic evidence or real ballet benchmark ground truth, please select **one** bounded authorization option below:

### Decision Matrix (Select One Option)

| Option | Authorized Scope | Hard Ceilings & Cost Envelope | Mandatory Stop / Gate Conditions | Explicitly Remains Prohibited / Deferred |
|---|---|---|---|---|
| **Option 0 — Hold Offline Freeze** *(Default without Owner grant)* | Keep repo at hardened offline state (`0` model runs, `0` media acquisition, `0` shoots). | `0` MPS sec, `0` person-hours, `$0` spend, `0` network egress. | N/A | All real inference, media acquisition, SME/shoot commissioning, `FT1` training, and canonical `src/vip_fvs/*` edits. |
| **Option A — Stage 1A Adult Benchmark Pilot (`SME + O22`)** | 1. Execute Ballet SME concept review (`pilot_package/01_*`) + Legal/Retention signoff (**Gate `G1`**).<br>2. Upon `G1` pass, commission/acquire **`12–15` independent adult (`18+`) groups** (`~72–120` stills, `test` split only, optionally including `<= 20` individually verified `CC0`/`CC BY 4.0` non-person controls via `06_*`).<br>3. Run blind dual-reviewer `O22` annotation (`05_*`) and frozen `B0`/`B1`/`R0` evaluation via `eval_harness.py` (`query_group_ids` 1:1). | • `12–15` `test` groups (`0` `train`/`val` groups)<br>• `~72–120` kept stills<br>• `~40–68` person-hours (`ASSUMED_PLANNING_ESTIMATE`)<br>• `0` training steps / `0` cloud transfer (`LOCAL_MPS` BF16 eval only for `B0`/`B1`/`R0`)<br>• `minors_excluded = true` | Halt before capture if `G1` fails (`01_*` or `RETENTION-POLICY-V1` unsigned). Halt before Stage 1B if **Gate `G2`** fails (`kappa < 0.75` or `alpha < 0.75`, any `SplitLeakageError`/rights gap, or frozen `B1`/`R0` already saturates target `test` headroom). | Stage 1B/Tier 1 (`44–48` groups), Tier 2 (`105–145` groups), `FT1` training, Colab GPU / cloud transfer, YouTube/stock scraping, and `src/vip_fvs/*` promotion. |
| **Option B — Bounded Offline Model Probes (`P1` + `P2` Only)** | Execute strictly offline `LOCAL_MPS` BF16 diagnostic probes:<br>1. **Probe P1** (`O09` 7-arm prompt routing, processor `input_ids`/tokenization, text-ablation).<br>2. **Probe P2** (`O05`/`O11` matched-query 2×2 color/container-neutralized controls + pre-frozen blinded `CropTransform` ROI). | • **P1:** `<= 36` inputs, `<= 120.0 s` MPS<br>• **P2:** `<= 32` inputs, `<= 120.0 s` MPS<br>• Total: `<= 68` inputs, `<= 240.0 s` MPS, `0` weights mutation, `HF_HUB_OFFLINE=1` | Halt immediately on ceiling overrun, `model.safetensors` SHA-256 mismatch, network egress, unblinded `CropTransform`, or `NO_DETECTION` absence claims. Permanently close single-vector `O09` if P1 shows text-ablation invariance under `"Retrieval-query"` + prefix placement. | **Probe P3** (remains `BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT`), real media shoots, `FT1` training, `add_timestamps=True`, and `src/vip_fvs/*` edits. |
| **Option C — Combined Stage 1A + Bounded Probes (`Option A + Option B`, Recommended Sequential Path)** | Run **P1** and **P2** (synthetic/pre-frozen controls) concurrently with Ballet SME review (`01_*`), then execute **Stage 1A** (`12–15` adult groups + `O22` IAA gate `G2` + frozen `B0`/`B1`/`R0` headroom check). | Sum of Option A + Option B ceilings (`12–15` `test` groups, `~40–68` person-hours, `<= 68` probe inputs / `<= 240 s` MPS + Stage-1A frozen `B0`/`B1`/`R0` eval). | Enforces **all** stop conditions from Options A & B (`G1`, `G2`, `model.safetensors` SHA-256, `HF_HUB_OFFLINE=1`, blinded `CropTransform`). **Probe P3** (`<= 32` inputs) and **Stage 1B** remain locked until a follow-on Owner decision after reviewing Stage-1A `G2` receipts. | Automatic unlock of `P3`, Stage 1B/Tier 1, Tier 2, `FT1` training, threshold ratification, Colab CU spend, or `src/vip_fvs/*` promotion. |

### Explicitly Deferred Pending Post-Stage-1A Evidence (Not Requested Now)
1. **Probe P3 (`<= 32` inputs, `<= 180 s` MPS):** Unlocks only after Stage 1A supplies cleared `O22` human-labeled adult clips (`assert_reference_query_source_disjoint` verified).
2. **Stage 1B / Tier 1 (`44–48` groups) & Conditional Tier 2 (`105–145` groups):** Contingent on Gate `G2` (`kappa/alpha >= 0.75` and `B1`/`R0` non-saturation) and empirical variance $\hat{\sigma}_\Delta$ power check (`eval_harness.assess_statistical_power`).
3. **Owner Ratification of `PredeclaredThresholds.owner_approved_ref` & `FT1` Compute Grant (`11_*` §3.2, §5):** Explicit signoff on numerical `P@5`/`MRR`/`R0`/slice/video bounds, `PowerAssumptionSpec`, `cli._parse_rights` extension if JSON ingestion of real rights is used, and `LOCAL_MPS` vs Colab L4/A100 `max_cu_cap`.
4. **Canonical `src/vip_fvs/*` Promotion (`13_*` §3):** Separate maintainer review before promoting any candidate adapter/fusion/PTS interface.

---

## 7. Resumable Verification Commands (Exact Offline Reproduction)

```bash
# 1. Full offline EG2 research test suite (system python3, stdlib+NumPy-only imports)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments python3 -m unittest discover -s tests/eg2_research -p 'test_*.py' -v

# 2. Targeted M-Docs-Close + Wave 1 hardening & parity verification
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments python3 -m unittest \
  tests/eg2_research/test_m0_opportunities_schema.py \
  tests/eg2_research/test_lane_a_eval_hardening.py \
  tests/eg2_research/test_lane_b_pilot_package.py \
  tests/eg2_research/test_lane_c_fusion_and_probes.py \
  tests/eg2_research/test_lane_ab_challenger.py -v

# 3. Gate-1 schema & feature-worktree checks
python3 scripts/verify-gate1.py --schemas
bash scripts/verify-workspace.sh --feature-worktree --expected-head <final_commit_sha>
```
