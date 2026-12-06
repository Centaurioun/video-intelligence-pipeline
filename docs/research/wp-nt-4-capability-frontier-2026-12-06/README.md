# VIP `WP-NT-4`: Independent Non-Training Capability Frontier — Overview & Index

**Date:** 2026-12-06  
**Work Package:** `VIP WP-NT-4` (`O18` MRL & Retrieval Efficiency, `O16` Audio Semantic Retrieval, `O09` Constraint-Aware Fusion Follow-Up)  
**Cycle Status:** `DOCS_ONLY_PLANNING_COMPLETE_AWAITING_OWNER_GRANT`  
**Owner Decision Anchor:** `docs/research/wp-nt-4-capability-frontier-2026-12-06/07_CONSOLIDATED_AUTHORIZATION_REQUEST.md`  

---

## 1. Worktree & Ancestry Verification Record

Verified directly against repository Git state on 2026-12-06:

| Branch / Worktree | Exact Commit SHA | Relationship to `main` | Contents & Writer Status |
|---|---|---|---|
| `main` (canonical) | `92788977033515770c58444592dbcc65fde31ae6` | Base anchor (`PR #335`) | Core `src/gate0..3`, `experiments/persistent_local_index/`, `docs/research/embeddinggemma2-cookbook-2026-12-01/` (**UNMODIFIED**) |
| `independent_capability_frontier` *(active planning worktree)* | `92788977033515770c58444592dbcc65fde31ae6` | `== main@92788977` (`0` commits ahead) | Contains **only** the new docs directory `docs/research/wp-nt-4-capability-frontier-2026-12-06/`; does **not** yet contain `experiments/eg2_research/` or `experiments/dataset_workbench/` |
| `embeddinggemma2_multimodal_research` *(read-only ref)* | `38fb035e7646756b7d41593994852bee3f7256e5` | `92788977 + 15` commits | `M0`/`M1`, `FT0`, `M2` Lane B, `P1`/`P2`, `experiments/eg2_research/*`, `tests/eg2_research/*`, `pilot_package/*` (**CLEAN / UNREOPENED**) |
| `dataset_workbench_research` *(read-only ref)* | `ddc591f7e2179c1b5b81607f2c4796833615b686` | `38fb035e + 15` commits (`92788977 + 30`) | Published `WP-NT-1A/1B/1C` Workbench (`experiments/dataset_workbench/*`, `tests/dataset_workbench/*`) + additive `required_splits` / `extra_group_axes` in `eg2_research/{contracts.py,eval_harness.py}` (**CLEAN / UNREOPENED**) |
| `codex/vip07-evidence-first-discovery` *(read-only ref)* | `7c94502fd168e903217728c5e89d5d772d238172` | Active Codex frontier (with `p2-a@f27fc377`, `p42@cfe29a64`, `f68@57189e5a`) | Owns `src/vip_fvs/*` and `apps/macos/VIPDesktop/*` (`WP-NT-2` / `WP-NT-3` target post-convergence; **UNTOUCHED**) |
| `<vip-eg2-spike-repo>` *(external ref)* | `main@9bcc8c0f44bcdfa275de185527859e2af73856ce` / `origin/main@78a34995af8521955924200ae314b7d474107b02` *(historically cited as `ballet-mr@78a34995` in `provenance.py`)* | External read-only spike | Hosts pinned `models/embeddinggemma-2/` (`model.safetensors` SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`) (**UNTOUCHED**) |

### Why Planning Docs Live Here vs. Mandatory Pre-Implementation Reconciliation
1. **Zero-Collision Docs Placement:** Both `embeddinggemma2_multimodal_research@38fb035e` and `dataset_workbench_research@ddc591f7` are preserved checkpointed/published worktrees. Writing planning docs exclusively inside `independent_capability_frontier/docs/research/wp-nt-4-capability-frontier-2026-12-06/` guarantees zero file collisions with `38fb035e`, `ddc591f7`, `main`, or `codex/vip07-*`.
2. **Mandatory Base-Branch Reconciliation Before Any Code (`T1-0`):** Because `independent_capability_frontier@92788977` does **not** contain `experiments/eg2_research/`, **zero future `WP-NT-4` Python or test code may be written directly on `92788977`**. Upon an approved non-Hold Owner grant (`Option A`, `B`, or `C`), the implementation branch MUST first reconcile cleanly onto **`dataset_workbench_research@ddc591f7`** (strictly preferred, inheriting `38fb035e` + additive `eval_only` `contracts.py`/`eval_harness.py` updates) or **`embeddinggemma2_multimodal_research@38fb035e`**, merge/cherry-pick `docs/research/wp-nt-4-capability-frontier-2026-12-06/`, verify `git merge-base --is-ancestor`, and restrict all additions to `experiments/eg2_research/` and `tests/eg2_research/`.

---

## 2. One-Minute Executive Summary Across Lanes A (`O18`), B (`O16`), and C (`O09`)

### Lane A — `O18`: Matryoshka Representation Learning (MRL) & Retrieval Efficiency
- **Verified Model & Normalization Mechanics (`sentence_transformers 6.3.0` + `modules.json`):** `google/embeddinggemma-2` natively outputs `768-D` (`[0: Transformer, 1: Pooling, 2: Normalize]`) and documents trained MRL tiers `512` (`1:1.5`), `256` (`1:3`), and `128` (`1:6`, with a sharp multimodal/audio cliff on `128-D`: `MMEB v2 59.01 -> 45.65`, `MSEB 69.54 -> 56.71`, whereas `256-D` holds `56.24` / `66.76`). Crucially, `truncate_embeddings` runs **after** `2_Normalize` in `torch.bfloat16`, and `SentenceTransformer.encode()` defaults to **`normalize_embeddings=False`**. Un-normalized prefixes silently break dot-product cosine ranking and fail `storage.py:_UNIT_NORM_TOLERANCE`. Every truncated vector MUST be L2-renormalized post-slice (`float64` guard `norm > 1e-12`), and `BF16` direct-vs-post-hoc parity MUST use `BF16`-appropriate bounds (`cosine_distance <= 1e-4`, `max_l2_distance <= 5e-3`). Arbitrary PCA/SVD is prohibited as an MRL substitute.
- **Verified Artifact State & Two-Part Protocol:** `outputs/eg2_research/{lane_b,probes_p1_p2}/` persisted **zero** raw `768-D` `.npy`/`.f32` vector arrays. `O18` therefore cleanly separates:
  - **Part A (`CPU/NumPy` Infra, `0` MPS):** Scales `M0` (`768-D`), `M1_d` (`512/256/128-D`), and two-stage shortlist+rerank `M2_{d,k}` across `N in {10k, 100k, 320k, 1.872M}` (`<= 600.0 s` CPU, `<= 10 GiB` RSS, `<= 8 GiB` temp disk, cleaned up post-run; exercises full `storage.py`/`index.sqlite` up to `320k` and raw `np.memmap` `vectors.f32` + lightweight mask/metadata stub at `1.872M` so temp disk stays `<= 8 GiB`; `M2_{256,100}` cuts `1.872M` hot scan mmap RAM **`3.0x`** from `5.36 GiB -> 1.79 GiB` with `~300 KiB` Stage-2 reads). Emits `synthetic_vector_infra_only=true`, `representation_quality_evidence=false`, `eg2_mrl_recall_status="NOT_OBSERVED"`.
  - **Part B (`LOCAL_MPS` `BF16` Probe):** Encodes `<= 80` cumulative inclusive inputs (`<= 68` primary cached `768-D` `.npy` + `<= 9` direct-`truncate_dim` parity + `<= 3` repeats; `<= 120.0 s` MPS, `<= 64 MiB` disk), enforcing distinct `SpaceBinding`s per `d` and separating `bfloat16` inference precision from `float32` `<f4` memmap storage.

### Lane B — `O16`: Audio Semantic Retrieval (`NOT_OBSERVED` Today -> Bounded Synthetic Feasibility)
- **Verified Audio Encoder & Processor Tension (`transformers 5.24.1` + `config.json`):** EG2 embeds a `300M` `gemma4_audio` tower (`740M` total; `{"vision_config": None}` -> `570M`, `{"audio_config": None}` -> `440M` failing closed with `ValueError`) outputting shared `768-D` vectors from `128`-bin `16 kHz` Mel features (`25 tok/s`). Static inspection uncovered a critical length discrepancy: `Gemma4AudioFeatureExtractor` sets `max_length=480_000` (`30.0 s`), `processor_config.json` sets **`audio_seq_length=280`** (`11.2 s`), `replace_audio_token` uses unclamped `compute_sscp(mask)`, and `README.md` cites `~327 s`. `O16` resolves this via a 7-point sweep (`1.0 s..35.0 s`), locking a `<= 10.0 s` chunked fallback (`CONTEXT` parity) if `> 11.2 s` truncates or errors.
- **Verified Package Trap & Synthetic Scope:** `soundfile 0.14.0` and `scipy 1.18.1` are installed, while **`torchcodec`, `soxr`, `librosa`, `torchaudio`, and `av` are ABSENT**. Container files (`.mp4`/`.m4a`) crash (`TORCHCODEC_ONLY_FILETYPES`), non-`16 kHz` WAVs fail (`soxr`), and raw `np.ndarray` silently warps `8 kHz` audio `2×`. `O16` executes `45 / 48` planned `LOCAL_MPS` inputs over `28 / 32` deterministic `16 kHz` synthetic assets (`<= 180.0 s` MPS, `<= 256 MiB` disk, zero installs), evaluates silence/RMS gating (`AUDIO_SILENCE_GATED`), enforces strict synthetic non-claims (never real music/speech/applause accuracy), keeps `load_audio_from_video=False` on visual indexes, and specifies a companion `AudioStreamCoordinate` (`a:0`) rational `Fraction` alignment contract in `provenance.py` (`ffmpeg -ar 16000 -ac 1` reserved for future Track 2 real media).

### Lane C — `O09`: Constraint-Aware Fusion Reconciliation (`BLOCKED_PENDING_O22_REAL_LABELED_DATA`)
- **Preserved P1 Evidence & Code Audit (`integration_candidates.py`):** Preserves P1 verbatim (`0/8` single-vector interleaved, `0/4` `0.5/0.5` raw late fusion due to `[0.837, 0.955]` visual vs `[0.561, 0.648]` text scale mismatch) and retains `SingleVectorInterleavingRejectedError` without repeating P1/P2. Auditing `calibrated_late_fuse` and `_execute_compound_late_fusion` reveals 4 concrete gaps: (1) no per-query normalization, (2) static `0.70/0.30` weights, (3) hardcoded `lexical_fallback_mode="dense_only_no_lexical_metadata"` (L1688) bypassing `_search_lexical`, and (4) missing `UNKNOWN` / `NOT_OBSERVED` attribute abstention.
- **Dual-Scale 6-Arm Follow-Up & Explicit Real-Data Blocker:** Defines `A0`–`A5` separating within-query normalization (`z-score`/`min-max` strictly **before** `arm_min_penalty`, with `N<=1`/`std<=eps` guards) for **ranking only** from **absolute / `val`-calibrated scales** for `A5` conjunctive thresholds (banning within-query `min-max` in gates), deterministic intent routing (`REINFORCE`, `SCENE_CONSTRAINT`, `OVERRIDE_ATTRIBUTE`), `_search_lexical` wiring, and 3-valued `UNKNOWN` handling. Because `Stage 1A` and `FT1-SILVER eval_only` contain **`0` `val` items**, `O09` empirical calibration and evaluation are explicitly **`BLOCKED_PENDING_O22_REAL_LABELED_DATA`** (`val >= 10–15` + `test >= 25–30` disjoint groups, enforced via `CALIBRATION_LEAKAGE_FORBIDDEN`). Only `0`-MPS offline math/contract unit tests (`is_empirically_calibrated=False`) are eligible in Track 1.

---

## 3. Deliverables Index (`docs/research/wp-nt-4-capability-frontier-2026-12-06/`)

| File | Deliverable | Role / Scope | Current Status |
|---|---|---|---|
| `README.md` | **Overview & Index** | Executive summary, verified commit ancestry, index, and non-activation record | **Complete (Waves 3–4)** |
| `01_O18_MRL_EXPERIMENT_SPEC.md` | **Deliverable 1 (Lane A)** | `O18` EG2 MRL truncation/BF16 parity spec, `SpaceBinding` separation, `1.872M` math, `Part A` (`CPU`) & `Part B` (`<= 80` MPS) protocol | **Complete (Wave 1)** |
| `02_O16_AUDIO_EXPERIMENT_SPEC.md` | **Deliverable 2 (Lane B)** | `O16` `gemma4_audio` architecture, `280` vs `480_000` length probe, `torchcodec`/`soxr` trap, `45/48` MPS synthetic probe, `a:0` `SOURCE_PTS` contract | **Complete (Wave 1)** |
| `03_O09_FUSION_FOLLOWUP_DESIGN.md` | **Deliverable 3 (Lane C)** | `P1` reconciliation, `integration_candidates.py` audit, `A0`–`A5` dual-scale fusion design, `BLOCKED_PENDING_O22_REAL_LABELED_DATA`, `0`-MPS unit contracts | **Complete (Wave 1)** |
| `04_EXISTING_CODE_REUSE_MATRIX.md` | **Deliverable 4** | Exact branch-reconciled symbol inventory (`eg2_research`, `persistent_local_index`, `dataset_workbench`, `gate0..3`, `codex/vip07`, `<vip-eg2-spike-repo>`) & additive boundaries | **Complete (Wave 1)** |
| `05_DEPENDENCY_AWARE_PLAN.md` | **Deliverable 5** | Four-track partition (`Track 0..3`), `WP-NT-1..5` alignment, serialized `LOCAL_MPS` (`O18 -> release_model() -> O16`), exit criteria, TDD/challenger plan, deferred guardrails | **Complete (Wave 2)** |
| `06_INDEPENDENT_REVIEW_AND_DISPOSITIONS.md` | **Deliverable 6** | Six-Cycle Iterative Refinement record + independent review findings & dispositions (`ACCEPTED` / `REJECTED_WITH_RATIONALE` / `VERIFIED`) | **Complete (Wave 4)** |
| `07_CONSOLIDATED_AUTHORIZATION_REQUEST.md` | **Deliverable 7** | Single Owner decision matrix (`Option 0`, `Option A`, `Option B`, `Option C [Recommended]`), hard ceilings, safety controls & excluded scope | **Complete (Wave 2)** |

---

## 4. Non-Activation & Preserved Authority Boundary

- **Execution & Spend Ledger:** `model_inference_executed = false` | `model_loaded = false` | `dependencies_installed = false` | `real_media_acquired = false` | `external_ai_called = false` | `colab_cu_spent = 0.0` | `financial_spend_usd = 0`.
- **Canonical Evidence Discipline:** Keeps `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE` strictly distinct from `NOT_OBSERVED` (status/availability only).
- **Protected Boundaries:** Zero edits to `src/`, `experiments/`, `tests/`, `apps/`, `experiments/dataset_workbench/` (`WP-NT-1` complete/unreopened), or `codex/vip07-*` (`WP-NT-2`/`WP-NT-3` zero duplication). `O24` (Gemma 4 generative SFT/QLoRA) remains permanently `REJECTED_WITH_REASON`, and all automated cutting, NLE, timeline, rendering, and export work remains parked under the 2026-12-01 Owner product-scope override.
