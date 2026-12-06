# Deliverable 5 — Dependency-Aware Implementation & Experiment Execution Plan (`WP-NT-4`)

**Date:** 2026-12-06  
**Work Package:** `WP-NT-4` Independent Non-Training Capability Frontier (`O18`, `O16`, `O09`)  
**Planning Status:** `DOCS_ONLY_PLANNING_SPEC` *(Zero code edits, zero model loading/inference, zero `torch`/`transformers`/`sentence_transformers` imports, zero dependency installs, zero real media)*  
**Synthesizes:** `01_O18_MRL_EXPERIMENT_SPEC.md`, `02_O16_AUDIO_EXPERIMENT_SPEC.md`, `03_O09_FUSION_FOLLOWUP_DESIGN.md`, `04_EXISTING_CODE_REUSE_MATRIX.md`, and `docs/superpowers/specs/2026-12-05-dataset-workbench-and-non-training-eg2-design.md` (§Deliverables 5–8)

> **Epistemic, Scope & Path Discipline:**  
> 1. Preserves the five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) distinct from `NOT_OBSERVED` (availability/status condition, never an evidence class).  
> 2. Preserves source-native `SOURCE_PTS` rational timebases (`Fraction`), immutable source media, and non-editing discovery scope (semantic timestamps are never cut or edit boundaries).  
> 3. **Non-Reopening & Non-Duplication:** Does **not** reopen `WP-NT-1A/1B/1C` (`dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686`), repeat `M0`/`M1`/`FT0`/`M2` Lane B/`P1`/`P2` (`embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`), or duplicate `WP-NT-2` / `WP-NT-3` on `codex/vip07-*` (`src/vip_fvs/*`, `apps/macos/VIPDesktop/*`).  
> 4. **Path Hygiene:** Uses repository-relative paths and `<vip-eg2-spike-repo>` placeholders throughout.

---

## 1. Four-Track Dependency Partition

To prevent unnecessary blocking while preserving strict real-data and branch-convergence firewalls, remaining work across `WP-NT-1..5` and `O01`–`O28` partitions cleanly into **four dependency tracks**:

| Track | Readiness & Gate Status | Scope & Participating `O*` / `WP-NT-*` Items | Blocking Dependencies |
|---|---|---|---|
| **Track 0** | **Executed Now (Docs Only)** | `WP-NT-4` planning deliverables `01`–`07` and `README.md` under `docs/research/wp-nt-4-capability-frontier-2026-12-06/` on `independent_capability_frontier@92788977` | None (docs-only planning authorization active) |
| **Track 1** | **Ready After Base Reconciliation + Bounded Owner Grant (`Option A/B/C`)** | `T1-0` base reconciliation (`92788977 -> ddc591f7`/`38fb035e`), `T1-A` (`O18` Part A CPU/NumPy infra), `T1-B` (`O18` Part B bounded `LOCAL_MPS` MRL probe), `T1-C` (`O16` bounded `LOCAL_MPS` synthetic audio probe), `T1-D` (`O09` offline normalization/routing/`UNKNOWN` unit contracts ONLY, `0` MPS) | Independent of `O22` real labeled data and independent of `codex/vip07` convergence; gated on `T1-0` + Owner execution grant |
| **Track 2** | **Blocked on `O22` / Real Labeled Data (`GATE_G1_CLOSED` / Silver Pilot)** | `T2-A` (`O09` `val` calibration & held-out `test` evaluation — **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`**), `T2-B` (`O18` real-archive MRL `P@5`/`MRR`), `T2-C` (`O16` real-container `ffmpeg` audio & `a:0` vs `v:0` `SOURCE_PTS` validation), `T2-D` (`WP-NT-5`: `P3`/`O06`, `O05`, `O10`, `O11`, `O19`) | Real cleared stills (`WP-NT-1` 50–100 images for exploratory eval) and/or `O22` human-gold multi-split stills/clips (`val >= 10–15` groups, `test >= 25–30` groups) |
| **Track 3** | **Blocked on `codex/vip07` Convergence (Zero Duplication)** | `T3-A` (`WP-NT-2`: `O02`+`O04` FTS5 sidecar & alias expansion into `src/vip_fvs/`), `T3-B` (`WP-NT-3`: `EG2InferenceProfile` -> `CheckedLocalSemanticRuntime`, `query_by_vector`, `get_preview`), `T3-C` (conditional canonical promotion of `O18`/`O16`/`O09`) | Convergence of `codex/vip07-evidence-first-discovery` (`7c94502f`), `p2-a`, `p42`, `f68`; `T3-C` additionally requires Track 1 + Track 2 evidence + Owner/maintainer signoff |

### 1.1 Alignment Across `WP-NT-1` through `WP-NT-5`

| Package | Linked `O*` | Track Placement | Exact Boundary Verification |
|---|---|---|---|
| **`WP-NT-1A/1B/1C`** | `O22`, `O13`, `O21`, `O26` | **Complete & Published** (`dataset_workbench_research@ddc591f7`) | **`CONSUME_ONLY_DO_NOT_REOPEN`**: `WP-NT-4` never edits `experiments/dataset_workbench/*` and consumes only exported `contracts.DatasetBundle` JSON (`human_gold_accepted=False`) in Track 2. |
| **`WP-NT-2`** | `O02`, `O04` | **Track 3 (`T3-A`)** | Waits for `codex/vip07` convergence. `WP-NT-4` (`T1-D`) fixes `_execute_compound_late_fusion` inside `experiments/eg2_research/` only and never edits `src/vip_fvs/{query_modality,multi_query,discovery_service}.py`. |
| **`WP-NT-3`** | `O01`, `O12`, `O03` | **Track 3 (`T3-B`)** | Waits for `codex/vip07` convergence + `WP-NT-2` + real-EG2 authorization. `WP-NT-4` never adds `query_by_vector` or `get_preview` to `src/vip_fvs/` or `mcp_server.py`. |
| **`WP-NT-4`** | `O18`, `O16`, `O09` | **Track 0 (now) -> Track 1 (independent) + Track 2 (`O09` eval / real-data checks)** | Strictly isolated to `experiments/eg2_research/` and `tests/eg2_research/` post-reconciliation onto `ddc591f7` (or `38fb035e`). |
| **`WP-NT-5`** | `O05`, `O06`, `O10`, `O11`, `O19` | **Track 2 (`T2-D`)** | Awaits `WP-NT-1` real pilot stills, `O22` `SOURCE_PTS` adult video clips (`P3`), and `WP-NT-3` convergence. |

---

## 2. Track-by-Track Execution Specification

### 2.1 Track 0 — Docs-Only Planning Cycle (Active Cycle)

- **Branch & Tree:** `independent_capability_frontier@92788977033515770c58444592dbcc65fde31ae6`.
- **Owned Files:** `docs/research/wp-nt-4-capability-frontier-2026-12-06/{01..07_*.md, README.md}` ONLY.
- **Zero-Collision Guarantee:** Because `92788977` lacks `experiments/eg2_research/` and `experiments/dataset_workbench/`, writing docs solely under this new directory creates zero overlap with `38fb035e`, `ddc591f7`, `main`, or `codex/vip07-*`.

### 2.2 Track 1 — Independent Implementation & Bounded Probe Execution

#### Prerequisite Gate `T1-0`: Mandatory Base-Branch Reconciliation & Environment Verification
No `WP-NT-4` Python source or test file may be authored directly on `92788977`. Before any Track 1 worker writes code:
1. **Reconcile Base onto `ddc591f7` (Strictly Preferred) or `38fb035e`:**
   - Preferred anchor: `dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686` (`92788977 + 30` commits; strictly contains `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5` plus additive `required_splits` and `extra_group_axes` updates in `eg2_research/{contracts.py,eval_harness.py}`).
   - Fast-forward or create the execution branch from `ddc591f7` (or `38fb035e` if `eval_only` schemas are not consumed) and cleanly cherry-pick/merge the `docs/research/wp-nt-4-capability-frontier-2026-12-06/` docs commit.
2. **Pre-Write Ancestry & Ownership Verification:**
   - Assert `git merge-base --is-ancestor 38fb035e7646756b7d41593994852bee3f7256e5 HEAD` and `git merge-base --is-ancestor ddc591f7e2179c1b5b81607f2c4796833615b686 HEAD` (when using `ddc591f7`).
   - Assert clean working tree and lock exclusive path ownership: **zero** edits to `experiments/dataset_workbench/*`, `src/vip_fvs/*`, `src/gate0..3/*`, `experiments/persistent_local_index/*`, `apps/*`, `codex/*`, or `<vip-eg2-spike-repo>`.
3. **Offline & Snapshot Integrity Preflight (For `T1-B`/`T1-C` MPS Runners):**
   - Verify `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `LOCAL_MPS` availability (`STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK` on absence), `soundfile 0.14.0` + `scipy 1.18.1` presence (zero `torchcodec`/`soxr` installs), and pre-run 8-file `LOCAL_EG2_SNAPSHOT_FINGERPRINTS` including `model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`.

---

#### Workstream `T1-A` (`O18` Part A): MRL Two-Stage Shortlist & Synthetic-Vector CPU Infra Benchmark
- **Authorization Requirement:** Owner approves Option A or Option C.
- **Owned Files:**
  - `experiments/eg2_research/mrl_benchmark.py` *(new; pure Python/NumPy/SQLite at top level—zero `torch`/`transformers`/`sentence_transformers` imports at module import time)*
  - `tests/eg2_research/test_o18_mrl_benchmark.py` *(new; offline TDD unit + synthetic scale tests)*
- **Reused Contracts (`DIRECT_REUSE` without mutating source files):**
  - `experiments/persistent_local_index/{model_space.py, storage.py, search.py}` (`SemanticSpace`, `exact_top_k_indexed`, `_scores_for`, `_select_candidate_rows`, `pts_instant`, `_sort_key` semantics).
  - `experiments/eg2_research/{provenance.py, baselines.py}` (`build_eg2_space`, `assert_query_candidate_compatible`, `normalize_embedding`).
- **Implementation & Benchmark Scope:**
  1. `truncate_and_renormalize(vectors, dim)` (`dim in {768, 512, 256, 128}`): float64 L2 re-normalization after slicing `[:dim]` with fail-closed `not np.isfinite` and `norm <= 1e-12` rejection.
  2. `two_stage_shortlist_rerank(...)`: Stage-1 `_scores_for(matrix_d, q_d)` + `_select_candidate_rows(..., needed=k_shortlist)` tie-cohort preservation + deterministic inactive-row cohort expansion; Stage-2 sparse `matrix_768[shortlist_rows, :]` read (`k_shortlist * 768 * 4` bytes) + `_scores_for` + exact canonical `_sort_key` `(-score_768, source_sha256.encode("utf-8"), pts_instant(...), row_id)` with fail-closed `N_d == N_768` / `parent_768_generation_id` alignment.
  3. Isolated `SemanticSpace(embedding_dim=d, dtype="float32", normalization="l2")` per `d` (separate `index_root` directories so `storage.py:_reject_sibling_generation_with_other_space` never collides).
  4. Synthetic-vector scale sweep (`seed = 20261206`):
     - `N in {10_000, 100_000, 320_000}`: exercises full `storage.py` + `index.sqlite` generations across `M0` + `M1_{512,256,128}` + `M2_{d,k}` (`k_shortlist in {20, 50, 100, 200, 500}`) measuring cold/warm latency (`>= 20` warm queries, `>= 3` cold opens), peak RSS, disk bytes, Stage-2 read bytes, and adversarial tie-cohort / `active=0` / multi-timebase (`1/3 == 2/6`) parity fixtures.
     - `N = 1_872_000` (`400`-hour archive projection): runs bounded sequential `M0` (`5.36 GiB`), `M1_256` (`1.79 GiB`), and `M2_{256,100}` (`7.14 GiB` combined vectors) over raw `np.memmap` (`vectors.f32`) + a lightweight active-row mask / metadata stub (omitting multi-hundred-MiB `index.sqlite` materialization at `1.872M` and deleting temporary memmaps on completion) so `Part A` temp disk stays strictly `<= 8 GiB`.
- **Hard Ceilings & Mandatory Non-Claim Output:**
  - `<= 600.0 s` CPU wall-clock, `<= 10 GiB` peak RSS, `<= 8 GiB` temp disk, `0` MPS inputs.
  - Mandatory schema flags: `representation_quality_evidence = false`, `synthetic_vector_infra_only = true`, `eg2_mrl_recall_status = "NOT_OBSERVED"`, `evidence_class = null`.

---

#### Workstream `T1-B` (`O18` Part B): Bounded `LOCAL_MPS` MRL Parity & `768-D` `.npy` Cache Probe
- **Authorization Requirement:** Owner approves Option A or Option C.
- **Owned Files:**
  - `experiments/eg2_research/eg2_local_inference.py` *(additive `truncate_dim: int | None = None` + float64 L2 re-norm in `EG2LocalInferenceClient` and `build_lane_b_space_binding(..., embedding_dim=d)`)*
  - `experiments/eg2_research/integration_candidates.py` *(additive `embedding_dim: int = 768` in `build_candidate_space_binding` + `mrl_dims` support in `ProbeBudgetSpec`)*
  - `experiments/eg2_research/mrl_benchmark.py` (`run_part_b_eg2_mrl_probe` + `SpaceBinding` precision separation: `bfloat16` inference vs `float32` persistent storage)
  - `tests/eg2_research/test_o18_mrl_probe.py` *(offline mocked-client TDD verifying ceilings, parity tolerances, and fail-closed stops without loading MPS)*
- **Execution Scope (`LOCAL_MPS`, `BF16`, `HF_HUB_OFFLINE=1`):**
  - Cumulative inclusive MPS input budget: **`<= 80` inputs** (`<= 68` primary deterministic synthetic text/image/`16f`-video inputs encoded once at `768-D` and cached to `vectors_768.npy` + `<= 9` direct-`truncate_dim` `{512, 256, 128}` parity probes on 1 text + 1 image + 1 video + `<= 3` repeatability controls).
  - Evaluates `M0`, `M1_d`, and `M2_{d,k}` offline over cached `vectors_768.npy`, measuring `BF16` direct-vs-post-hoc parity (`cosine_distance`, `max_l2_distance`, `max_coordinate_delta`), `recall@K_shortlist`, `jaccard@K`, Kendall/Spearman on top-100, and `eval_harness` metrics flagged `synthetic_only = true` and `UNDERPOWERED_EXPLORATORY` when `n_groups < 10`.
- **Hard Ceilings:** `<= 80` inclusive MPS inputs, `<= 120.0 s` MPS wall-clock, `<= 64 MiB` persistent `.npy`/receipt disk footprint, `0` weight updates.

---

#### Workstream `T1-C` (`O16`): Audio Provenance Contracts, Synthetic `16 kHz` Fixtures & Bounded `LOCAL_MPS` Probe
- **Authorization Requirement:** Owner approves Option B or Option C.
- **Owned Files:**
  - `experiments/eg2_research/provenance.py` *(additive `AudioStreamCoordinate` with `stream_selector="a:0"`, `stream_index`, `timebase_num`, `timebase_den`, `start_pts`, `end_pts_exclusive`, `sample_rate_hz`, `channel_count`, `sample_count`, `audio_status`, `time_domain="SOURCE_PTS"` + `validate_audio_pts_manifest` using `src/gate3/rational.py:TimeBase`; leaves `TemporalCoordinate` and `v:0` `validate_pts_manifest` untouched)*
  - `experiments/eg2_research/eg2_local_inference.py` *(additive `EG2LocalInferenceClient.encode_audio(...)` accepting 1-D `16000 Hz` `float32` `np.ndarray` or 16 kHz mono WAV only, optional `config_kwargs={"vision_config": None}` selective loading parity + `{"audio_config": None}` fail-closed `ValueError` check, plus `audio_soft_token_count` (`258881`) / `boa_present` / `eoa_present` / `input_features` / `input_features_mask` / `compute_sscp` receipt telemetry in `_collect_preprocess_receipt` and `soundfile`/`scipy` preflight check)*
  - `experiments/eg2_research/o16_audio_fixtures.py` *(new; pure NumPy/SciPy `seed = 20261206` deterministic `16 kHz` synthesis + SHA-256 manifest)*
  - `experiments/eg2_research/o16_audio_runner.py` *(new; serialized `LOCAL_MPS` runner using `LaneBResourceGuard`)*
  - `tests/eg2_research/test_o16_audio_contracts.py` *(new; offline TDD covering `AudioStreamCoordinate`, `v:0`/`a:0` rational alignment, deterministic fixtures, RMS silence gate, `8 kHz` rate assertion, and mocked runner ceilings)*
- **Execution Scope (`LOCAL_MPS`, `BF16`, `HF_HUB_OFFLINE=1`):**
  - Assets: `28` planned synthetic assets (`26` audio + `2` synthetic `8f` RGB video clips; `max_assets = 32` ceiling).
  - Planned MPS budget: **`45 / 48`** primary planned encodings (`P_AUDIO_POOL` `18` + `P_TEXT_QUERIES` `8` + `P_DURATION_SWEEP` `7` [`1.0 s`, `5.0 s`, `11.0 s`, `11.2 s`, `15.0 s`, `30.0 s`, `35.0 s`] + `P_SAMPLING_CONTROLS` `2` [`aud_sr_8khz_trap` + `16 kHz` WAV roundtrip] + `P_REPEATABILITY` `4` + `P_SELECTIVE_PARITY` `4` [`570M` `vision_config=None` vs `740M`] + `P_CROSS_MODAL_VIDEO` `2`), plus **`1` reserved guard slot** for `P_AUDIO_DISABLED_GUARD` (`440M` `{"audio_config": None}` fail-closed `ValueError` check -> **`45 + 1 = 46 / 48`**, leaving `2` contingency slots). Intra-`O16` model switches (`740M -> 570M -> 440M`) MUST serialize via explicit `client.release_model()`.
  - Mandatory duration clamp rule: if `audio_seq_length=280` (`11.2 s`) truncates or raises `ValueError`/shape mismatch above `11.2 s`, immediately lock a chunked `<= 10.0 s` audio window contract (`CONTEXT`-aligned) and halt raw single-call encodings `> 10.0 s`.
- **Hard Ceilings:** `<= 48` MPS inputs (`45` planned), `<= 180.0 s` MPS wall-clock, `<= 256 MiB` disk footprint, `max_assets = 32` (`28` planned), `0` `torchcodec`/`soxr` installs, `0` real media, mandatory synthetic non-claim guard enforced.

---

#### Workstream `T1-D` (`O09` Offline Unit Contracts ONLY): Score Normalization, Intent Routing & `UNKNOWN` Semantics
- **Authorization Requirement:** Owner approves Option A (`+ optional O09 unit contracts`) or Option C (`0` MPS inputs; `0` real media; strictly offline pure-Python/NumPy unit contracts).
- **Recommended Owned Files (Zero Writer Collision Design):**
  - Put `T1-D`'s new normalization/routing/attribute-gate helpers in a dedicated sibling module `experiments/eg2_research/fusion_follow_up.py` *(new)* with a narrow hook in `experiments/eg2_research/integration_candidates.py` (or schedule `integration_candidates.py` edits after `T1-B`'s `embedding_dim` addition), plus `tests/eg2_research/test_o09_fusion_contracts.py` *(new)*.
- **Implementation & Offline TDD Scope (`0` MPS Inputs):**
  1. Per-query score normalization (`"none"`, `"zscore"`, `"minmax"`) executed **strictly over observed arm scores before** `_scale_safe_missing_penalty` (`arm_min_penalty`), with `N == 0`, `N == 1`, `std <= 1e-8`, and `span <= 1e-8` degenerate-arm guards (`CONSTANT_ARM_SPREAD` / `DEGENERATE_SINGLE_ITEM_ZERO_SHIFT`).
  2. Dual-scale enforcement: fail closed (`CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE`) if within-query `min-max` scores are passed into `conjunctive_threshold_gated` thresholds or weak-arm abstention gates.
  3. Deterministic intent/constraint classifier (`REINFORCE`, `SCENE_CONSTRAINT`, `OVERRIDE_ATTRIBUTE`, frozen `constraint_classifier_sha256`), wiring `self._search_lexical(...)` inside `_execute_compound_late_fusion` (replacing hardcoded `dense_only_no_lexical_metadata` at line 1688 with true dynamic provenance `"hybrid_fts5_rrf"` / `"dense_only_no_lexical_hits"` / `"dense_only_no_lexical_metadata"`), and 3-valued attribute gating (`MATCHED_PRESENT`, `CONTRADICTED_ABSENT`, `UNKNOWN` via an additive `attribute_gate_mode="demote_uncertain"` / `"abstain"` in `fusion_follow_up.py`, preserving `CalibratedFusionConfig.conjunctive_filter_mode` `("exclude" | "demote")` unchanged and never coercing `UNKNOWN` to `0.0` or `IRRELEVANT`).
  4. `CALIBRATION_LEAKAGE_FORBIDDEN` firewall: fail closed if `split="test"` or an `eval_only` (`0`-`val`) bundle is passed to calibration; all Track 1 synthetic-score-dict tests keep `is_empirically_calibrated=False` and `calibration_status="UNVALIDATED_HEURISTIC_DEFAULT"`.
- **Hard Ceilings:** **`0` MPS inputs**, **`0.0 s` MPS**, `< 1 MiB` test receipts, zero `torch`/`transformers`/`sentence_transformers` imports.

---

### 2.3 Track 2 — Real-Data-Gated Workstreams (`O22` / `Stage 1A` / `FT1-SILVER` / `WP-NT-5`)

All Track 2 items remain **non-executable until separate real-media / `O22` Owner authorization** (and `WP-NT-1` / `O22` bundle exports exist):

| Task ID | Opportunity / Scope | Exact Unblock Requirement | Split & Epistemic Rules |
|---|---|---|---|
| **`T2-A`** | **`O09` `val` Calibration & Held-Out `test` Evaluation** (`A0`–`A5`) | **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** | **Why `Stage 1A` and `FT1-SILVER eval_only` do NOT unblock `T2-A`:** `Stage 1A` (`12–15` groups, `test`-only) and `FT1-SILVER eval_only` (`50–100` Owner images, `required_splits={"test"}`) both have **`0` `val` items** and lack compound `(ref + constraint)` queries. Future `FT1-SILVER three_split` unlocks *exploratory* calibration only (`human_gold_accepted=False`, `accepted_efficacy_claim=False`, `calibration_status="VAL_CALIBRATED_SILVER_EXPLORATORY"`). Confirmatory `O09` requires `O22` human-gold (`kappa >= 0.75`, `alpha >= 0.75`, `rights_cleared=True`, `minors_excluded=True`) with **`val >= 10–15` groups** (sole tuning surface, frozen SHA-256 `val` receipt) and 6/7-axis disjoint **`test >= 25–30` groups** (`32–38` two-sided). |
| **`T2-B`** | **`O18` Real-Archive MRL Quality (`P@5` / `MRR` / `nDCG@10`)** | Cleared `Stage 1A` / `FT1-SILVER` / `O22` `768-D` cached `.npy` vectors | Replays the exact offline `mrl_benchmark.py` evaluator (`M0`, `M1_d`, `M2_{d,k}`) at **`0` extra MPS cost** over cached `768-D` vectors; verifies whether `256-D` or `128-D` preserves real dark-stage / ensemble `P@5` and `recall@10 >= 0.98`. |
| **`T2-C`** | **`O16` Real-Container Audio & Cross-Stream `SOURCE_PTS` Validation** | Cleared adult video clips with audio tracks (`O22`) + `T1-C` completion | Extracts audio offline via `/opt/homebrew/bin/ffmpeg` (`9.0.2`) `-vn -acodec pcm_s16le -ar 16000 -ac 1` (**zero** `torchcodec`/`soxr` installs); enforces `AudioStreamCoordinate` (`a:0`) vs `TemporalCoordinate` (`v:0`) alignment strictly in exact rational `Fraction` seconds (`TimeBase` / `pts_instant`), never copying `v:0` PTS onto `a:0`, keeping `load_audio_from_video=False` on visual indexes, and mapping silent/trackless files to `NO_AUDIO_STREAM` / `AUDIO_NOT_PRESENT` (`NOT_OBSERVED`). |
| **`T2-D`** | **`WP-NT-5` Convergence (`P3`/`O06`, `O05`, `O10`, `O11`, `O19`)** | `WP-NT-1` real pilot stills (`O05`, `O11` partial) + `O22` `SOURCE_PTS` clips (`P3`/`O06`, `O10`) + `train`/`val`/`test` (`O19` `R0`) + `WP-NT-3` | Executes `P3` (`<= 32` inputs, `<= 180 s` MPS, 6-axis source-disjoint), dark-stage MediaPipe recall audit before ROI coupling (`O11`), `CONTEXT`/`ACTION`/`FINE` multi-scale ablation vs `1.872M` cost (`O10`), and `R0` `FrozenVectorReranker` fit strictly on non-`test` splits (`O19`). |

### 2.4 Track 3 — `codex/vip07` Convergence-Gated Product Integration (`Zero Duplication`)

`WP-NT-4` never touches `src/vip_fvs/*` or `apps/macos/VIPDesktop/*`. Canonical product integration proceeds strictly on Track 3 **after** `codex/vip07-evidence-first-discovery` (`7c94502f`), `codex/vip07-p2-a-ordered-video-20261204`, `codex/vip07-p42-exec-20261204`, and `f68` converge cleanly:

| Task ID | Package | Integration Target (`src/vip_fvs/*`) | Exact Prerequisites |
|---|---|---|---|
| **`T3-A`** | **`WP-NT-2`** (`O02`, `O04`) | Integrate `baselines.py` `LexicalSidecarIndex` (`FTS5 unicode61`, `active=1`, `generation_id`-isolated) + `BALLET_ALIAS_TABLE` / `expand_query_variants` (Turkish suffix stripping, `en_visual`, `AMBIGUOUS_TERM`) into `src/vip_fvs/{query_modality.py, multi_query.py, discovery_service.py}` with dense-only graceful fallback | `codex/vip07` convergence |
| **`T3-B`** | **`WP-NT-3`** (`O01`, `O12`, `O03`) | Bridge `EG2InferenceProfile` (`BF16+140t+add_timestamps=False`) + `EG2LocalInferenceClient` into `CheckedLocalSemanticRuntime` (`local_semantic.py`), expose `query_by_vector` (`semantic_index.py`) and `get_preview` + grounding fields (`inspected_frame_ids`, `unobserved`) (`mcp_server.py`/`mcp_tools.py`), and install `mcp` / lift `--fake-embedder`-only gate when separately authorized | `T3-A` (`WP-NT-2`) + `codex/vip07` convergence + real-EG2 inference grant |
| **`T3-C`** | **Conditional `WP-NT-4` Canonical Promotion** | Promote `M2_{d,k}` MRL shortlist index support into `persistent_local_index`/`semantic_index.py`, `a:0` audio indexing (`O16`), and/or `val`-calibrated `A3`/`A4`/`A5` late fusion (`O09`) into `src/vip_fvs/` | **ALL** of: Track 1 passed + Track 2 (`O22` real-data acceptance criteria) passed + `T3-B` complete + explicit Owner & `codex/vip07` maintainer signoff |

---

## 3. Dependency DAG, Parallelism & Serialization Rules

### 3.1 End-to-End Dependency DAG

```text
[Track 0: WP-NT-4 Docs 01-07 + README (92788977)]
                       |
                       v  (Owner Authorizes Option A / B / C)
[Gate T1-0: Reconcile onto ddc591f7 (pref.) or 38fb035e + Merge Docs + Ancestry/Offline Preflight]
                       |
     +-----------------+-----------------+-----------------+
     |                 |                 |                 |
     v                 v                 v                 v
[T1-A: O18 Part A] [T1-B: O18 Part B] [T1-C: O16 Audio] [T1-D: O09 Offline]
 (CPU/NumPy Infra   (Code + Offline   (Code + Offline   (Offline Math/Gate
  & Offline TDD)     TDD First)        TDD First)        Unit Contracts)
     |                 |                 |                 |
     | (HEAVY_CPU      | (LOCAL_MPS      | (LOCAL_MPS      | (LIGHTWEIGHT_CPU,
     |  1.872M run     |  <=80 inputs,   |  <=48 inputs,   |  0 MPS inputs)
     |  isolated)      |  <=120s MPS)    |  <=180s MPS)    |
     |                 +-------> release_model() ------+   |
     |                 |         (STRICTLY SERIALIZED) |   |
     v                 v                               v   v
[Track 1 Evidence Ledger] <--------------------------------+
     |
     +---------------------------------------------+
     | (Gate G1 / WP-NT-1 / O22 Real Data Opens)   | (codex/vip07 Converges)
     v                                             v
[Track 2: T2-A (O09 val/test), T2-B (O18 real),   [Track 3: T3-A (WP-NT-2) -> T3-B (WP-NT-3)]
          T2-C (O16 real a:0/v:0), T2-D (WP-NT-5)]         |
     |                                                     |
     +------------------------> [T3-C: Conditional Canonical Promotion] <---+
```

### 3.2 Concurrency vs. Serialization Rules (Aligned with `resource-policy-v5.yaml`)

1. **Parallel Code & Offline TDD (`LIGHTWEIGHT_CPU_TEST` — Concurrent by Disjoint File Ownership):**
   - `T1-A` (`mrl_benchmark.py`, `test_o18_mrl_benchmark.py`), `T1-C` new files (`o16_audio_fixtures.py`, `o16_audio_runner.py`, `provenance.py`, `test_o16_audio_contracts.py`), and `T1-D` (`fusion_follow_up.py`, `test_o09_fusion_contracts.py`) can be developed and offline-tested in parallel **provided** shared edits to `eg2_local_inference.py` and `integration_candidates.py` are cleanly serialized:
     - **Shared-File Rule 1 (`eg2_local_inference.py`):** If executing Option C, sequence the additive `EG2LocalInferenceClient` update (`truncate_dim` for `T1-B` + `encode_audio` / `_collect_preprocess_receipt` for `T1-C`) in one owner-assigned step before parallel runner development, or assign `T1-B` -> `T1-C` strictly sequentially on `eg2_local_inference.py`.
     - **Shared-File Rule 2 (`integration_candidates.py`):** Place `T1-D` helpers in sibling `experiments/eg2_research/fusion_follow_up.py` (with one clean integration call) or run `T1-B`'s `embedding_dim: int = 768` edit before `T1-D` edits `integration_candidates.py`. Never allow two concurrent writers on one file.
2. **Strict `LOCAL_MPS` Execution Serialization (`O18` Part B -> `release_model()` -> `O16`):**
   - Mirroring `probe_p1_p2_runner.py`'s verified `P1 -> client.release_model() -> P2` execution pattern (`experiments/eg2_research/probe_p1_p2_runner.py:930,974,984`), **`T1-B` (`O18` Part B) and `T1-C` (`O16`) MUST NEVER hold two MPS models in Apple Silicon unified memory simultaneously**.
   - Execute `T1-B` (`<= 80` inputs, `<= 120.0 s` MPS) -> call `client.release_model()` (plus `gc.collect()` / MPS cache clear) -> verify post-phase ledger & `model.safetensors` SHA-256 -> execute `T1-C` (`<= 48` inputs, `<= 180.0 s` MPS, also calling `client.release_model()` between intra-`O16` `740M -> 570M -> 440M` model loads) -> call `client.release_model()`.
   - Under `Option C`, cumulative `LOCAL_MPS` envelope across both phases is **`<= 128` MPS inputs**, **`<= 300.0 s` MPS wall-clock**, and **`<= 320 MiB`** persistent Part B (`64 MiB`) + `O16` (`256 MiB`) artifacts.
3. **`HEAVY_CPU` Isolation for `T1-A` (`N = 1,872,000`):**
   - Run `T1-A`'s `1.872M` sweep (`<= 10 GiB` peak RSS, `<= 8 GiB` temp disk, `<= 600.0 s` CPU) **isolated from** `LOCAL_MPS` runs (`MIXED_HEAVY` separation) so OS page-cache/RSS telemetry (`_process_rss_bytes`) is uncontaminated and temporary `7.14 GiB` `M2_{256,100}` memmaps are cleaned up immediately after measurement.

---

## 4. Milestone Exit Criteria

| Gate / Workstream | Mandatory Exit Criteria (All Must Pass) |
|---|---|
| **`T1-0` (Base Reconciliation)** | `git merge-base --is-ancestor 38fb035e HEAD` (and `ddc591f7` preferred) returns `0`; `0` diffs in `experiments/dataset_workbench/*`, `src/vip_fvs/*`, `src/gate*`, `experiments/persistent_local_index/*`; existing `tests/eg2_research/` (`174`) and `tests/dataset_workbench/` suites pass with `-W error`. |
| **`T1-A` (`O18` Part A CPU Infra)** | `10k`/`100k`/`320k` full arm grid and bounded `1.872M` (`M0`, `M1_256`, `M2_{256,100}`) complete within `<= 600.0 s` CPU, `<= 10 GiB` RSS, `<= 8 GiB` temp disk (cleaned up); `100%` deterministic tie-order parity vs `exact_top_k` across tie cohorts, `active=0` expansions, and rational `1/3 == 2/6` PTS ties; cross-dimension `space_id` mismatch fails closed; outputs emit `representation_quality_evidence=false`, `synthetic_vector_infra_only=true`, `eg2_mrl_recall_status="NOT_OBSERVED"`. |
| **`T1-B` (`O18` Part B MPS Probe)** | `<= 80` inclusive MPS inputs, `<= 120.0 s` MPS, `<= 64 MiB` disk, `HF_HUB_OFFLINE=1`, `model.safetensors` pre/post SHA-256 unchanged; `100%` truncated vectors finite & unit-normalized; `BF16` direct-vs-post-hoc parity **`cosine_distance <= 1e-4`** and **`max_l2_distance <= 5e-3`** across text/image/video; `3×` repeatability `<= 1e-4`; two-stage adoption candidate (if selected) reaches **`recall@10 >= 0.98`** of `768-D` oracle with `>= 2.0x` scan RAM cut (`128-D` excluded from standalone multimodal if `recall@100 < 0.90`). |
| **`T1-C` (`O16` MPS Audio Probe)** | `<= 48` MPS inputs (`45` planned + `1` `audio_config=None` guard = `46 / 48`), `<= 180.0 s` MPS, `<= 256 MiB` disk, `<= 32` synthetic assets (`28` planned), `model.safetensors` SHA-256 unchanged; `BF16` 3× audio repeatability `<= 1e-4` cosine distance, `0` NaN/zero-norm vectors; all `7` durations (`1.0 s..35.0 s`) logged with exact `input_ids`/`audio_token_id` (`258881`)/`input_features`/`mask`/`compute_sscp` counts (`<= 10.0 s` chunked fallback locked if `> 11.2 s` clamps/fails); `570M` (`vision_config=None`) matches `740M` `<= 1e-4`; `440M` (`audio_config=None`) raises `ValueError`; silence-vs-signal separability or calibrated RMS gate documented; `16 kHz` ndarray vs WAV parity `<= 1e-6` and `8 kHz` warp trap documented. |
| **`T1-D` (`O09` Offline Contracts)** | `0` MPS inputs; `100%` unit contracts pass (`-W error`): pre-penalty normalization order, `N=0`/`N=1`/`std=0` finite handling, `CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE` rejection of within-query `min-max` thresholds, `UNKNOWN != IRRELEVANT` non-coercion, `_search_lexical` wired into `_execute_compound_late_fusion` (replacing hardcoded `dense_only_no_lexical_metadata`), and `CALIBRATION_LEAKAGE_FORBIDDEN` enforcement on `test`/`eval_only` with `is_empirically_calibrated=False`. |
| **Track 2 (`O09` / `O18` / `O16` / `WP-NT-5` Real Data)** | `O22` `val >= 10–15` + `test >= 25–30` disjoint adult groups (`kappa >= 0.75`, `alpha >= 0.75`); frozen `val` calibration receipt before single `test` run; best `val`-frozen fusion arm beats `A0`, `A1`, and `A2` with `paired_group_bootstrap_ci.ci_low > 0.0` (or simpler `A3`/`A4` retained if `A5` unmerited); real `O18` `P@5`/`recall@10` verified; real `a:0` vs `v:0` rational `SOURCE_PTS` verified with `NO_AUDIO_STREAM -> NOT_OBSERVED`. |
| **Track 3 (`WP-NT-2` / `WP-NT-3` / Promotion)** | Clean `codex/vip07` convergence; zero duplicated `src/vip_fvs/` logic; `WP-NT-2` FTS5 + alias tests pass; `WP-NT-3` `CheckedLocalSemanticRuntime` + `query_by_vector` + `get_preview` pass offline; Track 1 + Track 2 evidence + Owner/maintainer signoff recorded before any `T3-C` promotion. |

---

## 5. TDD & Challenger Verification Plan

### 5.1 Strict Offline-First TDD Workflow
All Track 1 behavior changes follow `test-driven-development`:
1. **Red (Offline Unit & Contract Tests First):** Author `tests/eg2_research/test_o18_mrl_benchmark.py`, `test_o18_mrl_probe.py`, `test_o16_audio_contracts.py`, and `test_o09_fusion_contracts.py` asserting exact schemas, guards, and failure modes before writing implementation code; verify clean test failure (`python3 -m unittest` / `pytest -W error` without importing `torch`, `transformers`, or `sentence_transformers`).
2. **Green (Minimal Scoped Implementation):** Implement `mrl_benchmark.py`, `o16_audio_fixtures.py`, `o16_audio_runner.py`, `fusion_follow_up.py`, and the narrow additive hooks in `provenance.py`, `eg2_local_inference.py`, and `integration_candidates.py`.
3. **Post-Implementation Regression Check:** Re-run full `tests/eg2_research/` (`174+` existing tests + new tests) and `tests/dataset_workbench/` (if on `ddc591f7`) under `-W error` with `torch` unimported.

### 5.2 Adversarial Challenger Matrix (Per Lane)
Before accepting any Track 1 result or ledger:

| Lane | Mandatory Challenger Probes (`tests/eg2_research/` + Post-Run Audit) | Expected Fail-Closed Outcome |
|---|---|---|
| **`O18` (`T1-A`/`T1-B`)** | 1. Slice `768-D[:256]` **without** re-normalization (`||v|| < 1.0`).<br>2. Inject equal-score ties straddling `k_shortlist`, `active=0` top Stage-1 rows, and `1/3 s == 2/6 s` rational PTS ties.<br>3. Query a `256-D` index with a `768-D` vector or mismatched `space_id`.<br>4. Simulate `81`-st MPS input or `> 64 MiB` artifact write.<br>5. Verify `Part A` temporary `7.14 GiB` `1.872M` memmaps are deleted on completion. | 1. Rejected by `storage._UNIT_NORM_TOLERANCE` / `truncate_and_renormalize`.<br>2. `100%` identical hit order to `exact_top_k`.<br>3. Raises `SpaceIsolationError` (`assert_query_candidate_compatible`).<br>4. Raises `CeilingExceededError`.<br>5. Disk returns to baseline `< 64 MiB`. |
| **`O16` (`T1-C`)** | 1. Pass `.mp4` path or `22050 Hz` WAV to `encode_audio`.<br>2. Pass `8000 Hz` `np.ndarray` (`aud_sr_8khz_trap`) vs `16000 Hz` assertion.<br>3. Call `encode_audio` when `config_kwargs={"audio_config": None}`.<br>4. Feed `aud_silence_zero` and check RMS gate + `max_q cos(q, silence)`.<br>5. Compare `aud_dur_30_0s` vs `aud_dur_35_0s` and inspect `15.0 s` token counts.<br>6. Attempt to pass `v:0` integer PTS onto `AudioStreamCoordinate`. | 1. Guarded/rejected before `torchcodec`/`soxr` crash.<br>2. Rate mismatch assertion catches silent `2×` warp; trap run documents pathology.<br>3. Fails closed (`ValueError`).<br>4. `AUDIO_SILENCE_GATED` calibrated.<br>5. `35.0 s` truncation / `> 11.2 s` behavior logged verbatim; `<= 10.0 s` clamp triggers if `280` truncates.<br>6. Rejected by `validate_audio_pts_manifest` (`a:0` + `TimeBase`). |
| **`O09` (`T1-D` -> `T2-A`)** | 1. Inject `"arm_min_penalty"` before vs after normalization.<br>2. Pass `N=0`, `N=1`, and constant-spread `[0.6, 0.6, 0.6]` text arms.<br>3. Pass within-query `min-max` scores to `conjunctive_threshold_gated`.<br>4. Pass `attribute_status="UNKNOWN"` / `NOT_OBSERVED`.<br>5. Attempt calibration on `split="test"` or `eval_only` (`0-val`) bundle.<br>6. Attempt raw `"{text} <|image|>"` interleaving. | 1. Penalty computed strictly post-normalization (`< min(observed)`).<br>2. Zero `NaN`/`Inf` and zero `0.0` fabrication.<br>3. Raises `CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE`.<br>4. Preserves `UNKNOWN` (`attribute_gate_mode="demote_uncertain"` / `"abstain"`), never `CONTRADICTED_ABSENT` or `0.0`.<br>5. Raises `CALIBRATION_LEAKAGE_FORBIDDEN`.<br>6. Raises `SingleVectorInterleavingRejectedError`. |

### 5.3 Post-Execution Integrity & Boundary Verification
After any authorized Track 1 `LOCAL_MPS` run:
1. Verify `resource_ledger.json` and `inference_receipts.jsonl` match exact `<= 80` (`O18` Part B) and `<= 48` (`O16`) input caps (`<= 128` total), `<= 120.0 s` + `<= 180.0 s` MPS (`<= 300.0 s` total), and `<= 64 MiB` + `<= 256 MiB` persistent artifact caps (`<= 320 MiB` total).
2. Verify `verify_post_run_model_integrity()` confirms bit-exact pre/post SHA-256 across all 8 pinned model files (`model.safetensors = 197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`).
3. Verify `git status --short` contains zero large raw media, zero temporary `1.872M` `.f32` files, and zero edits outside `experiments/eg2_research/`, `tests/eg2_research/`, and authorized `outputs/eg2_research/` receipts.

---

## 6. Deferred, Real-Data-Blocked & Rejected Scope Guardrails

Consistent with `2026-12-01` product scope, `2026-12-05-dataset-workbench-and-non-training-eg2-design.md` (Deliverables 5–8), and `SPEC.md` §1:

| ID / Surface | Classification | Explicit Guardrail in `WP-NT-4` |
|---|---|---|
| **`O07`** | `OPTIONAL_DEFERRED` (Agentic Visual RAG) | Do not build multi-round agent loops or touch `mcp_server.py`; awaits `O03 + O04` (`WP-NT-2`/`WP-NT-3`) + `O26` prompt-injection hardening. |
| **`O08`** | `OPTIONAL_DEFERRED` (Controlled EG2 Fine-Tuning `FT1`/`FT2`) | Do not re-run `FT0` or activate `FT1`/`FT2`; `0` optimizer steps, `0` checkpoints, `model.safetensors` immutable. |
| **`O15`** | `OPTIONAL_DEFERRED` (OCR & Caption Sidecars) | Out of scope until `O04` + `O13` + caption prompt-injection defenses are ready. |
| **`O17`** | `OPTIONAL_DEFERRED` (Clustering & Auto-Categorization) | Deferred behind `O03` + real archive; `P2` background-over-pose bias (`-0.011..-0.059`) warns against naive visual clustering. |
| **`O20`** | `OPTIONAL_DEFERRED` (LiteRT / Edge Runtime) | HF `LOCAL_MPS` `BF16` (`~0.15s`/`~1.15s`, `1.68 GiB`) is already viable; revisit `O20` only on a measured edge bottleneck. |
| **`O23`** | `OPTIONAL_DEFERRED` (Text-Only Model Adaptation) | Superseded by `B1` (`+0.6643` MRR non-training lexical/alias baseline) and deferred behind `O08`. |
| **`O24`** | **`REJECTED_WITH_REASON`** (Gemma 4 Generative SFT/QLoRA) | **Permanently rejected** by 2026-12-01 Owner policy (existing Codex/Claude/AI clients serve external reasoning). Never reopen or budget. |
| **`O25`** | `OPTIONAL_DEFERRED` (TPU Trainer Adaptation) | Deferred behind `O08` and requires explicit Owner training/cloud grant. |
| **`O27`** | `OPTIONAL_DEFERRED` (ANN Vector Scalability) | Deferred; revisit **only** if `1.872M` `O18` Part A (`M2_{256,k}`) still exceeds `p95 > 250 ms` on current hardware. |
| **`O28` & Real-Data `O05`/`O06`/`O10`/`O11`/`O19`** | `REQUIRES_REAL_DATA` (`GATE_G1_CLOSED`) | No real-media intake, performer capture, or `P3` execution inside `WP-NT-4` Track 1. |
| **Parked Cutting / NLE / Render / Export Scope** | `PARKED_BY_2026_12_01_OWNER_OVERRIDE` | Never treat any semantic visual or `O16` audio timestamp as a cut/edit boundary; zero NLE/timeline/render code. |

---

## 7. Six-Cycle Cross-Deliverable Convergence Summary

- **Cycles 1–2 (Authority, Branches & API Truth):** Reconciled `independent_capability_frontier@92788977` vs `38fb035e` vs `ddc591f7`, locking `T1-0` base reconciliation prior to any Track 1 code and aligning `T1-A`–`T1-D` with verified `sentence_transformers 6.3.0`, `transformers 5.24.1`, `persistent_local_index/`, and `integration_candidates.py` line-level behavior.
- **Cycles 3–4 (Validation, Scaling & Serialization):** Enforced strict `Part A` (`CPU`, `synthetic_vector_infra_only=true`) vs `Part B` (`LOCAL_MPS`, `<= 80` inputs) separation, strict `O18 Part B -> release_model() -> O16` `LOCAL_MPS` serialization matching `P1 -> release_model() -> P2`, `HEAVY_CPU` `1.872M` isolation, and zero-collision sibling file ownership (`fusion_follow_up.py` / sequenced shared hooks).
- **Cycles 5–6 (Blockers, `WP-NT-1..5` Boundaries & Parity):** Locked `O09` empirical evaluation as `BLOCKED_PENDING_O22_REAL_LABELED_DATA` (explicitly noting `Stage 1A` and `FT1-SILVER eval_only` have `0` `val` items), aligned exact resource ceilings (`O18` Part A `<=600s`/`<=10 GiB`/`<=8 GiB`; `O18` Part B `<=80`/`<=120.0s`/`<=64 MiB`; `O16` `<=48` [`45` planned]/`<=180.0s`/`<=256 MiB`/`max_assets=32` [`28` planned]; `O09` Track 1 `0` MPS), and preserved `O24` (`REJECTED_WITH_REASON`) and `WP-NT-1/2/3/5` boundaries verbatim.
