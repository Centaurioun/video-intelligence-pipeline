# VIP-07 WP-NT5-P6 — Executable Implementation Plan

**Task:** `VIP07-WP-NT5-P6-EVALUATION-ARCHITECTURE-AND-EXECUTABLE-PLAN-073`  
**Design Spec:** `docs/superpowers/specs/2026-12-07-vip-wp-nt5-p6-evaluation-readiness-design.md`  
**Governing Ruling:** Principal Architect Ruling 073 (`NT5-P6_DESIGN_AND_IMPLEMENTATION_PLANNING_ONLY`)  
**Base Commit:** `d8b0d238e23332f2c5526270bab858dc168d9c94`

---

## 1. Proposed File Inventory & Package Dependencies

> **Note:** No files below are created during Task 073. They define the exact executable target for future P6 implementation once authorized.

### 1.1 Production Modules (`src/vip_fvs/`)
1. `src/vip_fvs/eval_contracts.py`
   - **Consumes:** `fractions.Fraction`, `dataclasses`, `typing.Literal`
   - **Produces:** `EvalAssetRecord`, `EvalRightsRecord`, `MovementInstanceUnit`, `RelevanceLabel` (`STRICT`, `BROAD_ONLY`, `IRRELEVANT`, `UNKNOWN`), `JudgmentTrack` (`TRACK_E_EXPLORATORY`, `TRACK_C_HUMAN_GOLD`), `ObservationStatus` (`OBSERVED`, `NOT_OBSERVED`), `EvalPartitionName`, `MetricValue`.
2. `src/vip_fvs/eval_partitions.py`
   - **Consumes:** `eval_contracts.py`, `gate0.split.relation_components` (or ported pure-function equivalent), `hamming_distance_hex`
   - **Produces:** `build_eval_partitions(assets, rights, *, dup_hamming_threshold: int = 8) -> PartitionedEvalDataset` (builds `Primary group-disjoint`, `Performer-confound`, `Background-confound`, `Temporal`, `Duplicate sanity check`, and quarantines missing-group assets into `UNKNOWN_GROUP`).
3. `src/vip_fvs/eval_metrics.py`
   - **Consumes:** `eval_contracts.py`, `math`
   - **Produces:** `compute_query_metrics(ranked_ids, judgments, *, k_values=(1, 5, 10)) -> QueryMetricsResult`, `aggregate_eval_metrics(query_results, *, group_map, bootstrap_samples=1000, seed=0) -> AggregateMetricsReport`.
4. `src/vip_fvs/eval_runner.py`
   - **Consumes:** `eval_contracts.py`, `eval_partitions.py`, `eval_metrics.py`
   - **Produces:** `run_pure_dense_baseline_suite(retriever, dataset, judgments, *, track) -> BaselineSuiteReport` executing in fixed order: `Text->POINT`, `Text->VIDEO_WINDOW`, `Image->POINT`, `Video->VIDEO_WINDOW`.

### 1.2 Test Modules (`tests/vip_fvs/unit/`)
1. `tests/vip_fvs/unit/test_eval_contracts.py` — unit tests for `MovementInstanceUnit`, `map_candidate_to_movement_instances`, `EvalAssetRecord`, `EvalRightsRecord`, `EvalJudgmentRecord`, `RelevanceLabel`, `JudgmentTrack`, `ObservationStatus`, and `MetricValue`.
2. `tests/vip_fvs/unit/test_eval_partitions.py` — unit tests for all 5 partitions, connected-component leakage prevention, and `UNKNOWN_GROUP` fail-closed quarantine (P6-T2, pending).
3. `tests/vip_fvs/unit/test_eval_metrics.py` — unit tests for `P@k`, `PooledRecall@k`, `ExhaustiveRecall` (`NOT_OBSERVED` when `judgment_coverage < 1.0`), `MRR`, `nDCG@10`, original-rank preservation with `UNKNOWN`, and toy-example numerical assertions (P6-T3, pending).
4. `tests/vip_fvs/unit/test_eval_runner.py` — model-free synthetic end-to-end test verifying fixed baseline order (`Text->POINT`, `Text->VIDEO_WINDOW`, `Image->POINT`, `Video->VIDEO_WINDOW`) and diagnostic failure interpretation (P6-T4, pending).

---

## 2. TDD Execution Tasks

### Task P6-T1: Retrieval Evaluation Contracts (`src/vip_fvs/eval_contracts.py`)
1. **RED:** Write `tests/test_eval_contracts.py` asserting:
   - `MovementInstanceUnit` rejects `end_pts <= start_pts`, `timebase_den <= 0`, and non-integer PTS.
   - `POINT` and `VIDEO_WINDOW` share deterministic `movement_instance_id` derivation.
   - `RelevanceLabel` and `ObservationStatus.NOT_OBSERVED` cannot be coerced to `IRRELEVANT`.
2. **GREEN:** Implement `src/vip_fvs/eval_contracts.py`.
3. **VERIFY:** `pytest -q tests/test_eval_contracts.py`.

### Task P6-T2: Five-Partition Builder & Leakage Guard (`src/vip_fvs/eval_partitions.py`)
1. **RED:** Write `tests/test_eval_partitions.py` asserting:
   - `eval_eligible=False` or `minors_excluded=False` assets are rejected at admission.
   - Missing `group_id` or `performer_group_id` routes to `UNKNOWN_GROUP` (never `Primary group-disjoint`).
   - `Primary group-disjoint` has zero connected-component overlap across `group_id`, `performer_group_id`, `session_id`, `derived_from_asset_id`, `dup_cluster_id`.
   - `Performer-confound`, `Background-confound`, `Temporal`, and `Duplicate sanity check` partitions are populated deterministically.
2. **GREEN:** Implement `src/vip_fvs/eval_partitions.py`.
3. **VERIFY:** `pytest -q tests/test_eval_partitions.py`.

### Task P6-T3: Retrieval Metrics & Toy-Example Verification (`src/vip_fvs/eval_metrics.py`)
1. **RED:** Write `tests/test_eval_metrics.py` asserting:
   - Exact numerical match against the Section 5.2 toy example (`P@5` strict `0.40` / broad `0.60`, `PooledRecall@5` strict `2/3` / broad `0.75`, `MRR` `1.0`, `judgment_coverage@5` `0.80`, `DCG@5` `4.6606...`).
   - `UNKNOWN` items preserve their retrieved rank (no rank-compression).
   - Zero-denominator cases return `ObservationStatus.NOT_OBSERVED` (never `0.0`).
   - `ExhaustiveRecall` returns `NOT_OBSERVED` whenever `judgment_coverage < 1.0`.
   - Group-aware bootstrap CI resamples by connected component.
2. **GREEN:** Implement `src/vip_fvs/eval_metrics.py`.
3. **VERIFY:** `pytest -q tests/test_eval_metrics.py`.

### Task P6-T4: Pure-Dense Baseline Runner (`src/vip_fvs/eval_runner.py`)
1. **RED:** Write `tests/test_eval_runner.py` with a deterministic synthetic retriever asserting:
   - Execution order is strictly `Text->POINT`, `Text->VIDEO_WINDOW`, `Image->POINT`, `Video->VIDEO_WINDOW`.
   - Track E vs Track C separation is preserved in the output report.
2. **GREEN:** Implement `src/vip_fvs/eval_runner.py`.
3. **VERIFY:** `pytest -q tests/test_eval_runner.py`.

---

## 3. Verification Commands & Stop Criteria

- **Full P6 Model-Free Verification Command:**
  ```bash
  pytest -q tests/test_eval_contracts.py tests/test_eval_partitions.py tests/test_eval_metrics.py tests/test_eval_runner.py
  ```
- **Stop Criteria:**
  - Any attempt to import `experiments/dataset_workbench/` directly into `src/vip_fvs/` without adapter isolation $\rightarrow$ **STOP**.
  - Any attempt to load real archive media, model weights, or promote Track E AI-assisted judgments as Track C human gold $\rightarrow$ **STOP**.
  - Any modification to `NT5-P1` (`src/vip_fvs/query_modality.py`, `src/vip_fvs/reference_admission.py`) during P6 $\rightarrow$ **STOP**.


---

## Authoritative Path Correction (Ruling 075, `F75-04`)
All P6 unit-test commands use the `tests/vip_fvs/unit/` convention:
```bash
PYTHONPATH=src:experiments /Users/yusuf/VIP-Workspace/environments/vip07-mcp-qual-py314/bin/python -m pytest \
  tests/vip_fvs/unit/test_eval_contracts.py \
  tests/vip_fvs/unit/test_eval_partitions.py \
  tests/vip_fvs/unit/test_eval_metrics.py \
  tests/vip_fvs/unit/test_eval_runner.py -v
```


---

## P6-T2 Binding Interfaces & Acceptance Criteria (Ruling 076)
- **Production:** `src/vip_fvs/eval_partitions.py` (new; `eval_contracts.py` read-only).
- **Tests:** `tests/vip_fvs/unit/test_eval_partitions.py` (new).
- **Interfaces:** `EvalPartitionName`, `AssetRole`, `QuarantineReason`, `SupplementalLineageRecord`, `NearDuplicatePolicy`, `ChallengeDefinition`, `PartitionInventory`, `PartitionManifest`, `hamming_distance_hex`, `build_eval_partitions(inventory: PartitionInventory) -> PartitionManifest`.
- **Graph & Partition Policy:** Construct connected components via `gate0.split.relation_components` over the **complete** inventory (including ineligible/quarantined nodes) across all namespaced lineage axes (`source_id`, `source_revision_id`, `source_content_sha256`, `occurrence_id`, `event_id`, `session_id`, `performer_group_id`, `group_id`, `derived_from_asset_id`, `exact_dup_sha256`, `dup_cluster_id`, and versioned near-duplicate edges) **before** applying `EvalRightsRecord.is_eval_admissible()` and missing-group quarantine.


---

## P6-T2 Governance & Commitment Closure (Ruling 077, `F77-01..F77-05`)
- **`F77-01` (Universal evaluation authorization):** Every challenge participant (query & gallery) must pass `EvalRightsRecord.is_eval_admissible()`.
- **`F77-02` (Two-stage commitment):** `input_commitment` (`vip.eval.partition_inventory.v1`) binds all authoritative input fields; `manifest_digest` (`vip.eval.partition_manifest.v2`) binds `input_commitment` + all derived outputs + challenge exception reasons; `verify_partition_manifest_commitment()` verifies expected commitments.
- **`F77-03` (Unresolved lineage propagation):** Shared missing `derived_from_asset_id`s are grouped in `relation_components` and `UNRESOLVED_LINEAGE` propagates to affected components; contradictory absence flags are refused.
- **`F77-04` (Challenge definition integrity):** Reject self-pairs, duplicates, unknown participants, and invalid enums; `TEMPORAL` without qualified temporal metadata is recorded as `unavailable_challenges`; `DUPLICATE_SANITY_CHECK` requires direct duplicate relation.
- **`F77-05` (Strict inventory & fingerprint validation):** Reject duplicate supplemental records, orphan rights/supplemental records, unknown/invalid roles, and single malformed fingerprints.


---

## P6-T3 Binding Interfaces & Metric Policies (Ruling 078)
- **Production:** `src/vip_fvs/eval_metrics.py` (new; `eval_contracts.py` & `eval_partitions.py` read-only).
- **Tests:** `tests/vip_fvs/unit/test_eval_metrics.py` (new).
- **Interfaces:** `RetrievalExecutionStatus`, `QueryPopulationClass`, `MetricPolicy`, `RankedCandidate`, `QueryMetricInput`, `QueryMetricsResult`, `AggregateMetricsReport`, `PairedComparisonCase`, `PairedComparisonReport`, `BootstrapConfig`, `BootstrapUncertaintyReport`, `compute_query_metrics(validated_input: QueryMetricInput, *, policy: MetricPolicy) -> QueryMetricsResult`, `aggregate_query_metrics(...) -> AggregateMetricsReport`, `compute_paired_comparison(...) -> PairedComparisonReport`, `bootstrap_paired_components(...) -> BootstrapUncertaintyReport`, `verify_metric_input_commitment(validated_input: QueryMetricInput, *, expected_commitment: str) -> bool`.


---

## P6-T3 Metric Validity & Comparability Closure (Ruling 079, `F79-01..F79-06`)
- **`F79-01` (Judgment completeness):** Only `STRICT`, `BROAD_ONLY`, `IRRELEVANT` count as actually judged; `UNKNOWN` never establishes exhaustive completeness or `CONFIRMED_NO_POSITIVE`.
- **`F79-02` (Frozen judgment scope):** Every judgment must belong to `frozen_judgment_pool`; every mapped candidate must belong to `gallery_universe`.
- **`F79-03` (Ranking depth & policy integrity):** `RetrievalExecutionStatus.SUCCESS_TRUNCATED` returns `NOT_OBSERVED` for cutoffs beyond `declared_ranking_depth`; `compute_query_metrics` enforces `policy == validated_input.policy`; `input_commitment` hashes all `MetricPolicy` fields.
- **`F79-04` (Paired comparison compatibility):** `ComparisonScope` binds `evaluation_case_id`, `evaluation_domain`, `track`, `annotation_version`, `judgment_manifest_id`, `gallery_universe_digest`, `frozen_pool_digest`, `case_relevance_digest`, `policy_digest`.
- **`F79-05` (Aggregate & bootstrap):** `AggregateMetricsReport` includes `broad_mrr`, population counts, and `unobserved_count`; `BootstrapConfig` validates all fields; unequal-component oracle (`+1,+1,+1` vs `-1`, query-weighted mean `0.5`).
- **`F79-06` (Synthetic-only boundary):** Enforce `EvaluationDomain.SYNTHETIC_CONTRACT_VERIFICATION` and optional/required `expected_input_commitment` verification at `compute_query_metrics`.


---

## Consolidated Pre-T4 Integration Qualification (Ruling 080)
- **T1 (`src/vip_fvs/eval_contracts.py`):**
  - `F76-01`: Include each unit's `annotation_manifest_digest` in `MovementAnnotationManifest.manifest_digest` (`vip.eval.movement_annotation_manifest.v2`).
  - `F76-02`: Add `coordinate_origin: str` to `VerifiedSourceOccurrenceBinding` and `MovementInstanceUnit` (default `"SYNTHETIC_ORIGIN_0"`), and require matching `coordinate_origin` before cross-timebase comparison.
- **T2 (`src/vip_fvs/eval_partitions.py`):**
  - `F78-01`: `verify_partition_manifest_commitment()` recomputes the canonical result digest from actual `PartitionManifest` fields (`vip.eval.partition_manifest.v3`) rather than trusting stored `manifest.manifest_digest`.
  - `F78-02`: Refuse `PartitionInventory` where a challenge-only participant also holds `QUERY` or `GALLERY` primary role; project `ChallengeEvidenceRecord` in `PartitionManifest`.
  - `F78-03`: Strict ASCII hexadecimal-character check (`^[0-9a-fA-F]+$`) in `_validate_hex_fingerprint()` and `hamming_distance_hex()`.
- **T3 (`src/vip_fvs/eval_metrics.py`):**
  - `F80-01`: Make `expected_input_commitment: str` mandatory (no `None` default) in `compute_query_metrics()`.
  - `F80-02`: Enforce `SUCCESS_TRUNCATED` availability on `strict_rr`, `broad_rr`, `pooled_ndcg_at_10`, and `exhaustive_ndcg_at_10` (`NOT_OBSERVED` when `declared_ranking_depth < rr_cutoff` or `ndcg_cutoff`).
  - `F80-03`: Enforce `annotation_version`, `judgment_manifest_id`, and `partition_class` in `PairedComparisonCase`.
  - `F80-04`: Restrict `BootstrapConfig.estimand` to `"query_weighted_paired_mean_delta"`.
  - `F80-05`: Enforce `rr_cutoff <= max_evaluated_depth`, `ndcg_cutoff <= max_evaluated_depth`, and `duplicate_credit_policy == "first_occurrence_only"`.
- **Integration (`tests/vip_fvs/integration/test_eval_p6_contract_integration.py`):** End-to-end T1 -> T2 -> T3 synthetic qualification.


---

## P6 Integration Hold (Ruling 081)
P6 final integration qualification is **HELD** (`F81-01..F81-06` retained) and P6-T4 remains **NOT ACTIVATED** while `NT5-P1_ARCHITECTURAL_REVIEW_ONLY` (Task 081) executes.
