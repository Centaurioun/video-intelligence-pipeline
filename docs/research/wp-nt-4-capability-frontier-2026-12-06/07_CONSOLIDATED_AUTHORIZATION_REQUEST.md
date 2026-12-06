# Consolidated Owner Authorization Request — WP-NT-4 Independent Non-Training Capability Frontier

**Date:** 2026-12-06  
**Work Package:** `VIP WP-NT-4` Independent Non-Training Capability Frontier (`O18`, `O16`, `O09`)  
**Current Planning Branch / Commit:** `independent_capability_frontier@92788977033515770c58444592dbcc65fde31ae6` (`== main@92788977033515770c58444592dbcc65fde31ae6`)  
**Preferred Implementation Reconciliation Anchor:** `dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686` (strictly contains `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`)  
**External Pinned Model / Spike Snapshot:** `<vip-eg2-spike-repo>/models/embeddinggemma-2` (`model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`)  
**Non-Activation Status:** `OFFLINE_PLANNING_COMPLETE_AWAITING_OWNER_GRANT`  
(`model_inference_executed = false` | `model_loaded = false` | `dependencies_installed = false` | `real_media_acquired = false` | `external_ai_called = false` | `colab_cu_spent = 0.0` | `financial_spend_usd = 0`)

> **Preservation, Epistemic & Path-Hygiene Guarantee:**  
> 1. This planning cycle produced local documentation only under `docs/research/wp-nt-4-capability-frontier-2026-12-06/`. Zero `torch`, `transformers`, or `sentence_transformers` imports, zero model loads/inference, zero package installs, zero real-media processing, and `$0` spend occurred.  
> 2. All five canonical VIP assertion evidence classes (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`) remain distinct from `NOT_OBSERVED` (strictly an availability/status condition, never an evidence class).  
> 3. Source-native `SOURCE_PTS` rational timebases (`Fraction`), immutable media, and non-editing discovery scope (semantic timestamps are never cut/edit boundaries) remain mandatory.  
> 4. All prior negative findings (`P1` `0/8` interleaved / `0/4` `0.5/0.5` raw fusion; `P2` `-0.011..-0.059` background-over-pose bias; `O10` `3/6` chance directional motion; `O06` `2/4 = 50%` cross-source `P@1`; `0/60` MediaPipe dark-stage detection) remain preserved verbatim and are **not** repeated.

---

## 1. Current Non-Activation State & Mandatory Pre-Implementation Base-Branch Reconciliation

### 1.1 Verified Planning Readiness (Zero Execution Footprint)

| Deliverable / Lane | Planning Spec | Current State | Execution Readiness |
|---|---|---|---|
| **Lane A (`O18`) — MRL & Retrieval Efficiency** | `docs/research/wp-nt-4-capability-frontier-2026-12-06/01_O18_MRL_EXPERIMENT_SPEC.md` | `SPEC_READY_AWAITING_OWNER_AUTHORIZATION` | `Part A` (`CPU/NumPy` scaling `10k..1.872M`) and `Part B` (`LOCAL_MPS` `<= 80` inputs) ready post-reconciliation + grant. |
| **Lane B (`O16`) — Audio Semantic Retrieval** | `docs/research/wp-nt-4-capability-frontier-2026-12-06/02_O16_AUDIO_EXPERIMENT_SPEC.md` | `DOCS_ONLY_PLANNING_SPEC` | Synthetic `16 kHz` `LOCAL_MPS` feasibility probe (`<= 48` inputs; `45` active + `1` `P_AUDIO_DISABLED_GUARD` slot = `46 / 48`) ready post-reconciliation + grant. |
| **Lane C (`O09`) — Constraint-Aware Fusion Follow-Up** | `docs/research/wp-nt-4-capability-frontier-2026-12-06/03_O09_FUSION_FOLLOWUP_DESIGN.md` | **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** | Real calibration/eval blocked pending `O22`; optional `0`-MPS offline normalization/intent/lexical unit contracts (`is_empirically_calibrated=False`) ready post-reconciliation + grant. |
| **Reuse & Boundary Matrix** | `docs/research/wp-nt-4-capability-frontier-2026-12-06/04_EXISTING_CODE_REUSE_MATRIX.md` | `VERIFIED_AGAINST_COMMITS` | Exact symbol inventory and non-overlap boundaries verified across `92788977`, `38fb035e`, `ddc591f7`, and `codex/vip07@7c94502f`. |

### 1.2 Mandatory Pre-Implementation Base-Branch Reconciliation (Triggered by Any Non-Hold Grant)

Verified Git topology shows that `independent_capability_frontier@92788977033515770c58444592dbcc65fde31ae6` matches canonical `main@92788977` and **does NOT contain** `experiments/eg2_research/`, `tests/eg2_research/`, or `experiments/dataset_workbench/`. Therefore, **zero WP-NT-4 Python code or test files may be written directly onto `92788977`**.

Selecting **any non-Hold option (`Option A`, `Option B`, or `Option C`)** explicitly authorizes the following two-step implementation envelope:
1. **Mandatory Base-Branch Reconciliation:** Cleanly reconcile the WP-NT-4 implementation branch from `92788977` onto **`dataset_workbench_research@ddc591f7e2179c1b5b81607f2c4796833615b686`** (strictly preferred because `ddc591f7` is a fast-forward descendant of `embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5` and includes additive `required_splits` / `extra_group_axes` updates in `eg2_research/{contracts.py,eval_harness.py}`), or at minimum onto **`embeddinggemma2_multimodal_research@38fb035e7646756b7d41593994852bee3f7256e5`**, plus fast-forward or clean cherry-pick/merge of the `docs/research/wp-nt-4-capability-frontier-2026-12-06/` planning commit. Verify `git merge-base --is-ancestor 38fb035e7646756b7d41593994852bee3f7256e5 HEAD` (and `ddc591f7e2179c1b5b81607f2c4796833615b686` when basing on Workbench) and verify a clean tree before writing any code.
2. **Strictly Scoped Code & Test Additions:** Authorize **only** scoped runner, contract, and unit/probe test additions inside **`experiments/eg2_research/`** and **`tests/eg2_research/`** for the selected lane(s), with **zero** modifications to `experiments/dataset_workbench/*`, `experiments/persistent_local_index/*`, `src/vip_fvs/*`, `src/gate*`, `apps/`, or `codex/*` (`codex/vip07-*`).

---

## 2. Owner Decision Matrix (Select One Option)

Please select **one** option (`Option 0`, `Option A`, `Option B`, or `Option C [Recommended]`):

| Option | Scope & Pre-Code Reconciliation | MPS Inputs | Compute & Memory Ceilings | Disk Footprint Ceiling | Real Media / Weights / Installs / Spend |
|---|---|---|---|---|---|
| **Option 0 — Hold Offline Freeze** *(Default without Owner grant)* | Zero base reconciliation; zero code/test edits; retain `docs/research/wp-nt-4-capability-frontier-2026-12-06/` offline only. | `0` | `0.0 s` MPS; `0.0 s` CPU benchmark | `0` extra bytes | `0` real media; `0` weight updates; `0` installs; `$0` spend; `0.0` Colab CU |
| **Option A — `O18` MRL (`Part A` + `Part B`) + `O09` Offline Unit Contracts** *(included by default unless excluded in Owner Notes)* | Reconcile onto `ddc591f7` (or `38fb035e`); scoped `O18` runner/contracts + `O09` offline normalization unit contracts (included by default unless explicitly excluded in Owner Notes) in `experiments/eg2_research/` & `tests/eg2_research/`. *(Zero `O16` audio code or MPS runs.)* | **`<= 80`** cumulative inclusive (`O18` Part B); **`0`** (`O18` Part A & `O09`) | • **Part A:** `<= 600.0 s` CPU wall-clock, `<= 10 GiB` peak RSS<br>• **Part B:** `<= 120.0 s` `LOCAL_MPS` `BF16` (incl. `model_load`)<br>• **`O09` Unit Contracts:** `0.0 s` MPS | • **Part A:** `<= 8 GiB` temp disk *(full `storage.py`/`index.sqlite` up to `320k` rows; raw `np.memmap` `7.141 GiB` for `256+768` + lightweight mask/metadata stub at `1.872M`, deleted post-run)*<br>• **Part B:** `<= 64 MiB` (`67_108_864` B) persistent `.npy` + receipts<br>• **`O09`:** `< 1 MiB` test receipts | `HF_HUB_OFFLINE=1` & `TRANSFORMERS_OFFLINE=1`; `0` weight updates / `0` checkpoints; `0` real media; `0` installs; `$0` spend; `0.0` Colab CU |
| **Option B — `O16` Bounded `LOCAL_MPS` Synthetic Audio Feasibility Probe** | Reconcile onto `ddc591f7` (or `38fb035e`); scoped `O16` `encode_audio` / `AudioStreamCoordinate` / synthetic fixture & probe runner in `experiments/eg2_research/` & `tests/eg2_research/`. *(Zero `O18` MRL and zero `O09` fusion code.)* | **`<= 48`** cumulative (`45` active + `1` `P_AUDIO_DISABLED_GUARD` slot = **`46 / 48`**, `2`-input buffer) | `<= 180.0 s` cumulative `LOCAL_MPS` `BF16` (`float16` forbidden; intra-`O16` `client.release_model()` between `740M -> 570M -> 440M` loads) | **`<= 256 MiB`** (`268_435_456` B) artifact + manifest disk footprint (`max_assets=32`, `28` planned) | `HF_HUB_OFFLINE=1` & `TRANSFORMERS_OFFLINE=1`; `0` weight updates / `0` checkpoints; `0` real media; `0` `torchcodec`/`soxr` installs; `$0` spend; `0.0` Colab CU |
| **Option C *(Recommended Independent Frontier)* — Combined `O18` (`Part A` + `Part B`) + `O16` (Synthetic Audio MPS) + `O09` Offline Unit Contracts** | Reconcile onto `ddc591f7` (or `38fb035e`); scoped `experiments/eg2_research/` & `tests/eg2_research/` additions for `O18`, `O16`, and `O09` offline unit contracts (`is_empirically_calibrated=False`). | **`<= 128`** cumulative inclusive (`<= 80` `O18` Part B + `<= 48` `O16` [`45` active + `1` `P_AUDIO_DISABLED_GUARD` slot = `46 / 48`]; `0` Part A; `0` `O09`) | • **`O18` Part A:** `<= 600.0 s` CPU, `<= 10 GiB` RSS<br>• **Serialized `LOCAL_MPS` `BF16`:** **`<= 300.0 s`** via **`O18` (`<= 120.0 s`) -> `release_model()` -> `O16` (`<= 180.0 s`, intra-`O16` `client.release_model()` between `740M -> 570M -> 440M` loads)** | • **`O18` Part A:** `<= 8 GiB` temp disk *(full `storage.py`/`index.sqlite` up to `320k`; raw `np.memmap` `7.141 GiB` for `256+768` + lightweight mask/metadata stub at `1.872M`, deleted post-run)*<br>• **Persistent `Part B` + `O16`:** **`<= 320 MiB`** (`<= 64 MiB` `O18` + `<= 256 MiB` `O16`; `< 1 MiB` `O09` unit receipts)<br>• **`O16` `max_assets=32`** (`28` planned) | `HF_HUB_OFFLINE=1` & `TRANSFORMERS_OFFLINE=1`; `0` weight updates / `0` checkpoints; `0` real media; `0` external AI; `0` `torchcodec`/`soxr` installs; `$0` spend; `0.0` Colab CU |

### 2.1 Detailed Per-Option Ceiling & Deliverable Breakdown

#### Option A — `O18` MRL (`Part A` + `Part B`) + `O09` Offline Normalization Unit Contracts *(Included by Default)*
- **Authorized Code Surface (`experiments/eg2_research/`, `tests/eg2_research/` post-reconciliation):**
  - `O18`: `mrl_benchmark.py`, additive `truncate_dim: int | None = None` + explicit `float64` L2 re-normalization (`norm <= 1e-12` / non-finite fail-closed guard) in `eg2_local_inference.py`, and additive `embedding_dim: int = 768` in `integration_candidates.py:build_candidate_space_binding` so each `d in {768, 512, 256, 128}` binds an isolated `SpaceBinding` / `space_id` (`bfloat16` inference precision kept distinct from `float32` `<f4` persistent memmap storage).
  - `O09` offline unit contracts (**included by default under Option A unless explicitly excluded in Owner Notes**): score normalization (`"none"`, `"zscore"`, `"minmax"` applied strictly to observed arm scores **before** `arm_min_penalty`, with `N <= 1`, `std <= eps`, `span <= eps` guards), dual-scale separation (conjunctive thresholds strictly on raw/corpus-calibrated scales, never within-query `min-max`), deterministic intent routing (`REINFORCE`, `SCENE_CONSTRAINT`, `OVERRIDE_ATTRIBUTE`), `_search_lexical` wiring inside `_execute_compound_late_fusion`, `UNKNOWN`/`NOT_OBSERVED` attribute abstention, and `CALIBRATION_LEAKAGE_FORBIDDEN` firewall tests (`is_empirically_calibrated=False`, `0` MPS inputs).
- **Exact `O18` Part A Ceilings (`CPU/NumPy` only, zero `torch`/`transformers`/`sentence_transformers`):**
  - Scale sweep `N in {10_000, 100_000, 320_000, 1_872_000}`: runs full `storage.py` (`index.sqlite`) across `M0`, `M1_{512,256,128}`, and `M2_{d,k}` (`k_shortlist in {20, 50, 100, 200, 500}`) up to `320_000` rows, and at `1_872_000` rows uses sequential raw `np.memmap` (`7.141 GiB` for `256+768` in `M0` / `M1_256` / `M2_{256,100}`) + a lightweight mask/metadata stub (instead of full `storage.py`/`index.sqlite` bloat) so the `<= 8 GiB` temp disk ceiling holds strictly, cleaned up post-measurement.
  - Hard limits: `<= 600.0 s` CPU wall-clock, `<= 10 GiB` peak RSS, `<= 8 GiB` temp disk, `0` MPS inputs.
  - Mandatory non-claim schema flags: `representation_quality_evidence = false`, `synthetic_vector_infra_only = true`, `eg2_mrl_recall_status = "NOT_OBSERVED"`, `evidence_class = null`.
- **Exact `O18` Part B Ceilings (`LOCAL_MPS` `BF16`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`):**
  - Hard input budget: **`<= 80` cumulative inclusive MPS inputs** (`<= 68` primary `768-D` cached `.npy` corpus/queries + `<= 9` direct-`truncate_dim` parity probes across `d in {512, 256, 128}` on `1` text + `1` PNG + `1` `16f` video + `<= 3` repeatability controls).
  - Hard compute/storage limits: `<= 120.0 s` cumulative `LOCAL_MPS` (incl. `model_load`), `<= 64 MiB` (`67_108_864` B) persistent cached `.npy` + receipts + fixtures disk footprint, `0` weight updates, `0` checkpoints, `0` real media, `$0` spend.

#### Option B — `O16` Bounded `LOCAL_MPS` Synthetic Audio Feasibility Probe
- **Authorized Code Surface (`experiments/eg2_research/`, `tests/eg2_research/` post-reconciliation):**
  - `EG2LocalInferenceClient.encode_audio(...)` (accepting in-memory 1-D `16000 Hz` `float32` `np.ndarray` or `16 kHz` mono PCM WAV via `soundfile` only; zero `torchcodec`/`soxr` installs) + `audio_soft_token_count` (`258881`) & `input_features`/`input_features_mask` receipt fields + `soundfile`/`scipy` preflight check in `eg2_local_inference.py`.
  - Companion `AudioStreamCoordinate` (`audio_stream_selector="a:0"`, `SOURCE_PTS` rational `Fraction` alignment via `src/gate3/rational.py:TimeBase`, `NO_AUDIO_STREAM`/`AUDIO_NOT_PRESENT` state) + `validate_audio_pts_manifest` in `provenance.py` (leaving `TemporalCoordinate` and `v:0` untouched).
  - `o16_audio_fixtures.py` and `o16_audio_runner.py` (`seed = 20261206`).
- **Exact `O16` Input & Resource Ceilings:**
  - Hard input budget: **`<= 48` cumulative `LOCAL_MPS` inputs** (`45` active = `18` `P_AUDIO_POOL` + `8` `P_TEXT_QUERIES` [6 `Retrieval-query` + 2 `None` controls] + `7` `P_DURATION_SWEEP` [`1.0 s`, `5.0 s`, `11.0 s`, `11.2 s`, `15.0 s`, `30.0 s`, `35.0 s`] + `2` `P_SAMPLING_CONTROLS` [`aud_sr_8khz_trap` + `16 kHz` mono WAV roundtrip] + `4` `P_REPEATABILITY` + `4` `P_SELECTIVE_PARITY` [`vision_config=None` `570M`] + `2` `P_CROSS_MODAL_VIDEO`, plus `1` reserved `P_AUDIO_DISABLED_GUARD` slot [`audio_config=None` `440M`] = **`46 / 48`**, leaving a `2`-input contingency buffer).
  - Hard asset/compute/storage limits: `max_assets = 32` (`28` planned: `26` synthetic `16 kHz` mono `float32` audio clips + `2` synthetic `8`-frame RGB video controls), `<= 180.0 s` cumulative `LOCAL_MPS` (`BF16` only; `float16` forbidden; intra-`O16` `client.release_model()` executed between `740M -> 570M -> 440M` model loads), `<= 256 MiB` (`268_435_456` B) artifact/manifest disk footprint, `HF_HUB_OFFLINE=1` & `TRANSFORMERS_OFFLINE=1`, `0` weight updates, `0` checkpoints, `0` real media, `$0` spend.

#### Option C *(Recommended Independent Frontier)* — Combined `O18` (`Part A` + `Part B`) + `O16` + `O09` Offline Unit Contracts
- Combines **Option A** and **Option B** cleanly as Track 1 work independent of `O22` real data and `codex/vip07` convergence:
  - **MPS Input Budget:** `<= 128` cumulative `LOCAL_MPS` inputs (`<= 80` `O18` Part B + `<= 48` `O16` [`45` active + `1` `P_AUDIO_DISABLED_GUARD` slot = `46 / 48`]; `0` for `O18` Part A; `0` for `O09` offline unit contracts).
  - **MPS Execution Budget:** `<= 300.0 s` cumulative `LOCAL_MPS` `BF16`, **strictly serialized** (`O18` Part B `<= 120.0 s` -> explicit `release_model()` / MPS memory release -> `O16` `<= 180.0 s` with intra-`O16` `client.release_model()` between `740M -> 570M -> 440M` loads) so `740M`, `570M`, and `440M` models never contend concurrently on Unified Memory.
  - **CPU & Temp Disk (`O18` Part A):** `<= 600.0 s` CPU wall-clock, `<= 10 GiB` peak RSS, `<= 8 GiB` temp disk (full `storage.py`/`index.sqlite` up to `320k` rows; raw `np.memmap` `7.141 GiB` for `256+768` + lightweight mask/metadata stub at `1.872M`, cleaned up on completion).
  - **Persistent Artifact Disk:** `<= 320 MiB` (`<= 64 MiB` `O18` Part B + `<= 256 MiB` `O16`; `< 1 MiB` `O09` unit-test receipts).
  - **Zero-Cost / Zero-Mutation Invariants:** `0` weight updates, `0` checkpoints, `HF_HUB_OFFLINE=1` & `TRANSFORMERS_OFFLINE=1`, `0.0` Colab CU, `$0` financial spend, `0` real media, `0` external AI calls, `0` dependency installs.

---

## 3. Mandatory Pre-Run, In-Run & Post-Run Safety Controls & Hard Stop Conditions

Every non-Hold execution option (`A`, `B`, or `C`) MUST enforce all applicable controls fail-closed:

### 3.1 Pre-Run Gates
1. **Base-Branch & Ownership Verification:** Confirm `git merge-base --is-ancestor 38fb035e7646756b7d41593994852bee3f7256e5 HEAD` (and `ddc591f7e2179c1b5b81607f2c4796833615b686` when basing on Workbench), clean working tree, and exclusive file scope (`experiments/eg2_research/` and `tests/eg2_research/` only; zero edits to `experiments/dataset_workbench/*`, `experiments/persistent_local_index/*`, `src/vip_fvs/*`, `src/gate*`, `apps/`, or `codex/*`).
2. **Offline & Snapshot Integrity Gate (`eg2_local_inference.py`):** Call `enforce_offline_env()` (`HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`), verify `LOCAL_MPS` availability (`STOP_MPS_UNAVAILABLE_NO_CPU_FALLBACK` — no silent CPU fallback for `LOCAL_MPS` probes), reject `dtype == "float16"`, and execute `verify_model_snapshot_fingerprints()` against all 8 pinned files including `model.safetensors` SHA-256 (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`) and `apache-2.0` license metadata.
3. **Zero-Install Audio Preflight (`O16`):** Verify `soundfile` (`0.14.0`) and `scipy` (`1.18.1`) presence without installing `torchcodec`, `soxr`, `librosa`, `torchaudio`, or `av`. Restrict primary inputs to deterministic `16000 Hz` mono `float32` `np.ndarray` or `16 kHz` mono PCM WAV (`soundfile`).

### 3.2 In-Run Controls & Hard Stop Conditions
1. **`LaneBResourceGuard` Metering:** Reserve inputs via `reserve_inputs(...)` **before** every `model.encode(...)` call; track `record_mps_elapsed(...)`, `check_artifact_footprint(...)`, and `register_assets(...)` (`max_assets = 32` for `O16`), enforcing `0` optimizer steps, `0` checkpoints, and `network_egress = False`. Any ceiling breach raises `CeilingExceededError` fail-closed.
2. **Serialized MPS Lifecycle (Option C & Intra-`O16`):** Run `O18` Part B (`<= 120.0 s`) to completion and execute explicit `release_model()` (plus MPS cache release) **before** starting `O16` (`<= 180.0 s`); inside `O16`, execute `client.release_model()` between `740M -> 570M -> 440M` model loads.
3. **`O18` `BF16` Parity & Finite/Norm Guards:**
   - Every truncated vector (`512`, `256`, `128`) MUST undergo post-slice L2 re-normalization (`normalize_embeddings=True` or `float64` `vec / norm`) and fail closed on non-finite coordinates or `norm <= 1e-12` (`VECTOR_NON_FINITE` / `VECTOR_NOT_UNIT_NORM`).
   - `BF16` direct-`truncate_dim` vs post-hoc `768-D` slice parity MUST use `repeatability_summary` with `BF16`-appropriate bounds: **`cosine_distance <= 1e-4`** and **`max_l2_distance <= 5e-3`** (exact `<= 1e-6` parity applies strictly to an explicit `FP32` or `bfloat16`-casted parity control). Halt and inspect if exceeded.
   - If `128-D` drops `recall@100 < 0.90` on `Part B` multimodal queries, record the measured collapse verbatim and reject standalone `128-D` for multimodal search.
   - `Part A` runs full `storage.py` (`index.sqlite`) up to `320k` rows, and at `1.872M` rows executes sequential raw `np.memmap` (`M0`, `M1_256`, `M2_{256,100}`, `7.141 GiB` max for `256+768`) + a lightweight mask/metadata stub so the `<= 8 GiB` temp disk ceiling and `<= 10 GiB` RSS ceiling hold strictly; halt on RSS/disk/CPU ceiling breach.
4. **`O16` Duration Clamp, Repeatability & Isolation Rules:**
   - Halt immediately (`O16_STOP_RECEIPT`) on NaN/Inf embeddings, `BF16` 3× repeatability or `vision_config=None` (`570M`) vs `740M` parity `max_cosine_distance > 1e-4`, `audio_config=None` failing to raise `ValueError`, or unhandled `torchcodec`/`soxr` crash on the `16 kHz` primary path.
   - **Duration Clamp Rule (`audio_seq_length=280` Fallback):** Across `{1.0 s, 5.0 s, 11.0 s, 11.2 s, 15.0 s, 30.0 s, 35.0 s}`, if `audio_seq_length=280` (`11.2 s`) causes truncation, token-feature `numel()` mismatch (`modeling_embedding_gemma2.py:844`), or `ValueError` above `11.2 s` (`179_200` samples), immediately **lock a chunked `<= 10.0 s` audio window contract** (`CONTEXT` parity) and halt raw single-call encodings `> 10.0 s`.
   - Preserve `load_audio_from_video=False` on all visual video encodings and enforce the `aud_sr_8khz_trap` sampling-rate check + pre-encoding RMS silence gate (`AUDIO_SILENCE_GATED`).
   - Enforce the synthetic-audio non-claim rule: report findings strictly as synthetic acoustic-pattern sensitivity and processor stability (`SYNTHETIC_ONLY`), never real-world speech, applause, music, or performing-arts retrieval accuracy.
5. **`O09` Offline Unit-Contract Fail-Closed Guards:**
   - Reject any attempt to feed within-query `min-max` scores into `conjunctive_threshold_gated` thresholds (`CONJUNCTIVE_REQUIRES_ABSOLUTE_OR_VAL_SCALE`).
   - Reject any attempt to tune parameters on `test` or `eval_only` `0-val` bundles (`CALIBRATION_LEAKAGE_FORBIDDEN`), keep `is_empirically_calibrated=False` / `calibration_status="UNVALIDATED_HEURISTIC_DEFAULT"` on all offline unit tests, and preserve `UNKNOWN`/`NOT_OBSERVED` distinct from `CONTRADICTED_ABSENT`/`0.0`.

### 3.3 Post-Run Integrity & Hygiene Checks
1. Execute `verify_post_run_model_integrity()`: any mismatch against pre-run `model.safetensors` SHA-256 (`197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`) triggers `POST_RUN_BASELINE_MUTATED` and invalidates the run.
2. Confirm `O18` Part A temporary `1.872M` memmap files are deleted/reclaimed so persistent disk remains strictly within the `Part B` (`<= 64 MiB`) + `O16` (`<= 256 MiB`) limits (`<= 320 MiB` combined).
3. Emit atomic JSON receipts (`_write_json_atomic`) preserving explicit non-claim fields (`representation_quality_evidence=false` on Part A, `synthetic_only=true`, `ballet_efficacy_claimed=false`, `is_empirically_calibrated=false` on `O09`, `NOT_OBSERVED` on unexecuted/real-data metrics).

---

## 4. Explicitly Excluded / Deferred Scope (NOT Requested in This Grant)

Approving `Option A`, `Option B`, or `Option C` authorizes **zero** activity in any of the following excluded/deferred areas, each requiring a separate explicit Owner decision or upstream unblock:

| Excluded / Deferred Area | Current Status / Blocker | Why Excluded from This Grant |
|---|---|---|
| **`O09` Empirical `val` Calibration & Held-Out `test` Evaluation** | **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** | Synthetic `P1`/`P2` signal is exhausted (`0/8`, `0/4`); `Stage 1A` and `FT1-SILVER eval_only` have `0` `val` items and cannot calibrate `O09` without `CALIBRATION_LEAKAGE_FORBIDDEN`. |
| **Probe `P3` (`O06`/`O10` Source-Disjoint Eval, `<= 32` MPS inputs)** | **`BLOCKED_PENDING_O22_HUMAN_LABELED_PILOT`** | Requires cleared `O22` human-labeled adult clips (`assert_reference_query_source_disjoint`). |
| **`O18` Real-Archive `P@5` / `nDCG@10` & `O16` Real-Audio Container Validation** | Deferred to Track 2 (`O22` / `Stage 1A`) | Track 1 uses synthetic/CPU benchmarks only; future real container audio requires offline `/opt/homebrew/bin/ffmpeg` (`-ar 16000 -ac 1`) + `AudioStreamCoordinate`. |
| **Real-Media Acquisition, Shoots, Protected Archive Access** | Deferred (`O22`, `O28`) | `0` real media authorized in `WP-NT-4` Track 1. |
| **Dependency Installations (`torchcodec`, `soxr`, `librosa`, `torchaudio`, `av`)** | **Explicitly NOT Requested** | In-memory `16 kHz` `np.ndarray` / `soundfile` WAV (and offline `ffmpeg` in future Track 2) bypasses all absent packages cleanly. |
| **Fine-Tuning / Training (`FT0` reopen, `FT1`, `FT2`, `O08`, `O23`, `O25`; `O24` rejected)** | Deferred / `O24` `REJECTED_WITH_REASON` | `WP-NT-4` is strictly non-training (`0` optimizer steps, `0` checkpoints). |
| **Reopening `WP-NT-1` Dataset Workbench (`experiments/dataset_workbench/*`)** | `COMPLETE_AND_PUBLISHED` (`ddc591f7`) | `WP-NT-4` may consume exported `DatasetBundle` artifacts only; zero Workbench edits. |
| **`WP-NT-2` / `WP-NT-3` & `codex/vip07` Integration (`src/vip_fvs/*`, `apps/*`, `mcp_server.py`)** | Deferred to Track 3 (post-`codex/vip07` convergence) | Active Codex frontier owns `src/vip_fvs/*` and `apps/macos/VIPDesktop/*`; zero duplication or edits permitted. |
| **Canonical `src/gate*` / `experiments/persistent_local_index/*` Mutations** | Frozen read-only infrastructure | Reuse via imports/wrappers inside `experiments/eg2_research/` only. |
| **Remote Push (`git push`), Canonical `main` Integration, VIP Gate Promotion, External AI, Cloud / Colab Spend** | **Prohibited without separate grant** | Local offline research execution only (`$0` spend, `0.0` Colab CU, `HF_HUB_OFFLINE=1`). |

---

## 5. Owner Sign-Off Block

Record exactly **one** option below to authorize or hold the bounded `WP-NT-4` execution frontier:

- [ ] **Option 0 — Hold Offline Freeze** (`0` reconciliation, `0` code edits, `0` MPS, `0` CPU benchmark, `$0`)
- [ ] **Option A — `O18` MRL (`Part A` CPU [`<= 8 GiB` temp disk via `storage.py` to `320k` + raw `np.memmap` `7.141 GiB` + stub at `1.872M`] + `Part B` `<= 80` MPS inputs / `<= 120.0 s` / `<= 64 MiB`) + `O09` Offline Unit Contracts (`0` MPS; included by default unless explicitly excluded in Owner Notes)**
- [ ] **Option B — `O16` Synthetic Audio Feasibility (`<= 48` MPS inputs [`45` active + `1` `P_AUDIO_DISABLED_GUARD` slot = `46 / 48`] / `<= 180.0 s` with intra-`O16` `client.release_model()` between `740M -> 570M -> 440M` / `<= 256 MiB` / `max_assets=32`)**
- [ ] **Option C *(Recommended)* — Combined `O18` + `O16` + `O09` Offline Unit Contracts (`<= 128` MPS inputs [`<= 80` + `46/48`], `<= 300.0 s` serialized `LOCAL_MPS` `BF16` [`O18 -> release_model() -> O16` with intra-`O16` `client.release_model()`], `<= 600.0 s` CPU / `<= 10 GiB` RSS / `<= 8 GiB` temp disk [`7.141 GiB` raw `np.memmap` + stub at `1.872M`], `<= 320 MiB` persistent `Part B` + `O16` disk)**

**Mandatory Conditions Acknowledged on Non-Hold Selection (`A`, `B`, or `C`):**
- [ ] Authorize mandatory pre-implementation base-branch reconciliation from `92788977` onto `dataset_workbench_research@ddc591f7` (or `embeddinggemma2_multimodal_research@38fb035e`) plus the `docs/research/wp-nt-4-capability-frontier-2026-12-06/` commit.
- [ ] Authorize scoped additions strictly inside `experiments/eg2_research/` and `tests/eg2_research/` with zero edits to `experiments/dataset_workbench/*`, `experiments/persistent_local_index/*`, `src/vip_fvs/*`, `src/gate*`, `apps/`, or `codex/*`.
- [ ] Confirm all deferred items in §4 (`O09` empirical calibration `BLOCKED_PENDING_O22_REAL_LABELED_DATA`, Probe `P3`, real media, `torchcodec`/`soxr` installs, `FT1`/`FT2`, `WP-NT-1`/`2`/`3`, remote push, Gate promotion) remain locked.

**Owner Decision / Signature:** `______________________________`  
**Date (UTC):** `______________________________`  
**Additional Notes / Constraints:** `____________________________________________________________`
